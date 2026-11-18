# Per sample vs pipeline (union of k samples): route A and route A + term splitting, held-out

Source `1115-091512_rescore`. **Per sample** = the mean over single samples; **pipeline = union of k** = the properties of all k OK samples together (a mutant is killed if any property fails; all kept properties are proven on the reference, so the union is sound). No sample is selected by held-out results. Samples share the same mutants: intervals are too narrow.

## rr_arbiter (12 valid held-out mutants)

| Model | k | Per sample, route A | Per sample, + split | Pipeline (union of k), route A | Pipeline (union of k), + split |
|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b | 3 | 9/12, 3/12, 9/12 (58%) | 9/12, 3/12, 9/12 (58%) | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] |
| nvidia:google/gemma-4-31b-it | 3 | 7/12, 7/12, 7/12 (58%) | 7/12, 7/12, 7/12 (58%) | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] |

## uart_tx (25 valid held-out mutants)

| Model | k | Per sample, route A | Per sample, + split | Pipeline (union of k), route A | Pipeline (union of k), + split |
|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b | 2 | 21/25, 21/25 (84%) | 21/25, 21/25 (84%) | 21/25 = 84% [95% CI 65-94%] | 21/25 = 84% [95% CI 65-94%] |
| nvidia:google/gemma-4-31b-it | 3 | 7/25, 21/25, 21/25 (65%) | 18/25, 21/25, 21/25 (80%) | 21/25 = 84% [95% CI 65-94%] | 21/25 = 84% [95% CI 65-94%] |

