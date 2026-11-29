# Proxima World System Beta — Technosphere Architecture

**Age 1: Environmental Stability (Lunar Dust)**

| | |
|---|---|
| **Status** | Draft v0.1 |
| **Date** | 2026-09-19 |
| **Scope** | Architecture, mathematical model, and integration plan for the Technosphere layer of World System Beta |
| **Basis** | Your three supplied notes, retrieved excerpts of the Proxima repository, and external sources verified during drafting |

**Evidence legend.** Every non-obvious statement carries one of these tags so you can tell what is established from what is proposed.

| Tag | Meaning |
|---|---|
| **[E]** | External source, checked while writing this document (see §14) |
| **[C]** | Observed in the Proxima code or docs. Based on retrieved excerpts, not a full checkout, so please confirm before relying on details |
| **[S]** | From your supplied notes; not independently verified |
| **[H]** | Design hypothesis or illustrative parameter. Must be calibrated before use |

---

## Contents

1. [Executive summary](#1-executive-summary)
2. [Definitions and ontology](#2-definitions-and-ontology)
3. [Evidence base](#3-evidence-base)
4. [Current architecture and gap analysis](#4-current-architecture-and-gap-analysis)
5. [Target architecture](#5-target-architecture)
6. [Domain model and data](#6-domain-model-and-data)
7. [Runtime algorithms](#7-runtime-algorithms)
8. [Mathematical model](#8-mathematical-model)
9. [Age 1 specification: Environmental Stability](#9-age-1-specification-environmental-stability)
10. [Code base integration plan](#10-code-base-integration-plan)
11. [Validation and experiments](#11-validation-and-experiments)
12. [Risks, assumptions, and open decisions](#12-risks-assumptions-and-open-decisions)
13. [Roadmap](#13-roadmap)
14. [References](#14-references)
- [Appendix A: Schemas and examples](#appendix-a-schemas-and-examples)
- [Appendix B: Items in the supplied notes that I could not verify](#appendix-b-items-in-the-supplied-notes-that-i-could-not-verify)

---

## 1. Executive summary (Ported)

**What this adds.** A *Technosphere layer* that converts research into technologies, technologies into capabilities, and capabilities into policies and agent behavior, all gated by environmental state. This is how World System Beta progresses through its first Age, *Environmental Stability*, with lunar dust as the driving bottleneck.

**The design in one sentence.** The Technosphere is the *action-space generator* of the world system: it determines what the system **can** do (capabilities) and **may** do (policies) at a given time, and your existing reverse-policy pipeline (RL, system identification, MPC) tunes parameters *inside* that space.

**Five findings that shaped the design**

1. **The fast loop exists; the slow loop does not.** [C] `WorldSystem.step()` already runs sectors, then `EvaluationEngine`, then `PolicyEngine`. There are no technology, capability, or age objects yet. The architecture doc's *Advancement*, *Growth*, and *Dynamics* sections are stubs, and policies are hard-coded in `PolicyEngine.__init__`.
2. **Throttling alone cannot stabilize dust.** [C][H] The only environmental control is `DustCoverageThrottlePolicy`, and `dust_decay_per_step` defaults to `0.0`. With no sink term, dust has no equilibrium unless activity goes to zero (§8.2). Stability requires removal or stabilization capabilities, which is exactly what Age 1 must unlock.
3. **There is a research-poverty trap.** [C][H] The dust throttle reduces science output, and science unlocks the technologies that fix dust. With knowledge decay δ, there is a critical throttle above which an unlock is *unreachable* (§8.1). The fix is to protect bottleneck-directed research from the throttle.
4. **Your supplied object model is sound but needs four repairs.** [S] (a) A dependency cycle exists between `cap_active_dust_mitigation` and `policy_solar_array_cleaning_priority`. (b) Capabilities must change *parameters of dynamics*, never state directly. (c) Activation needs hysteresis. (d) `PerformanceGoal` needs a `critical` threshold.
5. **Earth technosphere constants do not transfer to the Moon.** [E][H] Growth constants, treaty statistics, and centrality values from Earth studies are structural analogies. Beta's constants must come from system identification on Beta itself.

**Decisions I need from you** are listed in [§12.3](#123-open-decisions).

---

## 2. Definitions and ontology (Ported)

### 2.1 Technosphere

The concept originates with Peter Haff. In the geological literature the technosphere is the set of human-built structures and artifacts that carry energy, information, and material flows, together with the social structures that operate them. It has its own dynamics and energy flows, and humans are part of it [E10].

**Proxima definition.** At time *t* the Technosphere is the tuple

**𝕋(t) = ⟨ C(t), K(t), Γ(t), Π(t), N(t) ⟩**

| Symbol | Element | Proxima realization | Code anchor |
|---|---|---|---|
| C | Component stock | Rovers, ISRU robots, printing and assembly robots, power assets, by sector | `component_templates`, sector agent lists [C] |
| K | Knowledge state | Typed science ledger and the set of unlocked technologies | `ScienceSector.total_science_cumulative` (scalar today) [C] |
| Γ | Capability graph state | Which capabilities are active, and at what maturity level | *New* |
| Π | Protocols | Active policies, their modes and parameters | `PolicyEngine` [C] |
| N | Interaction network | Power, comms, transport, and event flows between sectors and agents | `EventBus`, power allocation [C] |

**Boundary rule [H].** Two Earth estimates of technosphere mass differ by roughly 27×: about 1.1 Tt for in-use anthropogenic mass [E8] versus about 30 Tt when waste, spoil heaps, and modified land are included [E10]. The difference is definitional. Proxima adopts the narrow boundary: **𝕋 contains in-use stock only.** Waste, discarded hardware, and disturbed regolith belong to the *environment* sphere. This matters on the Moon because dust is a by-product of technosphere activity that then feeds back on it.

### 2.2 Spheres versus sectors

Your notes use *spheres* (environment, technosphere, infosphere, econosphere, governance) [S]. The code uses *sectors* (energy, science, manufacturing, and so on) [C]. They are different cuts of the same system:

| | Sphere | Sector |
|---|---|---|
| **Nature** | Ontological layer: what kind of thing it is | Functional slice: what job it does |
| **Examples** | Environment, Technosphere, Infosphere, Governance | Energy, Science, Manufacturing, Equipment Manufacturing, Transportation, Construction |
| **Code** | `"sphere": "Technosphere"` tag on some component templates; `sphere_engine/` package holds sectors | `SectorType` enum, `SectorFactory` |
| **Relationship** | Each sector's *components* are technosphere; the sector's *metric contributions* land in other spheres (for example `IND-DUST-COV` lands in Environment) | |

```mermaid
flowchart LR
  subgraph ENV["Cislunar environment sphere"]
    dust["Dust and regolith state"]
    haz["Thermal, radiation, plasma"]
  end
  subgraph TECH["Technosphere"]
    stock["Component stock C"]
    know["Knowledge and capabilities K, Gamma"]
    proto["Policies Pi"]
    net["Interaction network N"]
  end
  subgraph INFO["Infosphere"]
    sense["Sensing and telemetry"]
    eval["Evaluation and prediction"]
  end
  GOV["Governance: goals, operator overrides"]

  stock -->|"activity perturbs"| dust
  dust -->|"degrades power, thermal, mobility, sensing"| stock
  sense -->|"observes"| dust
  sense --> eval
  eval -->|"scores against goals"| GOV
  GOV -->|"sets goals and weights"| proto
  proto -->|"constrains agent behavior"| stock
  know -->|"defines feasible policies"| proto
  eval -->|"bottlenecks direct research"| know
```

### 2.3 Mapping Earth technosphere theory onto Proxima

Your notes rely on the Technological Innovation Systems (TIS) framework and the concept of *interaction capacity* [S]. Those are Earth-scale constructs; this table states how each is realized in a lunar simulation. All mappings are design choices [H].

| Earth construct [S] | Proxima Beta realization | Notes |
|---|---|---|
| Physical stock T | Component stock C, measured as capacity-weighted count and mass | Narrow boundary (§2.1) |
| Interaction capacity | Power grid, comms mesh, Earth–Moon transport, and event-bus traffic | Measured as a weighted graph (§8.4) |
| Treaties and agreements | Policies and operator-approved protocols | Policy `mode`: auto, manual, advisory |
| TIS: Knowledge development | Science sector and typed science ledger | Domains: environmental, mobility, operations, resilience, ISRU |
| TIS: Influence on search | Goals plus active bottlenecks direct research allocation | Closed loop, §7.1 |
| TIS: Entrepreneurial experimentation | Pilot deployments: one unit of a new component before scale-up | Modeled as a deployment stage between *Unlocked* and *Operational* |
| TIS: Market formation (nursing and bridging) | No markets in Beta. Nursing niche becomes *reversible, capped pilot deployment* | Protects against premature scale-up |
| TIS: Legitimation | Operator approval gate (manual or advisory mode) before a policy runs in auto mode | Uses the existing operator-override design [C] |
| TIS: Resource mobilization | Power allocation, manufacturing throughput, transport mass budget | Existing sector mechanics [C] |
| TIS: Positive externalities | Capability spillovers: the dust sensor network lowers the cost and risk of routing, mitigation, and exclusion zones | Encoded as shared prerequisites in the capability graph |

---

## 3. Evidence base

### 3.1 Lunar dust: what the evidence says and what it implies for the design

| # | Finding | Source | Architectural implication |
|---|---|---|---|
| 1 | Apollo mission records sort dust effects into **nine categories**: vision obscuration, false instrument readings, coating and contamination, loss of traction, clogging of mechanisms, abrasion, thermal control problems, seal failures, and inhalation and irritation | [E1] | Dust is a **multi-channel** hazard. The bottleneck must carry several metrics (power, thermal, mobility, sensing, seals), not one scalar |
| 2 | On Apollo 12, magnetometer temperatures measured **38 °C warmer than expected** because of dust accumulation. A dust layer on radiator surfaces could not be removed and caused serious thermal control problems | [E2] | Thermal channel needs **active removal**, not just avoidance. Justifies a removal capability with an asset-level sink term (§8.2) |
| 3 | Apollo 12 landed about **180 m** from Surveyor III, whose surface was scoured and pitted by ejecta. Particle-velocity estimates from the pitting range from tens of m/s up to about 2 km/s; the most reliable bound is **300–2000 m/s**. Lunar escape velocity is about 2.37 km/s | [E4] | Landing plumes are a **long-range, high-energy source**. Vacuum makes particle motion nearly ballistic, so exclusion distances are physically motivated |
| 4 | The only data on extraterrestrial ejecta velocities is Apollo landing footage, with analyses estimating particle velocities above 2 km/s. Artemis-class landers are substantially larger than Apollo's, so ejecta velocities may be higher | [E5][E6] | Plume-disturbance coefficients carry **wide uncertainty**. Treat them as broad priors and run sensitivity analysis (§11) |
| 5 | NASA's Lunar Surface Innovation Consortium frames dust management as four strategies: **tolerate, detect/monitor, control entry, remove**. Architectural and operational solutions include landing-site selection and prepared landing pads | [E7] | Gives a canonical **capability taxonomy** that matches your supplied capability set (§9.3) |
| 6 | NASA's Electrodynamic Dust Shield removed regolith from glass and thermal-radiator surfaces on the lunar surface during Firefly's Blue Ghost Mission 1 (concluded 16 March 2025) | [E3] | EDS is **flight-demonstrated**, so it is a reasonable Age 1 technology. The demonstration shows the effect exists; it does **not** provide a removal-rate curve, so the removal parameter is uncalibrated [H] |

### 3.2 Technosphere theory: what the evidence says

| # | Finding | Source | Architectural implication |
|---|---|---|---|
| 1 | Anthropogenic mass was about **1.1 Tt** in 2020 (crossover with living biomass, 2020 ± 6 yr), has **doubled roughly every 20 years**, and grows by more than 30 Gt per year | [E8] | Implies c = ln 2 / 20 ≈ **0.035 per year** (about 3.5 %/yr). This is Earth's empirical rate and a *reference point*, not a Beta parameter |
| 2 | In-use material stocks rose **23-fold** from 1900 to 2010, reaching **792 Pg** in 2010. About **half of annual extraction** goes to building or renewing stocks. Recycling supplied only **12 %** of inflows to stocks | [E9] | **Upkeep is a first-order flow.** `maintenance_burden` must be a first-class quantity, and the growth model needs a decommissioning term μ (§8.3) |
| 3 | A broader technosphere estimate is about **30 Tt** (including waste and modified land), and the technosphere is far worse at recycling its own materials than the biosphere | [E10] | Track a **circularity metric** for later Ages. Waste stays outside 𝕋 but inside the environment ledger |

### 3.3 Corrections to the supplied technosphere notes

Two of your notes contain claims that are misattributed or that I could not confirm. None changes the architecture, but the citations should be fixed before this goes into a paper or proposal.

| Claim in notes [S] | Finding | Action |
|---|---|---|
| "1 Tt threshold" attributed to Krausmann et al. (2018) | The 1.1 Tt figure and 20-year doubling come from **Elhacham et al. (2020)** [E8]. Krausmann et al. is **2017** (PNAS) and reports 792 Pg of in-use stocks in 2010 [E9] | Re-cite |
| dT/dt = cT attributed to Haff (2014) | I could not confirm this equation in Haff's paper. It is consistent with Elhacham's empirical doubling, but it is your **modeling assumption**, not a cited result | Present as an assumption |
| "Taagepera–Kremer MilTech model" | dT/dt = kNT resembles Kremer's (1993) population–technology model from background knowledge (not re-checked here). I could not find "MilTech" as a standard name | Cite Kremer directly, or label as your own adaptation |
| MISO2 expanded as "Metabolic Indicators for Sustainable Organizations and Orders" | I could not verify this expansion. MISO appears to be a material stock–flow model from BOKU's Institute of Social Ecology | Cite Krausmann et al. (2017) instead |
| Treaty counts (5,065 → 33,104) and US share (37 % → 17 %) | Attributed to Acharya et al. (2023); **not re-verified** here | Verify against the paper before citing |

### 3.4 Design review of the supplied Age 1 object model

The lunar-dust scenario in your first note is a good foundation. Reviewing it line by line produced these findings:

| # | Finding in the supplied model [S] | Why it matters | Resolution in this architecture |
|---|---|---|---|
| R1 | `cap_active_dust_mitigation` lists `policy_solar_array_cleaning_priority` under `requires_policies`, while that policy lists `cap_active_dust_mitigation` under `requires_capability` | **Circular dependency.** Neither can activate; trajectory Stage 5 becomes unreachable | Level-indexed dependencies: the policy requires capability level ≥ 1; capability levels ≥ 2 require the policy (§6.3) |
| R2 | The pseudocode calls `reduce_bottlenecks(...)` and `apply_sphere_effects(...)` with fixed deltas such as `dust_coverage_index: -0.20` | Directly edits state, which violates the note's own closing rule ("Policies change agent behavior … Dust metrics improve") | Capabilities change **parameters** of dynamics; state evolves through the equations (§7, §8.2) |
| R3 | Bottleneck `reduced_by_capabilities` values sum to −1.20 against a severity of 0.72 | Additive reductions can drive severity below zero and double-count | Severity is **derived from measured metrics** each evaluation, not decremented (§7.1) |
| R4 | `requires_metrics` values are strings such as `">= 0.70"`; metric names such as `dust_coverage_index` differ from the code's IDs (`IND-DUST-COV`) | String parsing is fragile; names will drift from the metric registry | Structured predicates using registry IDs (§6.3, Appendix A) |
| R5 | `cap_active_dust_mitigation` requires `dust_coverage_index <= 0.50`, a metric the capability is meant to improve | Can deadlock in a bad state | Separate **activation** from **sustain** thresholds and avoid requiring the metric the capability fixes |
| R6 | The unlock-evaluation example checks "capability maturity", but the technology schema has no `min_maturity` field | Schema and example disagree | Add `min_maturity` to capability prerequisites |
| R7 | Trajectory Stage 2 requires a capability to be "active", while capability levels run 0–5 | Ambiguous: active at what level? | Define **active ⇔ maturity ≥ 1**; stages state `min_maturity` explicitly |
| R8 | `PerformanceGoal` in code has only `target_value`; your goals have `target` and `critical` | Cannot express critical thresholds. The scorer silently assumes baseline = 2 × target | Add optional `critical_value` (§10) |

The severity example in the supplied note (0.72) matches the normalized `dust_coverage_index` term exactly. Averaging all four listed metrics with equal weight gives 0.734 (§7.1).

---

## 4. Current architecture and gap analysis

### 4.1 As-is

[C] The step loop below is taken from `world_system.py` and `documentation/sectors/world_system.md`.

```mermaid
flowchart TB
  DB[("ProximaDB<br/>MongoDB")]
  UI["Proxima UI Engine<br/>Dash"]
  RUN["ProximaRunner"]
  BLD["WorldSystemBuilder"]
  BUS["EventBus"]
  SEC["Sectors: energy, science, manufacturing,<br/>equipment manufacturing, transportation, construction"]

  subgraph WS["WorldSystem - Mesa Model"]
    direction TB
    PW["1 Aggregate demand and allocate power"]
    ST["2 Step sectors"]
    MC["3 Collect sector metrics"]
    EV["4 EvaluationEngine.evaluate"]
    PO["5 PolicyEngine.apply_policies"]
    PW --> ST --> MC --> EV --> PO
  end

  DB --> BLD --> RUN --> WS
  WS --- SEC
  SEC <--> BUS
  PO -. "set_throttle_factor, control_science_growth_rate" .-> SEC
  RUN -->|"logs metrics and latest_state"| DB
  UI -->|"reads logs, inserts commands"| DB
```

### 4.2 Gap analysis

| ID | Capability needed for the Technosphere | Present today? | Evidence [C] |
|---|---|---|---|
| G1 | Technology, capability, and age objects | No | Architecture doc: *Advancement* describes stage profiles; *Growth*, *Policy Injection*, *Adaptation*, and *Dynamics* are marked TBD |
| G2 | Data-driven, capability-gated policies | No | `PolicyEngine.__init__` hard-codes `[DustCoverageThrottlePolicy(), ScienceGrowthUtilizationPolicy(...)]`. The `enabled` flag exists but nothing drives it from state |
| G3 | Typed science ledger and unlock engine | Partial | Science docs define `S_t = S_{t-1} + η·r − δ·S_{t-1}` and an unlock rule `S_t ≥ S_fusion`. The sector accumulates a single scalar `total_science_cumulative`, and the code I retrieved shows no decay term. Please confirm |
| G4 | Environment dynamics as a first-class model | No | `world_system.py` has `# TODO: Create a class for environment dynamics`. `dust_decay_per_step` defaults to `0.0` |
| G5 | Goals with `critical` thresholds | No | `PerformanceGoal` has `target_value`, `direction`, `weight`. `calculate_score` assumes baseline = 2 × target |
| G6 | Source-specific dust controls | No | Only the blunt throttle on `["science", "manufacturing"]` |
| G7 | Events for technology, capability, and age changes | No | `EventType` covers construction, equipment, payload, and resource events only |
| G8 | Persistence for technosphere state | No | `latest_state.sectors` is persisted and resumed; there is no `technosphere` entry. No `technologies`, `capabilities`, or `ages` collections |
| G9 | Consistent sphere tagging | Partial | `"sphere": "Technosphere"` appears on science rover, ISRU robot, printing robot, and assembly robot templates but not on power generation, storage, or rocket templates |

---

## 5. Target architecture

### 5.1 Principles

| # | Principle | Consequence |
|---|---|---|
| P1 | **Data-driven and auditable.** Catalogs live in the database; every advancement is logged | Matches the existing goal-versioning and audit design [C] |
| P2 | **Effects flow through mechanisms.** Technology → components → capabilities → policies → agent behavior → environment | No direct edits to metrics (finding R2) |
| P3 | **Capabilities change parameters, never state.** A capability alters a coefficient of the dynamics (a removal rate, a routing penalty); the state then evolves by the equations | Keeps causality honest and makes effects identifiable by system identification |
| P4 | **Time-scale separation.** Fast loop every step; slow loop every *N* steps; age transitions at stage gates | Standard hierarchical control practice. Prevents the slow loop from chattering |
| P5 | **Hysteresis and dwell time.** Separate activation and sustain thresholds; require *k* consecutive evaluations | Prevents capabilities flipping on and off near a threshold |
| P6 | **Capabilities define the feasible action set.** RL and MPC tune policy parameters only within active capabilities | Integrates with your reverse-policy flow [C] |
| P7 | **Feature-flagged, deterministic, resumable.** `technosphere_enabled=False` reproduces today's behavior exactly for a fixed seed | Safe rollout and A/B comparison |
| P8 | **Provenance on every parameter.** Each catalog entry carries `evidence` (sources, confidence, calibrated flag) | Supports the evidence-based requirement |

### 5.2 Component view

```mermaid
flowchart LR
  subgraph FAST["Fast loop - every step"]
    direction TB
    SEC["Sectors"]
    EV["EvaluationEngine"]
    PE["PolicyEngine<br/>capability-gated"]
    SEC --> EV --> PE
  end

  subgraph SLOW["Slow loop - every N steps - TechnosphereEngine"]
    direction TB
    SL["ScienceLedger"]
    BN["BottleneckEngine"]
    UE["UnlockEngine"]
    CE["CapabilityEngine"]
    AE["AgeEngine"]
    SL --> UE
    BN --> UE
    UE --> CE --> AE
  end

  subgraph SUP["Supporting models"]
    direction TB
    ENVD["EnvironmentDynamics"]
    NET["InteractionNetwork"]
  end

  DB[("ProximaDB<br/>technologies, capabilities,<br/>ages, advancement_log")]
  BUS["EventBus"]

  EV -->|"EvaluationResult"| BN
  SEC -->|"typed science, event log"| SL
  CE -->|"enable or disable policies"| PE
  PE -.->|"throttles and parameters"| SEC
  UE -->|"components enabled"| BUS
  BUS -->|"new components"| SEC
  AE -->|"stage goals and weights"| EV
  ENVD <-->|"dust state"| EV
  SEC -->|"flows"| NET
  NET -->|"centrality, brittleness"| BN
  SLOW <--> DB
```

### 5.3 Module responsibilities

| Module | Responsibility | Inputs | Outputs |
|---|---|---|---|
| `TechnosphereEngine` | Orchestrates the slow loop and owns `TechnosphereState` | `EvaluationResult`, science by domain, event log | `AdvancementRecord`, policy flags, events |
| `ScienceLedger` | Typed science per domain, with decay and directed allocation | Rover science output, bottleneck demand | Available science by domain |
| `BottleneckEngine` | Derives bottleneck objects and severity from metrics | `EvaluationResult`, goal thresholds | Active bottlenecks with severity |
| `UnlockEngine` | Ranks candidate technologies and runs the check pipeline | Bottlenecks, ledger, catalog, state | Unlocks and structured block reasons |
| `CapabilityEngine` | Evaluates activation, maturity, and sustain | Unlocked technologies, components, metrics | Capability state; parameter effects |
| `PolicyGate` | Enables or disables policies from capability state and mode | Capability state | `PolicyEngine` flags |
| `AgeEngine` | Stage and age transitions with dwell time | Capabilities, policies, metrics | Stage; new goals and weights |
| `EnvironmentDynamics` | Dust balance equation and its parameters (extracts the existing TODO) | Sector activity, capability parameters | Environment metrics |
| `InteractionNetwork` | Weighted flow graph and its metrics | Event bus, power and transport flows | Centrality, brittleness |
| `GrowthModel` | Stock growth with environmental coupling | Stock, throttles, decommissioning | Predicted stock trajectory |

### 5.4 Step sequence

The slow loop runs *after* the fast loop in the same step. New policies therefore take effect on the **next** step, mirroring the existing rule that policy effects apply to the following step [C].

```mermaid
sequenceDiagram
  autonumber
  participant R as ProximaRunner
  participant W as WorldSystem
  participant S as Sectors
  participant E as EvaluationEngine
  participant P as PolicyEngine
  participant T as TechnosphereEngine
  participant B as EventBus
  participant D as ProximaDB

  R->>W: step
  W->>S: allocate power and step sectors
  S-->>W: metrics and typed science
  W->>E: evaluate
  E-->>W: EvaluationResult
  W->>P: apply_policies
  P->>S: throttles and behavior parameters
  alt step is a multiple of N
    W->>T: advance
    T->>T: bottlenecks, ledger, unlocks, capabilities, age
    T->>P: set policy enabled flags
    T->>B: publish unlock and activation events
    B-->>S: components enabled
    T-->>W: AdvancementRecord
  end
  W-->>R: model_metrics
  R->>D: log metrics and latest_state
```

### 5.5 Causal structure and feedback loops

This diagram is the core of the design. It shows why the naive approach (throttle when dust is high) is insufficient. Edge labels read as polarity: **more** means the target rises when the source rises (+); **less** means it falls (−).

```mermaid
flowchart TB
  A["Surface activity"]
  G["Dust generation"]
  D["Dust index D"]
  TH["Throttle theta"]
  SCI["Science rate"]
  LED["Science ledger"]
  UNL["Technology unlock"]
  CAP["Capability active"]
  MIT["Mitigation parameters<br/>m and rho"]
  BSEV["Bottleneck severity"]
  DIR["Research direction"]

  A -->|"more"| G
  G -->|"more"| D
  D -->|"more"| TH
  TH -->|"less"| A
  TH -->|"less"| SCI
  SCI -->|"more"| LED
  LED -->|"more"| UNL
  UNL -->|"more"| CAP
  CAP -->|"more"| MIT
  MIT -->|"less"| G
  MIT -->|"less"| D
  D -->|"more"| BSEV
  BSEV -->|"more"| DIR
  DIR -->|"more"| LED
```

| Loop | Path | Type | Behavior |
|---|---|---|---|
| **B1** Throttle | A → G → D → θ → A | Balancing | Fast, blunt; caps at θ_max. Cannot reach equilibrium without a sink term (§8.2) |
| **B2** Capability | D → severity → research direction → ledger → unlock → capability → mitigation → D | Balancing | Slow; the real fix |
| **R1** Research-poverty trap | D → θ → science rate → ledger → unlock → capability → mitigation → D | **Reinforcing** (two negative links, so the loop is positive) | High dust suppresses the research that would fix dust. Breaks at θ_crit (§8.1) |

Loop R1 has two negative links (θ → science rate, mitigation → D), so its polarity is positive: a vicious cycle. The design breaks it by **exempting bottleneck-directed research from the throttle**, or by guaranteeing a research floor (§7.1).

### 5.6 Relationship to the reverse-policy pipeline

[C] Proxima's policy flow is: declare goals, let RL explore, identify dynamics (SINDy, Koopman, neural ODEs), distill compact policies, then re-insert and test them. The Technosphere layer fits as follows:

| Stage of your reverse-policy flow | Technosphere role |
|---|---|
| Goal declaration | `AgeEngine` supplies stage-specific goals and weights |
| RL exploration | **Action space** = union of parameters exposed by *active* capabilities. As capabilities unlock, the space grows |
| System identification | `EnvironmentDynamics` is the model structure to be identified; its coefficients (g, m, λ, ρ) are the unknowns |
| Policy distillation | Distilled policies register as catalog entries with `mode: advisory` until approved |
| Re-insertion and testing | Approval gate (legitimation) moves a policy from advisory to auto |

---

## 6. Domain model and data

### 6.1 Entity model

```mermaid
erDiagram
  GOAL ||--o{ BOTTLENECK : "raises when violated"
  BOTTLENECK }o--o{ TECHNOLOGY : "motivates"
  TECHNOLOGY }o--o{ CAPABILITY : "contributes to"
  TECHNOLOGY ||--o{ COMPONENT_TEMPLATE : "unlocks"
  CAPABILITY }o--o{ POLICY : "enables"
  POLICY }o--o{ SECTOR : "acts on"
  AGE ||--|{ STAGE : "contains"
  STAGE }o--o{ CAPABILITY : "requires"
  AGE ||--o{ GOAL : "activates"
  SCIENCE_DOMAIN ||--o{ TECHNOLOGY : "funds"

  GOAL {
    string id PK
    string sphere
    float priority
    json target_metrics
  }
  BOTTLENECK {
    string id PK
    string goal_id FK
    float severity
    json triggering_metrics
    json science_demand
  }
  TECHNOLOGY {
    string id PK
    string age FK
    json cost
    json requires
    json risks
    json evidence
  }
  CAPABILITY {
    string id PK
    string family
    json levels
    json parameter_effects
  }
  POLICY {
    string id PK
    string mode
    string requires_capability
    json parameters
  }
  STAGE {
    string id PK
    int index
    json requires
    int dwell_days
  }
  AGE {
    string id PK
    json entry_conditions
    json exit_conditions
  }
```

### 6.2 Storage layout

Follows the existing convention: configuration in collections, evolving state in `world_systems.latest_state` so runs resume from checkpoints [C].

| Store | Content | Written by | Read by |
|---|---|---|---|
| `technologies` (new) | Technology catalog | Authoring, import | `UnlockEngine` |
| `capabilities` (new) | Capability catalog with levels and parameter effects | Authoring, import | `CapabilityEngine` |
| `ages` (new) | Age and stage profiles | Authoring, import | `AgeEngine` |
| `policies` (existing) | Policy catalog, extended with `requires_capability` and `mode` | Authoring, import | `PolicyGate` |
| `goals`, `environments`, `component_templates` (existing) | Extended with `critical_value`, dust source coefficients, `sphere` tags | Authoring | Builders |
| `world_systems.latest_state.technosphere` (new key) | Unlocked technologies, capability levels, ledger, stage, dwell counters | Runner checkpoint | Resume |
| `advancement_log` (new, time series) | One record per slow-loop evaluation | `TechnosphereEngine` | UI, analysis |

In `test` run mode the builder must ignore `latest_state.technosphere` and start fresh, matching how sector state is handled today [C].

### 6.3 Catalog conventions

Adopt the object model in your first note [S] with these changes, which resolve findings R1 to R8:

1. **Structured predicates** replace strings: `{"metric_id": "...", "op": ">=", "activate": 0.70, "sustain": 0.65}`. IDs come from the metric registry.
2. **Capability levels are explicit**, and each level carries its own `requires`. Active ⇔ level ≥ 1.
3. **Prerequisites state `min_maturity`** when they reference a capability.
4. **Effects are parameter effects**, expressed as `{param, op, value_by_level}`. There is no `reduces_bottlenecks` in the *state-update* path. Keep it only as an `expected_effects` prior for ranking candidates.
5. **A catalog validator** runs at load time: acyclicity of the dependency graph *at each level*, existence of every referenced ID, and metric IDs present in the registry. It fails fast.
6. **Every entry has `evidence`**: `{sources: [...], confidence: low|medium|high, calibrated: bool}`.

Metric IDs other than `IND-DUST-COV` are not yet defined in the code I retrieved; Appendix A.3 proposes a naming scheme [H].

---

## 7. Runtime algorithms

All algorithms run in the slow loop unless stated otherwise. Thresholds are placeholders [H] until calibrated.

### 7.1 Bottleneck severity and research direction

For each monitored metric *m* with target `x_t` and critical value `x_c` (minimize direction; mirror the ratio for maximize):

```math
s_m = \operatorname{clip}\!\left(\frac{x_m - x_{t,m}}{x_{c,m} - x_{t,m}},\, 0,\, 1\right),
\qquad
B = \frac{\sum_m w_m\, s_m}{\sum_m w_m}
```

A bottleneck becomes **active** when `B > B_on` and **clears** when `B < B_off`, with `B_off < B_on` (hysteresis; for example 0.10 and 0.05).

**Check against your supplied example [S].** Using the four metrics and thresholds listed in the note's bottleneck object:

| Metric | Current | Target | Critical | sₘ |
|---|---|---|---|---|
| Dust coverage index | 0.38 | 0.20 | 0.45 | 0.720 |
| Dust deposition rate | 0.09 | 0.03 | 0.10 | 0.857 |
| Solar array power loss | 0.18 | 0.08 | 0.25 | 0.588 |
| Landing plume disturbance | 0.42 | 0.15 | 0.50 | 0.771 |
| **Equal-weight mean *B*** | | | | **0.734** |

The note's 0.72 equals the first row alone, so its severity appears to be computed from `dust_coverage_index` only. The formula above uses all channels, consistent with finding 1 in §3.1.

**Directed research.** Science capacity is allocated across domains in proportion to active-bottleneck demand:

```math
\pi_d = \frac{\sum_b B_b\, \text{demand}_{b,d}}{\sum_{d'}\sum_b B_b\, \text{demand}_{b,d'}}
```

with a small floor on every domain so unrelated research never stops entirely.

**Protected research fraction.** To break loop R1, a fraction *f* of research capacity ignores the throttle (implemented by marking a share of rovers as protected). The required value follows from §8.1: *f* > 1 − Θ / θ_max.

### 7.2 Unlock evaluation

Candidates are technologies related to an active bottleneck. Ranking uses expected benefit over cost and risk:

```math
\text{priority}_j = \frac{\sum_b B_b\, e_{jb}}{\text{cost}_j + \lambda_r\, \text{risk}_j}
```

where *e*_jb is the technology's `expected_effects` prior on bottleneck *b*. This prior is used **only for ranking**, never for state updates (P2, P3).

Checks run cheapest first and stop at the first failure, returning a structured reason (this mirrors the `unlock_evaluation` object in your note [S]):

| Order | Check | Failure reason returned |
|---|---|---|
| 1 | Not already unlocked | `already_unlocked` |
| 2 | Prerequisite technologies unlocked | `missing_technology: <id>` |
| 3 | Prerequisite capabilities at `min_maturity` | `capability_maturity: <id> needs L<n>` |
| 4 | Required components or infrastructure exist | `missing_component: <id>` |
| 5 | Metric predicates at *activate* thresholds | `metric: <id> <op> <value>` |
| 6 | Science available in each domain (threshold semantics, §12.3 D1) | `science: <domain> short by <x>` |
| 7 | Risk projection: one-step linear projection of `risks` stays inside limits | `risk: <metric> would reach <x>` |
| 8 | System stability: no unrelated critical bottleneck | `stability: <bottleneck id>` |

**At most one technology unlocks per evaluation.** Changing one thing at a time keeps effects attributable, which is a precondition for the system identification in §11 (otherwise simultaneous changes are confounded).

### 7.3 Capability activation with hysteresis

```text
for each capability c:
    new_level = highest L such that requirements of levels 1..L all hold at ACTIVATE thresholds
    if new_level > c.level:
        c.level = new_level;  c.violations = 0;  emit CAPABILITY_CHANGED
    elif requirements of c.level fail at SUSTAIN thresholds:
        c.violations += 1
        if c.violations >= k:  c.level -= 1;  c.violations = 0;  emit CAPABILITY_CHANGED
    else:
        c.violations = 0
```

Parameter effects are then recomputed from all active capabilities. Each effect declares how it combines: `product` for factors (for example mitigation *m*), `sum` for rates (for example removal ρ), `max` for caps. This is deterministic and order-independent.

### 7.4 Policy gating

A policy runs on a step if and only if: it is `enabled`, its `requires_capability` is at or above its minimum level, and its `mode` allows it.

| Mode | Behavior |
|---|---|
| `auto` | Applies its action every step |
| `manual` | Applies only while an operator approval is active |
| `advisory` | Computes and **logs** the proposed action without applying it. Used for newly distilled or unapproved policies |

### 7.5 Stage and age transitions

* **Stage** = the highest index whose requirements (capabilities at `min_maturity`, policies active, metric limits) all hold. It regresses only after *k* consecutive sustain violations.
* **Age exit** requires: the Age's `exit_stage` reached (decision D5), all Age goal metrics within target for at least `dwell_days` (30 in your note [S]), and no active critical bottleneck.
* On exit: emit `AGE_TRANSITION`, apply unlocks, load the next Age's goals and weights, recompute sector priorities, and checkpoint. This follows the stage-profile contract in your Advancement doc [C].

### 7.6 Slow-loop pseudocode

```python
def advance(self, step, eval_result, sector_metrics, bus) -> AdvancementRecord:
    rec = AdvancementRecord(step)
    self.ledger.ingest(sector_metrics)                       # typed science, apply decay
    bottlenecks = self.bottlenecks.update(eval_result)       # severity from metrics, hysteresis
    self.ledger.direct(bottlenecks)                          # set domain allocation pi_d
    self.sectors_science.set_protected_fraction(self.f_min(bottlenecks))

    cands = self.unlocks.rank(bottlenecks, self.state)
    for tech in cands:                                       # stop at first success
        result = self.unlocks.evaluate(tech, self.state, eval_result)
        rec.evaluations.append(result)
        if result.passed:
            self.state.unlock(tech); bus.publish(TECHNOLOGY_UNLOCKED, tech.id)
            break

    changed = self.capabilities.update(self.state, eval_result)   # hysteresis
    self.params.recompute(self.state)                             # parameter effects only
    self.policy_gate.sync(self.state, self.policy_engine)         # enable / disable / mode
    rec.stage, rec.age_event = self.age.update(self.state, eval_result)
    self.log.append(rec)                                          # advancement_log
    return rec
```

---

## 8. Mathematical model

Symbols are defined where first used. Numerical values are **illustrative [H]** and exist only to show behavior; none is a calibrated Beta parameter.

### 8.1 Science ledger and the research-poverty trap

[C] The science docs define per-step accumulation with knowledge decay, and the throttle policy skips each rover independently with probability θ, so the expected science rate scales as (1 − θ). Extended to domains *d* and a protected fraction *f*:

```math
S_{d,t} = (1-\delta_d)\, S_{d,t-1} + \eta_d\, \pi_{d,t}\, r_t^{\text{eff}},
\qquad
r_t^{\text{eff}} = r_t \bigl(1 - \theta_t (1-f)\bigr)
```

For constant inputs this is a first-order linear system with the fixed point

```math
S_d^{*} = \frac{\eta_d\, \pi_d\, r^{\text{eff}}}{\delta_d}
```

and closed-form trajectory *S*ₜ = *S*\*(1 − (1 − δ)ᵗ) from *S*₀ = 0.

**Proposition (unlock feasibility).** A technology with unlock threshold *S*ᵤ is reachable if and only if *S*ᵤ < *S*\*. The time to reach it (round up to whole steps) is

```math
t_u = \frac{\ln\!\left(1 - S_u/S^{*}\right)}{\ln(1-\delta)}
```

**Corollary (critical throttle).** With *f* = 0 the technology becomes unreachable when

```math
\theta \;\ge\; \Theta \equiv 1 - \frac{\delta\, S_u}{\eta\, \pi\, r},
\qquad\text{and in general}\qquad
\theta \;\ge\; \frac{\Theta}{1-f}
```

So at the maximum throttle θ_max the protected fraction needed is *f* > 1 − Θ/θ_max.

**Illustration [H]** (η·π·r = 1 per step, δ = 0.01, *S*ᵤ = 60, so Θ = 0.4):

| Throttle θ | *f* | *S*\* | Steps to unlock |
|---|---|---|---|
| 0.0 | 0 | 100 | 91.2 |
| 0.2 | 0 | 80 | 137.9 |
| 0.3 | 0 | 70 | 193.6 |
| 0.4 | 0 | 60 | unreachable (asymptote) |
| 0.8 | 0 | 20 | unreachable |
| 0.8 | 0.5 | 60 | unreachable (boundary) |
| 0.8 | 0.6 | 68 | 212.9 |
| 0.8 | 0.75 | 80 | 137.9 |

**Design consequence.** The current default θ_max = 0.8 [C] leaves 20 % of research capacity, which under these illustrative parameters makes the technology unreachable. Protecting bottleneck-directed research is not optional polish; without it the Age can stall permanently.

### 8.2 Dust balance and the stability condition

Let *D* ∈ [0, 1] be the dust coverage state (definition pinned in §12.3 D2). A minimal balance:

```math
D_{t+1} = \operatorname{clip}\Bigl[(1-\lambda-\rho_t)\, D_t + G_t,\; 0,\; 1\Bigr],
\qquad
G_t = (1-\theta_t)\sum_{s} g_s\, a_{s,t}\,(1-m_s)
```

| Symbol | Meaning | Where it comes from |
|---|---|---|
| *s* | Source: rover movement, landing plume, excavation, construction | Monitored sources in your note [S]; PSI is the dominant long-range source [E4][E5] |
| *g*ₛ, *a*ₛ,ₜ | Generation coefficient and activity level of source *s* | Sector activity; coefficients calibrated by system identification |
| *m*ₛ ∈ [0, 1) | Source mitigation from active capabilities (routing, pads, rate limits) | Capability parameter effect (P3) |
| λ | Natural sink | `dust_decay_per_step`, default 0.0 [C] |
| ρₜ | Removal rate on asset surfaces from active mitigation (cleaning, EDS) | Capability parameter effect; the effect is demonstrated [E3] but its rate is uncalibrated |
| θₜ | Throttle from `DustCoverageThrottlePolicy` | [C] |

**Physical note.** Dust is redistributed, not destroyed [E1][E4]. So ρ is a sink for *asset-surface coverage* (dust moved off a radiator or array), while *m* reduces *mobilization* of new dust. Both are needed; they act on different terms.

**Fixed point.** For constant inputs and λ + ρ > 0 (if the value exceeds 1, *D* saturates at 1):

```math
D^{*} = \frac{G}{\lambda + \rho}
```

If λ + ρ = 0 and *G* > 0, *D* has no equilibrium and saturates at 1.

**Stability requirement.** To hold *D*\* ≤ *D*ₜ (the goal target):

```math
\lambda + \rho \;\ge\; \frac{G}{D_t}
```

**Proposition (throttle-only control).** The throttle policy [C] is piecewise linear, θ(D) = 0 for D ≤ D_start and rising to θ_max at D_target. Let *G*₀ = Σ g a (1 − m) be the unthrottled input. A closed-loop equilibrium at or below target exists if and only if

```math
(\lambda + \rho)\, D_t \;\ge\; G_0\,(1-\theta_{\max})
```

*Proof sketch.* Define h(D) = (λ+ρ)D − G₀(1 − θ(D)). Because θ is non-decreasing, h is non-decreasing (strictly increasing when λ + ρ > 0), and h(0) = −G₀ < 0. By continuity a root in [0, Dₜ] exists iff h(Dₜ) ≥ 0, which is the inequality above, and it is unique when λ + ρ > 0. ∎

With the current defaults (λ = 0, ρ = 0) the right side is positive and the left side is zero, so **no in-target equilibrium exists**: the throttle slows dust growth but cannot stop it. This is why Age 1 needs removal and source-mitigation capabilities.

**Illustration [H]** (*G*₀ before mitigation = 0.05 per step, *D*ₜ = 0.20, *m* = 0.5, θ_max = 0.8). The minimum sink λ + ρ needed to meet the target:

| Configuration | Required λ + ρ |
|---|---|
| No mitigation, no throttle | 0.250 |
| No mitigation, maximum throttle | 0.050 |
| Source mitigation *m* = 0.5, no throttle | 0.125 |
| Source mitigation *m* = 0.5 and maximum throttle | 0.025 |

The requirement drops by 10× when source mitigation is combined with the throttle, but the throttle costs output. The intended role of the throttle is therefore a **safety net**, with mitigation capabilities as the primary control.

### 8.3 Technosphere stock growth with environmental coupling

[H] Let *T* be capacity-weighted stock, *K* a carrying capacity, and μ the decommissioning and failure rate (agents have lifetimes and health [C]):

```math
\frac{dT}{dt} = c_{\text{eff}}\, T\left(1-\frac{T}{K}\right) - \mu\, T,
\qquad
c_{\text{eff}} = c\,\bigl(1-\theta(D)\bigr)
```

**Equilibrium.**

```math
T^{*} = K\left(1 - \frac{\mu}{c_{\text{eff}}}\right)\quad\text{if } c_{\text{eff}} > \mu,\qquad T^{*}=0 \text{ otherwise}
```

So the technosphere is sustainable only if *c*(1 − θ) > μ: growth net of the environmental throttle must exceed upkeep. This connects your two existing mechanisms, the dust throttle and agent lifetimes, in one condition.

**Carrying capacity as the tightest constraint (Liebig-style):**

```math
K(t) = \min\bigl(K_{\text{power}},\; K_{\text{transport}},\; K_{\text{dust}}(D)\bigr),
\qquad
K_{\text{dust}}(D) = K_0 \max\!\left(0,\, 1 - \frac{D}{D_{\text{crit}}}\right)
```

**Reference rates.**

| Quantity | Value | Basis |
|---|---|---|
| Earth anthropogenic mass growth *c* | ln 2 / 20 ≈ 0.035 per year | Doubling time from [E8] |
| Beta science-growth policy target | Doubling every 6 months, i.e. ln 2 / 6 ≈ 0.116 per month ≈ 1.39 per year | Science growth policy [C]; about **40×** Earth's rate |
| Earth share of extraction spent renewing stocks | About one half | [E9] |

The 40× gap is acceptable as a *bootstrap-phase* target, because a small initial stock can grow quickly, but *K* must bind soon after. It also means Earth's *c* cannot be reused. The last row is the reason to make upkeep (μ*T*) a first-class metric.

### 8.4 Interaction network

[S][H] Earth work measures interaction capacity from treaty networks. On the Moon, use flows instead.

* **Graph.** Directed weighted graph over sectors and infrastructure nodes, with weight *w*ᵢⱼ equal to the flow from *j* to *i* over a window (kWh delivered, kg payload, completed events).
* **Interaction stock.** *I*(t) = cumulative completed inter-sector transactions.
* **Eigenvector centrality.** Solve **A x** = λ₁ **x**. For a non-negative irreducible matrix, the Perron–Frobenius theorem guarantees a real positive λ₁ with a positive eigenvector, so central nodes are those connected to other central nodes.
* **Brittleness test.** Remove node *v* and measure Δ = 1 − λ₁(A − *v*) / λ₁(A), plus the drop in served demand. Nodes with high centrality and high Δ are single points of failure.
* **Communities.** Run Louvain modularity *Q* and compare detected communities with the sector partition. If they differ, there is hidden coupling. Use an Erdős–Rényi graph of equal density as the null model.
* **Health ratio.** Track *I*/*T*: organizational capacity relative to physical stock.

For orientation only: the treaty counts in your notes [S], 5,065 (1960) to 33,104 (2017), imply about 3.3 % per year, close to Earth's mass-growth rate of about 3.5 % [E8]. If those counts hold, interaction capacity and physical stock grew in step on Earth. Whether that ratio is stable is a hypothesis to test in Beta, not a law to assume.

The event types below show where edge weights come from. Sender and receiver directions are inferred from event names [H]; confirm against the sector code.

```mermaid
flowchart LR
  EN["Energy"]
  TR["Transportation"]
  EQ["Equipment manufacturing"]
  MF["Manufacturing"]
  CN["Construction"]
  SC["Science"]

  EN -->|"power allocation"| TR
  EN -->|"power allocation"| EQ
  EN -->|"power allocation"| MF
  EN -->|"power allocation"| CN
  EN -->|"power allocation"| SC
  TR -->|"PAYLOAD_DELIVERY"| MF
  MF -->|"RESOURCE_ALLOCATED"| CN
  CN -->|"EQUIPMENT_REQUEST"| EQ
  EQ -->|"EQUIPMENT_ALLOCATED"| CN
  CN -->|"MODULE_COMPLETED"| SC
```

---

## 9. Age 1 specification: Environmental Stability

### 9.1 Goal and metrics

Thresholds are those in your note [S] and are **uncalibrated [H]**. `IND-DUST-COV` is the only ID confirmed in code [C]; whether it equals `dust_coverage_index` must be confirmed. Other IDs are proposed in Appendix A.3.

| Metric | Direction | Target | Critical | Code ID |
|---|---|---|---|---|
| Dust coverage index | minimize | ≤ 0.20 | ≥ 0.45 | `IND-DUST-COV` (confirm) |
| Dust deposition rate | minimize | ≤ 0.03 | ≥ 0.10 | proposed |
| Solar array power loss due to dust | minimize | ≤ 0.08 | ≥ 0.25 | proposed |
| Habitat seal dust exposure | minimize | ≤ 0.10 | ≥ 0.30 | proposed |
| Rover visibility degradation | minimize | ≤ 0.15 | ≥ 0.35 | proposed |
| Landing plume disturbance index | minimize | ≤ 0.15 | ≥ 0.50 | proposed |

Failure conditions [S]: dust coverage ≥ 0.60, power loss ≥ 0.35, or mobility availability ≤ 0.50.

### 9.2 Stage ladder

The ladder is your trajectory [S] with `min_maturity` made explicit and each stage tied to real-world evidence.

| Stage | Name | Requires (capability at `min_maturity`) | Real-world anchor |
|---|---|---|---|
| 0 | No dust control | none | Apollo: dust noticed through failures and degradation [E1] |
| 1 | Basic dust awareness | `cap_basic_environmental_sensing` ≥ 1 | Apollo lessons [E1] |
| 2 | Distributed monitoring | `cap_dust_monitoring_network` ≥ 1 | LSIC strategy: detect and monitor [E7] |
| 3 | Dust-aware operations | `cap_dust_aware_mobility` ≥ 1, `policy_dust_safe_route_planning` | LSIC: operational solutions [E7] |
| 4 | Infrastructure-based reduction | `cap_plume_reduced_landing_operations` ≥ 1, `policy_landing_exclusion_zone` | Landing-site selection and prepared pads [E7]; PSI evidence [E4][E5] |
| 5 | Active mitigation | `cap_active_dust_mitigation` ≥ 2, `policy_solar_array_cleaning_priority` | EDS flight demonstration [E3] |
| 6 | Predictive stabilization | All four capabilities ≥ 3 and all targets met | **No flight precedent.** Design target [H] |

### 9.3 Dependency graph (cycle resolved)

Colors: grey = existing baseline; blue = technology; green = capability; amber = policy. The active-mitigation capability is split by level so that its policy dependency is no longer circular (finding R1).

```mermaid
flowchart TB
  classDef base fill:#e5e7eb,stroke:#4b5563,color:#111
  classDef tech fill:#dbeafe,stroke:#1d4ed8,color:#111
  classDef cap fill:#dcfce7,stroke:#15803d,color:#111
  classDef pol fill:#fef3c7,stroke:#b45309,color:#111

  B1["cap_basic_environmental_sensing"]:::base
  B2["cap_basic_surface_mobility"]:::base
  B3["Regolith handling and construction prerequisites"]:::base
  B4["tech_surface_power_basics"]:::base

  T1["tech_lunar_dust_sensor_network"]:::tech
  T2["tech_dust_aware_rover_routing"]:::tech
  T3["tech_landing_pad_regolith_stabilization"]:::tech
  T4["tech_electrostatic_dust_mitigation"]:::tech

  C1["cap_dust_monitoring_network"]:::cap
  C2["cap_dust_aware_mobility"]:::cap
  C3["cap_plume_reduced_landing_operations"]:::cap
  C4a["cap_active_dust_mitigation L1<br/>manual cleaning support"]:::cap
  C4b["cap_active_dust_mitigation L2<br/>scheduled mitigation"]:::cap

  P1["policy_dust_safe_route_planning"]:::pol
  P2["policy_landing_exclusion_zone"]:::pol
  P3["policy_stabilized_pad_landing_requirement"]:::pol
  P4["policy_solar_array_cleaning_priority"]:::pol

  B1 --> T1 --> C1
  C1 --> T2
  B2 --> T2
  T2 --> P1
  C1 --> P1
  P1 --> C2
  T2 --> C2

  B3 --> T3
  T3 --> P2
  T3 --> P3
  C1 --> P2
  P2 --> C3
  P3 --> C3
  T3 --> C3

  C1 --> T4
  B4 --> T4
  T4 --> C4a
  C4a --> P4
  P4 --> C4b
```

### 9.4 Lifecycles

**Technology lifecycle.** The *Deployed* and *Operational* states are what make this simulation-grade: unlocking knowledge is not the same as having hardware working on the surface.

```mermaid
stateDiagram-v2
  [*] --> Locked
  Locked --> Eligible: bottleneck active and relevant
  Eligible --> Blocked: a check fails
  Blocked --> Eligible: blocking condition cleared
  Eligible --> Unlocked: all checks pass
  Unlocked --> Deployed: components enabled and built
  Deployed --> Operational: capability level 1 or higher
  Operational --> Degraded: sustain threshold violated
  Degraded --> Operational: recovered
  Operational --> Retired: superseded
  Retired --> [*]
```

**Stage and age machine** with dwell time before the Age can close:

```mermaid
stateDiagram-v2
  direction LR
  [*] --> S0
  S0: Stage 0 No dust control
  S1: Stage 1 Awareness
  S2: Stage 2 Monitoring
  S3: Stage 3 Dust-aware operations
  S4: Stage 4 Infrastructure
  S5: Stage 5 Active mitigation
  S6: Stage 6 Predictive stabilization
  Dwell: Dwell period
  Age2: Age 2 begins

  S0 --> S1
  S1 --> S2
  S2 --> S3
  S3 --> S4
  S4 --> S5
  S5 --> S6: all targets met
  S6 --> Dwell: within target
  Dwell --> S6: target violated
  Dwell --> Age2: 30 days sustained
```

### 9.5 Age exit and what it unlocks

Exit rule in your note [S]: stage ≥ 5, dust coverage ≤ 0.20, deposition rate ≤ 0.03, and 30 consecutive days of stability. This document recommends `exit_stage = 6` (decision D5), because Stage 6 additionally requires the feedback-driven capabilities at level 3, so targets are met by control rather than by a temporary lull. The setting is configurable. On exit your note lists three research domains as unlocks (regolith traffic networks, environmentally constrained ISRU, and a "surface ecology equivalent") [S]. Treat those as **placeholders** for Age 2 planning; they are not part of this design.

**Stage ordering versus Artemis realism.** [C] Beta is constrained to Artemis-defined plans. The ladder follows the order in which real programs are addressing dust: monitoring and operational avoidance first, landing-site preparation next, and active removal on hardware that has flown. The only stage with no flight precedent is Stage 6.

---

## 10. Code base integration plan

### 10.1 Change list

The design is additive. With `technosphere_enabled = False` the simulation must behave exactly as today for a fixed seed (P7).

| Location [C] | Change | Risk |
|---|---|---|
| `proxima_model/technosphere_engine/` (**new package**) | `engine.py`, `state.py`, `catalog.py` (with validator), `science_ledger.py`, `bottleneck_engine.py`, `unlock_engine.py`, `capability_engine.py`, `policy_gate.py`, `age_engine.py`, `interaction_network.py`, `growth_model.py`, `log.py` | None until wired |
| `world_system/world_system.py` | Build `TechnosphereEngine` when flagged. Call `advance()` after `apply_policies`, every *N* steps. Add `model_metrics["technosphere"]`. Extract inline dust handling into `EnvironmentDynamics`, resolving the existing TODO | Low, flagged |
| `world_system/world_system_defs.py` | New `EventType` members: `TECHNOLOGY_UNLOCKED`, `CAPABILITY_CHANGED`, `POLICY_STATE_CHANGED`, `BOTTLENECK_CHANGED`, `COMPONENT_ENABLED`, `AGE_TRANSITION`. Add a `TechnosphereConfig` dataclass (period, hysteresis *k*, thresholds) | Low |
| `world_system/world_system_builder.py` | `TechnosphereBuilder` alongside the sector builders. Persist and resume `latest_state.technosphere`. In `test` run mode, ignore persisted state | Medium |
| `policy_engine/policy_protocol.py`, `policy_engine.py` | Optional `requires_capability` and `mode`. Add `set_enabled()`. Load catalog policies from the DB in addition to built-ins. Filter `apply_policies` by gate | Medium |
| `policy_engine/metrics.py`, `world_system/evaluation_engine.py` | `PerformanceGoal.critical_value: Optional[float] = None`. `calculate_score` uses it as the baseline when set; otherwise keeps the 2 × target fallback | Low |
| `sphere_engine/science_sector.py` | `get_metrics()` adds `science_by_domain`. Add `set_protected_fraction()`; protected rovers skip the throttle draw. Defaults preserve current behavior | Medium |
| `components/` and `component_templates` | Rover `science_domain` and `protected` fields. Complete the `sphere` tag on all templates. Add per-agent dust coefficients *g* | Low |
| `data_engine/proxima_db_engine.py` | Collections and JSON import/export for `technologies`, `capabilities`, `ages`, `advancement_log` | Low |
| `visualizer_engine/` | Technosphere tab: stage, capability levels, active bottlenecks, advancement log, ledger by domain | Low |
| `documentation/` | New `technosphere.md`. Fill the *Advancement*, *Growth*, and *Dynamics* TBDs. Update `environmental_policies.md` (throttle becomes a safety net) | None |

### 10.2 Code sketches

These are sketches to show the seams, not finished code.

```python
# world_system.py  (inside WorldSystem.step, after the existing policy call)
self.policy.apply_policies(evaluation_result)

if self.technosphere is not None and self.steps % self.technosphere.period == 0:
    record = self.technosphere.advance(
        step=self.steps,
        eval_result=evaluation_result,
        sector_metrics=sector_metrics,
        bus=self.event_bus,
    )
    self.model_metrics["technosphere"] = record.to_dict()
```

```python
# policy_protocol.py  (backward compatible: new members are optional)
class Policy(Protocol):
    id: str
    name: str
    enabled: bool
    requires_capability: Optional[CapabilityRequirement]   # new, default None
    mode: str                                              # new: "auto" | "manual" | "advisory"

    def apply(self, engine, evaluation_result) -> Dict[str, Any]: ...
```

```python
# metrics.py
@dataclass
class PerformanceGoal:
    goal_id: str
    name: str
    metric_id: str
    target_value: float
    direction: str = "minimize"
    weight: float = 1.0
    critical_value: Optional[float] = None    # new
```

```python
# science_sector.py  (throttle draw; defaults keep today's behavior)
for rover in self.science_rovers:
    throttled = (not rover.protected) and (random.random() < self._config.throttle_factor)
    ...
```

### 10.3 Incremental delivery

Each increment ships behind the flag and has an acceptance test.

| # | Increment | Acceptance test |
|---|---|---|
| 1 | `EnvironmentDynamics` extraction; `critical_value` on goals | Flag off: metrics bit-identical to baseline for a fixed seed |
| 2 | Typed `ScienceLedger`; protected-rover mechanism | With *f* = 0, science output identical to baseline; with *f* > 0, matches the §8.1 formula within sampling error |
| 3 | Catalogs, validator, `BottleneckEngine`, `UnlockEngine` with one technology (dust sensor network) | Unlock occurs at the predicted step; block reasons are correct when prerequisites are withheld |
| 4 | `CapabilityEngine`, `PolicyGate`, dust-aware routing | Policy is inactive before capability and active after; hysteresis prevents chatter under noisy metrics |
| 5 | Landing pads, EDS, `AgeEngine`, dwell and age transition | Golden-path scenario reaches Stage 6 and closes Age 1 |

### 10.4 Test plan

| Layer | Tests |
|---|---|
| Catalog | Dependency graph is acyclic at every capability level; all referenced IDs exist; all metric IDs are in the registry |
| Unit | Each check in §7.2 returns the correct reason; hysteresis counters; parameter-effect combination rules |
| Property | Unlocks are monotone (nothing un-unlocks); stage never skips a required capability; no unlock without science, prerequisites, and components |
| Scenario | Golden path (sensors → routing → pads → EDS); starvation path (θ above critical, no protection, expect stall); recovery path |
| Regression | Flag off equals baseline; checkpoint and resume equals uninterrupted run |
| Numerical | §8.1 unlock time and §8.2 fixed point match simulation in a constant-input configuration |

---

## 11. Validation and experiments

There is no "control Moon" and no lunar dust-deposition history for a settled base, so validation combines verification, sensitivity analysis, and identification rather than retrodiction. That is a limitation to state plainly in any publication.

### 11.1 Experiments

| # | Experiment | Purpose | Success criterion |
|---|---|---|---|
| E1 | Numerical verification | Simulation reproduces §8.1 and §8.2 closed forms under constant inputs | Relative error within sampling bounds |
| E2 | A/B: throttle-only versus technosphere-enabled | Quantify the value of the layer | Time-to-target, fraction of time in target, cumulative science delivered, mean throttle |
| E3 | Starvation sweep | Sweep θ_max and *f* to locate the research-poverty boundary | Observed Θ matches §8.1 |
| E4 | Global sensitivity (Sobol or Morris) | Rank drivers of time-to-Stage-6 among *g*ₛ, λ, ρ, δ, η, θ_max, *f* | Ranked list; identifies which parameters most need calibration |
| E5 | Monte Carlo over plume uncertainty | Propagate the wide priors from [E4][E5] | Distribution of stage times and failure probability |
| E6 | System identification | Recover *D*-equation coefficients from logs (SINDy or similar) | Recovered λ + ρ matches configured value; requires the one-unlock-at-a-time rule |
| E7 | Null model on dependency graph | Shuffle catalog edges preserving degree; test whether structure affects stage time | Real catalog differs significantly from shuffled ensemble |
| E8 | Network experiments | Node-removal brittleness; Louvain versus sector partition; Erdős–Rényi null | Identifies single points of failure and hidden coupling |
| E9 | Face validity | Compare qualitative behaviors with Apollo lessons: thermal degradation and abrasion trends [E1][E2] | Directional agreement only. No quantitative Apollo dust data is assumed |

### 11.2 Traceability to your 12-phase methodology [C]

| Your phase | Where addressed here |
|---|---|
| 1. Physical architecture | §2, §5 |
| 2. Functions | §5.3, §7 |
| 3. Studies of Earth analogs | §3 |
| 4. Goals | §9.1 |
| 5. Policies | §7.4, §9.3 |
| 6. Dynamics | §8 |
| 7. System identification and ROMs | §11.1 E6 |
| 8. Assumptions and simplifications | §12.2 |
| 9. Measures of performance | §11.3 |
| 10. Characteristics to monitor | §9.1, §8.4 |
| 11. Sensitivity analysis | §11.1 E4, E5 |
| 12. Adaptive control and RL | §5.6 |

### 11.3 Measures of performance

* Time to each stage; time to Age exit
* Fraction of time inside the Age 1 target band
* Cumulative science delivered and mean throttle (cost of the safety net)
* Upkeep ratio: decommissioning and maintenance flow (μ*T*) over new build
* Interaction health ratio *I*/*T*
* Catalog quality: fraction of catalog entries with `calibrated = true`

---

## 12. Risks, assumptions, and open decisions

### 12.1 Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Uncalibrated dust and plume coefficients make stage timing meaningless in absolute terms | High | Medium | Report relative comparisons (A/B) and sensitivity ranges, not point predictions. Tag every entry `calibrated: false` until fitted |
| Capability chatter near thresholds | Medium | Medium | Hysteresis and dwell (P5), tested in §10.4 |
| Research stalls under high dust | Medium | High | Protected fraction *f* (§8.1); starvation scenario in tests |
| Catalog authoring cost and inconsistency | Medium | Medium | Validator at load; structured predicates; evidence fields |
| Overfitting the design to dust | Medium | Medium | Keep engines domain-agnostic; dust content lives only in catalog data |
| Misuse of Earth constants | Medium | High | Treat Earth values as reference rows only (§8.3); calibrate Beta on Beta |
| Slow-loop overhead | Low | Low | Graph metrics run only in the slow loop; period configurable |

### 12.2 Assumptions

1. Dust is adequately described at first order by a single balance per asset class (§8.2). Cross-coupling between zones is ignored initially.
2. Technology effects are stationary once unlocked; no learning curves yet.
3. Capabilities act only through the parameters they declare (P3).
4. Knowledge is not consumed by use (threshold semantics, decision D1).
5. Sector code retrieved for this review is representative of the repository. Confirm details flagged [C].

### 12.3 Open decisions

| ID | Decision | Options | Recommendation |
|---|---|---|---|
| D1 | Science unlock semantics | Threshold with decay, or consumptive cost | **Threshold with per-domain decay** for knowledge. Use consumptive costs only for physical components (mass, power, time). Note this changes how your note's `cost_science` should be read. **Confirmed** during Phase 2 scoping; implemented as `ScienceLedger` in Increment 2 (§12.4) |
| D2 | Definition of the dust state *D* | One aggregate index, or per-asset-class coverage | **Per-asset-class** (arrays, radiators, habitat seals) with an aggregate for goals. It makes ρ physically meaningful |
| D3 | Slow-loop period *N* | Every step, daily, per lunar cycle | Start near one Earth day of simulated time; make it configurable |
| D4 | Age transition control | Automatic, or operator-approved | Automatic with notification and operator veto |
| D5 | Age exit stage | Stage ≥ 5 (your note) or Stage 6 (recommended) | **Stage 6**, since it encodes feedback-driven stability. Keep configurable |
| D6 | Where dust coefficients live | Environment doc, or component templates | Per-agent *g* in component templates; λ and *D*_crit in the environment doc |
| D7 | Unlocks per evaluation | One, or many | **One**, for identifiability (§7.2) |
| D8 | Policy authoring | Hand-authored first, or RL-distilled | Hand-authored first. Distilled policies enter as `advisory` |
| D9 | Metric ID scheme | Extend `IND-*` or add prefixes | Your call; Appendix A.3 proposes a scheme |
| D10 | Protected fraction *f* | Fixed or computed from §8.1 | Compute from the formula, with a configured minimum. **Confirmed** during Phase 2 scoping; `set_protected_fraction()` mechanism implemented in Increment 2 (§12.4), the computing caller is deferred to Phase 3's `BottleneckEngine` |

### 12.4 D1/D10 rationale: why domains, decay, and a protected fraction

D1 and D10 were confirmed with the user before Phase 2 (Increment 2) was scoped,
per the requirement above that they be revisited explicitly. The reasoning below
is what justifies the recommendation, not just the choice:

- **Why per-domain, not one scalar `S`.** §7.2's unlock evaluation (check 6)
  tests science availability per technology, and different technologies draw on
  different bodies of knowledge — `science: <domain> short by <x>`. A single
  cumulative score can't express "fusion is blocked but dust mitigation is
  fine." Domains are also what §7.1's directed allocation `π_d` reallocates
  across once `BottleneckEngine` exists (Phase 3) — the domain split has to
  exist before that reallocation is meaningful.
- **Why decay, not pure accumulation.** §8.1's fixed point
  `S_d^* = η_d π_d r^{eff}_t / δ_d` only exists because of `δ_d`. Without decay,
  `S_d` is monotonically non-decreasing and every unlock threshold is reached
  eventually no matter how hard the dust throttle bites — the research-poverty
  trap (loop R1, §5.5) would be vacuous. Decay is what makes the trap real: once
  the effective throttle crosses the critical value `Θ = 1 - δS_u/(ηπr)`, the
  ledger decays toward a fixed point *below* the unlock threshold `S_u`, and the
  technology becomes permanently unreachable without intervention.
- **Why a protected fraction, and why computed rather than fixed.** The
  protected fraction `f` is the intervention that breaks the trap: rovers
  exempted from the throttle draw keep producing science even while the sector
  is throttled, raising `r^{eff} = r(1 - θ(1-f))` and therefore the fixed point.
  §8.1 derives the exact floor needed to keep `S_d^*` at or above `S_u` once
  throttle reaches its maximum: `f > 1 - Θ/θ_max`. A fixed constant can't track
  this — the required `f` depends on `θ_max`, `δ_d`, and `S_u`, which vary per
  domain and scenario. Increment 2 builds the mechanism
  (`ScienceSector.set_protected_fraction`) that this formula drives; the caller
  that evaluates the formula from live bottleneck severity is `BottleneckEngine`
  (Phase 3), per `documentation/technosphere_implementation_plan_increment_2.md`.

---

## 13. Roadmap

Start date is the Monday after this draft. Durations are estimates for one developer plus review and will change with your team size.

```mermaid
gantt
  title Technosphere implementation roadmap
  dateFormat YYYY-MM-DD
  axisFormat %b %d

  section Decisions
  Resolve D1 to D10 and freeze schemas :d1, 2026-09-21, 7d

  section Foundations
  EnvironmentDynamics and critical thresholds :f1, after d1, 14d
  Typed science ledger and protected rovers :f2, after d1, 14d

  section Engines
  Catalogs and validator :e1, after f1, 10d
  Bottleneck and unlock engines :e2, after e1, 14d
  Capability engine and policy gate :e3, after e2, 14d

  section Age 1 content
  Sensors and dust-aware routing :c1, after e3, 10d
  Landing pads and EDS :c2, after c1, 14d
  Age engine and transitions :c3, after c2, 10d

  section Evidence
  Calibration and system identification :v1, after c1, 28d
  Sensitivity and A/B experiments :v2, after c3, 21d
  UI tab and documentation :u1, after e3, 21d
```

---

## 14. References (Ported)

Sources marked **verified** were opened or their key statements were confirmed in search results while drafting this document. Section 3.3 and Appendix B list items from your notes that I did not verify.

| Ref | Citation | Status |
|---|---|---|
| E1 | Gaier, J. R. (2005). *The Effects of Lunar Dust on EVA Systems During the Apollo Missions.* NASA/TM—2005-213610. NASA Glenn Research Center | Verified |
| E2 | Calle, C. I., et al. *Active Dust Mitigation Technology for Thermal Radiators for Lunar Exploration.* Earth and Space 2010, ASCE (chapter online 2012). doi:10.1061/41096(366)2 | Verified (abstract) |
| E3 | NASA. *NASA's Dust Shield Successfully Repels Lunar Regolith on Moon* (Blue Ghost Mission 1, concluded 16 March 2025). nasa.gov/image-article/nasas-dust-shield-successfully-repels-lunar-regolith-on-moon | Verified |
| E4 | *Apollo Video Photogrammetry Estimation of Plume Impingement Effects.* arXiv:2104.07669 | Verified |
| E5 | NASA NTRS 20230012810. IEEE DERT paper on 94 GHz Doppler-radar measurement of plume-surface interaction ejecta (title paraphrased; confirm exact title before citing) | Verified (excerpt) |
| E6 | *Understanding the Effects of Geotechnical Properties on Viscous Erosion Rate from Plume Surface Interactions.* arXiv:2504.06944 | Verified (excerpt) |
| E7 | NASA Lunar Surface Innovation Consortium. *Dust Characterization Needs for Dust Mitigation* (DAP 2023 slides). impact.colorado.edu/dap/2023 | Verified (slides; presentation, not peer-reviewed) |
| E8 | Elhacham, E., Ben-Uri, L., Grozovski, J., Bar-On, Y. M., & Milo, R. (2020). Global human-made mass exceeds all living biomass. *Nature*, 588, 442–444. doi:10.1038/s41586-020-3010-5 | Verified |
| E9 | Krausmann, F., Wiedenhofer, D., Lauk, C., Haas, W., Tanikawa, H., Fishman, T., Miatto, A., Schandl, H., & Haberl, H. (2017). Global socioeconomic material stocks rise 23-fold over the 20th century and require half of annual resource use. *PNAS*, 114(8), 1880–1885. doi:10.1073/pnas.1613773114 | Verified |
| E10 | Zalasiewicz, J., Williams, M., Waters, C., et al. Scale and diversity of the physical technosphere: a geological perspective. *The Anthropocene Review* (online 2016), with P. Haff as co-author | Verified via institutional summaries; confirm volume and pages before citing |

---

## Appendix A: Schemas and examples

All values are illustrative [H] unless marked otherwise.

### A.1 Technology entry (revised schema)

```json
{
  "_id": "tech_lunar_dust_sensor_network",
  "name": "Lunar Dust Sensor Network",
  "version": 1,
  "age": "age_1_environmental_stability",
  "branch": "infosphere_environment",
  "cost": {
    "science": { "environmental": 50, "operations": 15 },
    "semantics": "threshold"
  },
  "requires": {
    "technologies": ["tech_lunar_communications_mesh", "tech_environmental_monitoring"],
    "capabilities": [ { "id": "cap_basic_environmental_sensing", "min_maturity": 1 } ],
    "metrics": [
      { "metric_id": "SYS-POWER-RELIABILITY", "op": ">=", "activate": 0.70, "sustain": 0.65 },
      { "metric_id": "INF-SENSOR-COV",        "op": ">=", "activate": 0.40, "sustain": 0.35 }
    ]
  },
  "unlocks": {
    "components": ["comp_dust_sensor_node", "comp_dust_data_aggregator"],
    "policies": []
  },
  "contributes_to": ["cap_dust_monitoring_network"],
  "risks": { "power_load": 0.02, "maintenance_burden": 0.03, "data_complexity": 0.04 },
  "expected_effects": { "bottleneck_low_environmental_observability": -0.20 },
  "evidence": {
    "sources": ["E7"],
    "confidence": "medium",
    "calibrated": false
  }
}
```

`expected_effects` is a **ranking prior only**. It is never applied to state.

### A.2 Capability entry with levels and parameter effects

```json
{
  "_id": "cap_active_dust_mitigation",
  "name": "Active Dust Mitigation",
  "family": "remove",
  "levels": [
    { "level": 1, "name": "Manual cleaning support",
      "requires": {
        "technologies": ["tech_electrostatic_dust_mitigation"],
        "components": [ { "id": "comp_electrostatic_dust_repeller", "min_count": 1 } ],
        "metrics": [ { "metric_id": "SYS-POWER-RELIABILITY", "op": ">=", "activate": 0.80, "sustain": 0.72 } ]
      } },
    { "level": 2, "name": "Scheduled active mitigation",
      "requires": { "policies": ["policy_solar_array_cleaning_priority"] } },
    { "level": 3, "name": "Sensor-triggered mitigation",
      "requires": { "capabilities": [ { "id": "cap_dust_monitoring_network", "min_maturity": 3 } ] } }
  ],
  "parameter_effects": [
    { "param": "dust.removal_rate.asset_surface", "combine": "sum",
      "value_by_level": [0.0, 0.02, 0.05, 0.08] },
    { "param": "sector.maintenance_burden", "combine": "sum",
      "value_by_level": [0.0, 0.01, 0.02, 0.02] }
  ],
  "evidence": { "sources": ["E3"], "confidence": "low", "calibrated": false }
}
```

Level 1 requires only the technology and hardware; level 2 requires the policy; the policy requires level ≥ 1. The cycle in finding R1 is gone.

### A.3 Proposed metric IDs [H]

Only `IND-DUST-COV` exists in the code I retrieved [C]. The rest are proposals; the prefix scheme is your decision (D9).

| Quantity | Proposed ID |
|---|---|
| Dust coverage index | `IND-DUST-COV` (existing) |
| Dust deposition rate | `IND-DUST-DEP` |
| Solar array power loss due to dust | `IND-DUST-PWRLOSS` |
| Habitat seal dust exposure | `IND-DUST-SEAL` |
| Rover visibility degradation | `IND-DUST-VIS` |
| Landing plume disturbance index | `IND-PLUME-DIST` |
| Power reliability | `SYS-POWER-RELIABILITY` |
| Mobility availability | `SYS-MOBILITY-AVAIL` |
| Maintenance burden | `SYS-MAINT-BURDEN` |
| Sensor coverage | `INF-SENSOR-COV` |
| Prediction accuracy | `INF-PRED-ACC` |

### A.4 Age profile

Follows the stage-profile fields in your Advancement doc: preconditions, postconditions, unlocks, goals and weights, evaluation metrics [C].

```json
{
  "_id": "age_1_environmental_stability",
  "name": "Age 1: Environmental Stability",
  "preconditions": {
    "metrics": [ { "metric_id": "SYS-POWER-RELIABILITY", "op": ">=", "activate": 0.60 } ]
  },
  "goals": [
    { "goal_id": "goal_dust_cov",  "metric_id": "IND-DUST-COV",     "direction": "minimize", "target_value": 0.20, "critical_value": 0.45, "weight": 1.0 },
    { "goal_id": "goal_dust_dep",  "metric_id": "IND-DUST-DEP",     "direction": "minimize", "target_value": 0.03, "critical_value": 0.10, "weight": 0.8 },
    { "goal_id": "goal_pwr_loss",  "metric_id": "IND-DUST-PWRLOSS", "direction": "minimize", "target_value": 0.08, "critical_value": 0.25, "weight": 0.8 }
  ],
  "stages": ["stage_0", "stage_1", "stage_2", "stage_3", "stage_4", "stage_5", "stage_6"],
  "exit_stage": 6,
  "exit_conditions": {
    "metrics_within_target": ["IND-DUST-COV", "IND-DUST-DEP", "IND-DUST-PWRLOSS"],
    "dwell_days": 30,
    "no_critical_bottleneck": true
  },
  "postconditions": [ "dust_coverage_sustained_within_target", "all_stage_capabilities_active" ],
  "unlocks_on_exit": ["age_2_placeholder"],
  "evaluation_metrics": { "positive": ["science_delivered"], "negative": ["mean_throttle", "upkeep_ratio"] }
}
```

### A.5 Advancement record (replaces the log in your note)

Severity is **derived**, not decremented, and every evaluation is recorded with reasons.

```json
{
  "_id": "advancement_000421",
  "world_system_id": "world_system_beta_lunar",
  "step": 10104,
  "age": "age_1_environmental_stability",
  "stage": 1,
  "bottlenecks": [ { "id": "bottleneck_lunar_dust_instability", "severity": 0.734, "active": true } ],
  "science": { "ledger": { "environmental": 85, "mobility": 60 }, "allocation": { "environmental": 0.5, "mobility": 0.2 }, "protected_fraction": 0.5 },
  "evaluations": [
    { "technology": "tech_lunar_dust_sensor_network", "passed": true },
    { "technology": "tech_dust_aware_rover_routing", "passed": false,
      "reason": "capability_maturity: cap_dust_monitoring_network needs L2",
      "next_required_actions": ["Deploy dust sensor nodes", "Raise sensor coverage above 0.50"] }
  ],
  "unlocked": ["tech_lunar_dust_sensor_network"],
  "capability_changes": [ { "id": "cap_dust_monitoring_network", "from": 0, "to": 1 } ],
  "policy_changes": [ { "id": "policy_dust_event_logging", "state": "auto" } ],
  "parameter_changes": [ { "param": "sensor.coverage", "from": 0.58, "to": 0.70 } ],
  "remaining_risks": ["dust above target", "landing plume disturbance high"]
}
```

---

## Appendix B: Items in the supplied notes that I could not verify

These were not re-checked during drafting. **Nothing in the architecture depends on them being correctly cited**: the algorithms use standard mathematics (linear recurrences, logistic growth, eigenvector centrality, modularity) that stand on their own. Fix the citations before publication.

| Item in your notes | Used here for | Note |
|---|---|---|
| Acharya, Estevadeordal, & Goodman (2023), multiplexity and interaction capacity; treaty counts and US share | Interaction-capacity concept (§2.3, §8.4) | Verify figures against the paper |
| Bergek et al. (2008), seven TIS functions | Function mapping (§2.3) | Standard reference; not re-opened |
| Blondel et al. (2008), Louvain method | Community detection (§8.4) | Standard reference; not re-opened |
| Haff (2014), "six rules" | Technosphere concept (§2.1) | Concept confirmed via [E10]; the dT/dt = cT attribution is **not** confirmed (§3.3) |
| Marchetti and Nakićenović, logistic substitution | Logistic growth (§8.3) | Logistic form is standard; attribution not re-checked |
| Kremer (1993), Taagepera (1979) | Not used in the model | Population–technology models; "MilTech" label not verified |
| Revealed Comparative Advantage and Assist Matrix | Not used in this architecture | Relevant to Earth-side niche transitions in World System Alpha, not to Beta's Age 1 |
| Seshat, WIPO, UN COMTRADE, UNTC, ew-MFA data sources | Not used | Earth-side data for Alpha |
