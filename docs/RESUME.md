# VeriLoop: résumé numbers (DRAFT for the reviewer's check, 2026-11-16)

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
| Gate sweep: every property the gate ever accepted (660 distinct, from all runs) must compile to a monitor Yosys reads | **24/660 = 4% [2-5%] did not before the fix; 0/660 after** (all in rr_arbiter: 4 with `->`, 20 with sequences mixed into `\|\|`/`&&`) | `tests/data/gate_corpus/*.props`, `tests/test_gate_corpus.py`, `results/HISTORY.md` 2026-11-14 |
| Compiled monitor (Icarus) against native SVA (Vivado XSim), golden RTL + 15 mutants per design, same testbench and seed | first run 47/48 identical = 98% [89-100%], 0 false alarms; the one difference was X handling (fixed); **after the fixes 48/48 identical = 100% [93-100%], 0 false alarms** | `docs/ITERATIONS.md` 2026-11-14 (item 3); raw run folders are under `runs/` and are **not committed** (section 8) |
| Compiler against an independent Python reference semantics | random properties (5 seeds x 30) plus implication and X-handling cases | `tests/test_monitor_differential.py` |
| Whole test suite | **135 passed, 0 failed** | `docs/WORKLOG.md` (full-suite entry for commit `8f7b1e1`) |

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

**The weak judge cannot see most of the bugs.** Of the 37 repair cases, **17 pass the weak judge from the start**, so they
never reach repair: 17/37 = 46% [31-62%]; realistic bugs 11/19 = 58% [36-77%]; dev mutants 6/18 = 33% [16-56%] (the last
two intervals overlap: suggestive, not significant). Source: the plans above, `results/HISTORY.md` 2026-11-15.

**Results** (n = case-runs; "upper/lower" = cut-off replies excluded / counted as failures; provider errors excluded from
both). Sources: `results/p5_groq/report.md`, `results/p5_nvidia/report.md`, `results/p5_combined.md`.

| Judge | Model | Scored | Solved, upper / lower | Passed the visible judge | **Plausible but wrong** |
|---|---|---|---|---|---|
| full | gpt-oss-120b | 31 | 30/31 = 97% [84-99%] / 30/37 = 81% [66-91%] | 30 | 0/30 = 0% [0-11%] |
| full | gemma-4-31b-it | 37 | 36/37 = 97% [86-100%] (no cut-off) | 36 | 0/36 = 0% [0-10%] |
| weak | gpt-oss-120b | 17 | 17/17 = 100% [82-100%] / 17/18 = 94% [74-99%] | 17 | 0/17 = 0% [0-18%] |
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
  see this; the full judge's testbench rejected the two candidates tested after the campaign.
* **Gemma 4/20 against gpt-oss 0/17 is suggestive, not significant** (Fisher exact p = 0.11), and the models differ in
  provider, tokenizer and hidden reasoning, and gpt-oss has 3 unscored weak-judge uart_tx case-runs. Do not present it as
  "Gemma is worse".
* **What the zero means.** Under the full judge neither model produced a wrong fix in 66 visible passes. Where the visible
  checks fail on a bug, the models fixed the actual bug. The larger risk the data show is the weak judge never seeing 17 of
  37 bugs, and, for some models, accepting a fix that adds a new one.
* gpt-oss: 2 weak-judge uart_tx case-runs remain unresolved (`ROR_003_L52` waits for Groq's daily token quota;
  `RB_UART_7` had a real failed first attempt and was not re-drawn); both are excluded as infrastructure in the counts above.

## 5. Judge gaps found by the realistic bugs (tracked, not patched)

`RB_ARB_4` (pointer advances when idle): the reference properties miss it, the testbench catches it. `RB_UART_6` (`tx`
not driven high in reset): the testbench misses it, the reference properties catch it. The full judge catches both.
Source: `docs/JUDGE_ESCAPES.md`, `results/HISTORY.md` 2026-11-14.

## 6. Suggested résumé lines (draft; the owner and the reviewer decide the wording)

Every figure carries its source in the section number. Prefer the cautious wording; the bracketed numbers may be dropped.

* Built a verification loop in which an independent judge (nonce-bound simulation, formal k-induction/PDR proofs, formal
  equivalence checking) decides every verdict on LLM-generated SVA and RTL fixes, scored by sealed held-out mutation testing
  with Wilson intervals (sections 1, 3, 4).
* Checked the checker: a sweep of 660 accepted assertions found 24 the compiler could not compile (fixed, 0 after), and a
  cross-check against Vivado XSim reached 48/48 identical verdicts after fixing an X-propagation difference and a testbench
  reset race (section 2).
* Found and corrected my own scoring error: a model answer cut off by the token budget had been counted as a failure,
  moving one pooled rate from 64% to 84% (n = 2 samples) (section 3).
* Compared gpt-oss-120b and Gemma-4-31B on assertion generation: pooled held-out kill rates 58% / 58% (arbiter) and
  84% (n = 2) / 65% (UART), not distinguishable at this n; both models make the same `$past`-depth error that costs 4
  mutants (section 3).
* Showed that a weak verification environment fails by silence: 17 of 37 repair cases (46% [31-62%]) were invisible to
  it, and the 4 wrong repairs it accepted (Gemma, 4/20 [8-42%], 0/17 for gpt-oss, not significant) were all one data-path
  mistake the full judge rejects (section 4).

## 7. Reproduction

`python -m pytest -q` (135 tests); `python -m veriloop baseline`; `python -m veriloop repair-report results/p5_groq`
and `repair-compare` regenerate the repair reports from the committed files alone (checked on a fresh clone for the
gpt-oss report). The SVA report is regenerated from `results/1115-091512_rescore/results.json` by `render_campaign`.

## 8. Not traceable to a committed folder, or not claimed (for the reviewer)

* **xsim-check run folders** are under `runs/` (ignored by git); the results are recorded only in `docs/ITERATIONS.md`.
  Committing the three `xsim_check.json` files would close this.
* **"All 35 reference properties proven for all time"** (previous template): the count of 35 assertions is verified; the
  "proven for all time" status comes from golden formal runs under `runs/`, not from a committed results folder. Not
  claimed here until a committed report shows it.
* **"9 operator families"** (previous template and README): the committed manifests contain 8 families (AOR, CNI, CRP,
  LND, LOR, ROR, SAC, SAH). Not claimed; the README line should be checked.
* **Provider confound.** gpt-oss ran on Groq and Gemma on NVIDIA (NVIDIA does not serve gpt-oss-120b; its gpt-oss-20b is a
  different model). Model comparisons are confounded with provider.
* **Single run per repair case, 2-3 samples per SVA cell, one prompt version each.** No claim about model rankings.
* **gpt-oss repair used the default reasoning effort** (a low-effort re-run is recorded as optional future work).
* **Early one-sample FIFO runs** (HISTORY 2026-11-13) are not used: prompt v1/v2, single samples.
* **Not yet done:** the two unresolved gpt-oss weak-judge uart_tx case-runs (above); the reviewer's check of this file.
