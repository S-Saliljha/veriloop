# VeriLoop: résumé numbers (FROZEN v1, 2026-11-16, commit `481c301`)

**Frozen.** The numbers below are as of commit `481c301` (the audit and results folders they cite are committed there or earlier). From now on any change to a number needs a dated entry in `results/HISTORY.md` first. Phase 2 (the APB timer) is optional and starts only if the owner asks.

**Rule for this file.** Every number below comes from a committed results folder or committed file named beside it,
with n and a 95% Wilson interval where it is a rate. Nothing here is quoted from memory. If a number cannot be
traced to a committed source it is in section 8, not in a claim. The file replaces the earlier template (kept in git
history) whose placeholders are now filled or removed.

**How to read the rates.**
* Route A (no feedback) is the headline for assertion generation. Route B (counterexample feedback) is separate.
* Infrastructure failures (provider errors, cut-off replies, tool errors) are never counted as model failures. Where a
  cut-off reply could matter, an upper and a lower bound are given.
* n is stated each time: "samples" (one model answer) or "case-runs" (one repair case under one judge, one run).
* Pooled kill rates add up kills over several samples against the same mutants. The mutants are shared, so those
  trials are not independent and the intervals are **narrower than the real uncertainty**.

---

## 1. The environment under test (what the models are measured against)

Three designs (FIFO, round-robin arbiter, UART transmitter), each with a spec, a hand-written testbench, hand-written
reference properties (35 assertions: 8 + 14 + 13, counted from `designs/*/props/*.props`), and a mutation set split
into dev and sealed held-out mutants. Source: `results/1114-122014_baseline` (report.md, results.json), re-run after the
last testbench fix; identical to the first baseline `results/baseline_20261113_045912`.

| Design | Valid mutants (dev / held-out) | Equivalent (excluded) | Testbench, all valid | Reference properties, all valid | Ablated properties (weak), all valid |
|---|---|---|---|---|---|
| fifo | 33 (16 / 17) | 0 | 33/33 = 100% [90-100%] | 33/33 = 100% [90-100%] | control_only 20/33 = 61% [44-75%] |
| rr_arbiter | 24 (12 / 12) | 2 | 24/24 = 100% [86-100%] | 24/24 = 100% [86-100%] | safety_only 8/24 = 33% [18-53%] |
| uart_tx | 44 (19 / 25) | 4 | 43/44 = 98% [88-100%] | 43/44 = 98% [88-100%] | no_data 37/44 = 84% [71-92%] |

Held-out only (the scored split; same file): fifo TB 17/17 [82-100%], reference 17/17 [82-100%], ablation 8/17 = 47%
[26-69%]; rr_arbiter TB 12/12 [76-100%], reference 12/12 [76-100%], ablation 3/12 = 25% [9-53%]; uart_tx TB 24/25 = 96%
[80-99%], reference 25/25 [87-100%], ablation 21/25 = 84% [65-94%]. Held-out seals (first 12 hex digits): fifo `ec904d074a89`,
rr_arbiter `a2364b97f8c3`, uart_tx `553e38db6a22`. Equivalent mutants were removed by formal equivalence checking
before scoring.

Known holes in the reference environment (kept, not patched, because patching after seeing them would make the held-out
score non-blind): uart_tx testbench misses `CRP_001_L26` (no check during reset); the reference properties miss
`SAH_001_L25` (disabled during reset). Source: `docs/JUDGE_ESCAPES.md`, `results/HISTORY.md` 2026-11-13.

## 2. Soundness of the judge (found by checking the checker)

| Check | Result | Source |
|---|---|---|
| Gate sweep: every property the gate ever accepted (660 distinct, from all runs) must compile to a monitor Yosys reads | **Before the fix, 24/660 = 4% [2-5%] did not compile** (all rr_arbiter: 4 with `->`, 20 with sequences mixed into `\|\|`/`&&`). **After the fix the gate accepts 640 of the 660 and 0 of those 640 fail to compile**; the other 20 (the sequence-mixing ones) are now rejected at the gate with a message that teaches the allowed idiom | `tests/data/gate_corpus/*.props`, `tests/test_gate_corpus.py`, `results/HISTORY.md` 2026-11-14 |
| Compiled monitor (Icarus) against native SVA (Vivado XSim), golden RTL + 15 mutants per design, same testbench and seed | first run 47/48 identical = 98% [89-100%], 0 false alarms; the one difference was X handling (fixed); **after the fixes 48/48 identical = 100% [93-100%], 0 false alarms** | `results/1116-114716_xsim_check` (per-case results of all three stages, 47/48, 32/48 during the reset race, 48/48), `docs/ITERATIONS.md` 2026-11-14 |
| Golden formal (current judge, golden PDR limit 600 s) on the reference properties | **all 35 reference assertions PROVEN (unbounded)**: fifo 8/8, rr_arbiter 14/14, uart_tx 13/13 (25 closed by k-induction, 10 by PDR); 11/11 covers reached; no check within 2x of its time limit (slowest assertion 57 s) | `results/1116-115513_golden_reference` (golden.md, golden.json) |
| Compiler against an independent Python reference semantics | random properties (5 seeds x 30) plus implication and X-handling cases | `tests/test_monitor_differential.py` |
| Whole test suite | **136 passed, 0 failed** | `docs/WORKLOG.md` (full-suite entry, 2026-11-16, 906 s) |

Faults in my own tooling, each found by checking and fixed with a dated entry (`results/HISTORY.md`): the gate accepted
properties the compiler could not compile (above); the monitor let unknown (X) values pass silently in simulation, which
exposed a time-0 reset race in all three testbenches (baseline re-run identical afterwards); a formal proof that needs
120.3 s was cut off by a 120 s limit, so a correct property was set aside depending on CPU load (golden limit now 600 s);
the first route-B accounting counted network and rate-limit failures as model failures; a relative output path made every
simulation inconclusive in the first repair pilot (found before any result was recorded); a reply cut off by the token
budget was scored as a model failure (next section).

