from flask import Blueprint

from routes.helpers import json_body, success
from services.execution import execute

algorithm_bp = Blueprint("algorithms", __name__, url_prefix="/api")


@algorithm_bp.post("/graph/bfs")
def bfs():
    return success(execute("graph", json_body()))


@algorithm_bp.post("/dp/fibonacci")
def fibonacci():
    return success(execute("dp", json_body()))


@algorithm_bp.post("/tree/operations")
def tree_operation():
    return success(execute("tree", json_body()))
