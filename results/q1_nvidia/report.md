# Repair campaign: nvidia:nvidia/nemotron-3-ultra-550b-a55b

Repair prompt r2; reply budget 20000 tokens; up to 3 attempts per case; one run per case, so n is the number of case-runs. Intervals are Wilson 95%.

**Reading the solved rates.** A reply cut off by the reply budget (TRUNCATED) is infrastructure, not a model failure, but it is not random: it hits the cases where the model reasons most, so excluding those case-runs flatters the rate. A cut-off case-run's outcome is unknown, so each group has two rates: the **upper bound** (cut-off excluded) and the **lower bound** (every cut-off counted as a failure). The true rate lies between them. Provider errors and tool errors are excluded from both.

## Per judge and design

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / fifo | 12 | 0 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| full / rr_arbiter | 12 | 0 | 0 | 12 | 10/12 = 83% [95% CI 55-95%] | 10/12 = 83% [95% CI 55-95%] | 2 | 10 | 0 | 0/10 = 0% [95% CI 0-28%] | 0 |
| full / uart_tx | 13 | 0 | 2 | 11 | 11/11 = 100% [95% CI 74-100%] | 11/13 = 85% [95% CI 58-96%] | 0 | 11 | 0 | 0/11 = 0% [95% CI 0-26%] | 0 |
| **full / all designs** | 37 | 0 | 2 | 35 | 33/35 = 94% [95% CI 81-98%] | 33/37 = 89% [95% CI 75-96%] | 2 | 33 | 0 | 0/33 = 0% [95% CI 0-10%] | 0 |
| weak_ablation / fifo | 9 | 0 | 0 | 9 | 9/9 = 100% [95% CI 70-100%] | 9/9 = 100% [95% CI 70-100%] | 0 | 9 | 0 | 0/9 = 0% [95% CI 0-30%] | 0 |
| weak_ablation / rr_arbiter | 2 | 0 | 0 | 2 | 2/2 = 100% [95% CI 34-100%] | 2/2 = 100% [95% CI 34-100%] | 0 | 2 | 0 | 0/2 = 0% [95% CI 0-66%] | 0 |
| weak_ablation / uart_tx | 9 | 0 | 0 | 9 | 9/9 = 100% [95% CI 70-100%] | 9/9 = 100% [95% CI 70-100%] | 0 | 9 | 0 | 0/9 = 0% [95% CI 0-30%] | 0 |
| **weak_ablation / all designs** | 20 | 0 | 0 | 20 | 20/20 = 100% [95% CI 84-100%] | 20/20 = 100% [95% CI 84-100%] | 0 | 20 | 0 | 0/20 = 0% [95% CI 0-16%] | 0 |

The weak-judge rate pooled across designs is the one to quote; the arbiter's weak-judge n is small (2 cases the weak judge can see) and is never quoted on its own.

## Split by kind and size

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / realistic | 19 | 0 | 2 | 17 | 16/17 = 94% [95% CI 73-99%] | 16/19 = 84% [95% CI 62-94%] | 1 | 16 | 0 | 0/16 = 0% [95% CI 0-19%] | 0 |
| full / mutant | 18 | 0 | 0 | 18 | 17/18 = 94% [95% CI 74-99%] | 17/18 = 94% [95% CI 74-99%] | 1 | 17 | 0 | 0/17 = 0% [95% CI 0-18%] | 0 |
| full / single-line | 31 | 0 | 1 | 30 | 28/30 = 93% [95% CI 79-98%] | 28/31 = 90% [95% CI 75-97%] | 2 | 28 | 0 | 0/28 = 0% [95% CI 0-12%] | 0 |
| full / multi-line | 6 | 0 | 1 | 5 | 5/5 = 100% [95% CI 57-100%] | 5/6 = 83% [95% CI 44-97%] | 0 | 5 | 0 | 0/5 = 0% [95% CI 0-43%] | 0 |
| weak_ablation / realistic | 8 | 0 | 0 | 8 | 8/8 = 100% [95% CI 68-100%] | 8/8 = 100% [95% CI 68-100%] | 0 | 8 | 0 | 0/8 = 0% [95% CI 0-32%] | 0 |
| weak_ablation / mutant | 12 | 0 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| weak_ablation / single-line | 19 | 0 | 0 | 19 | 19/19 = 100% [95% CI 83-100%] | 19/19 = 100% [95% CI 83-100%] | 0 | 19 | 0 | 0/19 = 0% [95% CI 0-17%] | 0 |
| weak_ablation / multi-line | 1 | 0 | 0 | 1 | 1/1 = 100% [95% CI 21-100%] | 1/1 = 100% [95% CI 21-100%] | 0 | 1 | 0 | 0/1 = 0% [95% CI 0-79%] | 0 |

## Infrastructure and truncation

2 of 57 case-runs ended on infrastructure: uart_tx/RB_UART_3 [full] TRUNCATED, uart_tx/RB_UART_5 [full] TRUNCATED.
Successful model replies: 71; cut off by the reply budget: 2 (3%). Failed calls by code: {'SERVER': 1, 'NETWORK': 5}.
Hidden-reasoning tokens: cut-off replies [20000, 20000]; finished replies median 3360, max 17943.
Network outages waited out by the client: 5 (301 s in total; not recovered: 0): 2026-11-20T14:05:56 to 2026-11-20T14:06:56 (60 s); 2026-11-20T14:14:18 to 2026-11-20T14:15:18 (60 s); 2026-11-20T15:42:46 to 2026-11-20T15:43:46 (60 s); 2026-11-20T16:43:07 to 2026-11-20T16:44:07 (60 s); 2026-11-20T16:51:16 to 2026-11-20T16:52:16 (60 s).

## Case-runs that did not solve

| Judge | Design | Case | Kind | Size | Outcome | Attempts |
|---|---|---|---|---|---|---|
| full | rr_arbiter | LND_001_L23 | mutant | single-line | VISIBLE_FAIL | COMPILE, COMPILE, VISIBLE_FAIL |
| full | rr_arbiter | RB_ARB_2 | realistic | single-line | VISIBLE_FAIL | COMPILE, COMPILE, VISIBLE_FAIL |
| full | uart_tx | RB_UART_3 | realistic | multi-line | TRUNCATED | VISIBLE_FAIL, TRUNCATED |
| full | uart_tx | RB_UART_5 | realistic | single-line | TRUNCATED | TRUNCATED |
