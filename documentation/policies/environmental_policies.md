# Environmental Policies

Environmental control currently covers industrial dust. The policy reduces selected activities as coverage approaches a scenario target; it does not remove deposited dust. This document defines the dust balance, throttle decision, activity response, and conditions for maintaining the target.

## Physical basis and model scope

Lunar dust creates abrasion and adhesion hazards for surface equipment. NASA research distinguishes passive surface treatments from active removal technologies [1]. Rocket exhaust can mobilize regolith and expose nearby assets to ejecta [2]. NASA's lunar demonstration of an electrodynamic dust shield provides evidence that active surface cleaning is feasible [3].

These findings motivate separate terms for dust generation, source mitigation, and removal from assets. They do **not** establish the simulation's coefficients, target, or throttle settings. Those are scenario assumptions requiring calibration. Coverage is a normalized asset-exposure proxy, not the fraction of the Moon covered in regolith; removal redistributes dust rather than destroying it.

<a id="relationship-to-environmentdynamics"></a>

## Dust balance

### Description and logic

Accumulate dust from activity, account for passive loss and active removal, and bound coverage between zero and one. Source mitigation reduces new deposition; removal reduces existing coverage. This is the canonical balance model referenced by the architecture documents.

### Math

The intended proportional balance is:

$$
D_{t+1}=\operatorname{clip}\left((1-k_t)D_t+G_t,\;0,\;1\right),
\qquad k_t=\lambda+\rho_t.
$$

A source-level representation of generation is:

$$
G_t=\sum_s g_s a_{s,t}(1-m_s)(1-\theta_{s,t}).
$$

| Symbol | Meaning |
|---|---|
| $D_t$ | Coverage at the end of step $t$ |
| $G_t$ | Coverage added during the next activity interval |
| $g_s$ | Deposition coefficient per unit activity for source $s$ |
| $a_{s,t}$ | Activity before this policy's reduction |
| $m_s$ | Fraction of source deposition prevented by mitigation |
| $\theta_{s,t}$ | Effective activity reduction; zero for uncontrolled sources |
| $\lambda$ | Passive fraction of coverage lost per step |
| $\rho_t$ | Fraction removed actively per step |

Sources may include rover movement, landing plumes, excavation, and construction. The source decomposition is an analytical model; current simulation inputs are aggregated sector contributions. Do not apply mitigation or throttling again if contributions already include their effects.

### Configuration and current behavior

| Setting | Value or constraint |
|---|---|
| Initial coverage | Zero by default; normalized range $[0,1]$ |
| Passive loss | Default zero; calibrate for the chosen step duration |
| Active removal | Currently zero; the throttle does not configure removal |
| Combined removal fraction | Use $0\leq\lambda+\rho_t\leq1$ for the proportional interpretation |
| Source coefficients and activity | Nonnegative, with consistent activity units |
| Source mitigation | $0\leq m_s\leq1$; no numerical efficacy is inferred from the cited research |
| Balance mode | Flat subtraction by default; proportional loss is optional |

Current step ordering adds sector contributions **before** environmental loss. Consequently, the optional proportional mode follows:

$$
D_{t+1}=\operatorname{clip}\left((1-k_t)(D_t+G_t),\;0,\;1\right).
$$

The default flat-subtraction mode instead follows:

$$
D_{t+1}=\max\left(0,\;D_t+G_t-\delta\right),
$$

where $\delta$ is an absolute coverage decrement per step, default zero. This mode does not impose an upper bound of one. A fractional loss and an absolute decrement are not interchangeable. The intended balance and current proportional ordering coincide when removal is zero but differ otherwise.

## Dust coverage throttle

### Description and logic

Use measured coverage and its goal target to set the next activity interval's throttle. Below the start threshold, release the restriction; within the control band, increase it linearly; at or above target, hold the maximum restriction. The metric score is reported but does not determine the decision.

```mermaid
flowchart TD
    A[Read coverage and goal] --> B{Coverage and goal available?}
    B -- No --> C[Report missing input; retain previous throttle]
    B -- Yes --> D{Coverage at or below start?}
    D -- Yes --> E[Set zero throttle]
    D -- No --> F{Coverage below target?}
    F -- Yes --> G[Calculate linear throttle]
    F -- No --> H[Set maximum throttle]
    E --> I[Apply to available configured sectors]
    G --> I
    H --> I
    I --> J[Record affected sectors and decision]
    J --> K[Next activity interval]
    K --> A
```

A missing or unsupported sector is skipped and reported. Missing coverage or goal information leaves the previous restriction in place. The diagram assumes the valid configuration below; invalid threshold settings are outside this specification.

### Math

