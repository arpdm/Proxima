"""
Unit tests for PerformanceGoal.critical_value and its use in
EvaluationEngine.calculate_score (Increment 1, step 2).
"""

from proxima_model.policy_engine.metrics import PerformanceGoal
from proxima_model.world_system.evaluation_engine import EvaluationEngine


def _engine_with_goal(goal_dict):
    engine = EvaluationEngine(
        metric_definitions=[{"id": "IND-DUST-COV", "name": "Dust Coverage", "type": "negative"}],
        performance_goals=[goal_dict],
    )
    engine.set_performance_metric("IND-DUST-COV", 0.5)
    return engine


def test_critical_value_defaults_to_none():
    goal = PerformanceGoal(goal_id="g1", name="Goal", metric_id="IND-DUST-COV", target_value=0.3)
    assert goal.critical_value is None


def test_from_dict_and_to_dict_roundtrip_critical_value():
    goal = PerformanceGoal.from_dict(
        {
            "goal_id": "g1",
            "name": "Goal",
            "metric_id": "IND-DUST-COV",
            "target_value": 0.3,
            "critical_value": 0.9,
        }
    )
    assert goal.critical_value == 0.9
    assert goal.to_dict()["critical_value"] == 0.9

    goal_without = PerformanceGoal.from_dict(
        {"goal_id": "g2", "name": "Goal", "metric_id": "IND-DUST-COV", "target_value": 0.3}
    )
    assert goal_without.critical_value is None
    assert goal_without.to_dict()["critical_value"] is None


def test_calculate_score_uses_critical_value_as_baseline_when_set():
    # current=0.5, target=0.3, critical_value=0.9 -> above target, scaled against 0.9 not 0.6
    engine = _engine_with_goal(
        {
            "goal_id": "g1",
            "name": "Goal",
            "metric_id": "IND-DUST-COV",
            "target_value": 0.3,
            "direction": "minimize",
            "critical_value": 0.9,
        }
    )

    score = engine.calculate_score("IND-DUST-COV")

    expected = 1.0 - ((0.5 - 0.3) / (0.9 - 0.3))
    assert score == expected


def test_calculate_score_falls_back_to_2x_target_without_critical_value():
    # current=0.5, target=0.3, no critical_value -> fallback baseline is target*2.0=0.6
    engine = _engine_with_goal(
        {
            "goal_id": "g1",
            "name": "Goal",
            "metric_id": "IND-DUST-COV",
            "target_value": 0.3,
            "direction": "minimize",
        }
    )

    score = engine.calculate_score("IND-DUST-COV")

    expected = 1.0 - ((0.5 - 0.3) / (0.6 - 0.3))
    assert score == expected


def test_calculate_score_zero_when_critical_value_at_or_below_target():
    engine = _engine_with_goal(
        {
            "goal_id": "g1",
            "name": "Goal",
            "metric_id": "IND-DUST-COV",
            "target_value": 0.3,
            "direction": "minimize",
            "critical_value": 0.3,
        }
    )

    assert engine.calculate_score("IND-DUST-COV") == 0.0
