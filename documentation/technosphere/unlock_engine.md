# Unlock Engine

## Purpose

The unlock engine orders candidate technologies by their relevance to measured constraints and assesses whether their prerequisites are satisfied. It returns priorities and eligibility decisions. The advancement coordinator records a successful unlock; deployment, capability activation, and physical effects occur separately.

Technology definitions belong in the [Technology Tree](technology_tree.md), and severity measurement belongs in the [Bottleneck Engine](bottleneck_engine.md). The [Technosphere Architecture](../proxima_technosphere_architecture.md) defines the broader target design, including the full eligibility pipeline retained below.

## Information flow

```mermaid
flowchart TD
    T[Technology catalog and unlocked technologies] --> C[Exclude already unlocked candidates]
    C --> R[Calculate priorities and sort descending]
    B[Available bottleneck severities] --> R
    P[Relevance, cost, and risk assumptions] --> R
    R --> N{Candidate remains?}
    N -->|Yes| E[Evaluate next candidate in check order]
    M[Observed metrics and prerequisites] --> E
    E --> Q{Enforced checks pass?}
    Q -->|No| F[Record first blocking reason]
    F --> N
    Q -->|Yes| U[Coordinator records unlock and publishes notification]
    U --> S[Stop this advancement evaluation]
    N -->|No| Z[Record no unlock]
```

The diagram shows the combined decision flow. Ranking and eligibility assessment do not themselves change the unlocked set or apply technology effects.

## Candidate ranking

**Description and logic.** Every catalog technology not already unlocked is a candidate. Ranking combines each supplied bottleneck's severity with a technology-specific relevance factor, then divides by cost and a weighted risk penalty. Higher scores are considered first; equal scores retain catalog order.

All supplied severities contribute, regardless of whether their bottlenecks are active. There is no positive-priority requirement: with no bottleneck observations, every candidate scores zero and can still be assessed in catalog order. Requiring active-bottleneck relevance is part of the broader design, not a restriction enforced by this ranking rule.

**Math.** For candidate technology $j$, supplied metrics $m\in\mathcal{M}$, severity $s_m$, relevance factor $e_{jm}$, cost score $c_j$, risk score $r_j$, and risk weight $\lambda_r$:

$$
p_j=\frac{\sum_{m\in\mathcal{M}}s_me_{jm}}
{\max(c_j+\lambda_r r_j,\varepsilon)},
\qquad \varepsilon=10^{-9}.
$$

The relevance factor estimates how strongly a technology addresses a metric. It is a ranking assumption, not an observed benefit, knowledge expenditure, or direct reduction in severity. Cost and risk are comparable scoring inputs, not automatically physical resource quantities.

**Configuration.**

| Setting | Default | Interpretation |
|---|---:|---|
| Relevance factor for each supplied metric | 1.0 | A missing association contributes with unit relevance; use an explicit zero for no contribution |
| Technology cost score | 1.0 | Relative cost used only in ranking |
| Technology risk score | 0.0 | Relative penalty used only in ranking |
| Risk weight | 1.0 | Common multiplier controlling the influence of risk |

Each omitted cost or risk setting receives its default independently. Configure finite, nonnegative scores on consistent scales. Those numeric constraints are not enforced by ranking. The denominator floor prevents division by zero but also turns zero or negative combined cost into a very small denominator; it does not validate the configuration.

Multi-criteria decision research supports documenting scoring assumptions and testing whether rankings change under alternative weights and scores [1]. Proxima's formula is a specific heuristic, not an implementation of the complete referenced appraisal method. Sensitivity analysis is a validation recommendation, not an automatic ranking step.

## Ordered eligibility assessment

**Description and logic.** Evaluate one candidate through the following ordered requirements and report the first failure. The complete target pipeline remains part of the architecture; a requirement marked proposed is not currently verified and cannot block a candidate.

