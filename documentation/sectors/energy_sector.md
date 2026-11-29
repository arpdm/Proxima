# Energy Sector

The energy sector dispatches generators, charges or discharges storage, and allocates available electrical energy among requesting sectors. Generation serves current demand first; storage covers deficits and absorbs surplus. Allocation is based on reported demand before sector activity.

NASA identifies solar generation, storage, and fission power as complementary approaches to lunar operations, with darkness posing a major storage challenge [1]. Storage in Proxima uses a simplified energy balance with fixed conversion efficiencies and reserve bounds. Reference [2] provides broader battery-modeling context; Proxima does not implement the full NREL model. Neither reference validates the simulation's default capacities, efficiencies, or dispatch assumptions.

## Operating sequence and units

All quantities exchanged during a step are treated here as **energy in kWh**. For a step lasting $\Delta h$ hours, a constant power of $p$ kW corresponds to:

$$
E=p\Delta h.
$$

Current configuration and reporting labels mix kW and kWh. Generator output is multiplied by the step duration, so interpreting dispatch quantities as instantaneous power would be inconsistent with storage accounting.

```mermaid
flowchart TD
    A[Receive sector demands] --> B{Any requesting sectors?}
    B -- No --> C[Return without advancing energy state]
    B -- Yes --> D[Clamp negative demands to zero]
    D --> E[Calculate demand plus storage recharge need]
    E --> F[Dispatch generators in configured order]
    F --> G{Generation covers demand?}
    G -- No --> H[Discharge storage in configured order]
    G -- Yes --> I[Charge storage from surplus generation]
    H --> J[Calculate supplied energy and shortage]
    I --> J
    J --> K{All demand covered?}
    K -- Yes --> L[Allocate each sector its full demand]
    K -- No --> M[Apply proportional or max-min fair allocation]
    L --> N[Record energy and storage metrics]
    M --> N
```

An empty demand list skips dispatch and metric updates. A nonempty list whose demands are all zero still permits generation to recharge storage.

## Demand preparation and generation

### Description and logic

Clamp each sector's demand to zero or above. Calculate useful generation as total demand plus the input energy needed to fill every storage unit, accounting for each unit's charging efficiency. Dispatch generators sequentially until that need is covered or the fleet is exhausted.

Generator type labels distinguish solar and nuclear units, but both use the same output equation. Availability is a static multiplier; there is no automatic illumination cycle, fuel depletion, minimum operating output, or ramping constraint.

### Math

For raw sector demand $d_s$, stored energy $C_i$, storage ceiling $C_{\max,i}$, and charging efficiency $\eta_{c,i}$:

$$
D_s=\max(0,d_s),\qquad D=\sum_sD_s,
$$

$$
U=D+\sum_i\frac{C_{\max,i}-C_i}{\eta_{c,i}}.
$$

For generator $j$, with rated power $p_j$, efficiency $\eta_j$, and availability $a_j$:

$$
\overline{G}_j=p_j\Delta h\,\eta_j a_j,
\qquad
G_j=\min\left(\overline{G}_j,\max\left(0,U-\sum_{k<j}G_k\right)\right),
\qquad G=\sum_jG_j.
$$

The recharge calculation assumes valid storage states at or below their ceilings. Unused generating capacity is not produced.

### Configuration

| Setting | Default | Constraint or meaning |
|---|---|---|
| Generator fleet | Empty unless configured | Each entry defaults to one unit |
| Generator type | Solar | Solar and nuclear labels are supported |
| Rated power $p_j$ | 10 | Nonnegative; interpreted as kW before step scaling |
| Efficiency $\eta_j$ | 1.0 | $0<\eta_j\leq1$ |
| Availability $a_j$ | 1.0 | $0\leq a_j\leq1$ |
| Dispatch priority | Configured fleet order | No cost or emissions optimization |

## Storage discharge and charging

### Description and logic

When generation is insufficient, discharge storage units sequentially without drawing below their reserve floors. If generation exceeds demand, charge units sequentially without exceeding their ceilings. Charge and discharge conversion losses are separate. The aggregate dispatch does not charge and discharge storage in the same step.

There are no separate charge or discharge power limits, self-discharge, thermal constraints, or aging effects. A unit can supply all usable stored energy in one step if demand requires it.

### Math

Generation directly serving demand and the initial deficit are:

$$
G_D=\min(G,D),\qquad R_1=D-G_D.
$$

For storage unit $i$, with reserve floor $C_{\min,i}$ and discharge efficiency $\eta_{d,i}$:

$$
W_i=\min\left(\frac{R_i}{\eta_{d,i}},\max(0,C_i-C_{\min,i})\right),
$$

$$
B_i=\eta_{d,i}W_i,\qquad C_i^{+}=C_i-W_i,
\qquad R_{i+1}=R_i-B_i.
$$

Here $W_i$ is energy withdrawn from storage and $B_i$ is energy delivered to demand. For charging, start with surplus $X_1=\max(0,G-D)$:

$$
Q_i=\min\left(X_i,\frac{C_{\max,i}-C_i}{\eta_{c,i}}\right),
\qquad C_i^{+}=C_i+\eta_{c,i}Q_i,
\qquad X_{i+1}=X_i-Q_i.
$$

