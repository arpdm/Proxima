"""
environment_dynamics.py

Supporting models for environment state (architecture doc §8.2, §5.3's module
table). Not yet wired into WorldSystem/EvaluationEngine - that's Increment 1
Step 4.

Each environmental factor (dust, thermal, ...) is its own small model class.
`EnvironmentDynamics` is a thin orchestrator holding one model per metric_id
and dispatching `step()`/`values` across all of them. Adding a new factor
means writing a new model class and registering it in `MODEL_TYPES` - no
changes to existing models or to the orchestrator itself.
"""

from __future__ import annotations
from typing import Any, Dict, Optional


class DustDynamics:
    """
    Linear decay/removal/generation balance for a single dust-coverage-like state
    (architecture §8.2):

        D_{t+1} = clip[(1 - lambda - rho) * D_t + G, 0, 1]

    where:
        lambda (decay_rate)   - passive dust decay per step (today's dust_decay_per_step)
        rho (removal_rate)    - active removal/mitigation term; 0.0 until a mitigation
                                capability exists to drive it (post-Increment-1)
        G (generation)        - per-step dust generation, supplied by the caller
                                (e.g. aggregated sector metric contributions)
    """

    def __init__(self, decay_rate: float = 0.0, removal_rate: float = 0.0, initial_value: float = 0.0):
        self.decay_rate = float(decay_rate)
        self.removal_rate = float(removal_rate)
        self.value = float(initial_value)

    def step(self, generation: float = 0.0) -> float:
        """Advance the balance by one step and return the new (clipped) value."""
        new_value = (1.0 - self.decay_rate - self.removal_rate) * self.value + float(generation)
        self.value = min(1.0, max(0.0, new_value))
        return self.value


# Registry of known per-factor model types, keyed by the "type" field used in
# EnvironmentDynamics.from_config(). Add an entry here when a new environmental
# factor (e.g. thermal) gets its own model class.
MODEL_TYPES: Dict[str, type] = {
    "dust": DustDynamics,
}


class EnvironmentDynamics:
    """Orchestrates independent environment state models, one per metric_id."""

    def __init__(self, models: Dict[str, Any]):
        """
        Args:
            models: Mapping of metric_id -> model instance (e.g. {"IND-DUST-COV": DustDynamics(...)}).
        """
        self._models = models

    @classmethod
    def from_config(cls, config: Dict[str, Dict[str, Any]]) -> "EnvironmentDynamics":
        """
        Build from a config dict shaped as:

            {
                "IND-DUST-COV": {"type": "dust", "decay_rate": 0.01, "removal_rate": 0.0},
                ...
            }

        Raises:
            ValueError: If a model's "type" isn't registered in MODEL_TYPES.
        """
        models: Dict[str, Any] = {}
        for metric_id, model_cfg in config.items():
            model_type = model_cfg.get("type", "dust")
            model_cls = MODEL_TYPES.get(model_type)
            if model_cls is None:
                raise ValueError(f"Unknown environment dynamics model type: {model_type}")
            kwargs = {k: v for k, v in model_cfg.items() if k != "type"}
            models[metric_id] = model_cls(**kwargs)
        return cls(models)

    def step(self, generation: Optional[Dict[str, float]] = None) -> Dict[str, float]:
        """
        Advance every model by one step.

        Args:
            generation: Mapping of metric_id -> generation term for this step.
                Metric IDs with no entry default to 0.0 generation.

        Returns:
            Mapping of metric_id -> updated value for every registered model.
        """
        generation = generation or {}
        return {metric_id: model.step(generation.get(metric_id, 0.0)) for metric_id, model in self._models.items()}

    @property
    def values(self) -> Dict[str, float]:
        """Current value of every registered model, without stepping."""
        return {metric_id: model.value for metric_id, model in self._models.items()}

    def set_values(self, values: Dict[str, float]) -> None:
        """
        Overwrite the current value of registered models in place.

        Used to sync external state (e.g. sector metric contributions already
        applied elsewhere) into the models before stepping them.

        Args:
            values: Mapping of metric_id -> value. Unknown metric_ids are ignored.
        """
        for metric_id, value in values.items():
            if metric_id in self._models:
                self._models[metric_id].value = float(value)
