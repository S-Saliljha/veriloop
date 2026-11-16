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
