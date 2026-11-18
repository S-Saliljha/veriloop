# Per sample vs pipeline (union of k samples): route A and route A + term splitting, held-out

Source `1117-215857_campaign`. **Per sample** = the mean over single samples; **pipeline = union of k** = the properties of all k OK samples together (a mutant is killed if any property fails; all kept properties are proven on the reference, so the union is sound). No sample is selected by held-out results. Samples share the same mutants: intervals are too narrow.

## rr_arbiter (12 valid held-out mutants)

| Model | k | Per sample, route A | Per sample, + split | Pipeline (union of k), route A | Pipeline (union of k), + split |
|---|---|---|---|---|---|
| nvidia:nvidia/nemotron-3-ultra-550b-a55b | 3 | 11/12, 7/12, 2/12 (56%) | 11/12, 7/12, 2/12 (56%) | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] |

## uart_tx (25 valid held-out mutants)

| Model | k | Per sample, route A | Per sample, + split | Pipeline (union of k), route A | Pipeline (union of k), + split |
|---|---|---|---|---|---|
| nvidia:nvidia/nemotron-3-ultra-550b-a55b | 3 | 25/25, 22/25, 25/25 (96%) | 25/25, 22/25, 25/25 (96%) | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] |

