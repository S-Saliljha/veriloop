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

## Examples

Worked examples of the requirements above (they were checked against the reference design by simulation). Each row is one rising clock edge; inputs are the values the design sees at that edge, outputs are the values seen at that edge before the edge's update. `-` means not specified.

### Example E1: all four requesters request from edge 2 on  (requirements: R1, R5)
After reset, requester 0 has the highest priority. All four request from edge 2 on and keep requesting; the grant is registered, so the first grant appears at edge 3 (it is computed from the `req` seen at edge 2). The grants then rotate 0, 1, 2, 3, 0.

| edge | rst_n | req | grant |
|---|---|---|---|
| 0 | 0 | 4'b0000 | 4'b0000 |
| 1 | 0 | 4'b0000 | 4'b0000 |
| 2 | 1 | 4'b1111 | 4'b0000 |
| 3 | 1 | 4'b1111 | 4'b0001 |
| 4 | 1 | 4'b1111 | 4'b0010 |
| 5 | 1 | 4'b1111 | 4'b0100 |
| 6 | 1 | 4'b1111 | 4'b1000 |
| 7 | 1 | 4'b1111 | 4'b0001 |

### Example E2: a single request is granted at the next edge  (requirements: R3, R4)
Requester 2 requests at edge 3 only. The grant for requester 2 appears at edge 4, the next edge, and is gone at edge 5 because no request was present at edge 4. With no request at all, `grant` is 0.

| edge | rst_n | req | grant |
|---|---|---|---|
| 0 | 0 | 4'b0000 | 4'b0000 |
| 1 | 0 | 4'b0000 | 4'b0000 |
| 2 | 1 | 4'b0000 | 4'b0000 |
| 3 | 1 | 4'b0100 | 4'b0000 |
| 4 | 1 | 4'b0000 | 4'b0100 |
| 5 | 1 | 4'b0000 | 4'b0000 |

### Example E3: idle edges do not change the priority  (requirements: R5)
Requester 2 is granted (edge 3). Two edges follow with no request (3 and 4), which leaves the priority order unchanged: it still starts at requester 3. When requesters 1 and 3 request together at edge 5, requester 3 wins at edge 6.

| edge | rst_n | req | grant |
|---|---|---|---|
| 0 | 0 | 4'b0000 | 4'b0000 |
| 1 | 0 | 4'b0000 | 4'b0000 |
| 2 | 1 | 4'b0100 | 4'b0000 |
| 3 | 1 | 4'b0000 | 4'b0100 |
| 4 | 1 | 4'b0000 | 4'b0000 |
| 5 | 1 | 4'b1010 | 4'b0000 |
| 6 | 1 | 4'b0000 | 4'b1000 |
| 7 | 1 | 4'b0000 | 4'b0000 |

### Example E4: a requester that keeps requesting is granted within N edges  (requirements: R6)
Requester 0 is granted at edge 3, then keeps its request high while requesters 1, 2 and 3 also request (from edge 3). Every other requester is served first, and requester 0 is granted again at edge 7, which is N = 4 edges after edge 3.

| edge | rst_n | req | grant |
|---|---|---|---|
| 0 | 0 | 4'b0000 | 4'b0000 |
| 1 | 0 | 4'b0000 | 4'b0000 |
| 2 | 1 | 4'b0001 | 4'b0000 |
| 3 | 1 | 4'b1111 | 4'b0001 |
| 4 | 1 | 4'b1111 | 4'b0010 |
| 5 | 1 | 4'b1111 | 4'b0100 |
| 6 | 1 | 4'b1111 | 4'b1000 |
| 7 | 1 | 4'b1111 | 4'b0001 |
| 8 | 1 | 4'b1111 | 4'b0010 |
