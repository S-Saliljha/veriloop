# Repair campaign: nvidia:google/gemma-4-31b-it

Repair prompt r2; reply budget 4800 tokens; up to 3 attempts per case; one run per case, so n is the number of case-runs. Intervals are Wilson 95%.

**Reading the solved rates.** A reply cut off by the reply budget (TRUNCATED) is infrastructure, not a model failure, but it is not random: it hits the cases where the model reasons most, so excluding those case-runs flatters the rate. A cut-off case-run's outcome is unknown, so each group has two rates: the **upper bound** (cut-off excluded) and the **lower bound** (every cut-off counted as a failure). The true rate lies between them. Provider errors and tool errors are excluded from both.

## Per judge and design

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / fifo | 12 | 0 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| full / rr_arbiter | 12 | 0 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| full / uart_tx | 13 | 0 | 0 | 13 | 12/13 = 92% [95% CI 67-99%] | 12/13 = 92% [95% CI 67-99%] | 1 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| **full / all designs** | 37 | 0 | 0 | 37 | 36/37 = 97% [95% CI 86-100%] | 36/37 = 97% [95% CI 86-100%] | 1 | 36 | 0 | 0/36 = 0% [95% CI 0-10%] | 0 |
| weak_ablation / fifo | 9 | 0 | 0 | 9 | 9/9 = 100% [95% CI 70-100%] | 9/9 = 100% [95% CI 70-100%] | 0 | 9 | 0 | 0/9 = 0% [95% CI 0-30%] | 0 |
| weak_ablation / rr_arbiter | 2 | 0 | 0 | 2 | 2/2 = 100% [95% CI 34-100%] | 2/2 = 100% [95% CI 34-100%] | 0 | 2 | 0 | 0/2 = 0% [95% CI 0-66%] | 0 |
| weak_ablation / uart_tx | 9 | 0 | 0 | 9 | 5/9 = 56% [95% CI 27-81%] | 5/9 = 56% [95% CI 27-81%] | 0 | 9 | 4 | 4/9 = 44% [95% CI 19-73%] | 0 |
| **weak_ablation / all designs** | 20 | 0 | 0 | 20 | 16/20 = 80% [95% CI 58-92%] | 16/20 = 80% [95% CI 58-92%] | 0 | 20 | 4 | 4/20 = 20% [95% CI 8-42%] | 0 |

The weak-judge rate pooled across designs is the one to quote; the arbiter's weak-judge n is small (2 cases the weak judge can see) and is never quoted on its own.

## Split by kind and size

| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full / realistic | 19 | 0 | 0 | 19 | 18/19 = 95% [95% CI 75-99%] | 18/19 = 95% [95% CI 75-99%] | 1 | 18 | 0 | 0/18 = 0% [95% CI 0-18%] | 0 |
| full / mutant | 18 | 0 | 0 | 18 | 18/18 = 100% [95% CI 82-100%] | 18/18 = 100% [95% CI 82-100%] | 0 | 18 | 0 | 0/18 = 0% [95% CI 0-18%] | 0 |
| full / single-line | 31 | 0 | 0 | 31 | 30/31 = 97% [95% CI 84-99%] | 30/31 = 97% [95% CI 84-99%] | 1 | 30 | 0 | 0/30 = 0% [95% CI 0-11%] | 0 |
| full / multi-line | 6 | 0 | 0 | 6 | 6/6 = 100% [95% CI 61-100%] | 6/6 = 100% [95% CI 61-100%] | 0 | 6 | 0 | 0/6 = 0% [95% CI 0-39%] | 0 |
| weak_ablation / realistic | 8 | 0 | 0 | 8 | 7/8 = 88% [95% CI 53-98%] | 7/8 = 88% [95% CI 53-98%] | 0 | 8 | 1 | 1/8 = 12% [95% CI 2-47%] | 0 |
| weak_ablation / mutant | 12 | 0 | 0 | 12 | 9/12 = 75% [95% CI 47-91%] | 9/12 = 75% [95% CI 47-91%] | 0 | 12 | 3 | 3/12 = 25% [95% CI 9-53%] | 0 |
| weak_ablation / single-line | 19 | 0 | 0 | 19 | 15/19 = 79% [95% CI 57-91%] | 15/19 = 79% [95% CI 57-91%] | 0 | 19 | 4 | 4/19 = 21% [95% CI 9-43%] | 0 |
| weak_ablation / multi-line | 1 | 0 | 0 | 1 | 1/1 = 100% [95% CI 21-100%] | 1/1 = 100% [95% CI 21-100%] | 0 | 1 | 0 | 0/1 = 0% [95% CI 0-79%] | 0 |

## Infrastructure and truncation

0 of 57 case-runs ended on infrastructure: none.
Successful model replies: 66; cut off by the reply budget: 0 (0%). Failed calls by code: {'SERVER': 48, 'NETWORK': 21, 'TIMEOUT': 3}.
Hidden-reasoning tokens: cut-off replies []; finished replies median 0, max 0.
Network outages waited out by the client: 1 (1561 s in total; not recovered: 0): 2026-11-16T09:11:46 to 2026-11-16T09:37:47 (1561 s).

## Case-runs that did not solve

| Judge | Design | Case | Kind | Size | Outcome | Attempts |
|---|---|---|---|---|---|---|
| full | uart_tx | RB_UART_7 | realistic | single-line | VISIBLE_FAIL | VISIBLE_FAIL, VISIBLE_FAIL, VISIBLE_FAIL |
| weak_ablation | uart_tx | AOR_004_L62 | mutant | single-line | PLAUSIBLE_INCORRECT | PLAUSIBLE_INCORRECT |
| weak_ablation | uart_tx | AOR_005_L70 | mutant | single-line | PLAUSIBLE_INCORRECT | PLAUSIBLE_INCORRECT |
| weak_ablation | uart_tx | RB_UART_7 | realistic | single-line | PLAUSIBLE_INCORRECT | PLAUSIBLE_INCORRECT |
| weak_ablation | uart_tx | ROR_004_L54 | mutant | single-line | PLAUSIBLE_INCORRECT | PLAUSIBLE_INCORRECT |
