# Repair campaign: both models

Same frozen plans and cases in every folder; the repair prompt and the reply budget are those of each folder (shown in its row, read from its results, and they can differ between rows: compare rows with different budgets only as labelled); one run per case, so n is the number of case-runs; Wilson 95% intervals. The models differ in provider (and so in tokenizer, queueing and hidden reasoning) as well as in weights: a difference between them is NOT attributable to the model alone. Cut-off replies are infrastructure; each solved rate is shown as an upper bound (cut-off excluded) and a lower bound (cut-off counted as failures).

| Judge | Model (run folder) | Scored | Solved: upper | Solved: lower | Passed the visible judge | Not equivalent, of the visible passes | Cut off | Provider/tool errors |
|---|---|---|---|---|---|---|---|---|
| full | groq:openai/gpt-oss-120b (`p5_groq`, reply budget 4,800, prompt r2) | 31 | 30/31 = 97% [95% CI 84-99%] | 30/37 = 81% [95% CI 66-91%] | 30 | 0/30 = 0% [95% CI 0-11%] | 6 | 0 |
| full | nvidia:google/gemma-4-31b-it (`p5_nvidia`, reply budget 4,800, prompt r2) | 37 | 36/37 = 97% [95% CI 86-100%] | 36/37 = 97% [95% CI 86-100%] | 36 | 0/36 = 0% [95% CI 0-10%] | 0 | 0 |
| full | cerebras:gpt-oss-120b (`q1_cerebras`, reply budget 20,000, prompt r2) | 37 | 34/37 = 92% [95% CI 79-97%] | 34/37 = 92% [95% CI 79-97%] | 34 | 0/34 = 0% [95% CI 0-10%] | 0 | 0 |
| full | nvidia:nvidia/nemotron-3-ultra-550b-a55b (`q1_nvidia`, reply budget 20,000, prompt r2) | 35 | 33/35 = 94% [95% CI 81-98%] | 33/37 = 89% [95% CI 75-96%] | 33 | 0/33 = 0% [95% CI 0-10%] | 2 | 0 |
| weak_ablation | groq:openai/gpt-oss-120b (`p5_groq`, reply budget 4,800, prompt r2) | 18 | 18/18 = 100% [95% CI 82-100%] | 18/19 = 95% [95% CI 75-99%] | 18 | 0/18 = 0% [95% CI 0-18%] | 1 | 1 |
| weak_ablation | nvidia:google/gemma-4-31b-it (`p5_nvidia`, reply budget 4,800, prompt r2) | 20 | 16/20 = 80% [95% CI 58-92%] | 16/20 = 80% [95% CI 58-92%] | 20 | 4/20 = 20% [95% CI 8-42%] | 0 | 0 |
| weak_ablation | cerebras:gpt-oss-120b (`q1_cerebras`, reply budget 20,000, prompt r2) | 20 | 19/20 = 95% [95% CI 76-99%] | 19/20 = 95% [95% CI 76-99%] | 20 | 1/20 = 5% [95% CI 1-24%] | 0 | 0 |
| weak_ablation | nvidia:nvidia/nemotron-3-ultra-550b-a55b (`q1_nvidia`, reply budget 20,000, prompt r2) | 20 | 20/20 = 100% [95% CI 84-100%] | 20/20 = 100% [95% CI 84-100%] | 20 | 0/20 = 0% [95% CI 0-16%] | 0 | 0 |

## uart_tx under the weak judge

| Model | Case-runs | Solved | Not equivalent (plausible but wrong) | Cut off / errors |
|---|---|---|---|---|
| groq:openai/gpt-oss-120b | 9 | 7/7 = 100% [95% CI 65-100%] | 0 of 7 | 1 / 1 |
| nvidia:google/gemma-4-31b-it | 9 | 5/9 = 56% [95% CI 27-81%] | 4 of 9 | 0 / 0 |
| cerebras:gpt-oss-120b | 9 | 8/9 = 89% [95% CI 56-98%] | 1 of 9 | 0 / 0 |
| nvidia:nvidia/nemotron-3-ultra-550b-a55b | 9 | 9/9 = 100% [95% CI 70-100%] | 0 of 9 | 0 / 0 |
