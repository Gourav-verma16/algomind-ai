"""Binary Search Tree with step-by-step recording."""

from services.validation import ValidationError, require_choice, require_int

MIN_VALUE, MAX_VALUE = -999, 999
MAX_NODES = 31
TRAVERSALS = ("inorder", "preorder", "postorder")
OPERATIONS = ("insert", "search") + TRAVERSALS

CODE = {
    "insert": [
        "def insert(node, value):",
        "    if node is None:",
        "        return Node(value)",
        "    if value < node.value:",
        "        node.left = insert(node.left, value)",
        "    elif value > node.value:",
        "        node.right = insert(node.right, value)",
        "    return node   # duplicates are ignored",
    ],
    "search": [
        "def search(node, target):",
        "    while node is not None:",
        "        if target == node.value:",
        "            return node",
        "        node = node.left if target < node.value else node.right",
        "    return None",
    ],
    "inorder": [
        "def inorder(node):",
        "    if node:",
        "        inorder(node.left)",
        "        visit(node)",
        "        inorder(node.right)",
    ],
    "preorder": [
        "def preorder(node):",
        "    if node:",
        "        visit(node)",
        "        preorder(node.left)",
        "        preorder(node.right)",
    ],
    "postorder": [
        "def postorder(node):",
        "    if node:",
        "        postorder(node.left)",
        "        postorder(node.right)",
        "        visit(node)",
    ],
}
VISIT_LINE = {"inorder": 4, "preorder": 3, "postorder": 5}


class Node:
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None


class BinarySearchTree:
    def __init__(self, values=()):
        self.root = None
        self.size = 0
        for value in values:
            self.insert(value)

    def insert(self, value, on_compare=None):
        """Insert value. Returns False if it is already in the tree."""
        parent, node = None, self.root
        while node is not None:
            if on_compare:
                on_compare(node)
            if value == node.value:
                return False
            parent = node
            node = node.left if value < node.value else node.right

        new_node = Node(value)
        if parent is None:
            self.root = new_node
        elif value < parent.value:
            parent.left = new_node
        else:
            parent.right = new_node
        self.size += 1
        return True

    def search(self, target, on_compare=None):
        node = self.root
        while node is not None:
            if on_compare:
                on_compare(node)
            if target == node.value:
                return node
            node = node.left if target < node.value else node.right
        return None

    def traverse(self, order, on_visit=None):
        require_choice(order, "Traversal", TRAVERSALS)
        result = []

        def walk(node, path):
            if node is None:
                return
            path = path + [node.value]

            def visit():
                result.append(node.value)
                if on_visit:
                    on_visit(node, path, result)

            if order == "preorder":
                visit()
            walk(node.left, path)
            if order == "inorder":
                visit()
            walk(node.right, path)
            if order == "postorder":
                visit()

        walk(self.root, [])
        return result

    def snapshot(self):
        """Flat list of nodes (parents before children) for drawing."""
        nodes = []

        def walk(node, parent, side):
            if node is None:
                return
            nodes.append({"value": node.value, "parent": parent, "side": side})
            walk(node.left, node.value, "left")
            walk(node.right, node.value, "right")

        walk(self.root, None, None)
        return nodes


def validate_values(values, name="Values"):
    if not isinstance(values, list):
        raise ValidationError(f"{name} must be a list of numbers.")
    if len(values) > MAX_NODES * 2:
        raise ValidationError(f"{name}: too many numbers.")
    for value in values:
        require_int(value, "Each number", MIN_VALUE, MAX_VALUE)
    return values


def run_bst(values, operation, new_values=None, target=None):
    """Rebuild the tree from `values`, then record `operation` on it."""
    require_choice(operation, "Operation", OPERATIONS)
    tree = BinarySearchTree(validate_values(values))
    if tree.size > MAX_NODES:
        raise ValidationError(f"The tree can hold at most {MAX_NODES} nodes.")

    steps = []

    def record(line, message, current=None, path=(), order=(), found=None):
        steps.append(
            {
                "line": line,
                "message": message,
                "current": current,
                "path": list(path),
                "order": list(order),
                "found": found,
                "nodes": tree.snapshot(),
            }
        )

    result = {}
    if operation == "insert":
        validate_values(new_values, "Values to insert")
        if not new_values:
            raise ValidationError("Enter at least one number to insert.")
        inserted, duplicates = [], []
        for value in new_values:
            if tree.size >= MAX_NODES and tree.search(value) is None:
                raise ValidationError(
                    f"The tree can hold at most {MAX_NODES} nodes."
                )
            path = []

            def compare(node, value=value, path=path):
                path.append(node.value)
                if value == node.value:
                    record(
                        8, f"{value} equals {node.value}.", node.value, path
                    )
                    return
                side, line = (
                    ("left", 5) if value < node.value else ("right", 7)
                )
                sign = "<" if value < node.value else ">"
                record(
                    line,
                    f"Insert {value}: {value} {sign} {node.value}, "
                    f"so go {side}.",
                    node.value,
                    path,
                )

            if tree.insert(value, compare):
                inserted.append(value)
                where = f"as a child of {path[-1]}" if path else "as the root"
                record(3, f"Place {value} {where}.", value, path + [value])
            else:
                duplicates.append(value)
                record(
                    8,
                    f"{value} is already in the tree, so it is ignored.",
                    value,
                    path,
                )
        result = {"inserted": inserted, "duplicates": duplicates}

    elif operation == "search":
        require_int(target, "Search value", MIN_VALUE, MAX_VALUE)
        path = []

        def compare(node):
            path.append(node.value)
            if target == node.value:
                record(4, f"Found {target}.", node.value, path, found=True)
            else:
                side = "left" if target < node.value else "right"
                record(
                    5,
                    f"{target} is not {node.value}; go {side}.",
                    node.value,
                    path,
                )

        found = tree.search(target, compare) is not None
        if not found:
            message = (
                "The tree is empty, so there is nothing to search."
                if tree.root is None
                else f"Reached an empty child: {target} is not in the tree."
            )
            record(6, message, path=path, found=False)
        result = {"found": found, "path": path}

    else:

        def visit(node, path, order):
            record(
                VISIT_LINE[operation],
                f"Visit {node.value} ({operation} position {len(order)}).",
                node.value,
                path,
                order,
            )

        order = tree.traverse(operation, visit)
        summary = (
            f"{operation.title()} result: {', '.join(map(str, order))}."
            if order
            else "The tree is empty, so the traversal visits nothing."
        )
        record(1, summary, order=order)
        result = {"order": order}

    result["values"] = [node["value"] for node in tree.snapshot()]
    return {"steps": steps, "code": CODE[operation], "result": result}