Here $Q_i$ is input energy consumed while charging. For energy charged and subsequently discharged without other losses, the round-trip efficiency is:

$$
\eta_{\mathrm{round\ trip},i}=\eta_{c,i}\eta_{d,i}.
$$

### Configuration

| Setting | Default before current step scaling | Constraint |
|---|---|---|
| Storage fleet | Empty unless configured | Each entry defaults to one unit |
| Storage type | Lithium battery | Only modeled storage type |
| Energy ceiling | 100 kWh | Nonnegative |
| Reserve floor | 0 kWh | Between zero and ceiling |
| Initial energy | 0 kWh | Use a value between reserve floor and ceiling |
| Charge efficiency | 0.95 | $0<\eta_c\leq1$ |
| Discharge efficiency | 0.98 | $0<\eta_d\leq1$ |
| Charge and discharge priority | Configured fleet order | Earlier units are used first |

The default conversion efficiencies give a round-trip efficiency of $0.931$, or 93.1%, under this simplified model.

**Current scaling limitation:** the numerical step-duration multiplier is applied to the storage ceiling, reserve floor, and initial charge as well as generator output. Physical battery energy capacity should not change with simulation step length. Consequently, changing the step duration currently changes modeled storage size; the table values equal modeled kWh values only at a one-hour step. Initial charge is not automatically validated or clamped to its bounds.

## Supply and sector allocation

### Description and logic

Combine generation used directly with storage discharge. If this covers all demand, allocate each sector exactly its request. Otherwise use the configured allocation rule. Zero-demand sectors receive zero.

Proportional allocation gives every sector the same fraction of its requested energy. Max-min fair allocation gives equal absolute shares, fully satisfies smaller requests, and redistributes their unused shares among larger requests. Neither rule assigns critical-service priorities.

### Math

Total supplied energy $A$ and unmet demand $L$ are:

$$
A=G_D+\sum_iB_i,\qquad L=\max(0,D-A).
$$

For proportional allocation, when $D>0$:

$$
A_s=D_s\min\left(1,\frac{A}{D}\right).
$$

For max-min fair allocation:

$$
A_s=\min(D_s,\alpha),
\qquad \sum_s\min(D_s,\alpha)=\min(A,D).
$$

The common share $\alpha$ is found by repeatedly satisfying demands below the current equal share and redistributing the remainder. In exact arithmetic, both rules satisfy:

$$
0\leq A_s\leq D_s,\qquad \sum_sA_s=\min(A,D).
$$

The current equal-share calculation stops when remaining energy is at most $10^{-9}$ in dispatch units, so a negligible residual can remain unallocated.

### Configuration and example

Allocation defaults to proportional; the alternative is equal sharing with max-min redistribution. Unknown allocation modes are rejected. There are no sector weights or minimum guaranteed allocations.

For demands of 10, 30, and 60 kWh and available supply of 60 kWh:

| Rule | Sector 1 | Sector 2 | Sector 3 |
|---|---:|---:|---:|
| Proportional | 6 kWh | 18 kWh | 36 kWh |
| Max-min fair | 10 kWh | 25 kWh | 25 kWh |

Allocation is a dispatch commitment, not a measurement of final consumption. Sectors can use less than allocated; the energy sector does not recover or redistribute that unused allocation after activity.

## Storage summaries and restoration

### Description and logic

Report supplied energy, requested energy, shortage, total stored energy, total storage ceiling, aggregate state of charge, and component counts. State of charge includes protected reserves; it is not the fraction available for discharge.

### Math

$$
C_{\mathrm{total}}=\sum_iC_i,
\qquad C_{\mathrm{capacity}}=\sum_iC_{\max,i},
$$

$$
\mathrm{SOC}=\begin{cases}
C_{\mathrm{total}}/C_{\mathrm{capacity}},&C_{\mathrm{capacity}}>0,\\
0,&C_{\mathrm{capacity}}=0.
\end{cases}
$$

Aggregate energy deliverable above reserve floors is analytically:

$$
B_{\mathrm{available}}=\sum_i\eta_{d,i}\max(0,C_i-C_{\min,i}).
$$

This last quantity explains usable reserve; it is not a separate current summary metric.

### Configuration and restoration limits

A saved state can restore summary values and increase component counts to saved totals, using the first configured unit of each type for additional components. This requires a configuration of that type; smaller saved counts do not remove configured units.

Individual battery charge is initialized from component configuration, not reconstructed from the saved aggregate charge. After the next dispatch, storage summaries are recalculated from those component states and can differ from the restored totals. Summary restoration therefore does not reproduce the previous battery state exactly. Component fleets also do not automatically expand in response to construction completions.

## References

1. NASA (2020). [NASA Seeks Ideas from the Public for Powering Exploration on the Moon](https://www.nasa.gov/centers-and-facilities/marshall/nasa-seeks-ideas-from-the-public-for-powering-exploration-on-the-moon/). Lunar-night energy challenges and research into solar, fission, and storage technologies.
2. DiOrio, N., et al. (2015). [Technoeconomic Modeling of Battery Energy Storage in SAM](https://www.nrel.gov/docs/fy15osti/64641.pdf). NREL/TP-6A20-64641. Battery modeling and conversion-efficiency treatment; the simulation uses a simplified energy balance rather than the report's full battery model.
