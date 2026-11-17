# LLM campaign

Models: nvidia:nvidia/nemotron-3-ultra-550b-a55b  
Arm: **E1**; grammar v5, prompt v5, spec file spec.md, mode whole, reply budget 20000 tokens.  
Samples per model per design: 3  
All LLM-property scores are on the sealed held-out mutants.
Kill-mode PDR limit: 600 s per check.

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 20 | 11 | 7 | 5 | 6 | 0 | 0 | 6 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 19 | 4 | 4 | 8 | 0 | 0 | 0 | 5 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 17 | 1 | 1 | 1 | 0 | 1 | 0 | 5 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 8 | 1 | 1 | 2 | 0 | 0 | 0 | 3 | 5/25 = 20% [95% CI 9-39%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R4, R5, R6 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 13 | 0 | 0 | 1 | 0 | 1 | 0 | 8 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 17 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 21/36 = 58% [95% CI 42-73%] | 3 | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 55/75 = 73% [95% CI 62-82%] | 3 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 1 (a_r5_tx_frame)

Mutant (kill) checks: rr_arbiter: 0 near limit, 0 PDR fall-backs; uart_tx: 0 near limit, 0 PDR fall-backs

