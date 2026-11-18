# Term splitting: E0 (route A replay) (route A replay), fix round re-asked after the gate fix + split

Source `results/1117-134226_rescore` (grammar v4). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 4 | 0 | 0 / 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 0 | 0 | 0 / 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 0 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 | 0 / 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 25/25 = 100% [95% CI 87-100%] | 25/25 = 100% [95% CI 87-100%] | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 0 | 0 / 0 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- rr_arbiter pooled held-out: route A 27/36 = 75% [95% CI 59-86%]; + split 27/36 = 75% [95% CI 59-86%]
- uart_tx pooled held-out: route A 75/75 = 100% [95% CI 95-100%]; + split 75/75 = 100% [95% CI 95-100%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s0: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s1: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:nvidia/nemotron-3-ultra-550b-a55b s2: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s0: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s1: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
- uart_tx nvidia:nvidia/nemotron-3-ultra-550b-a55b s2: SAH_005_L46: K/K; CRP_010_L46: K/K; AOR_003_L59: K/K; CRP_017_L59: K/K
