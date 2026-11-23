# Term splitting: APB-E2 + split

Source `results/1123-213337_campaign` (grammar v5). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| apb_timer | cerebras:gpt-oss-120b | s0 | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 5 | 0 | 0 / 0 |
| apb_timer | cerebras:gpt-oss-120b | s1 | 10/43 = 23% [95% CI 13-38%] | 10/43 = 23% [95% CI 13-38%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 12 | 0 | 0 / 0 |
| apb_timer | cerebras:gpt-oss-120b | s2 | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 12 | 0 | 0 / 0 |
| apb_timer | cerebras:gpt-oss-120b | s3 | 10/43 = 23% [95% CI 13-38%] | 10/43 = 23% [95% CI 13-38%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 7 | 0 | 6 / 0 |
| apb_timer | cerebras:gpt-oss-120b | s4 | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 5 | 0 | 0 / 0 |
| apb_timer | cerebras:gpt-oss-120b | s5 | 3/43 = 7% [95% CI 2-19%] | 3/43 = 7% [95% CI 2-19%] | 3/43 = 7% [95% CI 2-19%] | 3/43 = 7% [95% CI 2-19%] | 8 | 0 | 6 / 0 |
| apb_timer | cerebras:gpt-oss-120b | s6 | 10/43 = 23% [95% CI 13-38%] | 10/43 = 23% [95% CI 13-38%] | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 13 | 0 | 0 / 0 |
| apb_timer | cerebras:gpt-oss-120b | s7 | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] | 14/43 = 33% [95% CI 20-47%] | 14/43 = 33% [95% CI 20-47%] | 14 | 0 | 0 / 0 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- apb_timer pooled held-out: route A 79/344 = 23% [95% CI 19-28%]; + split 79/344 = 23% [95% CI 19-28%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- apb_timer cerebras:gpt-oss-120b s0: CNI_001_L34: -/-
- apb_timer cerebras:gpt-oss-120b s1: CNI_001_L34: -/-
- apb_timer cerebras:gpt-oss-120b s2: CNI_001_L34: -/-
- apb_timer cerebras:gpt-oss-120b s3: CNI_001_L34: -/-
- apb_timer cerebras:gpt-oss-120b s4: CNI_001_L34: -/-
- apb_timer cerebras:gpt-oss-120b s5: CNI_001_L34: -/-
- apb_timer cerebras:gpt-oss-120b s6: CNI_001_L34: -/-
- apb_timer cerebras:gpt-oss-120b s7: CNI_001_L34: K/K