## 3. LLM assertion generation (route A, held-out mutants)

Models: gpt-oss-120b (Groq), gemma-4-31b-it (NVIDIA). Prompt v4, temperature 0.3, 3 samples per model per design
(gpt-oss uart_tx: 2, see below). The properties are generated from the spec only; each is checked against the reference
and only properties **proven** on it are scored. Source: `results/1115-091512_rescore` (report.md, results.json); the
original campaign is `results/1113-204019_campaign` and the gate-fix replay is `results/1114-102431_rescore` (identical
route-A rates).

| Design | Model | Samples | Pooled held-out kill rate | Per sample | With the testbench added |
|---|---|---|---|---|---|
| rr_arbiter | gpt-oss-120b | 3 | 21/36 = 58% [42-73%] | 75%, 25%, 75% | 12/12 in every sample |
| rr_arbiter | gemma-4-31b-it | 3 | 21/36 = 58% [42-73%] | 58%, 58%, 58% | 12/12 in every sample |
| uart_tx | gpt-oss-120b | **2** | 42/50 = 84% [71-92%] | 84%, 84% | 25/25 |
| uart_tx | gemma-4-31b-it | 3 | 49/75 = 65% [54-75%] | 28%, 84%, 84% | 25/25 |

References for the same mutants: rr_arbiter reference properties 12/12, testbench 12/12; uart_tx reference 25/25,
testbench 24/25.

* **A cut-off reply was scored as a model result, and was caught.** gpt-oss uart_tx sample 0 hit the 6,000-token reply
  budget (3,107 of them hidden reasoning), was scored 6/25 = 24% [11-43%], and was pooled. It is now excluded as
  infrastructure; the pooled rate went from 48/75 = 64% [53-74%] to 42/50 = 84% [71-92%], and the "24% vs 84%
  variance" for that model was partly this. Gemma's 28% sample was not truncated, so its variance is real. A scan of all
  93 recorded replies in two campaign folders found exactly this one cut-off. Source: `results/HISTORY.md` 2026-11-15.
* **Sample-to-sample variance is large** (rr_arbiter gpt-oss 25% to 75%; Gemma uart_tx 28% to 84%); the two models are
  not distinguishable from these data (overlapping intervals, shared mutants, n = 2-3 samples).
* **A mistake both models make:** every uart_tx sample puts the wrong `$past` depth along the 8 data-bit properties (a
  value captured at acceptance is used at later steps), so those properties fail on the reference and are dropped. They
  cost exactly 4 held-out mutants (`SAH_005_L46`, `CRP_010_L46`, `AOR_003_L59`, `CRP_017_L59`) that no LLM sample kills;
  each good sample stops at 21/25. Three rounds of counterexample feedback did not fix it. Source: `results/HISTORY.md`
  2026-11-14/15. No prompt was changed in response (it would need a new, separately labelled campaign).
* **Route B (counterexample feedback), reported separately, not the headline.** Pooled over samples whose feedback requests
  all got an answer: rr_arbiter 27/36 = 75% [59-86%] for both models; uart_tx Gemma 44/50 = 88% [76-94%] (n = 2 samples);
  gpt-oss uart_tx has no complete sample (a lower bound of 21/25 for one sample). Route B uses reference-derived
  counterexamples, so it leaks some of the reference's behaviour into the properties. Source: same report.md.

## 4. LLM RTL repair (graded by formal equivalence; the model never sees the grade)

**Design of the experiment (all frozen before any model call).** 19 hand-written realistic bugs (fifo 6, rr_arbiter 6,
uart_tx 7; 13 single-line, 6 multi-line by measured diff), hashed on line-ending-normalised text, plus 6 dev-split mutants
per design (never held-out). Two visible judges: **full** (testbench + all reference properties) and **weak** (the design's
ablation property set, formal only, no testbench; chosen before any bug existed). A case runs under a judge only if the
buggy design fails that judge at the start. Candidates that pass the visible judge are graded by formal equivalence with
the reference: CORRECT, PLAUSIBLE_INCORRECT (passes but is different), or RESET_ONLY_DIFFERENCE. Repair prompt r2
(standalone retries), 3 attempts, reply budget 4,800 tokens for both models, one run per case. Sources:
`designs/*/repair_plan.json` (plan seals fifo `e7de908023ba8904`, rr_arbiter `2730b6d6ebc67f73`, uart_tx
`ec29c529c2245281`), `designs/*/bugs/bugs.json` (bug seals `44e2726273a943b4`, `5b78a08cb16f99ab`, `b6d60c2591b5e143`).

**The weak judge cannot see 17 of the 37 bugs.** Of the 37 repair cases, **17 pass the weak judge from the start**, so they
never reach repair: 17/37 = 46% [31-62%]; realistic bugs 11/19 = 58% [36-77%]; dev mutants 6/18 = 33% [16-56%] (the last
two intervals overlap: suggestive, not significant). Source: the plans above, `results/HISTORY.md` 2026-11-15.

**Results** (n = case-runs; "upper/lower" = cut-off replies excluded / counted as failures; provider errors excluded from
both). Sources: `results/p5_groq/report.md`, `results/p5_nvidia/report.md`, `results/p5_combined.md`.

| Judge | Model | Scored | Solved, upper / lower | Passed the visible judge | **Plausible but wrong** |
|---|---|---|---|---|---|
| full | gpt-oss-120b | 31 | 30/31 = 97% [84-99%] / 30/37 = 81% [66-91%] | 30 | 0/30 = 0% [0-11%] |
| full | gemma-4-31b-it | 37 | 36/37 = 97% [86-100%] (no cut-off) | 36 | 0/36 = 0% [0-10%] |
| weak | gpt-oss-120b | 18 | 18/18 = 100% [82-100%] / 18/19 = 95% [75-99%] | 18 | 0/18 = 0% [0-18%] |
| weak | gemma-4-31b-it | 20 | 16/20 = 80% [58-92%] (no cut-off) | 20 | **4/20 = 20% [8-42%]** |

