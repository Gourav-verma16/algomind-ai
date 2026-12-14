import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from database.db import db  # noqa: E402


class FakeProvider:
    """Stands in for a real model so tests need no network or API key."""

    name = "Fake model"

    def __init__(self):
        self.reply = "A test answer."
        self.error = None
        self.calls = []

    def generate(self, system, messages, json_mode=False):
        self.calls.append((system, messages, json_mode))
        if self.error:
            raise self.error
        return self.reply


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "AI_PROVIDER": "none",
        }
    )
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


def make_client(app):
    """A client that sends the CSRF token the way the browser does."""
    client = app.test_client()
    client.get("/")
    with client.session_transaction() as session:
        client.environ_base["HTTP_X_CSRF_TOKEN"] = session["csrf_token"]
    return client


@pytest.fixture
def client(app):
    return make_client(app)


@pytest.fixture
def provider(app):
    fake = FakeProvider()
    app.extensions["ai"].provider = fake
    return fake
