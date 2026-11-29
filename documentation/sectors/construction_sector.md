# Construction Sector

Construction produces structural shells for stock and assembles requested modules from shells and specialized equipment. Other sectors request modules; equipment manufacturing supplies equipment; completed modules return to the requesting sector.

NASA's MMPACT research examines autonomous construction with regolith-based materials and identifies feedstock handling, power, and site preparation as dependencies [1]. Research on robotic lunar assembly addresses material transport, alignment, and joining [2]. These support the separation of material production and assembly. Proxima's generic shells, processing times, energy demands, and material quantities are simulation assumptions, not validated lunar construction specifications.

## Operating sequence

Each step processes printing robots first, advances existing assembly projects with remaining energy, then assigns new projects. A newly started printing job can progress immediately; a newly assigned assembly project first progresses on the following step. Completed projects are removed before the queue-processing cycle ends.

```mermaid
flowchart TD
    A[Receive module request] --> B[Queue request with shell and equipment requirements]
    P[Print shells when stock is below threshold] --> S[Shell inventory]
    B --> C{Project slot and idle assembler available?}
    C -- No --> W[Wait for a later step]
    C -- Yes --> D{Required equipment available?}
    D -- No --> E[Request missing equipment once]
    E --> F[Equipment manufacturing]
    F --> G[Equipment inventory]
    G --> D
    D -- Yes --> H{Enough shells?}
    S --> H
    H -- No --> W
    H -- Yes --> I[Deduct resources and assign assembler]
    I --> J{Assembly starts?}
    J -- No --> K[Return resources; keep request queued]
    J -- Yes --> L[Advance on later steps when fully powered]
    L --> M[Complete module; free assembler; notify requesting sector]
    M --> N[Remove completed request]
```

## Request intake and equipment supply

### Description and logic

A request specifies the receiving sector, module type, and a positive shell quantity. The module catalogue determines its equipment requirement: one unit of the mapped equipment type, or none if no mapping exists. Valid requests join the queue in arrival order.

When a project slot and an idle assembler are available, check equipment before shells. Request missing equipment once per project, then wait for delivery. Equipment deliveries addressed to construction increase recognized inventory types; unknown types are ignored. A request blocked by materials can be bypassed by a later request that is ready.

### Math

For request $j$, let $s_j>0$ be required shells and $e_{j,k}$ required units of equipment type $k$:

$$
e_{j,k}=\begin{cases}
1, & k\text{ is the equipment type mapped to module }j,\\
0, & \text{otherwise}.
\end{cases}
$$

With inventory $E_k$, the equipment shortfall is:

$$
d_{j,k}=\max(0,e_{j,k}-E_k),
\qquad E_k^{+}=E_k+d_k^{\mathrm{delivered}}.
$$

### Configuration

Request shell quantities are positive counts; nonpositive requests are rejected. Equipment requirements come from the shared module catalogue. Initial equipment stocks default to zero. There is no delivery timeout or automatic retry after the first equipment request. Stock remains shared until a project starts; an outstanding equipment request does not reserve future stock for that project.

## Shell production and material accounting

### Description and logic

An idle printer starts one shell when current stock is below the storage threshold. A powered work step reduces its remaining processing time; completion adds one shell and records its regolith consumption.

The threshold checks completed stock only. Shells already being printed can finish after the threshold is reached, so inventory can exceed it. Regolith use is accumulated at completion, but production does not check or deduct an external regolith supply.

### Math

Let $S_t$ be shell stock, $C_s$ the start threshold, $c_{i,t}\in\{0,1\}$ a printer completion, and $m_i$ regolith per shell. For projects successfully started during the step, collected in $\mathcal{J}_t$:

$$
\text{Start printer }i\iff i\text{ is idle and }S<C_s,
$$

$$
S_{t+1}=S_t+\sum_i c_{i,t}-\sum_{j\in\mathcal{J}_t}s_j,
\qquad
M_{t+1}=M_t+\sum_i m_i c_{i,t}.
$$

Here $M_t$ is cumulative recorded regolith use. Resources returned after a failed assembly start have no net effect on this balance.

### Configuration

| Setting | Default | Meaning |
|---|---|---|
| Initial shells | 0 | Completed shells available for assembly |
| Shell start threshold $C_s$ | 10 | Nonnegative stock level controlling new print jobs |
| Printing fleet | No robots unless configured | Each fleet entry defaults to one robot |
| Printing duration | 80 hours | Converted to work steps as described below |
| Regolith per shell $m_i$ | 200 kg | Recorded on completion |
| Printing efficiency | 0.9 | Stored but does not affect output, duration, or consumption |

## Energy allocation and work progress

### Description and logic

Robots receive energy sequentially: printers in fleet order, then active assembly projects in queue order. Each working robot either receives its full step requirement or makes no progress. Energy left unused by an underpowered robot remains available to later robots. There is no proportional slowdown or fairness allocation.

