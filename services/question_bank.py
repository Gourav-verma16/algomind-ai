"""Built-in practice questions, used when no AI model is available.

Most of them are built from random inputs and answered by the same engines
that drive the visualizers, so the answer key cannot drift from the code.
"""

import random

from algorithms.bfs import run_bfs
from algorithms.bst import BinarySearchTree
from algorithms.fibonacci import (
    fibonacci_memo,
    recursive_call_count,
    run_fibonacci,
)


def make_question(rng, title, statement, correct, wrong, explanation, hint):
    """Combine one correct answer with three distinct wrong ones."""
    correct = str(correct)
    options = [correct]
    for candidate in map(str, wrong):
        if candidate not in options:
            options.append(candidate)
    # Numeric answers can collide with distractors, so pad with neighbours.
    offset = 1
    while len(options) < 4:
        padded = str(int(correct) + offset)
        if padded not in options:
            options.append(padded)
        offset += 1
    options = options[:4]
    rng.shuffle(options)
    return {
        "title": title,
        "statement": statement,
        "options": options,
        "correct_index": options.index(correct),
        "explanation": explanation,
        "hint": hint,
    }


def joined(values):
    return ", ".join(map(str, values))


def permutations_of(rng, correct):
    """Three different wrong orderings of the same items."""
    wrong = [joined(correct[::-1])]
    while len(set(wrong) - {joined(correct)}) < 3:
        wrong.append(joined(rng.sample(correct, len(correct))))
    return [w for w in wrong if w != joined(correct)]


# ---------- Graph ----------


def random_graph(rng, size):
    """A connected graph: a random tree plus a couple of extra edges."""
    nodes = list("ABCDEFGH"[:size])
    edges = [[rng.choice(nodes[:i]), nodes[i]] for i in range(1, size)]
    for _ in range(2):
        pair = sorted(rng.sample(nodes, 2))
        if pair not in edges:
            edges.append(pair)
    return nodes, edges


def describe_graph(nodes, edges):
    result = run_bfs(nodes, edges, "A")["result"]
    lists = "; ".join(
        f"{node}: {joined(neighbors)}"
        for node, neighbors in result["adjacency"].items()
    )
    return f"Undirected graph (neighbours in visit order): {lists}."


def graph_order(rng, size):
    nodes, edges = random_graph(rng, size)
    order = run_bfs(nodes, edges, "A")["result"]["order"]
    return make_question(
        rng,
        "BFS visit order",
        f"{describe_graph(nodes, edges)} In what order does BFS from A "
        "dequeue the nodes?",
        joined(order),
        permutations_of(rng, order),
        f"BFS uses a queue, so it finishes each level first: {joined(order)}.",
        "Write down the queue after each dequeue.",
    )


def graph_distance(rng, size):
    nodes, edges = random_graph(rng, size)
    last = run_bfs(nodes, edges, "A")["steps"][-1]
    target = max(nodes, key=lambda node: (last["distance"][node], node))
    distance = last["distance"][target]
    return make_question(
        rng,
        "Shortest path length",
        f"{describe_graph(nodes, edges)} How many edges are on the shortest "
        f"path from A to {target}?",
        distance,
        [distance + 1, max(distance - 1, 0), distance + 2, len(edges)],
        f"BFS first reaches {target} at level {distance}.",
        "Label every node with its level, starting with A = 0.",
    )


def graph_queue(rng, size):
    nodes, edges = random_graph(rng, size)
    steps = run_bfs(nodes, edges, "A")["steps"]
    # The state just before the third dequeue: two nodes fully processed.
    third = [i for i, s in enumerate(steps) if s["line"] == 5][2]
    queue = steps[third - 1]["queue"]
    return make_question(
        rng,
        "Queue contents",
        f"{describe_graph(nodes, edges)} BFS starts at A. What is in the "
        "queue (front first) after the first two nodes have been dequeued "
        "and all their neighbours checked?",
        joined(queue),
        [
            joined(queue[::-1]),
            joined(queue[1:]) or "The queue is empty",
            joined(steps[third]["order"] + queue[1:]),
            joined(nodes),
            "A",
        ],
        f"Only discovered, unprocessed nodes are queued: {joined(queue)}.",
        "A node leaves the queue before its neighbours are added.",
    )


# ---------- Dynamic programming ----------


def fib(n):
    return int(run_fibonacci(n)["result"]["value"])


def dp_value(rng, n):
    value = fib(n)
    return make_question(
        rng,
        "Fill the table",
        f"With F(0) = 0 and F(1) = 1, what is F({n}) after tabulation?",
        value,
        [fib(n - 1), fib(n + 1), value + n],
        f"F({n}) = F({n - 1}) + F({n - 2}) = {fib(n - 1)} + {fib(n - 2)}.",
        "Each entry is the sum of the two before it.",
    )


def dp_reads(rng, n):
    return make_question(
        rng,
        "Table lookups",
        f"Tabulation is computing table[{n}]. Which two entries does it read?",
        f"table[{n - 1}] and table[{n - 2}]",
        [
            f"table[0] and table[{n - 1}]",
            f"table[{n - 2}] and table[{n - 3}]",
            f"table[{n}] and table[{n - 1}]",
        ],
        "The recurrence only needs the two previous answers.",
        "Look at the right-hand side of the recurrence.",
    )


