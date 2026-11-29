# Bottleneck Engine

## Purpose

The bottleneck engine turns measured performance into constraint signals: how far each monitored quantity has moved from its target toward a critical limit, and whether that constraint is active. These signals support technosphere advancement decisions without changing physical state or assuming that an unlocked technology has already improved performance.

This document describes metric assessment, activation history, and aggregation. Research allocation, technology selection, and capability effects belong to the [Technosphere Architecture](../proxima_technosphere_architecture.md). The assessment is age-independent: an environmental age can monitor dust, while another age can supply different metrics and goals.

## Information flow

```mermaid
flowchart TD
    M[Evaluated metric values] --> V{Value, goal, and distinct critical limit available?}
    G[Targets and critical limits] --> V
    V -->|Yes| S[Normalize and clip severity]
    V -->|No| X[Log omission and retain previous activation state]
    S --> H[Apply activation and clearing thresholds]
    P[Previous activation state] --> H
    H --> O[Per-metric severity and active status]
    O --> A[Weighted severity over available results]
    W[Configured weights] --> A
```

Each assessment replaces the available result set. Activation history persists across assessments. The weighted summary is a separate output; it does not have its own activation threshold.

## Severity assessment

**Description and logic.** For each configured metric, compare its observed value with the associated target and critical limit. A severity of zero means the target is met or exceeded in the favorable direction. One means the critical limit has been reached or passed. Intermediate values measure the fraction of the target-to-critical interval traversed.

**Math.** For value $x_m$, target $T_m$, and critical limit $C_m$:

$$
s_m=\operatorname{clip}\left(\frac{x_m-T_m}{C_m-T_m},0,1\right).
$$

For minimize goals, configure $C_m>T_m$; for maximize goals, configure $C_m<T_m$. The same expression handles both orientations. Target and critical limit must use the same units as the observation.

**Configuration.** Select a metric and supply its goal target and critical limit. Direction is represented by the ordering of those limits; assessment does not independently check the goal's direction. A missing value, goal, or critical limit, or equal target and critical values, causes that metric to be logged and omitted. There is no inferred critical-limit fallback.

## Activation and clearing

**Description and logic.** Severity describes the present observation; active status also depends on history. An inactive constraint activates at the upper threshold. An active constraint clears at the lower threshold. Between the thresholds, its state remains unchanged. Separate thresholds reduce repeated switching near a boundary, the same general hysteresis principle illustrated in comparator research [1]. That reference supports the principle, not Proxima's threshold values or physical model.

**Math.** With prior status $a_{m,t-1}\in\{0,1\}$:

$$
a_{m,t}=\begin{cases}
1,&a_{m,t-1}=0\ \land\ s_{m,t}\geq b_{\mathrm{on},m},\\
0,&a_{m,t-1}=1\ \land\ s_{m,t}\leq b_{\mathrm{off},m},\\
a_{m,t-1},&\text{otherwise}.
\end{cases}
$$

All metrics initially start inactive. This mechanism has no dwell timer or consecutive-failure counter. An active bottleneck is not necessarily critical: activation can occur well below severity one.

**Configuration.** The default activation threshold is $0.5$ and clearing threshold is $0.3$. Configuration enforces $b_{\mathrm{off}}<b_{\mathrm{on}}$; the intended range is

$$
0\leq b_{\mathrm{off}}<b_{\mathrm{on}}\leq1.
$$

Range bounds are not separately enforced. If an observation is skipped, retain its previous activation state for the next valid observation; omission does not mean recovery.

## Aggregate severity

**Description and logic.** Summarize all metrics successfully assessed in the latest evaluation using their configured bottleneck weights. Both active and inactive metrics contribute. Skipped metrics contribute neither severity nor weight.

**Math.** Let $V_t$ be the metrics available in the latest assessment:

$$
B_t=\begin{cases}
\dfrac{\sum_{m\in V_t}w_ms_{m,t}}{\sum_{m\in V_t}w_m},&\sum_{m\in V_t}w_m\ne0,\\
0,&\text{otherwise}.
\end{cases}
$$

**Configuration.** Each bottleneck weight defaults to one and is independent of the performance goal's weight. Use nonnegative weights, with a positive total for a meaningful summary; weight validity is not enforced by this assessment. Configure each metric once so its contribution is unambiguous.

The zero fallback also applies before any assessment or when all metrics are omitted. It does not establish that the system is healthy. Changing observation availability changes the aggregate's denominator, so compare summaries alongside metric coverage. A low mean can also conceal an individual critical metric; retain per-metric results for decisions about critical constraints.

## Example

For a minimize goal with target $0.20$, critical limit $0.45$, and default activation thresholds:

| Observation | Severity | Previous status | Result |
|---:|---:|---|---|
| 0.35 | 0.60 | Inactive | Activates |
| 0.30 | 0.40 | Active | Remains active |
| 0.25 | 0.20 | Active | Clears |

If another available metric has severity $0.20$ and weight three, while the first has severity $0.60$ and weight one:

$$
B=\frac{1(0.60)+3(0.20)}{1+3}=0.30.
$$

The aggregate does not replace either metric's activation state. These values illustrate the calculation and are not calibrated environmental thresholds.

## References

[1] Texas Instruments. *Comparator with Hysteresis Reference Design*. [Reference design and supporting analysis](https://www.ti.com/tool/TIPD144). Evidence for using separate switching thresholds to reduce transitions caused by noise; not a validation of technosphere dynamics.
