# Technosphere Architecture — First Implementation Increment

## Context

`documentation/proxima_technosphere_architecture.md` is a draft architecture for a new
*Technosphere layer* (technology → capability → policy gating, driven by a dust
bottleneck in "Age 1"). It already proposes its own 5-step incremental delivery
table (§10.3) and a Gantt roadmap (§13), but it's explicitly a draft: ten open
decisions are unresolved (§12.3, D1–D10), several sections are design hypotheses
`[H]`, and nothing in `proxima_model/` implements any of it yet.

The ask here is narrower than "build the Technosphere": **decide what to implement
first**, and scope that one piece concretely against the real codebase rather than
the doc's illustrative sketches. The five files the doc's gap analysis (§4.2) and
integration plan (§10.1) depend on — `world_system.py`, `evaluation_engine.py`,
`metrics.py`, `policy_engine.py`, `policy_protocol.py`, `world_system_defs.py` —
were re-read in full to confirm the gaps are real and find the exact seams.

## Why Increment 1 (EnvironmentDynamics + `critical_value`) goes first

The doc's own §10.3 already puts this first; the code confirms why that ordering
is right, not just convenient:

- `world_system.py:57-59` has a literal `# TODO: Create a class for environment
  dynamics as they will grow` next to `self.dust_decay_per_step`. This is the
  one piece of the architecture that's already flagged as unfinished in the
  current code, not hypothetical.
- `evaluation_engine.py`'s `apply_environment_dynamics()` is a single hardcoded
  line: `IND-DUST-COV -= dust_decay_per_step`. There is no generation term, no
  removal term, no mitigation term — confirming gap G4. Per §8.2's proof, with
  only a decay term and no removal (ρ), there is **no in-target equilibrium**;
  dust either decays to the floor or (once sectors start contributing positive
  `IND-DUST-COV` deltas, which they already can via `metric_contributions`)
  saturates. Note: `example_mongo_db/proxima_db.environments.json` actually sets
  `dust_decay_per_step: 0.01` (not the code default of `0.0`), so this isn't a
  purely theoretical defect — it's the live example config's behavior today.
- `metrics.py`'s `PerformanceGoal` dataclass has exactly 5 fields
  (`goal_id, name, metric_id, target_value, direction, weight`) — confirmed no
  `critical_value`, confirming G5/R8. `calculate_score` in `evaluation_engine.py`
  hardcodes `baseline = target * 2.0` as a fallback. Every later piece of the
  architecture that scores bottleneck severity (§7.1's `s_m` formula uses
  `x_c` directly) needs `critical_value` to exist on goals — it's a hard
  prerequisite for Increment 3 (BottleneckEngine), not just nice-to-have.
- Everything downstream (ScienceLedger in #2, catalogs/Bottleneck/Unlock in #3,
  Capability/PolicyGate in #4, AgeEngine in #5) depends on `EnvironmentDynamics`
  existing as the place dust parameters (λ, ρ, m) live (§5.3's module table,
  §8.2). Building any of those first would mean re-opening this file again later.
- It is the lowest-blast-radius change available: additive, satisfies P7
  (feature-flagged, bit-identical when disabled), and doesn't require any of the
  ten open decisions (D1–D10) to be resolved first — D2 (per-asset-class dust
  state) and D9 (metric ID scheme) only matter once more than one dust metric
  exists, which isn't yet the case (`IND-DUST-COV` is the only one confirmed
  in code, per §4.2 G9 / Appendix A.3).

Everything past Increment 1 (ScienceLedger/protected rovers, catalogs, capability
engine, age engine) is explicitly **out of scope** for this pass — each of those
depends on open decisions the user hasn't made yet (D1 science semantics, D2 dust
state shape, D3 slow-loop period, D9 metric IDs). Starting increment 1 doesn't
require those answers; starting increment 2+ would.

## Scope of this increment

1. **New `EnvironmentDynamics` class** — `proxima_model/world_system/environment_dynamics.py`
   (not a new `technosphere_engine/` package yet — no `TechnosphereEngine` exists
   to own it, and per §5.3's module table `EnvironmentDynamics` is a standalone
   supporting model, not part of the slow loop itself).
   - Implements the minimal balance from §8.2:
     `D_{t+1} = clip[(1 - λ - ρ) * D_t + G, 0, 1]`.
   - Ships with `ρ = 0` and no mitigation hook wired to anything yet, so with
     `λ` set from the existing `dust_decay_per_step` config value, behavior is
     bit-identical to today's `apply_environment_dynamics()` for a fixed seed —
     this *is* the acceptance test from §10.3 row 1.
   - Takes over the responsibility currently split between
     `WorldSystem.dust_decay_per_step` and
     `EvaluationEngine.apply_environment_dynamics()`.
2. **`PerformanceGoal.critical_value: Optional[float] = None`** in `metrics.py`,
   threaded through `from_dict`/`to_dict`.
3. **`EvaluationEngine.calculate_score`** uses `goal.critical_value` as the
   minimize-direction baseline when it's set; otherwise keeps the existing
   `target * 2.0` fallback (backward compatible, matches §10.1's row for
   `evaluation_engine.py`).
4. **Wire-up in `world_system.py`**: construct `EnvironmentDynamics` where
   `self.dust_decay_per_step` is read today; call it from `step()` instead of
   passing `dust_decay_per_step` into `evaluation_engine.evaluate()`.
5. **No DB schema or collection changes** — `technologies`/`capabilities`/`ages`
   collections and the `technosphere_enabled` flag belong to later increments
   per §10.1's table; this increment touches no persistence.

Explicitly not touched: `policy_protocol.py`/`policy_engine.py`
(`requires_capability`, `mode` — Increment 4), `science_sector.py`
(`science_by_domain`, protected rovers — Increment 2), `world_system_defs.py`
new `EventType` members (Increment 3+), `world_system_builder.py`.

## Testing note (ground truth, not in the architecture doc)

There is currently **no `tests/` directory and no pytest dependency** in this
repo (`pyproject.toml` has no `[tool.pytest]` section or pytest in
`dependencies`). The architecture doc's test plan (§10.4) assumes a test suite
exists. As part of this increment, add minimal scaffolding rather than skipping
verification:
- Add `pytest` as a dev dependency, create `tests/world_system/`.
- One regression test: build a `WorldSystem` from a fixed config/seed, run N
  steps before/after the refactor, assert `model_metrics["performance"]` is
  bit-identical — this is the literal acceptance test the doc specifies for
  this increment.
- One unit test for `critical_value`: goal with `critical_value` set scores
  differently from the `target*2.0` fallback; goal without it is unaffected.

## Verification

- Run the two new pytest tests.
- Manually run the existing sim entry point (`world-system-beta` /
  `proxima-runner` script from `pyproject.toml`) for a short run using
  `example_mongo_db/proxima_db.environments.json`'s config (`dust_decay_per_step:
  0.01`) and confirm `IND-DUST-COV` trajectory matches pre-change behavior.
