import secrets
import uuid

from flask import Flask, jsonify, render_template, request, session
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from config import Config, load_secret_key
from database.db import db
from routes.ai_routes import ai_bp
from routes.algorithm_routes import algorithm_bp
from routes.main_routes import main_bp
from routes.progress_routes import progress_bp
from routes.quiz_routes import quiz_bp
from services.ai_service import AIError, create_ai_service
from services.validation import ValidationError

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = load_secret_key()

    db.init_app(app)
    app.extensions["ai"] = create_ai_service(app.config)

    for blueprint in (main_bp, algorithm_bp, ai_bp, quiz_bp, progress_bp):
        app.register_blueprint(blueprint)

    register_security(app)
    register_error_handlers(app)

    with app.app_context():
        import database.models  # noqa: F401  (registers the tables)

        db.create_all()
    return app


def register_security(app):
    @app.before_request
    def prepare_session():
        if request.endpoint == "static":
            return None
        session.permanent = True
        session.setdefault("learner_id", uuid.uuid4().hex)
        session.setdefault("csrf_token", secrets.token_hex(32))

        if request.method not in SAFE_METHODS:
            sent = request.headers.get("X-CSRF-Token", "")
            if not secrets.compare_digest(
                sent.encode(), session["csrf_token"].encode()
            ):
                return error_response(
                    "Your session expired. Reload the page and try again.", 403
                )
        return None

    @app.after_request
    def add_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        return response


def error_response(message, status):
    return jsonify({"ok": False, "error": message}), status


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation(error):
        return error_response(str(error), 400)

    @app.errorhandler(AIError)
    def handle_ai(error):
        return error_response(str(error), error.status)

    @app.errorhandler(HTTPException)
    def handle_http(error):
        if request.path.startswith("/api/"):
            messages = {413: "The request is too large."}
            return error_response(
                messages.get(error.code, error.description), error.code
            )
        return render_template("error.html", error=error), error.code

    @app.errorhandler(SQLAlchemyError)
    def handle_database(error):
        app.logger.exception("Database error")
        db.session.rollback()
        return error_response("The database could not save this request.", 500)

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        app.logger.exception("Unhandled error")
        return error_response("Something went wrong on the server.", 500)


if __name__ == "__main__":
    create_app().run(debug=False, port=5000)
