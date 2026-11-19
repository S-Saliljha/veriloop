# LLM campaign

Models: cerebras:gpt-oss-120b  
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
| rr_arbiter | cerebras:gpt-oss-120b | 0 | 16 | 2 | 2 | 5 | 0 | 0 | 0 | 5 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 1 | 27 | 4 | 2 | 4 | 1 | 2 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 2 | 20 | 7 | 3 | 6 | 4 | 0 | 0 | 4 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 3 | 19 | 0 | 0 | 7 | 0 | 0 | 0 | 4 | 3/12 = 25% [95% CI 9-53%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 4 | 25 | 5 | 3 | 5 | 0 | 0 | 0 | 10 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | cerebras:gpt-oss-120b | 0 | 90 | 0 | 0 | 12 | 0 | 0 | 0 | 74 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | cerebras:gpt-oss-120b | 1 | 10 | 2 | 0 | 1 | 2 | 0 | 0 | 3 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R4, R5, R6 |
| uart_tx | cerebras:gpt-oss-120b | 2 | 21 | 9 | 9 | 2 | 0 | 1 | 0 | 16 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | cerebras:gpt-oss-120b | 3 | 26 | 1 | 1 | 2 | 0 | 0 | 0 | 13 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R4, R6 |
| uart_tx | cerebras:gpt-oss-120b | 4 | 24 | 1 | 1 | 3 | 0 | 0 | 0 | 15 | 19/25 = 76% [95% CI 57-89%] | 25/25 = 100% [95% CI 87-100%] | 1 | R6 |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | 35/60 = 58% [95% CI 46-70%] | 5 | - |
| uart_tx | cerebras:gpt-oss-120b | 94/125 = 75% [95% CI 67-82%] | 5 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 0

Mutant (kill) checks: rr_arbiter: 0 near limit, 0 PDR fall-backs; uart_tx: 0 near limit, 0 PDR fall-backs

