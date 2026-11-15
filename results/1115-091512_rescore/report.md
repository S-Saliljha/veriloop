# LLM campaign

Models: groq:openai/gpt-oss-120b, nvidia:google/gemma-4-31b-it  
Samples per model per design: 3  
All LLM-property scores are on the sealed held-out mutants.

Re-scored offline (no API calls) from `results/1114-084821_rescore` with the current accounting. Held-out kill rates are carried over unless a sample was replayed below.

Reply-budget scan of the campaign's cassettes: 76 successful replies, 1 cut off by the reply budget (finish_reason `length`).  
- uart_tx__groq_openai_gpt-oss-120b.jsonl line 0 (sva_generate): the reply was cut off by the 6000-token reply budget (6000 completion tokens, 3107 of them hidden reasoning)

**Excluded: the first answer was cut off by our reply budget (infrastructure, rule 5; never a model result, never pooled):**

- uart_tx / groq:openai/gpt-oss-120b / s0: the reply was cut off by the 6000-token reply budget (6000 completion tokens, 3107 of them hidden reasoning)

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | groq:openai/gpt-oss-120b | 0 | 21 | 7 | 7 | 4 | 0 | 1 | 4 | 8 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R3, R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 0+feedback | 21 | 7 | 0 | 0 | 4 | 0 | 0 | 8 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R3, R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 1 | 23 | 0 | 0 | 10 | 0 | 0 | 0 | 6 | 3/12 = 25% [95% CI 9-53%] | 12/12 = 100% [95% CI 76-100%] | 0 | R4, R5, R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 1+feedback | 23 | 0 | 6 | 0 | 0 | 0 | 4 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 2 | 14 | 0 | 0 | 4 | 0 | 1 | 0 | 5 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 2+feedback | 14 | 0 | 0 | 0 | 4 | 0 | 0 | 5 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 0 | 22 | 0 | 0 | 4 | 0 | 0 | 4 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 0+feedback | 22 | 0 | 4 | 0 | 0 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 1 | 26 | 0 | 0 | 4 | 0 | 0 | 4 | 12 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 1+feedback | 26 | 0 | 4 | 0 | 0 | 0 | 0 | 16 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 2 | 27 | 13 | 8 | 9 | 5 | 0 | 0 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 2+feedback | 27 | 13 | 4 | 0 | 4 | 0 | 1 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | groq:openai/gpt-oss-120b | 0 | 14 | - | - | - | - | - | - | 0 | TRUNCATED: the reply was cut off by the 6000-token reply budget (6000 c | - | - | - |
| uart_tx | groq:openai/gpt-oss-120b | 1 | 25 | 8 | 8 | 9 | 0 | 0 | 0 | 7 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | groq:openai/gpt-oss-120b | 1+feedback | 25 | 8 | 0 | 0 | 0 | 0 | 9 | 7 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | groq:openai/gpt-oss-120b | 2 | 23 | 10 | 10 | 10 | 0 | 1 | 0 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R6 |
| uart_tx | groq:openai/gpt-oss-120b | 2+feedback | 23 | 10 | 2 | 3 | 0 | 0 | 5 | 8 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | none |
| uart_tx | nvidia:google/gemma-4-31b-it | 0 | 19 | 12 | 12 | 12 | 0 | 0 | 0 | 4 | 7/25 = 28% [95% CI 14-48%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4, R6 |
| uart_tx | nvidia:google/gemma-4-31b-it | 0+feedback | 19 | 12 | 3 | 8 | 1 | 0 | 0 | 7 | 23/25 = 92% [95% CI 75-98%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4 |
| uart_tx | nvidia:google/gemma-4-31b-it | 1 | 20 | 14 | 14 | 10 | 0 | 0 | 1 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4, R6 |
| uart_tx | nvidia:google/gemma-4-31b-it | 1+feedback | 20 | 14 | 0 | 0 | 0 | 0 | 10 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4, R6 |
| uart_tx | nvidia:google/gemma-4-31b-it | 2 | 22 | 16 | 13 | 10 | 0 | 1 | 0 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R6 |
| uart_tx | nvidia:google/gemma-4-31b-it | 2+feedback | 22 | 16 | 1 | 9 | 0 | 0 | 0 | 7 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2 |

### Route B (counterexample feedback): outcome of every property sent back

Each property that failed on the reference (or was vacuous) in route A gets exactly one outcome. Only 'still failing' counts against the model. 'Set aside' gives the reason: bounded (proven only to a depth, rule 6) or tool error (our infrastructure, rule 5). Route B only adds properties to route A's set, so a sample that lost some feedback requests ('partial_infra') has a valid LOWER BOUND as its route-B rate; it is shown on its own row, never pooled. 'all_infra' and 'crashed' samples are excluded.

| Design | Model | Sample | Sent back | Recovered | Still failing | Dropped | Infra | Set aside | Route-B status |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | groq:openai/gpt-oss-120b | 0+feedback | 4 | 0 | 0 | 4 | 0 | 0 | complete |
| rr_arbiter | groq:openai/gpt-oss-120b | 1+feedback | 10 | 6 | 0 | 0 | 0 | 4 (4 unrecorded (older log)) | complete |
| rr_arbiter | groq:openai/gpt-oss-120b | 2+feedback | 4 | 0 | 0 | 4 | 0 | 0 | complete |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 0+feedback | 4 | 4 | 0 | 0 | 0 | 0 | complete |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 1+feedback | 4 | 4 | 0 | 0 | 0 | 0 | complete |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 2+feedback | 9 | 4 | 0 | 4 | 0 | 1 (1 unrecorded (older log)) | complete |
| uart_tx | groq:openai/gpt-oss-120b | 1+feedback | 9 | 0 | 0 | 0 | 9 | 0 | all_infra |
| uart_tx | groq:openai/gpt-oss-120b | 2+feedback | 10 | 2 | 3 | 0 | 5 | 0 | partial_infra |
| uart_tx | nvidia:google/gemma-4-31b-it | 0+feedback | 12 | 3 | 8 | 1 | 0 | 0 | complete |
| uart_tx | nvidia:google/gemma-4-31b-it | 1+feedback | 10 | 0 | 0 | 0 | 10 | 0 | all_infra |
| uart_tx | nvidia:google/gemma-4-31b-it | 2+feedback | 10 | 1 | 9 | 0 | 0 | 0 | complete |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| rr_arbiter | groq:openai/gpt-oss-120b | 21/36 = 58% [95% CI 42-73%] | 3 | - |
| rr_arbiter | groq:openai/gpt-oss-120b (+feedback) | 27/36 = 75% [95% CI 59-86%] | 3 | - |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 21/36 = 58% [95% CI 42-73%] | 3 | - |
| rr_arbiter | nvidia:google/gemma-4-31b-it (+feedback) | 27/36 = 75% [95% CI 59-86%] | 3 | - |
| uart_tx | groq:openai/gpt-oss-120b | 42/50 = 84% [95% CI 71-92%] | 2 | - |
| uart_tx | groq:openai/gpt-oss-120b (+feedback) | none poolable | 0 | s1 (all_infra) |
| uart_tx | groq:openai/gpt-oss-120b (+feedback), s2 | lower bound 21/25 = 84% [95% CI 65-94%] (1 feedback request(s) lost) | not pooled | - |
| uart_tx | nvidia:google/gemma-4-31b-it | 49/75 = 65% [95% CI 54-75%] | 3 | - |
| uart_tx | nvidia:google/gemma-4-31b-it (+feedback) | 44/50 = 88% [95% CI 76-94%] | 2 | s1 (all_infra) |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): rr_arbiter: 0; uart_tx: 0

Mutant (kill) checks: rr_arbiter: not recorded; uart_tx: not recorded

## Infrastructure errors (not counted against any model)

- uart_tx / groq:openai/gpt-oss-120b / 2: PROVIDER_ERROR: AUTH: HTTP 401: {"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}

- uart_tx / nvidia:google/gemma-4-31b-it / 1: INFRA_ERROR: SvaSubsetError: duplicate property label 'a_r5_bit0'
- uart_tx / groq:openai/gpt-oss-120b / 0: TRUNCATED: the reply was cut off by the 6000-token reply budget (6000 completion tokens, 3107 of them hidden reasoning)

