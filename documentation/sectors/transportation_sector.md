# Transportation Sector

Transportation manages reusable rocket missions, local propellant stock, and helium-3 requests for fuel production. Each transport request represents a collection mission: the rocket travels from the requested origin to the destination empty, loads the requested cargo, and delivers it to the requesting sector on return.

The model uses simplified payload-based fuel demand and constant-speed travel. NASA's ideal rocket equation instead relates velocity change to exhaust performance and vehicle mass ratio [1]; Proxima does not implement that equation or orbital trajectories. Research on lunar propellant production includes material extraction, purification, and electrolysis [2]. Proxima's helium-3-to-propellant rule is an assumed energy conversion, not that production process or a validated fuel-manufacturing design.

## Operating sequence

Each sector update checks helium-3 replenishment, produces fuel using allocated grid energy, attempts launches, and advances all rocket missions. Fuel produced this step can support an immediate launch. Newly launched rockets also advance their first mission timer during that step. Missions already in flight continue even if fuel generators receive no grid energy.

```mermaid
flowchart TD
    A[Check helium-3 and fuel stocks] --> B[Request helium-3 if both are low and no request is pending]
    B --> C[Produce propellant using available helium-3 and grid energy]
    C --> D[Visit transport requests newest first]
    D --> E{Available rocket and feasible fueled mission?}
    E -- Yes --> F[Deduct fuel; launch; remove request from queue]
    E -- No --> G[Keep request queued]
    F --> H[Advance all mission timers]
    G --> H
    H --> I[Outbound arrival: enter loading]
    I --> J[Loading complete: begin return]
    J --> K[Return arrival: deliver cargo and release rocket]
```

The mission transitions shown after timer advancement occur over successive updates, not all in one step.

## Helium-3 replenishment

### Description and logic

Request helium-3 from manufacturing only when both helium-3 and propellant stocks are below their thresholds and no earlier request is pending. The requested amount is the full helium-3 threshold, not the difference needed to reach it. Receipt of a helium-3 allocation increases stock and clears the pending marker.

### Math

Let $H$ be helium-3 stock, $F$ propellant stock, $H_{\min}$ and $F_{\min}$ their thresholds, and $b$ the pending-request indicator:

$$
q_H=\begin{cases}
H_{\min},&H<H_{\min},\ F<F_{\min},\ b=0,\\
0,&\text{otherwise}.
\end{cases}
$$

A submitted request sets $b=1$. Receipt of amount $h$ gives:

$$
H^{+}=H+h,\qquad b^{+}=0.
$$

### Configuration

| Setting | Default | Meaning |
|---|---:|---|
| Initial helium-3 stock | 0 kg | Saved state can replace it |
| Initial propellant stock | 0 kg | Saved state can replace it |
| Helium-3 threshold $H_{\min}$ | 1 kg | Also the request quantity; use a positive value |
| Propellant threshold $F_{\min}$ | 5,000 kg | Controls replenishment requests, not a production ceiling |

There is no request timeout or automatic retry while the pending marker remains set. Manufacturing's allocation rules are documented in [Manufacturing Sector](manufacturing_sector.md). Received quantities and restored stocks should be nonnegative; receipt and restoration do not comprehensively enforce that constraint.

## Fuel production and grid demand

### Description and logic

Estimate each generator's energy demand from the helium-3 it could process, assigning available feedstock sequentially in fleet order. During production, generators receive remaining actual helium-3 and grid energy in the same order. Partial energy allocation reduces helium-3 consumption and output proportionally.

The assumed helium-3 energy yield determines output; grid demand is a separate operating requirement. No water, hydrogen, oxygen, reaction partner, or other propellant feedstock is consumed. Consequently, the rule is not a complete material balance or fusion-reactor model. Fuel production continues whenever inputs permit, even above the replenishment threshold.

### Math

For one generator, let $r$ be helium-3 processing capacity in kg/hour, $\Delta h$ hours per step, $E_0$ full-step grid demand, and $A$ remaining grid allocation:

$$
h_{\max}=r\Delta h,\qquad h_{\mathrm{available}}=\min(H,h_{\max}),
\qquad E_d=E_0\frac{h_{\mathrm{available}}}{h_{\max}}.
$$

For positive capacity and demand:

$$
E_u=\max(0,\min(A,E_d)),\qquad
h_{\mathrm{used}}=h_{\mathrm{available}}\frac{E_u}{E_d}.
$$

With assumed thermal yield $\gamma$ in GWh/kg, conversion efficiency $\eta$, and energy cost $\epsilon$ in kWh/kg of propellant:

$$
f_{\mathrm{produced}}=
\frac{h_{\mathrm{used}}\gamma\,10^6\eta}{\epsilon},
\qquad
H^{+}=H-h_{\mathrm{used}},\qquad F^{+}=F+f_{\mathrm{produced}}.
$$

Zero processing capacity, zero feedstock, or nonpositive grid demand produces no fuel. A generator with positive demand but insufficient allocation is counted as energy-throttled, including when its allocation is zero.

### Configuration

| Setting | Default | Required interpretation |
|---|---:|---|
| Fuel-generator fleet | Empty | One unit per configured entry unless quantity is specified |
| Processing rate $r$ | 5 kg/hour | Positive |
| Full-step grid energy $E_0$ | 65 kWh | Positive for operation |
| Thermal yield $\gamma$ | 163.489 GWh/kg | Assumed positive conversion input |
| Conversion efficiency $\eta$ | 0.025 | Use $0<\eta\leq1$ |
| Energy cost $\epsilon$ | 50 kWh/kg | Must be positive |

