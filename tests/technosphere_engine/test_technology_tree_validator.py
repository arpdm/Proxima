"""
Tests for the Phase 3 technology tree validator
(architecture §6.2 catalog conventions).
"""

from proxima_model.technosphere_engine.technology_tree import TECHNOLOGY_TREE
from proxima_model.technosphere_engine.technology_tree_validator import validate_technology_tree

KNOWN_METRICS = {"IND-DUST-COV"}


def test_shipped_tree_is_valid():
    errors = validate_technology_tree(TECHNOLOGY_TREE, KNOWN_METRICS)
    assert errors == []


def test_unknown_metric_id_is_rejected():
    tree = [
        {
            "id": "tech-a",
            "name": "Tech A",
            "requires": [],
            "unlock_conditions": [{"metric_id": "SYS-NOT-REAL", "op": ">=", "activate": 1.0}],
        }
    ]
    errors = validate_technology_tree(tree, KNOWN_METRICS)
    assert any("SYS-NOT-REAL" in e for e in errors)


def test_unknown_prerequisite_is_rejected():
    tree = [
        {
            "id": "tech-a",
            "name": "Tech A",
            "requires": ["tech-ghost"],
            "unlock_conditions": [],
        }
    ]
    errors = validate_technology_tree(tree, KNOWN_METRICS)
    assert any("tech-ghost" in e for e in errors)


def test_duplicate_id_is_rejected():
    entry = {
        "id": "tech-a",
        "name": "Tech A",
        "requires": [],
        "unlock_conditions": [],
    }
    errors = validate_technology_tree([entry, dict(entry)], KNOWN_METRICS)
    assert any("duplicate" in e for e in errors)


def test_prerequisite_cycle_is_rejected():
    tree = [
        {
            "id": "tech-a",
            "name": "Tech A",
            "requires": ["tech-b"],
            "unlock_conditions": [],
        },
        {
            "id": "tech-b",
            "name": "Tech B",
            "requires": ["tech-a"],
            "unlock_conditions": [],
        },
    ]
    errors = validate_technology_tree(tree, KNOWN_METRICS)
    assert any("cycle" in e for e in errors)
