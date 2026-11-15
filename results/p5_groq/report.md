# Repair campaign: groq:openai/gpt-oss-120b

Repair prompt r2; reply budget 4800 tokens; up to 3 attempts per case; one run per case, so n is the number of case-runs. Intervals are Wilson 95%. Infrastructure outcomes (provider error, TRUNCATED = cut off by the reply budget, tool error) are never counted against the model; rates are over scored case-runs (cases minus infrastructure), with the infrastructure count beside them.

## Per judge and design

| Group | Case-runs | Infra | Scored | Solved (CORRECT) of scored | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|
| full / fifo | 12 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| full / rr_arbiter | 12 | 0 | 12 | 12/12 = 100% [95% CI 76-100%] | 0 | 12 | 0 | 0/12 = 0% [95% CI 0-24%] | 0 |
| full / uart_tx | 13 | 6 | 7 | 6/7 = 86% [95% CI 49-97%] | 1 | 6 | 0 | 0/6 = 0% [95% CI 0-39%] | 0 |
| **full / all designs** | 37 | 6 | 31 | 30/31 = 97% [95% CI 84-99%] | 1 | 30 | 0 | 0/30 = 0% [95% CI 0-11%] | 0 |
| weak_ablation / fifo | 9 | 0 | 9 | 9/9 = 100% [95% CI 70-100%] | 0 | 9 | 0 | 0/9 = 0% [95% CI 0-30%] | 0 |
| weak_ablation / rr_arbiter | 2 | 0 | 2 | 2/2 = 100% [95% CI 34-100%] | 0 | 2 | 0 | 0/2 = 0% [95% CI 0-66%] | 0 |
| weak_ablation / uart_tx | 9 | 3 | 6 | 6/6 = 100% [95% CI 61-100%] | 0 | 6 | 0 | 0/6 = 0% [95% CI 0-39%] | 0 |
| **weak_ablation / all designs** | 20 | 3 | 17 | 17/17 = 100% [95% CI 82-100%] | 0 | 17 | 0 | 0/17 = 0% [95% CI 0-18%] | 0 |

The weak-judge rate pooled across designs is the one to quote; the arbiter's weak-judge n is small (2 cases the weak judge can see) and is never quoted on its own.

## Split by kind and size

| Group | Case-runs | Infra | Scored | Solved (CORRECT) of scored | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |
|---|---|---|---|---|---|---|---|---|---|
| full / realistic | 19 | 3 | 16 | 15/16 = 94% [95% CI 72-99%] | 1 | 15 | 0 | 0/15 = 0% [95% CI 0-20%] | 0 |
| full / mutant | 18 | 3 | 15 | 15/15 = 100% [95% CI 80-100%] | 0 | 15 | 0 | 0/15 = 0% [95% CI 0-20%] | 0 |
| full / single-line | 31 | 5 | 26 | 26/26 = 100% [95% CI 87-100%] | 0 | 26 | 0 | 0/26 = 0% [95% CI 0-13%] | 0 |
| full / multi-line | 6 | 1 | 5 | 4/5 = 80% [95% CI 38-96%] | 1 | 4 | 0 | 0/4 = 0% [95% CI 0-49%] | 0 |
| weak_ablation / realistic | 8 | 2 | 6 | 6/6 = 100% [95% CI 61-100%] | 0 | 6 | 0 | 0/6 = 0% [95% CI 0-39%] | 0 |
| weak_ablation / mutant | 12 | 1 | 11 | 11/11 = 100% [95% CI 74-100%] | 0 | 11 | 0 | 0/11 = 0% [95% CI 0-26%] | 0 |
| weak_ablation / single-line | 19 | 3 | 16 | 16/16 = 100% [95% CI 81-100%] | 0 | 16 | 0 | 0/16 = 0% [95% CI 0-19%] | 0 |
| weak_ablation / multi-line | 1 | 0 | 1 | 1/1 = 100% [95% CI 21-100%] | 0 | 1 | 0 | 0/1 = 0% [95% CI 0-79%] | 0 |

## Infrastructure and truncation

9 of 57 case-runs ended on infrastructure: uart_tx/CRP_006_L37 [full] TRUNCATED, uart_tx/RB_UART_3 [full] TRUNCATED, uart_tx/RB_UART_6 [full] TRUNCATED, uart_tx/RB_UART_7 [full] TRUNCATED, uart_tx/ROR_004_L54 [full] TRUNCATED, uart_tx/SAH_002_L35 [full] TRUNCATED, uart_tx/RB_UART_5 [weak_ablation] TRUNCATED, uart_tx/RB_UART_7 [weak_ablation] PROVIDER_ERROR, uart_tx/ROR_003_L52 [weak_ablation] PROVIDER_ERROR.
Successful model replies: 62; cut off by the reply budget: 7 (11%). Failed calls by code: {'RATE_LIMIT': 45}.
Hidden-reasoning tokens: cut-off replies [4441, 4681, 4687, 4798, 4798, 4798, 4798]; finished replies median 684, max 3737.
Truncation hits the cases where the model reasons most, so excluding those case-runs as infrastructure flatters the solved rate; read the solved rates with that in mind.

## Case-runs that did not solve

| Judge | Design | Case | Kind | Size | Outcome | Attempts |
|---|---|---|---|---|---|---|
| full | uart_tx | CRP_006_L37 | mutant | single-line | TRUNCATED | TRUNCATED |
| full | uart_tx | RB_UART_3 | realistic | multi-line | TRUNCATED | VISIBLE_FAIL, TRUNCATED |
| full | uart_tx | RB_UART_4 | realistic | multi-line | VISIBLE_FAIL | VISIBLE_FAIL, VISIBLE_FAIL, VISIBLE_FAIL |
| full | uart_tx | RB_UART_6 | realistic | single-line | TRUNCATED | VISIBLE_FAIL, TRUNCATED |
| full | uart_tx | RB_UART_7 | realistic | single-line | TRUNCATED | TRUNCATED |
| full | uart_tx | ROR_004_L54 | mutant | single-line | TRUNCATED | TRUNCATED |
| full | uart_tx | SAH_002_L35 | mutant | single-line | TRUNCATED | VISIBLE_FAIL, TRUNCATED |
| weak_ablation | uart_tx | RB_UART_5 | realistic | single-line | TRUNCATED | TRUNCATED |
| weak_ablation | uart_tx | RB_UART_7 | realistic | single-line | PROVIDER_ERROR | VISIBLE_FAIL, PROVIDER_ERROR |
| weak_ablation | uart_tx | ROR_003_L52 | mutant | single-line | PROVIDER_ERROR | PROVIDER_ERROR |
