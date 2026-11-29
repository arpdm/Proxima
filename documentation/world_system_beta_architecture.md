# World System Beta Architecture

## Overview

World System Beta is a lunar-base simulation for examining how resource production, energy, logistics, construction, science, and environmental restrictions interact. It supports experiments on operational policies and provides a test setting for comparison with the Earth-oriented World System Alpha. It does not yet simulate a complete human settlement or demonstrate transferable governance policies.

NASA's Moon to Mars architecture provides context for the combination of science, transportation, infrastructure, and operations [1]. Beta's generic components and simplified physics are not an implementation of an approved Artemis mission plan. Model-description research supports separating purpose, initialization, scheduling, and submodels [2]; the structure below follows those concerns without claiming external validation.

## Logical View

### System boundaries and responsibilities

**Description and logic.** Components perform local operations; sectors allocate work and manage inventories; the world system coordinates updates; evaluation compares performance with goals; policies change selected controls. A run controller manages execution and persistence, while the dashboard presents results and submits run commands.

```mermaid
flowchart TD
    C[Scenario, experiment, environment, and component definitions] --> B[Configuration preparation]
    B --> W[World system]
    R[Run controller] --> W
    W --> E[Energy dispatch]
    E --> S[Sector activity and component operations]
    S --> V[Performance aggregation and environmental update]
    G[Performance goals] --> V
    V --> P[Policy decisions]
    P --> S
    V --> L[Recorded observations]
    L --> U[Dashboard and analysis]
    U --> R
```

**Math.** At the architectural level, let $x_t$ contain inventories, component states, mission progress, and retained performance state; $u_t$ contain controls; and $\xi_t$ represent random draws:

$$
x_{t+1}=F(x_t,u_t,\xi_t;c),
\qquad y_t=H(x_t;c),
\qquad u_{t+1}=\Pi(y_t,x_t;c).
$$

Here $c$ is scenario configuration. These expressions identify responsibilities rather than prescribe a new transition algorithm. Sector execution and event effects occur sequentially within each step; the precise observation and policy timing is defined in [World System Orchestration](sectors/world_system.md).

**Configuration.** Scenario inputs select component populations, resource and battery states, production assumptions, goals, environmental mode, and step duration. There is no universal component health, lifetime, maintenance, or retirement model. Each component has only the operational states described in its sector document.

### Goals and performance evaluation

**Description and logic.** Goals specify a metric, target, direction, and weight. Evaluation adds explicit sector contributions to retained performance values, applies environmental dynamics, then calculates individual scores and target status. Arbitrary sector telemetry is not automatically converted into a performance indicator.

**Math.** For metric $j$, sector contribution $\Delta_{s,j,t}$, and retained value $v_{j,t}$:

$$
\widetilde v_{j,t+1}=v_{j,t}+\sum_s\Delta_{s,j,t}.
$$

Environmental processing transforms this intermediate value where applicable. For an evaluated value $v$, target $T$, and a minimize goal with zero-score baseline $B>T$:

$$
q_{\min}(v)=
\begin{cases}
1,&v\leq T,\\
1-\dfrac{v-T}{B-T},&T<v<B,\\
0,&v\geq B.
\end{cases}
$$

Without a supplied critical baseline, $B=2T$ for positive $T$, otherwise $B=1$. A baseline no greater than the target gives zero for any value above target.

For a maximize goal with positive target:

$$
q_{\max}(v)=\begin{cases}
1,&v\geq T,\\
v/T,&v<T.
\end{cases}
$$

For a nonpositive maximize target, the score is one when achieved and zero otherwise. The maximize rule does not clamp negative values, so the advertised zero-to-one range assumes nonnegative metric values. Target status depends directly on $v\leq T$ for minimize goals and $v\geq T$ for maximize goals. A metric without a goal has unknown status and no score.

