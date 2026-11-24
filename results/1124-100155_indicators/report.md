# Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34; apb_timer / counting and expiry captured: LOR_007_L26, CRP_005_L26, ROR_007_L59, SAH_003_L60, CRP_024_L60, LND_004_L70

| Design | Indicator | Folder | Model | Variant | Samples with indicator | Per sample (s0, s1, ...) |
|---|---|---|---|---|---|---|
| apb_timer | counting and expiry captured | 1124-000551_campaign | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 6/7 = 86% [95% CI 49-97%] | yes, yes, yes, yes, no, yes, yes |
| apb_timer | counting and expiry captured | 1124-062326_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples | 6/7 = 86% [95% CI 49-97%] | yes, yes, yes, yes, no, yes, yes |
| apb_timer | counting and expiry captured | 1124-062326_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | examples_split | 6/7 = 86% [95% CI 49-97%] | yes, yes, yes, yes, no, yes, yes |
| apb_timer | counting and expiry captured | 1124-062326_routed_run | nvidia:nvidia/nemotron-3-ultra-550b-a55b | route A | 6/7 = 86% [95% CI 49-97%] | yes, yes, yes, yes, no, yes, yes |
