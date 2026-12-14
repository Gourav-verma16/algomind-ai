"""Breadth First Search on an undirected, unweighted graph.

The search records a snapshot after every meaningful action so that the
browser only has to replay them.
"""

import re
from collections import deque

from services.validation import ValidationError

MAX_NODES = 20
MAX_EDGES = 60
NODE_PATTERN = re.compile(r"[A-Za-z0-9]{1,4}")

CODE = [
    "def bfs(graph, start):",
    "    queue = deque([start])",
    "    parent = {start: None}",
    "    while queue:",
    "        node = queue.popleft()",
    "        for neighbor in graph[node]:",
    "            if neighbor not in parent:",
    "                parent[neighbor] = node",
    "                queue.append(neighbor)",
    "    return parent",
]


def build_adjacency_list(nodes, edges):
    """Validate raw input and return {node: [neighbors in edge order]}."""
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValidationError("Nodes and edges must be lists.")
    if not nodes:
        raise ValidationError("The graph is empty. Add at least one node.")
    if len(nodes) > MAX_NODES:
        raise ValidationError(f"Use at most {MAX_NODES} nodes.")
    if len(edges) > MAX_EDGES:
        raise ValidationError(f"Use at most {MAX_EDGES} edges.")

    graph = {}
    for node in nodes:
        if not isinstance(node, str) or not NODE_PATTERN.fullmatch(node):
            raise ValidationError("Node names must be 1-4 letters or digits.")
        if node in graph:
            raise ValidationError(f"Node {node} is listed twice.")
        graph[node] = []

    for edge in edges:
        if not isinstance(edge, list) or len(edge) != 2:
            raise ValidationError("Each edge must be a pair of nodes.")
        first, second = edge
        if not all(isinstance(end, str) and end in graph for end in edge):
            raise ValidationError(
                "An edge refers to a node that does not exist."
            )
        if first == second:
            raise ValidationError("Self-loops are not supported.")
        if second not in graph[first]:
            graph[first].append(second)
            graph[second].append(first)
    return graph


def shortest_path(parent, destination):
    """Follow parent links backwards. Empty list means unreachable."""
    if destination not in parent:
        return []
    path = []
    node = destination
    while node is not None:
        path.append(node)
        node = parent[node]
    return path[::-1]


def run_bfs(nodes, edges, start, destination=None):
    graph = build_adjacency_list(nodes, edges)
    if not isinstance(start, str) or start not in graph:
        raise ValidationError("Choose a start node that exists in the graph.")
    if destination in ("", None):
        destination = None
    elif not isinstance(destination, str) or destination not in graph:
        raise ValidationError("The destination node does not exist.")

    queue = deque([start])
    parent = {start: None}
    distance = {start: 0}
    order = []
    steps = []

    def record(line, message, current=None, neighbor=None, path=None):
        steps.append(
            {
                "line": line,
                "message": message,
                "current": current,
                "neighbor": neighbor,
                "queue": list(queue),
                "visited": list(parent),
                "order": list(order),
                "distance": dict(distance),
                "path": path or [],
            }
        )

    record(2, f"Start at {start}: mark it visited and put it in the queue.")

    while queue:
        node = queue.popleft()
        order.append(node)
        record(5, f"Dequeue {node} (distance {distance[node]}).", node)
        for neighbor in graph[node]:
            if neighbor in parent:
                record(
                    7,
                    f"{neighbor} is already visited, so skip it.",
                    node,
                    neighbor,
                )
                continue
            parent[neighbor] = node
            distance[neighbor] = distance[node] + 1
            queue.append(neighbor)
            record(
                9,
                f"{neighbor} is new: visit it from {node} and enqueue it "
                f"(distance {distance[neighbor]}).",
                node,
                neighbor,
            )

    unreachable = [node for node in graph if node not in parent]
    path = shortest_path(parent, destination) if destination else []

    summary = "The queue is empty, so BFS is complete."
    if unreachable:
        summary += f" Not reachable from {start}: {', '.join(unreachable)}."
    if path:
        summary += (
            f" Shortest path: {' → '.join(path)} ({len(path) - 1} edges)."
        )
    elif destination:
        summary += f" There is no path from {start} to {destination}."
    record(10, summary, path=path)

    return {
        "steps": steps,
        "code": CODE,
        "result": {
            "order": order,
            "path": path,
            "unreachable": unreachable,
            "adjacency": graph,
        },
    }