**Configuration.** Metric definitions supply identifiers and units; goals supply targets and direction. When multiple goals refer to one metric, the last loaded goal governs its evaluation. Weights are stored but do not produce a global weighted objective or goal-weighted energy dispatch. The database configuration path forwards basic performance-goal settings but not every optional evaluation parameter, including critical baselines. Runtime goal versioning and audited goal injection are not established by the current run-command workflow.

### Policy decisions and growth

**Description and logic.** The default policy sequence applies dust-based activity restriction, then utilization-based science growth adjustment. Policies use evaluated or live sector information and can change controls or submit requests immediately. They do not rerun the activity interval that produced the measurements.

**Math and configuration.** Policy equations, thresholds, activation settings, and ordering rules have one detailed home:

| Responsibility | Definition |
|---|---|
| Policy coordination and error handling | [Policy Engine](policies/policy_engine.md) |
| Dust restriction and target feasibility | [Environmental Policies](policies/environmental_policies.md) |
| Science target selection and rover demand | [Science Policies](policies/science_policies.md) |

Current growth requests additional science rovers through the construction pipeline. It is not a general optimizer for expanding all sectors. There is no active reinforcement-learning training loop, model-predictive optimization, or automatic policy distillation in the baseline execution path.

## Physical View

### Execution, data, and operator control

**Description and logic.** Stored scenario records supply configuration. The run controller constructs the world, advances it, records observations, and handles operator commands. The dashboard reads results and issues commands through stored command records. The world owns sector coordination and a shared event channel; sectors own the meaning and processing of events.

**Math.** With $n$ completed steps of duration $\Delta h$ hours:

$$
t_{\mathrm{simulated}}=n\Delta h.
$$

Wall-clock pacing between updates changes execution speed, not $\Delta h$ or the physical interval represented by a step.

**Configuration.** Run controls include start, bounded or continuous execution, pause, resume, stop, and pacing changes. Repeated-run support records run identifiers, but this alone does not demonstrate statistically independent, identically initialized trials. Component, sector, and environment settings are prepared before world construction; changing a stored record does not imply an immediate live update.

The live-run controller can restore the saved step counter and attach sector snapshots; test mode starts without those snapshots. Restoration is partial: sector-specific omitted state, evaluation history, and random-generator state prevent a general claim of exact checkpoint continuation. Recorded sector observations precede policy actions, so a saved observation need not include requests issued later in that cycle.

### Sector boundaries

| Sector | Main responsibility | Detailed logic, math, and configuration |
|---|---|---|
| Energy | Generation, storage, and demand allocation | [Energy Sector](sectors/energy_sector.md) |
| Science | Rover operations and domain knowledge | [Science Sector](sectors/science_sector.md) |
| Manufacturing | Water, regolith, and helium-3 production | [Manufacturing Sector](sectors/manufacturing_sector.md) |
| Equipment manufacturing | Equipment inventory and resupply | [Equipment Manufacturing Sector](sectors/equipment_manufacturing_sector.md) |
| Transportation | Fuel production assumptions and collection missions | [Transportation Sector](sectors/transportation_sector.md) |
| Construction | Shell production and module assembly | [Construction Sector](sectors/construction_sector.md) |

Energy allocations couple all operating sectors. Manufacturing supplies requested helium-3 to transportation; transportation returns equipment to inventory; equipment inventory supplies construction; construction delivers new science rovers. These connections do not establish a complete physical mass balance: several production rules omit feedstock consumption or external supply limits, as documented by their owners.

## Dynamics

### Environmental feedback

**Description and logic.** Activity contributes to dust exposure; evaluation updates dust; policy restricts selected activities. Default zero removal means persistent residual deposition continues to accumulate. Throttling can slow accumulation but does not clean surfaces.

