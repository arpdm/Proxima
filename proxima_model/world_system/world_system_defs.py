"""
definitions.py

PROXIMA LUNAR SIMULATION - MASTER DEFINITIONS

PURPOSE:
========
Centralized global constants, enums, and definitions used across the simulation.
Single source of truth for shared configuration and constants.
Universal definitions that are not sector-specific.
"""

from enum import Enum
from typing import Dict
from dataclasses import dataclass


# =============================================================================
# EVENT BUS EVENT TYPES
# =============================================================================


class EventType(Enum):
    """Standard event types published on the event bus."""

    # Construction events
    CONSTRUCTION_REQUEST = "construction_request"
    MODULE_COMPLETED = "module_completed"
    SHELL_PRODUCED = "shell_produced"

    # Equipment events
    EQUIPMENT_REQUEST = "equipment_request"
    EQUIPMENT_ALLOCATED = "equipment_allocated"
    EQUIPMENT_DELIVERY_CONFIRMED = "equipment_delivery_confirmed"

    # Payload/Transportation events
    PAYLOAD_DELIVERY = "payload_delivered"
    PAYLOAD_REQUEST = "payload_request"
    TRANSPORT_REQUEST = "transport_request"

    # Manufacturing
    RESOURCE_REQUEST = "resource_request"
    RESOURCE_ALLOCATED = "resource_allocated"

    # Technosphere slow loop (architecture §7)
    TECHNOLOGY_UNLOCKED = "technology_unlocked"
    CAPABILITY_CHANGED = "capability_changed"  # reserved for Phase 4, not published yet
    AGE_TRANSITION = "age_transition"  # reserved for Phase 5, not published yet


# =============================================================================
# SIMULATION CONSTANTS
# =============================================================================


FLIGHT_DISTANCE_KM: Dict[tuple[str, str], float] = {
    ("earth", "moon"): 384400.0,
    ("moon", "earth"): 384400.0,
}


@dataclass
class RunnerConfig:
    """Configuration for the ProximaRunner."""

    local_uri: str = "mongodb://localhost:27017"
    hosted_uri: str = None
    host_update_frequency: int = 100
    default_step_delay: float = 0.01
    log_flush_interval: int = 1000  # Flush logs every N steps to manage memory
    experiment = "exp_001"
    # "live": persists to hosted_uri, resumes prior world system state and sol/step count.
    # "test": never persists to hosted_uri, always starts from a fresh world system state and sol/step count of 0.
    run_mode: str = "live"


# ===========================
class SimulationConstants:
    """Global simulation constants."""

    # Time and steps
    DEFAULT_STEP_DELAY_MS = 1000
    DEFAULT_MAX_STEPS = 1000

    # Power
    DEFAULT_POWER_ALLOCATION_MODE = "proportional"
    MIN_POWER_ALLOCATION = 0.0

    # Environment
    DEFAULT_DUST_DECAY_PER_STEP = 0.0

    # Metrics
    METRIC_PRECISION_DECIMALS = 4
    SCORE_MIN = 0.0
    SCORE_MAX = 1.0


# =============================================================================
# CONSTRUCTION SECTOR
# =============================================================================


# =============================================================================
# SECTOR DEFINITIONS
# =============================================================================


class SectorType(Enum):
    """Enumeration of all simulation sectors."""

    ENERGY = "energy"
    SCIENCE = "science"
    MANUFACTURING = "manufacturing"
    EQUIPMENT_MANUFACTURING = "equipment_manufacturing"
    TRANSPORTATION = "transportation"
    CONSTRUCTION = "construction"
    ENVIRONMENT = "environment"
    PERFORMANCE = "performance"


class ResourceType(Enum):
    """Raw/ISRU resource stock keys shared across sectors (manufacturing, transportation, ...)."""

    HE3 = "He3_kg"
    WATER = "H2O_kg"
    REGOLITH = "FeTiO3_kg"


# =============================================================================
# MODULE AND EQUIPMENT DEFINITIONS
# =============================================================================


class ComponentType(Enum):
    """Available component types."""

    POWER_GENERATOR = "power_generator"
    POWER_STORAGE = "power_storage"
    ORBITAL_ROCKET = "orbital_rocket"
    FUEL_GEN = "fuel_gen"
    SCIENCE_ROVER = "science_rover"
    ISRU_ROBOT = "isru_robot"
    PRINTING_ROBOT = "printing_robot"
    ASSEMBLY_ROBOT = "assembly_robot"


