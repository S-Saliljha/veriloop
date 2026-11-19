# Behaviour indicators (dev split only; lists fixed before any sample was examined)

Lists: uart_tx / data path captured: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54; rr_arbiter / reset priority captured: SAH_001_L34

| Design | Indicator | Folder | Model | Variant | Samples with indicator | Per sample (s0, s1, ...) |
|---|---|---|---|---|---|---|
| rr_arbiter | reset priority captured | 1119-120251_campaign | cerebras:gpt-oss-120b | route A | 0/5 = 0% [95% CI 0-43%] | no, no, no, no, no |
| uart_tx | data path captured | 1119-120251_campaign | cerebras:gpt-oss-120b | route A | 4/5 = 80% [95% CI 38-96%] | yes, no, yes, yes, yes |
