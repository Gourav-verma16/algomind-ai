import random

import pytest

from algorithms.bfs import run_bfs
from services.validation import ValidationError

NODES = list("ABCDE")
EDGES = [["A", "B"], ["A", "C"], ["B", "D"], ["C", "D"], ["D", "E"]]


def test_connected_graph_is_visited_level_by_level():
    result = run_bfs(NODES, EDGES, "A")["result"]
    assert result["order"] == ["A", "B", "C", "D", "E"]
    assert result["unreachable"] == []


def test_disconnected_graph_reports_unreachable_nodes():
    result = run_bfs(["A", "B", "C"], [["A", "B"]], "A", "C")["result"]
    assert result["order"] == ["A", "B"]
    assert result["unreachable"] == ["C"]
    assert result["path"] == []


def test_single_node():
    result = run_bfs(["A"], [], "A", "A")["result"]
    assert result["order"] == ["A"]
    assert result["path"] == ["A"]


def test_empty_graph_is_rejected():
    with pytest.raises(ValidationError, match="empty"):
        run_bfs([], [], "A")


@pytest.mark.parametrize("start", ["Z", "", None, 1])
def test_invalid_start_node(start):
    with pytest.raises(ValidationError):
        run_bfs(NODES, EDGES, start)


def test_shortest_path():
    result = run_bfs(NODES, EDGES, "A", "E")["result"]
    assert result["path"] == ["A", "B", "D", "E"]


@pytest.mark.parametrize(
    "nodes, edges",
    [
        (["A", "A"], []),
        (["A"], [["A", "A"]]),
        (["A"], [["A", "B"]]),
        (["A"], [["A"]]),
        (["<b>"], []),
        ([f"N{i}" for i in range(21)], []),
    ],
)
def test_bad_graphs_are_rejected(nodes, edges):
    with pytest.raises(ValidationError):
        run_bfs(nodes, edges, "A")


def test_snapshots_record_queue_and_order():
    steps = run_bfs(NODES, EDGES, "A")["steps"]
    assert steps[0]["queue"] == ["A"]
    assert steps[1]["current"] == "A"
    assert steps[-1]["queue"] == []
    assert steps[-1]["order"] == ["A", "B", "C", "D", "E"]


def brute_force_distance(nodes, edges, start, goal):
    """Independent check: relax every edge until nothing improves."""
    distance = {node: float("inf") for node in nodes}
    distance[start] = 0
    for _ in nodes:
        for a, b in edges:
            distance[b] = min(distance[b], distance[a] + 1)
            distance[a] = min(distance[a], distance[b] + 1)
    return distance[goal]


def test_shortest_paths_on_random_graphs():
    rng = random.Random(1)
    nodes = list("ABCDEFGH")
    for _ in range(200):
        edges = [rng.sample(nodes, 2) for _ in range(rng.randint(0, 12))]
        path = run_bfs(nodes, edges, "A", "H")["result"]["path"]
        expected = brute_force_distance(nodes, edges, "A", "H")
        if expected == float("inf"):
            assert path == []
        else:
            assert len(path) - 1 == expected
            assert all(
                [a, b] in edges or [b, a] in edges
                for a, b in zip(path, path[1:])
            )
