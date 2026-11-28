"""
Integration test for Increment 1, Step 4: wiring EnvironmentDynamics into
WorldSystem/EvaluationEngine behind the `technosphere_enabled` flag.

`technosphere_enabled=False` (default, tested in test_world_system_baseline.py)
must stay bit-identical to pre-Increment-1 behavior. These tests cover the
opt-in `technosphere_enabled=True` path, which intentionally uses the
proportional dust balance (§8.2) instead of the legacy flat subtraction.
"""

import pytest

from proxima_model.world_system.world_system import WorldSystem


def _config(technosphere_enabled: bool):
    return {
        "hours_per_step": 1,
        "dust_decay_per_step": 0.01,
        "technosphere_enabled": technosphere_enabled,
        "agents_config": {
            "energy": {"generators": [], "storages": []},
            "science": {"science_rovers": []},
        },
        "metrics": [{"id": "IND-DUST-COV", "name": "Dust Coverage", "unit": "ratio", "type": "negative"}],
        "goals": {"performance_goals": []},
    }


def test_flag_off_builds_no_environment_dynamics():
    world = WorldSystem(_config(technosphere_enabled=False), seed=1)

    assert world.technosphere_enabled is False
    assert world.environment_dynamics is None


def test_flag_on_builds_environment_dynamics_for_dust():
    world = WorldSystem(_config(technosphere_enabled=True), seed=1)

    assert world.technosphere_enabled is True
    assert world.environment_dynamics is not None
    assert world.environment_dynamics.values == {"IND-DUST-COV": 0.0}


def test_flag_on_and_off_match_at_zero_dust():
    # Both paths floor out at 0.0 with no contributions, so the trivial zero-dust
    # case can't distinguish flat-subtraction from proportional decay.
    world_off = WorldSystem(_config(technosphere_enabled=False), seed=3)
    world_on = WorldSystem(_config(technosphere_enabled=True), seed=3)

    for _ in range(5):
        world_off.step()
        world_on.step()

    assert world_off.model_metrics["performance"]["metrics"]["IND-DUST-COV"] == 0.0
    assert world_on.model_metrics["performance"]["metrics"]["IND-DUST-COV"] == 0.0


def test_proportional_model_diverges_from_legacy_once_dust_is_nonzero():
    """
    Directly exercises EvaluationEngine.evaluate() with a nonzero starting dust
    value to make the intentional divergence explicit: legacy subtracts a flat
    amount, the technosphere path decays proportionally.
    """
    from proxima_model.world_system.evaluation_engine import EvaluationEngine
    from proxima_model.world_system.environment_dynamics import EnvironmentDynamics

    legacy_engine = EvaluationEngine(metric_definitions=[], performance_goals=[])
    legacy_engine.set_performance_metric("IND-DUST-COV", 0.5)
    legacy_result = legacy_engine.evaluate(sector_metrics={}, dust_decay_per_step=0.01)

    technosphere_engine = EvaluationEngine(metric_definitions=[], performance_goals=[])
    technosphere_engine.set_performance_metric("IND-DUST-COV", 0.5)
    env_dynamics = EnvironmentDynamics.from_config(
        {"IND-DUST-COV": {"type": "dust", "decay_rate": 0.01, "removal_rate": 0.0}}
    )
    technosphere_result = technosphere_engine.evaluate(sector_metrics={}, environment_dynamics=env_dynamics)

    # Legacy: 0.5 - 0.01 = 0.49 (flat)
    assert legacy_result.performance_metrics["IND-DUST-COV"] == pytest.approx(0.49)
    # Technosphere: (1 - 0.01) * 0.5 = 0.495 (proportional)
    assert technosphere_result.performance_metrics["IND-DUST-COV"] == pytest.approx(0.495)
    assert legacy_result.performance_metrics["IND-DUST-COV"] != technosphere_result.performance_metrics["IND-DUST-COV"]
