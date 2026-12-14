from flask import Blueprint, current_app, request

from routes.helpers import json_body, learner_id, success
from services.topics import TOPICS
from services.tutor_service import ask_tutor, clear_history, get_history
from services.validation import require_choice

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


@ai_bp.post("/explain")
def explain():
    body = json_body()
    topic = require_choice(body.get("algorithm"), "algorithm", tuple(TOPICS))
    answer = ask_tutor(
        current_app.extensions["ai"],
        learner_id(),
        topic,
        body.get("question"),
        body.get("input"),
        body.get("step"),
    )
    return success({"answer": answer})


@ai_bp.get("/history")
def history():
    topic = require_choice(
        request.args.get("algorithm"), "algorithm", tuple(TOPICS)
    )
    messages = get_history(learner_id(), topic)
    return success([{"role": m.role, "content": m.content} for m in messages])


@ai_bp.delete("/history")
def delete_history():
    topic = require_choice(
        request.args.get("algorithm"), "algorithm", tuple(TOPICS)
    )
    clear_history(learner_id(), topic)
    return success({"cleared": True})
