"""Builds the tutor prompt from a fresh run of the Python engine.

The browser sends only the input and the step number. The execution data is
recomputed here, so the model always sees what the engine really did.
"""

import json

from database.db import db
from database.models import ChatMessage
from services.execution import execute
from services.topics import TOPICS
from services.validation import ValidationError, require_int

MAX_QUESTION_LENGTH = 500
HISTORY_MESSAGES = 8

SYSTEM_PROMPT = """You are the tutor inside AlgoMind AI, helping a student \
learn data structures and algorithms.
Rules:
- EXECUTION DATA comes from the app's Python engine and is the only truth \
about this run. Never invent, reorder or change steps or results.
- "current_step" is what the student is looking at right now.
- If there is no execution data, explain the concept in general and say that \
no run is loaded.
- For "what if" questions about different input, say that you are predicting \
and suggest running it in the visualizer to check.
- If asked for a hint, give a nudge without the full answer.
- Stay on algorithms and programming. Keep answers under 200 words, in plain \
text, with short paragraphs."""


def build_context(topic, run_input=None, step=None):
    info = TOPICS[topic]
    context = {
        "algorithm": info["title"],
        "time_complexity": info["time"],
        "space_complexity": info["space"],
    }
    if run_input is None:
        return context

    run = execute(topic, run_input)
    steps = run["steps"]
    index = require_int(step, "step", 0, len(steps) - 1)
    result = {
        key: value
        for key, value in run["result"].items()
        if key != "comparison"
    }
    context.update(
        {
            "input": run_input,
            "code": run["code"],
            "step_number": index + 1,
            "total_steps": len(steps),
            "previous_step": steps[index - 1] if index else None,
            "current_step": steps[index],
            "all_step_messages": [s["message"] for s in steps][:150],
            "final_result": result,
        }
    )
    return context


def get_history(learner_id, topic):
    return (
        ChatMessage.query.filter_by(learner_id=learner_id, topic=topic)
        .order_by(ChatMessage.id)
        .all()
    )


def clear_history(learner_id, topic):
    ChatMessage.query.filter_by(learner_id=learner_id, topic=topic).delete()
    db.session.commit()


def ask_tutor(ai, learner_id, topic, question, run_input=None, step=None):
    if not isinstance(question, str) or not question.strip():
        raise ValidationError("Type a question first.")
    question = question.strip()
    if len(question) > MAX_QUESTION_LENGTH:
        raise ValidationError(
            f"Keep questions under {MAX_QUESTION_LENGTH} characters."
        )

    context = build_context(topic, run_input, step)
    messages = [
        {"role": m.role, "content": m.content}
        for m in get_history(learner_id, topic)[-HISTORY_MESSAGES:]
    ]
    messages.append({"role": "user", "content": question})

    ai.check_rate_limit(learner_id)
    system = (
        f"{SYSTEM_PROMPT}\n\nEXECUTION DATA:\n"
        f"{json.dumps(context, separators=(',', ':'))}"
    )
    answer = ai.generate(system, messages)

    # Saved only after a successful reply, so failures leave no half turns.
    for role, content in (("user", question), ("assistant", answer)):
        db.session.add(
            ChatMessage(
                learner_id=learner_id,
                topic=topic,
                role=role,
                content=content,
            )
        )
    db.session.commit()
    return answer
