# Route D: feedback from the spec's worked examples

Sources: `results/1117-215857_campaign`, `results/1119-235635_campaign` (arms E2, E2more); grammar v5, spec `spec_v2.md`; 2 rounds, up to 5 properties per request, reply budget 20000.  
**Leak-free**: a request holds the spec, the model's own properties and rows of the spec's own example tables; no counterexample, golden result, mutant or RTL. Reported separately from route A (which stays the headline). Scores are on the sealed HELD-OUT mutants; dev next to them.

| Design | Model | Sample | Route A held-out | Route D held-out | Route D + split held-out | Route A dev | Route D dev | Failed an example | Replaced / dropped / added | Requests | Infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 1 | 1 / 0 / 0 | 1 | 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 1 | 0 / 1 / 0 | 1 | 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 2/12 = 17% [95% CI 5-45%] | 3/12 = 25% [95% CI 9-53%] | 3/12 = 25% [95% CI 9-53%] | 4/12 = 33% [95% CI 14-61%] | 5/12 = 42% [95% CI 19-68%] | 0 | 2 / 0 / 3 | 2 | 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s4 | 3/12 = 25% [95% CI 9-53%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 5/12 = 42% [95% CI 19-68%] | 11/12 = 92% [95% CI 65-99%] | 6 | 6 / 0 / 0 | 2 | 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s6 | 7/12 = 58% [95% CI 32-81%] | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 8/12 = 67% [95% CI 39-86%] | 11/12 = 92% [95% CI 65-99%] | 0 | 0 / 0 / 4 | 1 | 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s7 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 0 | 0 / 0 / 0 | 0 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 1 | 1 / 0 / 3 | 1 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 19/19 = 100% [95% CI 83-100%] | 1 | 1 / 0 / 2 | 1 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 3 / 0 / 10 | 2 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s3 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 19/19 = 100% [95% CI 83-100%] | 2 | 2 / 0 / 0 | 1 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s4 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 19/19 = 100% [95% CI 83-100%] | 2 | 2 / 0 / 2 | 1 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s5 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 / 0 / 7 | 1 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s6 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 6/19 = 32% [95% CI 15-54%] | 19/19 = 100% [95% CI 83-100%] | 6 | 6 / 0 / 1 | 2 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s7 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 / 0 / 7 | 1 | 0 |

Spend (own ledger, tokens x price): before {'cerebras': 0.444548}, now {'cerebras': 0.444548}.

Pooled samples share the same mutants, so pooled intervals are too narrow; a single sample is not a result.
- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b pooled held-out over 6 samples: route A 37/72 = 51% [95% CI 40-63%]; route D 48/72 = 67% [95% CI 55-76%]; route D + split 48/72 = 67% [95% CI 55-76%]
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b pooled held-out over 8 samples: route A 172/200 = 86% [95% CI 81-90%]; route D 200/200 = 100% [95% CI 98-100%]; route D + split 200/200 = 100% [95% CI 98-100%]
