"""
unlock_engine.py

Ranks not-yet-unlocked technologies by bottleneck-directed priority and
evaluates them against an ordered check pipeline (architecture §7.2).

Only a subset of the 8 ordered checks is meaningful at this phase (missing
capability/component/science-ledger/risk/stability models are Phase 4/5
work); the remaining steps are explicit pass-through stubs rather than
silently-skipped checks, so the full pipeline shape is visible and the
unimplemented steps are easy to find later.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import operator

from proxima_model.technosphere_engine.bottleneck_engine import Bottleneck

_OPS = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
}

_MIN_DENOMINATOR = 1e-9


@dataclass
class UnlockResult:
    """Outcome of evaluating one technology against the unlock pipeline."""

    technology_id: str
    passed: bool
    reason: Optional[str] = None
    failed_step: Optional[str] = None


class UnlockEngine:
    """Ranking and ordered-check evaluation for the technology tree (architecture §7.2)."""

    def __init__(self, risk_weight: float = 1.0):
        self._risk_weight = risk_weight

    def rank(
        self,
        tree: List[Dict[str, Any]],
        bottlenecks: Dict[str, Bottleneck],
        unlocked_ids: set,
    ) -> List[Dict[str, Any]]:
        """
        Rank not-yet-unlocked technologies by
        `priority_j = Σ_b B_b e_jb / (cost_j + λ_r risk_j)` (architecture §7.2),
        highest priority first.
        """
        candidates = [entry for entry in tree if entry["id"] not in unlocked_ids]

        ranked = []
        for entry in candidates:
            priority_inputs = entry.get("priority_inputs", {}) or {}
            effort = priority_inputs.get("effort", {}) or {}
            cost = priority_inputs.get("cost", 1.0)
            risk = priority_inputs.get("risk", 0.0)

            numerator = sum(bottleneck.severity * effort.get(metric_id, 1.0) for metric_id, bottleneck in bottlenecks.items())
            denominator = max(cost + self._risk_weight * risk, _MIN_DENOMINATOR)
            priority = numerator / denominator

            ranked.append({"technology_id": entry["id"], "priority": priority, "tech": entry})

        ranked.sort(key=lambda r: r["priority"], reverse=True)
        return ranked

    def evaluate(
        self,
        tech: Dict[str, Any],
        unlocked_ids: set,
        performance_metrics: Dict[str, float],
    ) -> UnlockResult:
        """Evaluate one technology against the ordered unlock-check pipeline (architecture §7.2)."""
        technology_id = tech["id"]

        # 1. already_unlocked
        if technology_id in unlocked_ids:
            return UnlockResult(technology_id, passed=False, reason="technology already unlocked", failed_step="already_unlocked")

        # 2. missing_technology (unsatisfied prerequisite)
        for prereq_id in tech.get("requires", []) or []:
            if prereq_id not in unlocked_ids:
                return UnlockResult(
                    technology_id,
                    passed=False,
                    reason=f"prerequisite '{prereq_id}' is not unlocked",
                    failed_step="missing_technology",
                )

        # 3. capability_maturity — stub, Phase 4 (CapabilityEngine not implemented yet)
        # 4. missing_component — stub, Phase 5

        # 5. metric thresholds (unlock_conditions)
        for condition in tech.get("unlock_conditions", []) or []:
            metric_id = condition["metric_id"]
            op = _OPS[condition["op"]]
            threshold = condition["activate"]

            value = performance_metrics.get(metric_id)
            if value is None:
                return UnlockResult(
                    technology_id,
                    passed=False,
                    reason=f"metric '{metric_id}' has no current value",
                    failed_step="missing_metric_data",
                )

            if not op(value, threshold):
                return UnlockResult(
                    technology_id,
                    passed=False,
                    reason=f"metric '{metric_id}'={value} does not satisfy '{condition['op']} {threshold}'",
                    failed_step="metric_thresholds_not_met",
                )

        # 6. science_availability — stub, Phase 4/5 (ScienceLedger draw-down not wired here yet)
        # 7. risk_projection — stub, Phase 5
        # 8. system_stability — stub, Phase 5

        return UnlockResult(technology_id, passed=True)
