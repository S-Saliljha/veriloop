# fifo: spec notes (not shown to any model)

## Is formal equivalence the right repair grade? (P4b e, 2026-11-14)

Repairs are graded by equivalence with `rtl/fifo.sv` (`veriloop/equiv.py`). The miter
forces reset only on the first cycle; after that `rst_n` and every other input are free,
and every output is compared on every rising edge, including while reset is held.

| Output | Determined by the spec? | Notes |
|---|---|---|
| `count` | yes | R1 (0 in reset), R2-R5 (accept rules, +1 / -1 / unchanged) |
| `full`, `empty` | yes | R1, R6 (pure functions of `count`) |
| `rd_data` | only when `empty` is 0 | R8 leaves it unspecified while `empty` is 1. Covered by the care condition `rd_data: !empty` in `design.json`. Reset forces `empty` = 1, so `rd_data` during reset is covered too. |

**Verdict: equivalence is a fair grade.** The one freedom in the spec (`rd_data` while
empty) is excluded by the care condition; nothing else is left for the reference to
decide one way.
