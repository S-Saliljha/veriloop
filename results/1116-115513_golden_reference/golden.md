# Golden formal on the reference properties (current judge)

k-induction first, then lemma reuse, then PDR for what is still bounded (golden PDR limit 600 s). PROVEN = unbounded proof; BOUNDED = no failure found within the depth only.

| Design | Assertions | PROVEN | BOUNDED | FAILED | ERROR | Covers reached | Checks within 2x of their limit |
|---|---|---|---|---|---|---|---|
| fifo | 8 | 8 | 0 | 0 | 0 | 4/4 | 0 |
| rr_arbiter | 14 | 14 | 0 | 0 | 0 | 3/3 | 0 |
| uart_tx | 13 | 13 | 0 | 0 | 0 | 4/4 | 0 |

**35 of 35 reference assertions are PROVEN (unbounded).**