* **Where the problems are.** fifo and rr_arbiter were solved in every scored case-run by both models. All cut-off replies
  and each model's single full-judge failure (gpt-oss `RB_UART_4`, Gemma `RB_UART_7`) are uart_tx; the only provider error
  outside uart_tx (one HTTP 504, Gemma rr_arbiter `CRP_005_L24`) had no model reply and was re-run and solved. gpt-oss's 7
  cut-off replies (all uart_tx, after 4.4-4.8k hidden-reasoning tokens) hit the hardest cases, so its upper bound flatters it;
  the lower bound is the safe reading. The identical request used 751 reasoning tokens in a pilot and was cut off at
  4,798 in the campaign: reasoning length varies a great deal between runs.
* **The wrong fixes are one mistake, hand-checked.** All 4 of Gemma's weak-judge wrong fixes (uart_tx `AOR_004_L62`,
  `AOR_005_L70`, `ROR_004_L54`, `RB_UART_7`) repaired the real bug and also changed `tx <= shreg[0]` to `tx <= tx_data[0]`
  (the first data bit follows the live input instead of the byte latched at acceptance, breaking R2), with a comment
  claiming `shreg` "updates at the same edge". The weak judge has no data-bit properties and no testbench, so it cannot
  see this. A post-hoc check (after the campaign, not part of it) ran the FULL judge on all 4 candidates: the testbench FAILS and
  the reference property `a_data_bit0` fails formally on each (13 assertions checked per candidate; the formal run is confirmed to
  have run), so **the full judge rejects 4 of 4**. Source: `results/1116-114703_posthoc_full_judge`.
* **Gemma 4/20 against gpt-oss 0/18 is suggestive, not significant** (Fisher exact p = 0.11; pooled 4/38 = 11% [4-24%]), and the
  models differ in provider, tokenizer and hidden reasoning, and gpt-oss has 2 unscored weak-judge uart_tx case-runs (1 cut off,
  1 provider error). Do not present it as
  "Gemma is worse".
* **What the data show: weak verification fails in both ways.** (a) Silence: 17 of 37 bugs never reach repair under the weak
  judge (46% [31-62%]). (b) Regressions: a model fixed the reported bug and introduced a new one the weak checks cannot see
  (Gemma 4/20 = 20% [8-42%], gpt-oss 0/18 [0-18%], pooled 4/38 = 11% [4-24%]; the difference between the models is not
  significant). Under the full judge neither model produced a wrong fix in 66 visible passes (0/66 = 0% [0-6%]). The earlier
  wording "the danger is not accepting bad fixes" is withdrawn (`results/HISTORY.md` 2026-11-16).
* **A pattern across two models and three places** (not a claim about cause): data captured when a request is accepted versus
  read live later: the SVA `$past`-depth mistake (4 mutants), gpt-oss's only genuine failure `RB_UART_4`, and all four of
  Gemma's wrong fixes.
* gpt-oss: one weak-judge uart_tx case-run remains unresolved: `RB_UART_7` had a real failed first attempt and a later
  provider error, and was not re-drawn (excluded as infrastructure above). `ROR_003_L52` was solved after Groq's daily quota reset.

## 5. Judge gaps found by the realistic bugs (tracked, not patched)

`RB_ARB_4` (pointer advances when idle): the reference properties miss it, the testbench catches it. `RB_UART_6` (`tx`
not driven high in reset): the testbench misses it, the reference properties catch it. The full judge catches both.
Source: `docs/JUDGE_ESCAPES.md`, `results/HISTORY.md` 2026-11-14.

## 6. Suggested résumé lines (draft; the owner and the reviewer decide the wording)

Every figure carries its source in the section number. Prefer the cautious wording; the bracketed numbers may be dropped.

* Built a verification loop in which an independent judge (nonce-bound simulation, formal k-induction/PDR proofs, formal
  equivalence checking) decides every verdict on LLM-generated SVA and RTL fixes, scored by sealed held-out mutation testing
  with Wilson intervals (sections 1, 3, 4).
* Checked the checker: a sweep of 660 assertions the gate had accepted found 24 the compiler could not compile; after the fix the gate accepts 640 of them, all of which compile, and rejects the other 20, and a
  cross-check against Vivado XSim reached 48/48 identical verdicts after fixing an X-propagation difference and a testbench
  reset race (section 2).
* Found and corrected my own scoring error: a model answer cut off by the token budget had been counted as a failure,
  moving one pooled rate from 64% to 84% (n = 2 samples) (section 3).
* Compared gpt-oss-120b and Gemma-4-31B on assertion generation: pooled held-out kill rates 58% / 58% (arbiter) and
  84% (n = 2) / 65% (UART), not distinguishable at this n; both models make the same `$past`-depth error that costs 4
  mutants (section 3).
* Showed that a weak verification environment fails in two ways: it missed 17 of 37 repair cases (46% [31-62%]), and it
  accepted 4 repairs that fixed the reported bug but introduced a new one (Gemma 4/20 = 20% [8-42%]; 0/18 for gpt-oss; the
  difference is not significant); the full judge rejected all four, on the testbench and on a formal property (section 4).

## 7. Reproduction

`python -m pytest -q` (136 tests); `python -m veriloop baseline`; `python -m veriloop golden-reference`; `python -m veriloop posthoc-judge results/p5_nvidia`; `python -m veriloop repair-report results/p5_groq`
and `repair-compare` regenerate the repair reports from the committed files alone (checked on a fresh clone for the
gpt-oss report). The SVA report is regenerated from `results/1115-091512_rescore/results.json` by `render_campaign`.

## 8. Not traceable to a committed folder, or not claimed (for the reviewer)

