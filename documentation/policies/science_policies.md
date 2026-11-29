# Science Policies

Science growth policy selects a production target according to current rover utilization, then requests additional fleet capacity through a horizon-based planning rule. The utilization adjustment is enabled by default. A separate fixed-growth policy is available but is not in the initial policy roster.

NASA research on rover science planning supports combining forward planning with decisions informed by current operational and resource constraints [1]. It does not establish Proxima's utilization threshold, growth multiplier, or fleet expansion rate; these are scenario assumptions.

## Utilization-based growth selection

### Description and logic

Compare the fraction of operational rovers with a threshold. Select the normal multiplier at or above the threshold and the reduced multiplier below it. Apply the selected multiplier and planning duration immediately to the fleet-demand calculation.

The reduced multiplier changes the target; it does not prohibit orders. Existing requests remain in the pipeline. Operational status reflects the latest activity interval, so power shortages and dust restrictions can affect the decision. The policy uses live fleet measurements rather than metric scores.

### Math

Let $N$ be total rovers, $N_o$ operational rovers, $v$ measured utilization, and $v_{\min}$ the threshold:

$$
v=\begin{cases}
N_o/N, & N>0,\\
0, & N=0,
\end{cases}
\qquad
b=\begin{cases}
b_{\mathrm{normal}}, & v\geq v_{\min},\\
b_{\mathrm{reduced}}, & v<v_{\min}.
\end{cases}
$$

Here $b$ is a dimensionless production multiplier over the growth duration, not an annual percentage or an exponential growth coefficient. A multiplier of two describes doubling; one describes a constant target; one-half describes a declining target for a fixed reference output.

### Configuration

| Setting | Default | Interpretation |
|---|---|---|
| Utilization threshold $v_{\min}$ | $0.70$ | Fraction in $[0,1]$ |
| Normal multiplier | $2.0$ | Positive target multiplier |
| Reduced multiplier | $0.5$ | Positive target multiplier selected below threshold |
| Growth duration $T$ | 180 simulated days | Converted to simulation steps |
| Affected sector | Science | Missing sector is skipped |

With $\Delta h>0$ simulated hours per step:

$$
T=\frac{180\times24}{\Delta h}.
$$

The duration is currently fixed by the policy, while the threshold and multipliers are policy settings. Missing operational and total counts fall back to zero and one respectively. If the sector cannot accept growth control, the decision is reported without applying it. There is no smoothing or separate recovery threshold, so decisions can alternate near the threshold.

```mermaid
flowchart TD
    A[Read latest operational and total rover counts] --> B{Utilization at or above threshold?}
    B -- Yes --> C[Select normal multiplier]
    B -- No --> D[Select reduced multiplier]
    C --> E[Calculate future production target and effective productivity]
    D --> E
    E --> F[Estimate required fleet]
    F --> G[Subtract forecast fleet including pending requests]
    G --> H[Limit request by remaining pipeline capacity]
    H --> I{Positive request?}
    I -- Yes --> J[Request rover construction; increase pipeline count]
    I -- No --> K[Keep existing fleet and pending requests]
    J --> L[Reassess after next activity interval]
    K --> L
    L --> A
```

## Production target and fleet demand

### Description and logic

Project production to a planning horizon, divide by estimated output per rover, and round up to a whole fleet. This is a repeated forecasting rule. Model predictive control additionally solves a constrained optimization problem [2]; the current policy does not perform that optimization.

This section defines the growth-planning equations. Rover operation, power allocation, production history, and growth-rate measurement are described in [Science Sector](../sectors/science_sector.md).

### Math

For current simulation step $t$, horizon $H$, and production reference $S_{\mathrm{ref}}$:

$$
S_{\mathrm{target}}=S_{\mathrm{ref}}\,b^{(t+H)/T}.
$$

The current reference is production at the beginning of the retained measurement window, with current production used when a positive reference is unavailable. However, the exponent uses absolute simulation time, not elapsed time from that window's start. Consequently, this is not a consistently rebased exponential trajectory and should not be described as guaranteed doubling every 180 days.

Estimated productivity is:

$$
p_{\mathrm{eff}}=p\,a\,(1-\theta),
\qquad
a=\begin{cases}
N_o/N, & N>0,\\
1, & N=0,
\end{cases}
$$

$$
N_{\mathrm{req}}=\begin{cases}
\left\lceil S_{\mathrm{target}}/p_{\mathrm{eff}}\right\rceil,
& p_{\mathrm{eff}}>0,\\
0, & p_{\mathrm{eff}}\leq0.
\end{cases}
$$

