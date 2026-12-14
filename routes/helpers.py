from flask import jsonify, request, session

from services.validation import ValidationError


def json_body():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValidationError("Send a JSON object in the request body.")
    return body


def success(data, status=200):
    return jsonify({"ok": True, "data": data}), status


def learner_id():
    return session["learner_id"]
