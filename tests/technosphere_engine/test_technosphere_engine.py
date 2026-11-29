"""
Tests for TechnosphereEngine (architecture §7.6 slow-loop orchestration):
bottleneck -> protected-fraction -> unlock sequencing and the
at-most-one-unlock-per-call invariant.
"""

import pytest
from mesa import Model

from proxima_model.event_engine.event_bus import EventBus
from proxima_model.technosphere_engine.bottleneck_engine import BottleneckDefinition, BottleneckEngine
from proxima_model.technosphere_engine.unlock_engine import UnlockEngine
from proxima_model.technosphere_engine.technosphere_engine import TechnosphereEngine
from proxima_model.world_system.evaluation_engine import EvaluationResult
from proxima_model.policy_engine.metrics import PerformanceGoal
from proxima_model.sphere_engine.science_sector import ScienceSector


class _FakeModel(Model):
    def __init__(self, time_scale: float = 1):
        super().__init__()
        self.time_scale = time_scale


def _result(dust_value: float) -> EvaluationResult:
    return EvaluationResult(performance_metrics={"IND-DUST-COV": dust_value}, scores={}, aggregated_contributions={})


def _get_goal(metric_id: str):
    if metric_id == "IND-DUST-COV":
        return PerformanceGoal(goal_id="g", name="g", metric_id="IND-DUST-COV", target_value=0.0, critical_value=1.0)
    return None


def _tree(*entries):
    return list(entries)


def _tech(tech_id, threshold):
    return {
        "id": tech_id,
        "name": tech_id,
        "requires": [],
        "unlock_conditions": [{"metric_id": "IND-DUST-COV", "op": ">=", "activate": threshold}],
    }


def _engine(tree, science_sector=None):
    return TechnosphereEngine(
        technology_tree=tree,
        bottleneck_engine=BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")]),
        unlock_engine=UnlockEngine(),
        event_bus=EventBus(),
        science_sector=science_sector,
    )


def test_advance_unlocks_technology_once_threshold_crossed():
    tree = _tree(_tech("dust-sensor-network", 0.14))
    engine = _engine(tree)

    before = engine.advance(step=1, evaluation_result=_result(0.1), get_goal=_get_goal)
    assert before.unlocked_technology_id is None

    after = engine.advance(step=2, evaluation_result=_result(0.5), get_goal=_get_goal)
    assert after.unlocked_technology_id == "dust-sensor-network"
    assert "dust-sensor-network" in engine.unlocked_ids


def test_advance_does_not_reunlock_already_unlocked_technology():
    tree = _tree(_tech("dust-sensor-network", 0.14))
    engine = _engine(tree)

    engine.advance(step=1, evaluation_result=_result(0.5), get_goal=_get_goal)
    second = engine.advance(step=2, evaluation_result=_result(0.5), get_goal=_get_goal)

    assert second.unlocked_technology_id is None


def test_advance_unlocks_at_most_one_technology_per_call():
    tree = _tree(_tech("tech-a", 0.1), _tech("tech-b", 0.1))
    engine = _engine(tree)

    record = engine.advance(step=1, evaluation_result=_result(0.5), get_goal=_get_goal)

    assert record.unlocked_technology_id in {"tech-a", "tech-b"}
    assert len(engine.unlocked_ids) == 1


def test_advance_publishes_technology_unlocked_event():
    tree = _tree(_tech("dust-sensor-network", 0.14))
    event_bus = EventBus()
    received = []
    event_bus.subscribe("technology_unlocked", lambda **kwargs: received.append(kwargs))

    engine = TechnosphereEngine(
        technology_tree=tree,
        bottleneck_engine=BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")]),
        unlock_engine=UnlockEngine(),
        event_bus=event_bus,
    )

    engine.advance(step=5, evaluation_result=_result(0.5), get_goal=_get_goal)

    assert received == [{"technology_id": "dust-sensor-network", "step": 5}]


def test_advance_sets_protected_fraction_on_science_sector():
    science_sector = ScienceSector(_FakeModel(), {"science_rovers": [], "science_domains": {}}, EventBus())
    tree = _tree(_tech("dust-sensor-network", 0.14))
    engine = _engine(tree, science_sector=science_sector)

    # severity = (1.0 - 0.0) / (1.0 - 0.0) = 1.0 -> protected_fraction = 1.0 * f_max (default 0.3)
    engine.advance(step=1, evaluation_result=_result(1.0), get_goal=_get_goal)

    assert science_sector._config.protected_fraction == pytest.approx(0.3)
