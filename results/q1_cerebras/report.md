# Repair campaign: cerebras:gpt-oss-120b

Repair prompt r2; reply budget 20000 tokens; up to 3 attempts per case; one run per case, so n is the number of case-runs. Intervals are Wilson 95%.

**Reading the solved rates.** A reply cut off by the reply budget (TRUNCATED) is infrastructure, not a model failure, but it is not random: it hits the cases where the model reasons most, so excluding those case-runs flatters the rate. A cut-off case-run's outcome is unknown, so each group has two rates: the **upper bound** (cut-off excluded) and the **lower bound** (every cut-off counted as a failure). The true rate lies between them. Provider errors and tool errors are excluded from both.

## Per judge and design

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / fifo | 12 | 0 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| full / rr_arbiter | 12 | 0 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| full / uart_tx | 13 | 0 | 0 | 13 | 10/13 = 77% [95% CI 50-92%] | 10/13 = 77% [95% CI 50-92%] | 3 | 10 | 0 | 0/10 = 0% [95% CI 0-28%] | 0 |
| **full / all designs** | 37 | 0 | 0 | 37 | 34/37 = 92% [95% CI 79-97%] | 34/37 = 92% [95% CI 79-97%] | 3 | 34 | 0 | 0/34 = 0% [95% CI 0-10%] | 0 |
| weak_ablation / fifo | 9 | 0 | 0 | 9 | 9/9 = 100% [95% CI 70-100%] | 9/9 = 100% [95% CI 70-100%] | 0 | 9 | 0 | 0/9 = 0% [95% CI 0-30%] | 0 |
| weak_ablation / rr_arbiter | 2 | 0 | 0 | 2 | 2/2 = 100% [95% CI 34-100%] | 2/2 = 100% [95% CI 34-100%] | 0 | 2 | 0 | 0/2 = 0% [95% CI 0-66%] | 0 |
| weak_ablation / uart_tx | 9 | 0 | 0 | 9 | 8/9 = 89% [95% CI 56-98%] | 8/9 = 89% [95% CI 56-98%] | 0 | 9 | 1 | 1/9 = 11% [95% CI 2-44%] | 0 |
| **weak_ablation / all designs** | 20 | 0 | 0 | 20 | 19/20 = 95% [95% CI 76-99%] | 19/20 = 95% [95% CI 76-99%] | 0 | 20 | 1 | 1/20 = 5% [95% CI 1-24%] | 0 |

The weak-judge rate pooled across designs is the one to quote; the arbiter's weak-judge n is small (2 cases the weak judge can see) and is never quoted on its own.

## Split by kind and size

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / realistic | 19 | 0 | 0 | 19 | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 19 | 0 | 0/19 = 0% [95% CI 0-17%] | 0 |
| full / mutant | 18 | 0 | 0 | 18 | 15/18 = 83% [95% CI 61-94%] | 15/18 = 83% [95% CI 61-94%] | 3 | 15 | 0 | 0/15 = 0% [95% CI 0-20%] | 0 |
| full / single-line | 31 | 0 | 0 | 31 | 28/31 = 90% [95% CI 75-97%] | 28/31 = 90% [95% CI 75-97%] | 3 | 28 | 0 | 0/28 = 0% [95% CI 0-12%] | 0 |
| full / multi-line | 6 | 0 | 0 | 6 | 6/6 = 100% [95% CI 61-100%] | 6/6 = 100% [95% CI 61-100%] | 0 | 6 | 0 | 0/6 = 0% [95% CI 0-39%] | 0 |
| weak_ablation / realistic | 8 | 0 | 0 | 8 | 8/8 = 100% [95% CI 68-100%] | 8/8 = 100% [95% CI 68-100%] | 0 | 8 | 0 | 0/8 = 0% [95% CI 0-32%] | 0 |
| weak_ablation / mutant | 12 | 0 | 0 | 12 | 11/12 = 92% [95% CI 65-99%] | 11/12 = 92% [95% CI 65-99%] | 0 | 12 | 1 | 1/12 = 8% [95% CI 1-35%] | 0 |
| weak_ablation / single-line | 19 | 0 | 0 | 19 | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 0 | 19 | 1 | 1/19 = 5% [95% CI 1-25%] | 0 |
| weak_ablation / multi-line | 1 | 0 | 0 | 1 | 1/1 = 100% [95% CI 21-100%] | 1/1 = 100% [95% CI 21-100%] | 0 | 1 | 0 | 0/1 = 0% [95% CI 0-79%] | 0 |

## Infrastructure and truncation

0 of 57 case-runs ended on infrastructure: none.
Successful model replies: 68; cut off by the reply budget: 0 (0%). Failed calls by code: none.
Hidden-reasoning tokens: cut-off replies []; finished replies median 869, max 8778.

## Case-runs that did not solve

| Judge | Design | Case | Kind | Size | Outcome | Attempts |
|---|---|---|---|---|---|---|
| full | uart_tx | ROR_003_L52 | mutant | single-line | VISIBLE_FAIL | VISIBLE_FAIL, VISIBLE_FAIL, VISIBLE_FAIL |
| full | uart_tx | ROR_004_L54 | mutant | single-line | VISIBLE_FAIL | VISIBLE_FAIL, VISIBLE_FAIL, VISIBLE_FAIL |
| full | uart_tx | SAH_002_L35 | mutant | single-line | VISIBLE_FAIL | VISIBLE_FAIL, VISIBLE_FAIL, VISIBLE_FAIL |
| weak_ablation | uart_tx | ROR_003_L52 | mutant | single-line | PLAUSIBLE_INCORRECT | VISIBLE_FAIL, VISIBLE_FAIL, PLAUSIBLE_INCORRECT |
