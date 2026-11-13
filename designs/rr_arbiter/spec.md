# Round-robin arbiter — specification

Grants one shared resource to one of `N` requesters per cycle, rotating
priority so that no requester can be starved.

## Parameters

| Name | Default | Meaning |
|---|---|---|
| `N` | 4 | Number of requesters (2 to 8) |

## Ports

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk` | in | 1 | Clock; everything happens on its rising edge |
| `rst_n` | in | 1 | Asynchronous reset, active low |
| `req` | in | `N` | `req[i]` = requester *i* wants the resource |
| `grant` | out | `N` | Registered grant; `grant[i]` = requester *i* owns the resource this cycle |

## Requirements

* **R1 Reset.** While `rst_n` is low, `grant` is 0. After reset, requester 0 has the highest priority.
* **R2 Mutual exclusion.** At most one bit of `grant` is 1.
* **R3 Grant only on request.** `grant` is computed from the `req` value sampled at the previous rising edge. If `grant[i]` is 1, then `req[i]` was 1 at the previous edge.
* **R4 Work conserving.** If any `req` bit was 1 at the previous edge, some `grant` bit is 1. If no `req` bit was 1, `grant` is 0.
* **R5 Round-robin order.** After requester *i* is granted, priority for the next grant starts at requester *i+1* (wrapping to 0 after `N-1`) and moves upward. When nothing is granted, the priority order does not change.
* **R6 No starvation.** A requester whose request stays high is granted within `N` cycles.
