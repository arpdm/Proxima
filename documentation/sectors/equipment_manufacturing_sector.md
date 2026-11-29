# Equipment Manufacturing Sector

The sector manages equipment inventory, allocates available units to requesting sectors, and requests resupply through transportation. Despite its name, it currently performs no local equipment manufacturing. Construction uses allocated equipment to assemble modules; see [Construction Sector](construction_sector.md).

NASA identifies spare parts, storage, tracking, and delivery as important lunar logistics functions [1]. Inventory research defines inventory position as stock on hand plus stock on order minus backorders [2]. Proxima's replenishment equation follows that accounting relationship, but it does not implement a stochastic inventory optimizer or derive stock targets from those references.

## Operating sequence

Process buffered deliveries and requests, fulfill the backlog from physical stock, then calculate replenishment. Incoming events wait until the next sector update. Within a buffered batch, the most recently received event is processed first. All buffered deliveries are applied before backlog fulfillment begins.

```mermaid
flowchart TD
    A[Begin sector update] --> B[Process buffered events newest first]
    B --> C[Add deliveries to stock and reduce pending quantities]
    B --> D[Append equipment requests to backlog]
    C --> E[Process backlog in its stored order]
    D --> E
    E --> F[Allocate available stock; retain unfilled quantities]
    F --> G[Calculate remaining demand by equipment type]
    G --> H[Compare physical plus pending stock with minimum plus backlog]
    H --> I{Any deficit for a configured type?}
    I -- No --> J[End update]
    I -- Yes --> K[Increase pending quantities]
    K --> L[Submit one combined transport request]
    L --> J
```

## Delivery intake and inventory accounting

### Description and logic

Accept deliveries addressed to this sector. For each delivered equipment type, increase physical stock and reduce pending orders without allowing the pending count to become negative. Only physical stock can be allocated; pending stock represents requested resupply, not immediately usable equipment.

Deliveries are matched to pending quantities by equipment type, not by a unique order. An unsolicited or oversized delivery still increases physical stock in full. Repeated delivery notifications are not deduplicated.

### Math

For equipment type $k$, let $S_k$ be physical stock, $P_k$ pending quantity, and $d_k$ a delivery:

$$
S_k^{+}=S_k+d_k,
\qquad P_k^{+}=\max(0,P_k-d_k),
\qquad d_k\geq0.
$$

### Configuration

| Setting | Default or requirement |
|---|---|
| Initial physical stock | Empty unless configured |
| Initial pending stock | Zero, unless restored from saved state |
| Sector identity | Must match the delivery recipient |
| Equipment types | Tracked by equipment identifier; absent stock reads as zero |

Use nonnegative whole-unit quantities for equipment. Delivery additions reject negative amounts, but initial inventories and request quantities do not receive equivalent comprehensive validation. Numerical accounting can accept fractional quantities; it does not enforce indivisible equipment throughout.

## Backlog fulfillment

### Description and logic

Append newly processed requests behind the existing backlog. Visit every request in stored order and allocate as much physical stock as possible. Notify the receiving sector of the allocated quantity, then deduct it from inventory. Keep any unmet quantity for a later update.

Existing unfilled requests retain their relative order and remain ahead of later additions. However, requests arriving within the same buffered batch enter the backlog newest-first. The resulting order is therefore not strict arrival-order FIFO. A request for an unavailable type does not prevent later requests for other types from being served.

### Math

For request $j$ requiring $q_j>0$ units of type $k$, using the stock available when that request is visited:

$$
a_j=\min(q_j,S_k),
\qquad S_k^{+}=S_k-a_j,
\qquad q_j^{+}=q_j-a_j.
$$

An allocation is sent only when $a_j>0$. The request remains in the backlog exactly when $q_j^{+}>0$.

### Configuration

Each request specifies the receiving sector, equipment type, and quantity. There are no priority weights, expiration times, allocation batch sizes, or cancellation rules. Partial fulfillment is always permitted. A notification is not followed by a separate receipt acknowledgment or transactional rollback.

## Replenishment planning

### Description and logic

After allocations, total the remaining backlog for each equipment type. For types with a configured minimum, order enough to cover that backlog and restore the minimum after pending deliveries arrive. Count new orders as pending immediately, then submit one transport request containing all deficits.

