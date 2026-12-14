from flask import Blueprint, current_app

from routes.helpers import json_body, learner_id, success
from services.quiz_service import generate_quiz, public_quiz, submit_quiz

quiz_bp = Blueprint("quiz", __name__, url_prefix="/api/quiz")


@quiz_bp.post("/generate")
def generate():
    body = json_body()
    quiz, notice = generate_quiz(
        current_app.extensions["ai"],
        learner_id(),
        body.get("topic"),
        body.get("difficulty"),
        body.get("count"),
    )
    return success({"quiz": public_quiz(quiz), "notice": notice}, 201)


@quiz_bp.post("/submit")
def submit():
    body = json_body()
    return success(
        submit_quiz(learner_id(), body.get("quiz_id"), body.get("answers"))
    )
