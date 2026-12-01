# Iteration plan: what to run, what to send back

Each iteration is small. Send me the listed files; I fix or tune; then we move on.
Never edit anything under `results/` or `runs/` by hand.

## Iteration 0: setup check (about 20 minutes)

```bash
source oss-cad-suite/environment          # WSL2 / Linux
pip install -r requirements.txt
python -m pytest -q
```

**Send:** the last 20 lines of the pytest output. Also tell me your OS, Python
version and `yosys -V`. (CI and my build used Yosys 0.33; a newer Yosys may
behave slightly differently, and this run tells us.)

## Iteration 1: does the assertion generator work at all? (about 10 minutes, ~3 API calls)

```bash
export GROQ_API_KEY=...
python -m veriloop gen-sva designs/fifo --model groq:openai/gpt-oss-120b
```

**Send:** the printed line, plus these files from the run folder it names
(`runs/fifo/<time>_gensva_.../`): `response_0.txt`, `gen_result.json`, `final.props`.

What I will look for: how many properties the gate rejected and why;
whether any property contradicted the reference (which means either a wrong
property, or a spec ambiguity I should fix in `spec.md`); vacuous ones; and
whether the model checks the data path or only control.

## Iteration 2: the same for Gemma, then all three designs, one sample each

```bash
export GEMINI_API_KEY=...
python -m veriloop gen-sva designs/fifo --model gemini:gemma-3-27b-it
python -m veriloop campaign --models groq:openai/gpt-oss-120b gemini:gemma-3-27b-it --samples 1 --no-repair
```

**Send:** `results/<time>_campaign/report.md` and `results.json`.

This is the first real held-out kill rate per model. Prompt changes happen
only here, based on *dev*-split behaviour and gate errors, never on held-out
escapes.

## Iteration 3: soundness cross-check against a real SVA simulator (Vivado)

Runs the native SVA in XSim and my compiled monitors in Icarus on the same
mutants and seed, then compares which properties fail. Needs Vivado on PATH
plus Icarus; no formal tools.

```bash
python -m veriloop xsim-check designs/fifo --mutants 15
python -m veriloop xsim-check designs/rr_arbiter --mutants 15
python -m veriloop xsim-check designs/uart_tx --mutants 15
```

**Send:** each `xsim_check.json`. "with_false_alarms" must be empty. If it is
not, the monitor compiler has a semantic bug and we fix that before anything else.

## Iteration 4: repair loop, small

```bash
python -m veriloop campaign --models groq:openai/gpt-oss-120b --designs fifo --samples 1 --repair-cases 3 --no-sva
```

**Send:** `report.md`, plus the `repair/.../evidence.txt` and
`attempt_*/response.txt` of one case.

## Iteration 5: the full campaign (1.5–3 hours, unattended)

```bash
python -m veriloop campaign --models groq:openai/gpt-oss-120b gemini:gemma-3-27b-it --samples 3 --repair-cases 6
```

**Send:** `report.md` and `results.json`. We write the résumé numbers from this.

## Iteration log

Append-only. One entry per change or run (see CLAUDE.md, "Workflow").

### 2026-11-13: `campaign --retry-failed` (commit 561e097)

**Changed:** `--resume <folder> --retry-failed` regenerates only samples whose
checkpoint status is `PROVIDER_ERROR` / `INFRA_ERROR`, keeps the failed
checkpoint as `<name>.failedN.json`, keeps its error in `infra_errors`, and
rescores (held-out kill matrix) only designs with a changed sample. Returned
`PROVIDER_ERROR` statuses are now listed in `infra_errors`; `--resume` refuses
different models, samples or feedback settings. Reason: see `results/HISTORY.md`.

**Command:**
```
python -m pytest -q
```

**Results folder:** none (code change).

**Headline numbers:** 64 passed (63 existing + 1 new offline test,
`test_resume_retry_failed_regenerates_only_infra_failures`), 7 min 32 s, with
OSS CAD Suite loaded from `C:\oss-cad-suite\oss-cad-suite\environment.ps1`.

### 2026-11-14: route-B accounting fix

**Changed:** `gen_sva.feedback_outcomes` / `feedback_summary` give every
feedback property one outcome (fixed, still_failing, dropped, set_aside, infra).
The campaign report counts still_failing + dropped as "Contradict reference" on
`+feedback` rows and adds an "Infra / set aside" column. Old checkpoints are
recounted from their round logs. Details and recount: `results/HISTORY.md`.

**Command:**
```
python -m pytest -q
```

**Results folder:** none (code change). The campaign `results/1113-204019_campaign`
was running during this change with the old code already loaded, so its
report.md uses the old route-B counts until it is re-rendered.

**Headline numbers:** see the test-run line below.

Test run for the route-B accounting fix (2026-11-14 00:34 IST): `python -m pytest -q`, 67 passed
(64 + 3 new feedback-outcome unit tests), 7 min 5 s, with the campaign running in parallel.

### 2026-11-14: SVA campaign `1113-204019` finished (gpt-oss-120b vs gemma-4-31b-it, rr_arbiter + uart_tx)

**Changed:** nothing; this entry records a run. Prompt v4, 3 samples per model per
design, route B with 3 feedback rounds, no repair.

**Commands** (the run was started 2026-11-13, interrupted twice and resumed):
```
python -m veriloop campaign --models groq:openai/gpt-oss-120b nvidia:google/gemma-4-31b-it --designs rr_arbiter uart_tx --samples 3 --feedback 3 --no-repair
python -m veriloop campaign <same args> --resume results\1113-204019_campaign --retry-failed   # retried uart_tx gpt-oss s2 (401)
python -m veriloop campaign <same args> --resume results\1113-204019_campaign                  # after the PC restart
```

**Results folder:** `results/1113-204019_campaign/`; kill matrices in
`runs/rr_arbiter/...` and `runs/uart_tx/1114-014337_campaign/`.

**Headline numbers: route A (no feedback), held-out mutants, 95% Wilson CIs.**

| Design | Detector | Kill rate |
|---|---|---|
| rr_arbiter | hand-written reference | 12/12 = 100% [76-100%] |
| rr_arbiter | testbench only | 12/12 = 100% [76-100%] |
| rr_arbiter | gpt-oss-120b, pooled (3 samples) | 21/36 = 58% [42-73%] (per sample 75%, 25%, 75%) |
| rr_arbiter | gemma-4-31b-it, pooled (3 samples) | 21/36 = 58% [42-73%] (per sample 58%, 58%, 58%) |
| uart_tx | hand-written reference | 25/25 = 100% [87-100%] |
| uart_tx | testbench only | 24/25 = 96% [80-99%] |
| uart_tx | gpt-oss-120b, pooled (3 samples) | 48/75 = 64% [53-74%] (per sample 24%, 84%, 84%) |
| uart_tx | gemma-4-31b-it, pooled (**2** samples) | 28/50 = 56% [42-69%] (per sample 28%, 84%; s1 lost, see below) |

The models are not distinguishable on either design (overlapping CIs). Variance
between samples is large (uart_tx: 24% to 84% for the same model). With the
testbench added, every scored sample reaches 25/25 and 12/12.

**Infrastructure errors (not counted against any model):**
- uart_tx gpt-oss s2: PROVIDER_ERROR, AUTH HTTP 401 (key invalid at the time).
  Retried with `--retry-failed`, now OK; the failed attempt is kept as `s2.failed1.json`.
