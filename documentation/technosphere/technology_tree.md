# Technology Tree

## Purpose

The technology tree is the catalog of technologies available for technosphere advancement. It defines identities, prerequisite relationships, metric conditions, ranking inputs, and declared effects. The catalog describes possible technologies; the [Technosphere Engine](technosphere_engine.md) separately retains which technologies have unlocked.

Despite its name, the dependency structure is a directed graph: a technology can require several predecessors, and several technologies can share a prerequisite. A valid prerequisite graph must be acyclic. Such a graph admits an ordering with prerequisites before dependents [1]; this structural property does not establish that physical or metric conditions are achievable.

The [Unlock Engine](unlock_engine.md) defines ranking and eligibility calculations. The [Technosphere Architecture](../proxima_technosphere_architecture.md) defines the fuller proposed catalog and deployment lifecycle.

## Information flow

```mermaid
flowchart TD
    T[Technology definitions] --> I[Check required fields and unique identities]
    T --> M[Check condition metric references]
    K[Known metric definitions] --> M
    T --> R[Check prerequisite references]
    T --> C[Check dependency cycles]
    I --> E[Collect detected structural errors]
    M --> E
    R --> E
    C --> E
    E --> D{Errors reported?}
    D -->|Yes| A[Correct catalog definitions]
    A --> T
    D -->|No| V[Structurally accepted catalog]
    V --> U[Ranking and eligibility assessment]
```

The checks collect detected errors rather than deliberately stopping after the first field or reference problem. This is not a complete schema validator or a guarantee that malformed records cannot interrupt validation. The diagram describes the intended preparation workflow; validation does not itself unlock technologies or control simulation execution.

## Entry structure

**Description and logic.** Each entry supplies a stable identity, a display name, prerequisite identities, and metric conditions. Optional ranking assumptions influence consideration order; declared effects describe intended parameter changes but are not applied by catalog validation or current unlock coordination.

**Configuration.** Field names are retained here to explain the JSON example.

| Field | Requirement | Meaning |
|---|---|---|
| `id` | Required | Unique technology identity used by prerequisites and unlock records |
| `name` | Required | Human-readable technology name |
| `requires` | Required; may be empty | Technology identities that must already be unlocked |
| `unlock_conditions` | Required; may be empty | Metric comparisons that must all hold |
| `priority_inputs` | Optional | Relevance factors, cost score, and risk score for ranking |
| `effects` | Optional | Declared parameter effects for later capability integration |

