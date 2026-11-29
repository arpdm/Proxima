"""
Integration test for Phase 3 Step D: wiring TechnosphereEngine into
WorldSystem.step()'s slow loop, gated by `technosphere_enabled` and
`technosphere_period_steps`.
"""

from proxima_model.world_system.world_system import WorldSystem


def _config(technosphere_enabled: bool, technosphere_period_steps: int = 1):
    return {
        "hours_per_step": 1,
        "dust_decay_per_step": 0.0,
        "technosphere_enabled": technosphere_enabled,
        "technosphere_period_steps": technosphere_period_steps,
        "agents_config": {
            "energy": {"generators": [], "storages": []},
            "science": {"science_rovers": []},
        },
        "metrics": [{"id": "IND-DUST-COV", "name": "Dust Coverage", "unit": "ratio", "type": "negative"}],
        "goals": {
            "performance_goals": [
                {
                    "goal_id": "g-dust",
                    "name": "Dust",
                    "metric_id": "IND-DUST-COV",
                    "target_value": 0.0,
                    "critical_value": 1.0,
                }
            ]
        },
    }


def test_technosphere_disabled_builds_no_engine():
    world = WorldSystem(_config(technosphere_enabled=False), seed=1)

    assert world.technosphere_engine is None


def test_technosphere_enabled_unlocks_technology_once_dust_crosses_threshold():
    world = WorldSystem(_config(technosphere_enabled=True), seed=1)

    # Push dust past the shipped technology's 0.14 unlock threshold directly.
    # (evaluation_engine.performance_metrics is the source of truth each step -
    # apply_environment_dynamics_model() syncs environment_dynamics FROM it,
    # so injecting state must go through set_performance_metric, not
    # environment_dynamics.set_values() directly.)
    world.evaluation_engine.set_performance_metric("IND-DUST-COV", 0.5)
    world.step()

    assert "dust-sensor-network" in world.technosphere_engine.unlocked_ids


def test_technosphere_period_gate_skips_advance_on_off_steps():
    world = WorldSystem(_config(technosphere_enabled=True, technosphere_period_steps=5), seed=1)

    world.evaluation_engine.set_performance_metric("IND-DUST-COV", 0.5)
    world.step()  # step 1, not a multiple of 5

    assert world.technosphere_engine.unlocked_ids == set()
