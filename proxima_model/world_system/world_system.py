"""
world_system.py

PROXIMA LUNAR SIMULATION - WORLD SYSTEM ORCHESTRATOR
"""

from __future__ import annotations
from typing import Dict, Any, Optional
import logging

from mesa import Model
from proxima_model.sphere_engine.sector_factory import SectorFactory
from proxima_model.policy_engine.policy_engine import PolicyEngine
from proxima_model.world_system.evaluation_engine import EvaluationEngine
from proxima_model.world_system.environment_dynamics import EnvironmentDynamics
from proxima_model.event_engine.event_bus import EventBus
from proxima_model.technosphere_engine.bottleneck_engine import BottleneckDefinition, BottleneckEngine
from proxima_model.technosphere_engine.unlock_engine import UnlockEngine
from proxima_model.technosphere_engine.technosphere_engine import TechnosphereEngine
from proxima_model.technosphere_engine.technology_tree import TECHNOLOGY_TREE

logger = logging.getLogger(__name__)


class WorldSystem(Model):
    """Central orchestrator for the Proxima lunar base simulation."""

    def __init__(self, config: Dict[str, Any], seed: Optional[int] = None):
        """
        Initialize world system with configuration.

        Args:
            config: World system configuration dictionary
            seed: Random seed for Mesa model
        """
        super().__init__(seed=seed)

        self.config = config
        self.running = True
        self.time_scale = self.config.get("hours_per_step", 1)  # Hours per timestep

        logger.info(f"Time Scale is set to {self.time_scale} hours/step")

        # Initialize event bus and sectors
        self.event_bus = EventBus()
        self.sectors: Dict[str, Any] = {}
        self._initialize_sectors()

        # Initialize evaluation engine
        goals_cfg = self.config.get("goals", {}) or {}
        performance_goals_data = goals_cfg.get("performance_goals", []) or []
        metric_defs_data = self.config.get("metrics", [])

        self.evaluation_engine = EvaluationEngine(
            metric_definitions=metric_defs_data,
            performance_goals=performance_goals_data,
        )

        # Model-wide metrics collection
        self.model_metrics: Dict[str, Any] = {"environment": {"step": 0}}

        # Environment dynamics
        self.dust_decay_per_step = float(self.config.get("dust_decay_per_step", 0.0))

        # `technosphere_enabled=False` (default) preserves the exact legacy flat
        # dust-decay subtraction in EvaluationEngine.evaluate(). When True, the
        # proportional EnvironmentDynamics balance model (§8.2) is used instead -
        # these are NOT numerically equivalent once dust accrues, so this is
        # intentionally opt-in rather than a transparent refactor.
        self.technosphere_enabled = bool(self.config.get("technosphere_enabled", False))
        self.environment_dynamics: Optional[EnvironmentDynamics] = None
        self.technosphere_engine: Optional[TechnosphereEngine] = None
        if self.technosphere_enabled:
            #TODO: we need to make this dynamic
            self.environment_dynamics = EnvironmentDynamics.from_config(
                {
                    "IND-DUST-COV": {
                        "type": "dust",
                        "decay_rate": self.dust_decay_per_step,
                        "removal_rate": 0.0,
                        "initial_value": 0.0,
                    }
                }
            )
            self.technosphere_period_steps = int(self.config.get("technosphere_period_steps", 24))
            science_sector = self.sectors.get("science")
            if science_sector is None:
                logger.warning("⚠️  No science sector configured; TechnosphereEngine will not gate protected fraction")
            self.technosphere_engine = TechnosphereEngine(
                technology_tree=TECHNOLOGY_TREE,
                bottleneck_engine=BottleneckEngine([BottleneckDefinition(metric_id="IND-DUST-COV")]),
                unlock_engine=UnlockEngine(),
                event_bus=self.event_bus,
                science_sector=science_sector,
                f_max=float(self.config.get("technosphere_f_max", 0.3)),
            )

        # Initialize policy engine (uses evaluation engine internally)
        self.policy = PolicyEngine(self)

    def _initialize_sectors(self) -> None:
        """Initialize all sectors dynamically using the factory."""
        agents_config = self.config.get("agents_config", {})

        for sector_name, sector_config in agents_config.items():
            try:
                # Use the factory to create the sector
                sector = SectorFactory.create_sector(sector_name, self, sector_config, self.event_bus)
                self.sectors[sector_name] = sector
                logger.info(f"✅ Initialized {sector_name} sector via factory")
            except Exception as e:
                logger.error(f"⚠️  Failed to initialize {sector_name} sector: {e}")

    def _get_power_consumers(self) -> Dict[str, Any]:
        """Get sectors that can consume power."""
        return {
            name: sector
            for name, sector in self.sectors.items()
            if name != "energy" and hasattr(sector, "get_power_demand")
        }

    def _collect_sector_metrics(self) -> Dict[str, Dict[str, Any]]:
        """Collect metrics from all sectors."""
        sector_metrics = {}

        for sector_name, sector in self.sectors.items():
            if hasattr(sector, "get_metrics"):
                sector_metrics[sector_name] = sector.get_metrics()

        return sector_metrics

    def step(self) -> None:
        """Execute a single simulation step with dynamic sector handling."""

        # Get power-consuming sectors
        power_consumers = self._get_power_consumers()

        # Collect power demands
        sector_demands = {name: max(0.0, float(sector.get_power_demand())) for name, sector in power_consumers.items()}

        # Allocate power via energy sector
        energy_sector = self.sectors.get("energy")
        sector_allocations = energy_sector.allocate_power(sector_demands) if energy_sector else {}

        # Step each sector with its allocation
        for name, sector in power_consumers.items():
            alloc = sector_allocations.get(name, 0.0)
            if hasattr(sector, "step"):
                sector.step(alloc)

        # Collect metrics from all sectors
        sector_metrics = self._collect_sector_metrics()

        # Store sector metrics
        self.model_metrics = {"environment": {"step": self.steps}, **sector_metrics}

        # 1. Evaluate metrics using evaluation engine
        # TODO: dust_decay_per_step is only consumed by the legacy flat-decay
        # path in EvaluationEngine.evaluate() (used when environment_dynamics
        # is None, i.e. technosphere_enabled=False). Once the technosphere
        # model is the default/only path, drop dust_decay_per_step here and
        # from EvaluationEngine.evaluate()/apply_environment_dynamics() entirely.
        evaluation_result = self.evaluation_engine.evaluate(
            sector_metrics=sector_metrics,
            dust_decay_per_step=self.dust_decay_per_step,
            environment_dynamics=self.environment_dynamics,
        )

        # Add performance data to model metrics
        self.model_metrics["performance"] = {
            "metrics": evaluation_result.performance_metrics,
            "scores": evaluation_result.scores,
        }

        # 2. Apply policies using the complete evaluation result
        self.policy.apply_policies(evaluation_result)

        # 3. Advance the technosphere slow loop (bottlenecks -> protected fraction -> unlock)
        if self.technosphere_enabled and self.technosphere_engine is not None:
            if self.steps % self.technosphere_period_steps == 0:
                self.technosphere_engine.advance(self.steps, evaluation_result, self.evaluation_engine.get_goal)
