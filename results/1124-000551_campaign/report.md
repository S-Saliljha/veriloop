# LLM campaign

Models: nvidia:nvidia/nemotron-3-ultra-550b-a55b  
Arm: **APB-E2**; grammar v5, prompt v5, spec file spec_v2.md, mode whole, reply budget 20000 tokens.  
Samples per model per design: 8  
All LLM-property scores are on the sealed held-out mutants.
Kill-mode PDR limit: 600 s per check.

## 1. Generated assertions

'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties the model answered for and the judge still rejects (still failing). 'Dropped': properties with no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the model left the correction out or broke its syntax). 'Infra / set aside' is never counted against the model: provider or formal-tool errors, and properties proven only to a bound.

| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| apb_timer | *hand-written reference* | - | - | - | - | - | - | - | - | - | 41/43 = 95% [95% CI 85-99%] | - | - | - |
| apb_timer | *testbench only* | - | - | - | - | - | - | - | - | - | 43/43 = 100% [95% CI 92-100%] | - | - | - |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 0 | 26 | 6 | 6 | 10 | 0 | 1 | 0 | 8 | 18/43 = 42% [95% CI 28-57%] | 43/43 = 100% [95% CI 92-100%] | 0 | R6, R8 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 1 | 25 | 2 | 30 | 14 | 0 | 8 | 0 | 15 | 22/43 = 51% [95% CI 37-65%] | 43/43 = 100% [95% CI 92-100%] | 0 | R5, R6, R7 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 2 | 29 | 13 | 16 | 13 | 3 | 5 | 0 | 12 | 22/43 = 51% [95% CI 37-65%] | 43/43 = 100% [95% CI 92-100%] | 0 | R5, R6, R7 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 3 | 22 | 11 | 11 | 3 | 0 | 0 | 0 | 14 | 21/43 = 49% [95% CI 35-63%] | 43/43 = 100% [95% CI 92-100%] | 0 | none |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 4 | 21 | 0 | 0 | 1 | 0 | 1 | 0 | 14 | 14/43 = 33% [95% CI 20-47%] | 43/43 = 100% [95% CI 92-100%] | 0 | R6, R7, R8 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 5 | 0 | - | - | - | - | - | - | 0 | TRUNCATED: TRUNCATED: the reply was cut off by the 20000-token reply bu | - | - | - |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 6 | 23 | 8 | 4 | 3 | 6 | 4 | 0 | 11 | 29/43 = 67% [95% CI 53-80%] | 43/43 = 100% [95% CI 92-100%] | 0 | R6 |
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 7 | 36 | 18 | 19 | 5 | 16 | 9 | 0 | 16 | 21/43 = 49% [95% CI 35-63%] | 43/43 = 100% [95% CI 92-100%] | 0 | R5, R6, R7 |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| apb_timer | nvidia:nvidia/nemotron-3-ultra-550b-a55b | 147/301 = 49% [95% CI 43-54%] | 7 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): apb_timer: 1 (a_r7_autoreload_count)

Mutant (kill) checks: apb_timer: 9 near limit, 4 PDR fall-backs, survived after fall-back: AOR_001_L60, CRP_031_L71, SAC_005_L36, SAC_006_L37

## Infrastructure errors (not counted against any model)

- apb_timer / nvidia:nvidia/nemotron-3-ultra-550b-a55b / 5: TRUNCATED: TRUNCATED: the reply was cut off by the 20000-token reply budget (20000 completion tokens, 18809 of them hidden reasoning)