- uart_tx gemma s1: INFRA_ERROR, `SvaSubsetError: duplicate property label
  'a_r5_bit0'`. This is a VeriLoop bug in route B (Gemma returned the label twice
  in feedback round 3, and route B doesn't de-duplicate), not a provider error.
  Route A for this sample had finished but is unscored. To be recovered by replay
  from the cassette (no new API calls) after the fix. Until then, Gemma uart_tx is n = 2.

**Also seen, not yet investigated:** route-A formal-tool errors on model
properties: rr_arbiter gpt-oss s0 (4, R3), gemma s0 and s1 (4 each, R6). R6 is
"unchecked" in every rr_arbiter sample, so part of that blind spot may be tool
errors rather than wrong properties.

**Route B:** not quoted (CLAUDE.md Workflow 3). The `+feedback` rows in this
folder's report.md were rendered by the old code and use the pre-fix accounting.

### 2026-11-14: rescore 1114-084821, route-B accounting (no API calls)

**Changed:** route-B outcomes (recovered / still_failing / dropped / infra / set_aside), duplicate-label fix, route-B crash keeps route A, `rescore` command (commit 2b99906). Tests: 71 passed.
**Command:**
```
python -m veriloop rescore results\1113-204019_campaign --replay uart_tx nvidia:google/gemma-4-31b-it 1 45-55
```
(API keys removed from the process environment.)
**Folder:** `results/1114-084821_rescore/` (commit 06eb8af). The uart_tx kill matrix was re-run (`runs/uart_tx/1114-085212_rescore`) and reproduced every unchanged sample exactly.

**Route A, held-out (headline):**

| Design | Model | Pooled | Per sample |
|---|---|---|---|
| uart_tx | gpt-oss-120b | 48/75 = 64% [53-74%] | 24%, 84%, 84% |
| uart_tx | gemma-4-31b-it | 49/75 = 65% [54-75%] (n = 3 now) | 28%, 84% (s1, replayed), 84% |
| rr_arbiter | gpt-oss-120b | 21/36 = 58% [42-73%] | 75%, 25%, 75% |
| rr_arbiter | gemma-4-31b-it | 21/36 = 58% [42-73%] | 58%, 58%, 58% |

**Route B (+feedback), complete samples only** (partial_infra and all_infra left out at the time of this run; the reviewer has since ruled that partial-infra samples are shown as lower bounds, which the next rescore will do):

| Design | Model | Pooled | Left out |
|---|---|---|---|
| rr_arbiter | gpt-oss-120b | 27/36 = 75% [59-86%] | none |
| rr_arbiter | gemma-4-31b-it | 27/36 = 75% [59-86%] | none |
| uart_tx | gpt-oss-120b | none poolable | s0, s2 partial_infra (3 and 5 props lost to 413); s1 all_infra (401) |
| uart_tx | gemma-4-31b-it | 44/50 = 88% [76-94%] (n = 2) | s1 all_infra (replay could not reproduce the feedback requests) |

Route-B outcome counts per sample are in the folder's report.md. This rescore does not include the item-0 gate fix or the PDR time-limit change; those come in the next one.

### 2026-11-14: item 0, gate/compiler fix + golden PDR limit 600 s; rescore 1114-102431 (route A, no API calls)

**Changed:**
- Gate/compiler: `->` and `<->` translated; every term must be a complete expression; sequences mixed into boolean operators are rejected with a teaching message.
- Golden PDR limit 120 -> 600 s (kill mode unchanged); per-check timing in the evidence.
- Set-aside reasons; partial-infra route-B samples shown as lower bounds.

**Sweep:** 24 of 660 gate-accepted properties uncompilable before, 0 after (`tests/test_gate_corpus.py`).
**Commands:**
```
python -m pytest -q tests/test_gate_corpus.py            # before: 1 failed (rr_arbiter, 24 props); after: 3 passed
python -m veriloop rescore results\1114-084821_rescore --route-a-all
```
**Folder:** `results/1114-102431_rescore/` (both kill matrices re-run).

**Route A, held-out (headline), unchanged by the fixes:**

| Design | Model | Pooled | Per sample |
|---|---|---|---|
| rr_arbiter | gpt-oss-120b | 21/36 = 58% [42-73%] | 75%, 25%, 75% |
| rr_arbiter | gemma-4-31b-it | 21/36 = 58% [42-73%] | 58%, 58%, 58% |
| uart_tx | gpt-oss-120b | 48/75 = 64% [53-74%] | 24%, 84%, 84% |
| uart_tx | gemma-4-31b-it | 49/75 = 65% [54-75%] | 28%, 84%, 84% |

**Status changes:**
- 12 from the gate/compiler fix: gpt-oss rr s0 R3 x4, tool_error -> kept; Gemma rr s0 and s1 R6 x4 each, tool_error -> gate_rejected.
- 1 from the time limit: Gemma uart s1 `a_r3_busy_duration`, bounded -> kept. It is labelled "other" in the report; see the HISTORY entry.

Golden checks within 2x of their limit: 0. Route B was not re-run (counterexample traces are not reproducible); route B stays as in `1114-084821_rescore`, with partial-infra samples as lower bounds from now on.

### 2026-11-14: item 3, xsim-check: compiled monitors (Icarus) vs native SVA (Vivado XSim 2026.1)

**Changed first:** `veriloop/xsim_check.py`. Vivado's Windows tools are .bat wrappers, and cmd.exe split `-testplusarg SEED=1` at '=', so every XSim run failed (XSIM_ERROR). Fixed by quoting such arguments (`_bat_safe`, 2 tests).
**Command:** `python -m veriloop xsim-check designs/<d> --mutants 15` for fifo, rr_arbiter, uart_tx (reference properties, seed 1; golden + 15 valid mutants each).

| Design | Cases | XSim ran | Identical | False alarms (monitor fails, SVA passes) | XSim only | Folder |
|---|---|---|---|---|---|---|
| fifo | 16 | 16 | 15 | 0 | 1 (`ROR_002_L27`) | `runs/fifo/1114-113738_xsimcheck` |
| rr_arbiter | 16 | 16 | 16 | 0 | 0 | `runs/rr_arbiter/1114-113938_xsimcheck` |
| uart_tx | 16 | 16 | 16 | 0 | 0 | `runs/uart_tx/1114-114132_xsimcheck` |
| **Total** | **48** | **48** | **47** | **0** | **1** | |

**The one disagreement is explained, not fixed.** Native SVA counts an X (unknown) value as a failure, and `$stable`/`$rose`/`$fell` use 4-state case equality. In simulation, the compiled monitor lets X pass silently. In fifo `ROR_002_L27`, `rd_data` reads unwritten (never reset) memory, which is X, and `$stable(rd_data)` fails in XSim at the X -> value step but not in the monitor. A minimal experiment confirmed all three cases (X boolean, `$stable`, `$rose`). The direction is safe: the monitor can miss a failure but never invents one. Formal is 2-state, so every formal verdict and kill rate is unaffected. The fix is a judge change, for the reviewer to decide (proposal in WORKLOG).

### 2026-11-14: X handling in the simulation monitor + testbench reset race fixed; xsim-check 48/48; baseline re-run identical

**Changed:**
- Monitor, simulation branch: SVA X semantics (a term counts only if `=== 1'b1`; case equality in `$stable`/`$changed`/`$rose`/`$fell`).
- All three testbenches: `rst_n` declared 1, driven 0 at 1 ns (no time-0 race).
- Reason and evidence in HISTORY.

**Commands:**
```
python -m veriloop sim designs/<d>                         # golden: PASS on all three (5427 / 4003 / 6000 checks)
python -m veriloop xsim-check designs/<d> --mutants 15     # 16/16 identical on each design
python -m pytest -q                                        # 92 passed
python -m veriloop baseline                                # results/1114-122014_baseline
```

**xsim-check:** 48/48 identical, 0 false alarms, 0 XSim-only. Folders: `runs/{fifo/1114-120559,rr_arbiter/1114-120734,uart_tx/1114-120916}_xsimcheck`.

**Baseline** (`results/1114-122014_baseline`), all valid mutants, identical to `results/baseline_20261113_045912` in every detector x split count:

| Design | Testbench | Reference properties | Ablation |
|---|---|---|---|
| fifo | 33/33 = 100% [90-100%] | 33/33 = 100% [90-100%] | control_only 20/33 = 61% [44-75%] |
| rr_arbiter | 24/24 = 100% [86-100%] | 24/24 = 100% [86-100%] | safety_only 8/24 = 33% [18-53%] |
| uart_tx | 43/44 = 98% [88-100%] | 43/44 = 98% [88-100%] | no_data 37/44 = 84% [71-92%] |

The escapes are the documented ones: uart_tx testbench misses `CRP_001_L26`, reference properties miss `SAH_001_L25`. The old baseline's per-mutant kill matrices are not on this machine (they were written under /home/claude), so the comparison is per split and per detector, plus the IDs of the escaped mutants.

### 2026-11-15: repair plan frozen (P4b c): eligibility of every repair case under the full and weak judges (no API)

**Judges:** `full` = testbench + all reference properties; `weak_ablation` = the design's ablation property set (committed 2026-11-13), formal only, no testbench.
**Cases:** the 19 frozen realistic bugs + 6 dev-split mutant cases per design (`repair_cases`).
**Rule:** a case runs under a judge only if the buggy design fails that judge at the start.
**Command:** `python -m veriloop repair-plan designs/<d>` gives `designs/<d>/repair_plan.json` (frozen; inputs hashed; sealed).

| Design | Full: eligible | Weak: eligible | Weak-blind (pass the weak judge as given) |
|---|---|---|---|
| fifo (control_only) | 12/12 | 9 | RB_FIFO_1, RB_FIFO_4, RB_FIFO_6 |
| rr_arbiter (safety_only) | 12/12 | 2 (RB_ARB_5, LOR_001_L23) | RB_ARB_1, RB_ARB_2, RB_ARB_3, RB_ARB_4, RB_ARB_6, CRP_005_L24, LND_001_L23, SAH_003_L37, ROR_001_L22, SAH_001_L34 |
| uart_tx (no_data) | 13/13 | 9 | RB_UART_1, RB_UART_3, RB_UART_4, SAH_002_L35 |
| **Total** | **37/37** | **20** | **17** |

**Weak-judge blind, by kind:** realistic bugs 11/19 = 58% [36-77%]; dev mutants 6/18 = 33% [16-56%]. CIs overlap, so this is not a measured difference at this n. The pattern is consistent with realistic bugs hitting what a partial property set leaves out (data path, ordering, reset). rr_arbiter's safety-only set sees only 2 of 12 cases, so the weak-judge arbiter results will be n = 2.

### 2026-11-15: truncation fix (typed TRUNCATED) and rescore 1115-091512 (no API)

**Changed:** `finish_reason` recorded for every reply; a reply cut off by the reply budget is `TRUNCATED` (infrastructure) in generation, gate-fix rounds, feedback and repair; replays of old cassettes read it from `response_raw`; the report lists truncated samples and the cassette scan; the repair table has a "Truncated" column.
**Command:** `python -m veriloop rescore results\1114-084821_rescore` (API keys removed from the process).
**Folder:** `results/1115-091512_rescore/`. Kill-rate numbers carried over (no sample's detectors changed).
**Scan of campaign 1113-204019's cassettes:** 76 successful replies, 1 cut off (gpt-oss uart_tx s0, 6000 of 6000 tokens, 3107 hidden reasoning). Counting the crashed first campaign too: 93 replies, 1 cut off.

**Route A, held-out (headline), after excluding the truncated sample:**

| Design | Model | Pooled | Samples |
|---|---|---|---|
| uart_tx | gpt-oss-120b | 42/50 = 84% [71-92%] | 2 (s0 TRUNCATED, excluded; was 48/75 = 64% with it) |
| uart_tx | gemma-4-31b-it | 49/75 = 65% [54-75%] | 3 |
| rr_arbiter | gpt-oss-120b | 21/36 = 58% [42-73%] | 3 |
| rr_arbiter | gemma-4-31b-it | 21/36 = 58% [42-73%] | 3 |

**Tests:** `tests/test_truncation.py` 8 passed, plus the related LLM tests (14 together). Full suite: see the commit entry in WORKLOG.

**Repair request sizes (no API), conservative 2.2 chars per token, limit 8,000 per request:** largest first / second / third request: fifo 2,742 / 4,215 / 5,688; rr_arbiter 2,238 / 3,586 / 4,934; uart_tx 3,190 / 5,347 / 7,504. Reply budgets that fit (500 margin): uart_tx first request 4,310, second 2,153, third none. Evidence is only 665-824 tokens, so shortening it does not help; retries re-send every earlier reply. Shared reply budget NOT set; a ruling is needed (standalone retries is the candidate). See HISTORY 2026-11-15.

### 2026-11-15: repair prompt r2 (standalone retries), real-token calibration, pilot; reply budget 4,800

**Changed:** repair retries are standalone requests with a one-line history per attempt (`REPAIR_PROMPT_VERSION = "r2"`; SVA prompt v4 unchanged); `repair-run` (per-case checkpoints, resume, `--retry-infra`); absolute output paths in the judges; refusal of a case whose testbench cannot run on the original design; `TOOL_ERROR` outcome.
**Commands (API, owner-approved, Groq; key from the User environment, never printed):**
```
scratchpad calibrate_repair.py groq:openai/gpt-oss-120b                # 6 prompt-only calls -> results/1115-102503_pilot/calibration.json
python -m veriloop repair-run designs/<d> --model groq:openai/gpt-oss-120b --judge full --cases <case> --max-tokens 4800 --out results\pilot2_1115-103434 --pilot
```
**Real prompt tokens, first / retry-form (largest case per design):** uart_tx 1,861 / 2,649; rr_arbiter 1,560 / 2,093; fifo 1,809 / 2,396.
**Pilot 2 (fixed harness, `results/pilot2_1115-103434`, not results):** fifo RB_FIFO_2, rr_arbiter RB_ARB_5, uart_tx RB_UART_7: CORRECT on attempt 1 each; 0 of 3 replies cut off; 12 calls lost to a transient TLS error (infrastructure). Pilot 1 (`results/1115-102503_pilot`) is invalid (relative-path harness bug); see HISTORY.
**Budget:** 4,800 reply tokens for both models.

### 2026-11-15: P5 repair campaign, gpt-oss-120b on Groq (`results/p5_groq`)

**Command (API, owner-approved):** `foreach design (fifo, rr_arbiter, uart_tx), judge (full, weak_ablation): python -m veriloop repair-run designs/<d> --model groq:openai/gpt-oss-120b --judge <j> --max-tokens 4800 --out results\p5_groq`, then `... --cases AOR_005_L70 ROR_003_L52 --retry-infra` for the two case-runs that never got a reply. Report: `python -m veriloop repair-report results/p5_groq`.
**Result (n = case-runs, Wilson 95%):** full 30/31 solved of scored = 97% [84-99%] (6 infra); weak_ablation 17/17 = 100% [82-100%] (3 infra). PLAUSIBLE_INCORRECT of visible passes: 0/30 [0-11%] full, 0/17 [0-18%] weak. fifo 21/21 and rr_arbiter 14/14 solved; every infra outcome and the one failure are uart_tx.
**Infrastructure:** 7 of 62 replies truncated by the 4,800 budget (all uart_tx, 4,441-4,798 hidden-reasoning tokens), 2 provider errors (Groq 429; the daily 200,000-token cap was reached). The solved rate is flattered by excluding the hardest cases; see HISTORY.

### 2026-11-16: P5 repair campaign, gemma-4-31b-it on NVIDIA (`results/p5_nvidia`), network guard, combined report

**Commands (API, owner-approved):** `foreach design, judge: python -m veriloop repair-run designs/<d> --model nvidia:google/gemma-4-31b-it --judge <j> --max-tokens 4800 --out results\p5_nvidia`, then `... --cases CRP_005_L24` / `--cases AOR_005_L70 CRP_006_L37 ROR_004_L54 --retry-infra` for the 4 case-runs with no model reply. Reports: `python -m veriloop repair-report results/p5_nvidia`; `python -m veriloop repair-compare results/p5_groq results/p5_nvidia --out results/p5_combined.md`.
**Result (n = case-runs):** full 36/37 solved = 97% [86-100%], 0/36 wrong fixes; weak 16/20 solved = 80% [58-92%], **4/20 = 20% [8-42%] plausible-but-wrong** (gpt-oss: 0/17 [0-18%]; Fisher p = 0.11, not significant). All 4 wrong fixes are the same mistake (`tx_data[0]` instead of the latched `shreg[0]`), invisible to the weak judge. 0 replies cut off. All 57 case-runs scored after the 4 no-reply re-runs.
**Also changed:** network-wait guard in `ChatClient` (probe without the key, same request retried, outages logged); repair report with upper/lower bounds in `veriloop/repair_report.py` (old no-bounds report removed from `repair_plan.py`); `repair-compare`.

### 2026-11-16: review of RESUME.md applied: audits, correction, traceability

**Commands (no API except the Groq retry):**
```
python -m veriloop repair-run designs/uart_tx --model groq:openai/gpt-oss-120b --judge weak_ablation --cases ROR_003_L52 --max-tokens 4800 --out results\p5_groq --retry-infra   # API: CORRECT
python -m veriloop posthoc-judge results/p5_nvidia --judge weak_ablation        # results/1116-114703_posthoc_full_judge
python -m veriloop golden-reference                                             # results/1116-115513_golden_reference
python -m veriloop repair-report results/p5_groq; python -m veriloop repair-compare results/p5_groq results/p5_nvidia --out results/p5_combined.md
```
**Results:** post-hoc full judge rejects 4 of 4 Gemma wrong fixes (testbench FAIL and `a_data_bit0` fails; 13 assertions checked; formal ran). Golden formal: 35/35 reference assertions PROVEN unbounded (fifo 8, rr_arbiter 14, uart_tx 13; 25 k-induction, 10 PDR; covers 11/11). gate sweep exact: 640 accepted (0 uncompilable), 20 rejected. gpt-oss weak judge 18/18 scored, 0/18 wrong [0-18%]; pooled wrong fixes 4/38 = 11% [4-24%]; Fisher p = 0.107. xsim evidence committed (`results/1116-114716_xsim_check`: 47/48, 32/48, 48/48).
**Code:** `veriloop/audit.py` (`posthoc_full_judge`, `golden_reference`), CLI `posthoc-judge`, `golden-reference`; `tests/test_audit.py`. The main-finding correction is in `results/HISTORY.md` 2026-11-16.

### 2026-11-16: V2_SPEC step A: pooled-sample (union) scoring (no API)

**Changed:** new `veriloop/union.py` (`union_report`, `union_sanity`, `run_union`), CLI `union-report <folder> [--sanity DESIGN MODEL]`, `tests/test_union.py` (3 tests).
**Command:** `python -m veriloop union-report results/1115-091512_rescore --sanity rr_arbiter groq:openai/gpt-oss-120b --sanity rr_arbiter nvidia:google/gemma-4-31b-it`
**Folder:** `results/1116-125120_union/`.
**Headline (held-out, route A, Wilson 95%):** union of all OK samples = best single sample everywhere: rr_arbiter gpt-oss 9/12 = 75% [47-91%], Gemma 7/12 = 58% [32-81%], both 9/12 = 75% [47-91%]; uart_tx gpt-oss (n = 2) 21/25 = 84% [65-94%], Gemma (n = 3) 84% [65-94%], both 84%. Never killed by any sample: uart_tx 4 (`SAH_005_L46`, `CRP_010_L46`, `AOR_003_L59`, `CRP_017_L59`), rr_arbiter 3 (`AOR_004_L34`, `CRP_008_L34`, `CRP_009_L34`, the reset value of the priority pointer).
**Sanity (A2):** real formal kill matrix on the concatenated properties: gpt-oss 9/12 and Gemma 7/12, both set-equal to the OR.

### 2026-11-16: V2_SPEC steps B and C: grammar v5 (ranged delays in consequents, helper registers) (no API)

**Changed:** `veriloop/sva_subset.py` (v5 parser, `Helper`, `parse_items`, `validate_helper`, `helper_ports`, `used_helpers`, compiler ORs over alternatives and emits helper regs), `refsem.py` (alternatives, `with_helpers`), `prompts.py` (`SUBSET_RULES_V5`), `gen_sva.py` (`grammar` argument, helpers through the gate / golden check / props file), `formal.py`, `judge.py`, `repair.py`, `union.py`, `xsim_check.py`, `__main__.py` (read through `parse_items`); probe files `designs/<d>/props/probe_v5.props`; tests `tests/test_v5_grammar.py` (38), `tests/test_v5_differential.py` (13).
**Commands:** `python -m pytest -q` ; `python -m veriloop xsim-check designs/<d> --mutants 15` for fifo, rr_arbiter, uart_tx.
**Results:** full suite 190 passed (was 139). Gate corpus: 640 accepted by v4 and v5 with byte-identical monitors (fifo 47, rr_arbiter 258, uart_tx 335), 20 rejected. xsim-check: `runs/fifo/1116-140248_xsimcheck`, `runs/rr_arbiter/1116-140434_xsimcheck`, `runs/uart_tx/1116-140636_xsimcheck`, each 16/16 identical, 0 false alarms. No API calls, no infrastructure errors.

### 2026-11-16: V2_SPEC step G: spec v2 worked examples (no API)

**Changed:** new `veriloop/spec_examples.py` (parser, Icarus testbench builder, runner), CLI `spec-examples <design> [--spec spec_v2.md]`; `generate_sva(spec_file=)`, `gen-sva --spec`, `campaign --spec` (recorded as `spec_file` / `spec_version`); `designs/rr_arbiter/spec_v2.md` (E1-E4), `designs/uart_tx/spec_v2.md` (E1-E3); `tests/test_spec_examples.py` (8 tests); `SUBSET_RULES_V5` width sentence.
**Commands:** `python -m veriloop spec-examples designs/rr_arbiter`, `... designs/uart_tx`; `python -m pytest -q tests/test_campaign_offline.py tests/test_llm_pipelines.py tests/test_truncation.py tests/test_v5_grammar.py tests/test_spec_examples.py tests/test_union.py`.
**Results:** 4/4 rr_arbiter and 3/3 uart_tx examples PASS on the reference; the flipped-bit example FAILS; 80 passed in that subset (full suite not re-run for G).

### 2026-11-16: V2_SPEC step D: per-requirement generation mode (no API)

**Changed:** `veriloop/gen_sva.py` (`split_requirements`, `mode`), `campaign.py` and `__main__.py` (`--mode`, recorded and checked on resume); `tests/test_per_requirement.py` (5 tests: split incl. sub-bullets and not the Examples section; 6 requirements -> 6 requests each with the full spec and its requirement text, merged; one TRUNCATED request -> TRUNCATED; provider error -> PROVIDER_ERROR; unknown mode refused).
**Results:** the 5 new tests pass; full-suite count is logged in WORKLOG. NVIDIA model list for H1 written to WORKLOG (no tokens used).

### 2026-11-16: V2_SPEC step F (route C) building blocks (no API)

**Changed:** new `veriloop/distinguish.py` (F1), `SVA_MUTANT` in `prompts.py` (F3), `refine_route_c` in `gen_sva.py` (F4), `tests/test_distinguish.py` (4 tests: table columns/ending/reference columns equal an independent reference simulation; no table for an equivalent design; scripted route C adds a killing property, drops a golden failure, never shows held-out ids or RTL; an infrastructure failure is not a model failure). Also `gen-sva`/`campaign --max-tokens`, `--timeout`, recorded in results (needed for the H smoke test).
**Rendered request for REVIEW GATE F:** `results/1116-1646_routec_render/request_1_gemma_uart_tx_s0.txt` (Gemma uart_tx sample 0, E0 v1 answers; 5 dev kills, survivors shown in batches of 3).

### 2026-11-16: V2_SPEC E1/E2: arm labels, v5 prompt version, dev-split check; estimate and commands for REVIEW GATE E (no v2 API call)

**Changed:** `prompts.py` (`PROMPT_VERSIONS`), `gen_sva.py` (`grammar`, `prompt_version` in every GenResult), `campaign.py` (`--arm`, `--grammar`, header fields, resume consistency, E4 dev kill matrix per design), `__main__.py`; test `test_campaign_arm_label_grammar_prompt_version_and_dev_check_are_recorded`. New `docs/E_GATE.md` (commands, per-arm requests/tokens/time, Groq day plan, **the Groq 8,000-token request cap problem for E2/E3**).

### 2026-11-16: Cerebras provider, request pacing, rate-limit logging and spend guard (no model call yet)

**Changed:** `veriloop/llm.py` (`cerebras` preset, `MIN_INTERVAL_S` pacing shared per provider, `rate_headers` in cassette entries), new `veriloop/spend.py` (ledger, cap $4, `SPEND_CAP`), `campaign.py` (`spend_usd` in `results.json`), `__main__.py` (`gen-sva --grammar`); `tests/test_spend_and_pacing.py` (6 tests against a local fake provider: preset, pacing, headers logged and key never written, ledger = tokens x price, guard sends nothing past the cap, unpriced providers unguarded).
**Check without tokens:** `list-models --provider cerebras` -> `gpt-oss-120b`, `qwen-3.8-27b` (the key works; it is read from the user-level `CEREBRAS_API_KEY`, this app's process does not inherit it until restarted, so Cerebras commands are run from PowerShell after loading it into the process, never echoed).

### 2026-11-16: full suite before the first v2 arm; route-C driver (no model call by the driver yet)

**Full suite:** `python -m pytest -q` = 217 passed (27 min), before the first arm.
**Built:** `veriloop/route_c.py` + CLI `route-c`, `tests/test_route_c_driver.py` (scripted client: only OK route-A samples are refined, held-out A and C are scored in one matrix, route B shown beside them, resume does not refine again). `_results_dir` collision fix.

### 2026-11-16: v2 arm E0b (gpt-oss-120b on Cerebras, grammar v4, spec v1, whole, `--feedback 3`) and arm E0 (Nemotron 3 Ultra on NVIDIA, grammar v4, spec v1, whole, reply budget 20,000)

**Commands:** `python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --feedback 3 --arm E0b --grammar v4 --spec spec.md --mode whole` and `python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E0 --grammar v4 --spec spec.md --mode whole --max-tokens 20000 --timeout 1800`.
**Folders:** `results/1116-222344_campaign` (E0b), `results/1116-222638_campaign` (E0). Started 22:23 / 22:27 IST, finished before 23:18 (E0) and about 23:44 (E0b). Key scan of both folders and the ledger: 0 hits.
**Held-out route A (sealed 12 arbiter / 25 uart_tx mutants), per sample; pooled intervals are too narrow because samples share the mutants:**

| arm / model | design | s0 | s1 | s2 | pooled (OK samples) | infra |
|---|---|---|---|---|---|---|
| E0b gpt-oss (Cerebras, 6,000) | rr_arbiter | 7/12 | 7/12 | TRUNCATED | 14/24 = 58% [39-76%] (n = 2) | 1 truncated |
| E0b gpt-oss (Cerebras, 6,000) | uart_tx | 21/25 | TRUNCATED | 7/25 | 28/50 = 56% [42-69%] (n = 2) | 1 truncated |
| E0 Nemotron (NVIDIA, 20,000) | rr_arbiter | 9/12 | 9/12 | 9/12 | 27/36 = 75% [59-86%] (n = 3) | 0 |
| E0 Nemotron (NVIDIA, 20,000) | uart_tx | 5/25 | 6/25 | 6/25 | 17/75 = 23% [15-33%] (n = 3) | 0 |

Reference properties kill 12/12 and 25/25; testbench alone 12/12 and 24/25. For comparison, v1 (Groq, same model, 6,000): arbiter 9/12, 7/12 per sample, uart_tx 21/25 in both OK samples.
**Route B (E0b only, `+feedback`, same first answers; reported separately, never the headline):** arbiter s0 9/12 (route A 7/12), s1 7/12 (7/12); uart_tx s0 21/25 (21/25), s2 23/25 (route A 7/25); pooled 16/24 = 67% [47-82%] and 44/50 = 88% [76-94%]. Resume numbers stay route A.
**Dev-split consistency check (E4, free):** E0b arbiter 8/12 (s0 and s1: held-out 7/12), uart_tx s0 16/19 (held-out 21/25), s2 5/19 (7/25); Nemotron arbiter 11/12 in all three samples (held-out 9/12), uart_tx 2/19, 6/19, 2/19 (held-out 5/25, 6/25, 6/25). Held-out and dev move together.
**Infrastructure:** E0b two answers TRUNCATED at the 6,000 budget (arbiter s2: 5,339 of 6,000 tokens hidden reasoning; uart_tx s1: 5,997); they are excluded, not retried (a retry at the same budget would likely truncate again; reported with the bound that the true rate lies between "excluded" and "counted as failed"). E0 Nemotron: 0 truncated, 0 provider errors, so the 20,000 budget removed truncation. No 429 on Cerebras; rate limits seen in the reply headers: 5 requests/minute, 150/hour, 2,400/day, 30,000 tokens/minute, 1M tokens/hour and day (remaining counters recorded in the cassettes).
**Kill-timing caveat (E0b uart_tx):** the held-out kill matrix ran while another campaign was using the machine: 39 checks within 2x of their limit and 6 PDR fall-backs; the survivors after a fall-back were CRP_010_L46, CRP_017_L59 and SAH_005_L46 (three of the four uart_tx mutants that no v1 sample ever killed). They may be kills on a quieter machine; not re-run.
**Requirement coverage (route A):** E0b arbiter s0 and s1 leave R5 and R6 unchecked, uart_tx s0 R4 and R6, s2 R3 and R4. Nemotron arbiter leaves R6 unchecked in two samples and nothing in s1; **Nemotron uart_tx leaves R2-R6 unchecked in every sample** (only 3-4 properties kept of 9-11 proposed, 0-2 failed golden).
**Spend (own ledger, tokens x $0.35/$0.75 per M):** E0b $0.0985 (running total $0.1096 with the smoke tests). Nemotron on NVIDIA is not priced here.
**Reviewer's look wanted on:** (1) the two truncations in E0b and what to do about them (re-draw at 6,000, or accept n = 2 for two cells); (2) E0b against v1's Groq numbers = the provider effect (same weights): arbiter s0/s1 7/12 vs 9/12 and 7/12, uart_tx 21/25 and 7/25 vs 21/25 and 21/25, with one sample each and a truncation per design, so no claim yet; (3) Nemotron kept only 3-4 uart_tx properties: not a budget problem (no truncation), so it looks like the model, which the third-model comparison should say plainly.

### 2026-11-17: gate fix, full suite and the offline replay of E0 (Nemotron) with the fixed gate (no API)

**Full suite:** `python -m pytest -q` = 224 passed (26m47s), run alone on the machine. Gate fix commit `e730a98` (rule, corpus rebuilt from all runs: before 1,035 accepted / 3 uncompilable, after 1,032 accepted / 0 uncompilable; HISTORY entry 2026-11-17).
**Command:** `python -m veriloop rescore results/1116-222638_campaign --route-a-all` (machine otherwise idle). **Folder:** `results/1117-104246_rescore` (E0 replayed route A; label `E0 (route A replay)`; dev matrix included).
**Result (held-out route A, per sample):** rr_arbiter unchanged 9/12, 9/12, 9/12 (27/36 = 75% [59-86%]); **uart_tx 2/25, 6/25, 2/25 (10/75 = 13% [7-23%]) against 5, 6, 6 of 25 (17/75 = 23%) before the replay.**
**Why the replayed uart_tx numbers fell instead of rising (read this before using them):** the three frame properties are now rejected at the gate (correct: they did not compile), but the replay rule keeps a recorded gate-fix answer only if the round's set of rejected labels is identical to the recording. With the frame
property added to the rejected set, the recorded fix rounds of samples 0 and 2 no longer match (`REPLAY_MISS: the rejected set differs from the recording`), so three properties that the model had CORRECTLY fixed in the original run (`a_r1_idle_tx` and `a_r1_idle`, both `->` outside parentheses; `a_r3_busy_rise`, a `$past` of an expression) are counted as
gate-rejected with no fix round. So 13% is a LOWER BOUND and it measures the replay rule, not the model. Neither number answers the question "what does Nemotron do on uart_tx with the fixed gate": that needs the gate-fix round to be asked again with the new error in it (3 small requests, one per uart_tx sample, only the gate's error messages go to the model,
exactly the pipeline's own step), after which the corrected frame property (the one with the right capture timing) gets a chance to be fixed to `$past(tx_data[0], 5)`. That is a new model answer, not a replay, so it is not done without the reviewer's/owner's go.
**Kill timing on an idle machine:** uart_tx 5 near-limit checks and 3 PDR fall-backs even with nothing else running (E0b's 39 / 6 were during a parallel campaign); arbiter 0 / 0. Not re-run.
**Not done:** E0c (gpt-oss at 20,000, alone) needs the owner's go; E1 not started.

### 2026-11-17 14:40 IST: E0 (Nemotron) route A with the fix round re-asked after the gate fix (reviewer ruling 13:40)

**Change:** `rescore --route-a-all --reask-fix` (new option; `_RouteAReplay(live=...)`; test added). Rounds the recording can answer are replayed; a gate-fix round it cannot answer is asked of the live model with only the current gate's error messages. Command: `python -m veriloop rescore results\1117-104246_rescore --route-a-all --reask-fix` (alone on the machine, NVIDIA key from the environment, timeout 1800). **Folder:** `results/1117-134226_rescore`, label "E0 (route A replay), fix round re-asked after the gate fix".
**Requests made:** exactly 3 (uart_tx s0, s1, s2, `sva_fix_1`; logged as `reasked (no_recording)` because the source rescore's cassette no longer held the old fix answers). rr_arbiter: all rounds replayed exactly (0 requests). First answers kept as recorded. No infrastructure errors.
**Result, held-out route A (sealed set, nothing tuned from it):** rr_arbiter 9/12 x3 (27/36 = 75% [59-86%], unchanged). **uart_tx 25/25, 25/25, 25/25 (75/75 = 100% [95-100%])**, including the 4 data-bit mutants no v1 sample ever killed. Dev kills (E4): uart_tx 19/19 in every sample; rr_arbiter 11/12 each, 12/12 combined. Kept asserts uart_tx 4, 5, 4. 3 golden checks near their limit (the three frame properties), 0 PDR fall-backs in kill matrices.
**All three numbers for uart_tx:** 23% (17/75, original, with our gate bug) -> 13% (10/75, replay lower bound, artifact of the label-set rule) -> **100% (75/75, fix round re-asked)**. Only the 13% -> 100% change is the model answering the gate's message ("write $past(tx_data[0], 5)"); the 23% was depressed by our bug. Caveats: 3 samples share the same 25 mutants (interval too narrow); the re-asked answers are new draws for one round; the three reported "run-to-run difference" rows in the changes table are those re-asked rounds.
**Commit:** see WORKLOG. Next: E0c (gpt-oss, Cerebras, 20,000), alone on the machine.

### 2026-11-17 15:58 IST: E0c, gpt-oss-120b on Cerebras, reply budget 20,000, baseline arm (grammar v4, spec.md, whole, `--feedback 3`)
**Command:** `python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --feedback 3 --arm E0c --grammar v4 --spec spec.md --mode whole --max-tokens 20000` (alone on the machine; kill-mode PDR limit 600 s, stated in the report header). **Folder:** `results/1117-143737_campaign`; dev matrices `runs/*/1117-*_campaign_dev`.
**Held-out route A (headline), per sample:** rr_arbiter 7/12, 9/12, 7/12 (pooled 23/36 = 64% [48-78%]); uart_tx 6/25, 21/25, 25/25 (pooled 52/75 = 69% [58-79%]). Samples share mutants: intervals too narrow; spread between samples is large (uart_tx s0 6/25 vs s2 25/25).
**Route B (separate, same first answers):** rr_arbiter 9/12 x3 (27/36 = 75%); uart_tx 21/25, 21/25, 25/25 (67/75 = 89%).
**Dev kills (E4), route A:** uart_tx 2/19, 15/19, 18/19; rr_arbiter 8/12, 11/12, 8/12.
**Infrastructure:** 0 truncated replies (E0b had 2 of 6 at 6,000), 0 provider errors. Spend: ledger now $0.2103 (E0c about $0.10). Timing: arbiter 0 near-limit, uart_tx 1 golden near-limit (a_r5_tx_timing), 0 PDR fall-backs in kill checks.
**Reading:** with the budget confound removed, E0c route A is 64% / 69%, against E0b (6,000) and v1 Groq; and uart_tx s2 killed all 25 incl. the data-bit mutants, so those four are not systematically unreachable for gpt-oss either (the v1 "nested kill sets" finding holds only for v1 prompts/provider). Provider-effect comparison (v1 vs E0c) and E0b vs E0c are for the reviewer. E1 not started.

### 2026-11-17 18:50 IST: E1, Nemotron 3 Ultra on NVIDIA (grammar v5 + helpers/ranges, prompt v5, spec.md, whole, route A only)
**Command:** `python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E1 --grammar v5 --spec spec.md --mode whole --max-tokens 20000 --timeout 1800` (alone on the machine, kill-mode PDR limit 600 s). **Folder:** `results/1117-171531_campaign` (run 17:15-18:49); dev matrices in `runs/*/1117-*_campaign_dev`.
**Held-out route A, per sample:** rr_arbiter 7/12, 7/12, 7/12 (pooled 21/36 = 58% [42-73%]); uart_tx 5/25, 25/25, 25/25 (pooled 55/75 = 73% [62-82%]). Compare Nemotron E0 (fix round re-asked): arbiter 27/36 = 75%, uart_tx 75/75. Samples share mutants (intervals too narrow).
**Dev kills (E4):** rr_arbiter 8/12 x3; uart_tx 2/19, 19/19, 19/19.
**Use of the new grammar:** every uart_tx sample wrote 1 helper register; no `##[M:N]` range in any sample; no helper in any arbiter sample. Gate-rejected on first try: arbiter s0 6, all others 0. Kept asserts: arbiter 6, 5, 5; uart_tx 3, 8, 17.
**Infrastructure:** 0 truncations, 0 provider errors. Timing: arbiter 0 near-limit; uart_tx 1 golden near-limit (a_r5_tx_frame), 0 PDR fall-backs.
**Reading (provisional, single arm):** E1 is not better than E0 for Nemotron on these numbers: arbiter 58% vs 75% (7/12 vs 9/12 per sample), uart_tx 73% vs 100%; the uart_tx weak sample (s0: 3 kept asserts) drives the gap. v5 changes the prompt (new rules text), so differences may be sample variance or prompt effects; not separable with one arm. The arbiter's 3 line-34 mutants (reset pointer) stay unkilled in all three samples at 7/12 (which 2 more were killed at E0 not yet analysed). Nothing tuned from held-out results.
**Not done:** which mutants differ E0 vs E1 (E5 analysis); gpt-oss E1 (needs the owner's go); stop here for the reviewer's look.

### 2026-11-17 21:05 IST: E1, gpt-oss-120b on Cerebras (grammar v5 + helpers/ranges, prompt v5, spec.md, whole, route A only, budget 20,000)
**Command:** `python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E1 --grammar v5 --spec spec.md --mode whole --max-tokens 20000` (alone on the machine, kill-mode PDR limit 600 s). **Folder:** `results/1117-200209_campaign`.
**Held-out route A, per sample:** rr_arbiter 7/12, 9/12, 7/12 (pooled 23/36 = 64% [48-78%]); uart_tx 6/25, 18/25, 22/25 (pooled 46/75 = 61% [50-72%]). **E0c (same model, budget, provider; v4):** arbiter 23/36 = 64% (7, 9, 7), uart_tx 52/75 = 69% (6, 21, 25). Samples share mutants, so intervals are too narrow.
**Dev kills (E4):** rr_arbiter 8/12, 11/12, 8/12; uart_tx 1/19, 14/19, 16/19 (E0c: 8, 11, 8 and 2, 15, 18).
**Diagnostic (no held-out use), as recorded in each sample's result:** kept / gate-dropped after fixes / golden-failed (contradict reference) / tool errors; arbiter s0 8/0/9/0, s1 12/0/4/0, s2 8/0/17/0; uart_tx s0 6/0/4/0, s1 4/1/11/0, s2 14/1/4/0. Helpers used: uart_tx s1 and s2 (1 each), none in arbiter; ranges: uart_tx s2 wrote 10 range properties, none elsewhere.
**Infrastructure:** 0 truncations, 0 provider errors; 0 near-limit checks, 0 PDR fall-backs. Cerebras spend: ledger $0.2489 (E1 about $0.04).
**Reading (provisional):** for gpt-oss E1 equals E0c on the arbiter (identical 23/36) and is slightly lower on uart_tx (46 vs 52 of 75), well inside sample spread; v5 did not help gpt-oss either. The 4 uart_tx data-bit mutants: not analysed (E5). Nothing tuned from held-out; E2 as planned after the reviewer's look.

### 2026-11-18 09:20 IST: E2, Nemotron 3 Ultra on NVIDIA (grammar v5, prompt v5, spec_v2.md = spec + worked examples, whole mode, route A only, budget 20,000)
**Command:** `python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000 --timeout 1800` (alone on the machine; kill-mode PDR limit 600 s). **Folder:** `results/1117-215857_campaign` (started 21:59 on 11-17).
**Held-out route A, per sample:** rr_arbiter 11/12, 7/12, 2/12 (pooled 20/36 = 56% [40-70%]); uart_tx 25/25, 22/25, 25/25 (pooled 72/75 = 96% [89-99%]). Nemotron E1: arbiter 21/36 (7,7,7), uart_tx 55/75 (5,25,25); E0 (fix round re-asked): 27/36 and 75/75. Samples share mutants (intervals too narrow); the arbiter spread (11/12 to 2/12) is large.
**Dev kills (E4):** rr_arbiter 11/12, 8/12, 4/12; uart_tx 18/19, 18/19, 19/19.
**Diagnostic (no held-out use):** kept / gate-dropped after fixes / golden-failed / tool errors: arbiter s0 9/0/7/0, s1 5/0/5/0, s2 2/1/4/0; uart_tx s0 4/0/1/0, s1 15/0/1/0, s2 15/0/0/0. Helpers: arbiter s0 (1), uart_tx all three (1 each); no ranges anywhere.
**Infrastructure:** 0 truncations, 0 provider errors; uart_tx kill checks 3 near limit, 0 PDR fall-backs; 1 golden near limit (a_r5_frame).
**Reading (provisional):** spec examples did not lift Nemotron on average (arbiter 56%, uart_tx 96% vs E1 58%/73%, E0 75%/100%); uart_tx s0 recovered (5 -> 25) and arbiter s0 reached 11/12, the best arbiter sample of any arm so far, but arbiter s2 fell to 2/12 (2 kept asserts). Whether the arbiter line-34 mutants were killed in s0 is for E5. Nothing tuned from held-out.

### 2026-11-18 10:10 IST: audit of old kill matrices at 600 s (offline, no API)
**Command:** `python -m veriloop.killaudit` (alone on the machine). **Folder:** `results/1118-091913_killaudit`; new matrices `runs/uart_tx/1118-09*_killaudit600`. 5 old matrices had survivors after a fall-back (1 held-out, 4 dev, all uart_tx); **0 outcomes changed** at 600 s; 1 PDR still fell back in one dev re-run (SAH_001_L25, spec-gap mutant). Details in HISTORY 2026-11-18. No change to any reported number.

### 2026-11-18 11:22 IST: E2, gpt-oss-120b on Cerebras (grammar v5, prompt v5, spec_v2.md, whole, route A only, budget 20,000)
**Command:** `python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000` (alone on the machine, kill-mode PDR limit 600 s). **Folder:** `results/1118-101140_campaign`.
**Held-out route A, per sample:** rr_arbiter 3/12, 9/12, 7/12 (pooled 19/36 = 53% [37-68%]); uart_tx 19/25, 25/25, 25/25 (pooled 69/75 = 92% [84-96%]). gpt-oss E1: arbiter 23/36 (7,9,7), uart_tx 46/75 (6,18,22); E0c: 23/36 and 52/75 (6,21,25). Samples share mutants (intervals too narrow); the arbiter spread (3/12 to 9/12) is wide.
**Dev kills (E4):** rr_arbiter 3/12, 11/12, 8/12; uart_tx 16/19, 18/19, 18/19.
**Diagnostic (no held-out use):** kept / gate-dropped after fixes / golden-failed / tool errors: arbiter s0 5/0/8/0, s1 7/0/3/0, s2 4/0/8/0; uart_tx s0 13/0/2/0, s1 17/2/2/0, s2 14/0/2/0. Helpers: arbiter s1 (1), uart_tx all three (1 each). Ranges: arbiter s1 4, uart_tx s0 10, s1 13.
**Infrastructure:** 0 truncations, 0 provider errors; 0 near-limit, 0 PDR fall-backs. Cerebras ledger $0.3024 (E2 about $0.05).
**Reading (provisional):** for gpt-oss, spec_v2 examples lifted uart_tx clearly (46 -> 69 of 75; all three samples now kill most or all of the data-bit mutants; E0c had 52) while the arbiter did not (23 -> 19 of 36; s0 fell to 3/12 with 8 golden-failed of 13). Same pattern as Nemotron (uart_tx up, arbiter flat or down). Arbiter line-34 mutants: not yet checked (E5). Nothing tuned from held-out.

### 2026-11-19: V3 steps S and U run offline (term splitting; union of k)
**Commands:** `python -m veriloop rescore <folder> --split-terms` for E0c, E0 re-ask, E1 gpt-oss, E1 Nemotron, E2 gpt-oss, E2 Nemotron, v1 (one after another, alone, no API); then `python -m veriloop union-report` on each split folder.
**Folders:** `results/1118-153225_split`, `1118-162939_split`, `1118-170015_split`, `1118-185057_split`, `1118-202111_split`, `1118-220624_split`, `1119-000410_split`; union folders `results/1119-0220*_union` to `1119-0225*_union` (the first pass lost one name to a same-minute clash; re-run later).
**Held-out pooled, route A -> + split:** uart_tx v1 91 -> 102 of 125; E0c 52 -> 52; E0 re-ask 75 -> 75; E1 gpt-oss 46 -> 62; E1 Nemotron 55 -> 72; E2 gpt-oss 69 -> 69; E2 Nemotron 72 -> 72 (of 75). rr_arbiter: unchanged everywhere. Infrastructure errors: 0 (no API used).
**Union of 3 (uart_tx):** 100%, 100%, 100%, 88% (E1 gpt-oss, same with split), 100%, 100%; arbiter 58-92% (unchanged by split). See HISTORY 2026-11-19.

### 2026-11-19: V3 step D built (example oracle and route D); no model run
**Commands:** `python -m veriloop oracle-audit results\1118-101140_campaign results\1117-215857_campaign results\1117-200209_campaign results\1117-171531_campaign` -> `results/1119-100458_oracle_audit`; `python -m veriloop route-d-render results\1118-101140_campaign` -> `results/1119-100916_routed`; same for `results\1117-215857_campaign` -> `results/1119-101026_routed`.
**Numbers:** oracle soundness 0 of 206 proven properties fail an example; recall 40 of 109 golden-failed asserts. Properties failing an example per sample (E2): gpt-oss arbiter 3, 0, 4; uart_tx 2, 1, 1; Nemotron arbiter 1, 1, 0; uart_tx 1, 1, 0. `tests/test_route_d.py`: 13 passed. Full suite: see WORKLOG. Infrastructure errors: 0 (no API).

### 2026-11-19: V3 M2 and the route-D driver (no model run)
**Commands:** `python -m veriloop indicators results\1117-143737_campaign results\1117-134226_rescore results\1117-200209_campaign results\1117-171531_campaign results\1118-101140_campaign results\1117-215857_campaign` -> `results/1119-105521_indicators`. Tests: `tests/test_route_d.py`, `test_route_d_driver.py`, `test_indicators.py` (17 passed); the full suite was last run at step D (243 passed) and is run again before the first paid run.
**Indicators (dev only):** uart_tx data path captured 2/3, 3/3, 2/3, 2/3, 3/3, 3/3 (E0c gpt-oss, E0 Nemotron, E1 gpt-oss, E1 Nemotron, E2 gpt-oss, E2 Nemotron); rr_arbiter reset priority 0/3 except E2 Nemotron 1/3.

### 2026-11-19 14:15: R2 step 1, E2more gpt-oss (arm E2more, grammar v5, spec_v2, 5 samples, route A only)
Command: python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 5 --no-repair --arm E2more --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000
Folder: results/1119-120251_campaign. Held-out pooled: rr_arbiter 35/60 = 58% [46-70%]; uart_tx 94/125 = 75% [67-82%]. Infra errors 0. Dev indicators: uart_tx 4/5, rr_arbiter 0/5. Spend total $0.376.

### 2026-11-19 17:26: R2 step 2, term-split rescore of E2more gpt-oss
Command: python -m veriloop rescore results\1119-120251_campaign --split-terms. Folder: results/1119-141522_split. No change in any held-out/dev kill count (pooled rr_arbiter 35/60, uart_tx 94/125); 0 infra errors.

### 2026-11-19 23:56: R2 step 3, route D on 8 gpt-oss samples (arm D, 2 rounds, batch 5)
Command: python -m veriloop route-d results\1118-101140_campaign results\1119-120251_campaign --models cerebras:gpt-oss-120b --arm D --max-tokens 20000. Folder: results/1119-172642_routed_run.
Held-out pooled (8 samples): rr_arbiter A 54/96 -> D 58/96 (60% [50-70%]); uart_tx A 163/200 (82%) -> D 191/200 (96% [92-98%]); split adds nothing. Infra 1 truncation. Spend $0.445. Route D reported separately from route A.

### 2026-11-20 02:07: R2 step 4, E2more Nemotron (arm E2more, grammar v5, spec_v2, 5 samples, route A)
Folder: results/1119-235635_campaign. Held-out pooled: rr_arbiter 17/36 = 47% [32-63%] (3 of 5 samples; 2 truncated = infra); uart_tx 100/125 = 80% [72-86%]. 

### 2026-11-20 04:22: R2 step 5, term-split rescore of E2more Nemotron
Command: python -m veriloop rescore results\1119-235635_campaign --split-terms. Folder: results/1120-020745_split. uart_tx pooled held-out 100/125 -> 116/125 (93%) with split (s3: 6/25 -> 22/25); rr_arbiter 17/36 unchanged. Infra 0.

### 2026-11-20 10:11: R2 step 6, route D on 8 Nemotron samples; indicators alias fix
Command: python -m veriloop route-d results\1117-215857_campaign results\1119-235635_campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --arm D --max-tokens 20000 --timeout 1800. Folder: results/1120-042241_routed_run. Held-out: uart_tx A 172/200 (86%) -> D 200/200 (100%); rr_arbiter (6 samples) A 37/72 (51%) -> D 48/72 (67%). Infra 0. Indicators (results/1120-101044_indicators): see WORKLOG. veriloop/indicators.py: resolve aliases.

### 2026-11-20 12:02: R3 summary (offline)
Command: python -m veriloop v3-summary --routed ... --splits ... Folder: results/1120-120216_v3_summary. Pooled held-out: uart_tx gpt-oss A 82% -> D 96%, Nemotron A 86% -> D 100%; rr_arbiter gpt-oss A 56% -> D 60%, Nemotron A 51% -> D 67% (n = 8; arbiter Nemotron n = 6). Union of k: uart_tx 25/25 everywhere; arbiter gpt-oss 9/12, Nemotron A 11/12 -> D 12/12. Infra: 2 Nemotron arbiter truncations, 1 gpt-oss route-D truncation.

### 2026-11-24 00:05 IST: APB A3/A4: route D (gpt-oss) and indicators
Commands: route-d results\1123-213337_campaign --models cerebras:gpt-oss-120b --arm D --max-tokens 20000; indicators; v3-summary.
Folders: results/1123-230147_routed_run, results/1124-000533_indicators, results/1124-000534_v3_summary.
Held-out pooled (8 samples): route A 79/344 = 23% [19-28%]; route D 102/344 = 30% [25-35%]; D+split 30%. Infra errors 0. Indicator 0/8 (A) vs 1/8 (D).

### 2026-11-24 06:23 IST: APB B1/B2: Nemotron SVA campaign and split
Folders: results/1124-000551_campaign, results/1124-032552_split. Held-out pooled route A 147/301 = 49% [43-54%] (7 samples; s5 truncated, infra); split 148/301 (1-mutant recount difference, PDR near limit). Tests not re-run.

### 2026-11-24 10:02 IST: APB B3/B4: Nemotron route D and indicators
Folders: results/1124-062326_routed_run, results/1124-100155_indicators, results/1124-100155_v3_summary. Held-out pooled (7): route A 148/301 = 49%; route D 154/301 = 51% [46-57%]; D+split same. Infra 1 (truncated route-D reply, s6). Indicator 6/7 both routes.

### 2026-11-24 10:26 IST: APB C1: gpt-oss repair
Folder results/q2_cerebras. Full judge 11/14 = 79% [52-92%]; weak judge 10/10 = 100% [72-100%]; 0 PLAUSIBLE_INCORRECT; 0 infra/truncated. Unsolved: RB_APB_1, RB_APB_3, RB_APB_5.

### 2026-11-24 11:47 IST: APB C2: Nemotron repair
Folder results/q2_nvidia. Full judge 11/14 lower bound = 79% (upper 11/11); weak judge 10/10; 3 truncated (RB_APB_4/5/8), 0 PLAUSIBLE_INCORRECT, 0 provider errors.

### 2026-11-27 15:22 IST: APB helper-cap sensitivity (offline; not the grammar used, never the headline)
Command: `python -m veriloop helper-cap results\1123-213337_campaign results\1124-000551_campaign --cap 8`. Folder results/1127-114001_helpercap
(kill matrices runs/apb_timer/1127-114022_hcap, 1127-114200_hcap; 0 INVALID). 5 samples with cap drops; 24 items passed the raised-cap gate, 6 proven
(gpt-oss 3 covers; Nemotron 2 asserts + 1 cover), 16 FAILED, 2 vacuous. Held-out with cap 8: gpt-oss 79/344 = 23% [19-28%], Nemotron 147/301 = 49% [43-54%],
both unchanged from route A. Runs 1-4 discarded (tool bugs, path limit, cut texts, power outage; see WORKLOG). Tests: 269 passed.

### 2026-12-01 17:24 IST: worked example for the onboarding guide (examples/updown_counter; not a benchmark, no reported number)
Commands: `check`, `sim --seed 7`, `formal`, `mutants --build`, `killmatrix --split heldout` on `examples/updown_counter`, and
`python -m examples.gate_check` (grammar v5 gate). Results: 10 properties accepted; sim PASS 40004 checks; 7/7 asserts PROVEN,
all covers reached; 23 valid mutants (dev 10, held-out 13), 2 stillborn; held-out tb 13/13 = 100% [77-100%], ref_props 13/13
= 100% [77-100%]; 0 invalid, 0 infrastructure errors. Run folders runs/updown_counter/ (not committed). Guide: docs/ADDING_A_DESIGN.md.

### 2026-12-01 17:53 IST: CI fix: recorded kill matrices found portably (code change, no number changed)
Change: `evidence.resolve_recorded` (recorded absolute run path -> `<repo>/runs/<design>/<folder>` when missing), used by
`indicators.folder_indicators`; the two dev kill matrices `tests/test_indicators.py` needs are committed (JSON only); CI
timeout 60 min. Commit 3139e4a. Fresh clone, clean venv, original folder hidden: 270 passed (269 + the new fallback test),
0 skipped, 22.4 min. CI benchmark loop in the clone (PowerShell): 4 checks + 4 sims PASS. No results folder written.