Let $T$ be the target coverage, $r$ the start ratio, and $\theta_{\max}$ the maximum restriction:

$$
D_{\mathrm{start}}=rT,
\qquad
\theta_t=
\begin{cases}
0, & D_t\leq rT,\\[3pt]
\theta_{\max}\dfrac{D_t-rT}{T(1-r)}, & rT<D_t<T,\\[6pt]
\theta_{\max}, & D_t\geq T.
\end{cases}
$$

### Configuration

| Setting | Default | Valid interpretation |
|---|---|---|
| Enabled | Yes | Evaluate after each completed activity interval |
| Monitored quantity | Industrial dust coverage | Measurement and target must use the same scale |
| Target $T$ | Scenario goal | $0<T\leq1$ for normalized coverage |
| Affected sectors | Science and manufacturing | Only sectors supporting activity restriction receive the decision |
| Start ratio $r$ | $0.7$ | $0\leq r<1$ |
| Maximum restriction $\theta_{\max}$ | $0.8$ | $0\leq\theta_{\max}\leq1$ |

These ranges are configuration requirements, not a claim that every invalid input is automatically rejected. For $T=0.20$, the default control band starts at $0.14$; coverage of $0.17$ produces a restriction of $0.40$.

## Activity response

### Description and logic

Science and manufacturing use probabilistic activity suppression: an eligible unit skips an opportunity with probability equal to the throttle. A protected science unit bypasses this decision. Therefore, reduced activity and dust generation are expectations, not guaranteed reductions in each step.

### Math

For $N$ otherwise eligible units, of which $N_p$ are protected:

$$
\mathbb{E}[N_{\mathrm{active}}\mid\theta_t]
=N_p+(N-N_p)(1-\theta_t).
$$

For stability analysis, split generation into an unaffected contribution $G_u$ and a fully controllable, unthrottled contribution $G_c$:

$$
\mathbb{E}[G_t\mid D_t]=G_u+G_c\left(1-\theta(D_t)\right).
$$

### Configuration

Sector selection is defined in the throttle table. Protected science capacity is configured separately by the scenario and contributes to $G_u$ when it generates dust. Treat other uncontrolled sources the same way. Estimate $G_c$ and $G_u$ after source mitigation; other constraints, such as power availability, can further reduce realized activity.

## Target feasibility and stability

### Description and logic

Check whether maximum restriction leaves more deposition than removal can offset at the target. An equilibrium being feasible does not guarantee that discrete feedback converges to it or that stochastic activity stays below the target on every step.

### Math

For constant inputs, the intended proportional balance has an unsaturated equilibrium:

$$
D^*=\frac{G}{k},\qquad k>0.
$$

Assuming constant $G_u,G_c\geq0$, $0<T<1$, and the throttle above, an equilibrium at or below target exists exactly when:

$$
kT\geq G_u+G_c(1-\theta_{\max}).
$$

For the current proportional ordering, the corresponding condition is:

$$
kT\geq(1-k)\left[G_u+G_c(1-\theta_{\max})\right].
$$

Within the linear control band, local convergence of the intended balance additionally requires:

$$
\left|1-k-\frac{G_c\theta_{\max}}{T(1-r)}\right|<1.
$$

For the current proportional ordering, replace that condition with:

$$
\left|(1-k)\left(1-\frac{G_c\theta_{\max}}{T(1-r)}\right)\right|<1.
$$

These derivative conditions apply to interior equilibria in the control band, with no additional delay or changing activity. Boundary equilibria and stochastic excursions need separate scenario evaluation.

### Configuration implications

With default zero removal and persistent positive residual generation, coverage continues to rise; bounded modes eventually saturate. Throttling alone cannot reduce existing coverage. Complete suppression can stop additional accumulation only if no uncontrolled generation remains.

Choose the target and removal assumptions together with residual generation, then evaluate the feedback gain and step duration. The default start ratio and maximum restriction are simulation choices, not research-derived safety limits. No additional policy settings are introduced by these feasibility checks.

## References

1. Wohl, C. J. (2025). [Strategies Toward Lunar Dust Adhesion Mitigation](https://ntrs.nasa.gov/citations/20250000649). NASA; 48th Annual Meeting of the Adhesion Society. Evidence for dust hazards and active and passive mitigation approaches.
2. NASA. [Plume Surface Interaction](https://www.nasa.gov/plume-surface-interaction/). Research program addressing plume-driven regolith transport, erosion, and landing hazards.
3. NASA (2025). [NASA's Dust Shield Successfully Repels Lunar Regolith on Moon](https://www.nasa.gov/image-article/nasas-dust-shield-successfully-repels-lunar-regolith-on-moon/). Lunar demonstration of active removal from exposed surfaces.