| Order | Requirement | Enforcement |
|---|---|---|
| 1 | Technology is not already unlocked | Enforced; also excluded during normal ranking |
| 2 | Every prerequisite technology is unlocked | Enforced |
| 3 | Required capabilities meet their minimum maturity | Proposed; no blocking assessment yet |
| 4 | Required equipment and infrastructure exist | Proposed; no blocking assessment yet |
| 5 | Every observed metric satisfies its activation condition | Enforced; missing observations and failed comparisons produce distinct reasons |
| 6 | Retained knowledge meets each required domain threshold | Proposed; no blocking assessment yet |
| 7 | Projected effects remain within configured risk limits | Proposed; no blocking assessment yet |
| 8 | Unrelated critical constraints permit advancement | Proposed; no blocking assessment yet |

A successful current assessment therefore establishes only the enforced requirements. A ranking risk penalty does not establish that projected risk limits are satisfied. Under the target knowledge model, eligibility uses retained knowledge thresholds without consuming knowledge; physical deployment costs remain separate.

**Math.** Let $U_t$ be the unlocked set, $P_j$ the prerequisite technologies, and $H_j$ the metric conditions for technology $j$. Current eligibility is

$$
E_j=(j\notin U_t)\land(P_j\subseteq U_t)
\land\bigwedge_{h\in H_j}
\left[\operatorname{available}(x_{m_h})\land
\left(x_{m_h}\mathrel{\circ_h}a_h\right)\right],
$$

where $a_h$ is an activation threshold and $\circ_h$ its comparison operator. Empty prerequisite and condition sets impose no restrictions. In the complete design, eligibility additionally requires capability, equipment, knowledge, projected-risk, and system-stability conditions.

**Configuration.** Supply prerequisite identities and, for each metric condition, the metric, comparison operator, and activation threshold. Supported comparisons are $\geq$, $\leq$, $>$, $<$, and $=$. Every condition must hold. Thresholds must use the observation's units; equality is an exact comparison without a tolerance. There is no sustain threshold or hysteresis in technology eligibility.

A missing observation blocks the candidate rather than counting as compliance. Unsupported operators or malformed condition records are configuration errors, not ordinary eligibility failures. Structural catalog validation does not establish that every operator, threshold, or numeric scoring input is valid.

## Selection and decision records

**Description and logic.** The advancement coordinator assesses candidates in ranked order. Failed candidates do not stop the search. The first passing candidate is added to the unlocked set and announced; no later candidate is assessed in that evaluation. If every candidate fails, or none remain, no technology unlocks.

**Math.** For ranked candidates $(j_1,\ldots,j_n)$:

$$
k^*=\min\{k:E_{j_k}=\mathrm{true}\},
\qquad
U_{t+1}=\begin{cases}
U_t\cup\{j_{k^*}\},&\text{if a passing candidate exists},\\
U_t,&\text{otherwise}.
\end{cases}
$$

**Configuration and outputs.** The current coordinator permits at most one unlock per advancement evaluation; this is not a configurable limit within the unlock assessment. Catalog order resolves ranking ties, while prerequisite and condition order determine which failure is reported first.

Each assessed candidate produces its technology identity, pass/fail outcome, and, on failure, the blocking check and explanation. The advancement record retains attempted assessments and the selected technology. A success does not imply that later candidates were assessed, equipment was deployed, or physical performance improved.

## Example

With one supplied severity $s=0.6$, two technologies have equal relevance $e=1$, no risk penalty, and costs of one and ten:

$$
p_A=\frac{0.6}{1}=0.6,
\qquad
p_B=\frac{0.6}{10}=0.06.
$$

Technology A is considered first. If its prerequisite is unavailable, that failure is recorded and B is considered. If B has no missing prerequisites and its observed metric is $0.16$ against a condition of at least $0.14$, it passes the enforced checks and the coordinator records its unlock. This example does not establish satisfaction of the proposed checks or demonstrate a physical mitigation effect.

## References

[1] Department for Communities and Local Government (2009). *Multi-criteria analysis: a manual*. [Official publication and research guidance](https://www.gov.uk/government/publications/multi-criteria-analysis-manual-for-making-government-policy). Supports transparent criteria, scoring, and sensitivity analysis; does not validate Proxima's priority formula or technology assumptions.