Here $p$ is nominal science output per rover per step and $\theta$ is the dust restriction. Production and productivity must use the same time basis. The operational fraction $a$ can already reflect dust restrictions; multiplying it by $1-\theta$ can count the same restriction twice. Protected rover capacity is not separately represented in this estimate.

### Configuration

| Setting | Current value or source |
|---|---|
| Planning horizon $H$ | Default 60 steps; independently configurable |
| Nominal productivity $p$ | First configured rover type; fallback 0.5 science units per rover per step |
| Production reference | Measured production history |
| Operational fraction $a$ | Recomputed from current rover status |
| Dust restriction $\theta$ | Supplied by [Environmental Policies](environmental_policies.md) |

Use $H\geq0$, $T>0$, and consistent step units. The horizon is not automatically set equal to delivery lead time. Zero productivity produces zero calculated demand as a fallback; it does not mean the production target is satisfied. A zero production reference also prevents this rule from generating a positive target on its own.

## Fleet forecast and construction requests

### Description and logic

Estimate future fleet capacity from total rovers, expected losses, and outstanding requests. Add a safety margin to required capacity, subtract the forecast fleet, and cap new requests by available pipeline space. Submit one construction request per rover and increase the pending count immediately.

All outstanding requests count toward the forecast, regardless of expected arrival date. Completed construction adds rovers and reduces the pending count; an assumed delivery date does not activate them automatically.

### Math

Let $P$ be pending rovers, $\ell$ expected losses, $\beta$ the safety margin, and $C$ maximum pending capacity:

$$
N_{\mathrm{fore}}=\max(0,N-\ell+P),
$$

$$
q_{\mathrm{needed}}=
\max\left(0,\left\lceil(1+\beta)N_{\mathrm{req}}\right\rceil-N_{\mathrm{fore}}\right),
$$

$$
q_{\mathrm{ordered}}=\min(q_{\mathrm{needed}},C-P),
\qquad 0\leq P\leq C.
$$

For positive orders, the pending count becomes:

$$
P^{+}=P+q_{\mathrm{ordered}}.
$$

The capacity equation assumes a valid pending count. If pending capacity already exceeds the limit, the current calculation can yield a negative capped quantity; only positive quantities generate construction requests.

### Configuration

| Setting | Default | Interpretation |
|---|---|---|
| Safety margin $\beta$ | $0.10$ | Nonnegative fractional buffer on required fleet |
| Pending capacity $C$ | 10 rovers | Nonnegative integer limit |
| Expected losses $\ell$ | Zero | Current static estimate; no automatic failure forecast |
| Nominal lead time | One, described as a month | Reporting assumption; does not schedule completion or filter pending arrivals |

The lead-time label is inconsistent with the step-based time used in its reported arrival estimate. Delivery timing must be taken from construction completion, not from that estimate.

For example, if required fleet is 20, forecast fleet is 14, the safety margin is 10%, and five of ten pipeline slots are occupied:

$$
q_{\mathrm{needed}}=22-14=8,
\qquad q_{\mathrm{ordered}}=\min(8,10-5)=5.
$$

## Fixed-growth alternative

### Description and logic

The optional fixed-growth policy selects a constant multiplier without inspecting utilization. It then invokes the same fleet-demand rule described above. It is not active in the default roster and is not merely a passive monitor.

### Math and configuration

Its current settings are:

$$
b=2,\qquad T=\frac{180\times24}{\Delta h}.
$$

These are fixed policy values. Running this policy alongside utilization adjustment can trigger two ordering calculations in the same cycle; later calculations see earlier pending requests. Policy ordering and error handling follow [Policy Engine](policy_engine.md).

## Decision reporting

The active policy reports its utilization decision and affected sector. Fleet measurements expose operational and total counts, pending rovers, production, and estimated productivity. Calculated unmet rover demand is not currently included in those measurements, so the policy's reported deferred-demand count falls back to zero. It is not evidence that demand is absent.

Assess realized growth from subsequent production and completed deliveries. Selecting a multiplier or issuing construction requests does not establish that the production target is achievable under power, dust, or manufacturing constraints.

## References

1. Spanovich, N., et al. (2022). [Balancing Predictive and Reactive Science Planning for Mars 2020 Perseverance](https://ntrs.nasa.gov/citations/20230006994). NASA/JPL preprint. Evidence for combining advance planning with current rover state and resource constraints.
2. do-mpc project. [Basics of Model Predictive Control](https://www.do-mpc.com/en/develop/theory_mpc.html). Technical formulation of finite-horizon prediction and constrained optimization, used here to distinguish MPC from the current forecasting rule.
