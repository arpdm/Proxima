# Manufacturing Sector

Manufacturing assigns in-situ resource utilization (ISRU) robots to water extraction, regolith extraction, and helium-3 recovery. It replenishes resource stocks according to configured minimums and fulfills resource requests from other sectors. Equipment provisioning and module assembly belong to [Equipment Manufacturing](equipment_manufacturing_sector.md) and [Construction](construction_sector.md).

NASA describes ISRU as collecting and processing local materials for use in exploration [1]. Helium-3 research considers regolith composition, excavation, heating, and recovery processes [2]. These provide physical context; Proxima implements simplified output rules, not those engineering models. The cited research does not validate the simulation's production rates, energy requirements, concentration distribution, or stock targets.

## Operating sequence

Plan robot tasks once per simulation step, normally before energy allocation so requested energy reflects the selected tasks. During sector execution, reserve stock for requests, operate eligible robots, then apply queued inventory changes and notify recipients.

```mermaid
flowchart TD
    A[Compare stocks with minimum targets] --> B[Divide robot slots by deficiency]
    B --> C[Assign capable robots in task-priority order]
    C --> D[Request energy for assigned modes]
    D --> E[Reserve available stock for buffered requests]
    E --> F{Sector active and allocation positive?}
    F -- No --> G[Set robots inactive; defer queued inventory changes]
    F -- Yes --> H[Visit robots in assignment order]
    H --> I{Pass throttle draw and receive full energy?}
    I -- Yes --> J[Produce resources; queue inventory changes]
    I -- No --> K[Skip robot]
    J --> L[After all robots, apply queued changes and notify recipients]
    K --> L
```

## Stock targets and task priorities

### Description and logic

A task is eligible when its primary output has a stock target and current stock is below the minimum. Rank eligible tasks by absolute deficiency. All robots remain inactive when no task is deficient. The upper target is stored and validated but does not control scheduling or cap production.

Planning uses current physical stock before this step's request deductions. Outstanding requests do not directly increase task priority, and tasks are not replanned after each allocation or production result.

### Math

For task $k$ with primary resource stock $S_k$ and minimum $m_k$:

$$
d_k=\max(0,m_k-S_k).
$$

Only tasks with $d_k>0$ enter the priority list, sorted by decreasing $d_k$. Deficiency compares absolute quantities rather than fractions of targets, production time, or economic importance.

### Configuration

| Resource | Default minimum | Stored upper target |
|---|---:|---:|
| Helium-3 | 20 kg | 300 kg |
| Water | 2 kg | 10 kg |
| Regolith | 20 kg | 100 kg |

Initial stocks default to zero. Target overrides require nonnegative bounds with minimum no greater than maximum; omitted bounds in an override default to zero and 100. Targets can be changed during a run.

Task configuration can replace the primary output and operating mode of the three recognized task categories. It cannot introduce an arbitrary new task category or production process. A valid assignment also requires that the robot support the selected mode. Changing a task's primary-output label does not change what that operating mode actually produces.

## Fleet assignment

### Description and logic

Divide the fleet into whole-number task slots proportional to deficiencies. Allocate remaining slots to the largest fractional remainders, breaking ties in task-priority order. Visit tasks in priority order and assign the first available robots capable of each mode.

Capability matching occurs after slot allocation. Unfillable slots are not redistributed, so some robots can remain idle while resources are deficient. The resulting execution order places assigned robots by task priority, followed by unassigned robots.

### Math

For $N$ robots and total deficiency $D=\sum_kd_k>0$:

$$
x_k=N\frac{d_k}{D},\qquad n_k^{(0)}=\lfloor x_k\rfloor,
\qquad R=N-\sum_kn_k^{(0)}.
$$

Add one slot to each of the $R$ largest fractional remainders. The resulting slot counts satisfy:

$$
\sum_kn_k=N,\qquad 0\leq N_{k,\mathrm{assigned}}\leq n_k.
$$

For four robots and deficiencies of 20 and 10 kg, the raw shares are $8/3$ and $4/3$, giving three and one slots after rounding.

### Configuration

The fleet is empty unless configured; each robot entry defaults to one unit. Robots support all three production modes by default. Capability lists restrict assignments, but efficiency differences and travel or switching costs do not affect robot selection. Completed construction does not automatically expand this fleet.

## Energy gating and activity restriction

### Description and logic

A robot skips its operation with the configured throttle probability. Otherwise, it operates only if the remaining sector allocation covers its full mode demand. A skipped or underpowered robot consumes no energy; remaining energy can serve later robots. Priority therefore determines first access to energy, but a later, less demanding task may still run when an earlier one cannot.

Energy demand is calculated before throttle draws, so requested energy can exceed realized consumption. Inactive sectors request zero. A sector with no allocated energy also performs no production.

### Math

For mode demand $p_i$, hours per step $\Delta h$, throttle $\theta$, and remaining energy $E_i$:

$$
e_i=p_i\Delta h,
\qquad z_i\sim\operatorname{Bernoulli}(1-\theta),
$$

$$
u_i=z_i\,\mathbf{1}[e_i>0\text{ and }E_i\geq e_i],
\qquad E_{i+1}=E_i-u_i e_i.
$$

The equations describe active production modes with positive demand. Dispatch quantities are interpreted as kWh per step, consistent with [Energy Sector](energy_sector.md), despite mixed power and energy labels in the model.

### Configuration