Counting pending quantities prevents repeated orders for an unchanged deficit. It does not establish that transportation accepted, launched, or delivered the request. No timeout, transport-failure adjustment, or automatic cancellation reduces pending quantities; undelivered orders can therefore suppress replacement resupply indefinitely.

### Math

Let $m_k$ be the configured minimum and $B_k$ the outstanding backlog:

$$
B_k=\sum_{j:\,\text{type}(j)=k}q_j^{+},
\qquad I_k=S_k+P_k-B_k.
$$

Here $I_k$ is inventory position in the sense of reference [2]. The requested quantity is:

$$
o_k=\max(0,m_k-I_k)
=\max(0,m_k+B_k-S_k-P_k),
\qquad P_k^{+}=P_k+o_k.
$$

For example, with minimum stock three, backlog four, physical stock zero, and two units pending:

$$
o=\max(0,3+4-0-2)=5.
$$

The new pending total is seven: four units cover outstanding demand and three replenish the minimum. This is an accounting target, not a delivery guarantee.

### Configuration

| Setting | Default or behavior |
|---|---|
| Minimum stock $m_k$ | Explicitly configured per type; must be nonnegative |
| Types eligible for automatic resupply | Only those with configured minimums |
| Review interval | Every sector update after backlog fulfillment |
| Request size | Full calculated deficit; no local transport-capacity cap |
| Route origin | Model environment, otherwise Moon |
| Route destination | Earth |

A type held in initial stock without a configured minimum can be allocated but never triggers automatic replenishment, even when it has a backlog. An explicit minimum of zero still permits ordering to cover that backlog.

The default Moon-to-Earth route describes the outbound leg of a collection mission: transportation places the requested equipment on the return payload. It is not a declaration that equipment is supplied from the Moon to Earth. Transport scheduling, payload feasibility, and flight timing belong to the transportation sector.

The outgoing request identifies equipment manufacturing as the recipient, while delivery intake checks the configured sector identity. Renaming the sector without aligning those identities can prevent receipt of resupply.

## Energy demand and operating status

### Description, math, and configuration

The sector requests a fixed energy-allocation amount of one but performs no modeled energy-consuming work:

$$
D_{\mathrm{equipment}}=1,
\qquad E_{\mathrm{consumed}}=0.
$$

The demand is labeled as power in the current model but is not scaled with step duration. Allocated energy is returned unchanged, and inventory processing continues even with zero allocation. The surrounding simulation does not automatically redistribute that unused allocation; see [Energy Sector](energy_sector.md).

This demand has no configurable activity model. Operating status defaults to active and can be restored, but the status does not gate processing: a restored inactive label does not stop allocation or resupply.

## Reporting and restoration

### Description and logic

Reports contain operating status, physical inventory, pending quantities, and the outstanding request queue. Physical-stock inspection returns a copy and does not allocate or reserve equipment. Zero-stock types remain represented after depletion.

Saved state can restore these inventories and the backlog. Buffered incoming events are not included, so a save taken before their processing can omit accepted requests or deliveries. Restore the transportation state consistently with pending orders to avoid assuming deliveries that no longer have an active mission.

### Math and configuration

Restoration uses saved values where available rather than replaying past transactions:

$$
(S_k,P_k,\mathcal{B})\leftarrow
(S_k^{\mathrm{saved}},P_k^{\mathrm{saved}},\mathcal{B}^{\mathrm{saved}}),
$$

where $\mathcal{B}$ is the ordered outstanding-request list. Initial stock remains the fallback when no usable saved physical inventory is provided; older per-item stock summaries are also accepted. Restoration does not reconcile pending orders against transport records or verify inventory conservation across sectors.

## References

1. NASA (2024). [NextSTEP-2 R: Lunar Logistics and Mobility Studies](https://www.nasa.gov/general/nextstep-r-lunar-logistics-and-mobility-studies/). Lunar logistics context, including staging, storage, tracking, and delivery to the point of use; not a specification of Proxima's resupply algorithm.
2. Stanford Graduate School of Business (1987). [Stochastic Inventory Theory](https://www.gsb.stanford.edu/faculty-research/working-papers/stochastic-inventory-theory). Inventory-position accounting using on-hand stock, outstanding orders, and backorders. The simulation uses this accounting form without the broader stochastic optimization model.