class EquipmentType(Enum):
    """Types of equipment used in construction."""

    SCIENCE_ROVER_EQ = "Science_Rover_EQ"
    ENERGY_GENERATOR_EQ = "Energy_Generator_EQ"
    HABITATION_MODULE_EQ = "Habitation_Module_EQ"
    ISRU_ROBOT_EQ = "ISRU_Robot_EQ"
    ROCKET_EQ = "Rocket_EQ"
    PRINTING_ROBOT_EQ = "Printing_Robot_EQ"
    ASSEMBLY_ROBOT_EQ = "Assembly_Robot_EQ"


# Module ID to Equipment Type mapping
MODULE_TO_EQUIPMENT_MAP: Dict[str, str] = {
    "comp_science_rover": EquipmentType.SCIENCE_ROVER_EQ.value,
    "comp_energy_generator": EquipmentType.ENERGY_GENERATOR_EQ.value,
    "comp_habitation_module": EquipmentType.HABITATION_MODULE_EQ.value,
    "comp_isru_robot": EquipmentType.ISRU_ROBOT_EQ.value,
    "comp_rocket": EquipmentType.ROCKET_EQ.value,
    "comp_printing_robot": EquipmentType.PRINTING_ROBOT_EQ.value,
    "comp_assembly_robot": EquipmentType.ASSEMBLY_ROBOT_EQ.value,
}

EQUIPMENT_PAYLOAD_MASS_KG: Dict[str, float] = {
    EquipmentType.SCIENCE_ROVER_EQ.value: 20.0,
    EquipmentType.ENERGY_GENERATOR_EQ.value: 20.0,
    EquipmentType.HABITATION_MODULE_EQ.value: 20.0,
    EquipmentType.ISRU_ROBOT_EQ.value: 20.0,
    EquipmentType.ROCKET_EQ.value: 20.0,
    EquipmentType.PRINTING_ROBOT_EQ.value: 20.0,
    EquipmentType.ASSEMBLY_ROBOT_EQ.value: 20.0,
}

# =============================================================================
# METRIC DEFINITIONS
# =============================================================================


class MetricCategory(Enum):
    """Categories for grouping metrics."""

    ENERGY = "energy"
    SCIENCE = "science"
    MANUFACTURING = "manufacturing"
    CONSTRUCTION = "construction"
    TRANSPORTATION = "transportation"
    ENVIRONMENT = "environment"
    PERFORMANCE = "performance"
    RESOURCES = "resources"


class MetricContributionType(Enum):
    """How a configured metric_contribution entry should be applied."""

    PREDEFINED = "predefined"


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================


def get_equipment_type_for_module(module_id: str) -> str:
    """Get equipment type string for a module ID."""
    return MODULE_TO_EQUIPMENT_MAP.get(module_id, "")


def get_flight_distance_km(origin: str, destination: str) -> float:
    """Return the configured average flight distance between two celestial bodies."""
    try:
        return FLIGHT_DISTANCE_KM[(origin.lower(), destination.lower())]
    except KeyError as exc:
        raise ValueError(f"No flight distance configured between {origin} and {destination}") from exc


def get_payload_unit_mass_kg(payload_type: str) -> float:
    """Return the configured unit mass for an equipment payload item."""
    try:
        return EQUIPMENT_PAYLOAD_MASS_KG[payload_type]
    except KeyError as exc:
        raise ValueError(f"No payload mass configured for {payload_type}") from exc


def calculate_payload_mass_kg(payload: Dict[str, float]) -> float:
    """Calculate total payload mass from kg resources and equipment unit masses."""
    total_mass_kg = 0.0
    for payload_type, quantity in payload.items():
        total_mass_kg += quantity * get_payload_unit_mass_kg(payload_type)
    return total_mass_kg


def extract_module_type_from_id(module_id: str) -> str:
    """Extract module type string from module_id (e.g., 'comp_science_rover' -> 'science_rover')."""
    return module_id.replace("comp_", "")


def get_sector_list() -> list:
    """Return a list of available sectors as SectorType enum members."""
    return [s.value for s in SectorType]
