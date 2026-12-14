import pytest

from conftest import make_client
from database.db import db
from database.models import Quiz

GRAPH = {"nodes": ["A", "B"], "edges": [["A", "B"]], "start": "A"}


@pytest.mark.parametrize(
    "path", ["/", "/graph", "/dp", "/tree", "/tutor", "/quiz", "/progress"]
)
def test_pages_load(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]


@pytest.mark.parametrize(
    "url, body",
    [
        ("/api/graph/bfs", GRAPH),
        ("/api/dp/fibonacci", {"n": 6}),
        ("/api/tree/operations", {"values": [2, 1], "operation": "inorder"}),
    ],
)
def test_algorithm_endpoints(client, url, body):
    response = client.post(url, json=body)
    assert response.status_code == 200
    assert response.json["ok"] and response.json["data"]["steps"]


def test_validation_and_http_errors_are_json(client):
    response = client.post("/api/dp/fibonacci", json={"n": 999})
    assert response.status_code == 400
    assert "between 0 and 50" in response.json["error"]
    assert client.post("/api/dp/fibonacci", data="nope").status_code == 400
    assert client.get("/api/dp/fibonacci").status_code == 405
    assert client.get("/api/unknown").json["ok"] is False


def test_oversized_request(client):
    response = client.post("/api/dp/fibonacci", json={"n": "x" * 40_000})
    assert response.status_code == 413


def test_csrf_token_is_required(app):
    client = app.test_client()
    client.get("/")
    assert client.post("/api/dp/fibonacci", json={"n": 1}).status_code == 403
    wrong = client.post(
        "/api/dp/fibonacci", json={"n": 1}, headers={"X-CSRF-Token": "no"}
    )
    assert wrong.status_code == 403


def new_quiz(client, topic="tree", count=5):
    response = client.post(
        "/api/quiz/generate",
        json={"topic": topic, "difficulty": "easy", "count": count},
    )
    assert response.status_code == 201
    return response.json["data"]


def test_quiz_scoring_and_progress(app, client):
    data = new_quiz(client)
    quiz = data["quiz"]
    assert quiz["source"] == "builtin" and data["notice"]
    assert all("correct_index" not in q for q in quiz["questions"])

    with app.app_context():
        stored = db.session.get(Quiz, quiz["id"]).questions
    answers = [q["correct_index"] for q in stored]
    answers[0] = (answers[0] + 1) % 4
    body = {"quiz_id": quiz["id"], "answers": answers}
    result = client.post("/api/quiz/submit", json=body).json["data"]
    assert (result["score"], result["total"]) == (4, 5)
    assert result["results"][0]["correct"] is False
    assert result["suggestion"]

    assert client.post("/api/quiz/submit", json=body).status_code == 400
    totals = client.get("/api/progress").json["data"]["totals"]
    assert (totals["attempts"], totals["correct"]) == (1, 4)
    assert totals["accuracy"] == 80


def test_weak_topic_is_recommended(client):
    quiz = new_quiz(client, "graph")["quiz"]
    client.post(
        "/api/quiz/submit",
        json={"quiz_id": quiz["id"], "answers": [None] * 5},
    )
    advice = client.get("/api/progress").json["data"]["recommendations"]
    assert advice[0]["topic"] == "graph"
    assert "0%" in advice[0]["text"]


def test_learners_cannot_see_each_others_data(app, client):
    quiz = new_quiz(client)["quiz"]
    other = make_client(app)
    response = other.post(
        "/api/quiz/submit",
        json={"quiz_id": quiz["id"], "answers": [0] * 5},
    )
    assert response.status_code == 400
    totals = other.get("/api/progress").json["data"]["totals"]
    assert totals["attempts"] == 0


def test_opened_and_completed_are_recorded(client):
    client.get("/graph")
    response = client.post(
        "/api/progress/complete", json={"algorithm": "graph", "input": GRAPH}
    )
    assert response.status_code == 201
    bad = client.post(
        "/api/progress/complete", json={"algorithm": "graph", "input": {}}
    )
    assert bad.status_code == 400
    totals = client.get("/api/progress").json["data"]["totals"]
    assert (totals["opened"], totals["completed"]) == (1, 1)