* **Closed on 2026-11-16 (were listed here):** the xsim-check results are committed (`results/1116-114716_xsim_check`); "all 35 reference assertions proven (unbounded)" is now shown by `results/1116-115513_golden_reference`; the README's operator-family count is corrected (9 implemented, 8 occur in these designs). The raw simulator and formal work folders under `runs/` and `results/*/work/` remain untracked.
* **Provider confound.** gpt-oss ran on Groq and Gemma on NVIDIA (NVIDIA does not serve gpt-oss-120b; its gpt-oss-20b is a
  different model). Model comparisons are confounded with provider.
* **Single run per repair case, 2-3 samples per SVA cell, one prompt version each.** No claim about model rankings.
* **gpt-oss repair used the default reasoning effort** (a low-effort re-run is recorded as optional future work).
* **Early one-sample FIFO runs** (HISTORY 2026-11-13) are not used: prompt v1/v2, single samples.
* **Not done:** the one unresolved gpt-oss weak-judge uart_tx case-run (`RB_UART_7`, excluded as ruled).

## 9. Added after the freeze (2026-11-16): pooled-sample ("union") scoring of the v1 SVA results

Nothing above is changed. HISTORY entry: `results/HISTORY.md` 2026-11-16 "v1 item A". Source data: `results/1115-091512_rescore`
(the frozen section 3 numbers). Report: `results/1116-125120_union` (`report.md`, `results.json`), commit `f2b8598`.

A set of properties kills a mutant if any property in it fails. Every kept property was proven on the reference, so the union of
several samples' kept properties is sound and its kill set is the OR of the samples' kill sets. All route-A samples with status OK
are included (the cut-off gpt-oss uart_tx s0 is excluded); nothing is selected using held-out information. **Pooled samples share the
same held-out mutants, so the trials are not independent and the intervals are narrower than the real uncertainty (as in section 3).**

| Design (valid held-out mutants) | Group | Samples (n) | Single sample, mean | Union of all samples (Wilson 95%) |
|---|---|---|---|---|
| rr_arbiter (12) | gpt-oss-120b | 3 | 58% (9, 3, 9 of 12) | 9/12 = 75% [47-91%] |
| rr_arbiter (12) | gemma-4-31b-it | 3 | 58% (7, 7, 7 of 12) | 7/12 = 58% [32-81%] |
| rr_arbiter (12) | both models | 6 | 58% | 9/12 = 75% [47-91%] |
| uart_tx (25) | gpt-oss-120b | 2 | 84% (21, 21 of 25) | 21/25 = 84% [65-94%] |
| uart_tx (25) | gemma-4-31b-it | 3 | 65% (7, 21, 21 of 25) | 21/25 = 84% [65-94%] |
| uart_tx (25) | both models | 5 | 73% | 21/25 = 84% [65-94%] |

* **Pooling adds almost nothing: every union equals the best single sample.** The samples' failures are shared, not random.
* **Killed by no sample of either model:** uart_tx 4 (`SAH_005_L46`, `CRP_010_L46`, `AOR_003_L59`, `CRP_017_L59`; the `$past`-depth
  mistake of section 3) and rr_arbiter 3 (`AOR_004_L34`, `CRP_008_L34`, `CRP_009_L34`; all change the reset value of the priority
  pointer, requirement R1, and no sample checks the first grant after reset).
* **The union method was checked with a real formal run** (rr_arbiter, both models): the concatenated kept properties kill exactly
  the OR-set (gpt-oss 9/12, Gemma 7/12), so properties do not interact.
* This is a statement about these 6 + 5 samples (2-3 per cell), not a general law, and no model ranking follows from it.

---

## 10. v2 results (FROZEN v2, 2026-11-21, commit `15adc5e`; sections 1-9 above stay frozen)

**Status.** Frozen as of commit `15adc5e` (reviewer's five corrections applied; the results folders cited are committed there or earlier). From now on any change to a number in this section needs a dated entry in `results/HISTORY.md` first. Every number below is read from a committed results folder (named beside it, with the commit that
added it, taken from `git log`). n is stated each time; pooled and union intervals share the same mutants, so they are **narrower than the
real uncertainty**. Route A (no feedback) stays the headline; route D and the split are reported next to it, never in place of it.
Route B (counterexample feedback) is reference-informed (its counterexamples come from the reference design), so it is reported in the v1 sections (its accounting was fixed on 2026-11-14, `2b99906`, rescore `06eb8af`) and not in this one; v2's reference-free feedback is route D.
v2 uses two models: `cerebras:gpt-oss-120b` and `nvidia:nvidia/nemotron-3-ultra-550b-a55b` (Gemma and gpt-oss-on-Groq are v1 models).

### 10.1 SVA generation, final v2 configuration (E2: grammar v5, spec with checked worked examples, whole mode, 20,000-token reply budget)

Setup: 8 samples per model and design (E2 s0-s2 pooled with E2more s3-s7; same settings). Nemotron rr_arbiter n = 6: two E2more samples were
cut off at the 20,000-token reply budget (18,654 and 20,000 hidden-reasoning tokens): infrastructure, not re-sampled, not counted as failures.
Held-out mutants: 12 valid (rr_arbiter) and 25 valid (uart_tx), sealed. Folder `results/1120-120216_v3_summary` (commit `10aee47`), built from
`results/1119-172642_routed_run` (`6ffce90`), `results/1120-042241_routed_run` (`1ab0aef`) and the split folders `results/1118-202111_split` and
`1118-220624_split` (`8d24273`), `1119-141522_split` (`1bd1e01`), `1120-020745_split` (`5e51469`). Sample campaigns: E2 `1118-101140` and `1117-215857`;
E2more `1119-120251` (`abfcb9d`) and `1119-235635` (`4bc02e1`).

Pooled held-out kill rate (sum over samples; Wilson 95%):

