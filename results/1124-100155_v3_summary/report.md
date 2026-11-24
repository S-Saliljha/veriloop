# V3 SVA summary (R3): route A, route A + split, route D, route D + split

Sources: route-D folders `1124-062326_routed_run`; split folders `1124-032552_split`. E2 and E2more samples are pooled under one numbering (same settings: grammar v5, spec_v2, whole mode, 20,000-token reply budget). Scores are on the sealed HELD-OUT mutants unless a section says dev. **Route A is the headline**; the other variants are reported next to it. Route D and the split use no reference information. Samples share the same mutants, so pooled and union intervals are **narrower than the real uncertainty**; a single sample is not a result. Infrastructure failures (a truncated reply) are not model failures: the sample is absent or the property stayed as it was.

## apb_timer (43 valid held-out mutants)

### nvidia:nvidia/nemotron-3-ultra-550b-a55b (n = 7 samples: s0, s1, s2, s3, s4, s6, s7)

| Variant | Per sample (killed of 43) | Mean per sample | Pooled (sum over samples) | **Union of k** |
|---|---|---|---|---|
| Route A | 18, 22, 22, 21, 14, 30, 21 | 49% | 148/301 = 49% [95% CI 44-55%] | 34/43 = 79% [95% CI 65-89%] |
| Route A + split | 18, 22, 22, 21, 14, 30, 21 | 49% | 148/301 = 49% [95% CI 44-55%] | 34/43 = 79% [95% CI 65-89%] |
| Route D | 18, 22, 22, 21, 20, 30, 21 | 51% | 154/301 = 51% [95% CI 46-57%] | 34/43 = 79% [95% CI 65-89%] |
| Route D + split | 18, 22, 22, 21, 20, 30, 21 | 51% | 154/301 = 51% [95% CI 46-57%] | 34/43 = 79% [95% CI 65-89%] |

Per sample, gate and golden check (route A, then route D): proposed; gate-rejected on the first try; dropped at the gate; golden-failed asserts; kept asserts; requirements with no kept assert.

| Sample | Proposed | Gate-rejected | Gate-dropped | Golden-failed A | Golden-failed D | Kept A | Kept D | Unchecked req. A | Unchecked req. D | Failed an example | Route-D infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s0 | 26 | 6 | 0 | 10 | 7 | 8 | 8 | R6, R8 | R6, R8 | 3 | 0 |
| s1 | 25 | 2 | 0 | 14 | 2 | 15 | 18 | R5, R6, R7 | R5, R6, R7 | 12 | 0 |
| s2 | 29 | 13 | 3 | 13 | 6 | 12 | 14 | R5, R6, R7 | R6, R7 | 8 | 0 |
| s3 | 22 | 11 | 0 | 3 | 1 | 14 | 14 | - | - | 2 | 0 |
| s4 | 21 | 0 | 0 | 1 | 1 | 14 | 24 | R6, R7, R8 | R7 | 1 | 0 |
| s6 | 23 | 8 | 6 | 3 | 1 | 11 | 11 | R6 | R6 | 2 | 1 |
| s7 | 36 | 18 | 16 | 5 | 5 | 16 | 17 | R5, R6, R7 | R6, R7 | 4 | 0 |

## Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34; apb_timer / counting and expiry captured: LOR_007_L26, CRP_005_L26, ROR_007_L59, SAH_003_L60, CRP_024_L60, LND_004_L70

| Design | Indicator | Model | Variant | Samples with indicator | Per sample |
|---|---|---|---|---|---|
| apb_timer | counting and expiry captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 6/7 = 86% [95% CI 49-97%] | yes, yes, yes, yes, no, yes, yes |
| apb_timer | counting and expiry captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples | 6/7 = 86% [95% CI 49-97%] | yes, yes, yes, yes, no, yes, yes |
| apb_timer | counting and expiry captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples_split | 6/7 = 86% [95% CI 49-97%] | yes, yes, yes, yes, no, yes, yes |

## Spend (Cerebras ledger, tokens x price; NVIDIA is free) and infrastructure

- `1124-062326_routed_run`: before {'cerebras': 0.833479}, after {'cerebras': 0.833479}
