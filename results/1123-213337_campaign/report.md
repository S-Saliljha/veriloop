# LLM campaign

Models: cerebras:gpt-oss-120b  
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
| apb_timer | cerebras:gpt-oss-120b | 0 | 28 | 13 | 12 | 5 | 0 | 9 | 0 | 6 | 11/43 = 26% [95% CI 15-40%] | 43/43 = 100% [95% CI 92-100%] | 0 | R5, R6, R7, R8 |
| apb_timer | cerebras:gpt-oss-120b | 1 | 26 | 15 | 12 | 12 | 2 | 1 | 0 | 8 | 10/43 = 23% [95% CI 13-38%] | 43/43 = 100% [95% CI 92-100%] | 0 | R7, R8 |
| apb_timer | cerebras:gpt-oss-120b | 2 | 26 | 24 | 17 | 12 | 0 | 2 | 0 | 6 | 11/43 = 26% [95% CI 15-40%] | 43/43 = 100% [95% CI 92-100%] | 0 | R6, R7, R8 |
| apb_timer | cerebras:gpt-oss-120b | 3 | 31 | 10 | 0 | 7 | 7 | 4 | 0 | 5 | 10/43 = 23% [95% CI 13-38%] | 43/43 = 100% [95% CI 92-100%] | 0 | R5, R6, R7, R8 |
| apb_timer | cerebras:gpt-oss-120b | 4 | 23 | 0 | 0 | 5 | 0 | 2 | 0 | 8 | 11/43 = 26% [95% CI 15-40%] | 43/43 = 100% [95% CI 92-100%] | 0 | R6, R7, R8 |
| apb_timer | cerebras:gpt-oss-120b | 5 | 26 | 12 | 0 | 8 | 14 | 0 | 0 | 3 | 3/43 = 7% [95% CI 2-19%] | 43/43 = 100% [95% CI 92-100%] | 0 | R3, R5, R6, R7, R8 |
| apb_timer | cerebras:gpt-oss-120b | 6 | 29 | 16 | 14 | 13 | 4 | 0 | 0 | 9 | 10/43 = 23% [95% CI 13-38%] | 43/43 = 100% [95% CI 92-100%] | 0 | R6, R7, R8 |
| apb_timer | cerebras:gpt-oss-120b | 7 | 31 | 13 | 11 | 14 | 0 | 0 | 0 | 9 | 13/43 = 30% [95% CI 19-45%] | 43/43 = 100% [95% CI 92-100%] | 0 | R5, R6, R7, R8 |

### Pooled held-out kill rate per model

Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra samples follow as lower bounds, one row each.

| Design | Model | Pooled | Samples pooled | Excluded |
|---|---|---|---|---|
| apb_timer | cerebras:gpt-oss-120b | 79/344 = 23% [95% CI 19-28%] | 8 | - |

Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): apb_timer: 0

Mutant (kill) checks: apb_timer: 0 near limit, 0 PDR fall-backs