def dp_additions(rng, n):
    return make_question(
        rng,
        "Counting work",
        f"How many additions does bottom-up Fibonacci perform for n = {n}?",
        n - 1,
        [n, n + 1, recursive_call_count(n)],
        f"The loop runs for i = 2..{n}, which is {n - 1} iterations.",
        "Count the values of i in range(2, n + 1).",
    )


def dp_recursive_calls(rng, n):
    calls = recursive_call_count(n)
    return make_question(
        rng,
        "Cost of plain recursion",
        f"Plain recursive fib({n}), with fib(0) and fib(1) as base cases, "
        "makes how many function calls in total (including the first)?",
        calls,
        [fibonacci_memo(n)[1], fib(n), 2**n],
        f"calls(n) = 1 + calls(n-1) + calls(n-2), giving {calls} for n = {n}.",
        "Count the calls for n = 2, 3 and 4 and find the pattern.",
    )


def dp_memo_calls(rng, n):
    calls = fibonacci_memo(n)[1]
    return make_question(
        rng,
        "Cost with memoization",
        f"Memoized fib({n}) calls fib(k-1) then fib(k-2), and checks the "
        "cache inside each call. How many calls happen in total?",
        calls,
        [n, n + 1, recursive_call_count(n)],
        f"Each k from {n} down to 2 expands once, giving {calls} = 2n - 1.",
        "Only the first visit to each k makes further calls.",
    )


# ---------- Tree ----------


def random_values(rng, size):
    return rng.sample(range(1, 100), size)


def tree_traversal(rng, size, orders):
    values = random_values(rng, size)
    order = rng.choice(orders)
    answer = BinarySearchTree(values).traverse(order)
    return make_question(
        rng,
        f"{order.title()} traversal",
        f"Insert {joined(values)} into an empty BST in that order. What is "
        f"the {order} traversal?",
        joined(answer),
        permutations_of(rng, answer),
        f"Following the {order} rule on this tree gives {joined(answer)}.",
        "Draw the tree first. Inorder of a BST is always sorted.",
    )


def tree_search_path(rng, size):
    values = random_values(rng, size)
    tree = BinarySearchTree(values)
    target = rng.choice(values[size // 2 :])
    path = []
    tree.search(target, lambda node: path.append(node.value))
    return make_question(
        rng,
        "Search path",
        f"A BST is built by inserting {joined(values)}. Which nodes are "
        f"compared, in order, when searching for {target}?",
        joined(path),
        [
            joined(values[: values.index(target) + 1]),
            joined(sorted(path)),
            joined(path[::-1]),
            joined([path[0], target]),
            joined(sorted(values)),
        ],
        f"Go left for smaller and right for larger: {joined(path)}.",
        "Start at the root, which is the first value inserted.",
    )


def tree_height(rng, size):
    values = random_values(rng, size)
    tree = BinarySearchTree(values)
    depth = {None: -1}
    for node in tree.snapshot():
        depth[node["value"]] = depth[node["parent"]] + 1
    height = max(depth.values())
    return make_question(
        rng,
        "Tree height",
        f"Insert {joined(values)} into an empty BST. What is its height, "
        "counted in edges from the root to the deepest node?",
        height,
        [height + 1, height - 1, size - 1, height + 2],
        f"The deepest node is {height} edges below the root.",
        "Draw it and count edges, not nodes.",
    )


def build(rng, topic, difficulty):
    """Pick one template that suits the topic and difficulty."""
    hard = difficulty == "hard"
    pick = rng.choice
    if topic == "graph":
        if difficulty == "easy":
            template = pick([graph_order, graph_distance])
            return template(rng, pick([4, 5]))
        size = 7 if hard else 6
        template = pick([graph_queue, graph_order if hard else graph_distance])
        return template(rng, size)
    if topic == "dp":
        if difficulty == "easy":
            return pick([dp_value, dp_reads])(rng, rng.randint(4, 14))
        if difficulty == "medium":
            return pick([dp_value, dp_additions])(rng, rng.randint(10, 25))
        return pick([dp_recursive_calls, dp_memo_calls])(
            rng, rng.randint(6, 20)
        )
    if difficulty == "easy":
        return tree_traversal(rng, 5, ["inorder", "preorder"])
    if difficulty == "medium":
        if rng.random() < 0.5:
            return tree_search_path(rng, 7)
        return tree_traversal(rng, 6, ["preorder", "postorder"])
    if rng.random() < 0.5:
        return tree_height(rng, 9)
    return tree_traversal(rng, 9, ["postorder", "preorder"])


def builtin_questions(topic, difficulty, count, rng=None):
    rng = rng or random.Random()
    questions, seen = [], set()
    while len(questions) < count:
        question = build(rng, topic, difficulty)
        if question["statement"] not in seen:
            seen.add(question["statement"])
            questions.append({**question, "difficulty": difficulty})
    return questions
