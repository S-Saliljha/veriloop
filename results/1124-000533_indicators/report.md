# Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34; apb_timer / counting and expiry captured: LOR_007_L26, CRP_005_L26, ROR_007_L59, SAH_003_L60, CRP_024_L60, LND_004_L70

| Design | Indicator | Folder | Model | Variant | Samples with indicator | Per sample (s0, s1, ...) |
|---|---|---|---|---|---|---|
| apb_timer | counting and expiry captured | 1123-213337_campaign | cerebras:gpt-oss-120b | route A | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
| apb_timer | counting and expiry captured | 1123-230147_routed_run | cerebras:gpt-oss-120b | examples | 1/8 = 12% [95% CI 2-47%] | no, yes, no, no, no, no, no, no |
| apb_timer | counting and expiry captured | 1123-230147_routed_run | cerebras:gpt-oss-120b | examples_split | 1/8 = 12% [95% CI 2-47%] | no, yes, no, no, no, no, no, no |
| apb_timer | counting and expiry captured | 1123-230147_routed_run | cerebras:gpt-oss-120b | route A | 0/8 = 0% [95% CI 0-32%] | no, no, no, no, no, no, no, no |
