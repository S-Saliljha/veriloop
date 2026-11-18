# LLM campaign

Models: nvidia:nvidia/nemotron-3-ultra-550b-a55b  
Arm: **E2**; grammar v5, prompt v5, spec file spec_v2.md, mode whole, reply budget 20000 tokens.  
Samples per model per design: 3  
All LLM-property scores are on the sealed held-out mutants.
Kill-mode PDR limit: 600 s per check.

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 21 | 6 | 5 | 7 | 0 | 5 | 0 | 9 | 11/12 = 92% [95% CI 65-99%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 16 | 5 | 5 | 5 | 0 | 1 | 0 | 5 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 11 | 2 | 0 | 4 | 1 | 0 | 0 | 2 | 2/12 = 17% [95% CI 5-45%] | 12/12 = 100% [95% CI 76-100%] | 0 | R3, R4, R5, R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 10 | 3 | 3 | 1 | 0 | 1 | 0 | 4 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4, R6 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 21 | 3 | 3 | 1 | 0 | 0 | 0 | 15 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 20/36 = 56% [95% CI 40-70%] | 3 | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 72/75 = 96% [95% CI 89-99%] | 3 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 1 (a_r5_frame)

Mutant (kill) checks: rr_arbiter: 0 near limit, 0 PDR fall-backs; uart_tx: 3 near limit, 0 PDR fall-backs

