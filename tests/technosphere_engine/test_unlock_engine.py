"""
Tests for UnlockEngine (architecture §7.2): ranking priority and the
implemented subset of the ordered unlock-check pipeline.
"""

from proxima_model.technosphere_engine.unlock_engine import UnlockEngine
from proxima_model.technosphere_engine.bottleneck_engine import Bottleneck


def _tech(**overrides):
    tech = {
        "id": "tech-a",
        "name": "Tech A",
        "requires": [],
        "unlock_conditions": [{"metric_id": "IND-DUST-COV", "op": ">=", "activate": 0.5}],
    }
    tech.update(overrides)
    return tech


def test_rank_orders_by_priority_descending():
    engine = UnlockEngine()
    bottlenecks = {"IND-DUST-COV": Bottleneck(metric_id="IND-DUST-COV", severity=1.0, active=True)}

    cheap = _tech(id="cheap", priority_inputs={"cost": 1.0, "risk": 0.0})
    expensive = _tech(id="expensive", priority_inputs={"cost": 10.0, "risk": 0.0})

    ranked = engine.rank([cheap, expensive], bottlenecks, unlocked_ids=set())

    assert [r["technology_id"] for r in ranked] == ["cheap", "expensive"]


def test_rank_excludes_already_unlocked():
    engine = UnlockEngine()
    bottlenecks = {"IND-DUST-COV": Bottleneck(metric_id="IND-DUST-COV", severity=1.0, active=True)}

    ranked = engine.rank([_tech(id="tech-a")], bottlenecks, unlocked_ids={"tech-a"})

    assert ranked == []


def test_rank_defaults_effort_cost_risk_when_absent():
    engine = UnlockEngine()
    bottlenecks = {"IND-DUST-COV": Bottleneck(metric_id="IND-DUST-COV", severity=0.5, active=False)}

    ranked = engine.rank([_tech(id="tech-a")], bottlenecks, unlocked_ids=set())

    assert ranked[0]["priority"] == 0.5  # (0.5 * 1.0) / (1.0 + 1.0*0.0)


def test_evaluate_already_unlocked_fails():
    engine = UnlockEngine()
    result = engine.evaluate(_tech(), unlocked_ids={"tech-a"}, performance_metrics={})

    assert result.passed is False
    assert result.failed_step == "already_unlocked"


def test_evaluate_missing_prerequisite_fails():
    engine = UnlockEngine()
    tech = _tech(requires=["tech-ghost"])

    result = engine.evaluate(tech, unlocked_ids=set(), performance_metrics={"IND-DUST-COV": 1.0})

    assert result.passed is False
    assert result.failed_step == "missing_technology"


def test_evaluate_missing_metric_data_fails():
    engine = UnlockEngine()

    result = engine.evaluate(_tech(), unlocked_ids=set(), performance_metrics={})

    assert result.passed is False
    assert result.failed_step == "missing_metric_data"


def test_evaluate_metric_threshold_not_met_fails():
    engine = UnlockEngine()

    result = engine.evaluate(_tech(), unlocked_ids=set(), performance_metrics={"IND-DUST-COV": 0.1})

    assert result.passed is False
    assert result.failed_step == "metric_thresholds_not_met"


def test_evaluate_passes_when_prerequisites_and_thresholds_met():
    engine = UnlockEngine()
    tech = _tech(requires=["tech-prereq"])

    result = engine.evaluate(tech, unlocked_ids={"tech-prereq"}, performance_metrics={"IND-DUST-COV": 0.6})

    assert result.passed is True
    assert result.failed_step is None
