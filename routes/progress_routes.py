from flask import Blueprint

from routes.helpers import json_body, learner_id, success
from services.execution import execute
from services.progress_service import get_progress, record_activity
from services.topics import TOPICS
from services.validation import require_choice

progress_bp = Blueprint("progress", __name__, url_prefix="/api/progress")


@progress_bp.get("")
def progress():
    return success(get_progress(learner_id()))


@progress_bp.post("/complete")
def complete():
    body = json_body()
    topic = require_choice(body.get("algorithm"), "algorithm", tuple(TOPICS))
    execute(topic, body.get("input"))  # only real, valid runs count
    record_activity(learner_id(), topic, "completed")
    return success({"recorded": True}, 201)
