"""표본 — 나무를 걷는 셈."""


def walk_tree(node: dict, depth: int = 0) -> list[str]:
    seen = [("  " * depth) + str(node.get("name"))]
    for child in node.get("children", []):
        seen.extend(walk_tree(child, depth + 1))
    return seen
