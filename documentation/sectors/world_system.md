# World System Orchestration

The world system coordinates sector initialization, energy allocation, sequential activity, performance evaluation, and policy execution. Sectors own their production and inventory rules; the world system determines when those rules run and how their results reach evaluation and policies.

Simulation research emphasizes explicit initialization, state variables, and process scheduling for reproducible model descriptions [1]. Studies of activation regimes show that update order can affect model behavior [2]. These references motivate documenting the schedule; they do not validate Proxima's sector order or physical assumptions.

## Configuration preparation and initialization

### Description and logic

Combine the world definition, experiment settings, environment, component templates, and selected performance goals. Prepare sector configurations, optionally attach saved sector states, then initialize a shared event channel and the sectors. Initialize evaluation, environmental dynamics, and policies after sector construction.

Component settings use layered precedence: template settings, then template defaults, then instance overrides. Missing templates are skipped. A sector that fails to initialize is logged and omitted while initialization of other sectors continues. This does not guarantee that the remaining world has all dependencies needed to run.

### Math

For a component parameter $k$, the effective setting is:

$$
c_k=\begin{cases}
c_{k,\mathrm{instance}},&\text{if supplied},\\
c_{k,\mathrm{template\ default}},&\text{otherwise, if supplied},\\
c_{k,\mathrm{template}},&\text{otherwise, if supplied},\\
c_{k,\mathrm{component\ default}},&\text{otherwise}.
\end{cases}
$$

For $n$ completed steps of duration $\Delta h$, simulated elapsed time is:

$$
t=n\Delta h.
$$

### Configuration

| Input | Source and behavior |
|---|---|
| Step duration $\Delta h$ | Experiment setting; direct world configuration defaults to one hour when omitted |
| Run length | Experiment setting; stopping is controlled outside the world update |
| Environment | Name, resource assumptions, metric definitions, and dust-loss setting |
| Component population | Template selections, quantities, and instance settings |
| Goals | Selected performance goals with metric, target, direction, and weight |
| Resume option | Defaults to attaching available saved sector state |
| Random seed | Accepted by the underlying model; not sufficient alone to control every random draw used by sectors |

Use a positive step duration. The database preparation path can pass a missing duration through without replacing it with the direct-configuration default. Changing duration also requires reviewing the scaling limits documented by individual sectors.

Only the first active component group is used. If no group exists, preparation returns before adding sectors or goals. With a group present, it prepares all six standard sectors, including empty fleets where no components are supplied. Missing or invalid goal records and non-performance goals are skipped.

Configuration preparation forwards selected settings rather than every option a sector supports. In particular, energy allocation mode, science-domain and protection settings, manufacturing task and target overrides, and the optional proportional environmental mode are not automatically forwarded by the current database preparation path. Construction and transportation accept recognized sector-level overrides. A setting described in a sector document is therefore not necessarily available through every configuration source.

## Energy coordination and sector execution

### Description and logic

Collect nonnegative demand from every non-energy sector that reports it. Demand collection occurs before sector execution and can include planning, such as manufacturing task assignment. Delegate generation, storage, and allocation to the energy sector, then run each participating sector with its assigned allocation.

The standard prepared order is energy dispatch, science, manufacturing, equipment manufacturing, transportation, and construction. Direct world configurations follow their sector insertion order. The energy sector is recognized by its standard identity and is excluded from the ordinary activity loop.

### Math

For raw sector demand $d_{s,t}$:

$$
D_{s,t}=\max(0,d_{s,t}),\qquad D_t=\sum_sD_{s,t}.
$$

The energy sector determines allocations $A_{s,t}$. With valid inputs:

$$
0\leq A_{s,t}\leq D_{s,t}.
$$

For ordered participating sectors $s_1,\ldots,s_m$, the world evolves sequentially:

$$
x_t^{(i)}=\Phi_{s_i}\left(x_t^{(i-1)},A_{s_i,t}\right),
\qquad i=1,\ldots,m.
$$

Here $x$ is shared world state and $\Phi$ denotes sector activity, including any immediate event effects. Later sectors can therefore observe earlier changes; this is not a simultaneous update from a frozen world state.

### Configuration and limits

Allocation mode and energy equations belong to [Energy Sector](energy_sector.md). Without an energy sector, all participating sectors receive zero allocation, but their updates still run: stored energy, mission timers, or bookkeeping may permit activity.

A sector that does not report demand is not advanced by the generic activity loop, though its metrics can still be collected. With no requesting sectors, energy dispatch also does not advance. Returned unused allocations are not reclaimed or redistributed by the world system. Ordinary sector-execution errors are not centrally caught or rolled back.

