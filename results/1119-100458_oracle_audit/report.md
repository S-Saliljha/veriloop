# Example oracle audit (no API)

Sources: `1118-101140_campaign`, `1117-215857_campaign`, `1117-200209_campaign`, `1117-171531_campaign`

SOUND = column 'proven props that fail an example' is 0 everywhere. Recall = golden-failed props that an example catches.

| Source | Design | Model | Sample | Proven props | Proven props that fail an example | Golden-failed | ... caught by an example | Other (vacuous/bounded) failing an example |
|---|---|---|---|---|---|---|---|---|
| 1118-101140_campaign | rr_arbiter | cerebras:gpt-oss-120b | s0 | 5 | 0 | 8 | 3 | 0 |
| 1118-101140_campaign | rr_arbiter | cerebras:gpt-oss-120b | s1 | 7 | 0 | 3 | 0 | 0 |
| 1118-101140_campaign | rr_arbiter | cerebras:gpt-oss-120b | s2 | 4 | 0 | 8 | 4 | 0 |
| 1118-101140_campaign | uart_tx | cerebras:gpt-oss-120b | s0 | 13 | 0 | 2 | 2 | 0 |
| 1118-101140_campaign | uart_tx | cerebras:gpt-oss-120b | s1 | 17 | 0 | 2 | 1 | 0 |
| 1118-101140_campaign | uart_tx | cerebras:gpt-oss-120b | s2 | 14 | 0 | 2 | 1 | 0 |
| 1117-215857_campaign | rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 9 | 0 | 7 | 1 | 0 |
| 1117-215857_campaign | rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 5 | 0 | 5 | 1 | 0 |
| 1117-215857_campaign | rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 2 | 0 | 4 | 0 | 0 |
| 1117-215857_campaign | uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 4 | 0 | 1 | 1 | 0 |
| 1117-215857_campaign | uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 15 | 0 | 1 | 1 | 0 |
| 1117-215857_campaign | uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 15 | 0 | 0 | 0 | 0 |
| 1117-200209_campaign | rr_arbiter | cerebras:gpt-oss-120b | s0 | 8 | 0 | 9 | 1 | 0 |
| 1117-200209_campaign | rr_arbiter | cerebras:gpt-oss-120b | s1 | 12 | 0 | 4 | 0 | 0 |
| 1117-200209_campaign | rr_arbiter | cerebras:gpt-oss-120b | s2 | 8 | 0 | 17 | 6 | 0 |
| 1117-200209_campaign | uart_tx | cerebras:gpt-oss-120b | s0 | 6 | 0 | 4 | 4 | 0 |
| 1117-200209_campaign | uart_tx | cerebras:gpt-oss-120b | s1 | 4 | 0 | 11 | 6 | 0 |
| 1117-200209_campaign | uart_tx | cerebras:gpt-oss-120b | s2 | 14 | 0 | 4 | 1 | 0 |
| 1117-171531_campaign | rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 6 | 0 | 5 | 1 | 0 |
| 1117-171531_campaign | rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 5 | 0 | 8 | 4 | 0 |
| 1117-171531_campaign | rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 5 | 0 | 1 | 0 | 0 |
| 1117-171531_campaign | uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 3 | 0 | 2 | 2 | 0 |
| 1117-171531_campaign | uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 8 | 0 | 1 | 0 | 0 |
| 1117-171531_campaign | uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 17 | 0 | 0 | 0 | 0 |

Total proven properties checked: 206; proven properties failing an example: 0.
Golden-failed: 109; caught by an example: 40.
