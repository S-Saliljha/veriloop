# Term splitting: E2more + split

Source `results/1119-120251_campaign` (grammar v5). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | s0 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 5 | 0 | 0 / 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s1 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 4 | 0 | 0 / 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s2 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 6 | 0 | 0 / 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s3 | 3/12 = 25% [95% CI 9-53%] | 3/12 = 25% [95% CI 9-53%] | 5/12 = 42% [95% CI 19-68%] | 5/12 = 42% [95% CI 19-68%] | 7 | 0 | 0 / 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s4 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 5 | 0 | 0 / 0 |
| uart_tx | cerebras:gpt-oss-120b | s0 | 22/25 = 88% [95% CI 70-96%] | 22/25 = 88% [95% CI 70-96%] | 17/19 = 89% [95% CI 69-97%] | 17/19 = 89% [95% CI 69-97%] | 12 | 0 | 0 / 0 |
| uart_tx | cerebras:gpt-oss-120b | s1 | 6/25 = 24% [95% CI 11-43%] | 6/25 = 24% [95% CI 11-43%] | 2/19 = 11% [95% CI 3-31%] | 2/19 = 11% [95% CI 3-31%] | 1 | 0 | 0 / 0 |
| uart_tx | cerebras:gpt-oss-120b | s2 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 2 | 0 | 0 / 0 |
| uart_tx | cerebras:gpt-oss-120b | s3 | 22/25 = 88% [95% CI 70-96%] | 22/25 = 88% [95% CI 70-96%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 2 | 1 | 38 / 37 |
| uart_tx | cerebras:gpt-oss-120b | s4 | 19/25 = 76% [95% CI 57-89%] | 19/25 = 76% [95% CI 57-89%] | 16/19 = 84% [95% CI 62-94%] | 16/19 = 84% [95% CI 62-94%] | 3 | 0 | 0 / 0 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- rr_arbiter pooled held-out: route A 35/60 = 58% [95% CI 46-70%]; + split 35/60 = 58% [95% CI 46-70%]
- uart_tx pooled held-out: route A 94/125 = 75% [95% CI 67-82%]; + split 94/125 = 75% [95% CI 67-82%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- rr_arbiter cerebras:gpt-oss-120b s0: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter cerebras:gpt-oss-120b s1: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter cerebras:gpt-oss-120b s2: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter cerebras:gpt-oss-120b s3: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter cerebras:gpt-oss-120b s4: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- uart_tx cerebras:gpt-oss-120b s0: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx cerebras:gpt-oss-120b s1: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
- uart_tx cerebras:gpt-oss-120b s2: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx cerebras:gpt-oss-120b s3: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx cerebras:gpt-oss-120b s4: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
