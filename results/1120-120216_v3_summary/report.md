# V3 SVA summary (R3): route A, route A + split, route D, route D + split

Sources: route-D folders `1119-172642_routed_run`, `1120-042241_routed_run`; split folders `1118-202111_split`, `1119-141522_split`, `1118-220624_split`, `1120-020745_split`. E2 and E2more samples are pooled under one numbering (same settings: grammar v5, spec_v2, whole mode, 20,000-token reply budget). Scores are on the sealed HELD-OUT mutants unless a section says dev. **Route A is the headline**; the other variants are reported next to it. Route D and the split use no reference information. Samples share the same mutants, so pooled and union intervals are **narrower than the real uncertainty**; a single sample is not a result. Infrastructure failures (a truncated reply) are not model failures: the sample is absent or the property stayed as it was.

## rr_arbiter (12 valid held-out mutants)

### cerebras:gpt-oss-120b (n = 8 samples: s0, s1, s2, s3, s4, s5, s6, s7)

| Variant | Per sample (killed of 12) | Mean per sample | Pooled (sum over samples) | **Union of k** |
|---|---|---|---|---|
| Route A | 3, 9, 7, 7, 9, 7, 3, 9 | 56% | 54/96 = 56% [95% CI 46-66%] | 9/12 = 75% [95% CI 47-91%] |
| Route A + split | 3, 9, 7, 7, 9, 7, 3, 9 | 56% | 54/96 = 56% [95% CI 46-66%] | 9/12 = 75% [95% CI 47-91%] |
| Route D | 7, 9, 7, 7, 9, 7, 3, 9 | 60% | 58/96 = 60% [95% CI 50-70%] | 9/12 = 75% [95% CI 47-91%] |
| Route D + split | 7, 9, 7, 7, 9, 7, 3, 9 | 60% | 58/96 = 60% [95% CI 50-70%] | 9/12 = 75% [95% CI 47-91%] |

Per sample, gate and golden check (route A, then route D): proposed; gate-rejected on the first try; dropped at the gate; golden-failed asserts; kept asserts; requirements with no kept assert.

| Sample | Proposed | Gate-rejected | Gate-dropped | Golden-failed A | Golden-failed D | Kept A | Kept D | Unchecked req. A | Unchecked req. D | Failed an example | Route-D infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s0 | 19 | 5 | 0 | 8 | 5 | 5 | 7 | R2, R4, R5, R6 | R5, R6 | 3 | 0 |
| s1 | 15 | 1 | 0 | 3 | 3 | 7 | 7 | R4, R5 | R4, R5 | 0 | 0 |
| s2 | 18 | 8 | 0 | 8 | 8 | 4 | 4 | R5, R6 | R5, R6 | 4 | 0 |
| s3 | 16 | 2 | 0 | 5 | 5 | 5 | 5 | R5, R6 | R5, R6 | 0 | 0 |
| s4 | 27 | 4 | 1 | 4 | 4 | 12 | 12 | R6 | R6 | 0 | 0 |
| s5 | 20 | 7 | 4 | 6 | 5 | 4 | 4 | R5, R6 | R5, R6 | 2 | 0 |
| s6 | 19 | 0 | 0 | 7 | 7 | 4 | 4 | R5, R6 | R5, R6 | 0 | 0 |
| s7 | 25 | 5 | 0 | 5 | 5 | 10 | 10 | R6 | R6 | 1 | 0 |

### nvidia:nvidia/nemotron-3-ultra-550b-a55b (n = 6 samples: s0, s1, s2, s4, s6, s7)

| Variant | Per sample (killed of 12) | Mean per sample | Pooled (sum over samples) | **Union of k** |
|---|---|---|---|---|
| Route A | 11, 7, 2, 3, 7, 7 | 51% | 37/72 = 51% [95% CI 40-63%] | 11/12 = 92% [95% CI 65-99%] |
| Route A + split | 11, 7, 2, 3, 7, 7 | 51% | 37/72 = 51% [95% CI 40-63%] | 11/12 = 92% [95% CI 65-99%] |
| Route D | 11, 7, 3, 11, 9, 7 | 67% | 48/72 = 67% [95% CI 55-76%] | 12/12 = 100% [95% CI 76-100%] |
| Route D + split | 11, 7, 3, 11, 9, 7 | 67% | 48/72 = 67% [95% CI 55-76%] | 12/12 = 100% [95% CI 76-100%] |

