# Route D: requests that would be sent (no API), source `1117-215857_campaign`

| Design | Model | Sample | Gate-accepted props | Fail an example | Requirements nudged | Requests | Unspecified-value failures skipped |
|---|---|---|---|---|---|---|---|
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 21 | 1 | 0 | 1 | 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 16 | 1 | 0 | 1 | 0 |
| rr_arbiter | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 10 | 0 | 3 | 1 | 0 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s0 | 10 | 1 | 2 | 1 | 103 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s1 | 21 | 1 | 2 | 1 | 127 |
| uart_tx | nvidia:nvidia/nemotron-3-ultra-550b-a55b | s2 | 18 | 0 | 2 | 1 | 127 |
