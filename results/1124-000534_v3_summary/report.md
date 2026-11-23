# V3 SVA summary (R3): route A, route A + split, route D, route D + split

Sources: route-D folders `1123-230147_routed_run`; split folders `1123-222603_split`. E2 and E2more samples are pooled under one numbering (same settings: grammar v5, spec_v2, whole mode, 20,000-token reply budget). Scores are on the sealed HELD-OUT mutants unless a section says dev. **Route A is the headline**; the other variants are reported next to it. Route D and the split use no reference information. Samples share the same mutants, so pooled and union intervals are **narrower than the real uncertainty**; a single sample is not a result. Infrastructure failures (a truncated reply) are not model failures: the sample is absent or the property stayed as it was.

## apb_timer (43 valid held-out mutants)

### cerebras:gpt-oss-120b (n = 8 samples: s0, s1, s2, s3, s4, s5, s6, s7)

| Variant | Per sample (killed of 43) | Mean per sample | Pooled (sum over samples) | **Union of k** |
|---|---|---|---|---|
| Route A | 11, 10, 11, 10, 11, 3, 10, 13 | 23% | 79/344 = 23% [95% CI 19-28%] | 14/43 = 33% [95% CI 20-47%] |
| Route A + split | 11, 10, 11, 10, 11, 3, 10, 13 | 23% | 79/344 = 23% [95% CI 19-28%] | 14/43 = 33% [95% CI 20-47%] |
| Route D | 11, 19, 11, 13, 11, 11, 13, 13 | 30% | 102/344 = 30% [95% CI 25-35%] | 24/43 = 56% [95% CI 41-70%] |
| Route D + split | 11, 19, 11, 13, 11, 11, 13, 13 | 30% | 102/344 = 30% [95% CI 25-35%] | 24/43 = 56% [95% CI 41-70%] |

Per sample, gate and golden check (route A, then route D): proposed; gate-rejected on the first try; dropped at the gate; golden-failed asserts; kept asserts; requirements with no kept assert.

| Sample | Proposed | Gate-rejected | Gate-dropped | Golden-failed A | Golden-failed D | Kept A | Kept D | Unchecked req. A | Unchecked req. D | Failed an example | Route-D infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s0 | 28 | 13 | 0 | 5 | 0 | 6 | 6 | R5, R6, R7, R8 | R5, R6, R7, R8 | 5 | 0 |
| s1 | 26 | 15 | 2 | 12 | 3 | 8 | 11 | R7, R8 | R7 | 10 | 0 |
| s2 | 26 | 24 | 0 | 12 | 7 | 6 | 6 | R6, R7, R8 | R6, R7, R8 | 7 | 0 |
| s3 | 31 | 10 | 7 | 7 | 6 | 5 | 6 | R5, R6, R7, R8 | R5, R6, R7 | 6 | 0 |
| s4 | 23 | 0 | 0 | 5 | 4 | 8 | 10 | R6, R7, R8 | R6, R7, R8 | 4 | 0 |
| s5 | 26 | 12 | 14 | 8 | 5 | 3 | 5 | R3, R5, R6, R7, R8 | R5, R6, R7, R8 | 5 | 0 |
| s6 | 29 | 16 | 4 | 13 | 6 | 9 | 16 | R6, R7, R8 | R6, R7 | 11 | 0 |
| s7 | 31 | 13 | 0 | 14 | 2 | 9 | 13 | R5, R6, R7, R8 | R6, R7, R8 | 12 | 0 |

## Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34; apb_timer / counting and expiry captured: LOR_007_L26, CRP_005_L26, ROR_007_L59, SAH_003_L60, CRP_024_L60, LND_004_L70

| Design | Indicator | Model | Variant | Samples with indicator | Per sample |
|---|---|---|---|---|---|
| apb_timer | counting and expiry captured | cerebras:gpt-oss-120b | route A | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| apb_timer | counting and expiry captured | cerebras:gpt-oss-120b | examples | 1/8 = 12% [95% CI 2-47%] | no, yes, no, no, no, no, no, no |
| apb_timer | counting and expiry captured | cerebras:gpt-oss-120b | examples_split | 1/8 = 12% [95% CI 2-47%] | no, yes, no, no, no, no, no, no |

## Spend (Cerebras ledger, tokens x price; NVIDIA is free) and infrastructure

- `1123-230147_routed_run`: before {'cerebras': 0.701976}, after {'cerebras': 0.833479}
