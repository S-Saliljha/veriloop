# LLM campaign

Models: cerebras:gpt-oss-120b  
Arm: **E0b**; grammar v4, prompt v4, spec file spec.md, mode whole, reply budget 6000 tokens.  
Samples per model per design: 3  
All LLM-property scores are on the sealed held-out mutants.

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | cerebras:gpt-oss-120b | 0 | 22 | 2 | 2 | 8 | 0 | 1 | 0 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 0+feedback | 22 | 2 | 4 | 5 | 0 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5 |
| rr_arbiter | cerebras:gpt-oss-120b | 1 | 33 | 0 | 0 | 8 | 0 | 5 | 0 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 1+feedback | 33 | 0 | 1 | 4 | 4 | 0 | 0 | 9 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | cerebras:gpt-oss-120b | 2 | 0 | - | - | - | - | - | - | 0 | TRUNCATED: TRUNCATED: the reply was cut off by the 6000-token reply bud | - | - | - |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | cerebras:gpt-oss-120b | 0 | 24 | 3 | 3 | 11 | 0 | 0 | 0 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4, R6 |
| uart_tx | cerebras:gpt-oss-120b | 0+feedback | 24 | 3 | 2 | 8 | 1 | 0 | 0 | 8 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | cerebras:gpt-oss-120b | 1 | 0 | - | - | - | - | - | - | 0 | TRUNCATED: TRUNCATED: the reply was cut off by the 6000-token reply bud | - | - | - |
| uart_tx | cerebras:gpt-oss-120b | 2 | 23 | 0 | 0 | 11 | 0 | 0 | 0 | 5 | 7/25 = 28% [95% CI 14-48%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R4 |
| uart_tx | cerebras:gpt-oss-120b | 2+feedback | 23 | 0 | 6 | 0 | 5 | 0 | 0 | 11 | 23/25 = 92% [95% CI 75-98%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |

### Route B (counterexample feedback): outcome of every property sent back

Each property that failed on the reference (or was vacuous) in route A gets exactly one outcome. Only 'still failing' counts against the model. 'Set aside' gives the reason: bounded (proven only to a depth, rule 6) or tool error (our infrastructure, rule 5). Route B only adds properties to route A's set, so a sample that lost some feedback requests ('partial_infra') has a valid LOWER BOUND as its route-B rate; it is shown on its own row, never pooled. 'all_infra' and 'crashed' samples are excluded.

| Design | Model | Sample | Sent back | Recovered | Still failing | Dropped | Infra | Set aside | Route-B status |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | 0+feedback | 9 | 4 | 5 | 0 | 0 | 0 | complete |
| rr_arbiter | cerebras:gpt-oss-120b | 1+feedback | 9 | 1 | 4 | 4 | 0 | 0 | complete |
| uart_tx | cerebras:gpt-oss-120b | 0+feedback | 11 | 2 | 8 | 1 | 0 | 0 | complete |
| uart_tx | cerebras:gpt-oss-120b | 2+feedback | 11 | 6 | 0 | 5 | 0 | 0 | complete |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | 14/24 = 58% [95% CI 39-76%] | 2 | - |
| rr_arbiter | cerebras:gpt-oss-120b (+feedback) | 16/24 = 67% [95% CI 47-82%] | 2 | - |
| uart_tx | cerebras:gpt-oss-120b | 28/50 = 56% [95% CI 42-69%] | 2 | - |
| uart_tx | cerebras:gpt-oss-120b (+feedback) | 44/50 = 88% [95% CI 76-94%] | 2 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 0

Mutant (kill) checks: rr_arbiter: 0 near limit, 0 PDR fall-backs; uart_tx: 39 near limit, 6 PDR fall-backs, survived after fall-back: CRP_010_L46, CRP_017_L59, SAH_005_L46

## Infrastructure errors (not counted against any model)

- rr_arbiter / cerebras:gpt-oss-120b / 2: TRUNCATED: TRUNCATED: the reply was cut off by the 6000-token reply budget (6000 completion tokens, 5339 of them hidden reasoning)
- uart_tx / cerebras:gpt-oss-120b / 1: TRUNCATED: TRUNCATED: the reply was cut off by the 6000-token reply budget (6000 completion tokens, 5997 of them hidden reasoning)

