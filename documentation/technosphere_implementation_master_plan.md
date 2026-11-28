# Technosphere Implementation — Master Phased Plan

**Status:** Draft | **Source:** `documentation/proxima_technosphere_architecture.md` (Draft v0.1)

This is the high-level roadmap only — a map of phases and what each one builds,
not an implementation-ready spec. Each phase gets its own detailed plan doc when
it's about to start, following the pattern of
[`technosphere_implementation_plan_increment_1.md`](./technosphere_implementation_plan_increment_1.md)
(scope, exact files, acceptance test, verification steps).

## Why this ordering

The architecture doc's own incremental delivery table (§10.3) and roadmap (§13)
already sequence the work; this master plan mirrors that sequence but names the
concrete engines/modules from §5.2–§5.3 so each phase is traceable to a specific
piece of the target architecture, not just a label. Every phase is additive and
flag-gated (`technosphere_enabled=False` reproduces today's behavior exactly —
P7, §5.1), so stopping after any phase leaves a working system.

Ten open decisions are listed in §12.3 (D1–D10). Phases 0–1 don't need any of
them resolved. Phase 2 onward increasingly depends on D1 (science semantics),
D2 (dust state shape), D3 (slow-loop period), D9 (metric ID scheme), and D10
(protected fraction) — these should be revisited explicitly before Phase 2 work
is scoped in detail.

## Phase map

| Phase | Architecture doc ref | New module(s) (§5.3) | What it builds | Depends on |
|---|---|---|---|---|
| **0 — Decisions** | §12.3 | — | Resolve/confirm D1–D10 enough to unblock Phase 2+ (D9 metric scheme and D2 dust-state shape matter most) | Nothing — can run in parallel with Phase 1 |
| **1 — Foundations** | §10.3 #1 | `EnvironmentDynamics`; `critical_value` on `PerformanceGoal` | Extracts the existing dust-decay TODO into a real dynamics model (§8.2) with a removal term hook; adds the `critical_value` goal field needed for bottleneck severity later | None (detailed plan already written) |
| **2 — Science ledger** | §10.3 #2 | `ScienceLedger` (inside `science_sector.py` first, per §10.1's lower-risk path) | Typed per-domain science with decay (§8.1); `set_protected_fraction()` so bottleneck-directed research can be exempted from the dust throttle, breaking the research-poverty trap (loop R1, §5.5) | Phase 1 (`critical_value` not required, but dust bottleneck severity from Phase 1/3 informs protected-fraction sizing); D1, D10 |
| **3 — Slow loop core** | §10.3 #3 | New `proxima_model/technosphere_engine/` package: `TechnosphereEngine`, `BottleneckEngine`, `UnlockEngine`, `catalog.py` + validator | Introduces the slow loop itself (§5.2, §5.4), running every *N* steps after the fast loop. Derives bottleneck severity from metrics (§7.1) instead of hand-decremented values (fixes R3). Ships exactly one technology catalog entry (dust sensor network) end-to-end through the unlock pipeline (§7.2) | Phases 1–2; D2, D3, D9 |
| **4 — Capability + policy gating** | §10.3 #4 | `CapabilityEngine`, `PolicyGate`; extend `policy_protocol.py`/`policy_engine.py` with `requires_capability` and `mode` | Capability activation with hysteresis (§7.3); policies become capability-gated and support `auto`/`manual`/`advisory` modes (§7.4) instead of always-on. First real capability + policy pair: dust-aware routing | Phase 3; resolves G2 from the gap analysis |
| **5 — Age 1 content + transitions** | §10.3 #5 | `AgeEngine`; landing-pad and EDS technologies/capabilities; `world_system_builder.py` persistence for `latest_state.technosphere` | Completes the Stage 0→6 ladder (§9.2–§9.4): landing pads, electrostatic dust mitigation, stage/age dwell-time transitions. Golden-path scenario reaches Stage 6 and closes Age 1 (§9.5, D5) | Phase 4; needs `technologies`/`capabilities`/`ages`/`advancement_log` collections (§6.2) |
| **6 — Network + growth models** | §5.3, §8.3–§8.4 | `InteractionNetwork`, `GrowthModel` | Weighted flow graph over sectors (centrality, brittleness, community detection) and logistic stock growth with the dust-coupled carrying-capacity constraint. Supporting models, not required for Age 1 to close, but needed for the full §11 validation/experiment suite (E4, E7, E8) | Phase 5 (reuses the technosphere state and catalogs it produces) |
| **7 — Validation, UI, docs** | §10.4, §11, §10.1 (`visualizer_engine/`, `documentation/`) | — | Full test plan (catalog/unit/property/scenario/regression/numerical), the experiment suite (§11.1 E1–E9), a Technosphere tab in the dashboard, and filling the long-standing *Advancement*/*Growth*/*Dynamics* TBDs in `world_system_beta_architecture.md` | Runs incrementally alongside 3–6, but is called out as its own phase since it's easy to defer and shouldn't be |

## What's explicitly out of scope for now

- Age 2 content (regolith traffic networks, constrained ISRU, surface-ecology
  equivalent) — the architecture doc marks these as placeholders only (§9.5).
- RL/MPC policy distillation (§5.6) — the reverse-policy pipeline already
  exists conceptually in the project, but wiring it to the technosphere's
  growing action space is not part of any phase above; it's a consumer of
  Phase 4+ output, to be scoped separately once capabilities exist to explore.

## Next step

Phase 1 already has a detailed plan:
[`technosphere_implementation_plan_increment_1.md`](./technosphere_implementation_plan_increment_1.md).
Each subsequent phase should get an equivalent detailed doc
(`technosphere_implementation_plan_increment_N.md`) written just before that
phase starts, grounded against the codebase state at that time rather than
drafted far in advance.
