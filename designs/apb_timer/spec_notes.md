# apb_timer: spec notes (not shown to any model)

Written for the P2 spec review (V3 Phase 2). No RTL, testbench, properties or mutants exist yet; nothing in `designs/apb_timer` is sealed.

## Why these choices (so the reviewer can overrule them)

* **Zero-wait APB3 with PSLVERR, 4-bit address, 8-bit data.** Smallest slave that still has the protocol (setup then access) that makes assumptions necessary. Four word-spaced registers: addresses 0, 4, 8, C are mapped; the other 12 values of `paddr` (including unaligned ones) are unmapped and raise PSLVERR.
* **Every output is defined at every edge (R1-R4, R8).** The two UART reset gaps (`busy` during reset, reset in the middle of a frame; see `designs/uart_tx/spec_notes.md`) came from outputs the spec left open. Here `prdata`, `pslverr`, `irq` and `pready` are fully specified, including during reset and outside access phases, and reset clears everything. Repair equivalence can then compare all outputs without a reset-only exemption, except for traffic the master rules forbid.
* **Write priority and set-wins are written down (R5-R8).** Corner cases a repair or a mutant is most likely to change: a `LOAD` write at an expiry edge (write wins), a `CTRL` write at an expiry edge (write wins, so one-shot clearing does not apply), a `STATUS` clear at an expiry edge (set wins), the one-shot clearing `enable`. Each is a requirement, not an implementation detail.
* **One-shot clears `enable` on expiry.** Without it a one-shot timer sits at 0 with `enable` = 1 and re-sets the flag at every edge, so software could never clear the flag. With it, `enable` reading 0 is the visible sign that the one-shot ended.
* **Expiry is at count 0 (period LOAD+1 edges in auto-reload).** With `LOAD` = N written at edge t and `enable` already 1, the count is N at edge t+1, 0 at t+N+1, the flag is 1 at t+N+2 and the count reloads to N at t+N+2.
* **Reads are observed through the bus.** The counter and `flag` are internal; the only way to see them is a read of `VALUE` or `STATUS` (plus `irq`). Reference properties for counting will therefore be written over consecutive reads and with helper registers, in grammar v5.

## Master rules, to be written as the sealed assumptions file (P3, `props/apb_timer.assume`)

M1-M4 of the spec, as `assume property` items with labels `env_*`, no `disable iff` (the rules hold in reset too):
1. `env_penable_after_setup`: `penable |-> psel && $past(psel) && !$past(penable)`
2. `env_setup_then_access`: `(psel && !penable) |=> (psel && penable)`
3. `env_stable_during_transfer`: `(psel && !penable) |=> ($stable(paddr) && $stable(pwrite) && $stable(pwdata))`
4. `env_idle_in_reset`: `!rst_n |-> (!psel && !penable)`
Each gets a reach cover (checked by `assumptions-check`), so the assumptions cannot silently forbid all legal traffic. What the covers will show: a setup edge followed by an access edge, a write and a read transfer, an unmapped address. M4 only constrains `psel` and `penable` while `rst_n` is low; it does not say when `rst_n` may fall (question 1).

## Questions for the reviewer

1. **M4 and reset in the middle of a transfer.** As written, M4 forbids `psel` while `rst_n` is low, but nothing forbids `rst_n` falling at the access edge of a transfer. That edge is therefore reachable and R1 says reset wins (no register effect at the next edge, everything 0). Keep this, or add "M5: reset is asserted only when `psel` is 0"?
2. **Is VALUE read-only with no error enough?** A write to VALUE is ignored and gives no PSLVERR (R5). The alternative (PSLVERR on writes to read-only registers) adds a second error rule and more mutants in R4. Kept simple.
3. **Examples.** `spec_v2.md` (spec with worked example tables, which the SVA arms use) can only be written after the reference RTL exists, because every example is checked by simulation against it (`spec_examples`). Planned examples: E1 a write of LOAD and CTRL then counting to expiry with auto-reload; E2 one-shot expiry and the flag clear; E3 an unmapped read with PSLVERR; E4 a write to LOAD at an expiry edge. Is that set enough, and should each example name the requirements it covers (as in the UART's)?
4. **Sizes.** The target is 40-60 held-out mutants (NEXT_STEPS P3). The RTL will be about 60-80 lines; the mutation operators produce roughly 3 mutants per line, so the target is reachable, but the number of valid non-equivalent mutants is only known after the baseline.
5. **Repair equivalence.** Before the first APB repair run, `equiv.py` must apply the sealed assumptions (otherwise a candidate that differs only under illegal master behaviour is graded DIFFERENT). That is a code step after the spec is approved.

## Reviewer's answers (REVIEW GATE P2, 2026-11-21 21:10) and what was done
1. M2 and M4 contradicted each other when reset falls after a setup edge. No M5; reset may abort a transfer: M2 and M3 now have the `rst_n` low escape, the spec says "a transfer interrupted by reset has no effect" (also in R1), and the assumptions file will have the escape (`(psel && !penable) |=> (!rst_n || (psel && penable))`, and likewise for stability) plus a hand-written cover `reach_reset_after_setup` proving "reset falls right after a setup edge" is reachable.
2. VALUE writes: ignored, no error, as written.
3. Examples: E1-E5 as planned, each tagged with its requirements, chosen from the requirements now (E1 the LOAD = N worked example below; E2 one-shot expiry and the flag clear; E3 an unmapped read with PSLVERR; E4 a LOAD write at an expiry edge; E5 a write interrupted by reset has no effect, R1), written after the reference RTL exists and checked by simulation; none chosen by looking at mutants; no more than these.
4. Sizes: if valid held-out mutants are below 40, report it; no RTL added to inflate it.
5. The sealed assumptions apply to every formal step (done in `veriloop/equiv.py`, `qualify.py`, `formal.py`, `judge.py`; tests per path in `tests/test_assumptions.py`); the testbench's master obeys M1-M4 (checked in simulation by the assumptions).
6. E1 timing, checked: LOAD = N written at edge t with `enable` already 1: count N at t+1, N-1 at t+2, ..., 0 at t+N+1; expiry at edge t+N+1 sets `flag`, visible at t+N+2 (with auto-reload the count is N again at t+N+2).
