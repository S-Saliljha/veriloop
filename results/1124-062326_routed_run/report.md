# Route D: feedback from the spec's worked examples

Sources: `results/1124-000551_campaign` (arms APB-E2); grammar v5, spec `spec_v2.md`; 2 rounds, up to 5 properties per request, reply budget 20000.  
**Leak-free**: a request holds the spec, the model's own properties and rows of the spec's own example tables; no counterexample, golden result, mutant or RTL. Reported separately from route A (which stays the headline). Scores are on the sealed HELD-OUT mutants; dev next to them.

| Design | Model | Sample | Route A held-out | Route D held-out | Route D + split held-out | Route A dev | Route D dev | Failed an example | Replaced / dropped / added | Requests | Infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 18/43 = 42% [95% CI 28-57%] | 18/43 = 42% [95% CI 28-57%] | 18/43 = 42% [95% CI 28-57%] | 28/43 = 65% [95% CI 50-78%] | 28/43 = 65% [95% CI 50-78%] | 3 | 0 / 3 / 0 | 1 | 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 12 | 3 / 9 / 0 | 3 | 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 23/43 = 53% [95% CI 39-67%] | 23/43 = 53% [95% CI 39-67%] | 8 | 3 / 5 / 0 | 2 | 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s3 | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 2 | 0 / 2 / 0 | 1 | 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s4 | 14/43 = 33% [95% CI 20-47%] | 20/43 = 47% [95% CI 33-61%] | 20/43 = 47% [95% CI 33-61%] | 17/43 = 40% [95% CI 26-54%] | 26/43 = 60% [95% CI 46-74%] | 1 | 1 / 1 / 11 | 2 | 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s6 | 30/43 = 70% [95% CI 55-81%] | 30/43 = 70% [95% CI 55-81%] | 30/43 = 70% [95% CI 55-81%] | 30/43 = 70% [95% CI 55-81%] | 30/43 = 70% [95% CI 55-81%] | 2 | 0 / 2 / 0 | 2 | 1 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s7 | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 4 | 2 / 3 / 5 | 2 | 0 |

Spend (own ledger, tokens x price): before {'cerebras': 0.833479}, now {'cerebras': 0.833479}.

Pooled samples share the same mutants, so pooled intervals are too narrow; a single sample is not a result.
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b pooled held-out over 7 samples: route A 148/301 = 49% [95% CI 44-55%]; route D 154/301 = 51% [95% CI 46-57%]; route D + split 154/301 = 51% [95% CI 46-57%]
