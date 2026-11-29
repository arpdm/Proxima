"""
technology_tree_validator.py

Structural validation for the Technosphere technology tree (architecture
§6.2 catalog conventions): unique ids, required fields present, prerequisite
references resolve within the tree, prerequisite graph is acyclic, and
every `unlock_conditions[*].metric_id` is a known metric id.

Returns a list of human-readable error strings rather than raising, so a
caller can report every problem in a technology tree at once instead of
stopping at the first one.
"""

from __future__ import annotations
from typing import Any, Dict, Iterable, List, Set

_REQUIRED_FIELDS = ("id", "name", "requires", "unlock_conditions")


def validate_technology_tree(tree: List[Dict[str, Any]], known_metric_ids: Iterable[str]) -> List[str]:
    """Validate a technology tree. Returns a list of error strings (empty = valid)."""
    errors: List[str] = []
    known_metric_ids = set(known_metric_ids)

    ids_seen: Set[str] = set()
    for entry in tree:
        entry_id = entry.get("id")
        label = entry_id if entry_id else "<missing id>"

        for field in _REQUIRED_FIELDS:
            if not entry.get(field) and entry.get(field) != []:
                errors.append(f"{label}: missing required field '{field}'")

        if entry_id:
            if entry_id in ids_seen:
                errors.append(f"{entry_id}: duplicate technology id")
            ids_seen.add(entry_id)

        for cond in entry.get("unlock_conditions", []) or []:
            metric_id = cond.get("metric_id")
            if not metric_id:
                errors.append(f"{label}: unlock_condition missing 'metric_id'")
            elif metric_id not in known_metric_ids:
                errors.append(f"{label}: unlock_condition references unknown metric_id '{metric_id}'")

    all_ids = ids_seen
    for entry in tree:
        entry_id = entry.get("id")
        if not entry_id:
            continue
        for req in entry.get("requires", []) or []:
            if req not in all_ids:
                errors.append(f"{entry_id}: requires unknown technology id '{req}'")

    errors.extend(_find_cycles(tree))

    return errors


def _find_cycles(tree: List[Dict[str, Any]]) -> List[str]:
    """DFS cycle detection over the `requires` prerequisite graph."""
    graph: Dict[str, List[str]] = {entry["id"]: entry.get("requires", []) or [] for entry in tree if entry.get("id")}

    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {node: WHITE for node in graph}
    errors: List[str] = []

    def visit(node: str, stack: List[str]) -> bool:
        color[node] = GRAY
        stack.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in color:
                continue  # unknown-id case already reported separately
            if color[neighbor] == GRAY:
                cycle = " -> ".join(stack[stack.index(neighbor):] + [neighbor])
                errors.append(f"cycle detected in 'requires' graph: {cycle}")
                return True
            if color[neighbor] == WHITE:
                if visit(neighbor, stack):
                    return True
        stack.pop()
        color[node] = BLACK
        return False

    for node in list(graph.keys()):
        if color[node] == WHITE:
            visit(node, [])

    return errors
