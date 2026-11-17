# LLM campaign

Models: cerebras:gpt-oss-120b  
Arm: **E0c**; grammar v4, prompt v4, spec file spec.md, mode whole, reply budget 20000 tokens.  
Samples per model per design: 3  
All LLM-property scores are on the sealed held-out mutants.
Kill-mode PDR limit: 600 s per check.

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | cerebras:gpt-oss-120b | 0 | 23 | 6 | 6 | 8 | 0 | 0 | 0 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 0+feedback | 23 | 6 | 3 | 1 | 4 | 0 | 0 | 11 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 1 | 21 | 0 | 0 | 4 | 0 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 1+feedback | 21 | 0 | 0 | 0 | 4 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 2 | 28 | 3 | 3 | 8 | 0 | 1 | 0 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 2+feedback | 28 | 3 | 4 | 0 | 5 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | cerebras:gpt-oss-120b | 0 | 10 | 3 | 4 | 3 | 0 | 0 | 0 | 5 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R4, R5 |
| uart_tx | cerebras:gpt-oss-120b | 0+feedback | 10 | 3 | 1 | 0 | 2 | 0 | 0 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R5 |
| uart_tx | cerebras:gpt-oss-120b | 1 | 26 | 8 | 8 | 11 | 0 | 0 | 0 | 5 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R5 |
| uart_tx | cerebras:gpt-oss-120b | 1+feedback | 26 | 8 | 2 | 0 | 9 | 0 | 0 | 7 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | none |
| uart_tx | cerebras:gpt-oss-120b | 2 | 13 | 0 | 0 | 2 | 0 | 0 | 0 | 5 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |
| uart_tx | cerebras:gpt-oss-120b | 2+feedback | 13 | 0 | 0 | 0 | 2 | 0 | 0 | 5 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |

### Route B (counterexample feedback): outcome of every property sent back

Each property that failed on the reference (or was vacuous) in route A gets exactly one outcome. Only 'still failing' counts against the model. 'Set aside' gives the reason: bounded (proven only to a depth, rule 6) or tool error (our infrastructure, rule 5). Route B only adds properties to route A's set, so a sample that lost some feedback requests ('partial_infra') has a valid LOWER BOUND as its route-B rate; it is shown on its own row, never pooled. 'all_infra' and 'crashed' samples are excluded.

| Design | Model | Sample | Sent back | Recovered | Still failing | Dropped | Infra | Set aside | Route-B status |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | 0+feedback | 8 | 3 | 1 | 4 | 0 | 0 | complete |
| rr_arbiter | cerebras:gpt-oss-120b | 1+feedback | 4 | 0 | 0 | 4 | 0 | 0 | complete |
| rr_arbiter | cerebras:gpt-oss-120b | 2+feedback | 9 | 4 | 0 | 5 | 0 | 0 | complete |
| uart_tx | cerebras:gpt-oss-120b | 0+feedback | 3 | 1 | 0 | 2 | 0 | 0 | complete |
| uart_tx | cerebras:gpt-oss-120b | 1+feedback | 11 | 2 | 0 | 9 | 0 | 0 | complete |
| uart_tx | cerebras:gpt-oss-120b | 2+feedback | 2 | 0 | 0 | 2 | 0 | 0 | complete |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | 23/36 = 64% [95% CI 48-78%] | 3 | - |
| rr_arbiter | cerebras:gpt-oss-120b (+feedback) | 27/36 = 75% [95% CI 59-86%] | 3 | - |
| uart_tx | cerebras:gpt-oss-120b | 52/75 = 69% [95% CI 58-79%] | 3 | - |
| uart_tx | cerebras:gpt-oss-120b (+feedback) | 67/75 = 89% [95% CI 80-94%] | 3 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 1 (a_r5_tx_timing)

Mutant (kill) checks: rr_arbiter: 0 near limit, 0 PDR fall-backs; uart_tx: 0 near limit, 0 PDR fall-backs

