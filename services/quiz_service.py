"""Generates, validates and scores quizzes."""

import json

from database.db import db
from database.models import Attempt, Quiz
from services.ai_service import AIError
from services.question_bank import builtin_questions
from services.topics import TOPICS
from services.validation import ValidationError, require_choice, require_int

DIFFICULTIES = ("easy", "medium", "hard")
QUESTION_COUNTS = (5, 10)
TEXT_LIMITS = {
    "title": 120,
    "statement": 900,
    "explanation": 900,
    "hint": 300,
}
SCOPE = {
    "graph": "graphs, especially Breadth First Search",
    "dp": "dynamic programming, especially Fibonacci, memoization and "
    "tabulation",
    "tree": "binary search trees: insertion, search and traversals",
}
SYSTEM_PROMPT = """You write multiple-choice DSA practice questions.
Reply with JSON only, in this exact shape:
{"questions": [{"title": str, "statement": str, "options": [str, str, str, \
str], "correct_index": 0-3, "explanation": str, "hint": str, \
"difficulty": "easy"|"medium"|"hard"}]}
Every question has exactly one correct option and four different options. \
Work out each answer carefully before choosing correct_index. Do not put the \
answer in the title or hint."""


def clean_text(value, limit):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing text")
    value = value.strip()
    if len(value) > limit:
        raise ValueError("text too long")
    return value


def parse_ai_questions(text, count, difficulty):
    """Return clean questions, or raise ValueError if anything is off."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    data = json.loads(text)
    items = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(items, list) or len(items) < count:
        raise ValueError("not enough questions")

    questions = []
    for item in items[:count]:
        if not isinstance(item, dict):
            raise ValueError("question is not an object")
        question = {
            field: clean_text(item.get(field), limit)
            for field, limit in TEXT_LIMITS.items()
        }
        options = item.get("options")
        if not isinstance(options, list) or len(options) != 4:
            raise ValueError("needs four options")
        options = [clean_text(option, 300) for option in options]
        if len(set(options)) != 4:
            raise ValueError("options repeat")
        index = item.get("correct_index")
        if type(index) is not int or not 0 <= index <= 3:
            raise ValueError("bad correct_index")
        if str(item.get("difficulty", "")).lower() != difficulty:
            raise ValueError("wrong difficulty")
        question.update(
            options=options, correct_index=index, difficulty=difficulty
        )
        questions.append(question)
    return questions


def generate_quiz(ai, learner_id, topic, difficulty, count):
    """Create and store a quiz. Returns (quiz, notice or None)."""
    require_choice(topic, "Category", tuple(TOPICS))
    require_choice(difficulty, "Difficulty", DIFFICULTIES)
    require_int(count, "Number of questions", 5, 10)
    if count not in QUESTION_COUNTS:
        raise ValidationError("Choose 5 or 10 questions.")

    source, notice = "ai", None
    try:
        if ai.available:
            ai.check_rate_limit(learner_id)
        prompt = f"Write {count} {difficulty} questions about {SCOPE[topic]}."
        reply = ai.generate(
            SYSTEM_PROMPT,
            [{"role": "user", "content": prompt}],
            json_mode=True,
        )
        questions = parse_ai_questions(reply, count, difficulty)
    except (AIError, ValueError) as error:
        reason = (
            str(error)
            if isinstance(error, AIError)
            else "The AI reply failed validation."
        )
        source = "builtin"
        notice = f"{reason} Showing built-in questions instead."
        questions = builtin_questions(topic, difficulty, count)

    quiz = Quiz(
        learner_id=learner_id,
        topic=topic,
        difficulty=difficulty,
        source=source,
        questions=questions,
    )
    db.session.add(quiz)
    db.session.commit()
    return quiz, notice


def public_quiz(quiz):
    """The quiz without answers or explanations."""
    return {
        "id": quiz.id,
        "topic": quiz.topic,
        "difficulty": quiz.difficulty,
        "source": quiz.source,
        "questions": [
            {
                key: question[key]
                for key in (
                    "title",
                    "statement",
                    "options",
                    "hint",
                    "difficulty",
                )
            }
            for question in quiz.questions
        ],
    }


def suggest_improvement(topic, difficulty, score, total):
    name = TOPICS[topic]["title"]
    ratio = score / total
    if ratio < 0.6:
        return (
            f"Replay the {name} visualizer one step at a time, predicting "
            "each step before you press Next, then try this level again."
        )
    if ratio < 0.85:
        return (
            "Read the explanations for the questions you missed, then take "
            f"another {difficulty} set."
        )
    if difficulty != "hard":
        harder = DIFFICULTIES[DIFFICULTIES.index(difficulty) + 1]
        return f"Strong result. Try {harder} {name} questions next."
    return "Strong result on hard questions. Move on to another topic."


def submit_quiz(learner_id, quiz_id, answers):
    quiz = db.session.get(Quiz, require_int(quiz_id, "quiz_id", 1, 2**31))
    if quiz is None or quiz.learner_id != learner_id:
        raise ValidationError("That quiz was not found. Generate a new one.")
    if Attempt.query.filter_by(quiz_id=quiz.id).first():
        raise ValidationError("This quiz has already been submitted.")
    if not isinstance(answers, list) or len(answers) != len(quiz.questions):
        raise ValidationError("Send one answer for each question.")
    for answer in answers:
        if answer is not None:
            require_int(answer, "Each answer", 0, 3)

    results = [
        {
            "selected": answer,
            "correct_index": question["correct_index"],
            "correct": answer == question["correct_index"],
            "explanation": question["explanation"],
        }
        for question, answer in zip(quiz.questions, answers)
    ]
    score = sum(result["correct"] for result in results)
    db.session.add(
        Attempt(
            quiz_id=quiz.id,
            learner_id=learner_id,
            topic=quiz.topic,
            difficulty=quiz.difficulty,
            answers=answers,
            score=score,
            total=len(results),
        )
    )
    db.session.commit()
    return {
        "score": score,
        "total": len(results),
        "results": results,
        "suggestion": suggest_improvement(
            quiz.topic, quiz.difficulty, score, len(results)
        ),
    }
