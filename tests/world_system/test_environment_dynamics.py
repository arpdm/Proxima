"""
Unit tests for environment_dynamics.py (Increment 1, step 3).

Not yet wired into WorldSystem/EvaluationEngine (that's step 4) - these tests
exercise DustDynamics and the EnvironmentDynamics orchestrator standalone.
"""

import pytest

from proxima_model.world_system.environment_dynamics import DustDynamics, EnvironmentDynamics


class TestDustDynamics:
    def test_decay_only_matches_today_s_apply_environment_dynamics(self):
        # rho=0, G=0: D_{t+1} = (1 - lambda) * D_t
        # D_t=0.5, lambda=0.01 -> 0.5 * 0.99 = 0.495
        dust = DustDynamics(decay_rate=0.01, initial_value=0.5)

        result = dust.step()

        assert result == pytest.approx(0.495)
        assert dust.value == pytest.approx(0.495)

    def test_zero_decay_and_generation_holds_steady(self):
        dust = DustDynamics(decay_rate=0.0, removal_rate=0.0, initial_value=0.3)

        assert dust.step(generation=0.0) == 0.3

    def test_generation_increases_dust(self):
        dust = DustDynamics(decay_rate=0.0, removal_rate=0.0, initial_value=0.2)

        assert dust.step(generation=0.1) == pytest.approx(0.3)

    def test_removal_rate_reduces_dust_faster_than_decay_alone(self):
        dust = DustDynamics(decay_rate=0.0, removal_rate=0.5, initial_value=0.4)

        assert dust.step() == 0.2

    def test_clips_to_upper_bound_one(self):
        dust = DustDynamics(decay_rate=0.0, removal_rate=0.0, initial_value=0.9)

        assert dust.step(generation=0.5) == 1.0

    def test_clips_to_lower_bound_zero(self):
        dust = DustDynamics(decay_rate=1.0, removal_rate=0.0, initial_value=0.1)

        assert dust.step(generation=-0.5) == 0.0

    def test_successive_steps_accumulate_state(self):
        dust = DustDynamics(decay_rate=0.0, removal_rate=0.0, initial_value=0.0)

        values = [dust.step(generation=0.1) for _ in range(3)]

        assert values == pytest.approx([0.1, 0.2, 0.3])


class TestEnvironmentDynamicsOrchestrator:
    def test_from_config_builds_registered_model_types(self):
        env = EnvironmentDynamics.from_config(
            {"IND-DUST-COV": {"type": "dust", "decay_rate": 0.01, "initial_value": 0.5}}
        )

        assert env.values == {"IND-DUST-COV": 0.5}

    def test_from_config_rejects_unknown_model_type(self):
        with pytest.raises(ValueError):
            EnvironmentDynamics.from_config({"IND-THERMAL": {"type": "thermal"}})

    def test_step_dispatches_generation_per_metric_id(self):
        env = EnvironmentDynamics.from_config(
            {
                "IND-DUST-COV": {"type": "dust", "decay_rate": 0.0, "initial_value": 0.2},
            }
        )

        result = env.step({"IND-DUST-COV": 0.1})

        assert result == pytest.approx({"IND-DUST-COV": 0.3})
        assert env.values == pytest.approx({"IND-DUST-COV": 0.3})

    def test_step_defaults_missing_generation_entries_to_zero(self):
        env = EnvironmentDynamics.from_config(
            {"IND-DUST-COV": {"type": "dust", "decay_rate": 0.0, "initial_value": 0.4}}
        )

        result = env.step({})

        assert result == {"IND-DUST-COV": 0.4}

    def test_multiple_models_step_independently(self):
        env = EnvironmentDynamics.from_config(
            {
                "IND-DUST-COV": {"type": "dust", "decay_rate": 0.01, "initial_value": 0.5},
                "IND-DUST-DEP": {"type": "dust", "decay_rate": 0.0, "initial_value": 0.1},
            }
        )

        result = env.step({"IND-DUST-COV": 0.0, "IND-DUST-DEP": 0.05})

        assert result == pytest.approx({"IND-DUST-COV": 0.495, "IND-DUST-DEP": 0.15})
