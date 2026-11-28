"""
Baseline regression test for WorldSystem.

Locks in today's behavior (dust decay applied as a flat per-step subtraction via
EvaluationEngine.apply_environment_dynamics, driven by WorldSystem.dust_decay_per_step)
before Increment 1 extracts this into an EnvironmentDynamics class. The expected
values here were captured from a run of the current code and must stay bit-identical
once the refactor lands.
"""

import pytest

from proxima_model.world_system.world_system import WorldSystem


def _baseline_config():
    return {
        "hours_per_step": 1,
        "dust_decay_per_step": 0.01,
        "agents_config": {
            "energy": {"generators": [], "storages": []},
            "science": {"science_rovers": []},
        },
        "metrics": [
            {"id": "IND-DUST-COV", "name": "Dust Coverage", "unit": "ratio", "type": "negative"},
        ],
        "goals": {
            "performance_goals": [
                {
                    "goal_id": "goal_dust_cov",
                    "name": "Minimize Dust Coverage",
                    "metric_id": "IND-DUST-COV",
                    "target_value": 0.3,
                    "direction": "minimize",
                    "weight": 1.0,
                },
            ],
        },
    }


def _run_steps(n_steps: int, seed: int = 42):
    world = WorldSystem(_baseline_config(), seed=seed)
    history = []
    for _ in range(n_steps):
        world.step()
        history.append(
            {
                "step": world.model_metrics["environment"]["step"],
                "performance_metrics": dict(world.model_metrics["performance"]["metrics"]),
                "scores": {
                    metric_id: score["score"] for metric_id, score in world.model_metrics["performance"]["scores"].items()
                },
            }
        )
    return history


def test_baseline_dust_decay_trajectory_is_stable():
    """IND-DUST-COV starts at 0.0 and the current apply_environment_dynamics()
    floors it at 0.0 (max(0.0, current - decay)), so it never goes negative."""
    history = _run_steps(5)

    assert [step["performance_metrics"]["IND-DUST-COV"] for step in history] == [0.0, 0.0, 0.0, 0.0, 0.0]
    assert [step["scores"]["IND-DUST-COV"] for step in history] == [1.0, 1.0, 1.0, 1.0, 1.0]


def test_baseline_run_is_deterministic_for_fixed_seed():
    """Same config + seed must reproduce the exact same metrics trajectory."""
    first = _run_steps(10, seed=7)
    second = _run_steps(10, seed=7)

    assert first == second