**Math and configuration.** [Environmental Policies — Dust balance](policies/environmental_policies.md#dust-balance) defines both current balance modes, equations, coefficients, and stability conditions. Flat subtraction is the default; proportional loss is optional. They are not interchangeable. Active removal is currently zero.

### Research feedback

**Description and logic.** Rovers produce science by domain. Domain knowledge can depreciate, while cumulative raw science remains separate. Activity restriction lowers potential production; protecting rovers exempts them from the throttle draw but not battery constraints. The sector does not automatically select protection by bottleneck or activate technologies when knowledge crosses a threshold.

**Math and configuration.** [Science Sector — Production and domain knowledge](sectors/science_sector.md#production-and-domain-knowledge) owns the accumulation equation, equilibrium conditions, and domain parameters. The protected-fleet mechanism defaults to no protection and requires explicit application. Neither a positive protected fraction nor an equilibrium estimate guarantees that an intended technology threshold will be reached.

### Coupled operating constraints

```mermaid
flowchart LR
    A[More science rovers] --> B[Potentially greater science production]
    A --> C[Greater charging and equipment demand]
    A --> D[Potentially greater dust contribution]
    D --> E[Stronger activity restriction]
    E --> F[Lower production and utilization]
    F --> G[Reduced science growth target]
    G --> H[Changed construction demand]
    C --> H
```

These are implemented dependency directions, not guaranteed monotonic outcomes: batteries, stochastic activity, inventory, and mission delays affect realized behavior. A complete autonomous path from research to dust-removal technology remains a design extension.

## Configuration and Data

| Architectural choice | Current setting or limitation | Detailed owner |
|---|---|---|
| Time basis and sector order | Sequential steps; order affects event timing | [World System](sectors/world_system.md) |
| Energy allocation | Proportional by default; max-min alternative | [Energy](sectors/energy_sector.md) |
| Environmental balance | Flat subtraction by default; optional proportional mode | [Environmental Policies](policies/environmental_policies.md) |
| Domain knowledge | Zero decay and unit conversion efficiency unless configured | [Science](sectors/science_sector.md) |
| Performance goals | Per-metric targets and directions; no global weighted optimizer | Goals and performance evaluation above |
| Resume | Saved step plus partial sector restoration in live runs | World System and individual sectors |
| Reproducibility | Multiple random sources; a model seed alone is insufficient | [World System](sectors/world_system.md) |

Configuration preparation does not forward every parameter supported by individual sectors. Availability through a direct scenario configuration must not be confused with availability through stored component records. Record the effective settings, step duration, initial state, sector order, and environmental mode when comparing experiments.

## Decisions / Rationale

The baseline separates local operation, coordination, evaluation, and control so their assumptions can be examined independently. Mathematical detail remains with the subsystem that owns it. Research references support context or methodology only unless a specific implemented equation is explicitly attributed and verified.

| Design direction | Current boundary |
|---|---|
| Agent health, maintenance, and retirement | No shared lifecycle model |
| Versioned goal and policy injection | Run commands exist; a complete audited update workflow is not established |
| Stage advancement and technology unlocks | Domain knowledge exists; automatic advancement is not part of the baseline path |
| Learned policy discovery and distillation | Proposed research workflow, not current operation |
| Bottleneck-directed protected research | Protection mechanism exists; automatic selection is not active |
| Transfer of policies to World System Alpha | Research objective, not a demonstrated result |

Detailed proposed advancement and adaptation remain in [Technosphere Architecture](proxima_technosphere_architecture.md) and its [Implementation Master Plan](technosphere_implementation_master_plan.md). Their proposed mechanisms should be evaluated separately from baseline capabilities. Empty feature placeholders, duplicate diagrams, and speculative tool lists are omitted here.

## References

1. NASA (2024). [Moon to Mars Architecture: Executive Overview](https://www.nasa.gov/wp-content/uploads/2024/12/2024-architecture-executive-overview.pdf). Mission-architecture context for science, infrastructure, transportation, and operations; not certification of Beta's assumptions or Artemis conformity.
2. Grimm, V., et al. (2020). [The ODD Protocol for Describing Agent-Based and Other Simulation Models: A Second Update to Improve Clarity, Replication, and Structural Realism](https://www.jasss.org/23/2/7.html). *JASSS*, 23(2), 7. Guidance on explicit model purpose, scheduling, initialization, and submodels.