Per sample, gate and golden check (route A, then route D): proposed; gate-rejected on the first try; dropped at the gate; golden-failed asserts; kept asserts; requirements with no kept assert.

| Sample | Proposed | Gate-rejected | Gate-dropped | Golden-failed A | Golden-failed D | Kept A | Kept D | Unchecked req. A | Unchecked req. D | Failed an example | Route-D infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s0 | 21 | 6 | 0 | 7 | 7 | 9 | 9 | R6 | R6 | 1 | 0 |
| s1 | 16 | 5 | 0 | 5 | 4 | 5 | 5 | R5, R6 | R5, R6 | 1 | 0 |
| s2 | 11 | 2 | 1 | 4 | 6 | 2 | 3 | R3, R4, R5, R6 | R4, R5, R6 | 0 | 0 |
| s4 | 20 | 7 | 0 | 10 | 8 | 3 | 5 | R4, R5, R6 | R6 | 6 | 0 |
| s6 | 10 | 3 | 0 | 1 | 1 | 5 | 9 | R5, R6 | R5 | 0 | 0 |
| s7 | 16 | 1 | 0 | 5 | 5 | 4 | 4 | R5, R6 | R5, R6 | 0 | 0 |

## uart_tx (25 valid held-out mutants)

### cerebras:gpt-oss-120b (n = 8 samples: s0, s1, s2, s3, s4, s5, s6, s7)

| Variant | Per sample (killed of 25) | Mean per sample | Pooled (sum over samples) | **Union of k** |
|---|---|---|---|---|
| Route A | 19, 25, 25, 22, 6, 25, 22, 19 | 82% | 163/200 = 82% [95% CI 76-86%] | 25/25 = 100% [95% CI 87-100%] |
| Route A + split | 19, 25, 25, 22, 6, 25, 22, 19 | 82% | 163/200 = 82% [95% CI 76-86%] | 25/25 = 100% [95% CI 87-100%] |
| Route D | 19, 25, 25, 25, 25, 25, 22, 25 | 96% | 191/200 = 96% [95% CI 92-98%] | 25/25 = 100% [95% CI 87-100%] |
| Route D + split | 19, 25, 25, 25, 25, 25, 22, 25 | 96% | 191/200 = 96% [95% CI 92-98%] | 25/25 = 100% [95% CI 87-100%] |

Per sample, gate and golden check (route A, then route D): proposed; gate-rejected on the first try; dropped at the gate; golden-failed asserts; kept asserts; requirements with no kept assert.

| Sample | Proposed | Gate-rejected | Gate-dropped | Golden-failed A | Golden-failed D | Kept A | Kept D | Unchecked req. A | Unchecked req. D | Failed an example | Route-D infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s0 | 20 | 1 | 0 | 2 | 1 | 13 | 14 | R3, R4, R6 | R3, R6 | 2 | 1 |
| s1 | 23 | 2 | 2 | 2 | 1 | 17 | 20 | R4, R6 | R4 | 1 | 0 |
| s2 | 22 | 0 | 0 | 2 | 1 | 14 | 16 | R4, R6 | R4 | 1 | 0 |
| s3 | 90 | 0 | 0 | 12 | 6 | 74 | 82 | R4 | - | 7 | 0 |
| s4 | 10 | 2 | 2 | 1 | 1 | 3 | 16 | R3, R4, R5, R6 | R4 | 0 | 0 |
| s5 | 21 | 9 | 0 | 2 | 1 | 16 | 17 | R4 | R4 | 1 | 0 |
| s6 | 26 | 1 | 0 | 2 | 2 | 13 | 14 | R3, R4, R6 | R3, R4 | 0 | 0 |
| s7 | 24 | 1 | 0 | 3 | 0 | 15 | 19 | R6 | - | 3 | 0 |

### nvidia:nvidia/nemotron-3-ultra-550b-a55b (n = 8 samples: s0, s1, s2, s3, s4, s5, s6, s7)

