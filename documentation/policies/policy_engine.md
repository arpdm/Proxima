# Policy Engine

The policy engine coordinates operational decisions after each simulation step. It maintains an ordered policy roster, runs enabled policies against evaluated conditions, and collects their outcomes. Individual policies determine actions; metric scoring belongs to the evaluation process.

Feedback control relates observations to subsequent actions [1]. Research on autonomic systems similarly separates monitoring, analysis, planning, and execution [2]. These provide conceptual foundations; the execution order and behavior below describe Proxima, not guarantees established by those sources.

## Policy roster and activation

### Description and logic

Maintain an ordered roster. Adding a policy places it last; removing a policy excludes it from future execution. Enabling or disabling changes participation without changing position. Neither disabling nor removing a policy reverses controls it previously applied.

Each policy requires an identifier, descriptive name, activation state, decision rule, and outcome report. Identifiers should be unique. Current registration does not enforce uniqueness or fully validate this contract: duplicate identifiers can cause ambiguous selection and overwritten reports. Selection and activation changes use the first match; removal removes all matches.

### Math

Let $\mathcal{P}$ be the ordered roster, $p$ a policy, $j$ its identifier, and $e_i\in\{0,1\}$ its activation state. Registration appends an entry; removal preserves the order of remaining entries:

$$
\mathcal{P}_{\mathrm{add}}=\mathcal{P}\mathbin{\Vert}(p),
\qquad
\mathcal{P}_{\mathrm{remove}}=(p_i\in\mathcal{P}:j_i\neq j).
$$

The active sequence is:

$$
\mathcal{A}_t=(p_i\in\mathcal{P}:e_i=1),
$$

with the same relative order as the roster. Changing activation sets the selected entry's $e_i$ to zero or one.

### Configuration

| Setting | Current behavior |
|---|---|
| Initial policy order | Dust coverage throttle, then science growth utilization adjustment |
| Initial activation | Both enabled |
| Added policy position | End of roster |
| Missing activation state | Treated as disabled |
| Policy parameters | Defined by each policy; no common threshold or gain |

See [Environmental Policies](environmental_policies.md) and [Science Policies](science_policies.md) for decision rules, equations, and policy-specific configuration. The separate science production-rate policy is not in the initial roster.

## Policy selection and status

### Description and logic

Select a policy by identifier for inspection or management. An unknown identifier produces no selection; an activation or removal request reports that no matching policy was found. The roster view includes identifier, name, and activation state for every entry, including disabled policies.

### Math

For an identifier $j$, selection returns the first matching position:

$$
i^*=\min\{i:j_i=j\},
$$

when the matching set is nonempty. The status view is the ordered sequence:

$$
\mathcal{S}=\bigl((j_i,n_i,e_i)\bigr)_{i=1}^{N},
$$

where $n_i$ is the descriptive name and $N$ is the roster size.

### Configuration

Selection requires an identifier. Status inspection requires no additional settings and does not execute policies or change controls. Missing descriptive names appear as unknown.

## Decision cycle and action order

### Description and logic

After sector activity and environmental updates, evaluate metrics and goals once. Pass that evaluation to every enabled policy in roster order. Policies may also inspect live sector state, so later decisions can observe changes made earlier in the same cycle. The evaluation is not recalculated between policies.

Changes take effect immediately in sector controls; their operational consequences appear in subsequent activity. They do not revise the already completed interval's measurements.

```mermaid
flowchart TD
    A[Complete sector activity and environmental updates] --> B[Evaluate metrics and goals]
    B --> C{More policies in roster?}
    C -- No --> D[Return collected outcomes]
    D --> E[Next activity interval uses updated controls]
    E --> A
    C -- Yes --> F[Select next policy]
    F --> G{Enabled?}
    G -- No --> C
    G -- Yes --> H[Read evaluation and relevant live state; apply decision]
    H --> I{Execution error?}
    I -- Yes --> J[Record error; retain any changes already made]
    I -- No --> K[Collect outcome report when provided]
    J --> C
    K --> C
```

### Math

Let $y_t$ contain the evaluated metrics, scores, and goals. Let $z_t^{(0)}$ be the live world state immediately before policy execution. For enabled policies numbered in execution order:

$$
z_t^{(i)}=\Pi_i\left(z_t^{(i-1)},y_t;c_i\right),
\qquad i=1,\ldots,M,
$$

where $c_i$ is policy configuration and $\Pi_i$ represents a completed policy decision. The resulting controls are used in the next activity interval. This is a description of sequential behavior, not an additional decision algorithm.

Order matters when policies share controls. For a control $u$, if policy $a$ assigns $u_a$ and a later policy $b$ assigns $u_b$:

$$
u_{\mathrm{final}}=u_b.
$$

There is no automatic averaging, priority arbitration, or selection of the stricter constraint. Policies that modify different controls can still interact through sector activity and future measurements.

### Configuration

| Setting | Current behavior |
|---|---|
| Decision frequency | Once after evaluation in each simulation step |
| Execution order | Roster order; no separate priority setting |
| Shared input | One completed evaluation per cycle |
| Additional observations | Live sector state, when a policy requests it |
| Action limits and missing-input responses | Determined by individual policies |
| Conflict handling | Sequential changes; no central conflict resolver |

The initial policies adjust different controls: dust throttling restricts activity, while utilization adjustment changes science growth. Their thresholds remain in the linked policy documents.

## Outcome collection and failures

### Description and logic

Collect each policy's structured outcome under its identifier. A caught execution error produces an error report and execution continues with the next policy. Changes made before the error remain in effect; the cycle is not an all-or-nothing transaction.

Disabled policies produce no outcome. An enabled policy that returns no structured report also leaves no collected entry, even if it changed the world. Policy-reported errors remain part of that policy's outcome.

### Math

For a unique policy identifier $j_i$, the cycle report contains:

$$
R_t[j_i]=
\begin{cases}
q_{i,t}, & \text{a structured outcome is returned},\\
\text{error description}, & \text{execution raises a caught error},\\
\text{no entry}, & \text{the policy is disabled or provides no structured outcome}.
\end{cases}
$$

Here $q_{i,t}$ is the policy's own report. If identifiers repeat, a later collected entry replaces the earlier entry for that identifier; both policies may still have acted.

### Configuration and reporting limits

Error handling is fixed: record the error and continue. There is no automatic retry, rollback, disabling of a failed policy, or restoration of a previous control value.

Reports can contain decisions, affected sectors, and policy-specific measurements. The engine returns the collected report, but the current simulation step does not retain it in the main metrics record. Logging exists, but a complete persistent decision history should not be assumed. An outcome report records what a policy reported doing; subsequent measurements are needed to establish its effect.

## References

1. Åström, K. J., and Murray, R. M. (2008). [Feedback Systems: An Introduction for Scientists and Engineers — Chapter 1](https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-intro_09Aug12.pdf). Princeton University Press. Foundations of feedback, system interactions, and stability analysis.
2. Kephart, J. O., and Chess, D. M. (2003). [The Vision of Autonomic Computing](https://www.cs.tufts.edu/comp/250SA/papers/kephart2003.pdf). *Computer*, 36(1), 41–50. DOI: 10.1109/MC.2003.1160055. Research framework for management through monitoring, analysis, planning, and execution.
