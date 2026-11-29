# Science Sector

The science sector operates battery-powered rovers, measures science production, and accumulates knowledge by domain. It receives completed rovers from construction and supplies fleet measurements to growth policy. Target selection and rover-ordering equations are defined in [Science Policies](../policies/science_policies.md).

NASA rover-planning research identifies energy and other operational constraints as limits on science activity [1]. Proxima represents these through a simplified battery and activity model; it does not implement NASA's planning algorithms. Research on R&D capital discusses knowledge obsolescence [2], but does not establish that scientific knowledge physically disappears or validate Proxima's domain decay rates. Science units, domain efficiencies, and decay are scenario abstractions.

## Operating sequence

The sector reports charging demand before energy allocation. During execution, it selects which rovers are restricted, shares available charging energy among eligible depleted rovers, and lets each remaining rover either operate or charge. It then updates production totals, domain knowledge, and measured growth.

```mermaid
flowchart TD
    A[Report charging demand] --> B[Receive sector energy allocation]
    B --> C{Rover protected from throttle?}
    C -- Yes --> E[Eligible for activity]
    C -- No --> D{Pass random throttle draw?}
    D -- No --> F[Skip operation and charging]
    D -- Yes --> E
    E --> G[Share charging energy among eligible depleted rovers]
    G --> H{Battery sufficient at start of rover step?}
    H -- Yes --> I[Consume battery energy and produce science]
    H -- No --> J[Charge only; produce no science this step]
    I --> K[Aggregate production and update domain knowledge]
    J --> K
    F --> K
    K --> L[Update production history and growth measurement]
```

## Activity restriction and protected capacity

### Description and logic

Unprotected rovers skip a step with probability equal to the current throttle. A skipped rover neither operates nor charges. Protected rovers bypass that draw, but remain subject to battery and charging constraints.

Protection selects the first portion of the fleet in its existing order; it does not select by science domain or productivity. The selection must be explicitly applied. Merely setting a stored fraction does not mark rovers, and newly added rovers start unprotected until selection is applied again.

### Math

For fleet size $N$ and requested protected fraction $f$:

$$
N_p=\operatorname{round}(fN).
$$

Rounding uses nearest-integer rounding with ties to the even integer. With throttle $\theta$, expected eligibility before battery constraints is:

$$
\mathbb{E}[N_{\mathrm{eligible}}]=N_p+(N-N_p)(1-\theta).
$$

Eligibility is not equivalent to actual production.

### Configuration

Throttle and protected fraction default to zero. Ordinary updates clamp both to $[0,1]$. No automatic protected-fleet sizing or domain-priority rule is active. The dust decision rule belongs to [Environmental Policies](../policies/environmental_policies.md).

## Charging demand and rover operation

### Description and logic

A rover requests charging only when its battery cannot support one operating step; it then requests enough energy to fill the battery. The sector's initial demand includes all such rovers before throttle selection. Its internal allocation excludes throttled rovers and uses max-min fair sharing: satisfy small charging needs and redistribute the remaining energy equally among larger needs.

A rover with enough battery operates without drawing grid energy. Otherwise it charges and produces no science during that step, even if charging reaches the operating threshold. Charging is lossless in this model, with no separate charging-rate limit, battery aging, or thermal constraint.

### Math

Let $B_i$ be current battery energy, $C_i$ capacity, $e_i$ operating energy per step, and $y_i$ science output per operation. For valid battery states:

$$
d_i=\begin{cases}
C_i-B_i,&B_i<e_i,\\
0,&B_i\geq e_i.
\end{cases}
$$

Let $\mathcal{E}$ contain eligible rovers needing charge, and $A\geq0$ be allocated grid energy. Their allocations satisfy:

$$
a_i=\min(d_i,\alpha),
\qquad
\sum_{i\in\mathcal{E}}a_i=\min\left(A,\sum_{i\in\mathcal{E}}d_i\right).
$$

The numerical redistribution stops at a remaining budget of $10^{-9}$ or less. For an eligible rover:

$$
(B_i^{+},Y_i,E_{\mathrm{grid},i})=
\begin{cases}
(B_i-e_i,\;y_i,\;0),&B_i\geq e_i,\\
(B_i+a_i,\;0,\;a_i),&B_i<e_i.
\end{cases}
$$

A skipped rover retains its battery energy and produces zero. Grid consumption counts charging energy only; battery energy used for science is a separate quantity.

### Configuration

| Setting | Default | Current interpretation |
|---|---:|---|
| Initial fleet | Empty | Each configured group defaults to one rover |
| Operating power | 0.2 | Multiplied by simulated hours per step to obtain operating kWh |
| Battery capacity | 20 kWh | Also multiplied by the numerical step-duration value |
| Science per operation | 0.5 units | Not multiplied by step duration |
| Science domain | General | One configured domain per rover |
| Initial rover science total | 0 | Separate from the sector cumulative total |

Use nonnegative energy and output parameters, and capacity sufficient for an operating step. The current model does not comprehensively validate these conditions.

**Time-scaling limits:** physical battery capacity should not depend on step duration, but currently does. When initial charge is omitted, the already-scaled capacity is multiplied by step duration again. An explicit positive initial charge is scaled once; a zero or negative value instead initializes a full battery. Initial charge is not clamped to capacity. These behaviors can produce invalid charge levels away from a one-hour step. Science output remains per operation, so changing step duration also changes production per simulated hour.

