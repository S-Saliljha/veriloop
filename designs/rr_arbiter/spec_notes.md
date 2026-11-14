# rr_arbiter: spec notes (not shown to any model)

## Is formal equivalence the right repair grade? (P4b e, 2026-11-14)

Repairs are graded by equivalence with `rtl/rr_arbiter.sv`. After the first cycle,
`rst_n` and `req` are free and `grant` is compared on every rising edge.

| Output | Determined by the spec? | Notes |
|---|---|---|
| `grant` | yes, at every edge | R1: 0 while reset is low, and requester 0 first after reset. R3: registered (from `req` at the previous edge). R4: something is granted exactly when some request was high. R5: exactly which one (search from last granted + 1, wrapping; the pointer does not move when nothing is granted). |

The port table says the reset is asynchronous, so a candidate with a synchronous reset
differs at the first edge of a reset (`grant` still shows the old value), and the spec
rules it out.

**Verdict: equivalence is a fair grade.** No care condition is needed.

## Reset-only differences (uniform rule for all designs, reviewer ruling 2026-11-14 22:45)

Every repair candidate graded DIFFERENT gets a second equivalence check with the
assumption "after the initial reset, `rst_n` stays high". If it is EQUIVALENT (or
BOUNDED_EQUIVALENT) there, the difference needs reset, and the grade is
**RESET_ONLY_DIFFERENCE**: a separate bucket, counted as neither CORRECT nor
PLAUSIBLE_INCORRECT, listed for a hand check. The spec is not changed (it is a prompt
input for the SVA campaigns).
