# Results folders

Every folder committed under `results/`, oldest first. "Cited in" names the `docs/RESUME.md` section(s) that quote it;
"not cited" folders are inputs, audits or intermediate runs. Run folders under `runs/` are not committed, except the five
kill-matrix audits `runs/uart_tx/*_killaudit600/` (cited in HISTORY). Built by a script from `git ls-files results` and a
search of RESUME for each folder's name or timestamp, then read by eye (2026-11-29).

| Folder | What it is | Cited in |
|---|---|---|
| `1113-180614_campaign` | v1 SVA campaign, crashed first attempt (cassettes only) | not cited |
| `1113-204019_campaign` | v1 SVA campaign: gpt-oss-120b (Groq) and Gemma 4 31B (NVIDIA), rr_arbiter + uart_tx | RESUME 3 |
| `1114-084821_rescore` | v1 rescore (no API): route-B accounting, before the fix | not cited |
| `1114-102431_rescore` | v1 rescore (no API): route-B accounting, after the fix | RESUME 3 |
| `1114-122014_baseline` | baseline qualification: testbench / reference / ablation kill matrices, three v1 designs | RESUME 1 |
| `1115-091512_rescore` | v1 rescore (no API), current accounting | RESUME 3, 7, 9 |
| `1115-102503_pilot` | repair pilot 1 (relative-path harness bug) | superseded (HISTORY 2026-11-15) |
| `1116-114703_posthoc_full_judge` | post-hoc full-judge check of the weak judge's PLAUSIBLE_INCORRECT candidates (p5_nvidia) | RESUME 4, 10 |
| `1116-114716_xsim_check` | monitor compiler vs Vivado XSim native SVA | RESUME 2, 8 |
| `1116-115513_golden_reference` | golden formal: every reference property on its reference design | RESUME 2, 8 |
| `1116-125120_union` | pooled-sample (union) scoring of v1 route A, held-out | RESUME 9 |
| `1116-1646_routec_render` | route C: one rendered request for review (no API) | not cited |
| `1116-1820_routec_render_v2` | route C: the same request re-rendered after review fixes (no API) | not cited |
| `1116-222344_campaign` | v2 SVA, arm E0b: gpt-oss-120b (Cerebras), grammar v4, routes A and B | not cited |
| `1116-222638_campaign` | v2 SVA, arm E0: Nemotron 3 Ultra (NVIDIA), grammar v4 | not cited |
| `1117-104246_rescore` | E0 Nemotron, route A replayed (no new answers) | not cited |
| `1117-134226_rescore` | E0 Nemotron, route A replay with the fix round re-asked after the gate fix | not cited |
| `1117-143737_campaign` | v2 SVA, arm E0c: gpt-oss-120b (Cerebras), grammar v4, reply budget 20,000 | not cited |
| `1117-171531_campaign` | v2 SVA, arm E1: Nemotron, grammar v5 | not cited |
| `1117-200209_campaign` | v2 SVA, arm E1: gpt-oss-120b, grammar v5 | not cited |
| `1117-215857_campaign` | v2 SVA, arm E2: Nemotron, grammar v5 + spec with worked examples | RESUME 10 |
| `1118-091913_killaudit` | audit of old kill matrices with PDR fall-back survivors, re-run at 600 s | not cited |
| `1118-101140_campaign` | v2 SVA, arm E2: gpt-oss-120b, grammar v5 + spec with worked examples | RESUME 10 |
| `1118-153225_split` | term-splitting rescore of E0c (no API) | RESUME 10 |
| `1118-162939_split` | term-splitting rescore of E0 re-ask (no API) | not cited |
| `1118-170015_split` | term-splitting rescore of E1 gpt-oss (no API) | RESUME 10 |
| `1118-185057_split` | term-splitting rescore of E1 Nemotron (no API) | RESUME 10 |
| `1118-202111_split` | term-splitting rescore of E2 gpt-oss (no API) | RESUME 10 |
| `1118-220624_split` | term-splitting rescore of E2 Nemotron (no API) | RESUME 10 |
| `1119-000410_split` | term-splitting rescore of v1 (no API) | not cited |
| `1119-022031_union` | per sample vs union of k samples (route A, route A + split), held-out | not cited |
| `1119-022032_union` | per sample vs union of k samples (route A, route A + split), held-out | not cited |
| `1119-022139_union` | per sample vs union of k samples (route A, route A + split), held-out | not cited |
| `1119-022241_union` | per sample vs union of k samples (route A, route A + split), held-out | not cited |
| `1119-022344_union` | per sample vs union of k samples (route A, route A + split), held-out | not cited |
| `1119-022446_union` | per sample vs union of k samples (route A, route A + split), held-out | not cited |
| `1119-022548_union` | per sample vs union of k samples (route A, route A + split), held-out | not cited |
| `1119-100458_oracle_audit` | example-oracle audit: spec examples vs reference behaviour (no API) | RESUME 10 |
| `1119-100916_routed` | route D: rendered requests for E2 gpt-oss (no API) | not cited |
| `1119-101026_routed` | route D: rendered requests for E2 Nemotron (no API) | not cited |
| `1119-105521_indicators` | behaviour indicators, dev split, E0c-E2 folders | not cited |
| `1119-120251_campaign` | v2 SVA, arm E2more: gpt-oss-120b, more samples | RESUME 10 |
| `1119-141507_indicators` | behaviour indicators, dev split | not cited |
| `1119-141522_split` | term-splitting rescore of E2more gpt-oss (no API) | RESUME 10 |
| `1119-172642_routed_run` | route D run on E2more gpt-oss samples | RESUME 10 |
| `1119-235616_indicators` | behaviour indicators, dev split | not cited |
| `1119-235635_campaign` | v2 SVA, arm E2more: Nemotron, more samples | RESUME 10 |
| `1120-020745_split` | term-splitting rescore of E2more Nemotron (no API) | RESUME 10 |
| `1120-042241_routed_run` | route D run on E2more Nemotron samples | RESUME 10 |
| `1120-101044_indicators` | behaviour indicators, dev split | not cited |
| `1120-101140_indicators` | behaviour indicators, dev split | not cited |
| `1120-120216_v3_summary` | v3 summary, uart_tx + rr_arbiter: route A, A + split, D, D + split | RESUME 10 |
| `1123-185427_assumptions_apb_timer` | apb_timer sealed assumptions: covers reached, testbench obeys them | not cited |
| `1123-185708_baseline` | apb_timer baseline qualification (86 valid mutants) | not cited |
| `1123-210435_apb_bugcheck` | apb_timer realistic bugs: fairness check (copy of the runs/ folder) | not cited |
| `1123-211414_apb_bugcheck` | apb_timer realistic bugs: fairness check re-run at the freeze | not cited |
| `1123-213337_campaign` | APB SVA, arm APB-E2: gpt-oss-120b (Cerebras) | RESUME 11 |
| `1123-222603_split` | term-splitting rescore of APB gpt-oss (no API) | RESUME 11 |
| `1123-230147_routed_run` | route D run on APB gpt-oss samples | RESUME 11 |
| `1124-000533_indicators` | behaviour indicators, APB gpt-oss | not cited |
| `1124-000534_v3_summary` | APB summary, gpt-oss: route A, A + split, D, D + split | RESUME 11 |
| `1124-000551_campaign` | APB SVA, arm APB-E2: Nemotron 3 Ultra (NVIDIA) | RESUME 11 |
| `1124-032552_split` | term-splitting rescore of APB Nemotron (no API) | RESUME 11 |
| `1124-062326_routed_run` | route D run on APB Nemotron samples | RESUME 11 |
| `1124-100155_indicators` | behaviour indicators, APB Nemotron | not cited |
| `1124-100155_v3_summary` | APB summary, Nemotron: route A, A + split, D, D + split | RESUME 11 |
| `1127-114001_helpercap` | helper-cap sensitivity, cap 8 instead of 4 (no API) | RESUME 11 |
| `baseline_20261113_045912` | first baseline qualification, three v1 designs | RESUME 1 |
| `p5_groq` | v1 repair campaign: gpt-oss-120b (Groq), full and weak judges | RESUME 4, 7, 10 |
| `p5_nvidia` | v1 repair campaign: Gemma 4 31B (NVIDIA), full and weak judges | RESUME 4, 7, 10 |
| `pilot2_1115-103434` | repair pilot 2 (fixed harness), three cases | not cited |
| `q1_cerebras` | v2 repair campaign, fifo/rr_arbiter/uart_tx: gpt-oss-120b (Cerebras) | RESUME 10 |
| `q1_nvidia` | v2 repair campaign, fifo/rr_arbiter/uart_tx: Nemotron 3 Ultra (NVIDIA) | RESUME 10 |
| `q2_cerebras` | APB repair campaign: gpt-oss-120b (Cerebras) | RESUME 11 |
| `q2_nvidia` | APB repair campaign: Nemotron 3 Ultra (NVIDIA) | RESUME 11 |

Files at the top level:

* `HISTORY.md`: decision log: every prompt, grammar or environment change, with the reason (RESUME 1, 2, 3, 4, 5, 8, 9, 10, 11)
* `p5_combined.md`: repair, both models in one table (prompt r2, reply budget 4,800) (RESUME 4)
* `q1_combined.md`: repair, both models in one table (prompt r2, reply budget 4,800) (RESUME 10)
* `q1_combined_v2.md`: repair, both models in one table (prompt and budget per folder, shown per row) (RESUME 10)
