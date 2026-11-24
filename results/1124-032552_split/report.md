# Term splitting: APB-E2 + split

Source `results/1124-000551_campaign` (grammar v5). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 18/43 = 42% [95% CI 28-57%] | 18/43 = 42% [95% CI 28-57%] | 28/43 = 65% [95% CI 50-78%] | 28/43 = 65% [95% CI 50-78%] | 10 | 0 | 0 / 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 14 | 0 | 0 / 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 23/43 = 53% [95% CI 39-67%] | 23/43 = 53% [95% CI 39-67%] | 13 | 0 | 0 / 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s3 | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 3 | 0 | 0 / 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s4 | 14/43 = 33% [95% CI 20-47%] | 14/43 = 33% [95% CI 20-47%] | 17/43 = 40% [95% CI 26-54%] | 17/43 = 40% [95% CI 26-54%] | 1 | 0 | 0 / 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s6 | 30/43 = 70% [95% CI 55-81%] | 30/43 = 70% [95% CI 55-81%] | 30/43 = 70% [95% CI 55-81%] | 30/43 = 70% [95% CI 55-81%] | 3 | 0 | 0 / 0 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s7 | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] | 5 | 0 | 0 / 0 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- apb_timer pooled held-out: route A 148/301 = 49% [95% CI 44-55%]; + split 148/301 = 49% [95% CI 44-55%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b s0: CNI_001_L34: K/K
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b s1: CNI_001_L34: K/K
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b s2: CNI_001_L34: K/K
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b s3: CNI_001_L34: K/K
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b s4: CNI_001_L34: K/K
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b s6: CNI_001_L34: K/K
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b s7: CNI_001_L34: K/K
