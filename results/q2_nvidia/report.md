# Repair campaign: nvidia:nvidia/nemotron-3-ultra-550b-a55b

Repair prompt r2; reply budget 20000 tokens; up to 3 attempts per case; one run per case, so n is the number of case-runs. Intervals are Wilson 95%.

**Reading the solved rates.** A reply cut off by the reply budget (TRUNCATED) is infrastructure, not a model failure, but it is not random: it hits the cases where the model reasons most, so excluding those case-runs flatters the rate. A cut-off case-run's outcome is unknown, so each group has two rates: the **upper bound** (cut-off excluded) and the **lower bound** (every cut-off counted as a failure). The true rate lies between them. Provider errors and tool errors are excluded from both.

## Per judge and design

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / apb_timer | 14 | 0 | 3 | 11 | 11/11 = 100% [95% CI 74-100%] | 11/14 = 79% [95% CI 52-92%] | 0 | 11 | 0 | 0/11 = 0% [95% CI 0-26%] | 0 |
| **full / all designs** | 14 | 0 | 3 | 11 | 11/11 = 100% [95% CI 74-100%] | 11/14 = 79% [95% CI 52-92%] | 0 | 11 | 0 | 0/11 = 0% [95% CI 0-26%] | 0 |
| weak_ablation / apb_timer | 10 | 0 | 0 | 10 | 10/10 = 100% [95% CI 72-100%] | 10/10 = 100% [95% CI 72-100%] | 0 | 10 | 0 | 0/10 = 0% [95% CI 0-28%] | 0 |
| **weak_ablation / all designs** | 10 | 0 | 0 | 10 | 10/10 = 100% [95% CI 72-100%] | 10/10 = 100% [95% CI 72-100%] | 0 | 10 | 0 | 0/10 = 0% [95% CI 0-28%] | 0 |

The weak-judge rate pooled across designs is the one to quote; the arbiter's weak-judge n is small (2 cases the weak judge can see) and is never quoted on its own.

## Split by kind and size

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / realistic | 8 | 0 | 3 | 5 | 5/5 = 100% [95% CI 57-100%] | 5/8 = 62% [95% CI 31-86%] | 0 | 5 | 0 | 0/5 = 0% [95% CI 0-43%] | 0 |
| full / mutant | 6 | 0 | 0 | 6 | 6/6 = 100% [95% CI 61-100%] | 6/6 = 100% [95% CI 61-100%] | 0 | 6 | 0 | 0/6 = 0% [95% CI 0-39%] | 0 |
| full / single-line | 10 | 0 | 2 | 8 | 8/8 = 100% [95% CI 68-100%] | 8/10 = 80% [95% CI 49-94%] | 0 | 8 | 0 | 0/8 = 0% [95% CI 0-32%] | 0 |
| full / multi-line | 4 | 0 | 1 | 3 | 3/3 = 100% [95% CI 44-100%] | 3/4 = 75% [95% CI 30-95%] | 0 | 3 | 0 | 0/3 = 0% [95% CI 0-56%] | 0 |
| weak_ablation / realistic | 5 | 0 | 0 | 5 | 5/5 = 100% [95% CI 57-100%] | 5/5 = 100% [95% CI 57-100%] | 0 | 5 | 0 | 0/5 = 0% [95% CI 0-43%] | 0 |
| weak_ablation / mutant | 5 | 0 | 0 | 5 | 5/5 = 100% [95% CI 57-100%] | 5/5 = 100% [95% CI 57-100%] | 0 | 5 | 0 | 0/5 = 0% [95% CI 0-43%] | 0 |
| weak_ablation / single-line | 9 | 0 | 0 | 9 | 9/9 = 100% [95% CI 70-100%] | 9/9 = 100% [95% CI 70-100%] | 0 | 9 | 0 | 0/9 = 0% [95% CI 0-30%] | 0 |
| weak_ablation / multi-line | 1 | 0 | 0 | 1 | 1/1 = 100% [95% CI 21-100%] | 1/1 = 100% [95% CI 21-100%] | 0 | 1 | 0 | 0/1 = 0% [95% CI 0-79%] | 0 |

## Infrastructure and truncation

3 of 24 case-runs ended on infrastructure: apb_timer/RB_APB_4 [full] TRUNCATED, apb_timer/RB_APB_5 [full] TRUNCATED, apb_timer/RB_APB_8 [full] TRUNCATED.
Successful model replies: 25; cut off by the reply budget: 3 (12%). Failed calls by code: none.
Hidden-reasoning tokens: cut-off replies [19926, 20000, 20000]; finished replies median 5684, max 15529.

## Case-runs that did not solve

| Judge | Design | Case | Kind | Size | Outcome | Attempts |
|---|---|---|---|---|---|---|
| full | apb_timer | RB_APB_4 | realistic | single-line | TRUNCATED | TRUNCATED |
| full | apb_timer | RB_APB_5 | realistic | single-line | TRUNCATED | TRUNCATED |
| full | apb_timer | RB_APB_8 | realistic | multi-line | TRUNCATED | TRUNCATED |
