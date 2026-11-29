# Technosphere Engine

## Purpose

The technosphere engine coordinates advancement at a slower cadence than sector operations. It assesses constraints, adjusts protected research capacity, evaluates candidate technologies, and records the outcome. It owns the unlocked-technology set and advancement history; specialist assessments supply severity and eligibility decisions.

Scheduling, state ownership, and update order are explicit because they affect simulation behavior and reproducibility, as emphasized by the ODD model-description protocol [1]. That research supports the documentation approach, not the validity of Proxima's advancement rules or parameter values.

The [Technosphere Architecture](../proxima_technosphere_architecture.md) remains the target specification. Capability maturity, policy permissions, and stage and age transitions are retained as proposed extensions below. This document describes the coordinator without duplicating the [Bottleneck Engine](bottleneck_engine.md) or [Unlock Engine](unlock_engine.md) calculations.

## Information flow

```mermaid
flowchart TD
    W[Completed sector activity] --> E[Performance evaluation]
    E --> P[Operational policies]
    P --> D{Advancement due?}
    D -->|No| N[Next operational interval]
    D -->|Yes| B[Assess bottlenecks from evaluated metrics]
    B --> A[Aggregate available severities]
    A --> F[Calculate protected research fraction]
    F --> S[Apply protection when science sector is present]
    S --> R[Rank remaining technologies]
    R --> C{Candidate remains?}
    C -->|Yes| V[Assess next candidate]
    V --> Q{Enforced checks pass?}
    Q -->|No| C
    Q -->|Yes| U[Record unlock and publish notification]
    C -->|No| L[Append advancement record]
    U --> L
    L --> N
```

The performance observations precede operational policy decisions. Advancement uses those observations; it does not evaluate completed activity again. Protection changes affect subsequent science activity.

## Advancement scheduling

**Description and logic.** World coordination invokes advancement after performance evaluation and operational policies when the current step is divisible by the configured period. The coordinator itself executes an advancement whenever invoked; scheduling is the world's responsibility.

**Math.** For enable state $e$, step index $t$, and period $N$:

$$
\operatorname{due}(t)=e\land(t\bmod N=0),
\qquad \tau=N\Delta t,
$$

where $\Delta t$ is the operational step duration and $\tau$ the simulated interval between scheduled advancements. This schedule is aligned with step indices, not elapsed time since the coordinator was created.

**Configuration.** Advancement is disabled by default. When enabled, the period defaults to 24 operational steps; that represents one day only when each step is one hour. Supply a positive integer period. Positivity is not explicitly validated by the scheduling path, and zero makes the divisibility calculation invalid.

In the current world integration, the same enable setting also selects proportional environmental dynamics instead of the default flat dust reduction. Enabling advancement therefore changes more than technology decisions. Environmental behavior is described in [Environmental Policies](../policies/environmental_policies.md); comparisons should account for this coupled setting.

## Research protection

**Description and logic.** After bottleneck assessment, map aggregate severity to a protected research fraction and apply it when a science sector is attached. Otherwise, continue technology assessment without applying protection.

The aggregate includes both active and inactive bottlenecks with available results. Protection therefore responds to measured severity, not just activation status. If all results are omitted, the aggregate fallback is zero and this mapping requests zero protection; missing observations are not evidence that constraints have cleared.

**Math.** With aggregate severity $B_t$ and protection ceiling $f_{\max}$:

$$
f_t=\max\left(0,\min(f_{\max},B_tf_{\max})\right).
$$

For valid $0\leq B_t\leq1$ and $0\leq f_{\max}\leq1$, this reduces to $f_t=B_tf_{\max}$.

**Configuration.** The protection ceiling defaults to $0.3$. Use a finite fraction between zero and one; the coordinator does not independently enforce that range. There is no configured minimum or knowledge-feasibility calculation in this mapping. The architectural requirement to size protection from domain production, decay, and unlock thresholds remains a proposed extension.

