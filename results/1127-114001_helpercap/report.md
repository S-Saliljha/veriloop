# Helper-cap sensitivity (cap 8; the grammar used has cap 4): SENSITIVITY, not the headline

Sources: `results/1123-213337_campaign`, `results/1124-000551_campaign`. Offline: the model's answers are unchanged. Only the helpers the gate dropped for the cap and the properties dropped only because they read one were re-gated with a cap of 8, golden-checked on the reference (sealed assumptions, same limits) and the proven, non-vacuous ones added to route A. Kill-mode PDR limit 600 s; held-out mutants.

| Design | Model | Sample | First-try gate rejections | Dropped after fixes | Drop reasons | Over-cap helpers / props reading them | Re-gated OK / still rejected | Recovered: kept / failed / vacuous / bounded / errors | Route A held-out | With cap 8 held-out |
|---|---|---|---|---|---|---|---|---|---|---|
| apb_timer | cerebras:gpt-oss-120b | s0 | 13 | 0 | - | 0 / 0 | - | - | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] |
| apb_timer | cerebras:gpt-oss-120b | s1 | 15 | 2 | helper cap (the helper itself) 2 | 2 / 0 | 0 / 2 / 0 | 0 (0 asserts) / 0 / 0 / 0 / 0 | 10/43 = 23% [95% CI 13-38%] | 10/43 = 23% [95% CI 13-38%] |
| apb_timer | cerebras:gpt-oss-120b | s2 | 24 | 0 | - | 0 / 0 | - | - | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] |
| apb_timer | cerebras:gpt-oss-120b | s3 | 10 | 7 | $past of an expression 7 | 0 / 0 | - | - | 10/43 = 23% [95% CI 13-38%] | 10/43 = 23% [95% CI 13-38%] |
| apb_timer | cerebras:gpt-oss-120b | s4 | 0 | 0 | - | 0 / 0 | - | - | 11/43 = 26% [95% CI 15-40%] | 11/43 = 26% [95% CI 15-40%] |
| apb_timer | cerebras:gpt-oss-120b | s5 | 12 | 14 | helper cap (the helper itself) 4; reads an over-cap helper 10 | 4 / 10 | 10 / 1 / 0 | 3 (0 asserts) / 7 / 0 / 0 / 0 | 3/43 = 7% [95% CI 2-19%] | 3/43 = 7% [95% CI 2-19%] |
| apb_timer | cerebras:gpt-oss-120b | s6 | 16 | 4 | internal or undeclared name 4 | 0 / 0 | - | - | 10/43 = 23% [95% CI 13-38%] | 10/43 = 23% [95% CI 13-38%] |
| apb_timer | cerebras:gpt-oss-120b | s7 | 13 | 0 | - | 0 / 0 | - | - | 13/43 = 30% [95% CI 19-45%] | 13/43 = 30% [95% CI 19-45%] |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 6 | 0 | - | 0 / 0 | - | - | 18/43 = 42% [95% CI 28-57%] | 18/43 = 42% [95% CI 28-57%] |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 2 | 0 | - | 0 / 0 | - | - | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 13 | 3 | helper cap (the helper itself) 2; other 1 | 2 / 0 | 0 / 0 / 0 | 0 (0 asserts) / 0 / 0 / 0 / 0 | 22/43 = 51% [95% CI 37-65%] | 22/43 = 51% [95% CI 37-65%] |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s3 | 11 | 0 | - | 0 / 0 | - | - | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s4 | 0 | 0 | - | 0 / 0 | - | - | 14/43 = 33% [95% CI 20-47%] | 14/43 = 33% [95% CI 20-47%] |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s6 | 8 | 6 | helper cap (the helper itself) 2; $past of an expression 2; reads an over-cap helper 2 | 2 / 2 | 2 / 0 / 0 | 2 (2 asserts) / 0 / 0 / 0 / 0 | 29/43 = 67% [95% CI 53-80%] | 29/43 = 67% [95% CI 53-80%] |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s7 | 18 | 16 | helper cap (the helper itself) 3; reads an over-cap helper 13 | 3 / 13 | 12 / 0 / 1 | 1 (0 asserts) / 9 / 2 / 0 / 0 | 21/43 = 49% [95% CI 35-63%] | 21/43 = 49% [95% CI 35-63%] |

Route A for a sample without recovered properties is its recorded campaign score (no re-run). Pooled intervals share the same mutants, so they are too narrow.

- apb_timer cerebras:gpt-oss-120b (8 of 8 samples): route A 79/344 = 23% [95% CI 19-28%]; with a helper cap of 8 (sensitivity; not the grammar used) 79/344 = 23% [95% CI 19-28%]; recovered properties re-gated OK 10, proven and kept 3
- apb_timer nvidia:nvidia/nemotron-3-ultra-550b-a55b (7 of 7 samples): route A 147/301 = 49% [95% CI 43-54%]; with a helper cap of 8 (sensitivity; not the grammar used) 147/301 = 49% [95% CI 43-54%]; recovered properties re-gated OK 14, proven and kept 3
