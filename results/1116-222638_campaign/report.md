# LLM campaign

Models: nvidia:nvidia/nemotron-3-ultra-550b-a55b  
Arm: **E0**; grammar v4, prompt v4, spec file spec.md, mode whole, reply budget 20000 tokens.  
Samples per model per design: 3  
All LLM-property scores are on the sealed held-out mutants.

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 20 | 8 | 8 | 4 | 0 | 2 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 16 | 5 | 4 | 0 | 1 | 0 | 0 | 10 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | none |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 32 | 0 | 0 | 0 | 0 | 2 | 0 | 13 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 9 | 1 | 1 | 0 | 0 | 0 | 1 | 3 | 5/25 = 20% [95% CI 9-39%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R3, R4, R5, R6 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 11 | 0 | 0 | 0 | 0 | 0 | 1 | 4 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R3, R4, R5 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 9 | 2 | 2 | 0 | 0 | 0 | 1 | 3 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4, R5, R6 |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 27/36 = 75% [95% CI 59-86%] | 3 | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 17/75 = 23% [95% CI 15-33%] | 3 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 0

Mutant (kill) checks: rr_arbiter: 0 near limit, 0 PDR fall-backs; uart_tx: 7 near limit, 2 PDR fall-backs

