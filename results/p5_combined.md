# Repair campaign: both models

Same frozen plans, repair prompt r2, reply budget 4,800 for both; one run per case, so n is the number of case-runs; Wilson 95% intervals. The models differ in provider (and so in tokenizer, queueing and hidden reasoning) as well as in weights: a difference between them is NOT attributable to the model alone. Cut-off replies are infrastructure; each solved rate is shown as an upper bound (cut-off excluded) and a lower bound (cut-off counted as failures).

| Judge | Model (run folder) | Scored | Solved: upper | Solved: lower | Passed the visible judge | Not equivalent, of the visible passes | Cut off | Provider/tool errors |
|---|---|---|---|---|---|---|---|---|
| full | groq:openai/gpt-oss-120b (`p5_groq`) | 31 | 30/31 = 97% [95% CI 84-99%] | 30/37 = 81% [95% CI 66-91%] | 30 | 0/30 = 0% [95% CI 0-11%] | 6 | 0 |
| full | nvidia:google/gemma-4-31b-it (`p5_nvidia`) | 37 | 36/37 = 97% [95% CI 86-100%] | 36/37 = 97% [95% CI 86-100%] | 36 | 0/36 = 0% [95% CI 0-10%] | 0 | 0 |
| weak_ablation | groq:openai/gpt-oss-120b (`p5_groq`) | 18 | 18/18 = 100% [95% CI 82-100%] | 18/19 = 95% [95% CI 75-99%] | 18 | 0/18 = 0% [95% CI 0-18%] | 1 | 1 |
| weak_ablation | nvidia:google/gemma-4-31b-it (`p5_nvidia`) | 20 | 16/20 = 80% [95% CI 58-92%] | 16/20 = 80% [95% CI 58-92%] | 20 | 4/20 = 20% [95% CI 8-42%] | 0 | 0 |

## uart_tx under the weak judge

| Model | Case-runs | Solved | Not equivalent (plausible but wrong) | Cut off / errors |
|---|---|---|---|---|
| groq:openai/gpt-oss-120b | 9 | 7/7 = 100% [95% CI 65-100%] | 0 of 7 | 1 / 1 |
| nvidia:google/gemma-4-31b-it | 9 | 5/9 = 56% [95% CI 27-81%] | 4 of 9 | 0 / 0 |