| Setting | Default | Behavior |
|---|---:|---|
| Water mode demand | 5 | Multiplied by hours per step |
| Regolith mode demand | 10 | Multiplied by hours per step |
| Helium-3 mode demand | 50 | Multiplied by hours per step |
| Robot throttle | 0 | Probability in $[0,1]$; ordinary updates are clamped |
| General robot maximum demand | 65 | Stored but does not cap mode demands |
| Sector state | Active | Inactive state suppresses production |

Dust policy supplies activity restrictions; its decision rule is defined in [Environmental Policies](../policies/environmental_policies.md). A saved throttle is restored without the ordinary clamping step, so saved values should also remain in range.

## Resource production

### Description and logic

Each successful operation adds the mode's output to a pending inventory change. Water and regolith output are fixed quantities scaled by efficiency. Helium-3 output depends on processed mass and a newly sampled concentration.

All three modes currently generate resources without consuming feedstock stocks. Helium-3 recovery does not deduct stored regolith. There is no deposit depletion, thermal processing model, coproduct recovery, electrolysis, or metal production.

### Math

For efficiency $\eta$ and configured extraction quantities $w$ and $r$:

$$
Y_{\mathrm{water}}=w\eta,
\qquad Y_{\mathrm{regolith}}=r\eta.
$$

For helium-3 concentration bounds $c_{\min}$ and $c_{\max}$ in parts per billion by mass:

$$
c\sim\operatorname{Triangular}\left(c_{\min},\frac{c_{\min}+c_{\max}}{2},c_{\max}\right),
$$

$$
Y_{\mathrm{He3}}=(1000q\Delta h)\,c\,10^{-9}\eta,
$$

where $q$ is the configured processing-throughput value, interpreted as tonnes per hour because the model multiplies it by step duration. Output is in kilograms.

### Configuration

| Setting | Default |
|---|---:|
| Water output before efficiency | 20 kg per successful operation |
| Regolith output before efficiency | 100 kg per successful operation |
| Helium-3 processing throughput $q$ | 100 tonnes per hour under current scaling |
| Efficiency $\eta$ | 0.9; must satisfy $0<\eta\leq1$ |
| Helium-3 concentration range | 3–8 ppb, from environment resource settings |
| Concentration mode | Midpoint of the configured range |

Use nonnegative production quantities and valid concentration bounds with $c_{\min}<c_{\max}$. The midpoint distribution is a scenario assumption, not a fitted lunar-site distribution.

Water and regolith output are **not** scaled by step duration, while energy demand and helium-3 throughput are. Changing step length therefore changes water and regolith production per simulated hour. At a one-hour step, default outputs are 18 kg water, 90 kg regolith, and an expected 0.000495 kg helium-3 per respective successful operation.

## Resource requests and inventory updates

### Description and logic

Requests require a resource identifier and a positive amount. Process them in stored order using a running available balance for each resource. Fulfill a request only in full; an unfilled request remains queued, and a later smaller request may still be served. Newly produced material is unavailable to these checks until a subsequent step.

Accepted requests queue a stock deduction and recipient notification. After production, apply pending deductions and additions in sequence, then send the associated notifications. Inventory updates are grouped under a lock, but they are not a rollback-capable transaction.

### Math

For request $j$ of quantity $q_j$ and available balance $V_k$:

$$
a_j=\begin{cases}q_j,&V_k\geq q_j,\\0,&V_k<q_j,\end{cases}
\qquad V_k^{+}=V_k-a_j.
$$

For each pending flow $f$, with deduction $c_{k,f}$ and production $g_{k,f}$:

$$
S_k^{(f+1)}=\max(0,S_k^{(f)}-c_{k,f})+g_{k,f}.
$$

Allocated amounts are included in deductions and must not be subtracted twice. Clipping prevents negative stock but does not itself prove conservation when queued deductions exceed available stock.

### Configuration and limits

There are no partial deliveries, request priorities, expiration times, or automatic demand-driven target increases. Stock inspection returns a copy without allocating resources.

If the sector is inactive or receives no energy, request checks still occur, but the update exits before applying pending flows. Accepted allocations can remain uncommitted across steps. Later request checks do not reserve against those older pending flows, so repeated unpowered updates can overcommit stock. The current document therefore does not claim guaranteed atomic allocation or exact conservation under that condition.

## Metrics and restoration

### Description, math, and configuration

Reports include stocks, requested and consumed energy, operational robot counts, sector state, throttle, outstanding requests, and configured metric contributions. For a predefined contribution coefficient $v_m$:

$$
M_m=v_mN_{\mathrm{operational}}.
$$

Contribution definitions come only from the first configured robot group and apply to all operational robots. They are not evaluated separately by robot type or scaled by step duration; no configured fleet produces no contributions.

Saved state can restore stocks, status, throttle, and valid outstanding requests. If the saved fleet count is larger, additional robots use the first configured robot type; smaller saved counts do not shrink the fleet. Pending inventory flows and random-generator states are not included in these sector metrics, so restoration does not guarantee exact continuation or recovery of accepted but uncommitted allocations.

## References

1. NASA. [Overview: In-Situ Resource Utilization](https://www.nasa.gov/overview-in-situ-resource-utilization/). Context for obtaining useful commodities from local space resources; not a specification of the simulation's production rules.
2. NASA Technical Reports Server (2021). [Lunar Helium-3: Mining Concepts, Extraction Research, and Potential ISRU Synergies](https://ntrs.nasa.gov/citations/20210012628). Research on regolith excavation, processing, concentration, and volatile recovery. Proxima does not implement the mining-system design or establish its performance through this reference.
