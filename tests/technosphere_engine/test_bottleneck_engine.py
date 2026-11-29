"""
Tests for BottleneckEngine (architecture §7.1): severity formula, hysteresis,
and the weighted aggregate.
"""

import pytest

from proxima_model.technosphere_engine.bottleneck_engine import BottleneckDefinition, BottleneckEngine
from proxima_model.world_system.evaluation_engine import EvaluationResult
from proxima_model.policy_engine.metrics import PerformanceGoal


def _result(metric_id: str, value: float) -> EvaluationResult:
    return EvaluationResult(performance_metrics={metric_id: value}, scores={}, aggregated_contributions={})


def _goal(metric_id: str, target: float, critical: float) -> PerformanceGoal:
    return PerformanceGoal(
        goal_id=f"goal-{metric_id}",
        name=metric_id,
        metric_id=metric_id,
        target_value=target,
        critical_value=critical,
    )


def test_severity_at_target_is_zero():
    engine = BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")])
    goal = _goal("IND-DUST-COV", target=0.2, critical=0.4)

    bottlenecks = engine.update(_result("IND-DUST-COV", 0.2), lambda _: goal)

    assert bottlenecks["IND-DUST-COV"].severity == 0.0


def test_severity_interior_value():
    engine = BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")])
    goal = _goal("IND-DUST-COV", target=0.2, critical=0.4)

    bottlenecks = engine.update(_result("IND-DUST-COV", 0.3), lambda _: goal)

    assert bottlenecks["IND-DUST-COV"].severity == pytest.approx(0.5)


def test_severity_clips_above_critical():
    engine = BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")])
    goal = _goal("IND-DUST-COV", target=0.2, critical=0.4)

    bottlenecks = engine.update(_result("IND-DUST-COV", 10.0), lambda _: goal)

    assert bottlenecks["IND-DUST-COV"].severity == 1.0


def test_severity_clips_below_target():
    engine = BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")])
    goal = _goal("IND-DUST-COV", target=0.2, critical=0.4)

    bottlenecks = engine.update(_result("IND-DUST-COV", 0.0), lambda _: goal)

    assert bottlenecks["IND-DUST-COV"].severity == 0.0


def test_missing_critical_value_is_skipped_not_crashed():
    engine = BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")])
    goal = PerformanceGoal(goal_id="g", name="g", metric_id="IND-DUST-COV", target_value=0.2)

    bottlenecks = engine.update(_result("IND-DUST-COV", 0.3), lambda _: goal)

    assert bottlenecks == {}


def test_hysteresis_activates_at_b_on_and_releases_at_b_off():
    definition = BottleneckDefinition(metric_id="IND-DUST-COV", b_on=0.6, b_off=0.3)
    engine = BottleneckEngine([definition])
    goal = _goal("IND-DUST-COV", target=0.0, critical=1.0)

    # severity 0.5 is between b_off and b_on: stays inactive (never crossed b_on yet)
    bottlenecks = engine.update(_result("IND-DUST-COV", 0.5), lambda _: goal)
    assert bottlenecks["IND-DUST-COV"].active is False

    # severity 0.7 crosses b_on: activates
    bottlenecks = engine.update(_result("IND-DUST-COV", 0.7), lambda _: goal)
    assert bottlenecks["IND-DUST-COV"].active is True

    # severity drops to 0.4, still above b_off: stays active
    bottlenecks = engine.update(_result("IND-DUST-COV", 0.4), lambda _: goal)
    assert bottlenecks["IND-DUST-COV"].active is True

    # severity drops to 0.2, below b_off: releases
    bottlenecks = engine.update(_result("IND-DUST-COV", 0.2), lambda _: goal)
    assert bottlenecks["IND-DUST-COV"].active is False


def test_aggregate_is_weighted_mean_of_last_update():
    engine = BottleneckEngine(
        [
            BottleneckDefinition(metric_id="IND-DUST-COV", weight=1.0),
            BottleneckDefinition(metric_id="SYS-OTHER", weight=3.0),
        ]
    )
    goals = {
        "IND-DUST-COV": _goal("IND-DUST-COV", target=0.0, critical=1.0),
        "SYS-OTHER": _goal("SYS-OTHER", target=0.0, critical=1.0),
    }
    result = EvaluationResult(
        performance_metrics={"IND-DUST-COV": 1.0, "SYS-OTHER": 0.0},
        scores={},
        aggregated_contributions={},
    )

    engine.update(result, lambda metric_id: goals[metric_id])

    # (1*1.0 + 3*0.0) / (1+3) = 0.25
    assert engine.aggregate() == pytest.approx(0.25)


def test_aggregate_with_no_prior_update_is_zero():
    engine = BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")])
    assert engine.aggregate() == 0.0


def test_invalid_hysteresis_band_rejected():
    try:
        BottleneckDefinition(metric_id="IND-DUST-COV", b_on=0.3, b_off=0.5)
        assert False, "expected ValueError"
    except ValueError:
        pass
