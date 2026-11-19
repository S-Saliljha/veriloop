# Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34

| Design | Indicator | Folder | Model | Variant | Samples with indicator | Per sample (s0, s1, ...) |
|---|---|---|---|---|---|---|
| rr_arbiter | reset priority captured | 1117-134226_rescore | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 0/3 = 0% [95% CI 0-56%] | no, no, no |
| rr_arbiter | reset priority captured | 1117-143737_campaign | cerebras:gpt-oss-120b | route A | 0/3 = 0% [95% CI 0-56%] | no, no, no |
| rr_arbiter | reset priority captured | 1117-171531_campaign | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 0/3 = 0% [95% CI 0-56%] | no, no, no |
| rr_arbiter | reset priority captured | 1117-200209_campaign | cerebras:gpt-oss-120b | route A | 0/3 = 0% [95% CI 0-56%] | no, no, no |
| rr_arbiter | reset priority captured | 1117-215857_campaign | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 1/3 = 33% [95% CI 6-79%] | yes, no, no |
| rr_arbiter | reset priority captured | 1118-101140_campaign | cerebras:gpt-oss-120b | route A | 0/3 = 0% [95% CI 0-56%] | no, no, no |
| uart_tx | data path captured | 1117-134226_rescore | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 3/3 = 100% [95% CI 44-100%] | yes, yes, yes |
| uart_tx | data path captured | 1117-143737_campaign | cerebras:gpt-oss-120b | route A | 2/3 = 67% [95% CI 21-94%] | no, yes, yes |
| uart_tx | data path captured | 1117-171531_campaign | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 2/3 = 67% [95% CI 21-94%] | no, yes, yes |
| uart_tx | data path captured | 1117-200209_campaign | cerebras:gpt-oss-120b | route A | 2/3 = 67% [95% CI 21-94%] | no, yes, yes |
| uart_tx | data path captured | 1117-215857_campaign | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 3/3 = 100% [95% CI 44-100%] | yes, yes, yes |
| uart_tx | data path captured | 1118-101140_campaign | cerebras:gpt-oss-120b | route A | 3/3 = 100% [95% CI 44-100%] | yes, yes, yes |
