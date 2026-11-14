# uart_tx: spec notes (not shown to any model)

## Is formal equivalence the right repair grade? (P4b e, 2026-11-14)

Repairs are graded by equivalence with `rtl/uart_tx.sv`. After the first cycle,
`rst_n`, `tx_start` and `tx_data` are free, and `tx` and `busy` are compared on every
rising edge, **including while reset is held and after a reset in the middle of a frame**.

| Output | Determined by the spec? | Notes |
|---|---|---|
| `tx` | yes | R1: 1 in reset and whenever `busy` is 0. R5: start bit, 8 data bits, stop bit cover edges t+1 … t+10·B exactly. |
| `busy` outside reset | yes | R3, R4, R6 |
| `busy` **while reset is low** | **not stated** | R1 fixes only `tx`. The reference gives 0. The port description ("a frame is being sent") suggests 0, but no requirement says so. |
| behaviour **after a reset in the middle of a frame** | **not stated** | No requirement says that reset aborts a frame. The reference returns to idle (the conventional reading of "asynchronous reset"). A candidate that resumed the frame after reset would break no numbered requirement, but equivalence would grade it DIFFERENT. |

**Verdict: equivalence is fair except for two reset gaps.** Both are cases where the
reference makes the conventional choice and the spec is silent. **Open, reviewer to
decide:**
- (1) state both in `spec.md` (R1: "`busy` is 0 while `rst_n` is low; reset abandons
  any frame in progress"). This is a spec change, so a HISTORY entry and a note on
  prompt-input change for the SVA campaign;
- or (2) leave the spec as is, and report any PLAUSIBLE_INCORRECT whose distinguishing
  trace involves reset as "reset-only" so it can be checked by hand.

Mutant `SAH_001_L25` ("state not reset") already sits in exactly this gap; it is counted
as a valid, non-equivalent mutant today.

## Reset-only differences (uniform rule for all designs, reviewer ruling 2026-11-14 22:45)

Every repair candidate graded DIFFERENT gets a second equivalence check with the
assumption "after the initial reset, `rst_n` stays high". If it is EQUIVALENT (or
BOUNDED_EQUIVALENT) there, the difference needs reset, and the grade is
**RESET_ONLY_DIFFERENCE**: a separate bucket, counted as neither CORRECT nor
PLAUSIBLE_INCORRECT, listed for a hand check. The spec is not changed (it is a prompt
input for the SVA campaigns).

For uart_tx this rule covers the two reset gaps above (`busy` during reset, reset in the
middle of a frame). The sealed mutant manifest is unchanged; `SAH_001_L25` (state not
reset) sits in this gap and stays a valid mutant.
