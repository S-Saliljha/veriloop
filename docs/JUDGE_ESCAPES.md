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

## Realistic bugs (P4b b), appended by `bugs-check`

| Logged | Design | Bug | Category | Missed by | Caught by | Equivalence | Evidence |
|---|---|---|---|---|---|---|---|
| 2026-11-14 22:09 | rr_arbiter | RB_ARB_4 | state update when idle | reference properties | testbench | DIFFERENT | `runs/rr_arbiter/1114-215641_bugcheck` |
| 2026-11-14 22:09 | uart_tx | RB_UART_6 | forgotten reset | testbench | reference properties | DIFFERENT | `runs/uart_tx/1114-215752_bugcheck` |
| 2026-11-14 23:18 | rr_arbiter | RB_ARB_4 | state update when idle | reference properties | testbench | DIFFERENT | `runs/rr_arbiter/1114-231626_bugcheck` |
| 2026-11-14 23:29 | uart_tx | RB_UART_6 | forgotten reset | testbench | reference properties | DIFFERENT | `runs/uart_tx/1114-231812_bugcheck` |
