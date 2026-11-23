# Route D: feedback from the spec's worked examples

Sources: `results/1123-213337_campaign` (arms APB-E2); grammar v5, spec `spec_v2.md`; 2 rounds, up to 5 properties per request, reply budget 20000.  
**Leak-free**: a request holds the spec, the model's own properties and rows of the spec's own example tables; no counterexample, golden result, mutant or RTL. Reported separately from route A (which stays the headline). Scores are on the sealed HELD-OUT mutants; dev next to them.

| Design | Model | Sample | Route A held-out | Route D held-out | Route D + split held-out | Route A dev | Route D dev | Failed an example | Replaced / dropped / added | Requests | Infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| apb_timer | cerebras:gpt-oss-120b | s0 | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 5 | 1 / 4 / 0 | 1 | 0 |
| apb_timer | cerebras:gpt-oss-120b | s1 | 10/43 = 23% [95% CI 13-38%] | 19/43 = 44% [95% CI 30-59%] | 19/43 = 44% [95% CI 30-59%] | 13/43 = 30% [95% CI 19-45%] | 21/43 = 49% [95% CI 35-63%] | 10 | 7 / 6 / 0 | 3 | 0 |
| apb_timer | cerebras:gpt-oss-120b | s2 | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 7 | 4 / 5 / 0 | 3 | 0 |
| apb_timer | cerebras:gpt-oss-120b | s3 | 10/43 = 23% [95% CI 13-38%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 19/43 = 44% [95% CI 30-59%] | 6 | 5 / 5 / 5 | 3 | 0 |
| apb_timer | cerebras:gpt-oss-120b | s4 | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 4 | 9 / 5 / 6 | 3 | 0 |
| apb_timer | cerebras:gpt-oss-120b | s5 | 3/43 = 7% [95% CI 2-19%] | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 3/43 = 7% [95% CI 2-19%] | 8/43 = 19% [95% CI 10-33%] | 5 | 6 / 1 / 0 | 2 | 0 |
| apb_timer | cerebras:gpt-oss-120b | s6 | 10/43 = 23% [95% CI 13-38%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 19/43 = 44% [95% CI 30-59%] | 11 | 5 / 7 / 7 | 4 | 0 |
| apb_timer | cerebras:gpt-oss-120b | s7 | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 14/43 = 33% [95% CI 20-47%] | 14/43 = 33% [95% CI 20-47%] | 12 | 8 / 9 / 1 | 4 | 0 |

Spend (own ledger, tokens x price): before {'cerebras': 0.701976}, now {'cerebras': 0.833479}.

Pooled samples share the same mutants, so pooled intervals are too narrow; a single sample is not a result.
- apb_timer cerebras:gpt-oss-120b pooled held-out over 8 samples: route A 79/344 = 23% [95% CI 19-28%]; route D 102/344 = 30% [95% CI 25-35%]; route D + split 102/344 = 30% [95% CI 25-35%]
