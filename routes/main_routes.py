from flask import Blueprint, current_app, render_template

from routes.helpers import learner_id
from services.progress_service import get_progress, record_activity
from services.topics import TOPICS

main_bp = Blueprint("main", __name__)


@main_bp.app_context_processor
def shared_template_data():
    return {"topics": TOPICS, "ai_name": current_app.extensions["ai"].name}


@main_bp.get("/")
def index():
    return render_template("index.html", progress=get_progress(learner_id()))


def visualizer(topic, template):
    record_activity(learner_id(), topic, "opened")
    return render_template(template, topic=topic)


@main_bp.get("/graph")
def graph():
    return visualizer("graph", "graph.html")


@main_bp.get("/dp")
def dp():
    return visualizer("dp", "dp.html")


@main_bp.get("/tree")
def tree():
    return visualizer("tree", "tree.html")


@main_bp.get("/tutor")
def tutor():
    return render_template("tutor.html")


@main_bp.get("/quiz")
def quiz():
    return render_template("quiz.html")


@main_bp.get("/progress")
def progress():
    return render_template(
        "progress.html", progress=get_progress(learner_id())
    )
