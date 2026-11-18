# Per sample vs pipeline (union of k samples): route A and route A + term splitting, held-out

Source `1118-101140_campaign`. **Per sample** = the mean over single samples; **pipeline = union of k** = the properties of all k OK samples together (a mutant is killed if any property fails; all kept properties are proven on the reference, so the union is sound). No sample is selected by held-out results. Samples share the same mutants: intervals are too narrow.

## rr_arbiter (12 valid held-out mutants)

| Model | k | Per sample, route A | Per sample, + split | Pipeline (union of k), route A | Pipeline (union of k), + split |
|---|---|---|---|---|---|
| cerebras:gpt-oss-120b | 3 | 3/12, 9/12, 7/12 (53%) | 3/12, 9/12, 7/12 (53%) | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] |

## uart_tx (25 valid held-out mutants)

| Model | k | Per sample, route A | Per sample, + split | Pipeline (union of k), route A | Pipeline (union of k), + split |
|---|---|---|---|---|---|
| cerebras:gpt-oss-120b | 3 | 19/25, 25/25, 25/25 (92%) | 19/25, 25/25, 25/25 (92%) | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] |

