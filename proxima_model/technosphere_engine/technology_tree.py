"""
technology_tree.py

Static technology tree for the Technosphere slow loop (Phase 3,
architecture doc §6.2/Appendix A.3). Not DB-backed yet — that lands in
Phase 5 alongside the `technologies` collection.

Each entry is a plain dict matching a trimmed subset of Appendix A's
Technology JSON schema. Fields actually read by `UnlockEngine`/`BottleneckEngine`
at this phase:

- id, name: identity
- requires: list of prerequisite technology ids (acyclicity checked by
  `technology_tree_validator.validate_technology_tree`)
- unlock_conditions: list of {"metric_id", "op", "activate"} predicates,
  all of which must hold for the technology to unlock
- priority_inputs: optional {"effort": {metric_id: e_jb}, "cost": float,
  "risk": float} used by `UnlockEngine.rank`; missing sub-fields default to
  1 effort per active bottleneck, cost=1, risk=0
- effects: declared parameter effects (architecture §7.3); not yet applied
  to any state — `CapabilityEngine` (Phase 4) is what consumes this field.
"""
#TODO: Move to Actual Mongo DB

from __future__ import annotations
from typing import Any, Dict, List

TECHNOLOGY_TREE: List[Dict[str, Any]] = [
    {
        "id": "dust-sensor-network",
        "name": "Dust Sensor Network",
        "requires": [],
        "unlock_conditions": [
            {"metric_id": "IND-DUST-COV", "op": ">=", "activate": 0.14},
        ],
        "priority_inputs": {
            "effort": {"IND-DUST-COV": 1.0},
            "cost": 1.0,
            "risk": 0.0,
        },
        "effects": [
            {"parameter": "dust_removal_rate", "combine": "sum", "delta": 0.0},
        ],
    },
]
