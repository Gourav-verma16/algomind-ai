import random

import pytest

from algorithms.bst import MAX_NODES, BinarySearchTree, run_bst
from services.validation import ValidationError

VALUES = [50, 30, 70, 20, 40, 60, 80]


def test_insert():
    tree = BinarySearchTree()
    assert tree.insert(10) and tree.insert(-5) and tree.insert(15)
    assert tree.root.left.value == -5
    assert tree.root.right.value == 15
    assert tree.size == 3


def test_duplicates_are_ignored():
    result = run_bst([5], "insert", new_values=[5, 3, 3])["result"]
    assert result["inserted"] == [3]
    assert result["duplicates"] == [5, 3]
    assert result["values"] == [5, 3]


def test_search_found_and_missing():
    assert run_bst(VALUES, "search", target=60)["result"] == {
        "found": True,
        "path": [50, 70, 60],
        "values": [50, 30, 20, 40, 70, 60, 80],
    }
    missing = run_bst(VALUES, "search", target=65)
    assert missing["result"]["found"] is False
    assert missing["steps"][-1]["found"] is False


@pytest.mark.parametrize(
    "order, expected",
    [
        ("inorder", [20, 30, 40, 50, 60, 70, 80]),
        ("preorder", [50, 30, 20, 40, 70, 60, 80]),
        ("postorder", [20, 40, 30, 60, 80, 70, 50]),
    ],
)
def test_traversals(order, expected):
    assert run_bst(VALUES, order)["result"]["order"] == expected


def test_empty_tree():
    for order in ("inorder", "preorder", "postorder"):
        assert run_bst([], order)["result"]["order"] == []
    assert run_bst([], "search", target=1)["result"]["found"] is False


def test_rebuilding_from_returned_values_keeps_the_shape():
    values = random.Random(3).sample(range(-99, 99), 20)
    tree = BinarySearchTree(values)
    rebuilt = BinarySearchTree([n["value"] for n in tree.snapshot()])
    assert rebuilt.snapshot() == tree.snapshot()
    assert tree.traverse("inorder") == sorted(values)


def test_full_tree_still_accepts_duplicates_only():
    values = list(range(MAX_NODES))
    result = run_bst(values, "insert", new_values=[0])["result"]
    assert result["duplicates"] == [0]
    with pytest.raises(ValidationError):
        run_bst(values, "insert", new_values=[100])


@pytest.mark.parametrize("bad", [[1000], [1.5], ["1"], [None], "12"])
def test_invalid_values(bad):
    with pytest.raises(ValidationError):
        run_bst([], "insert", new_values=bad)