| Design | Model | n | **Route A (headline)** | Route A + split | Route D | Route D + split |
|---|---|---|---|---|---|---|
| uart_tx | gpt-oss-120b | 8 | 163/200 = 82% [76-86%] | 163/200 = 82% | 191/200 = 96% [92-98%] | 191/200 = 96% |
| uart_tx | Nemotron 3 Ultra | 8 | 172/200 = 86% [81-90%] | 188/200 = 94% [90-97%] | 200/200 = 100% [98-100%] | 200/200 = 100% |
| rr_arbiter | gpt-oss-120b | 8 | 54/96 = 56% [46-66%] | 54/96 = 56% | 58/96 = 60% [50-70%] | 58/96 = 60% |
| rr_arbiter | Nemotron 3 Ultra | 6 | 37/72 = 51% [40-63%] | 37/72 = 51% | 48/72 = 67% [55-76%] | 48/72 = 67% |

Union of k (a mutant counts if any sample's properties kill it; sound because every kept property is proven on the reference):
uart_tx 25/25 in every variant for both models (the union was already 100% on route A). rr_arbiter gpt-oss 9/12 for route A and route D
(never killed: `AOR_004_L34`, `CRP_008_L34`, `CRP_009_L34`); Nemotron route A 11/12 (misses `CNI_003_L37`) and route D 12/12.

What the methods do (all offline or reference-free; details in HISTORY 2026-11-18 and 2026-11-19):
* **Term splitting** (the original property implies each of its parts; only proven, non-vacuous parts are kept): raises the uart_tx per-sample mean
  where one wrong late term killed a long frame property (Nemotron route A 172 -> 188 of 200; E1 gpt-oss 46 -> 62 of 75 and E1 Nemotron
  55 -> 72 of 75, folders `1118-170015_split` and `1118-185057_split`), and does nothing on the arbiter (its failed asserts are single-term logic errors:
  137 of 138 unsplittable). After route D it adds nothing.
* **Route D** (feedback from the spec's own worked-example tables; no counterexample, golden result, mutant or RTL in any request; oracle audit
  `results/1119-100458_oracle_audit`: 0 of 206 proven properties fail an example, so no false alarms; it catches 19 of 30 golden-failed uart_tx asserts and
  21 of 79 arbiter asserts): fixes the UART's bad draws (gpt-oss s4 6/25 -> 25/25; Nemotron s6 6/25 -> 25/25) and helps the arbiter in few samples (gpt-oss one, Nemotron two).
* **Behaviour indicators** (dev split only; the mutant lists were fixed in HISTORY 2026-11-19 *before* any sample was examined): uart_tx "data path captured" is
  7/8 on route A and 8/8 on route D for both models; rr_arbiter "reset priority captured" is gpt-oss 0/8 -> 0/8 and Nemotron 1/6 -> 2/6 (Wilson for 2/6: 10-70%).
* Requirement R6 of the arbiter ("No starvation") stays unchecked in almost every arbiter sample (coverage table in the R3 report).

**The arbiter-versus-UART contrast (the finding).** On the UART the failures are *fixable by input and method changes*: a bad draw is one wrong late term
(split) or a contradiction with a worked example (route D), and both models reach 96-100% pooled. On the arbiter the failures are *logic errors that no
input change moved*: gpt-oss never checks the first grant after reset (0/8; the three line-34 mutants are never killed), and Nemotron does so only after
route D and only in 2 of 6 samples. The arbiter also makes Nemotron think far longer (2 of 5 E2more samples cut off at 20,000 tokens; the UART has none). This is a
statement about these two designs and these n samples, not a general law, and no model ranking follows from it.

**Dropped arms, and why.** Route C (reference-informed, like route B) and E3 (per-requirement generation) were built and tested but **not run**; dropped for
v2 by the reviewer (HISTORY 2026-11-20): sampling noise beats prompt-level changes, two method changes (split, route D) explain the UART, the arbiter's failures
are logic errors none of the input changes moved, E3 is another input change and route C another reference-informed route. Route B is reference-informed and stays in the v1 sections. The earlier arms are the path to E2 (route A, per-sample pooled, n = 3 each): E0c gpt-oss 23/36 arbiter and 52/75 uart_tx (`1118-153225_split`);
E1 gpt-oss 23/36 and 46/75 (`1118-170015_split`); E1 Nemotron 21/36 and 55/75 (`1118-185057_split`); E2 gpt-oss 19/36 and 69/75 (`1118-202111_split`);
E2 Nemotron 20/36 and 72/75 (`1118-220624_split`). Differences between arms at n = 3 are within sampling noise.

### 10.2 RTL repair, Q1 (both v2 models; same frozen repair plans and cases as P5; repair prompt r2; up to 3 attempts; one run per case)

n = case-runs (57 per model: full judge 37, weak judge 20). Reply budget 20,000 for both v2 models (P5: 4,800). Folders `results/q1_cerebras` (`86f255a`) and
`results/q1_nvidia` (`decd9f8`); comparison `results/q1_combined_v2.md` (corrected header, commit `a1ff384`; the first `results/q1_combined.md`,
`decd9f8`, has a wrong header line and is not to be quoted).

| Judge | Model (folder; reply budget) | Scored | Solved: upper bound (cut-off excluded) | Solved: lower bound (cut-off = failure) | Plausible-but-wrong, of the visible passes |
|---|---|---|---|---|---|
| full | gpt-oss, Groq (`p5_groq`; 4,800) | 31 | 30/31 = 97% [84-99%] | 30/37 = 81% [66-91%] | 0/30 |
| full | Gemma 4 31B (`p5_nvidia`; 4,800) | 37 | 36/37 = 97% [86-100%] | 36/37 = 97% | 0/36 |
| full | **gpt-oss, Cerebras (`q1_cerebras`; 20,000)** | 37 | 34/37 = 92% [79-97%] | 34/37 = 92% | 0/34 [0-10%] |
| full | **Nemotron 3 Ultra (`q1_nvidia`; 20,000)** | 35 | 33/35 = 94% [81-98%] | 33/37 = 89% [75-96%] | 0/33 [0-10%] |
| weak | gpt-oss, Groq (`p5_groq`; 4,800) | 18 | 18/18 = 100% [82-100%] | 18/19 = 95% [75-99%] | 0/18 |
| weak | Gemma 4 31B (`p5_nvidia`; 4,800) | 20 | 16/20 = 80% [58-92%] | 16/20 = 80% | **4/20 = 20% [8-42%]** |
| weak | **gpt-oss, Cerebras (`q1_cerebras`; 20,000)** | 20 | 19/20 = 95% [76-99%] | 19/20 = 95% | **1/20 = 5% [1-24%]** |
| weak | **Nemotron 3 Ultra (`q1_nvidia`; 20,000)** | 20 | 20/20 = 100% [84-100%] | 20/20 = 100% | 0/20 [0-16%] |

* "Weak" = the design's ablation property set (`no_data` on the UART: no data-bit properties), formal only, no testbench; "full" = testbench plus all reference properties.
  The visible judge's grade is not the final grade: each visible pass is also checked for equivalence to the reference (formal), which separates CORRECT from
  PLAUSIBLE_INCORRECT. RESET_ONLY_DIFFERENCE: 0 in every Q1 run.
* **Infrastructure.** `q1_cerebras`: 0 of 57 case-runs, 0 cut-offs. `q1_nvidia`: 2 of 57 cut off at 20,000 (uart_tx `RB_UART_3` and `RB_UART_5`, full judge; shown as bounds,
  not re-run) and 6 recovered network/server errors that ended no case-run. Hidden reasoning: Nemotron median 3,360 and max 17,943 tokens; gpt-oss median 869 and max 8,778.
* **Unsolved under the full judge.** gpt-oss: uart_tx `ROR_003_L52`, `ROR_004_L54`, `SAH_002_L35` (3 attempts each, VISIBLE_FAIL). Nemotron: rr_arbiter `LND_001_L23`, `RB_ARB_2`.
  By kind (full judge, upper bound): realistic gpt-oss 19/19, Nemotron 16/17; mutant gpt-oss 15/18, Nemotron 17/18. Single- vs multi-line (full, upper bound): gpt-oss 28/31 vs 6/6,
  Nemotron 28/30 vs 5/5 (the multi-line n is small).
* **The plausible-but-wrong counts, per model (weak judge, of the visible passes):** Gemma 4/20; gpt-oss on Groq 0/18 (the frozen v1 section 4 and the committed report agree); gpt-oss on Cerebras 1/20; Nemotron 0/20. All 4 of Gemma's were hand-checked in v1 (section 4 above): the same `tx <= tx_data[0]` change in all 4, reading the live `tx_data[0]` instead of the byte latched at acceptance (an R2 error); the full judge rejects 4 of 4 (`results/1116-114703_posthoc_full_judge`). **gpt-oss's one** (uart_tx `ROR_003_L52`, third attempt) is a different family: it fixes the stop-bit
  bug but rewrites the data path so every data bit appears one clock late (an R5 timing error); the equivalence check says DIFFERENT, also with reset held inactive. Post-hoc (labelled, not
  part of the campaign) the full judge rejects it: the testbench fails 424 checks and all 8 data-bit properties fail formally. HISTORY 2026-11-20. What they share: the weak judge has
  no data-bit properties, so it cannot see data-path damage.
* Reading: with a 20,000 budget the v2 models solve about 90-100% of the visible checks under both judges; the full judge's lower bound for gpt-oss rose from 81% (Groq, 6 cut-offs) to
  92% (Cerebras, none). Provider and budget differ between P5 and Q1, so a difference is not attributable to the model alone. A weak judge lets 0-20% of its passes through wrong, depending on
  the model, with small n and wide intervals; no ranking follows.

### 10.3 Tooling bugs found and fixed in v2 (the judge was checked, not trusted)

| Bug (how found) | Effect | Fix | Commit / entry |
|---|---|---|---|
| **Select-after-call gate bug**: the gate ACCEPTED `$past(tx_data, 5)[0]` (a bit-select directly after a sampled function); the compiler emitted it unchanged and Yosys failed with `syntax error, unexpected '['`, so the property ended as TOOL_ERROR. In all 3 Nemotron E0 uart_tx samples that was the long frame property, the one with the CORRECT capture timing | Nemotron E0 uart_tx read 23% (17/75), depressed by our own bug; Vivado XSim then showed the form is not legal SVA (`syntax error near '['`) | The gate now REJECTS it with a teaching message built from the offending text; corpus rebuilt from all runs. With the gate-fix round re-asked, Nemotron E0 uart_tx is 75/75 (the 13% route-A replay was a floor caused by the replay's label-set rule, which loses 3 recorded fixes) | `4140acd` (E0 as run), `e730a98`, `8136f83`, `6c0a264` (replay), `ed0dd63` (re-ask) |
| **Kill limit**: some mutant checks ended on a PDR fall-back, so a "survivor" might be an undecided check | A timeout could pass for a survivor | Kill-mode PDR limit 600 s; audit of old kill matrices at 600 s: **0 changed outcomes** | `fe8d8b0`, `e33d78d`, `745fa59` |
| **Budget and provider labelling**: gpt-oss moved from Groq (4,800-token budget, cut-offs) to Cerebras (20,000); the repair comparison header claimed "4,800 for both" | A cross-provider difference could be read as a model difference; truncation as failure | Budget, provider and prompt version are shown per row, read from each folder; truncation is infrastructure with upper and lower bounds; the wrong header was fixed and the file regenerated as a new file | `d8706e7`, `a1ff384` |
| **Indicator alias undercount**: route D's driver judges identical property sets once, but the indicators tool did not resolve the aliases | Route-D indicator rows undercounted samples | Aliases resolved; two regression tests (a first fix crashed on the list-shaped `designs` field of old results, caught by the test and logged as a correction) | `1ab0aef`, `2c5e2b1`, `10aee47` |
| **Example-oracle false failures** (found while building route D): the property monitor treats an unknown (`x`) value as false, so a property could "fail" on a cell the spec leaves unspecified | Route D would have told a model its correct property was wrong | Each term's value is recorded under an `x` run and 6 fills, and a failure counts only if no unknown can change it; audit: 0 of 206 proven properties flagged | `7429207`; HISTORY 2026-11-19 |
| **Icarus limitation** (`!|grant`): Icarus cannot parse a unary operator before a reduction | Such properties cannot be played on the examples | Listed as `unchecked_icarus`, still golden-checked; the monitor generator is unchanged | HISTORY 2026-11-19 |

### 10.4 Open items, not claims
* Route B is reference-informed and is reported in the v1 sections (accounting fixed 2026-11-14, `2b99906`, `06eb8af`), not here; v2's reference-free feedback is route D.
* The arbiter's three line-34 mutants stay unkilled by gpt-oss in all 8 samples.
* The APB timer (Phase 2) does not exist yet: nothing in this section is about it.

## 11. APB timer (Phase 2) (FROZEN, 2026-11-28, commit `07e80e6`; sections 1-10 above stay frozen)

**Status.** Frozen as of commit `07e80e6` (the reviewer's section-11 items applied: gate and drop counts, helper-cap sensitivity, union of k, PDR-limit wording; reviewer approval 2026-11-28 15:30). From now on any change to a number in this section needs a dated entry in `results/HISTORY.md` first. Every number is read from a committed results folder (commit from `git log` beside it). n is stated each time; pooled intervals share the
same mutants, so they are narrower than the real uncertainty. Route A (no feedback) is the headline; route D and the split are next to it, never in place of it.
Models as in section 10: `cerebras:gpt-oss-120b` and `nvidia:nvidia/nemotron-3-ultra-550b-a55b`. Nothing here was tuned from held-out results: the prompts, grammar
and spec examples are the E2 configuration (grammar v5, `spec_v2.md`), and the indicator list was fixed from dev mutants before any sample was examined.

### 11.1 The design and its environment
* **Design.** A zero-wait APB slave: an 8-bit down counter with registers LOAD (0x0), CTRL (0x4: enable, auto-reload, irq-enable), VALUE (0x8, read-only) and
  STATUS (0xC, write-1-to-clear flag); PSLVERR on unmapped addresses; an `irq` output. Requirements R1-R8 (reset, ready, read data, errors, writes, counting,
  expiry, interrupt). Spec `designs/apb_timer/spec_v2.md` has 5 worked examples (E1-E5), all checked by simulation (`9228310`).
* **New in this phase: sealed environment assumptions** (`props/apb_timer.assume`, 4 assumes = the APB master rules; sha256 recorded in `design.json`). Without them the
  formal tools may drive the bus illegally (e.g. change the address mid-transfer) and properties "fail" for the wrong reason. The assumptions are merged into every formal run,
  simulation and equivalence check; the model never writes them (a model-written `assume` is refused, and kept out of the golden check). Hand-written `reach_*` covers show that the
  assumptions do not over-constrain. Commits `ab008a1`, `df7578d`.
* **Mutants.** 86 valid (43 dev, 43 held-out, sealed), 2 equivalent, 2 stillborn (`1a992bd`). Reference properties (24 asserts) kill 41/43 held-out = 95%; the testbench kills 43/43.
* **Realistic bugs** (8, `RB_APB_1..8`, frozen with a per-bug hash) and the **repair plan** (14 cases for the full judge; 10 for the weak judge, because 4 cases are invisible to
  it: `RB_APB_1`, `RB_APB_2`, `RB_APB_3`, `LOR_007_L26`) were frozen before any repair run (`7c5864b`).

### 11.2 SVA generation (8 samples per model; reply budget 20,000)

Folders: gpt-oss `results/1123-213337_campaign` (`284976a`), split `1123-222603_split` (`0d45732`), route D `1123-230147_routed_run` (`b81ce57`);
Nemotron `results/1124-000551_campaign` and split `1124-032552_split` (`7826209`), route D `1124-062326_routed_run` (`3eb1ec5`).

| Model | n | **Route A (headline)** | Route A + split | Route D | Route D + split |
|---|---|---|---|---|---|
| gpt-oss-120b | 8 | 79/344 = 23% [19-28%] | 79/344 = 23% | 102/344 = 30% [25-35%] | 102/344 = 30% |
| Nemotron 3 Ultra | 7 | 147/301 = 49% [43-54%] | 148/301 = 49% | 154/301 = 51% [46-57%] | 154/301 = 51% |

* **Union of k** (a mutant counts if any sample's kept properties kill it; sound because every kept property is proven on the reference; folders
  `results/1124-000534_v3_summary` and `1124-100155_v3_summary`): gpt-oss route A 14/43 = 33% [20-47%], route D 24/43 = 56% [41-70%]; Nemotron route A
  34/43 = 79% [65-89%], route D 34/43 = 79%. Splitting changes no union.
* **Infrastructure, not model failures.** Nemotron s5 (route A) was cut off at the 20,000-token budget (18,809 of them hidden reasoning), so n = 7; one Nemotron route-D reply (s6) was
  also cut off (that sample keeps its route-A score). Neither was re-sampled. gpt-oss: 0 infrastructure errors.
* **Count wobble.** The Nemotron route-A pooled count is 147 in the campaign and 148 in the rescore and route-D runs: one mutant's kill verdict flips between runs because some
  formal kill checks end near their time limit (9 near the limit and 4 PDR fall-backs in the campaign). Headline 147 (the campaign itself); the true value is within one mutant.
* **Per sample (route A):** gpt-oss 3/43 to 13/43 (7%-30%); Nemotron 14/43 to 29/43 (33%-67%). Route D changes few samples: gpt-oss s1 (10 -> 19 of 43), s5 (3 -> 11), s3, s6; Nemotron s4 only (14 -> 20).
* **Indicator "counting and expiry captured"** (6 dev mutants on the counter; list fixed before any sample): gpt-oss 0/8 on route A and 1/8 on route D; Nemotron 6/7 on both. This is the
  clearest difference between the models on this design: gpt-oss almost never writes a property that notices a counting or expiry bug.
* **Where the gap comes from (gpt-oss, A1).** Many of its proposed properties fail the golden check (5-14 per sample) and every sample ends without a kept assert for R7 (expiry) or R8 (interrupt).
  The spec's examples (route D) fix a few of those contradictions but not the missing coverage; the split changed nothing (6 parts tried, 0 kept).
* **The syntax gate, both models.** First-try gate rejections per sample: gpt-oss 0-24 (13, 15, 24, 10, 0, 12, 16, 13), Nemotron 0-18 (6, 2, 13, 11, 0, 8, 18; s5 truncated).
  Most are repaired in the fix rounds. Still dropped after the fixes, by reason: gpt-oss 27 items (a helper register over the cap 6, a property reading such a helper 10,
  `$past` of an expression 7, undeclared names 4); Nemotron 25 (over the cap 7, reading such a helper 15, `$past` of an expression 2, too many alternatives 1).
  Names such as `ctrl_reg` or `prev_timer_value` in these drops are the models' own over-cap helpers, not RTL internals. The 4-helper cap of grammar v5 (fixed before this
  design existed) binds on a register-based design; the reference fits it only by combining reset and write conditions in each helper.
* **Helper-cap sensitivity (offline, no new model answer; not the grammar used, never the headline;** `results/1127-114001_helpercap`). The helpers dropped only for the cap and the
  properties dropped only because they read one were re-gated with the cap raised to 8, golden-checked on the reference (sealed assumptions, same limits) and the proven ones added
  to each sample's route-A properties; held-out re-scored in one kill matrix per model (0 INVALID). 5 samples had cap drops (gpt-oss s1, s5; Nemotron s2, s6, s7). Of 24 items that
  passed the raised-cap gate (gpt-oss 10, Nemotron 14), 6 were proven and kept (gpt-oss 3 covers, 0 asserts; Nemotron 2 asserts + 1 cover); 16 asserts FAILED on the reference
  (gpt-oss 7, Nemotron 9) and 2 were vacuous. With a helper cap of 8 (sensitivity; not the grammar used): gpt-oss 79/344 = 23% [19-28%], Nemotron 147/301 = 49% [43-54%], both
  unchanged; the 2 recovered asserts kill no held-out mutant. Few of the dropped properties prove, and those that do add nothing, so the cap is not where the gap comes from: on this
  design the gap is the models.
* **Reading.** On this design a reference-free input change (route D) helps gpt-oss by about 7 points and Nemotron by about 2, and the model gap (23% vs 49% route A) is much larger than either.
  This is about these two models, this one design and these n samples; no general ranking follows. The reference properties (95%) and the testbench (100%) show the mutants are killable.

### 11.3 RTL repair (same repair prompt r2; up to 3 attempts; one run per case; reply budget 20,000)

Folders `results/q2_cerebras` (`e948ab9`) and `results/q2_nvidia` (`e93db7b`); n = case-runs (14 full, 10 weak).

| Judge | Model | Scored | Solved: upper bound | Solved: lower bound (cut-off = failure) | Plausible-but-wrong, of the visible passes |
|---|---|---|---|---|---|
| full | gpt-oss, Cerebras | 14 | 11/14 = 79% [52-92%] | 11/14 = 79% | 0/11 [0-26%] |
| full | Nemotron 3 Ultra | 11 | 11/11 = 100% [74-100%] | 11/14 = 79% [52-92%] | 0/11 [0-26%] |
| weak | gpt-oss, Cerebras | 10 | 10/10 = 100% [72-100%] | 10/10 | 0/10 [0-28%] |
| weak | Nemotron 3 Ultra | 10 | 10/10 = 100% [72-100%] | 10/10 | 0/10 [0-28%] |

* **Unsolved.** gpt-oss, full judge: `RB_APB_1`, `RB_APB_3` (multi-line) and `RB_APB_5` (single-line), VISIBLE_FAIL in all 3 attempts. Nemotron: 3 case-runs cut off at 20,000 tokens
  (`RB_APB_4`, `RB_APB_5`, `RB_APB_8`; all hidden reasoning; infrastructure, shown as bounds, not re-run); every case it finished was solved.
* **Realistic vs mutant (full judge):** gpt-oss realistic 5/8, mutant 6/6. Nemotron realistic 5/5 finished (5/8 lower bound), mutant 6/6.
* **The weak judge let nothing wrong through here** (0 plausible-but-wrong in 20 passes), unlike Gemma 4/20 and gpt-oss 1/20 on the UART in section 10.2. n is small and the interval is wide (0-28%);
  the 4 weak-blind cases are not in the weak-judge rows by design, so this says nothing about those 4.
* RESET_ONLY: 0. Provider/tool errors: 0. Hidden reasoning: gpt-oss median 1,848, max 8,221; Nemotron median 5,684, max 15,529 (cut-offs 19,926-20,000).

### 11.4 Open items and cautions (not claims)
* Nemotron s5 route A is missing (truncated); route-D s6 is a truncated reply; both are infrastructure. Nemotron's three cut-off repairs are unknown, not failures.
* The 147/148 wobble above: the near-limit checks are at the 600 s kill-mode PDR limit (in force for every design since 2026-11-17); raising it
  further would be an environment change for every design and was not done.
* A single repair run per case and 7-8 SVA samples per model: differences of a few points between models or routes are inside noise.
* The 4 weak-blind cases were frozen in the plan; nothing about them was re-examined after the runs.
* Cost: Cerebras ledger $0.702 -> $0.833 for the SVA campaigns (the repair-run spend is in the ledger file, not re-added here); NVIDIA is free.
