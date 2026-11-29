"""Translate measured performance shortfalls into technosphere bottlenecks.

The bottleneck engine identifies which monitored constraints need attention
and how severe they are. It reads evaluated metric values and their goals;
it does not change physical state, apply policies, allocate research, or
unlock technologies. Its outputs provide constraint signals for advancement
and research decisions.

Each metric is normalized between its target (severity zero) and critical
limit (severity one), with results clipped to that range. Separate activation
and clearing thresholds provide hysteresis: a bottleneck retains its active
state between the thresholds instead of switching at every small fluctuation.
A weighted mean summarizes the latest available severities, including metrics
that have not crossed their activation threshold.

See "Bottlenecks and research direction" in
documentation/proxima_technosphere_architecture.md for the target design.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

import logging

from proxima_model.world_system.evaluation_engine import EvaluationResult
from proxima_model.policy_engine.metrics import PerformanceGoal

logger = logging.getLogger(__name__)


@dataclass
class BottleneckDefinition:
    """Select a metric and configure its aggregation weight and hysteresis.

    ``b_on`` activates the bottleneck at or above that severity; ``b_off``
    clears it at or below that severity. Only ``b_off < b_on`` is validated
    here. Callers should supply thresholds in [0, 1] and nonnegative weights.
    This weight controls aggregation independently of the goal's own weight.
    """

    metric_id: str
    weight: float = 1.0
    b_on: float = 0.5
    b_off: float = 0.3

    def __post_init__(self):
        """Validate hysteresis band."""
        if self.b_off >= self.b_on:
            raise ValueError("b_off must be strictly less than b_on for hysteresis to have an effect")


@dataclass
class Bottleneck:
    """Latest severity and hysteresis state for a successfully evaluated metric.

    Severity measures distance from the target toward the critical limit.
    ``active`` records whether intervention is indicated by the configured
    hysteresis thresholds; it does not mean the critical limit was reached.
    """

    metric_id: str
    severity: float
    active: bool


class BottleneckEngine:
    """Maintain per-metric constraint severity and activation state.

    For observation x, target T, and critical limit C, severity is
    ``clip((x - T) / (C - T), 0, 1)``. Configure C above T for a minimize
    goal and below T for a maximize goal. The same expression handles both
    orientations; the engine does not inspect or validate goal direction.

    All metrics start inactive. Updates retain activation history for
    hysteresis while replacing the latest set of available results. The
    aggregate is ``sum(weight * severity) / sum(weight)`` over that set,
    not a separate bottleneck with its own activation state.
    """

    def __init__(self, definitions: List[BottleneckDefinition]):
        self._definitions = definitions
        self._active: Dict[str, bool] = {d.metric_id: False for d in definitions}
        self._last: Dict[str, Bottleneck] = {}

    def update(
        self,
        evaluation_result: EvaluationResult,
        get_goal: Callable[[str], Optional[PerformanceGoal]],
    ) -> Dict[str, Bottleneck]:
        """Evaluate configured metrics and return states keyed by metric ID.

        ``evaluation_result`` supplies measured values; ``get_goal`` resolves
        each metric's target and critical limit. Inactive metrics activate
        at severity >= b_on, and active metrics clear at severity <= b_off.
        Values between those thresholds preserve the previous active state.

        Missing values, goals, or critical limits, and equal target/critical
        values, are logged and omitted from this result and its aggregate.
        Their previous activation state is retained for a later valid update;
        missing data is not interpreted as recovery.
        """
        bottlenecks: Dict[str, Bottleneck] = {}

        for definition in self._definitions:
            metric_id = definition.metric_id
            x_m = evaluation_result.performance_metrics.get(metric_id)
            goal = get_goal(metric_id)

            if x_m is None or goal is None or goal.critical_value is None:
                logger.warning(
                    f"⚠️  Bottleneck '{metric_id}' skipped: missing metric value, goal, or critical_value"
                )
                continue

            x_t = goal.target_value
            x_c = goal.critical_value
            if x_c == x_t:
                logger.warning(f"⚠️  Bottleneck '{metric_id}' skipped: critical_value equals target_value")
                continue

            severity = (x_m - x_t) / (x_c - x_t)
            severity = max(0.0, min(1.0, severity))

            active = self._active[metric_id]
            if not active and severity >= definition.b_on:
                active = True
            elif active and severity <= definition.b_off:
                active = False
            self._active[metric_id] = active

            bottlenecks[metric_id] = Bottleneck(metric_id=metric_id, severity=severity, active=active)

        self._last = bottlenecks
        return bottlenecks

    def aggregate(self) -> float:
        """Return weighted severity across the latest available results.

        Both active and inactive metrics contribute. Skipped metrics do not
        contribute to either the numerator or denominator. Return zero when
        no results exist or their weights sum to zero; this fallback does not
        establish that every monitored constraint is healthy.
        """
        if not self._last:
            return 0.0

        total_weight = 0.0
        weighted_sum = 0.0
        for definition in self._definitions:
            bottleneck = self._last.get(definition.metric_id)
            if bottleneck is None:
                continue
            weighted_sum += definition.weight * bottleneck.severity
            total_weight += definition.weight

        if total_weight == 0.0:
            return 0.0
        return weighted_sum / total_weight
