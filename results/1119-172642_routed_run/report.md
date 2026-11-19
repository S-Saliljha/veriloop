# Route D: feedback from the spec's worked examples

Sources: `results/1118-101140_campaign`, `results/1119-120251_campaign` (arms E2, E2more); grammar v5, spec `spec_v2.md`; 2 rounds, up to 5 properties per request, reply budget 20000.  
**Leak-free**: a request holds the spec, the model's own properties and rows of the spec's own example tables; no counterexample, golden result, mutant or RTL. Reported separately from route A (which stays the headline). Scores are on the sealed HELD-OUT mutants; dev next to them.

| Design | Model | Sample | Route A held-out | Route D held-out | Route D + split held-out | Route A dev | Route D dev | Failed an example | Replaced / dropped / added | Requests | Infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | s0 | 3/12 = 25% [95% CI 9-53%] | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 3/12 = 25% [95% CI 9-53%] | 8/12 = 67% [95% CI 39-86%] | 3 | 2 / 1 / 0 | 1 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s1 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 0 | 0 / 0 / 0 | 0 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s2 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 4 | 8 / 0 / 0 | 2 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s3 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 0 | 0 / 0 / 0 | 0 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s4 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 0 | 0 / 0 / 0 | 0 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s5 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 2 | 2 / 1 / 0 | 2 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s6 | 3/12 = 25% [95% CI 9-53%] | 3/12 = 25% [95% CI 9-53%] | 3/12 = 25% [95% CI 9-53%] | 5/12 = 42% [95% CI 19-68%] | 5/12 = 42% [95% CI 19-68%] | 0 | 0 / 0 / 0 | 0 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s7 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 1 | 2 / 0 / 0 | 2 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s0 | 19/25 = 76% [95% CI 57-89%] | 19/25 = 76% [95% CI 57-89%] | 19/25 = 76% [95% CI 57-89%] | 16/19 = 84% [95% CI 62-94%] | 16/19 = 84% [95% CI 62-94%] | 2 | 2 / 0 / 0 | 2 | 1 |
| uart_tx | cerebras:gpt-oss-120b | s1 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 19/19 = 100% [95% CI 83-100%] | 1 | 1 / 0 / 2 | 1 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s2 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 1 | 2 / 0 / 1 | 2 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s3 | 22/25 = 88% [95% CI 70-96%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 17/19 = 89% [95% CI 69-97%] | 18/19 = 95% [95% CI 75-99%] | 7 | 7 / 0 / 2 | 2 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s4 | 6/25 = 24% [95% CI 11-43%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 2/19 = 11% [95% CI 3-31%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 / 0 / 13 | 1 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s5 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 1 | 2 / 0 / 0 | 2 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s6 | 22/25 = 88% [95% CI 70-96%] | 22/25 = 88% [95% CI 70-96%] | 22/25 = 88% [95% CI 70-96%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 0 | 0 / 0 / 1 | 1 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s7 | 19/25 = 76% [95% CI 57-89%] | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 16/19 = 84% [95% CI 62-94%] | 18/19 = 95% [95% CI 75-99%] | 3 | 3 / 0 / 1 | 1 | 0 |

Spend (own ledger, tokens x price): before {'cerebras': 0.375575}, now {'cerebras': 0.444548}.

Pooled samples share the same mutants, so pooled intervals are too narrow; a single sample is not a result.
- rr_arbiter cerebras:gpt-oss-120b pooled held-out over 8 samples: route A 54/96 = 56% [95% CI 46-66%]; route D 58/96 = 60% [95% CI 50-70%]; route D + split 58/96 = 60% [95% CI 50-70%]
- uart_tx cerebras:gpt-oss-120b pooled held-out over 8 samples: route A 163/200 = 82% [95% CI 76-86%]; route D 191/200 = 96% [95% CI 92-98%]; route D + split 191/200 = 96% [95% CI 92-98%]