```mermaid
flowchart TD
    A[Collect sector demands and required task plans] --> B[Clamp negative demand to zero]
    B --> C[Dispatch energy and calculate allocations]
    C --> D[Run participating sectors in configured order]
    D --> E[Deliver events immediately; recipients may buffer work]
    E --> F[Collect sector metrics]
    F --> G[Aggregate metric contributions]
    G --> H[Apply environmental update]
    H --> I[Evaluate goal scores]
    I --> J[Store performance metrics and scores]
    J --> K[Execute enabled policies]
    K --> L[Next simulation step]
    L --> A
```

## Cross-sector communication

### Description and logic

Sectors share one event channel for resource requests, equipment allocations, construction completions, and transport deliveries. Subscribers are notified immediately in subscription order. A receiving sector can update state immediately or buffer work until its own update; the world system provides no universal one-step delivery delay.

For example, equipment manufacturing runs before transportation in the standard order. A delivery buffered during transportation is therefore processed by equipment manufacturing on a later step. An immediate state change received by a sector that has not yet run can affect its current-step activity, even though its energy allocation was already calculated.

### Math and configuration

For an event with ordered recipients $1,\ldots,r$, successful notification effects compose as:

$$
x^{(j)}=\Psi_j\left(x^{(j-1)},e\right),\qquad j=1,\ldots,r.
$$

The event carries its payload and recipient information; each sector defines accepted types and timing. A failed recipient is logged and notification continues to other recipients. Events with no subscribers have no effect. There is no shared acknowledgment, retry, durable event history, or transaction spanning recipient updates.

## Observation, environmental update, and policies

### Description and logic

Collect metrics from every initialized sector that provides them, including energy. Build the step's world snapshot, aggregate performance contributions, update environmental state, and calculate goal scores. Apply policies using that completed evaluation.

Sector metrics are captured before policy execution. Policies can immediately change controls or issue construction requests, but sector activity is not rerun and the snapshot is not recollected. Thus the stored observations and live post-policy state represent different points in the update cycle.

### Math

Let $x_t^*$ be world state after sector execution, $m_t$ the collected observations, $v_t$ evaluated performance, and $u_{t+1}$ policy decisions:

$$
m_t=\mathcal{O}(x_t^*),\qquad
v_t=\mathcal{V}(m_t),\qquad
u_{t+1}=\mathcal{P}(v_t,x_t^*).
$$

These expressions describe responsibilities, not new scoring or control formulas. Environmental evolution can depend on retained performance state as well as the current observations.

### Configuration

Dust loss defaults to zero. Flat subtraction is the default environmental mode; optional proportional loss replaces it and initializes active removal to zero. These modes are not numerically equivalent. Their equations and assumptions are defined in [Environmental Policies](../policies/environmental_policies.md).

Policy roster, execution order, and failure handling are defined in [Policy Engine](../policies/policy_engine.md). The world snapshot retains performance metrics and scores but does not retain the collected policy-outcome report. The world update itself neither writes persistent history nor stops automatically when a goal is reached.

## Resume behavior and reproducibility

### Description and logic

When resume is enabled, attach available saved states to the corresponding sector configurations. Each sector restores only the quantities it supports. The world-level step counter, evaluation state, environmental history, event subscriptions' pending work, and random states are not collectively reconstructed from those sector snapshots.

### Math and configuration

For sector $s$, restoration is a sector-specific mapping:

$$
x_{s,0}=\mathcal{R}_s(c_s,\widehat{x}_s),
$$

where $c_s$ is configuration and $\widehat{x}_s$ is saved state. In general, $x_{s,0}$ need not equal the original complete sector state.

Disable resume for initialization solely from configuration. For repeatable comparisons, keep component populations, sector order, time step, environmental mode, and all random sources consistent. A model seed alone does not guarantee identical results because some sectors use separate random generators. The specific restoration omissions remain documented with each sector.

## Sector responsibilities

| Document | Detailed behavior owned there |
|---|---|
| [Energy](energy_sector.md) | Generation, storage, and allocation |
| [Science](science_sector.md) | Rover activity, batteries, production, and domain knowledge |
| [Manufacturing](manufacturing_sector.md) | Resource extraction, task assignment, and inventory allocation |
| [Equipment manufacturing](equipment_manufacturing_sector.md) | Equipment stock, backlog, and replenishment |
| [Transportation](transportation_sector.md) | Propellant assumptions, collection missions, and delivery |
| [Construction](construction_sector.md) | Shell production and module assembly |

## References

1. Grimm, V., et al. (2020). [The ODD Protocol for Describing Agent-Based and Other Simulation Models: A Second Update to Improve Clarity, Replication, and Structural Realism](https://www.jasss.org/23/2/7.html). *JASSS*, 23(2), 7. Guidance for describing initialization, scheduling, and submodels; not a claim of formal ODD compliance here.
2. [Activation Regimes in Opinion Dynamics: Comparing Asynchronous Updating Schemes](https://www.jasss.org/18/3/8.html) (2015). *JASSS*, 18(3), 8. Research illustrating the importance of activation regimes in agent-based models; not a calibration of Proxima's schedule.