## Production and domain knowledge

<a id="dynamics"></a>

### Description and logic

Sum actual production by domain and retain a separate cumulative raw science total. Raw cumulative science never decays. Domain knowledge can decay and applies its own conversion efficiency to new production. Once a domain has entered the ledger, it continues to decay during steps with no output. A configured domain with no recorded activity need not appear in the ledger yet.

The ledger records knowledge; it does not itself evaluate technology thresholds or activate capabilities. Protected activity alone does not guarantee a technology unlock or dust mitigation.

### Math

For domain $d$, production $P_{d,t}$, retained knowledge $K_{d,t}$, conversion efficiency $\eta_d$, and per-step decay $\delta_d$:

$$
P_{d,t}=\sum_{i:\,\mathrm{domain}(i)=d}Y_{i,t},
\qquad
K_{d,t+1}=(1-\delta_d)K_{d,t}+\eta_dP_{d,t}.
$$

The separate raw cumulative total $Q_t$ follows:

$$
Q_{t+1}=Q_t+\sum_dP_{d,t}.
$$

For constant production and $0<\delta_d\leq1$, domain knowledge approaches:

$$
K_d^*=\frac{\eta_dP_d}{\delta_d}.
$$

This is an equilibrium, not a universal upper bound: a domain initially above it declines toward it. For $0<\delta_d<1$ and a threshold $K_{\mathrm{target}}>K_{d,0}$, constant production reaches that threshold in finite time if $K_d^*>K_{\mathrm{target}}$; equality only approaches it asymptotically. At zero decay, positive effective production accumulates without a finite equilibrium. These are analytical properties, not an implemented technology-unlock policy.

### Configuration

Domain decay defaults to zero and conversion efficiency to one. Use $0\leq\delta_d\leq1$ and $\eta_d\geq0$; these ranges are modeling requirements rather than automatically enforced validation. Rates are per simulation step and are not automatically recalibrated when step duration changes. Domain knowledge initializes empty and has no configured restored starting balance in the current sector.

## Production-growth measurement

### Description and logic

Compare production at the start and end of a sliding measurement window. This is an endpoint growth estimate, not a regression or a measure of cumulative knowledge growth. The starting observation also becomes the production reference used by growth planning.

### Math

For positive endpoint production $P_a,P_b$ and observation steps $t_b>t_a$:

$$
r=\frac{\log_2(P_b/P_a)}{t_b-t_a}.
$$

The result is base-two growth per step: $r=0$ indicates unchanged output and $r<0$ indicates decline. Fewer than two observations, nonpositive output, or nonpositive elapsed time yields a reported zero; that fallback does not establish stable production.

### Configuration

The sector's initial measurement window is one step; active growth policy replaces it with the duration described in [Science Policies](../policies/science_policies.md). Use at least two observations for a meaningful estimate. History is retained up to approximately twice the configured window. No smoothing, uncertainty interval, or correction for stochastic throttling is applied.

## Fleet additions

### Description and logic

A completed science-rover module addressed to this sector creates one rover using the first configured rover group. It increases fleet count and reduces the pending count if positive. Without a rover configuration, the completion cannot create a rover. Other module types or recipients are ignored.

### Math and configuration

For one accepted completion, fleet count $N$ and pending count $P$ change as:

$$
N^{+}=N+1,\qquad P^{+}=\max(0,P-1).
$$

The first rover group's battery, output, and domain settings govern all additions. There is no domain-specific construction assignment or duplicate-completion detection. Ordering thresholds, pipeline capacity, and target selection remain in the science policies document.

## Metrics and restoration

### Description, math, and configuration

Reports include current output, cumulative raw science, domain knowledge, operational and total rover counts, pending rovers, charging demand, measured growth, and estimated productivity. Charging demand reported after activity describes the updated batteries and can differ from demand used for that step's allocation.

Predefined metric contributions use coefficients from the first rover group for all operational rovers:

$$
M_m=v_mN_{\mathrm{operational}}.
$$

These coefficients are not scaled by step duration or differentiated by domain. The configured contribution can represent dust; it is not a direct physical dust-deposition calculation.

Saved state restores sector totals, pending count, recent output, and growth summary values. A larger saved fleet adds rovers from the first configuration; a smaller saved count does not remove existing rovers and can leave the reported count inconsistent with the actual fleet.

Individual battery states, production history, domain knowledge, protected-rover selections, and random-generator state are not restored by the sector snapshot. Newly created rovers use their initialization settings. A restored productivity summary is also not sufficient to reconstruct the live factors used for subsequent reporting. Restoration therefore preserves selected counters rather than an exact continuation of science activity.

## References

1. NASA Ames Research Center. [Planning & Scheduling Group](https://www.nasa.gov/intelligent-systems-division/autonomous-systems-and-robotics/planning-and-scheduling-group/). Research context for rover operations under energy, timing, and resource constraints; not the source of Proxima's battery equations or scheduling rule.
2. Hall, B. H. (2007). [Measuring the Returns to R&D: The Depreciation Problem](https://www.nber.org/papers/w13473). NBER Working Paper 13473. Economic treatment of R&D depreciation and obsolescence; conceptual context only, not empirical calibration of lunar science decay.
