# Judge escapes (bugs a visible detector misses)

Append-only; written by `python -m veriloop bugs-check`. One row per bug that the
testbench, the reference properties, or both, fail to catch. A row is a blind spot of
the judge, not of a model. Analyse here; do not tune held-out material from it.

## Mutant escapes from the baseline (context; from `results/1114-122014_baseline`)

Single-operator mutants that one detector misses, on all valid mutants (dev + held-out).
Fixed list, written by hand; the table below is appended by the tool.

| Design | Mutant | Change | Missed by | Caught by | Why (HISTORY 2026-11-13) |
|---|---|---|---|---|---|
| uart_tx | CRP_001_L26 | `tx` resets low | testbench | reference properties | the testbench does not check outputs during reset |
| uart_tx | SAH_001_L25 | state not reset | reference properties | testbench | the properties are disabled during reset (`disable iff`) |
| apb_timer | CRP_016_L48 | the count resets to 1 instead of 0 (dev) | reference properties | testbench | R1's second sentence (registers hold 0 after reset until written) is not checked by any reference property: the registers are visible only through reads, and the properties are disabled while reset is low (HISTORY 2026-11-23) |
| apb_timer | CRP_017_L49 | `enable` resets to 1 instead of 0 (held-out) | reference properties | testbench | R1's second sentence (registers hold 0 after reset until written) is not checked by any reference property: the registers are visible only through reads, and the properties are disabled while reset is low (HISTORY 2026-11-23) |
| apb_timer | CRP_020_L52 | `flag` resets to 1 instead of 0 (held-out) | reference properties | testbench | R1's second sentence (registers hold 0 after reset until written) is not checked by any reference property: the registers are visible only through reads, and the properties are disabled while reset is low (HISTORY 2026-11-23) |

## Realistic bugs (P4b b), appended by `bugs-check`

| Logged | Design | Bug | Category | Missed by | Caught by | Equivalence | Evidence |
|---|---|---|---|---|---|---|---|
| 2026-11-14 22:09 | rr_arbiter | RB_ARB_4 | state update when idle | reference properties | testbench | DIFFERENT | `runs/rr_arbiter/1114-215641_bugcheck` |
| 2026-11-14 22:09 | uart_tx | RB_UART_6 | forgotten reset | testbench | reference properties | DIFFERENT | `runs/uart_tx/1114-215752_bugcheck` |
| 2026-11-14 23:18 | rr_arbiter | RB_ARB_4 | state update when idle | reference properties | testbench | DIFFERENT | `runs/rr_arbiter/1114-231626_bugcheck` |
| 2026-11-14 23:29 | uart_tx | RB_UART_6 | forgotten reset | testbench | reference properties | DIFFERENT | `runs/uart_tx/1114-231812_bugcheck` |
| 2026-11-23 21:08 | apb_timer | RB_APB_2 | clear beats set | reference properties | testbench | DIFFERENT | `runs/apb_timer/1123-210435_bugcheck` |
| 2026-11-23 21:18 | apb_timer | RB_APB_2 | clear beats set | reference properties | testbench | DIFFERENT | `runs/apb_timer/1123-211414_bugcheck` |
