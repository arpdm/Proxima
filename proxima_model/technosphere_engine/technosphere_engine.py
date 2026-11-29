"""
technosphere_engine.py

Orchestrates one slow-loop advancement step (architecture §7.6): refresh
bottleneck severities, derive the protected-fraction gate for the science
sector, rank not-yet-unlocked technologies, and evaluate them in ranked
order until at most one unlocks.

Capability activation (§7.3), policy gating modes (§7.4), and stage/age
transitions (§7.5) are not implemented yet (Phase 4/5) - this engine only
performs the bottleneck -> protected-fraction -> unlock slice of §7.6's
pseudocode.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from proxima_model.technosphere_engine.bottleneck_engine import Bottleneck, BottleneckEngine
from proxima_model.technosphere_engine.unlock_engine import UnlockEngine, UnlockResult
from proxima_model.world_system.evaluation_engine import EvaluationResult
from proxima_model.policy_engine.metrics import PerformanceGoal
from proxima_model.world_system.world_system_defs import EventType


@dataclass
class AdvancementRecord:
    """Outcome of one `TechnosphereEngine.advance()` call."""

    step: int
    evaluations: List[UnlockResult] = field(default_factory=list)
    unlocked_technology_id: Optional[str] = None
    bottlenecks: Dict[str, Bottleneck] = field(default_factory=dict)


class TechnosphereEngine:
    """Owns the technology tree, unlock state, and slow-loop advancement logic."""

    def __init__(
        self,
        technology_tree: List[Dict[str, Any]],
        bottleneck_engine: BottleneckEngine,
        unlock_engine: UnlockEngine,
        event_bus,
        science_sector=None,
        f_max: float = 0.3,
    ):
        self.technology_tree = technology_tree
        self.bottleneck_engine = bottleneck_engine
        self.unlock_engine = unlock_engine
        self.event_bus = event_bus
        self.science_sector = science_sector
        self.f_max = f_max

        self.unlocked_ids: set = set()
        self.log: List[AdvancementRecord] = []

    def advance(
        self,
        step: int,
        evaluation_result: EvaluationResult,
        get_goal: Callable[[str], Optional[PerformanceGoal]],
    ) -> AdvancementRecord:
        """Run one slow-loop advancement: bottlenecks -> protected fraction -> unlock check."""
        bottlenecks = self.bottleneck_engine.update(evaluation_result, get_goal)

        aggregate = self.bottleneck_engine.aggregate()
        protected_fraction = max(0.0, min(self.f_max, aggregate * self.f_max))
        if self.science_sector is not None:
            self.science_sector.set_protected_fraction(protected_fraction)

        ranked = self.unlock_engine.rank(self.technology_tree, bottlenecks, self.unlocked_ids)

        evaluations: List[UnlockResult] = []
        unlocked_technology_id: Optional[str] = None
        for candidate in ranked:
            tech = candidate["tech"]
            result = self.unlock_engine.evaluate(tech, self.unlocked_ids, evaluation_result.performance_metrics)
            evaluations.append(result)
            if result.passed:
                self.unlocked_ids.add(tech["id"])
                unlocked_technology_id = tech["id"]
                self.event_bus.publish(EventType.TECHNOLOGY_UNLOCKED.value, technology_id=tech["id"], step=step)
                break

        record = AdvancementRecord(
            step=step,
            evaluations=evaluations,
            unlocked_technology_id=unlocked_technology_id,
            bottlenecks=bottlenecks,
        )
        self.log.append(record)
        return record
