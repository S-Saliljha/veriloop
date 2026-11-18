# Term splitting: E0c + split

Source `results/1117-143737_campaign` (grammar v4). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | s0 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 8 | 0 | 0 / 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s1 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 4 | 0 | 0 / 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s2 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 8 | 0 | 0 / 0 |
| uart_tx | cerebras:gpt-oss-120b | s0 | 6/25 = 24% [95% CI 11-43%] | 6/25 = 24% [95% CI 11-43%] | 2/19 = 11% [95% CI 3-31%] | 2/19 = 11% [95% CI 3-31%] | 3 | 2 | 12 / 2 |
| uart_tx | cerebras:gpt-oss-120b | s1 | 21/25 = 84% [95% CI 65-94%] | 21/25 = 84% [95% CI 65-94%] | 15/19 = 79% [95% CI 57-91%] | 16/19 = 84% [95% CI 62-94%] | 11 | 1 | 40 / 2 |
| uart_tx | cerebras:gpt-oss-120b | s2 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 2 | 0 | 0 / 0 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- rr_arbiter pooled held-out: route A 23/36 = 64% [95% CI 48-78%]; + split 23/36 = 64% [95% CI 48-78%]
- uart_tx pooled held-out: route A 52/75 = 69% [95% CI 58-79%]; + split 52/75 = 69% [95% CI 58-79%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- rr_arbiter cerebras:gpt-oss-120b s0: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter cerebras:gpt-oss-120b s1: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter cerebras:gpt-oss-120b s2: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- uart_tx cerebras:gpt-oss-120b s0: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
- uart_tx cerebras:gpt-oss-120b s1: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
- uart_tx cerebras:gpt-oss-120b s2: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
