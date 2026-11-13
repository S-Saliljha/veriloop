# LLM campaign

Models: groq:openai/gpt-oss-120b, nvidia:google/gemma-4-31b-it  
Samples per model per design: 3  
All LLM-property scores are on the sealed held-out mutants.

## 1. Generated assertions

In '+feedback' rows, 'Fixed' counts properties repaired from counterexamples, and 'Contradict reference' counts those still failing after the feedback rounds.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Vacuous | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | *hand-written reference* | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | *testbench only* | - | - | - | - | - | - | - | 12/12 = 100% [95% CI 76-100%] | - | - | - |
| rr_arbiter | groq:openai/gpt-oss-120b | 0 | 21 | 7 | 7 | 4 | 1 | 8 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R3, R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 0+feedback | 21 | 7 | 0 | 0 | 0 | 8 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R3, R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 1 | 23 | 0 | 0 | 10 | 0 | 6 | 3/12 = 25% [95% CI 9-53%] | 12/12 = 100% [95% CI 76-100%] | 0 | R4, R5, R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 1+feedback | 23 | 0 | 6 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 2 | 14 | 0 | 0 | 4 | 1 | 5 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | groq:openai/gpt-oss-120b | 2+feedback | 14 | 0 | 0 | 0 | 0 | 5 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 0 | 22 | 0 | 0 | 4 | 0 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 0+feedback | 22 | 0 | 4 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 1 | 26 | 0 | 0 | 4 | 0 | 12 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 1+feedback | 26 | 0 | 4 | 0 | 0 | 16 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 2 | 27 | 13 | 8 | 9 | 0 | 8 | 7/12 = 58% [95% CI 32-81%] | 12/12 = 100% [95% CI 76-100%] | 0 | R5, R6 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 2+feedback | 27 | 13 | 4 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 12/12 = 100% [95% CI 76-100%] | 0 | R6 |
| uart_tx | *hand-written reference* | - | - | - | - | - | - | - | 25/25 = 100% [95% CI 87-100%] | - | - | - |
| uart_tx | *testbench only* | - | - | - | - | - | - | - | 24/25 = 96% [95% CI 80-99%] | - | - | - |
| uart_tx | groq:openai/gpt-oss-120b | 0 | 14 | 2 | 2 | 10 | 0 | 4 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 1 | R3, R5, R6 |
| uart_tx | groq:openai/gpt-oss-120b | 0+feedback | 14 | 2 | 2 | 8 | 0 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R6 |
| uart_tx | groq:openai/gpt-oss-120b | 1 | 25 | 8 | 8 | 9 | 0 | 7 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | groq:openai/gpt-oss-120b | 1+feedback | 25 | 8 | 0 | 9 | 0 | 7 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R4 |
| uart_tx | groq:openai/gpt-oss-120b | 2 | 23 | 10 | 10 | 10 | 1 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R6 |
| uart_tx | groq:openai/gpt-oss-120b | 2+feedback | 23 | 10 | 2 | 8 | 0 | 8 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | none |
| uart_tx | nvidia:google/gemma-4-31b-it | 0 | 19 | 12 | 12 | 12 | 0 | 4 | 7/25 = 28% [95% CI 14-48%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4, R6 |
| uart_tx | nvidia:google/gemma-4-31b-it | 0+feedback | 19 | 12 | 3 | 8 | 0 | 7 | 23/25 = 92% [95% CI 75-98%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R4 |
| uart_tx | nvidia:google/gemma-4-31b-it | 1 | 0 | - | - | - | - | 0 | INFRA_ERROR: SvaSubsetError: duplicate property label 'a_r5_bit0' | - | - | - |
| uart_tx | nvidia:google/gemma-4-31b-it | 2 | 22 | 16 | 13 | 10 | 1 | 6 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2, R6 |
| uart_tx | nvidia:google/gemma-4-31b-it | 2+feedback | 22 | 16 | 1 | 9 | 0 | 7 | 21/25 = 84% [95% CI 65-94%] | 25/25 = 100% [95% CI 87-100%] | 1 | R2 |

### Pooled held-out kill rate per model

| Design | Model | Pooled (all samples) |
|---|---|---|
| rr_arbiter | groq:openai/gpt-oss-120b | 21/36 = 58% [95% CI 42-73%] |
| rr_arbiter | groq:openai/gpt-oss-120b (+feedback) | 27/36 = 75% [95% CI 59-86%] |
| rr_arbiter | nvidia:google/gemma-4-31b-it | 21/36 = 58% [95% CI 42-73%] |
| rr_arbiter | nvidia:google/gemma-4-31b-it (+feedback) | 27/36 = 75% [95% CI 59-86%] |
| uart_tx | groq:openai/gpt-oss-120b | 48/75 = 64% [95% CI 53-74%] |
| uart_tx | groq:openai/gpt-oss-120b (+feedback) | 63/75 = 84% [95% CI 74-91%] |
| uart_tx | nvidia:google/gemma-4-31b-it | 28/50 = 56% [95% CI 42-69%] |
| uart_tx | nvidia:google/gemma-4-31b-it (+feedback) | 44/50 = 88% [95% CI 76-94%] |

## Infrastructure errors (not counted against any model)

- uart_tx / groq:openai/gpt-oss-120b / 2: PROVIDER_ERROR: AUTH: HTTP 401: {"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}

- uart_tx / nvidia:google/gemma-4-31b-it / 1: INFRA_ERROR: SvaSubsetError: duplicate property label 'a_r5_bit0'