Protection is reassigned on each advancement. The [Science Sector](../sectors/science_sector.md#activity-restriction-and-protected-capacity) defines how it selects assets and exempts activity from restrictions. Exemption does not provide power, guarantee production, or allocate research across domains.

## Technology selection

**Description and logic.** Pass the latest bottleneck results and unlocked set to technology ranking. Assess candidates in that order, retaining each attempted decision. A failure moves assessment to the next candidate. The first passing candidate is added to the unlocked set, a notification containing its identity and the current step is published, and the search stops.

No candidate remains eligible for repeat selection once its identity is in the unlocked set. If all candidates fail or the catalog is exhausted, advancement still records an outcome without an unlock. No active-bottleneck requirement or positive-priority cutoff is added by the coordinator.

**Math.** Let $U_t$ be the unlocked set and $j_t$ the first passing candidate, if any:

$$
U_{t+1}=\begin{cases}
U_t\cup\{j_t\},&\text{a candidate passes},\\
U_t,&\text{otherwise},
\end{cases}
\qquad |U_{t+1}\setminus U_t|\leq1.
$$

This is an at-most-one-unlock rule per advancement, not per operational interval if advancement is invoked repeatedly.

**Configuration.** Supply the technology catalog, bottleneck assessment, eligibility assessment, and event channel. Prerequisites, metric conditions, ranking assumptions, and unenforced proposed checks are specified in the [Unlock Engine](unlock_engine.md). The one-unlock limit is fixed in the current coordination sequence. Recording an unlock does not deploy equipment, apply declared technology effects, or prove that a capability is operational.

## Retained state and advancement records

**Description and logic.** A new coordinator starts with no unlocked technologies and an empty history. Each normally completed advancement appends one record, whether or not a technology unlocks. This is an in-memory history; durable storage and restoration are not established by appending it.

| Recorded item | Meaning |
|---|---|
| Step index | Operational step supplied for the advancement |
| Attempted evaluations | Candidate identities, outcomes, and first blocking reasons where applicable |
| Selected technology | Identity of the technology unlocked, or no selection |
| Bottleneck results | Available per-metric severity and active status used for the evaluation |

The current record does not include the full ranking, aggregate severity, applied protection fraction, catalog or goal versions, or later capability and policy effects. World coordination does not add this record to its standard observation payload. A record is appended after notification publication; interrupted execution is not a transactional checkpoint.

**Math.** For advancement history $H_n$ and completed record $R_n$:

$$
H_{n+1}=H_n\mathbin{\Vert}[R_n],
\qquad |H_{n+1}|=|H_n|+1.
$$

Here $\Vert$ denotes sequence concatenation. No history-retention limit is configured.

**Configuration and target contract.** Complete restart support must restore unlocked technologies, bottleneck activation history, research protection, and the later capability, policy, and progression states together with world state. The target record should retain observation and configuration provenance plus the resulting decisions and effects. These remain architectural requirements rather than guarantees of the current in-memory record.

## Guided extension sequence

Preserve the established order and state ownership when completing the target architecture:

| Extension | Required integration |
|---|---|
| Directed research | Translate bottleneck demand into domain allocations and feasibility-based protection before future production |
| Complete eligibility | Enforce capability, equipment, knowledge, projected-risk, and unrelated-critical-constraint checks before recording an unlock |
| Capability maturity | After unlocks, assess deployed equipment and operating conditions; recompute declared parameter effects from baseline values |
| Policy permissions | Reassess permissions from capability maturity before subsequent activity; preserve automatic, manual, and advisory modes |
| Stage and age progression | Evaluate cumulative requirements and sustained target compliance; apply authorized goal-profile changes to subsequent evaluation |
| Persistence and observation | Save the resulting state and decision provenance together; verify resumed trajectories against uninterrupted runs |

The coordinator orchestrates these responsibilities; their domain models remain separate. Do not make capability effects direct edits to measured severity, or treat a successful knowledge unlock as deployment.

## Example

With aggregate severity $B=0.6$ and the default ceiling $f_{\max}=0.3$:

$$
f=0.6\times0.3=0.18.
$$

The coordinator requests protection of 18% of science capacity. It then considers technology candidates. If the highest-ranked candidate fails a prerequisite but the next passes all enforced checks, only the second unlocks. The record contains both attempted decisions. At the next advancement, the unlocked technology is excluded from ranking, while protection is recalculated from the new observations.

## References

[1] Grimm, V., et al. (2020). *The ODD Protocol for Describing Agent-Based and Other Simulation Models: A Second Update to Improve Clarity, Replication, and Structural Realism*. Journal of Artificial Societies and Social Simulation, 23(2), 7. [Research article](https://www.jasss.org/23/2/7.html). Supports explicit descriptions of scheduling, state, initialization, and submodels; does not validate the advancement algorithm.
