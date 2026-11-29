"""
Tests for Increment 2: ScienceLedger, set_protected_fraction, and
science_by_domain (architecture §7.1, §8.1).
"""

import random

import pytest
from mesa import Model

from proxima_model.event_engine.event_bus import EventBus
from proxima_model.sphere_engine.science_sector import ScienceLedger, ScienceSector


class _FakeModel(Model):
    """Minimal Mesa Model stand-in: ScienceRover/ScienceSector only read
    `time_scale` and `steps` (Mesa's own `Model.__init__` provides `steps`
    and agent registration)."""

    def __init__(self, time_scale: float = 1):
        super().__init__()
        self.time_scale = time_scale


def _rover_config(quantity: int, science_generation: float = 1.0, domain: str = "general"):
    return {
        "quantity": quantity,
        "config": {
            "science_generation": science_generation,
            "power_usage_kWh": 0.0,
            "battery_capacity_kWh": 1_000_000.0,
            "current_battery_kWh": 1_000_000.0,
            "science_domain": domain,
        },
    }


def _build_sector(model, rover_config, science_domains=None, throttle_factor=0.0):
    config = {
        "science_rovers": [rover_config],
        "science_domains": science_domains or {},
    }
    sector = ScienceSector(model, config, EventBus())
    sector.set_throttle_factor(throttle_factor)
    return sector


# --- ScienceLedger unit tests (pure math, no stochastic behavior) ----------


def test_ledger_defaults_to_pure_accumulation():
    ledger = ScienceLedger()
    ledger.ingest({"general": 2.0})
    ledger.ingest({"general": 3.0})
    assert ledger.values == {"general": 5.0}


def test_ledger_applies_per_domain_decay_and_efficiency():
    ledger = ScienceLedger({"dust_mitigation": {"decay_rate": 0.1, "efficiency": 2.0}})
    first = ledger.ingest({"dust_mitigation": 10.0})
    assert first["dust_mitigation"] == pytest.approx(20.0)  # 0*(1-0.1) + 2.0*10.0

    second = ledger.ingest({"dust_mitigation": 0.0})
    assert second["dust_mitigation"] == pytest.approx(18.0)  # 20*(1-0.1) + 0


def test_ledger_tracks_domains_independently():
    ledger = ScienceLedger({"a": {"decay_rate": 1.0}})  # fully decays each step
    ledger.ingest({"a": 5.0, "b": 5.0})
    ledger.ingest({"a": 5.0, "b": 5.0})
    assert ledger.values["a"] == pytest.approx(5.0)  # decays to 0 before adding
    assert ledger.values["b"] == pytest.approx(10.0)  # no decay configured


# --- ScienceSector acceptance test (§10.3 row 2) ----------------------------


def test_f_zero_matches_pre_increment_behavior():
    """With f=0 (default, or explicitly set), science output is identical to
    never having called set_protected_fraction at all."""

    model_a = _FakeModel()
    random.seed(42)
    sector_a = _build_sector(model_a, _rover_config(quantity=10), throttle_factor=0.6)
    totals_a = []
    for _ in range(50):
        sector_a.step(available_power=1_000_000.0)
        totals_a.append(sector_a._config.total_science_cumulative)
        model_a.steps += 1

    model_b = _FakeModel()
    random.seed(42)
    sector_b = _build_sector(model_b, _rover_config(quantity=10), throttle_factor=0.6)
    sector_b.set_protected_fraction(0.0)
    totals_b = []
    for _ in range(50):
        sector_b.step(available_power=1_000_000.0)
        totals_b.append(sector_b._config.total_science_cumulative)
        model_b.steps += 1

    assert totals_a == totals_b
    assert all(r.protected is False for r in sector_a.science_rovers)
    assert all(r.protected is False for r in sector_b.science_rovers)


def test_protected_fraction_matches_8_1_fixed_point():
    """With f>0 and a nonzero per-domain decay rate, the ledger's steady-state
    value converges to S_d* = eta*pi*r_eff/delta (architecture §8.1), with
    pi=1 (single domain, no directed allocation yet - that's Phase 3) and
    r_eff = r*(1 - theta*(1-f))."""

    total_rovers = 20
    science_generation = 1.0
    theta = 0.5
    f = 0.4
    decay_rate = 0.05

    model = _FakeModel()
    random.seed(7)
    sector = _build_sector(
        model,
        _rover_config(quantity=total_rovers, science_generation=science_generation, domain="dust_mitigation"),
        science_domains={"dust_mitigation": {"decay_rate": decay_rate}},
        throttle_factor=theta,
    )
    sector.set_protected_fraction(f)

    protected_count = round(f * total_rovers)
    assert protected_count == sum(1 for r in sector.science_rovers if r.protected)

    for _ in range(3000):
        sector.step(available_power=1_000_000.0)
        model.steps += 1

    r = total_rovers * science_generation
    r_eff = r * (1 - theta * (1 - f))
    expected_fixed_point = r_eff / decay_rate

    actual = sector.ledger.values["dust_mitigation"]
    assert actual == pytest.approx(expected_fixed_point, rel=0.15)


def test_science_by_domain_metric_sums_to_total_with_single_domain():
    model = _FakeModel()
    random.seed(3)
    sector = _build_sector(model, _rover_config(quantity=5), throttle_factor=0.0)

    for _ in range(10):
        sector.step(available_power=1_000_000.0)
        model.steps += 1

    metrics = sector.get_metrics()
    assert metrics["science_by_domain"]["general"] == pytest.approx(metrics["total_science_cumulative"])


def test_default_science_domain_is_general_when_unconfigured():
    model = _FakeModel()
    config = {
        "science_rovers": [
            {
                "quantity": 1,
                "config": {
                    "science_generation": 1.0,
                    "power_usage_kWh": 0.0,
                    "battery_capacity_kWh": 1000.0,
                    "current_battery_kWh": 1000.0,
                },
            }
        ],
    }
    sector = ScienceSector(model, config, EventBus())
    assert sector.science_rovers[0].science_domain == "general"
