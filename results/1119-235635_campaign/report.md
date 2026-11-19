# LLM campaign

Models: nvidia:nvidia/nemotron-3-ultra-550b-a55b  
Arm: **E2more**; grammar v5, prompt v5, spec file spec_v2.md, mode whole, reply budget 20000 tokens.  
Samples per model per design: 5  
All LLM-property scores are on the sealed held-out mutants.
Kill-mode PDR limit: 600 s per check.

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 0 | - | - | - | - | - | - | 0 | TRUNCATED: TRUNCATED: the reply was cut off by the 20000-token reply bu | - | - | - |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 20 | 7 | 7 | 10 | 0 | 1 | 0 | 3 | 3/12 = 25% [95% CI 9-53%] | 12/12 = 100% [95% CI 76-100%] | 0 | R4, R5, R6 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 0 | - | - | - | - | - | - | 0 | TRUNCATED: TRUNCATED: the reply was cut off by the 20000-token reply bu | - | - | - |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 3 | 10 | 3 | 2 | 1 | 0 | 4 | 0 | 5 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 4 | 16 | 1 | 1 | 5 | 0 | 1 | 0 | 4 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 23 | 1 | 1 | 3 | 0 | 0 | 0 | 16 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 9 | 3 | 2 | 2 | 1 | 0 | 0 | 4 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R4, R6 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 3 | 19 | 1 | 1 | 12 | 0 | 0 | 0 | 3 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R4, R5, R6 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 4 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 16 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 17/36 = 47% [95% CI 32-63%] | 3 | - |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 100/125 = 80% [95% CI 72-86%] | 5 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 2 (a_r2_r3_r5_frame, a_r5_frame)

Mutant (kill) checks: rr_arbiter: 0 near limit, 0 PDR fall-backs; uart_tx: 3 near limit, 0 PDR fall-backs

## Infrastructure errors (not counted against any model)

- rr_arbiter / nvidia:nvidia/nemotron-3-ultra-550b-a55b / 0: TRUNCATED: TRUNCATED: the reply was cut off by the 20000-token reply budget (20000 completion tokens, 18654 of them hidden reasoning)
- rr_arbiter / nvidia:nvidia/nemotron-3-ultra-550b-a55b / 2: TRUNCATED: TRUNCATED: the reply was cut off by the 20000-token reply budget (20000 completion tokens, 20000 of them hidden reasoning)

