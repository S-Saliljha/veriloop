# Term splitting: E2more + split

Source `results/1119-235635_campaign` (grammar v5). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 3/12 = 25% [95% CI 9-53%] | 3/12 = 25% [95% CI 9-53%] | 5/12 = 42% [95% CI 19-68%] | 5/12 = 42% [95% CI 19-68%] | 10 | 0 | 0 / 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s3 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 1 | 0 | 0 / 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s4 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 5 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 22/25 = 88% [95% CI 70-96%] | 22/25 = 88% [95% CI 70-96%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 3 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 22/25 = 88% [95% CI 70-96%] | 22/25 = 88% [95% CI 70-96%] | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 2 | 1 | 45 / 40 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s3 | 6/25 = 24% [95% CI 11-43%] | 22/25 = 88% [95% CI 70-96%] | 6/19 = 32% [95% CI 15-54%] | 18/19 = 95% [95% CI 75-99%] | 12 | 10 | 40 / 30 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s4 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 | 0 / 0 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- rr_arbiter pooled held-out: route A 17/36 = 47% [95% CI 32-63%]; + split 17/36 = 47% [95% CI 32-63%]
- uart_tx pooled held-out: route A 100/125 = 80% [95% CI 72-86%]; + split 116/125 = 93% [95% CI 87-96%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s1: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s3: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s4: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s0: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s1: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s2: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s3: SAH_005_L46: -/K (a_r5_data0__t0, a_r5_data0__t1); CRP_010_L46: -/K (a_r5_data0__t0, a_r5_data0__t1); AOR_003_L59: -/K (a_r5_data1__t0); CRP_017_L59: -/K (a_r5_data1__t0)
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s4: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