Demand is measured from robots already working before sector execution. Idle printers that start during the step were absent from that demand estimate, which can delay their first powered step.

### Math

Let $\Delta h>0$ be simulated hours per step, $p_i$ the configured hourly demand interpreted as kW, and $\tau_i$ the configured processing duration in hours:

$$
\varepsilon_i=p_i\Delta h,
\qquad n_i=\left\lfloor\frac{\tau_i}{\Delta h}\right\rfloor.
$$

For each working robot in execution order, with remaining energy $B_i$ and remaining work counter $r_i$:

$$
x_i=\begin{cases}1,&B_i\geq\varepsilon_i,\\0,&B_i<\varepsilon_i,\end{cases}
\qquad
B_{i+1}=B_i-x_i\varepsilon_i,
\qquad
r_i^{+}=r_i-x_i.
$$

A powered update that brings the counter to zero or below completes the job. Thus a zero initial counter still requires one powered update. For uninterrupted operation, effective work duration is:

$$
\tau_{i,\mathrm{effective}}=\max(1,n_i)\Delta h.
$$

### Configuration

| Setting | Printer default | Assembler default |
|---|---|---|
| Hourly demand $p_i$ | 65 | 50 |
| Work duration $\tau_i$ | 80 hours | 60 hours |
| Efficiency | 0.9, unused | 0.9, unused |

The model multiplies the configured demand by hours per step. The consistent interpretation is therefore kW for hourly demand and kWh for the step budget, although existing configuration and reporting labels mix power and energy units. Use the same energy basis for allocations and consumption. Prefer durations that are positive multiples of the step length; truncation otherwise shortens modeled work. Printing priority can delay assembly under limited energy.

## Project admission, assembly, and completion

### Description and logic

Advance existing projects before admitting new ones. A new project needs a free project slot, an idle assembler, sufficient shells, and its required equipment. Deduct materials when assigning it. If assembly cannot start, return those materials and leave the request queued.

On completion, free the assembler, count the completed module, and notify its requesting sector. A freed assembler can receive another project in that same cycle, but does not work on the new project until a later step. Construction does not automatically expand its own robot fleets from completed modules.

### Math

Let $A$ be active projects, $A_{\max}$ the concurrency limit, and $I$ idle assemblers. Admission requires:

$$
A<A_{\max},\qquad I>0,\qquad S\geq s_j,
\qquad E_k\geq e_{j,k}\quad\text{for every }k.
$$

A successful start changes inventories and active work:

$$
S^{+}=S-s_j,\qquad E_k^{+}=E_k-e_{j,k},\qquad A^{+}=A+1.
$$

A completion decreases active work by one and increases the step's module-completion count by one. With a fixed fleet and unchanged limit:

$$
A\leq\min(A_{\max},N_a),
$$

where $N_a$ is the number of assembly robots.

### Configuration

Maximum concurrent projects defaults to three and must be nonnegative; zero prevents new starts. The assembly fleet is empty unless configured, with one robot per fleet entry by default. Assembly duration depends on the assigned robot, not module complexity or shell quantity. No cancellation-and-refund workflow is provided for projects already underway.

## State restoration and reporting

### Description and logic

Saved state can restore shell and equipment stocks, cumulative regolith use, and detailed requests. A saved queue count alone is informational and cannot reconstruct projects. In-progress requests return to the queued state because robot assignments and remaining work are not restored.

This restart does not automatically refund materials already deducted before saving. Requeued work can therefore require the same resources again. A restored equipment-request marker can also prevent a replacement request if the corresponding delivery is not restored elsewhere.

### Math and configuration

If saved robot counts exceed the configured fleet, additional robots are created using the first available configuration of that type:

$$
N_{\mathrm{added}}=\max(0,N_{\mathrm{saved}}-N_{\mathrm{configured}}).
$$

This requires a configuration for that robot type; a lower saved count does not shrink the fleet. Robot work progress is not recovered. Per-step counters reset on restoration.

Reports include fleet sizes, busy assemblers, shell and equipment stocks, cumulative regolith use, requested and consumed energy, robots paused by insufficient energy, shell and module completions, and request details. The queue count includes active requests, not just waiting projects; when the live queue is empty it can instead show the saved informational count. These reports do not establish an exact resumable production state.

## References

1. Edmunson, J., et al. (2020). [Moon to Mars Planetary Autonomous Construction Technology (MMPACT): Lunar Surface Construction Activity at NASA Marshall Space Flight Center](https://ntrs.nasa.gov/citations/20205007535). NASA conference paper. Research on regolith construction materials, autonomous production, and dependencies including power and feedstock provision.
2. NASA (2026). [Autonomy for Lunar Surface Infrastructure Construction](https://ntrs.nasa.gov/api/citations/20260003388/downloads/Autonomy_for_Lunar_Surface_final_v3.pdf). Research on coordinated robotic transport, structural alignment, and joining for lunar infrastructure.
