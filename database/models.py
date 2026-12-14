from datetime import datetime, timezone

from database.db import db


def utc_now():
    return datetime.now(timezone.utc)


class Activity(db.Model):
    """A visualizer being opened or a run being watched to the end."""

    id = db.Column(db.Integer, primary_key=True)
    learner_id = db.Column(db.String(32), nullable=False, index=True)
    topic = db.Column(db.String(10), nullable=False)
    kind = db.Column(db.String(10), nullable=False)  # opened | completed
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)


class Quiz(db.Model):
    """A generated question set. Answers stay on the server."""

    id = db.Column(db.Integer, primary_key=True)
    learner_id = db.Column(db.String(32), nullable=False, index=True)
    topic = db.Column(db.String(10), nullable=False)
    difficulty = db.Column(db.String(10), nullable=False)
    source = db.Column(db.String(10), nullable=False)  # ai | builtin
    questions = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)


class Attempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # unique: a quiz can only be scored once.
    quiz_id = db.Column(
        db.Integer, db.ForeignKey("quiz.id"), nullable=False, unique=True
    )
    learner_id = db.Column(db.String(32), nullable=False, index=True)
    topic = db.Column(db.String(10), nullable=False)
    difficulty = db.Column(db.String(10), nullable=False)
    answers = db.Column(db.JSON, nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)


class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    learner_id = db.Column(db.String(32), nullable=False, index=True)
    topic = db.Column(db.String(10), nullable=False)
    role = db.Column(db.String(10), nullable=False)  # user | assistant
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
