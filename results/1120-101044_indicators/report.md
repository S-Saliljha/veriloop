# Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34

| Design | Indicator | Folder | Model | Variant | Samples with indicator | Per sample (s0, s1, ...) |
|---|---|---|---|---|---|---|
| rr_arbiter | reset priority captured | 1119-172642_routed_run | cerebras:gpt-oss-120b | examples | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| rr_arbiter | reset priority captured | 1119-172642_routed_run | cerebras:gpt-oss-120b | examples_split | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| rr_arbiter | reset priority captured | 1119-172642_routed_run | cerebras:gpt-oss-120b | route A | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| rr_arbiter | reset priority captured | 1120-042241_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples | 2/6 = 33% [95% CI 10-70%] | yes, no, no, yes, no, no |
| rr_arbiter | reset priority captured | 1120-042241_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples_split | 2/6 = 33% [95% CI 10-70%] | yes, no, no, yes, no, no |
| rr_arbiter | reset priority captured | 1120-042241_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 1/6 = 17% [95% CI 3-56%] | yes, no, no, no, no, no |
| uart_tx | data path captured | 1119-172642_routed_run | cerebras:gpt-oss-120b | examples | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |
| uart_tx | data path captured | 1119-172642_routed_run | cerebras:gpt-oss-120b | examples_split | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |
| uart_tx | data path captured | 1119-172642_routed_run | cerebras:gpt-oss-120b | route A | 7/8 = 88% [95% CI 53-98%] | yes, yes, yes, yes, no, yes, yes, yes |
| uart_tx | data path captured | 1120-042241_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |
| uart_tx | data path captured | 1120-042241_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples_split | 8/8 = 100% [95% CI 68-100%] | yes, yes, yes, yes, yes, yes, yes, yes |
| uart_tx | data path captured | 1120-042241_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 7/8 = 88% [95% CI 53-98%] | yes, yes, yes, yes, yes, yes, no, yes |
