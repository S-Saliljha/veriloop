# Term splitting: 1115-091512_rescore + split

Source `results/1115-091512_rescore` (grammar v4). Offline: the model's answers are unchanged; only the asserts that FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. Kill-mode PDR limit 600 s. Scores are on the sealed HELD-OUT mutants (dev next to them).

| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |
|---|---|---|---|---|---|---|---|---|---|
| rr_arbiter | groq:openai/gpt-oss-120b | s0 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 4 | 0 | 0 / 0 |
| rr_arbiter | groq:openai/gpt-oss-120b | s1 | 3/12 = 25% [95% CI 9-53%] | 3/12 = 25% [95% CI 9-53%] | 5/12 = 42% [95% CI 19-68%] | 5/12 = 42% [95% CI 19-68%] | 10 | 0 | 0 / 0 |
| rr_arbiter | groq:openai/gpt-oss-120b | s2 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 4 | 0 | 0 / 0 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | s0 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 4 | 0 | 0 / 0 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | s1 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 4 | 0 | 0 / 0 |
| rr_arbiter | nvidia:google/gemma-4-31b-it | s2 | 7/12 = 58% [95% CI 32-81%] | 7/12 = 58% [95% CI 32-81%] | 8/12 = 67% [95% CI 39-86%] | 8/12 = 67% [95% CI 39-86%] | 9 | 0 | 0 / 0 |
| uart_tx | groq:openai/gpt-oss-120b | s1 | 21/25 = 84% [95% CI 65-94%] | 21/25 = 84% [95% CI 65-94%] | 16/19 = 84% [95% CI 62-94%] | 16/19 = 84% [95% CI 62-94%] | 9 | 0 | 16 / 0 |
| uart_tx | groq:openai/gpt-oss-120b | s2 | 21/25 = 84% [95% CI 65-94%] | 21/25 = 84% [95% CI 65-94%] | 16/19 = 84% [95% CI 62-94%] | 16/19 = 84% [95% CI 62-94%] | 10 | 0 | 18 / 0 |
| uart_tx | nvidia:google/gemma-4-31b-it | s0 | 7/25 = 28% [95% CI 14-48%] | 18/25 = 72% [95% CI 52-86%] | 5/19 = 26% [95% CI 12-49%] | 15/19 = 79% [95% CI 57-91%] | 12 | 11 | 77 / 42 |
| uart_tx | nvidia:google/gemma-4-31b-it | s1 | 21/25 = 84% [95% CI 65-94%] | 21/25 = 84% [95% CI 65-94%] | 16/19 = 84% [95% CI 62-94%] | 16/19 = 84% [95% CI 62-94%] | 10 | 9 | 51 / 18 |
| uart_tx | nvidia:google/gemma-4-31b-it | s2 | 21/25 = 84% [95% CI 65-94%] | 21/25 = 84% [95% CI 65-94%] | 16/19 = 84% [95% CI 62-94%] | 16/19 = 84% [95% CI 62-94%] | 10 | 10 | 192 / 38 |

Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.

- rr_arbiter pooled held-out: route A 42/72 = 58% [95% CI 47-69%]; + split 42/72 = 58% [95% CI 47-69%]
- uart_tx pooled held-out: route A 91/125 = 73% [95% CI 64-80%]; + split 102/125 = 82% [95% CI 74-87%]

### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)

- rr_arbiter groq:openai/gpt-oss-120b s0: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter groq:openai/gpt-oss-120b s1: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter groq:openai/gpt-oss-120b s2: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:google/gemma-4-31b-it s0: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:google/gemma-4-31b-it s1: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- rr_arbiter nvidia:google/gemma-4-31b-it s2: AOR_004_L34: -/-; CRP_008_L34: -/-; CRP_009_L34: -/-
- uart_tx groq:openai/gpt-oss-120b s1: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
- uart_tx groq:openai/gpt-oss-120b s2: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
- uart_tx nvidia:google/gemma-4-31b-it s0: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
- uart_tx nvidia:google/gemma-4-31b-it s1: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
- uart_tx nvidia:google/gemma-4-31b-it s2: SAH_005_L46: -/-; CRP_010_L46: -/-; AOR_003_L59: -/-; CRP_017_L59: -/-
