"""Fibonacci by bottom-up tabulation, with two approaches to compare."""

from services.validation import require_int

MAX_N = 50

CODE = [
    "def fibonacci(n):",
    "    table = [0] * (n + 1)",
    "    if n > 0:",
    "        table[1] = 1",
    "    for i in range(2, n + 1):",
    "        table[i] = table[i - 1] + table[i - 2]",
    "    return table[n]",
]


def fibonacci_memo(n):
    """Top-down version. Returns (value, number of function calls)."""
    memo = {}
    calls = 0

    def solve(k):
        nonlocal calls
        calls += 1
        if k < 2:
            return k
        if k not in memo:
            memo[k] = solve(k - 1) + solve(k - 2)
        return memo[k]

    return solve(n), calls


def recursive_call_count(n):
    """Calls made by plain recursion, without paying its exponential cost.

    calls(n) = 1 + calls(n-1) + calls(n-2), with calls(0) = calls(1) = 1.
    """
    previous, current = 1, 1
    for _ in range(2, n + 1):
        previous, current = current, 1 + current + previous
    return current


def run_fibonacci(n):
    require_int(n, "n", 0, MAX_N)
    table = [None] * (n + 1)
    steps = []

    def record(line, message, target=None, sources=()):
        steps.append(
            {
                "line": line,
                "message": message,
                "target": target,
                "sources": list(sources),
                # Strings keep large values exact in JavaScript.
                "table": [None if v is None else str(v) for v in table],
            }
        )

    record(2, f"Create a table with {n + 1} slot(s), one for each F(0..{n}).")
    table[0] = 0
    record(2, "Base case: F(0) = 0.", 0)
    if n > 0:
        table[1] = 1
        record(4, "Base case: F(1) = 1.", 1)

    for i in range(2, n + 1):
        table[i] = table[i - 1] + table[i - 2]
        record(
            6,
            f"F({i}) = F({i - 1}) + F({i - 2}) = {table[i - 1]} + "
            f"{table[i - 2]} = {table[i]}. Both values are read from the "
            "table, not recomputed.",
            i,
            (i - 1, i - 2),
        )

    record(7, f"Return table[{n}]: F({n}) = {table[n]}.", n)

    _, memo_calls = fibonacci_memo(n)
    comparison = [
        {
            "name": "Recursion",
            "time": "O(2ⁿ)",
            "space": "O(n)",
            "work": f"{recursive_call_count(n):,} function calls",
            "idea": "Solves the same subproblems again and again.",
        },
        {
            "name": "Memoization",
            "time": "O(n)",
            "space": "O(n)",
            "work": f"{memo_calls:,} function calls",
            "idea": "Top-down recursion that caches each answer.",
        },
        {
            "name": "Tabulation",
            "time": "O(n)",
            "space": "O(n)",
            "work": f"{max(n - 1, 0):,} loop iterations",
            "idea": "Bottom-up loop that fills a table, with no recursion.",
        },
    ]
    return {
        "steps": steps,
        "code": CODE,
        "result": {"n": n, "value": str(table[n]), "comparison": comparison},
    }
