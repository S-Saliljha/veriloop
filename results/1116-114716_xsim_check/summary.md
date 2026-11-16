# xsim-check: compiled monitors (Icarus) against native SVA (Vivado XSim 2026.1)

Reference properties; golden RTL + the first 15 valid mutants per design; same testbench and seed (1). 'Identical' = the set of properties that failed at least once is the same in both simulators. A *false alarm* is a property that fails in the compiled monitor but not in native SVA (a compiler bug); 'XSim only' is the reverse. The raw run folders are under `runs/` (ignored by git); these are the per-case results copied from them.

| Stage | Design | Cases | Identical | False alarms | XSim only | Source run |
|---|---|---|---|---|---|---|
| stage1_first_run_47of48 | fifo | 16 | 15 | 0 cases (none) | ROR_002_L27 | `runs/fifo/1114-113738_xsimcheck` |
| stage1_first_run_47of48 | rr_arbiter | 16 | 16 | 0 cases (none) | none | `runs/rr_arbiter/1114-113938_xsimcheck` |
| stage1_first_run_47of48 | uart_tx | 16 | 16 | 0 cases (none) | none | `runs/uart_tx/1114-114132_xsimcheck` |
| stage2_after_x_fix_before_testbench_fix | fifo | 16 | 16 | 0 cases (none) | none | `runs/fifo/1114-114717_xsimcheck` |
| stage2_after_x_fix_before_testbench_fix | rr_arbiter | 16 | 0 | 16 cases (golden, CRP_001_L19, ...) | none | `runs/rr_arbiter/1114-114902_xsimcheck` |
| stage2_after_x_fix_before_testbench_fix | uart_tx | 16 | 16 | 0 cases (none) | none | `runs/uart_tx/1114-115046_xsimcheck` |
| stage3_final_48of48 | fifo | 16 | 16 | 0 cases (none) | none | `runs/fifo/1114-120559_xsimcheck` |
| stage3_final_48of48 | rr_arbiter | 16 | 16 | 0 cases (none) | none | `runs/rr_arbiter/1114-120734_xsimcheck` |
| stage3_final_48of48 | uart_tx | 16 | 16 | 0 cases (none) | none | `runs/uart_tx/1114-120916_xsimcheck` |

Totals (cases identical / cases): stage1_first_run_47of48: 47/48; stage2_after_x_fix_before_testbench_fix: 32/48; stage3_final_48of48: 48/48.

Stage 1 found one difference: unknown (X) values passed silently in the compiled monitor (fifo `ROR_002_L27`). Fixing that exposed a time-0 reset race in the testbenches (stage 2: every rr_arbiter case differed on the reset property). Fixing the testbenches gave stage 3. See `results/HISTORY.md` 2026-11-14.
