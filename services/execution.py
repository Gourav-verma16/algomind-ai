"""Single entry point that turns a topic plus raw input into a run."""

from algorithms.bfs import run_bfs
from algorithms.bst import run_bst
from algorithms.fibonacci import run_fibonacci
from services.validation import ValidationError


def execute(topic, data):
    if not isinstance(data, dict):
        raise ValidationError("Input must be a JSON object.")
    if topic == "graph":
        return run_bfs(
            data.get("nodes"),
            data.get("edges"),
            data.get("start"),
            data.get("destination"),
        )
    if topic == "dp":
        return run_fibonacci(data.get("n"))
    if topic == "tree":
        return run_bst(
            data.get("values", []),
            data.get("operation"),
            data.get("new_values"),
            data.get("target"),
        )
    raise ValidationError("Unknown algorithm.")
