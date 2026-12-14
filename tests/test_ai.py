import json

import pytest
import requests

from services import ai_service
from services.ai_service import (
    AIError,
    AIService,
    GeminiProvider,
    OllamaProvider,
)
from services.question_bank import builtin_questions
from services.quiz_service import parse_ai_questions

GRAPH = {
    "nodes": ["A", "B", "C"],
    "edges": [["A", "B"], ["B", "C"]],
    "start": "A",
}


def ai_question(**changes):
    question = {
        "title": "Queue",
        "statement": "Which structure does BFS use?",
        "options": ["Queue", "Stack", "Heap", "Set"],
        "correct_index": 0,
        "explanation": "BFS is first in, first out.",
        "hint": "Think of a line of people.",
        "difficulty": "easy",
    }
    question.update(changes)
    return question


def ai_reply(count=5, **changes):
    return json.dumps({"questions": [ai_question(**changes)] * count})


def explain(client, **changes):
    body = {
        "algorithm": "graph",
        "question": "Why this node?",
        "input": GRAPH,
        "step": 1,
    }
    body.update(changes)
    return client.post("/api/ai/explain", json=body)


def test_tutor_receives_real_execution_data(client, provider):
    assert explain(client).json["data"]["answer"] == "A test answer."
    system = provider.calls[0][0]
    context = json.loads(system.split("EXECUTION DATA:\n")[1])
    assert context["step_number"] == 2
    assert context["current_step"]["current"] == "A"
    assert context["previous_step"]["queue"] == ["A"]
    assert context["final_result"]["order"] == ["A", "B", "C"]


def test_tutor_history_is_kept_and_cleared(client, provider):
    explain(client)
    explain(client, question="And next?")
    assert len(provider.calls[1][1]) == 3  # two earlier turns plus this one
    url = "/api/ai/history?algorithm=graph"
    assert len(client.get(url).json["data"]) == 4
    client.delete(url)
    assert client.get(url).json["data"] == []


@pytest.mark.parametrize(
    "changes",
    [{"question": " "}, {"question": "x" * 501}, {"step": 99}, {"step": None}],
)
def test_tutor_rejects_bad_requests(client, provider, changes):
    assert explain(client, **changes).status_code == 400
    assert not provider.calls


def test_tutor_failure_returns_safe_error_and_saves_nothing(client, provider):
    provider.error = AIError("The AI service took too long to reply.")
    response = explain(client)
    assert response.status_code == 503
    assert "too long" in response.json["error"]
    history = client.get("/api/ai/history?algorithm=graph").json["data"]
    assert history == []


def test_tutor_without_a_provider_does_not_fake_an_answer(client):
    response = explain(client)
    assert response.status_code == 503
    assert "not configured" in response.json["error"]


def test_rate_limit(client, provider):
    for _ in range(15):
        assert explain(client).status_code == 200
    assert explain(client).status_code == 429


def generate(client):
    return client.post(
        "/api/quiz/generate",
        json={"topic": "graph", "difficulty": "easy", "count": 5},
    ).json["data"]


def test_valid_ai_questions_are_used(client, provider):
    provider.reply = ai_reply()
    data = generate(client)
    assert data["quiz"]["source"] == "ai" and data["notice"] is None
    assert provider.calls[0][2] is True  # JSON mode was requested


@pytest.mark.parametrize(
    "reply",
    [
        "not json",
        "[]",
        ai_reply(count=2),
        ai_reply(options=["a", "b", "c"]),
        ai_reply(options=["a", "a", "b", "c"]),
        ai_reply(correct_index=4),
        ai_reply(correct_index=True),
        ai_reply(difficulty="hard"),
        ai_reply(explanation=""),
    ],
)
def test_invalid_ai_json_falls_back(client, provider, reply):
    provider.reply = reply
    data = generate(client)
    assert data["quiz"]["source"] == "builtin"
    assert "failed validation" in data["notice"]


def test_fenced_json_is_accepted():
    text = f"```json\n{ai_reply()}\n```"
    assert len(parse_ai_questions(text, 5, "easy")) == 5


def test_ai_outage_falls_back(client, provider):
    provider.error = AIError("Could not reach the AI service.")
    assert generate(client)["quiz"]["source"] == "builtin"


@pytest.mark.parametrize("topic", ["graph", "dp", "tree"])
@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_builtin_questions_are_well_formed(topic, difficulty):
    for _ in range(20):
        questions = builtin_questions(topic, difficulty, 10)
        assert len({q["statement"] for q in questions}) == 10
        for question in questions:
            assert len(set(question["options"])) == 4
            assert 0 <= question["correct_index"] <= 3


class FakeResponse:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self.ok = status < 400
        self.payload = payload

    def json(self):
        if self.payload is None:
            raise ValueError("no body")
        return self.payload


def fake_post(monkeypatch, outcome):
    sent = {}

    def post(url, **kwargs):
        sent.update(kwargs, url=url)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(ai_service.requests, "post", post)
    return sent


@pytest.mark.parametrize(
    "outcome",
    [
        requests.Timeout(),
        requests.ConnectionError(),
        FakeResponse(401),
        FakeResponse(404),
        FakeResponse(429),
        FakeResponse(500),
        FakeResponse(200, None),
        FakeResponse(200, {"candidates": []}),
    ],
)
def test_provider_failures_become_safe_errors(monkeypatch, outcome):
    fake_post(monkeypatch, outcome)
    with pytest.raises(AIError) as caught:
        GeminiProvider("secret-key", "m", 1).generate("s", [])
    assert "secret-key" not in str(caught.value)


def test_gemini_request_format(monkeypatch):
    reply = {"candidates": [{"content": {"parts": [{"text": "hi"}]}}]}
    sent = fake_post(monkeypatch, FakeResponse(200, reply))
    messages = [{"role": "assistant", "content": "a"}]
    assert GeminiProvider("k", "m", 1).generate("s", messages) == "hi"
    assert "k" not in sent["url"].split("models/")[1]
    assert sent["headers"] == {"x-goog-api-key": "k"}
    assert sent["json"]["contents"][0]["role"] == "model"


def test_ollama_request_format(monkeypatch):
    sent = fake_post(
        monkeypatch, FakeResponse(200, {"message": {"content": "hi"}})
    )
    provider = OllamaProvider("http://localhost:11434/", "m", 1)
    assert provider.generate("s", [], json_mode=True) == "hi"
    assert sent["url"] == "http://localhost:11434/api/chat"
    assert sent["json"]["format"] == "json"


def test_blank_reply_is_an_error():
    class Blank:
        name = "blank"

        def generate(self, *args):
            return "   "

    with pytest.raises(AIError):
        AIService(Blank()).generate("s", [])
