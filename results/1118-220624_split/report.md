# Term splitting: E2 + split

Source `results/1117-215857_campaign` (grammar v5). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 7 | 0 | 0 / 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 5 | 0 | 0 / 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 2/12 = 17% [95% CI 5-45%] | 2/12 = 17% [95% CI 5-45%] | 4/12 = 33% [95% CI 14-61%] | 4/12 = 33% [95% CI 14-61%] | 4 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 1 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 22/25 = 88% [95% CI 70-96%] | 22/25 = 88% [95% CI 70-96%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 1 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 | 0 / 0 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- rr_arbiter pooled held-out: route A 20/36 = 56% [95% CI 40-70%]; + split 20/36 = 56% [95% CI 40-70%]
- uart_tx pooled held-out: route A 72/75 = 96% [95% CI 89-99%]; + split 72/75 = 96% [95% CI 89-99%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s0: AOR_004_L34: K/K; CRP_008_L34: K/K; CRP_009_L34: K/K
- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s1: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s2: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s0: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s1: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s2: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
