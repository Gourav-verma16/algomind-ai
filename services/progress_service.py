"""Learning statistics and rule-based recommendations (no ML involved)."""

from database.db import db
from database.models import Activity, Attempt
from services.topics import TOPICS

WEAK_ACCURACY = 60
MIN_ANSWERS = 5


def record_activity(learner_id, topic, kind):
    db.session.add(Activity(learner_id=learner_id, topic=topic, kind=kind))
    db.session.commit()


def percent(part, whole):
    return round(100 * part / whole) if whole else None


def topic_stats(topic, activities, attempts):
    mine = [a for a in attempts if a.topic == topic]
    opened = sum(a.topic == topic and a.kind == "opened" for a in activities)
    completed = sum(
        a.topic == topic and a.kind == "completed" for a in activities
    )
    answered = sum(a.total for a in mine)
    correct = sum(a.score for a in mine)
    accuracy = percent(correct, answered)
    # Three milestones make up the progress bar.
    milestones = [
        opened > 0,
        completed > 0,
        any(percent(a.score, a.total) >= WEAK_ACCURACY for a in mine),
    ]
    return {
        "topic": topic,
        "title": TOPICS[topic]["title"],
        "opened": opened,
        "completed": completed,
        "attempts": len(mine),
        "answered": answered,
        "correct": correct,
        "accuracy": accuracy,
        "milestones": sum(milestones),
    }


def recommend(topics):
    """Ordered rules: weak topics first, then unexplored ones."""
    messages = []
    for stats in topics:
        if stats["answered"] >= MIN_ANSWERS and (
            stats["accuracy"] < WEAK_ACCURACY
        ):
            messages.append(
                {
                    "topic": stats["topic"],
                    "text": f"Practise {stats['title']} again: your quiz "
                    f"accuracy there is {stats['accuracy']}%.",
                }
            )
    for stats in topics:
        if not stats["completed"]:
            messages.append(
                {
                    "topic": stats["topic"],
                    "text": f"Watch one {stats['title']} run "
                    "to the last step.",
                }
            )
        elif not stats["attempts"]:
            messages.append(
                {
                    "topic": stats["topic"],
                    "text": f"Take a {stats['title']} quiz to check what you "
                    "learned.",
                }
            )
    return messages[:3]


def recent_events(activities, attempts, limit=8):
    events = [
        {
            "topic": a.topic,
            "text": f"{'Completed' if a.kind == 'completed' else 'Opened'} "
            f"{TOPICS[a.topic]['title']}",
            "at": a.created_at,
        }
        for a in activities
    ] + [
        {
            "topic": a.topic,
            "text": f"Scored {a.score}/{a.total} on the {a.difficulty} "
            f"{TOPICS[a.topic]['title']} quiz",
            "at": a.created_at,
        }
        for a in attempts
    ]
    events.sort(key=lambda event: event["at"], reverse=True)
    return [
        {**event, "at": event["at"].strftime("%Y-%m-%dT%H:%M:%SZ")}
        for event in events[:limit]
    ]


def get_progress(learner_id):
    activities = Activity.query.filter_by(learner_id=learner_id).all()
    attempts = Attempt.query.filter_by(learner_id=learner_id).all()
    topics = [topic_stats(topic, activities, attempts) for topic in TOPICS]
    answered = sum(t["answered"] for t in topics)
    correct = sum(t["correct"] for t in topics)
    return {
        "totals": {
            "opened": sum(t["opened"] for t in topics),
            "completed": sum(t["completed"] for t in topics),
            "attempts": len(attempts),
            "answered": answered,
            "correct": correct,
            "accuracy": percent(correct, answered),
        },
        "topics": topics,
        "recent": recent_events(activities, attempts),
        "recommendations": recommend(topics),
    }