Only processing capacity scales with step duration; full-step grid demand remains fixed. Changing step length therefore changes the modeled grid energy per kilogram processed. Configuration ranges above describe meaningful operation; most are not automatically validated. See [Energy Sector](energy_sector.md) for allocation units and priorities.

## Requests, payload mass, and launch admission

### Description and logic

A request specifies the requesting sector, payload quantities, origin, and destination. Empty payloads and identical endpoints are rejected. Requests are attempted newest-first, using the first available rocket. A failed attempt leaves the request queued and permits examination of older requests. If no rocket is available, processing stops.

The selected rocket must carry the whole return payload; requests are neither split nor combined. A larger rocket later in the fleet is not tried when the first available rocket is too small. Launch does not check whether the rocket's recorded location matches the requested origin.

### Math

For payload quantities $q_k$ and catalogue unit masses $m_k$:

$$
M=\sum_kq_km_k.
$$

All payload types require a mass mapping. Unsupported types raise an error rather than receiving an estimated mass.

For rocket capacity $C$ and propellant coefficient $\mu$:

$$
F_{\mathrm{required}}=\mu(M_{\mathrm{out}}+M_{\mathrm{return}})
=\mu M,
\qquad M_{\mathrm{out}}=0.
$$

Launch requires:

$$
M\leq C,\qquad F_{\mathrm{required}}>0,
\qquad F\geq F_{\mathrm{required}}.
$$

The full round-trip fuel allowance is deducted immediately. Zero-mass or zero-coefficient missions do not launch. Distance affects travel duration but not this fuel calculation; vehicle dry mass, reserve fuel, staging, and gravity losses are absent.

### Configuration

| Setting | Default | Interpretation |
|---|---:|---|
| Rocket fleet | Empty | One rocket per configured entry unless specified |
| Payload capacity $C$ | 22,800 kg | Maximum payload per leg |
| Propellant coefficient $\mu$ | 21.4 kg/kg | Fuel per kilogram of carried payload |
| Initial rocket location | Earth | Recorded state; not a launch-location constraint |
| Payload quantities | Request-specific | Use positive quantities and valid mass mappings |

For a 100 kg return payload, modeled fuel is $21.4\times100=2,140$ kg. The empty outbound leg adds no fuel under this approximation. Cargo availability and inventory at the collection destination are not checked or deducted before return delivery.

## Mission timing and delivery

### Description and logic

A committed mission passes through outbound travel, loading at the destination, and inbound travel. Each update decrements the current phase timer and performs at most one transition. Outbound arrival sends an empty delivery notification; the requested cargo is delivered only upon returning to the origin. The rocket then becomes available again.

For Earth resupply of a lunar base, the collection route is therefore Moon to Earth with cargo on the Earth-to-Moon return. The requesting sector receives the payload notification; there is no separate location-based recipient validation.

### Math

For distance $L$, configured speed $v$, and step length $\Delta h$:

$$
n_{\mathrm{flight}}=\left\lfloor\frac{L}{v\Delta h}\right\rfloor.
$$

Even a phase initialized with zero requires one update. With loading duration $n_{\mathrm{load}}$, total mission updates are:

$$
n_{\mathrm{mission}}=2\max(1,n_{\mathrm{flight}})+\max(1,n_{\mathrm{load}}).
$$

The launch step counts as the first update. A rocket completing its return cannot launch again until a later sector update because launch processing has already occurred.

### Configuration

| Setting | Default | Constraint or behavior |
|---|---|---|
| Flight distance $L$ | Shared route lookup | Explicit override must be positive; unknown routes raise an error |
| Speed $v$ | 5,300 km/hour | Use a positive value |
| Loading duration | 24 steps | Nonnegative; not automatically converted from hours |

For 384,400 km at a one-hour step, each flight leg uses 72 updates after truncation; with 24 loading updates, the mission takes 168 updates including launch. This timing is a constant-speed approximation, not an orbital transfer calculation. No launch windows, failures, maintenance turnaround, or propellant boil-off are modeled.

## Reporting and restoration

### Description, math, and configuration

Reports include fuel and helium-3 stocks, pending helium-3 request status, transport queue, rocket availability and mission state, fleet counts, launch count, fuel-generator demand and consumption, and energy-throttled generator count.

Predefined launch contributions use the first rocket group's coefficients for every sector launch:

$$
M_m=v_mN_{\mathrm{launches}}.
$$

Return departures and arrivals do not add to this launch counter. A dust coefficient is a scenario contribution rather than a plume-physics calculation.

Saved state restores stocks, pending request status, detailed transport requests, and rocket missions by fleet position, including phase timers and payloads. Saved counts can add rockets using the first rocket configuration but do not remove excess configured units. Fuel-generator count expansion during restoration currently does not take effect, so saved counts do not reliably recreate that fleet. Construction completions do not automatically add rockets or generators.

Restore recipient inventories and manufacturing requests consistently with missions and pending helium-3 state. The sector does not reconcile these records across sectors; replaying a completed delivery or restoring a pending marker without its corresponding request can duplicate stock or block replenishment. Request status labels are retained, but launch processing does not filter requests by those labels.

## References

1. NASA Glenn Research Center. [Ideal Rocket Equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/ideal-rocket-equation/). Physical context for propulsion and vehicle mass; Proxima uses a payload-proportional approximation instead.
2. NASA Technical Reports Server (2023). [Technology Assessment for Producing Propellant From Lunar Water](https://ntrs.nasa.gov/citations/20230005189). Research into extraction, purification, and electrolysis. This is context for real propellant processing, not evidence for Proxima's assumed helium-3 conversion rule.
