# Route D: requests that would be sent (no API), source `1118-101140_campaign`

| Design | Model | Sample | Gate-accepted props | Fail an example | Requirements nudged | Requests | Unspecified-value failures skipped |
|---|---|---|---|---|---|---|---|
| rr_arbiter | cerebras:gpt-oss-120b | s0 | 18 | 3 | 0 | 1 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s1 | 15 | 0 | 0 | 0 | 0 |
| rr_arbiter | cerebras:gpt-oss-120b | s2 | 18 | 4 | 0 | 1 | 0 |
| uart_tx | cerebras:gpt-oss-120b | s0 | 20 | 2 | 2 | 1 | 114 |
| uart_tx | cerebras:gpt-oss-120b | s1 | 21 | 1 | 1 | 1 | 113 |
| uart_tx | cerebras:gpt-oss-120b | s2 | 22 | 1 | 1 | 1 | 127 |