Each condition supplies `metric_id`, `op`, and `activate`: the observed quantity, comparison, and threshold. Supported comparisons and missing-observation behavior are specified in [Ordered eligibility assessment](unlock_engine.md#ordered-eligibility-assessment). A recognized metric identity does not guarantee an observation is available at evaluation time.

The ranking input `effort` associates metric identities with relevance factors; it is not a physical effort budget or a knowledge cost. Its defaults, scoring assumptions, and denominator handling belong in [Candidate ranking](unlock_engine.md#candidate-ranking).

## Prerequisite structure

**Description and logic.** Every prerequisite must identify a technology in the same catalog. Dependencies cannot lead back to their starting point, including a technology requiring itself. Empty prerequisite lists identify technologies with no technology-level dependencies; they may still have metric conditions.

**Math.** Let $V$ contain catalog technology identities and $P_j$ the prerequisites of technology $j$. For conceptual edges directed from prerequisite to dependent:

$$
G=(V,E),\qquad E=\{(p,j):p\in P_j\},
\qquad P_j\subseteq V.
$$

Acyclicity requires that no technology reach itself through a nonempty directed path:

$$
\nexists v\in V:\quad v\leadsto v.
$$

Equivalently, an ordering $\pi$ exists such that

$$
\pi(p)<\pi(j)\quad\text{for every }(p,j)\in E.
$$

This ordering expresses dependency feasibility [1]. Actual selection uses priority ranking and prerequisite checks, not a topological sort of the catalog. Catalog order can still resolve equal ranking scores.

**Configuration.** Use stable, unique identities and explicit prerequisite lists. Correct missing references and cycles before relying on the catalog. Cycle detection follows dependency paths and reports detected cycles; it does not enumerate every possible cycle.

## Structural validation

**Description and logic.** Validation checks required-field presence, duplicate technology identities, condition metric references, prerequisite references, and dependency cycles. Its output is a list of detected problems; an empty list means these checks found none.

**Math.** For $n$ entries with identities $i_1,\ldots,i_n$, known metric identities $M$, and condition metrics $M_j$:

$$
|\{i_1,\ldots,i_n\}|=n,
\qquad P_j\subseteq V,
\qquad M_j\subseteq M.
$$

These uniqueness and reference constraints accompany required-field checks and acyclicity. They are necessary structural conditions, not a complete definition of valid technology behavior.

**Configuration and limits.** Validate against the metric definitions for the intended scenario. A stale or unrelated metric set can accept unusable references or reject valid ones. The current checks do not establish:

- Correct field types, supported operators, or complete numeric thresholds.
- Finite, nonnegative ranking inputs or consistent units.
- Valid effect parameters, combination rules, or physical bounds.
- Attainable metric thresholds, sufficient knowledge, deployable equipment, or safe projected effects.

An empty list is permitted for prerequisites and conditions. The current presence check also permits empty lists in other required fields, so passing it is not proof of a well-formed identity or name. Preserve these distinctions when adding stronger schema validation; catalog correctness and runtime eligibility are separate responsibilities.

## JSON example

The supplied catalog contains the following technology entry. The JSON preserves its field structure and values:

```json
{
  "id": "dust-sensor-network",
  "name": "Dust Sensor Network",
  "requires": [],
  "unlock_conditions": [
    {
      "metric_id": "IND-DUST-COV",
      "op": ">=",
      "activate": 0.14
    }
  ],
  "priority_inputs": {
    "effort": {
      "IND-DUST-COV": 1.0
    },
    "cost": 1.0,
    "risk": 0.0
  },
  "effects": [
    {
      "parameter": "dust_removal_rate",
      "combine": "sum",
      "delta": 0.0
    }
  ]
}
```

As the sole entry in a catalog, this has no prerequisite edges and passes the structural checks when the dust-coverage metric is known. Its activation condition requires an observed dust-coverage value of at least $0.14$. That value is a configured simulation threshold, not an externally calibrated technology-readiness criterion.

The effect declares an additive dust-removal change of zero. Current coordination does not apply the effect; even if applied as declared, a zero increment would not increase removal. Unlocking this entry therefore does not demonstrate deployed sensors or improved environmental performance.

## Guided catalog development

The present catalog is statically supplied; persistent catalog storage is part of the target architecture. Preserve identities, relationships, conditions, and declared effects when changing storage. Keep catalog definitions separate from per-run unlock state.

The full proposed records add age and research-branch attribution, domain knowledge thresholds, minimum capability maturity, equipment requirements, projected risks, and evidence with confidence and calibration status. Capability definitions govern maturity-dependent effects. These requirements remain part of the architecture even though the current entry and structural checks cover a smaller scope.

Before extending the catalog, specify units and evidence for each condition and effect, validate dependencies, and test both a blocked and successful advancement path. Knowledge thresholds establish eligibility without consuming knowledge; deployment still requires physical resources and operational capabilities. Record expected benefits as ranking assumptions rather than direct changes to measured bottleneck severity.

## References

[1] National Institute of Standards and Technology. *Topological order*. Dictionary of Algorithms and Data Structures. [Formal definition](https://xlinux.nist.gov/dads/HTML/topologicalOrder.html). Supports the dependency-order interpretation of a directed acyclic graph; does not validate the catalog's physical assumptions or unlock thresholds.
