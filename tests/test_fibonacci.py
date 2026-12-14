import pytest

from algorithms.fibonacci import (
    MAX_N,
    fibonacci_memo,
    recursive_call_count,
    run_fibonacci,
)
from services.validation import ValidationError


@pytest.mark.parametrize(
    "n, expected", [(0, "0"), (1, "1"), (10, "55"), (MAX_N, "12586269025")]
)
def test_values(n, expected):
    assert run_fibonacci(n)["result"]["value"] == expected


@pytest.mark.parametrize("bad", [-1, MAX_N + 1, 2.5, "5", None, True])
def test_invalid_input(bad):
    with pytest.raises(ValidationError):
        run_fibonacci(bad)


def test_each_step_reads_the_two_previous_cells():
    for step in run_fibonacci(12)["steps"]:
        if step["sources"]:
            i = step["target"]
            left, right = (int(step["table"][s]) for s in step["sources"])
            assert step["sources"] == [i - 1, i - 2]
            assert left + right == int(step["table"][i])


def test_comparison_call_counts_match_real_functions():
    calls = 0

    def recursive(n):
        nonlocal calls
        calls += 1
        return n if n < 2 else recursive(n - 1) + recursive(n - 2)

    for n in range(16):
        calls = 0
        value = recursive(n)
        assert recursive_call_count(n) == calls
        assert fibonacci_memo(n)[0] == value