| Variant | Per sample (killed of 25) | Mean per sample | Pooled (sum over samples) | **Union of k** |
|---|---|---|---|---|
| Route A | 25, 22, 25, 22, 22, 25, 6, 25 | 86% | 172/200 = 86% [95% CI 81-90%] | 25/25 = 100% [95% CI 87-100%] |
| Route A + split | 25, 22, 25, 22, 22, 25, 22, 25 | 94% | 188/200 = 94% [95% CI 90-97%] | 25/25 = 100% [95% CI 87-100%] |
| Route D | 25, 25, 25, 25, 25, 25, 25, 25 | 100% | 200/200 = 100% [95% CI 98-100%] | 25/25 = 100% [95% CI 87-100%] |
| Route D + split | 25, 25, 25, 25, 25, 25, 25, 25 | 100% | 200/200 = 100% [95% CI 98-100%] | 25/25 = 100% [95% CI 87-100%] |

Per sample, gate and golden check (route A, then route D): proposed; gate-rejected on the first try; dropped at the gate; golden-failed asserts; kept asserts; requirements with no kept assert.

| Sample | Proposed | Gate-rejected | Gate-dropped | Golden-failed A | Golden-failed D | Kept A | Kept D | Unchecked req. A | Unchecked req. D | Failed an example | Route-D infra |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s0 | 10 | 3 | 0 | 1 | 0 | 4 | 8 | R2, R4, R6 | - | 1 | 0 |
| s1 | 21 | 3 | 0 | 1 | 0 | 15 | 18 | R4, R6 | - | 1 | 0 |
| s2 | 18 | 0 | 0 | 0 | 2 | 15 | 23 | R4, R6 | R4 | 0 | 0 |
| s3 | 23 | 1 | 0 | 3 | 1 | 16 | 18 | R4 | R4 | 2 | 0 |
| s4 | 9 | 3 | 1 | 2 | 0 | 4 | 8 | R3, R4, R6 | - | 2 | 0 |
| s5 | 7 | 0 | 0 | 0 | 0 | 3 | 9 | R4, R6 | - | 0 | 0 |
| s6 | 19 | 1 | 0 | 12 | 6 | 3 | 10 | R3, R4, R5, R6 | R4 | 6 | 0 |
| s7 | 20 | 0 | 0 | 0 | 1 | 16 | 22 | R4, R6 | - | 0 | 0 |

## Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34

| Design | Indicator | Model | Variant | Samples with indicator | Per sample |
|---|---|---|---|---|---|
| rr_arbiter | reset priority captured | cerebras:gpt-oss-120b | route A | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| rr_arbiter | reset priority captured | cerebras:gpt-oss-120b | examples | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| rr_arbiter | reset priority captured | cerebras:gpt-oss-120b | examples_split | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| rr_arbiter | reset priority captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 1/6 = 17% [95% CI 3-56%] | yes, no, no, no, no, no |
| rr_arbiter | reset priority captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples | 2/6 = 33% [95% CI 10-70%] | yes, no, no, yes, no, no |
| rr_arbiter | reset priority captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples_split | 2/6 = 33% [95% CI 10-70%] | yes, no, no, yes, no, no |
| uart_tx | data path captured | cerebras:gpt-oss-120b | route A | 7/8 = 88% [95% CI 53-98%] | yes, yes, yes, yes, no, yes, yes, yes |
| uart_tx | data path captured | cerebras:gpt-oss-120b | examples | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |
| uart_tx | data path captured | cerebras:gpt-oss-120b | examples_split | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |
| uart_tx | data path captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 7/8 = 88% [95% CI 53-98%] | yes, yes, yes, yes, yes, yes, no, yes |
| uart_tx | data path captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |
| uart_tx | data path captured | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples_split | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |

## Spend (Cerebras ledger, tokens x price; NVIDIA is free) and infrastructure

- `1119-172642_routed_run`: before {'cerebras': 0.375575}, after {'cerebras': 0.444548}
- `1120-042241_routed_run`: before {'cerebras': 0.444548}, after {'cerebras': 0.444548}
