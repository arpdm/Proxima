"""
manufacturing_sector.py

PROXIMA LUNAR SIMULATION - MANUFACTURING SECTOR MANAGER

PURPOSE:
========
The ManufacturingSector manages all In-Situ Resource Utilization (ISRU) operations on the lunar base.
It orchestrates unified ISRU robots to produce essential resources (He3, metals, water, etc.)
based on dynamic priority systems and available power budgets.

CORE ALGORITHMS:
===============
1) Each managed stock has a target band [min, max] from config.
2) At each step, compute deficiency = max(0, min_target - current_stock).
3) Choose tasks whose primary output stocks have the largest deficiencies.
4) Assign robots to tasks based on priority and availability.
5) Execute operations and process stock flows atomically.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Tuple, Optional
from proxima_model.components.isru import ISRUAgent, ISRUMode, ISRUStatus
from proxima_model.world_system.world_system_defs import EventType, MetricContributionType, ResourceType

import random  # Added for probabilistic throttling
import threading
import logging

logger = logging.getLogger(__name__)


class TaskType(Enum):
    """Available manufacturing tasks."""

    HE3 = auto()
    WATER = auto()
    REGOLITH = auto()


class SectorState(Enum):
    """Manufacturing sector operational states."""

    ACTIVE = auto()
    INACTIVE = auto()
    THROTTLED = auto()


@dataclass
class BufferTarget:
    """Resource buffer target configuration."""

    min: float = 0.0
    max: float = 100.0

    def __post_init__(self):
        if self.min < 0 or self.max < 0:
            raise ValueError("Buffer targets must be non-negative")
        if self.min > self.max:
            raise ValueError("Min target cannot exceed max target")


@dataclass
class TaskDefinition:
    """Definition of a manufacturing task."""

    task_type: TaskType
    primary_output: str = ""
    isru_mode: Optional[ISRUMode] = None


@dataclass
class StockFlow:
    """Represents a resource flow transaction."""

    source_component: str
    consumed: Dict[str, float] = field(default_factory=dict)
    generated: Dict[str, float] = field(default_factory=dict)
    allocated: Dict[str, Tuple[str, float]] = field(default_factory=dict)


@dataclass
class ManufacturingMetrics:
    """Manufacturing sector metrics."""

    power_demand: float = 0.0
    power_consumed: float = 0.0
    active_operations: int = 0
    operational_robots: int = 0
    total_robots: int = 0
    sector_state: SectorState = SectorState.ACTIVE
    stocks: Dict[str, float] = field(default_factory=dict)
    metric_contributions: Dict[str, float] = field(default_factory=dict)


@dataclass
class ResourceRequest:
    """Represents a resource request from another sector."""

    requesting_sector: str
    resource: str
    amount: float

    def __post_init__(self):
        """Validate request after initialization."""
        if self.amount <= 0:
            raise ValueError("Request amount must be positive")
        if not self.resource:
            raise ValueError("Resource cannot be empty")


class ManufacturingSector:
    """Manages ISRU operations, resource stocks, and manufacturing processes."""

    # Default task definitions for easy expansion
    DEFAULT_TASKS = {
        TaskType.HE3: TaskDefinition(TaskType.HE3, ResourceType.HE3.value, ISRUMode.HE3_GENERATION),
        TaskType.WATER: TaskDefinition(TaskType.WATER, ResourceType.WATER.value, ISRUMode.ICE_EXTRACTION),
        TaskType.REGOLITH: TaskDefinition(TaskType.REGOLITH, ResourceType.REGOLITH.value, ISRUMode.REGOLITH_EXTRACTION),
    }

    # Default buffer targets
    DEFAULT_BUFFER_TARGETS = {
        ResourceType.HE3.value: BufferTarget(min=20.0, max=300.0),
        ResourceType.WATER.value: BufferTarget(min=2.0, max=10.0),
        ResourceType.REGOLITH.value: BufferTarget(min=20.0, max=100.0),
    }

    def __init__(self, model, config, event_bus):
        """Initialize manufacturing sector with agents and resource stocks."""

        self.model = model
        self.config = config
        self.event_bus = event_bus

        # Thread safety for shared state
        self._lock = threading.Lock()

        # Agent collections
        self.isru_robots: List[ISRUAgent] = []  # Unified ISRU robots list

        # Operation state
        self.sector_state = SectorState.ACTIVE
        self.robot_throttle = 0.0  # Renamed from extractor_throttle
        self.pending_stock_flows: List[StockFlow] = []
        self._last_planned_step: Optional[int] = None
        self._execution_order: List[ISRUAgent] = []

        # Metrics tracking
        self._current_metrics = ManufacturingMetrics()
        self.total_power_consumed = 0.0

        # Initialize resource stocks
        self.stocks: Dict[str, float] = {
            ResourceType.WATER.value: 0.0,
            ResourceType.REGOLITH.value: 0.0,
            ResourceType.HE3.value: 0.0,
            **config.get("initial_stocks", {}),
        }

        # Initialize buffer targets
        self.buffer_targets: Dict[str, BufferTarget] = self._initialize_buffer_targets(config)

        # Initialize task definitions (allow config overrides)
        self.task_definitions: Dict[TaskType, TaskDefinition] = {
            **self.DEFAULT_TASKS,
            **self._load_task_definitions(config),
        }

        self._initialize_agents(config)

        # Change buffer to list of ResourceRequest objects
        self._resource_request_buffer: List[ResourceRequest] = []

        # Subscribe to events
        self.event_bus.subscribe(EventType.RESOURCE_REQUEST.value, self.handle_resource_request)

        # Hydrate from latest_state if provided
        latest_state_mfg = config.get("latest_state") if isinstance(config, dict) else None
        if latest_state_mfg:
            self._apply_latest_state(latest_state_mfg)

    def _initialize_buffer_targets(self, config: dict) -> Dict[str, BufferTarget]:
        """Initialize buffer targets from configuration."""
        targets = self.DEFAULT_BUFFER_TARGETS.copy()

        # Override with config values
        config_targets = config.get("buffer_targets", {})
        for resource, target_config in config_targets.items():
            if isinstance(target_config, dict):
                targets[resource] = BufferTarget(min=target_config.get("min", 0.0), max=target_config.get("max", 100.0))

        return targets

    def _load_task_definitions(self, config: dict) -> Dict[TaskType, TaskDefinition]:
        """Load custom task definitions from config."""
        custom_tasks = {}
        for task_config in config.get("custom_tasks", []):
            try:
                task_type = TaskType[task_config["name"].upper()]
                isru_mode_name = task_config.get("isru_mode")
                custom_tasks[task_type] = TaskDefinition(
                    task_type=task_type,
                    primary_output=task_config.get("primary_output", ""),
                    isru_mode=ISRUMode[isru_mode_name.upper()] if isru_mode_name else None,
                )
            except (KeyError, ValueError):
                continue  # Skip invalid tasks
        return custom_tasks

    def _initialize_agents(self, config: dict):
        """Initialize ISRU agents from configuration."""
        self._manufacturing_config = config.get("isru_robots", [])

        for agent_cfg in self._manufacturing_config:
            quantity = agent_cfg.get("quantity", 1)
            agent_config = agent_cfg.get("config", {})
            for _ in range(quantity):
                robot = ISRUAgent(self.model, agent_config)
                self.isru_robots.append(robot)

    def handle_resource_request(self, requesting_sector: str, resource: str, amount: float):
        """Buffer resource request events to process with stock flows."""
        with self._lock:
            try:
                request = ResourceRequest(requesting_sector=requesting_sector, resource=resource, amount=amount)
                self._resource_request_buffer.append(request)
                logger.info(f"Buffered resource request: {requesting_sector} requesting {amount:.2f} kg of {resource}")
            except ValueError as e:
                logger.error(f"Invalid resource request: {e}")

    def _process_buffered_resource_requests(self):
        """Process buffered resource requests and integrate with stock flows."""

        with self._lock:
            # Requests are only reflected in self.stocks once process_all_stock_flows()
            # runs later this step, so track a local ledger here - otherwise multiple
            # requests for the same resource in this pass would each be checked against
            # the same un-decremented stock and could collectively over-allocate it.
            available_by_resource: Dict[str, float] = {}

            i = 0
            while i < len(self._resource_request_buffer):
                request = self._resource_request_buffer[i]
                if request.resource not in available_by_resource:
                    available_by_resource[request.resource] = self.stocks.get(request.resource, 0.0)
                available_amount = available_by_resource[request.resource]

                if available_amount >= request.amount:
                    # Create a stock flow for the resource allocation
                    allocated_resources = {request.resource: (request.requesting_sector, request.amount)}
                    self.add_stock_flow(
                        source_component="Resource_Allocation",
                        consumed={request.resource: request.amount},
                        allocated=allocated_resources,
                    )

                    logger.info(
                        f"Queued resource allocation: {request.amount:.2f} kg of {request.resource} to {request.requesting_sector}"
                    )

                    available_by_resource[request.resource] -= request.amount
                    del self._resource_request_buffer[i]

                else:

                    logger.info(
                        f"Insufficient {request.resource}: requested {request.amount:.2f} kg, available {available_amount:.2f} kg"
                    )
                    i += 1  # Move to next request

    def add_stock_flow(
        self,
        source_component: str,
        consumed: Optional[Dict[str, float]] = None,
        generated: Optional[Dict[str, float]] = None,
        allocated: Optional[Dict[str, Tuple[str, float]]] = None,
    ) -> None:
        """Add a stock flow transaction to pending queue."""

        flow = StockFlow(
            source_component=source_component,
            consumed=consumed or {},
            generated=generated or {},
            allocated=allocated or {},
        )

        self.pending_stock_flows.append(flow)

    def process_all_stock_flows(self) -> Dict[str, Dict[str, float]]:
        """Process all pending stock flows atomically."""

        with self._lock:
            if not self.pending_stock_flows:
                return {"consumed": {}, "generated": {}, "allocated": {}}

            total_consumed = {}
            total_generated = {}
            total_allocated = {}

            # Process all flows atomically
            for flow in self.pending_stock_flows:
                # Apply consumption
                for resource, amount in flow.consumed.items():
                    if resource in self.stocks:
                        self.stocks[resource] = max(0.0, self.stocks[resource] - amount)
                        total_consumed[resource] = total_consumed.get(resource, 0.0) + amount

                # Apply generation
                for resource, amount in flow.generated.items():
                    self.stocks[resource] = self.stocks.get(resource, 0.0) + amount
                    total_generated[resource] = total_generated.get(resource, 0.0) + amount

                # Process resource allocations and publish events
                for resource, (recipient_sector, amount) in flow.allocated.items():
                    total_allocated[resource] = total_allocated.get(resource, 0.0) + amount

                    # Publish the allocation event
                    self.event_bus.publish(
                        EventType.RESOURCE_ALLOCATED.value,
                        recipient_sector=recipient_sector,
                        resource=resource,
                        amount=amount,
                    )
                    logger.info(
                        f"Allocated {amount:.2f} kg of {resource} to {recipient_sector}. Remaining: {self.stocks[resource]:.2f} kg"
                    )

            # Clear processed flows
            self.pending_stock_flows.clear()
            return {"consumed": total_consumed, "generated": total_generated, "allocated": total_allocated}

    def _calculate_task_priorities(self) -> List[Tuple[TaskType, float]]:
        """Calculate task priorities based on resource deficiencies.

        Returns (task, deficiency) pairs sorted by deficiency descending, so
        callers can both order tasks by urgency and size how many robots each
        one deserves.
        """

        deficiencies = []

        for task_def in self.task_definitions.values():
            if not task_def.primary_output:
                continue

            target = self.buffer_targets.get(task_def.primary_output)
            if not target:
                continue

            current_stock = self.stocks.get(task_def.primary_output, 0.0)
            deficiency = max(0.0, target.min - current_stock)

            if deficiency > 0:
                deficiencies.append((task_def.task_type, deficiency))

        return sorted(deficiencies, key=lambda x: -x[1])

    def _allocate_task_slots(self, priority_tasks: List[Tuple[TaskType, float]], robot_count: int) -> Dict[TaskType, int]:
        """Split available robots across tasks proportionally to deficiency magnitude.

        Uses the largest-remainder method so slot counts are whole numbers that
        sum to exactly robot_count, with any leftover going to the most urgent
        (highest fractional remainder) tasks first.
        """

        total_deficiency = sum(deficiency for _, deficiency in priority_tasks)
        if total_deficiency <= 0 or robot_count <= 0:
            return {}

        raw_shares = {task: (deficiency / total_deficiency) * robot_count for task, deficiency in priority_tasks}
        slots = {task: int(share) for task, share in raw_shares.items()}

        remainder = robot_count - sum(slots.values())
        by_remainder = sorted(raw_shares, key=lambda task: raw_shares[task] - slots[task], reverse=True)
        for task in by_remainder:
            if remainder <= 0:
                break
            slots[task] += 1
            remainder -= 1

        return slots

    def _assign_agents_to_tasks(self, priority_tasks: List[Tuple[TaskType, float]]):
        """Assign ISRU robots to tasks based on priority, slot count, and robot capability."""

        for robot in self.isru_robots:
            robot.set_operational_mode("INACTIVE")

        self._execution_order = list(self.isru_robots)

        if not priority_tasks or not self.isru_robots:
            return

        slots = self._allocate_task_slots(priority_tasks, len(self.isru_robots))

        available_robots = list(self.isru_robots)
        assigned_robots: List[ISRUAgent] = []

        for task_type, _ in priority_tasks:
            task_def = self.task_definitions.get(task_type)
            isru_mode = task_def.isru_mode if task_def else None
            if isru_mode is None:
                continue

            remaining_slots = slots.get(task_type, 0)
            still_available = []
            for robot in available_robots:
                if remaining_slots > 0 and isru_mode.value in robot.config.isru_modes:
                    robot.set_operational_mode(isru_mode.value)
                    assigned_robots.append(robot)
                    remaining_slots -= 1
                else:
                    still_available.append(robot)
            available_robots = still_available

        # Run assigned robots in priority order first, so a power shortfall
        # throttles the least urgent tasks rather than whichever robot happens
        # to come first in self.isru_robots.
        self._execution_order = assigned_robots + available_robots

    def set_throttle_factor(self, throttle_value: float):
        """Set throttle factor for robot operations (0.0 to 1.0)."""
        self.robot_throttle = max(0.0, min(1.0, throttle_value))  # Clamp to 0-1
        logger.info(f"Manufacturing sector throttle factor set to: {self.robot_throttle}")

    def _apply_latest_state(self, m_state: Dict[str, any]) -> None:
        """Restore key manufacturing state from latest_state snapshot."""

        try:
            state_name = m_state.get("sector_state")
            if state_name and state_name in SectorState.__members__:
                self.sector_state = SectorState[state_name]
        except Exception:
            pass

        try:
            self.robot_throttle = float(m_state.get("robot_throttle", self.robot_throttle))
        except Exception:
            pass

        stocks_dict = m_state.get("stocks")
        if isinstance(stocks_dict, dict):
            self.stocks.update({k: float(v) for k, v in stocks_dict.items()})
        else:
            flattened = {
                k.replace("stock_", ""): float(v)
                for k, v in m_state.items()
                if isinstance(k, str) and k.startswith("stock_")
            }
            if flattened:
                self.stocks.update(flattened)

        # Optional: restore buffered resource requests if present
        buffered = m_state.get("resource_requests")
        if isinstance(buffered, list):
            restored: List[ResourceRequest] = []
            for req in buffered:
                try:
                    restored.append(
                        ResourceRequest(
                            requesting_sector=req.get("requesting_sector", ""),
                            resource=req.get("resource", ""),
                            amount=float(req.get("amount", 0)),
                        )
                    )
                except Exception:
                    continue
            if restored:
                self._resource_request_buffer = restored

        # If saved robot count exceeds current, top up agents from base config (matches science sector pattern)
        try:
            saved_total = int(m_state.get("total_robots", 0))
            missing = saved_total - len(self.isru_robots)
            if missing > 0 and self._manufacturing_config:
                base_cfg = self._manufacturing_config[0]
                agent_config = base_cfg.get("config", {})
                for _ in range(missing):
                    self.isru_robots.append(ISRUAgent(self.model, agent_config))
        except Exception:
            pass

    def _plan_task_assignment(self) -> None:
        """Assign robots to tasks based on current deficiencies, once per model step.

        world_system.py calls get_power_demand() for every sector before calling any
        sector's step(), so planning has to happen here rather than in step() -
        otherwise the demand reported for allocation reflects last step's assignment
        instead of the one that will actually run this step.
        """
        current_step = self.model.steps
        if self._last_planned_step == current_step:
            return

        priority_tasks = self._calculate_task_priorities()
        self._assign_agents_to_tasks(priority_tasks)
        self._last_planned_step = current_step

    def get_power_demand(self) -> float:
        """Calculate total power demand from all ISRU operations."""

        if self.sector_state == SectorState.INACTIVE:
            return 0.0

        self._plan_task_assignment()
        return sum(robot.get_power_demand() for robot in self.isru_robots)

    def step(self, allocated_power: float) -> float:
        """Execute manufacturing operations for one simulation step."""

        self._current_metrics = ManufacturingMetrics()
        self._current_metrics.total_robots = len(self.isru_robots)

        # Process buffered resource requests first
        self._process_buffered_resource_requests()

        if allocated_power <= 0 or self.sector_state == SectorState.INACTIVE:
            self._set_all_agents_inactive()
            return allocated_power

        # Task assignment normally already happened in get_power_demand() this step;
        # this only does real work if step() is called standalone (e.g. tests).
        self._plan_task_assignment()

        remaining_power = allocated_power

        # Execute ISRU robot operations with probabilistic throttling, in priority
        # order so a power shortfall throttles the least urgent tasks first.
        for robot in self._execution_order:

            # Probabilistic throttling: skip robot with probability = robot_throttle
            if random.random() < self.robot_throttle:
                robot.status = ISRUStatus.THROTTLED
                logger.debug(f"Robot: THROTTLED (skipped this step)")
                continue

            power_demand = robot.get_power_demand()
            if power_demand > 0 and remaining_power >= power_demand:
                generated, consumed, used_power = robot.perform_operation(power_demand, self.stocks)

                if generated or consumed:
                    self.add_stock_flow("ISRU_Robot", consumed, generated)

                remaining_power -= used_power
                self._current_metrics.power_consumed += used_power

                if used_power > 0:
                    self._current_metrics.operational_robots += 1
                    logger.debug(f"Robot: OPERATIONAL - used {used_power:.2f} kW")
                else:
                    robot.status = ISRUStatus.INACTIVE

        # Process all stock flows atomically
        self.process_all_stock_flows()

        # Update total metrics
        self.total_power_consumed += self._current_metrics.power_consumed
        self._current_metrics.active_operations = self._current_metrics.operational_robots
        return remaining_power

    def _set_all_agents_inactive(self):
        """Set all agents to inactive mode."""
        for robot in self.isru_robots:
            robot.set_operational_mode("INACTIVE")

    def get_stocks(self) -> Dict[str, float]:
        """Return current resource stocks (read-only copy)."""

        with self._lock:
            return self.stocks.copy()

    def set_buffer_targets(self, targets: Dict[str, Dict[str, float]]):
        """Update buffer targets dynamically."""

        for resource, target_config in targets.items():
            if isinstance(target_config, dict):
                self.buffer_targets[resource] = BufferTarget(
                    min=target_config.get("min", 0.0), max=target_config.get("max", 100.0)
                )

    def _create_metric_map(self):
        """
        Create a map of metric IDs and their corresponding values.
        Only contributes metrics if robots actually operated in this step.

        Returns:
            dict: A dictionary where keys are metric IDs and values are their contributions.
        """

        metric_map = {}
        if not self._manufacturing_config:
            return metric_map

        contributions_cfg = self._manufacturing_config[0].get("metric_contributions", [])

        for contrib in contributions_cfg:

            metric_id = contrib.get("metric_id")
            value = float(contrib.get("contribution_value", 0.0))
            contribution_type = contrib.get("contribution_type")

            if metric_id and contribution_type == MetricContributionType.PREDEFINED.value:
                operational_count = sum(1 for r in self.isru_robots if r.status == ISRUStatus.OPERATIONAL)
                # Note: Decay is already scaled by time_scale, contributions use base rates
                metric_map[metric_id] = operational_count * value

        return metric_map

    def get_metrics(self) -> Dict:
        """Return comprehensive manufacturing sector metrics."""

        with self._lock:
            return {
                "power_demand": self.get_power_demand(),
                "power_consumed": self._current_metrics.power_consumed,
                "active_operations": self._current_metrics.active_operations,
                "operational_robots": self._current_metrics.operational_robots,
                "total_robots": len(self.isru_robots),
                "sector_state": self.sector_state.name,
                "stocks": self.stocks.copy(),
                "robot_throttle": self.robot_throttle,
                "resource_requests": [
                    {
                        "requesting_sector": r.requesting_sector,
                        "resource": r.resource,
                        "amount": r.amount,
                    }
                    for r in self._resource_request_buffer
                ],
                **{f"stock_{k}": v for k, v in self.stocks.items()},
                "metric_contributions": self._create_metric_map(),
            }
