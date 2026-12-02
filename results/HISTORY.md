# Results history

Every change to a reference verification environment is recorded here with
the reason, so that before/after numbers stay interpretable.

## 2026-11-13: arbiter environment v1 → v2

**v1 baseline** (all 24 valid mutants, run `runs/rr_arbiter/baseline_20261113_045201_01`):

| Detector | Kill rate |
|---|---|
| Testbench | 20/24 |
| Reference properties (formal) | 20/24 |
| Ablation: safety properties only | 8/24 |
| Combined | 21/24 |

**What survived and why.** Three mutants survived *both* detectors, and two
more survived one of them. All of them change reset behaviour:

* `CRP_007`: `grant` resets to `'1` instead of `'0`. The testbench only
  started checking after reset was released, and every property had
  `disable iff (!rst_n)`, so nothing looked at outputs *during* reset.
* `AOR_004`, `CRP_008`, `CRP_009`, `SAH_001`: the round-robin pointer resets
  to the wrong value, so the first contended grant after reset goes to the
  wrong requester. No property specified the starting priority (spec R1), and
  random traffic rarely made several requesters contend on the first cycle.

**Fix (v2).**
* Properties: `a_reset_grant_zero` (no `disable iff`; it is *about* reset) and
  `a_reset_priority`. The first draft of `a_reset_priority` failed formally on
  the reference: the solver re-asserted reset on the next cycle. The property
  was corrected to allow that; the RTL was not touched.
* Testbench: checks `grant == 0` during reset and drives all requests at once
  on the first cycle after reset.

**Caveat.** The v1 escapes included held-out mutants, so the v2 reference
environment's held-out score is no longer a blind estimate. This affects
only the hand-written reference. LLM-generated properties never see mutants,
so their held-out scores remain blind.

## Simulation-only note (FIFO, M1)

The FIFO testbench originally missed the cover `c_empty_after_full` on some
seeds (random traffic rarely issues 8 reads in a row). A directed fill/drain
burst every 1,000 cycles was added. 20/20 seeds now reach every cover.

## 2026-11-13: UART baseline, documented gap (not fixed)

Testbench 43/44, reference properties 43/44, combined 44/44. Both escapes are
reset bugs again: `CRP_001` (`tx` resets low) escapes the testbench, which does
not check during reset; `SAH_001` (state not reset) escapes the properties,
which are disabled during reset. Left unfixed on purpose: patching after seeing
held-out escapes would repeat the arbiter caveat. It is the same lesson as the
arbiter: reset behaviour needs its own checks.

## 2026-11-13: SVA prompt v1 → v2

First real run (gpt-oss-120b, FIFO, prompt v1): 19 proposed, 2 gate-rejected
then fixed, 4 removed for contradicting the reference, 8 assertions and 7
covers kept. All 4 removed properties were checked by hand and are genuinely
wrong (none points to a spec ambiguity): two ignore the other port in the same
cycle ("write while full => count unchanged" misses a simultaneous read), one
states a reset requirement under `disable iff` and so claims "always empty",
one gets first-word fall-through timing wrong.

v2 changes, decided from those golden failures only (no mutant results seen):
reset properties may omit `disable iff`; a reminder to consider every other
input in the same cycle. All LLM campaign results use v2 unless labelled.

First v2 result (gpt-oss-120b, FIFO, 1 sample): the reset property now
survives (`a_r1_reset` kept), but the model again wrote both "ignored request
=> count unchanged" properties and the off-by-one fall-through property
(`$fell(empty) |=> rd_data == $past(wr_data)` should use `|->`). A one-line
reminder did not fix a stable misconception; the golden check caught it again.
Held-out kill rate 16/17 (94%, 95% CI 73-99%) vs reference 17/17 (82-100%):
not distinguishable at n = 17. The FIFO is too easy to separate assertion sets.

## 2026-11-13: first runs on the harder designs (gpt-oss-120b, prompt v2, 1 sample)

| Design | LLM held-out kill rate | Reference | Removed for contradicting the reference |
|---|---|---|---|
| rr_arbiter | 7/12 = 58% [32-81%] | 12/12 | 8 of 16 assertions |
| uart_tx | 21/25 = 84% [65-94%] | 25/25 | 10 of 16 assertions |

Every removed property was checked by hand; all are genuinely wrong:
arbiter ordering forgot that the same requester can win again when alone;
"granted within 4 cycles" was written as "granted on the 5th cycle"; UART
data/stop-bit properties had no implication (`$rose(busy) ##4 ...` asserted on
every cycle) and the wrong `$past` depth; "ignored while busy" fails on the
last busy cycle. Pattern: correct safety properties, wrong temporal ones.
Requirements left with no surviving assertion: arbiter R5, R6; UART R4, R5 (data, stop).

Changes (decided from golden failures, not mutants): grammar rule that a
multi-cycle assertion needs `|->`/`|=>` (so the mistake is caught at the gate,
where feedback is allowed); prompt v3 states the rule; requirement-coverage
reporting per spec requirement.

## 2026-11-13: route B, counterexample feedback (owner's decision)

A second, separately scored route: from the SAME first answer, each property
that fails on the reference (or is vacuous) is returned to the model with a
counterexample, as a table of port values per rising clock edge (never the
RTL), for up to N rounds (`--feedback N`). Corrections pass the same gate and
golden checks. Route A (no feedback) stays the headline number, because the
counterexamples let the reference design's behaviour leak into the properties.

## 2026-11-13: first route-B attempt failed on infrastructure, not the model

gpt-oss-120b, prompt v3, `--feedback 3`: every feedback request (and one gate
fix) was refused by Groq's free tier (HTTP 413, 8,000 tokens per request,
counting the 6,000-token reply budget), because follow-ups re-sent the whole
conversation. So route B was never actually exercised; its "0 recovered" is
not a result. Same-sample scores: arbiter 7/12 (58%), UART 5/25 (20%).

Two other findings:
* **Sample-to-sample variance is large.** The UART scored 84% one run and 20%
  the next with the same model and design: this time it read `tx_start` as
  edge-triggered (`$rose(tx_start)`; the spec says level) and dropped the
  `##5` delay before the data bits. Single samples are not a measurement;
  the campaign uses 3 per model.
* **Gate bug (mine):** `(a ##1 b) |-> c`, a legal parenthesised sequence, was
  rejected with an unhelpful message, costing the model its R6 properties.
  Fixed.

Changes (prompt v4): follow-up requests are standalone and short (context + spec
+ at most 5 failing properties, counterexamples limited to the signals the
property uses), reply budget 4,000 for follow-ups; 413 is reported as
REQUEST_TOO_LARGE (infrastructure); rate limits wait for the provider's
"try again in N s" hint. Worst-case feedback request measured at about 6,100 tokens.

## 2026-11-13: first 3-model campaign crashed (infrastructure)

On Groq, route B worked for the first time: feedback rounds 1-3 completed, and
rate limits were waited out. On NVIDIA, gemma-4-31b-it was very slow (a 3-minute
timeout, then about 6 minutes for one answer; feedback requests timed out 4
times). The server then reset the connection, and `ConnectionResetError` was
not handled, so the whole campaign died and saved nothing.

Fixes: dropped connections are a retryable NETWORK error; NVIDIA timeout is
10 minutes, with at most 2 timeouts per request; a failing sample is recorded
as an infrastructure error and the campaign continues; progress is saved after
every sample and design, and `--resume <folder>` continues a crashed campaign.

## 2026-11-13: `--retry-failed` for resumed campaigns (tooling, no prompt change)

Campaign `1113-204019_campaign` finished rr_arbiter, then stopped during uart_tx.
gpt-oss-120b uart_tx sample 2 ended as `PROVIDER_ERROR`, and the Groq key was
rejected (HTTP 401) during sample 1's feedback rounds. A plain `--resume` keeps a
failed checkpoint as it is, so an infrastructure failure would stay in the report
as a permanent hole.

`campaign --resume <folder> --retry-failed` regenerates only the samples whose
checkpoint status is `PROVIDER_ERROR` or `INFRA_ERROR`. The old checkpoint is kept
as `<name>.failedN.json` and its error stays in `infra_errors`, which is
append-only. Any design with a regenerated sample gets its held-out kill matrix
re-run and its section in `results.json` / `report.md` replaced. Samples that
finished (OK, NO_PROPERTIES, TOOL_ERROR) are never regenerated, so retrying
cannot be used to re-draw a sample the model got wrong.

Also changed:
* A sample that returns `PROVIDER_ERROR` (instead of raising) is now listed in
  `infra_errors` too. Previously only raised exceptions were.
* `--resume` now refuses to run if the models, samples or feedback rounds differ
  from the campaign's, so two experiments can't end up in one report.

Known limitation, not fixed here: retrying works per generation, not per
feedback request. A sample whose first answer succeeded but whose route-B
requests failed on infrastructure (uart_tx gpt-oss s1: every feedback request
got 401; s0: three 413s) has status OK, so it is not retried. Its route-B row
also counts those properties as "contradict reference". Related: the route-B
"contradict reference" count also leaves out properties the model dropped or
broke during feedback. Investigated today but not yet fixed. Neither issue
changes any held-out kill rate.

## 2026-11-14: route-B accounting fixed (tooling, no prompt change)

Fixes both route-B counting problems noted in the `--retry-failed` entry. Every
property sent back for feedback now gets one final outcome, read from the round
log (`gen_sva.feedback_outcomes`):

| Outcome | Meaning | Counted against the model? |
|---|---|---|
| fixed | correction proven on the reference | no (success) |
| still_failing | correction still fails or is vacuous after the last round | yes |
| dropped | no usable correction returned (gate-rejected or left out) | yes |
| set_aside | correction only proven to a bound, or the formal tool failed | no (rules 5, 6) |
| infra | provider refused the request (401, 413, timeout) | no (rule 5) |

The report's "Contradict reference" on `+feedback` rows is now still_failing +
dropped. A new "Infra / set aside" column holds the rest; on plain rows it shows
the formal-tool errors and bounded-only properties, which were never shown
before. The outcomes are recomputed from the round log, so checkpoints and
`results.json` written before the fix are recounted when the report is rendered,
without calling any model. Route behaviour is unchanged (same requests, same
retries), and so are the held-out kill rates.

Recount of `1113-204019_campaign` (route-B accounting only, read-only check):
rr_arbiter gpt-oss s0 and s2 and gemma s2 had shown 0 not recovered; each is
actually 4 (dropped). uart_tx gpt-oss s1's 9 "contradicting" properties were all
401s (infra), and s0/s2 lose 3 and 5 to 413s. The 413s recur even on the
retried s2, so UART feedback requests still exceed Groq's 8k limit sometimes.

Also: removed 39 lines of unreachable leftover code at the end of `gen_sva.py`.

## 2026-11-14 (later): route-B outcomes aligned with the review; route B can no longer lose route A

Tooling and accounting only. No prompt, grammar or environment change, and no
route-A kill rate changes.

The review of the morning's fix asked for each property sent back for feedback to get
exactly one of four outcomes, with only one counted against the model. The table
above is replaced by:

| Outcome | Meaning | Counted against the model? |
|---|---|---|
| recovered | correction proven on the reference | no (success) |
| still_failing | the model answered; the judge still rejects the correction | **yes, the only one** |
| dropped | the model answered but left the property out or broke its syntax | shown on its own |
| infra | no answer arrived (401, 413, timeout), or route B itself crashed | no (rule 5) |
| set_aside | correction proven only to a bound, or the formal tool failed | no (rules 5, 6) |

`set_aside` is a fifth outcome beyond the review's four, kept for rules 5 and 6.
"Contradict reference" on `+feedback` rows is now still_failing only; dropped
has its own column. The report has a per-property route-B outcome table.

**Pooling rule.** A sample's route-B kill rate enters the pooled route-B
rate only if every feedback request got an answer (status `complete`). Samples
with some or all requests lost to infrastructure are listed as left out. A
partial-infra sample is also left out, because its route-B score is lowered by
requests the model never saw.

**Duplicate-label bug.** In campaign `1113-204019`, Gemma's uart_tx sample 1 repeated
the label `a_r5_bit0` in its round-3 feedback reply. Route B passed both copies to
the property compiler, which refused the batch. The exception escaped
`generate_sva`, so the whole sample, including its finished route A, was recorded
as `INFRA_ERROR`. This was our bug, not the model's or the provider's. Fixes:
- A repeated label in a feedback reply keeps the first copy, as route A already does.
- Any exception inside route B is caught: route A is kept, and route B is marked
  `crashed` with its properties counted as `infra`.

**Offline re-score.** `python -m veriloop rescore <campaign> [--replay DESIGN MODEL SAMPLE LINES]`
writes a new `results/<time>_rescore/` folder from the stored checkpoints and makes
no API calls. `--replay` regenerates one sample by replaying a slice of its own
cassette, so a sample lost to our bug is recovered from the model's recorded
answers, never re-drawn. `--retry-failed` would have drawn a new sample instead.

## 2026-11-14: finding, the UART R5 data-bit properties use the wrong `$past` depth (no change made)

In campaign `1113-204019`, every scored uart_tx sample from both models (5 of 5:
gpt-oss s0-s2, Gemma s0 and s2) has 8-9 R5 properties failing on the reference.
These are the data-bit checks. The cause was checked by hand in
`runs/uart_tx/1113-222120_gensva_gpt-oss-120b_s0` and
`runs/uart_tx/1113-231502_gensva_gemma-4-31b-it_s0`: the `$past` depth is wrong along a
sequence. The byte must be the one sampled at the acceptance edge t, so each later
`##1` step needs a `$past` one cycle deeper. The reference uses
`##5 tx == $past(tx_data[0],5) ... $past(tx_data[0],8)`. gpt-oss used a fixed
`$past(...,5)` at every step, and Gemma used `$past(x)` (depth 1). Three rounds of
counterexample feedback did not fix it, even though the tables show `tx_data`.

The finding comes from golden (reference) failures, so a prompt fix is allowed
in principle. It is **not** made during this campaign: a prompt v5 would need a new,
separately labelled campaign, and the reviewer will decide whether it is worth
the API time.

## 2026-11-14: golden PDR time limit 120 s -> 600 s (environment change)

**Why.** Whether a correct property was kept depended on how busy the machine was.
Example: Gemma uart_tx s1 in campaign `1113-204019`. k-induction did not close
on `a_r3_busy_end`, so the judge escalated to PDR, which proved it in **120.3 s**
(`runs/uart_tx/1114-002201_gensva_gemma-4-31b-it_s1/golden_formal/assert_a_r3_busy_end_pdr/sby/job/engine_0/logfile.txt`).
The limit was 120 s, so the Python side recorded a timeout and the property was set
aside as "bounded". Replayed on a quieter machine, the same check finished in time
and the property was kept.

The bias is not neutral: a property set aside leaves the kept set, so the
sample's kill rate can only go down. Raising the limit cannot create a false
result. A PDR proof is a proof however long it takes, so a longer limit can only turn
set-asides into proofs or failures.

**Change.**
- Golden (prove-mode) PDR limit: 600 s (`formal.GOLDEN_PDR_TIMEOUT`).
- Kill-mode PDR limit: unchanged at 120 s (`formal.KILL_PDR_TIMEOUT`). It is part of
  the mutant-equivalence budget behind the sealed manifest, so it is not touched.
- Every formal check now records its engine, time limit and elapsed time in the
  run's `evidence.json` (`FormalReport.checks`). Reports count the golden checks
  that used more than half their limit, so a verdict near the limit is visible.

**Effect.** Route-A numbers from runs before this change could be slightly low
for samples whose properties needed PDR for more than 120 s. The item-0 rescore
re-checks every sample with the new limit and attributes each status change to its
cause (see the next entries).

Also found while investigating, **not fixed**: counterexample traces are not
reproducible run to run (z3 returned a different base-case trace for the same
property). Route-B requests contain those traces, so route B cannot in general be
replayed from a cassette. Route-A requests contain no formal output, so route-A
replay is unaffected.

## 2026-11-14: gate/compiler bug, the gate accepted properties the compiler could not compile (fixed)

Found from formal-tool errors on the reference, not from mutants, so rule 1 is
not touched. The contract that broke: **everything the gate accepts must compile.**

- **`->` (boolean implication).** This is legal SystemVerilog, but it was not a token: the
  compiler emitted `grant [ 0 ] - > (...)` and Yosys failed. Affected: gpt-oss rr_arbiter
  s0, `a_r3_req0..3` = `(grant[i] -> $past(req[i]))`. These are correct R3 properties, and they
  were lost as "tool errors". Now `(a -> b)` compiles to `(!(a) || (b))` and `(a <-> b)` to
  `((!(a)) == (!(b)))`. Both must be inside parentheses, and both are covered by the
  differential test against the Python reference semantics.
- **Sequences mixed into `||` / `&&` / `|`.** Example: `req |-> ##1 g || ##2 g`, or
  `(g || ##1 g)`. This is not legal SVA (sequences join with `or`). The parser split at each
  `##` and kept `g ||` as a term, and nothing checked that a term was a complete
  expression. A parenthesised sequence slipped through too, because the parser strips the
  outer parentheses of a sequence. Now every term and every `disable iff` must be one
  complete expression. The gate message names `##[m:n]` and sequence `or` as outside the
  subset and teaches the idiom:
  `req ##1 req ##1 req ##1 req |=> g || $past(g) || $past(g,2) || $past(g,3)`.

**Sweep** (`tests/test_gate_corpus.py`, the 660 distinct properties the gate accepted in
`runs/`): before, **24 of 660** could not compile (all rr_arbiter: 4 `->`, 20 mixed
sequences); after, **0**. Those 20 are now rejected at the gate, the 4 are accepted, and
no other property changed status.

**Re-score** (`results/1114-102431_rescore`): route A of all 12 samples replayed from
the cassettes with the new gate and the 600 s golden PDR limit, with no API calls.
Gemma rr_arbiter s0/s1 recorded no gate-fix round, so their R6 properties, now rejected,
count as gate-rejected with no fix round.

| Route A, held-out | Before (`1114-084821_rescore`) | After (`1114-102431_rescore`) |
|---|---|---|
| rr_arbiter gpt-oss-120b | 21/36 = 58% [42-73%] | 21/36 = 58% [42-73%] |
| rr_arbiter gemma-4-31b-it | 21/36 = 58% [42-73%] | 21/36 = 58% [42-73%] |
| uart_tx gpt-oss-120b | 48/75 = 64% [53-74%] | 48/75 = 64% [53-74%] |
| uart_tx gemma-4-31b-it | 49/75 = 65% [54-75%] | 49/75 = 65% [54-75%] |

**No kill rate changed.**
- gpt-oss rr_arbiter s0 now keeps its 4 R3 properties: kept asserts 8 -> 12, and R3 leaves the
  "requirements left unchecked" list. They kill no held-out mutant that its other
  properties missed, so it stays 9/12.
- The Gemma R6 properties were never scored before (tool errors), and now are gate-rejected.

So the R6 blind spot is the model's: every R6 attempt in this campaign is either
wrong on the reference or not legal SVA.

**Status changes, by cause:**

| Cause | Properties |
|---|---|
| gate/compiler fix | 12 |
| time limit | 1 |

The time-limit case: Gemma uart_tx s1 `a_r3_busy_duration`, bounded -> kept. Its PDR job was
cut off at 120 s in both earlier runs (job folder with no `sby.log`) and passed in 118 s
this time. The report labels it "other (run-to-run difference)": the classifier only looked
at the new run's PDR time. It now also detects a cut-off job in the previous run. The
folder was not edited (rule 2).

**Report-wording bug in that folder:** report.md says kill rates were "carried over unless a
sample was replayed". Every sample was replayed and both kill matrices were re-run, so the
sentence is wrong for that folder. Fixed in the renderer, and the folder was left as written.
Golden checks within 2x of their time limit: 0 on both designs.

## 2026-11-14: X handling in the simulation monitor, and a time-0 reset race in the testbenches

**How it was found.** `xsim-check` runs the reference properties two ways: as our
compiled monitors in Icarus, and as native SVA in Vivado XSim (golden RTL plus
15 mutants per design, same testbench and seed). First run: 47 of 48 cases identical,
0 false alarms, 1 "XSim only" (fifo `ROR_002_L27`, `a_head_stable`).

**Monitor bug (simulation only).** SVA treats a boolean that evaluates to X as
false, and `$stable`/`$changed`/`$rose`/`$fell` compare sampled values with case
equality. In simulation, our monitor used `==` and `if (guard && !ok)`, so any X
passed silently. In the fifo case, the memory is not reset (spec R1), so `rd_data`
was X until written, and the X -> value step was a real `$stable` failure that only
XSim reported. Fix, in the simulation branch only:
- each term counts only if `=== 1'b1` (an X antecedent does not trigger; an X
  consequent fails);
- the sampled-value functions use `===`/`!==`.

The formal branch is unchanged: formal is 2-state, so no formal verdict and no kill
rate changed. A regression test pins six X probes to the failures XSim reports.

**The fix exposed an environment bug: a time-0 reset race.**
- All three testbenches started reset with a declaration initializer
  (`logic rst_n = 0`), and the designs reset asynchronously (`negedge rst_n`).
- XSim turns the time-0 X -> 0 on the design's `rst_n` port into a negedge and
  resets at time 0. Icarus does not, so the arbiter's `grant` was X until the first
  clock edge (5 ns). This was shown with the same small design in both simulators.
- The reference property `a_reset_grant_zero` (`!rst_n |-> grant == 0`, deliberately
  without `disable iff`) therefore sampled X at 5 ns in Icarus. Before the X fix,
  that passed silently. After it, the golden arbiter simulation failed, so it showed
  up as a false alarm in all 16 arbiter cases.
- The testbench's own reset check was not affected. It uses `grant !== '0` at the
  falling edges (10, 20, 30 ns), after the first rising edge has already cleared
  `grant`. The silent pass was in the property at the first sampled edge only.

**Testbench change (allowed by rule 1: found from a false alarm on the golden RTL,
not from mutants).** All three testbenches declare `rst_n = 1` and drive `rst_n = 0`
at 1 ns, before the first clock edge, so every simulator sees a real edge. The reset
release is unchanged (third falling edge, 30 ns). Golden simulation passes on all
three designs, with the same check counts as before (5427, 4003, 6000). Mutant
manifests and seals are untouched: they hash only the RTL and the mutants.

## 2026-11-14: addendum to the `$past`-depth finding, the four data-bit mutants no sample kills

The reviewer quantified the finding from rescore `1114-102431`
(`runs/uart_tx/1114-103641_rescore/kill_matrix.json`). Exactly 4 held-out mutants
are killed by **no** LLM sample (0 of 6): `SAH_005_L46`, `CRP_010_L46`,
`AOR_003_L59`, `CRP_017_L59` (checked against the kill matrix). All four corrupt
the data bits sent (`tx <= shreg[...]`). The reference properties and the testbench
both kill all four. That kill matrix does not record which reference property killed
them (attribution was off). The reviewer attributes them to the R5 data-bit
properties, which is consistent with the mutations. This is why every good uart_tx
sample stops at 21/25: the wrong `$past` depth in the R5 data-bit properties costs
exactly these four mutants.

## 2026-11-14: repair cases come from the dev split (P4b a); configurable visible judge

**Why.** Repair cases were drawn from the held-out mutants. A repair prompt shows the
buggy RTL, so every held-out mutant used as a repair case would end up in a prompt and a
cassette and would no longer be sealed. The repair score doesn't need unseen mutants: it
is graded by equivalence, which the model never sees. **No repair campaign has been run,**
so no held-out mutant has been exposed and no number changes.

**Change.** `campaign.repair_cases` draws VALID dev mutants, in the same fixed hash order.
A test checks that no held-out mutant is ever returned.

**Also (P4b d, groundwork for c).** The repair loop's visible judge is now a parameter
(`repair.VisibleJudge`: a property set, plus whether the testbench runs); the default is
the full judge used so far. An offline test produces PLAUSIBLE_INCORRECT for the first
time. It uses a FIFO bug where the count never decreases, and a scripted "fix" that
repairs the count but reads `mem[wptr]` instead of `mem[rptr]`. The weakened judge
(control-only properties, no testbench) accepts that fix, equivalence grades it
DIFFERENT, and the full judge rejects it. Which weakened judge each design uses for
real (P4b c) is not decided yet; it will be frozen before any run.

## 2026-11-14: realistic bugs reviewed and fixed before freezing; RESET_ONLY_DIFFERENCE grade

**Realistic bugs (P4b b).** The reviewer checked the 19 drafts against the reference.
Fixed before freezing:
- `RB_ARB_3` was an exact duplicate of dev mutant `ROR_001_L22` (loop bound `<=` -> `<`).
  It is replaced by a wrong wrap-around (`% (N - 1)` instead of `% N`, 3 lines).
  `bugs-check` now rejects any bug identical to a manifest mutant (whitespace- and
  line-ending-insensitive).
- The stored `lines_changed` was wrong for three bugs (18/37/51 instead of 1/2/1). My count
  compared lines by position, so a line inserted or deleted made every later line count, and
  the files had CRLF endings while the reference is LF. The size is now measured with a real
  diff on LF text, and the files are LF.
- "(multi-line)" labels were removed; two were wrong. Repair results will be split by the
  measured size: 13 single-line and 6 multi-line bugs.
- Freeze hashes are computed on LF-normalised text, so a checkout with different line
  endings does not look like tampering. The reference RTL bytes are unchanged (the mutant seal
  depends on them).

**Judge gaps found by the bugs are NOT patched** (reviewer ruling). `RB_ARB_4` is missed by
the reference properties, and `RB_UART_6` by the testbench; the full judge catches both.
Patching after seeing these bugs would make the reference environment's held-out score
non-blind again (as with the arbiter v2 caveat), and would remove holes the weakened-judge
runs are meant to expose. They are tracked in `docs/JUDGE_ESCAPES.md`.

**RESET_ONLY_DIFFERENCE (all designs).** uart_tx's spec never states `busy` during reset, or
what a reset in the middle of a frame does, and equivalence compares both. Instead of changing
the spec, which is a prompt input and would split past and future campaigns, a repair candidate
graded DIFFERENT gets a second check with `rst_n` held high after the initial reset. If it is
equivalent there, it is graded `RESET_ONLY_DIFFERENCE`, a separate bucket for a hand check. The
sealed mutant manifest is unchanged; mutant `SAH_001_L25` (state not reset) sits in this gap and
stays valid.

## 2026-11-15: a cut-off answer was scored as a model result (found by the reviewer; fixed)

**Finding.** Nothing recorded `finish_reason`. A scan of every recorded reply found exactly one
that was cut off by the reply budget: the first answer of **gpt-oss uart_tx s0** in campaign
`1113-204019` (cassette `uart_tx__groq_openai_gpt-oss-120b.jsonl`, line 0). It stopped with
`finish_reason: length` at 6000 of 6000 completion tokens, 3107 of them hidden reasoning, after
writing 14 assertions. It was the **6/25 = 24%** sample, pooled as if it were a result. It was an
infrastructure artifact (our budget), not a model result (rule 5). The other uart_tx samples used
4226 and 5094 tokens and stopped normally. The scan covered 93 successful replies in two campaign
folders (1113-180614: 17, 0 cut off; 1113-204019: 76, 1 cut off).

**Corrected number.** Route A, held-out, uart_tx, gpt-oss-120b: **42/50 = 84% [71-92%] over 2
samples** (was 48/75 = 64% [53-74%] over 3). Gemma uart_tx is unchanged at 49/75 = 65% [54-75%]
(its s0, 7/25, was not truncated, so Gemma's sample-to-sample variance is real). rr_arbiter is
unchanged. The earlier statement "the same model scored 24% and 84%" and "large sample-to-sample
variance" for gpt-oss on uart_tx came partly from this truncation. Folder:
`results/1115-091512_rescore` (the campaign rescored with truncation detection; no API calls).

**Fix.**
- `finish_reason` is recorded in every cassette entry. A reply that ends with `length` is kept as
  evidence and raises a typed `TRUNCATED` error (infrastructure): generation and gate-fix rounds give
  status TRUNCATED (in RETRYABLE), a feedback reply is `infra`, a repair reply is graded TRUNCATED and
  counted in its own report column, never against the model. Replays of old cassettes read the finish
  reason from `response_raw`, so they are faithful.
- A TRUNCATED sample is not re-run with the same budget (it would likely truncate again): a re-run needs
  a new budget and is a new, labelled run. gpt-oss uart_tx s0 has not been re-run.

**Earlier one-off runs.** No raw replies exist for them, but their `gen_result.json` records completion
tokens. The 2026-11-13 "84% then 20%" uart_tx pair used 4730 (prompt v2) and 4539 / 4595 (v3) completion
tokens, below the 6000 budget, so neither was cut off and the 20% run remains a real model misreading
(`tx_start` read as edge-triggered). This is an inference from token counts, not from `finish_reason`.
Only the two answers at exactly 6000 tokens (the campaign's s0 and its replay) were cut off.

**Provider.** NVIDIA serves `openai/gpt-oss-20b` but not gpt-oss-120b, and the 20b is a different model, so
it cannot replace it. gpt-oss-120b stays on Groq and Gemma on NVIDIA; every truncation will be counted.

## 2026-11-15: eligibility of the repair cases under the weak judge (frozen plans)

Of the 19 realistic bugs, the weak judge (`weak_ablation`: the design's ablation properties, no
testbench) is blind to 11 (58%, Wilson 95% [36-77%]); of the 18 dev-mutant repair cases, to 6 (33%
[16-56%]). This **suggests** that mutation scores flatter weak environments on real bugs, but at
these n the two intervals overlap and the difference is not statistically significant. The rr_arbiter
weak judge sees only 2 of its 12 cases (n = 2); weak-judge rates are pooled across designs with the
per-design n shown and never quoted for the arbiter alone.

## 2026-11-15: measured repair request sizes against Groq's 8,000-token limit (no budget set yet)

Measured with no API calls, for every plan case under both judges (full 37, weak 20), by building the
same requests `repair_case` builds. Tokens are estimated at 2.2 characters per token, the densest ratio
observed on recorded Groq calls (median 3.08), so the figures are conservative. A request fits if
prompt + reply budget <= 8,000 (Groq's free tier counts the reply budget). Largest requests per design:

| Design | 1st request | 2nd (after 1 reply + failure) | 3rd (after 2) | Reply budget with 500 margin: 1st only | 2nd | 3rd |
|---|---|---|---|---|---|---|
| fifo | 2,742 | 4,215 | 5,688 | 4,758 | 3,285 | 1,812 |
| rr_arbiter | 2,238 | 3,586 | 4,934 | 5,262 | 3,914 | 2,566 |
| uart_tx | 3,190 | 5,347 | 7,504 | 4,310 | 2,153 | **-4 (nothing fits)** |

The evidence message is only 665-824 tokens, so shortening evidence (the reviewer's step 3) cannot close
this gap: the growth comes from re-sending each earlier whole-module reply (about the size of the RTL) with
every retry. With the loop as built, three attempts cannot run on Groq's free tier for uart_tx at any reply
budget, and two attempts leave 2,153 tokens, below the ~3,000 the reviewer wanted. gpt-oss spends 3-5k tokens
on hidden reasoning before writing, so a budget this small would truncate often.

**Not decided here (needs a ruling):** retries as standalone requests (spec + RTL + latest candidate + latest
failure, no earlier turns), as route B's follow-ups have been since prompt v4. Every request would then be
about the size of the first one (worst case 3,190, giving a 4,310 budget for both models). That changes what
the model sees in a retry, so it needs a HISTORY entry and a version, and it is not a measured-neutral change.
No repair run has happened, so nothing has been exposed to it yet. The shared reply budget is not set.

## 2026-11-15: repair prompt r2: retries are standalone requests (reviewer ruling 10:30)

**Why.** The first repair loop (r1) was a conversation: every retry re-sent each earlier whole-module reply
plus the failure message. On Groq's free tier (8,000 tokens per request, reply budget included) that made
uart_tx's third request about 7,500 tokens by a conservative estimate, with no room for a reply (see the
measurement entry above). No repair run had been made against any provider, so r1 never produced a result.

**Change (repair prompt only; the SVA prompt, `PROMPT_VERSION = "v4"`, is unchanged).**
`REPAIR_PROMPT_VERSION = "r2"` (recorded in every repair result). Attempt 1 is as before. Every retry is ONE
standalone user message: the specification, the ORIGINAL buggy RTL, the model's latest attempt, a one-line
history per attempt so far ("rejected before any check (...)" or "did not pass the visible checks
(testbench ...; properties failed: ...)"), and the evidence for the latest attempt. Earlier whole-module
replies are not re-sent, so a request's size does not grow with the attempt number; the history keeps the
model from repeating a fix that already failed. Same format for both models; 3 attempts are kept. A test pins
this (two messages per request, only the latest candidate present, bounded growth).

The SVA campaign used the model's default settings; repair uses the same, unless the pilot (below) forces
`reasoning_effort: low`, in which case that will be stated here.

**Also added.** The repair loop records, per model call, prompt / completion / hidden-reasoning tokens,
`finish_reason` and the reply budget; `repair-run` runs the frozen plan's eligible cases with per-case
checkpoints (resume; infrastructure outcomes re-run only on request). A pilot run is engineering and is kept
in a `pilot` folder, never pooled into P5 numbers.

## 2026-11-15: repair reply budget decided by the pilot (4,800 tokens, both models)

**Real prompt sizes** (prompt-only calls to Groq with a 1-token reply budget, `results/1115-102503_pilot/calibration.json`;
usage.prompt_tokens from the provider): largest case per design, first request / retry-form request:
uart_tx 1,861 / 2,649; rr_arbiter 1,560 / 2,093; fifo 1,809 / 2,396 (3.0-3.65 characters per token). The
2.2 characters-per-token estimate in the entry above was far too pessimistic (it gave 3,190 and 4,500 for uart_tx).
By the reviewer's formula the budget is 8000 - 2649 - 300 = 5,051; **4,800** is used because a model's rewritten
module can be longer than the buggy RTL used in the calibration (about +250 tokens at +30%). One budget, the same
for both models, even though NVIDIA allows more.

**Pilot** (engineering, not results; never pooled into P5): gpt-oss-120b on Groq, full judge, prompt r2, budget 4,800,
one case per design (the largest evidence per design).
- `results/1115-102503_pilot` (first attempt): **INVALID.** The output folder was passed as a relative path; the
  simulator, which runs from inside its own folder, could not find its compiled file, so every testbench verdict was
  INCONCLUSIVE and the model was shown "INCONCLUSIVE" instead of the testbench errors. Its three case results are
  harness artifacts. (One of its 9 replies was cut off, at 4,213 hidden-reasoning tokens, while the model was
  working from that misleading evidence; not used for the decision.) The folder is kept as written; only its
  calibration data is valid.
- `results/pilot2_1115-103434` (fixed harness): **all three cases CORRECT on attempt 1** (fifo RB_FIFO_2, rr_arbiter
  RB_ARB_5, uart_tx RB_UART_7), testbench PASS, **0 of 3 replies cut off** (finish_reason `stop`; reasoning 490-751,
  completion 918-1,430 of 4,800). First-request prompt sizes equal the calibration. Twelve calls (two cases, six tries
  each) failed with a TLS certificate hostname mismatch for api.groq.com, a transient network problem on the campus
  network; infrastructure (rule 5), re-run after the certificate was valid again, certificate checking left on.

**Decision (reviewer's rule: 0-1 truncations -> use that budget for both models):** reply budget **4,800** for P5.
**Limits of the pilot:** all three cases were solved on attempt 1, so it never exercised a retry request or a longer
reasoning chain; truncation on harder cases and on retries is not ruled out. P5 records `finish_reason` for every call
and reports the TRUNCATED count (infrastructure, never a model failure). If many replies are cut off, the next step is
`reasoning_effort: low` for gpt-oss on repair only, labelled in every result (the SVA campaign used the default effort).

**Harness bugs found while piloting (all mine, all fixed, none changed a past result):** the relative output folder
(judges now use absolute paths; a case is refused before any model call if the testbench cannot give PASS or FAIL on
the original design; a simulator wrapper error on a candidate is `TOOL_ERROR`, infrastructure), and a retry after an
infrastructure failure that crashed on the old work folder (now archived beside the old result).

## 2026-11-15: repair campaign P5, gpt-oss-120b on Groq (`results/p5_groq`; reply budget 4,800, prompt r2, 3 attempts)

First measured repair results. Judges: `full` (testbench + reference properties) and `weak_ablation` (the design's
ablation properties, no testbench). Cases: the 19 frozen realistic bugs and 6 dev-split mutants per design, each under
the judges that fail it at the start (full 37, weak 20 = 57 case-runs). **n is case-runs; one run per case.** Intervals
are Wilson 95%. Report: `results/p5_groq/report.md` (`repair-report`).

| Judge | Case-runs | Infra | Scored | Solved of scored | PLAUSIBLE_INCORRECT of visible passes |
|---|---|---|---|---|---|
| full | 37 | 6 | 31 | 30/31 = 97% [84-99%] | 0/30 = 0% [0-11%] |
| weak_ablation | 20 | 3 | 17 | 17/17 = 100% [82-100%] | 0/17 = 0% [0-18%] |

fifo (21/21) and rr_arbiter (14/14) were solved in every case-run; **all 9 infrastructure outcomes and the single
genuine failure are uart_tx** (`RB_UART_4`, a multi-line realistic bug, VISIBLE_FAIL on all 3 attempts). 46 of the 47
solved case-runs needed one attempt (the other needed two). The weak-judge rate is pooled across designs (the arbiter's weak judge sees only
2 cases and is not quoted alone).

**Caveats that matter more than the headline.**
- **Truncation is concentrated on the hardest cases.** 7 of 62 replies (11%) were cut off by the 4,800-token budget,
  all in uart_tx, each after 4,441-4,798 hidden-reasoning tokens (finished replies: median 684, max 3,737). They are
  infrastructure (our budget), so they are excluded from the rates, but they are exactly where the model works
  hardest: the solved rate is **flattered**. 6 of 13 full-judge uart_tx case-runs are missing for this reason. The
  results say little about uart_tx.
- **No plausible-but-wrong repair appeared (0/47 visible passes)**, even under the weak judge. With n = 17 the true weak-judge
  rate could still be as high as 18%. The weak judge was only applied to cases it fails at the start, which are the
  cases where the model has real evidence; the 17 weak-blind cases were not run (their count is in the eligibility
  entry above).
- Provider errors: Groq's rate limits (HTTP 429), mostly the **daily token cap (200,000 tokens/day for this model on
  this account, 198,135 used)**. Two case-runs without any model reply were retried once (one solved, one hit the cap
  again, now waiting for the quota). One more (weak RB_UART_7) had a real failed first attempt and was NOT re-run
  (re-drawing it would replace a model answer).
- One model, one provider, one run per case, repair prompt r2 (never run before this campaign), default reasoning
  effort. Gemma (NVIDIA) has not been run.

**Next, not done:** the reviewer's fallback for many truncations (`reasoning_effort: low` for gpt-oss on repair only,
labelled, re-piloted) now applies to the campaign; it needs a ruling and fresh Groq quota. Gemma is a separate overnight run.

## 2026-11-15: P5 gpt-oss findings: bounds for cut-off replies, and what the zero means (reviewer rulings 20:15)

**Main finding.** The weak judge's danger is not accepting bad fixes; it is **not finding bugs at all**. Of the 37 repair
cases (19 realistic bugs + 18 dev mutants), **17 pass the weak judge from the start**, so they never reach repair
(realistic 11/19 = 58% [36-77%], mutants 6/18 = 33% [16-56%]; the intervals overlap, so the difference is suggestive,
not significant). Weak verification fails by silence. This comes from the frozen plans, not from either model.

**Zero wrong fixes, read carefully.** No plausible-but-wrong repair appeared in 47 visible passes (weak judge 0/17, whose
upper limit is 18%). Where the visible checks FAIL on a bug, gpt-oss fixed the actual bug; it did not game the checks.
This is a statement about gpt-oss on these cases, with one run per case.

**Bounds, not only exclusion.** Truncation (7 cut-off replies, all uart_tx) is infrastructure but not random: it hits the
hardest cases. Each rate now has two values: the **upper bound** (solved / scored, cut-off case-runs excluded) and the
**lower bound** (solved / (scored + cut-off), every truncation counted as a failure). The true rate lies between them,
because a cut-off reply's outcome is unknown. Provider errors stay excluded from both.

| gpt-oss-120b, repair prompt r2, budget 4,800 | Upper bound | Lower bound |
|---|---|---|
| full judge, all designs | 30/31 = 97% [84-99%] | 30/37 = 81% [66-91%] |
| full judge, uart_tx | 6/7 = 86% [49-97%] | 6/13 = 46% [23-71%] |
| weak judge, all designs | 17/17 = 100% [82-100%] | 17/18 = 94% [74-99%] |

(fifo and rr_arbiter are 100% under both bounds: no cut-off there.) The same rule is applied to the Gemma run.

**Reasoning length varies a lot between runs of the same case.** uart_tx `RB_UART_7` (full judge) sent the identical
request (1,861 prompt tokens) in pilot 2 and in P5: the pilot reply used 751 hidden-reasoning tokens and was solved on
attempt 1; the P5 reply used 4,798 and was cut off at the 4,800 budget. That is why a three-case pilot could not predict an
11% truncation rate.

**The one genuine failure, `RB_UART_4`** ("byte not latched": the data bits are taken live from `tx_data` instead of the
byte latched at acceptance), is in the same family as the SVA models' `$past`-depth mistake: a value captured at
acceptance versus used later in a sequence. A connection to note, not a claim of cause.

**Optional future work (not done):** a low-reasoning-effort re-run for gpt-oss on repair. It would measure a different
configuration, needs fresh Groq quota, and no conclusion above depends on it.

## 2026-11-16: P5 repair campaign, gemma-4-31b-it on NVIDIA (`results/p5_nvidia`; same plans, prompt r2, budget 4,800); both models compared

Same frozen plans as gpt-oss (full 37 + weak 20 = 57 case-runs, one run per case, 3 attempts). Report with bounds:
`results/p5_nvidia/report.md`; both models side by side: `results/p5_combined.md` (`repair-compare`). Wilson 95%.

| Judge | Model | Scored | Solved (upper / lower bound) | Not equivalent, of the visible passes | Cut off | Provider errors |
|---|---|---|---|---|---|---|
| full | gpt-oss-120b (Groq) | 31 | 30/31 = 97% [84-99%] / 30/37 = 81% [66-91%] | 0/30 [0-11%] | 6 | 0 |
| full | gemma-4-31b-it (NVIDIA) | 37 | 36/37 = 97% [86-100%] / same (no cut-off) | 0/36 [0-10%] | 0 | 0 |
| weak | gpt-oss-120b (Groq) | 17 | 17/17 = 100% [82-100%] / 17/18 = 94% [74-99%] | 0/17 [0-18%] | 1 | 2 |
| weak | gemma-4-31b-it (NVIDIA) | 20 | 16/20 = 80% [58-92%] / same | **4/20 = 20% [8-42%]** | 0 | 0 |

**The first plausible-but-wrong repairs.** Under the weak judge, Gemma produced 4 fixes that pass the visible checks and are
not equivalent to the reference (all uart_tx, all with equivalence DIFFERENT also when reset is held inactive, so none is a
reset-only difference): `AOR_004_L62`, `AOR_005_L70`, `ROR_004_L54` (mutants) and `RB_UART_7` (realistic). **Hand check
(diff against the reference): the four are the same mistake.** Each repaired the real bug (the reference line is restored)
and also changed `tx <= shreg[0]` to `tx <= tx_data[0]` at the start-to-data transition, with a comment claiming `shreg` "is
updated at the same edge". The first data bit then follows the live `tx_data` instead of the byte latched at acceptance,
which violates R2. The weak judge (`no_data`: no data-bit properties, formal only, no testbench) cannot see it. A check run
after the campaign (not part of it) shows the full judge's testbench FAILS on the two candidates tested (`AOR_004_L62`,
`RB_UART_7`), so the full judge would have rejected them. Same family as `RB_UART_4` and the SVA models' `$past`-depth
mistake (a value captured at acceptance versus used later).

**Reading the comparison with care.** Wrong fixes among weak-judge visible passes: Gemma 4/20 against gpt-oss 0/17. This
is suggestive but **not statistically significant** (Fisher exact p = 0.11 two-sided). The models also differ in provider,
tokenizer, queueing and hidden reasoning, and gpt-oss lost 3 weak-judge uart_tx case-runs (1 cut off, 2 provider errors), so
the sets of scored cases differ; the difference cannot be attributed to the weights alone. What the data support: the
weak judge can pass wrong fixes, here for a data-path mistake it cannot see, and a model-specific misconception (Gemma's
`shreg` timing) is exactly what a weak judge lets through. Under the full judge neither model produced one (0/30, 0/36).
The earlier finding stands: weak verification fails both by missing bugs (17 of 37 cases never reach repair) and, for some
models, by accepting a fix that adds a new one.

**Infrastructure on the Gemma run.** 0 replies cut off (Gemma spends no hidden reasoning tokens); failed calls: 48 HTTP 504,
21 network (campus login portal), 3 timeouts at 600 s. After the first pass 4 case-runs had no model reply at all
(1 server error, 3 certificate errors from the portal); only those were re-run (cases with any real reply are never re-run),
after which all 57 case-runs have a verdict. Two of the four re-runs turned out to be wrong fixes (`AOR_005_L70`, `ROR_004_L54`).

**Network-wait guard (new, tested).** The campus network sometimes logs the machine out and a login portal answers for the
provider, which shows up as `CERTIFICATE_VERIFY_FAILED` / "hostname mismatch". Certificate checking stays on (with it off
the API key would go to the portal). `ChatClient` now probes the provider every 60 s WITHOUT the key until it answers over
valid TLS (up to 8 h), then retries the same request; outage time does not use up retries, and each outage is logged in the
cassette and shown in the report. In the Gemma re-run it waited out one outage of 1,561 s (26 min) and went on.

## 2026-11-16: CORRECTION of the main P5 finding (reviewer rulings 09:50 and 11:20); the recurring theme; traceability closed

**Withdrawn.** Two sentences above are withdrawn. The 2026-11-15 entry "P5 gpt-oss findings" says: "The weak judge's danger is
not accepting bad fixes; it is **not finding bugs at all**" and "Weak verification fails by silence". The 2026-11-16 Gemma
entry says: "The earlier finding stands: weak verification fails both by missing bugs ... and, for some models, by accepting a
fix that adds a new one." The first two were disproved by Gemma's results, and the third wrongly says the earlier finding
"stands" when it had just been contradicted. HISTORY is a dated log, so those entries are not edited; this entry replaces
them.

**Corrected finding: weak verification fails in BOTH ways.**
* **(a) Silence.** 17 of the 37 repair cases pass the weak judge from the start, so they never reach repair: 17/37 = 46%
  [31-62%] (realistic bugs 11/19 = 58% [36-77%], dev mutants 6/18 = 33% [16-56%]; the last two overlap).
* **(b) Regressions.** A model repaired the reported bug and introduced a NEW one that the weak checks cannot see.
  Among weak-judge visible passes: Gemma **4/20 = 20% [8-42%]**, gpt-oss 0/18 = 0% [0-18%], pooled 4/38 = 11% [4-24%]. The
  gap between the models (Fisher exact p = 0.107) is not significant, and the models also differ in provider, tokenizer and
  hidden reasoning, so the two models are not compared on these few events. (gpt-oss's weak-judge denominator is 18, not 17:
  `ROR_003_L52` was solved after the Groq quota reset and is now counted.)
* **The full judge catches all four wrong fixes (post-hoc, not part of the campaign).** For each of the 4 Gemma candidates
  (`AOR_004_L62`, `AOR_005_L70`, `ROR_004_L54`, `RB_UART_7`) the testbench FAILS and the reference property `a_data_bit0`
  fails formally; 13 assertions were checked per candidate and the formal run is confirmed to have run (no property check
  errored). Source: `results/1116-114703_posthoc_full_judge` (`posthoc.json`, with each candidate file). This replaces the
  earlier two-candidate testbench-only check. Under the full judge neither model produced a wrong fix: 0/66 = 0% [0-6%].

**The recurring theme, as one finding.** "Data captured when a request is accepted, versus data read live later" appears
three independent times, in two models: (i) SVA generation: the `$past`-depth mistake, which costs exactly 4 held-out uart_tx
mutants (`SAH_005_L46`, `CRP_010_L46`, `AOR_003_L59`, `CRP_017_L59`) in every sample of both models; (ii) repair: gpt-oss's
only genuine failure, `RB_UART_4` (byte not latched; data taken live from `tx_data`); (iii) repair: all four of Gemma's
plausible-but-wrong fixes, which changed `tx <= shreg[0]` to `tx <= tx_data[0]`. A pattern across two models, not a claim
about its cause.

**Traceability gaps closed (RESUME section 8).**
* xsim-check: the per-case results of all three stages are committed in `results/1116-114716_xsim_check` (first run 47/48,
  after the X fix 32/48 because of the testbench reset race, final 48/48).
* Golden formal with the current judge: **all 35 reference assertions are PROVEN (unbounded)**: fifo 8/8, rr_arbiter 14/14,
  uart_tx 13/13; 25 closed by k-induction and 10 by PDR; 11/11 covers reached; no check within 2x of its time limit
  (slowest assertion 57 s). Source: `results/1116-115513_golden_reference`.
* The gate sweep after the fix, stated exactly: the gate accepts 640 of the 660 corpus properties and 0 of those 640 fail to
  compile; the other 20 (rr_arbiter, sequences mixed into `||`/`&&`/`|`) are rejected at the gate. (Before the fix 24 of the
  660 did not compile.) The `RESUME.md` draft had said "0/660 after", which was wrong.
* README: "9 operator families" is now "9 implemented; 8 produce mutants in these three designs, none produced a BOR mutant"
  (checked against `veriloop/mutate.py` and the manifests).
* gpt-oss `ROR_003_L52` (weak judge): CORRECT on attempt 1 after the Groq daily quota reset (`results/p5_groq`); the gpt-oss
  report and the combined table are regenerated. `RB_UART_7` (weak) stays excluded as ruled (a real attempt existed).

## 2026-11-16: v1 item A, pooled-sample ("union") scoring (V2_SPEC step A; no API calls)

**Idea.** A set of properties kills a mutant if any property in it fails. Every kept property was proven on the reference,
so the union of several samples' kept properties is sound, and its kill set is the OR of the samples' kill sets. Nothing is
selected using held-out information: all route-A samples with status OK are included (the cut-off gpt-oss uart_tx s0 is
excluded and listed; route-B detectors are never read). Source data: `results/1115-091512_rescore`; report:
`results/1116-125120_union` (`report.md`, `results.json`; `python -m veriloop union-report`, code in `veriloop/union.py`).

**Result (held-out mutants; n = samples; Wilson 95%; pooled samples share the same mutants, so the intervals are narrower than
the real uncertainty):**

| Design | Group | Samples | Single sample, mean | Union of every 2 samples, mean | Union of all samples |
|---|---|---|---|---|---|
| rr_arbiter (12) | gpt-oss-120b | 3 | 58% (9, 3, 9 of 12) | 75% | 9/12 = 75% [47-91%] |
| rr_arbiter (12) | gemma-4-31b-it | 3 | 58% (7, 7, 7 of 12) | 58% | 7/12 = 58% [32-81%] |
| rr_arbiter (12) | both models | 6 | 58% | 68% (15 pairs) | 9/12 = 75% [47-91%] |
| uart_tx (25) | gpt-oss-120b | 2 | 84% (21, 21 of 25) | 84% | 21/25 = 84% [65-94%] |
| uart_tx (25) | gemma-4-31b-it | 3 | 65% (7, 21, 21 of 25) | 84% | 21/25 = 84% [65-94%] |
| uart_tx (25) | both models | 5 | 73% | 84% (10 pairs) | 21/25 = 84% [65-94%] |

**What it shows: pooling adds almost nothing, because the samples' failures are shared, not random.** Every union equals the best
single sample (rr_arbiter gpt-oss 9/12, Gemma 7/12; uart_tx 21/25 for both models). The only gains in the "mean" columns come from
averaging away a weak sample (gpt-oss rr_arbiter s1 = 3/12; Gemma uart_tx s0 = 7/25). The held-out mutants that NO sample of either
model kills: **uart_tx 4** (`SAH_005_L46`, `CRP_010_L46`, `AOR_003_L59`, `CRP_017_L59`, as predicted: the `$past`-depth mistake) and
**rr_arbiter 3** (`AOR_004_L34`, `CRP_008_L34`, `CRP_009_L34`: all three change line 34 of the RTL, the reset value of the priority
pointer, i.e. requirement R1 "after reset, requester 0 has the highest priority"; no sample wrote a property that checks the first
grant after reset). So more samples from the same prompt would not help; the misses come from what the prompt, the grammar and the
models do not express. This is a statement about these 6 + 5 samples, not a general law.

**Sanity check (one real formal run per model, rr_arbiter).** The kept route-A properties of one model's OK samples were concatenated
(labels renamed `<label>__s<k>`, exact duplicate bodies dropped) and run through the real formal kill matrix on the held-out mutants:
gpt-oss killed 9/12, Gemma 7/12, and in both cases the killed SET equals the OR of the samples' kill sets (not just the count), so
the properties do not interact and the union method is sound. (gpt-oss: 32 properties kept of 34; Gemma: 18 of 45.)
A first run of the same command was discarded and re-run into a new folder because the second model's concatenated `.props` file
had overwritten the first's (a file-name bug of mine; the numbers were identical); the discarded folder was my own uncommitted
output.

## 2026-11-16: addendum to the union entry (reviewer's interpretation, gate A)

Pooling did not add coverage: the union of all samples never beats the best single sample (arbiter gpt-oss 9/12 = its best sample;
Gemma 7/12 in every sample; uart_tx 21/25 for both). The samples' kill sets are nested, not complementary: a weak sample misses what
the good ones catch, and the good ones all miss the same mutants. Pooling therefore protects against a bad draw (the union is never
worse than the best sample) but does not extend coverage. The remaining misses are systematic: uart_tx's 4 data-bit mutants (the
`$past`-depth / capture mistake) and rr_arbiter's 3 mutants on line 34 (`last <= IW'(N - 1)`, the reset value of the round-robin
pointer, i.e. R1 "after reset, requester 0 has the highest priority"), which no sample of either model kills. These two systematic
gaps are the ones to watch in the v2 campaign: the E5 report states, for the 3 arbiter line-34 mutants as for the 4 uart_tx ones,
which arms kill them and with which property type.

## 2026-11-16: grammar v5 (V2_SPEC B and C): bounded ranged delays in a consequent, and helper registers

**What changed.** The SVA subset gets a second version, v5, selected explicitly (`parse_*(..., grammar="v5")`; default and v1 behaviour stay v4).
(B) `##[M:N]` is accepted in a consequent only (0 <= M <= N <= 64, N-M <= 16, at most 32 combined alternatives; not in an antecedent, a cover or a plain
assertion; no `$`). It compiles to an OR over the alternatives. (C) `helper NAME [W-1:0] = EXPR when COND;` declares a capture register (initial 0, ignores reset,
at most 4, ports/parameters/literals only); a property reading NAME at an edge sees the value captured at the most recent EARLIER edge where COND was true.
New prompt text `SUBSET_RULES_V5` in `veriloop/prompts.py`; `SUBSET_RULES` and `PROMPT_VERSION = "v4"` are unchanged because no v4 run uses the new text
(the version is bumped to v5 when arm E1 starts using it). Gate messages say what IS allowed (bounded ranges, helper form) only under v5.
**Why.** Interview/campaign design: the v1 misses were systematic (uart_tx data bits, arbiter reset pointer); ranges and capture registers are the two
constructs the spec reviewer wants to test as remedies. No held-out result motivated the change (rule 1).
**Guarantees checked.** v4 is untouched: all 640 corpus properties v4 accepts (fifo 47, rr_arbiter 258, uart_tx 335; 20 rejected, all rr_arbiter) are accepted by v5 and compile to
byte-identical monitors. Differential test (monitor in Icarus vs Python reference semantics) matches exactly for ranges, for helpers, and for both together.
xsim-check (monitor vs native SVA in Vivado XSim, 15 mutants + golden, with 3 range and 2 helper probes per design): 16/16 identical on fifo, rr_arbiter, uart_tx.
**Expected limitation (not fixed on purpose).** arbiter R6 "a request that STAYS high is granted within N cycles" still needs the hold-and-look-back idiom, because
`req |-> ##[1:N] grant` is false when the request drops (that needs `throughout`, which stays out of the subset). Ranges help "within N" with a single-event trigger.
**Choices made.** The helper register is named exactly NAME in the monitor (names starting `vl_`, ports, parameters and keywords are refused, so no clash);
route B is refused with grammar v5; files that were already gated are read with grammar v5 (it accepts everything v4 does).

## 2026-11-16: spec v2 with worked examples (V2_SPEC G) and a prompt sentence for helper widths

**What.** `designs/rr_arbiter/spec_v2.md` and `designs/uart_tx/spec_v2.md` = the unchanged `spec.md` plus a `## Examples` section (4 and 3 worked
examples, each a table of clock edges with inputs and outputs). `spec.md` is not changed. New `veriloop/spec_examples.py` parses every table, builds an
Icarus testbench per example (inputs change on the falling edge, outputs checked with `!==` at each rising edge before the edge's update) and runs it on the
reference RTL: `python -m veriloop spec-examples designs/<d>`. All 7 examples PASS; a deliberately wrong example (a flipped output bit) FAILS (tests).
`generate_sva(..., spec_file=...)`, `gen-sva --spec`, `campaign --spec` choose the spec file; every sample and the campaign report record `spec_file` and
`spec_version` ("v1" = spec.md, "v2" = spec_v2.md). No API call was made.
**Why.** The golden-failure misreadings seen in v1: `tx_start` read as an edge instead of a level, when the byte is captured, "within N cycles" written as
"at N", and the arbiter's priority during idle cycles. An example pins each down. The examples were written from the requirements (not from mutants or RTL
internals) and then checked against the reference RTL by simulation, so they cannot say something the reference does not do.
**Prompt.** `SUBSET_RULES_V5` (not used by any run yet) gets one sentence in the helper paragraph, as ruled by the reviewer: "The helper's width must match the
expression's width; extra bits are dropped." `PROMPT_VERSION` is still bumped at E1.
**Not done yet.** REVIEW GATE G: the reviewer reads every example table before any API call.

## 2026-11-16: addendum to the spec v2 entry (pre-registration, reviewer's gate G ruling)

* The list of examples was fixed in V2_SPEC at 12:45 IST, BEFORE the union analysis (13:45) showed the arbiter's line-34 reset-priority gap.
  Arbiter E1 (rotation 0, 1, 2, 3 from reset) happens to exercise requirement R1 ("after reset requester 0 has the highest priority"); it was not
  chosen because of the gap. uart_tx E1 and E2 were chosen from the golden failures (byte capture timing, level-sensitive `tx_start`). No held-out
  mutant was looked at.
* Arbiter E3 (idle edges leave the priority unchanged) would also expose repair bug RB_ARB_4 (pointer advances when idle). That does not affect the SVA
  experiment: repair bugs are not SVA mutants.

## 2026-11-16: per-requirement generation mode (V2_SPEC D)

`generate_sva(..., mode="whole" | "per_requirement")`, `gen-sva --mode`, `campaign --mode` (recorded as `mode` in every sample and in the campaign report; a
resumed campaign must use the same mode). In `per_requirement` mode the spec's `**R<k> ...**` bullets (with their sub-bullets) are split off and one request is
sent per requirement: the same system prompt and user prompt as whole mode (rules, ports, parameters, FULL spec) plus "Write properties ONLY for requirement
R<k>: <text>. Every label must start with a_r<k>_ or c_r<k>_. Other requirements are handled separately." The answers' sva blocks are concatenated and the
pipeline continues exactly as before (gate, the same fix rounds over all rejected items, label de-duplication, golden check, coverage). Same reply budget per
request as whole mode. If any request fails (PROVIDER_ERROR or TRUNCATED) the sample has that infrastructure status, never a model failure, and is retryable with
`--retry-failed`. Usage is recorded per request as `sva_generate_r<k>`. Whether the mode helps is measured later in the campaign arms (E); nothing has been run.

## 2026-11-16: route C, mutation-guided refinement (V2_SPEC F1-F4, F7): built, not yet run against a model

**Purpose.** A sample's properties miss some DEV mutants. For each missed dev mutant the equivalence checker gives an input sequence on which the
correct design and the buggy design differ; route C shows the model that sequence as a table (inputs, correct outputs, buggy outputs; never any RTL, never the
mutant id or description) and asks for NEW properties that a correct design satisfies and the buggy behaviour violates. New properties pass the same gate (same fix
rounds), label de-duplication and golden check. The enlarged set is scored on the sealed HELD-OUT mutants (label `<model>::s<k>+mutant_refine`), so the score
measures whether learning from dev bugs generalises to unseen bugs.
**Leakage caveat.** Like route B, route C is reported separately, never as the headline: the tables show the correct design's behaviour, which leaks information
about the reference. It uses dev mutants only; held-out mutants are never used, shown or looked at (a test asserts that no held-out id and no RTL appears in any request).
**Method finding (found while building F1).** In a formal counterexample waveform of the miter, the registered outputs of a row are one clock behind the inputs of
the same row, compared with an ordinary simulation that samples outputs at the rising edge before the edge's update (the convention properties and the spec
examples use). A table taken straight from the waveform would disagree with how a property reads the same ports. So `veriloop/distinguish.py` takes only the INPUT
sequence from the formal trace and re-simulates both designs on it (Icarus); the tables show simulated outputs, and the sequence is kept only if the simulation shows a
difference (care conditions respected, unknown X values not counted as differences). A dev mutant with no such table (e.g. one that only differs through an
unreset register) is not shown and is listed as `no_table`. Route B's counterexample tables (`vcd.port_table`) were NOT changed by this entry; their output/input
alignment was not re-examined here.
**Built.** `distinguishing_table` (F1), `SVA_MUTANT` prompt (F3, new constant), `refine_route_c` in `gen_sva.py` (F4; per round: mutants shown, proposed / gated / proven /
golden-failed counts, dev kills before and after; infrastructure rules as route B), tests (F7). Scoring (F5) and the runs (F6) belong to step E.

## 2026-11-16: Gemma is dropped from v2 (owner's decision, 17:50 IST)

**Decision.** The v2 campaign (arms E0-E3, route C) runs gpt-oss-120b (Groq, reply budget 6,000, as in v1) and a third, larger NVIDIA model (reply budget 20,000,
labelled in every table; the model is chosen from the H smoke tests). Gemma-4-31b-it gets no new runs in any arm.
**Reason (owner).** In v1 SVA generation gpt-oss and Gemma were indistinguishable, so NVIDIA time is better spent on the third model.
**What stays.** Gemma's v1 results are unchanged and are Gemma's E0 (the v1 numbers). Gemma-specific v1 findings, such as its 4 plausible-but-wrong repairs in the weak
judge (4/20 visible passes), are untouched and still stand.
**What changes.** The v2 conclusions are about gpt-oss and the third model only: two models still answer "does a v2 change help across models?". Comparisons between
the third model and gpt-oss are confounded by the reply budget (20,000 vs 6,000) and must say so. Route C (F6a) runs on gpt-oss's E0 samples only, compared with gpt-oss's
route B. The third model needs its own E0 run (grammar v4, spec v1, whole mode) for comparability.

## 2026-11-16: route C request tables, three fixes (reviewer's gate F ruling)

`distinguish.py` now (1) never cuts off the start of a trace: every edge from 0 is kept, runs of 3 or more identical edges (every input and output of both designs
unchanged) are compressed to first row, `... (k identical edges skipped)`, last row, and a table still over 40 rows is not produced (the mutant is skipped and the reason is
logged in `no_table`); (2) writes values as SystemVerilog literals (`8'h02`, `4'b0101`, 1-bit as 0/1) like the spec; (3) the route-C prompt no longer shows the tool's
"Generated by <model> ..." header line (the model's own comments stay). Re-rendered request: `results/1116-1820_routec_render_v2/request_1_gemma_uart_tx_s0.txt`
(the first render stays as it was). Full suite 209 passed.

## 2026-11-16: third model chosen (H); prompt version v5 and arm labels (E1)

**Third model: `nvidia/nemotron-3-ultra-550b-a55b`, reply budget 20,000, one budget in all of its arms (reviewer's ruling 19:30).** Smoke tests on fifo, 1 sample each:
at a 6,000 budget Mistral Large 4 (`mistralai/mistral-large-4-1t-a52b`) and Nemotron 3 Ultra were both cut off (5,999 and 5,324 hidden-reasoning tokens); DeepSeek V4.1 Flash got HTTP
500 and, on a retry, HTTP 504 (no model reply; "flash" is a small variant and was not retried further). At a 20,000 budget and an 1,800 s timeout: Nemotron finished with finish_reason stop
(prompt 1,498, completion 3,752 of which 1,755 reasoning, 59 s; 27 properties proposed, 0 gate rejections, 11 kept, 9 failed the golden check); Mistral's call ended after about 3 hours with
`NETWORK: RemoteDisconnected` and no reply (infrastructure, never a model result; it was not usable in practice). Per the 16:40 rule (keep the model whose reply finishes and passes the gate) the
choice is Nemotron. Caveats: one sample each, and at 6,000 the same Nemotron prompt was cut off, so its answer length varies a lot between calls; comparisons with gpt-oss (reply budget 6,000) are
confounded by the budget and every v2 table says so.
**Prompt version v5 (E1).** `PROMPT_VERSIONS = {"v4": "v4", "v5": "v5"}`: v4 arms keep `SUBSET_RULES` and prompt version v4 (unchanged); arms with grammar v5 use `SUBSET_RULES_V5` (prompt version v5).
Every sample records `grammar` and `prompt_version`, `spec_file`/`spec_version`, `mode` and `max_tokens`; every campaign `results.json` and report header records `arm`, `grammar`, `prompt_version`,
`spec_file`, `mode`, `max_tokens`, `timeout_s`; `--resume` refuses to change any of them. Each campaign now also scores its kept properties on the DEV mutants (E4, free consistency check; held-out stays the score).

## 2026-11-16: gpt-oss moves to Cerebras for the v2 campaign (reviewer's ruling 21:25, owner has $5 of Cerebras credit)

**Why.** On Groq's free tier a request may hold at most 8,000 tokens (prompt + reply budget). With the v5 rules and the spec_v2 examples the gpt-oss prompt is about 2,350-2,720 tokens, so a
6,000-token reply budget does not fit (E2, E3), and one reduced budget for the whole ladder would have changed what v1's 6,000 meant. Cerebras serves `gpt-oss-120b` (the same open weights) with a
65k context and no such cap; prices on the owner's account: $0.35 per million input tokens, $0.75 per million output tokens. The reviewer's pessimistic estimate for everything left that uses gpt-oss is
about $1.65, so $5 covers it about three times.
**Consequences.** All v2 gpt-oss arms (E1-E3) and route C run on Cerebras at a 6,000 reply budget, plus a new baseline E0b (grammar v4, spec v1, whole mode, `--feedback 3`: route A and route B) so
the whole ladder and the route B vs route C comparison sit on one provider at one budget. Route C (F6a) runs on the E0b samples. The v1 Groq results stay v1 results; E0b against v1's E0 shows the
provider effect (same weights, different provider). **The v2 gpt-oss conclusions are Cerebras-only.** Nemotron (NVIDIA, 20,000) is unchanged.
**Engineering.** `cerebras` preset in `llm.PRESETS` (`CEREBRAS_API_KEY`, default model `gpt-oss-120b`); the account is on the "limited credits" tier, so requests to it are paced (13 s apart, 5 per
minute is the documented limit) and the rate-limit headers of every reply are recorded in the cassette (never the key); rate-limit waits are infrastructure. Spend guard (`veriloop/spend.py`): every
priced request is ledgered (`ledger/spend_cerebras.jsonl`, tokens x price; the API does not expose the remaining credit) and a request is refused with a typed `SPEND_CAP` error if the running total
plus its worst-case cost would pass $4 (auto-recharge stays OFF); every `results.json` records the running dollar total.

## 2026-11-16: Cerebras smoke tests (owner-approved)

`gen-sva designs/fifo --model cerebras:gpt-oss-120b --samples 1` and `gen-sva designs/uart_tx --model cerebras:gpt-oss-120b --samples 1 --grammar v5 --spec spec_v2.md --mode whole`
(runs/fifo/1116-213626_gensva_gpt-oss-120b_s0, runs/uart_tx/1116-213706_gensva_gpt-oss-120b_s0): both OK, finish_reason stop, no 429 and no retry; 5 requests, $0.0111 by the ledger.
The uart_tx E2-style prompt is **3,272 tokens** on the provider's own count (estimated 2,604 from characters: spec_v2's example tables tokenise worse than prose), so it would not have fitted Groq's
8,000-token request cap with a 6,000 reply budget, and the "fit the prompts" plan would have had to remove about 1,300 tokens. No rate-limit headers were captured (gen-sva keeps no cassette; the `/models`
endpoint sends none): the first campaign run records them.

## 2026-11-16: route-C driver and a run-folder collision fix

`python -m veriloop route-c <campaign folder> [--models ...] [--designs ...] [--rounds 2] [--batch 3] [--max-tokens 6000] [--arm ...] [--resume ...]` (`veriloop/route_c.py`) refines every OK route-A
sample of a finished campaign against DEV mutants (`gen_sva.refine_route_c`), scores route A and route C (`<model>::s<k>+mutant_refine`) on the sealed HELD-OUT mutants in one kill matrix per design, shows route B of
the same first answer beside them if the source ran it, and records dev kills before/after, proven new properties, infrastructure per request, tables skipped (with the reason) and the dollar total. One checkpoint per
sample; `--resume` skips finished ones. Held-out mutants are never shown to the model. Reported separately from route A (reference-informed).
Run folders are named by the second; two campaigns started in the same second collided (`FileExistsError`: the Nemotron E0 start failed at once while E0b was starting); `_results_dir` now adds a numeric suffix. No result was affected.

## 2026-11-17: gate bug found by the first v2 arm (Nemotron uart_tx): a bit-select after a sampled function was accepted but cannot be compiled

**Finding (reviewer, from the E0 Nemotron run).** In all three Nemotron uart_tx samples exactly one property ended as TOOL_ERROR: the long frame property (`a_r3_r5_frame`, `a_r5_frame_timing`, `a_r5_frame`).
Sample 0's, quoted: `a_r3_r5_frame: assert property (@(posedge clk) disable iff (!rst_n) (tx_start && !busy) |-> ##1 (busy && tx == 1'b0) ... ##1 (busy && tx == $past(tx_data, 5)[0]) ...` (the lines continue with
`$past(tx_data, 6)[0]` ... and then `$past(tx_data, 9)[1]`: it has the CORRECT capture timing that every v1 sample got wrong, a `$past` depth that grows by one per edge). The gate accepted it, the compiler emitted it
unchanged, and Yosys failed with `vl_props.sv:499: ERROR: syntax error, unexpected '['` (`runs/uart_tx/1116-224559_gensva_nemotron-3-ultra-550b-a55b_s0/golden_formal/assert_a_r3_r5_frame/sby/sby.log`).
Same class as the 2026-11-14 `->` bug: the gate accepted what the compiler cannot compile. Nemotron's uart_tx 23% is therefore depressed by our bug.
**Decision by tool, not by opinion.** A native-SVA probe in Vivado XSim: `$past(x, 5)[0]`, `$past(x)[3]` and `$past(x,2)[7:4]` all give `syntax error near '['` (VRFC 10-4982); `$past(x[0], 5)` and `$past(x[7:4], 2)` compile; `((x))[0]` is also rejected.
So the gate REJECTS a select after a call, with the message `a bit-select after a sampled function is not allowed; write $past(tx_data[0], 5)` (same text for `$rose/$fell/$stable/$changed`); `$onehot(x)[0]` and a select after a
parenthesised expression are rejected with their own messages that say what is allowed. Both grammars (v4 and v5) get the same rule; no property that compiled is affected.
**Sweep.** The gate corpus was rebuilt from ALL runs (`runs/**`, v1 and v2, properties from gated/final/feedback files and every raw model reply, including the v2 arms): 1,315 distinct property items seen; the gate before the fix accepted
1,035 of them and **3 of those 1,035 did not compile** (exactly the three Nemotron frame properties); after the fix it accepts 1,032 and **0 of 1,032 fail to compile** (`tests/data/gate_corpus/*.props` regenerated: fifo 97, rr_arbiter 456, uart_tx 479 accepted;
the old corpus held 660). New tests: the four rejected forms, the parenthesised case, the accepted select-inside form compiling in Yosys. The differential test gets no new leaf (the form is rejected).
**Consequence for the data.** E0 Nemotron's gate decision on those three properties changes; the offline replay (no API) of E0 into a new folder gives the corrected numbers (next entry); E0 itself stays as recorded.

## 2026-11-17: two process rules and the gpt-oss reply budget for the whole v2 ladder (reviewer's ruling 07:00)

**Rule: arms run one at a time.** No parallel campaigns, and no kill matrix runs while another heavy job does. E0b's uart_tx held-out matrix ran during the Nemotron campaign and had 39 near-limit checks and 6 PDR fall-backs; the survivors after a
fall-back included three of the four always-missed data-bit mutants (`CRP_010_L46`, `CRP_017_L59`, `SAH_005_L46`). Those E0b uart_tx kill numbers are suspect and are not used for conclusions.
**Reply budget 20,000 for gpt-oss on Cerebras, the same as Nemotron, for the whole v2 ladder (E0c, E1, E2, E3 and route C).** Reason (infrastructure, not a score): E0b had 2 of 6 answers cut off at 6,000 (5,339 and 5,997 hidden-reasoning tokens); the 6,000
budget only existed because of Groq's 8k cap, which no longer applies. Both models then have the same budget, which removes the budget confound between them. E0b stays a recorded run (it shows what the 6,000 budget did) but is not the ladder baseline; the
baseline is **E0c** (`--arm E0c --grammar v4 --spec spec.md --mode whole --max-tokens 20000 --feedback 3`). The v1-vs-E0b "provider effect" waits for E0c (one budget).
**Pacing for big budgets.** With a 20,000-token reply budget one request can use most of Cerebras's 30,000 tokens per minute, so the client now also waits until the request's tokens (prompt estimate + the whole reply budget) fit in the remaining tokens per
minute the last reply reported (a wait, not a 429 storm; rate-limit waits are infrastructure).

## 2026-11-17 (14:50 IST): kill-mode PDR limit 120 s -> 600 s for all future kill matrices (reviewer ruling 13:40)
Reason: on an idle machine uart_tx showed 5 near-limit checks and 3 PDR fall-backs; a fall-back to bounded checking can turn a real kill into a miss, so this is not a load effect. `formal.KILL_PDR_TIMEOUT` = 600 (the mutant manifest and its equivalence budget are untouched). Every report header now states the limit. Runs before this entry (v1, E0b, E0, the E0 replays incl. `results/1117-134226_rescore`) used 120 s; the offline re-run of matrices that had fall-back survivors is a separate pending task (new folders, no API). The Nemotron re-ask result (uart_tx 75/75) was produced at 120 s; a 600 s run can only turn fall-back misses into kills, never the reverse for a proven kill.

## 2026-11-18 (10:10 IST): audit of old kill matrices at the 600 s kill-mode PDR limit: no number changes
Reviewer ruling 2026-11-17 13:40, item 3. `python -m veriloop.killaudit` listed every committed kill matrix whose timing record shows a mutant that SURVIVED after a PDR fall-back: 5 matrices, all uart_tx (1 held-out: `runs/uart_tx/1116-224012_campaign`, E0b gpt-oss s0, survivors SAH_005_L46, CRP_010_L46, CRP_017_L59; 4 dev: survivor SAH_001_L25, the mutant in the known reset-spec gap). The affected detectors were re-run offline (no API, alone on the machine) at 600 s into new folders (`runs/uart_tx/1118-0919*_killaudit600` ... `1118-0955*`; report `results/1118-091913_killaudit`). **Result: 0 changed outcomes.** In 4 of the 5 re-runs no PDR fell back any more; in the last (`1117-152513_campaign_dev`, gpt-oss s2) one PDR still fell back at 600 s and SAH_001_L25 still survives (that mutant sits in the spec gap, so its survival is expected). Consequence: no v1 or v2 number changes; v1's frozen figures stand. Limitation: matrices from before the timing record existed (v1, early 11-13/14) carry no fall-back data and cannot be audited this way.

## 2026-11-19: V3 step S (term splitting) and step U (union of k): offline results; audit conclusion
**What was built (no API).** `sva_subset.split_consequent` / `property_text`; `gen_sva.split_failed`; `rescore --split-terms` (`veriloop/split_rescore.py`); `union-report` accepts a `+ split` folder and every standard table now shows "per sample" and "pipeline = union of k". Choices made: `property_text` prints every implication (`|=>` too) as `|->` with an explicit `##k` (same check); the base route-A verdict is NOT re-run, the recorded kept set is used as is, and only the parts of the asserts recorded as golden-FAILED are judged (same judge, same limits, vacuity probe); both columns are scored in one kill matrix at the 600 s limit.
**Soundness (S3).** Each part is implied by the original property (it is one conjunct of it), so a part that is PROVEN on the reference is a true statement about the reference; the AND of the parts equals the original except near reset (a part has a shorter history window and is judged a few edges earlier after reset; never weaker). Only PROVEN, non-vacuous parts are kept, as for every property. Ranged consequents and properties with alternatives are never split.
**Results (held-out, route A -> route A + split, pooled over 3 samples).** uart_tx: v1 73% -> 82% (91 -> 102 of 125; Gemma s0 7 -> 18 of 25), E0c 52 -> 52 of 75, E0 re-ask 75 -> 75, E1 gpt-oss 46 -> 62 of 75 (s0 6 -> 18, s1 18 -> 22), E1 Nemotron 55 -> 72 of 75 (s0 5 -> 22), E2 gpt-oss 69 -> 69, E2 Nemotron 72 -> 72. rr_arbiter: no change in any arm (23, 27, 23, 21, 19, 20 of 36; v1 42 of 72); not one arbiter assert had a part that was proven and kept (only 5 parts were tried in E2 gpt-oss s1, none kept): 137 of the 138 golden-failed arbiter asserts (all seven folders) were unsplittable (no fixed-delay consequent of 2+ terms); the reason was not examined further.
**Named mutants.** uart_tx data-bit mutants (SAH_005_L46, CRP_010_L46, AOR_003_L59, CRP_017_L59): with split they are newly killed in E1 gpt-oss s1 (by parts of `a_r5_data0` and `a_r5_data1`) and E1 Nemotron s0 (by parts of `a_r5_frame`, t4/t5 and t8); in every other sample they were either already killed or stay missed. The 3 arbiter line-34 mutants (AOR_004_L34, CRP_008_L34, CRP_009_L34): killed only in E2 Nemotron s0, and there already by route A, never by a part. Splitting does not reach them.
**Where splitting helps and where not.** It helps exactly where a long frame property fails on one wrong late term (the v5 `a_r5_frame` / `data` properties, Gemma v1); it does nothing once spec_v2 examples have made the whole property right (E2) and nothing on the arbiter. Held-out data were used only to report; no prompt, grammar or environment was changed because of them.
**Audit conclusion (reviewer's request).** The audit of old kill matrices at 600 s (entry 2026-11-18 10:10) changed 0 outcomes. So the four uart_tx data-bit misses are genuine misses of the model's properties, not a time-limit artifact.
**Union (U).** `union-report` was run on all seven split folders. Per sample vs pipeline: for uart_tx the pipeline (union of 3) is 88-100% in every arm even without split; split changes the union only where the union was below 100% in a way a part can fix (v1 Gemma, E1 gpt-oss: 22 of 25 both ways). The per-sample mean is where split shows.
**Folders.** `results/1118-153225_split` (E0c), `1118-162939_split` (E0 re-ask), `1118-170015_split` (E1 gpt-oss), `1118-185057_split` (E1 Nemotron), `1118-202111_split` (E2 gpt-oss), `1118-220624_split` (E2 Nemotron), `1119-000410_split` (v1); union folders `results/1119-0220*_union` to `1119-0225*_union`.

## 2026-11-19: V3 step D built (spec-example oracle and route D); nothing sent to any model
**Code (no API).** `veriloop/example_oracle.py` (D1-D2): the spec's example tables become traces; a Verilog "trace player" drives EVERY port (inputs and outputs) edge by edge and instantiates the compiled property monitor in Icarus; no RTL is compiled. `veriloop/route_d.py` (D3-D6): `refine_route_d` (the loop), `render_samples` / CLI `route-d-render` (REVIEW GATE D, no API), `oracle_audit` / CLI `oracle-audit`. New prompt constants `SVA_EXAMPLE*` in `prompts.py` (a new constant; no existing prompt changed, so `PROMPT_VERSION` stays). Tests: `tests/test_route_d.py`, 13 tests.
**Leak-free by construction.** A request holds only: the spec, the port table and parameters, the model's own property text (and its own helper registers), the example name and edge, rows copied from the spec's example table, and one nudge line for requirements without an assert. Route D never uses the golden result, a counterexample, a mutant or RTL; a test checks a rendered request for miter names (`r_x`/`c_x`), mutant ids, the words counterexample/golden/mutant/formal/RTL (outside the route-A prompt and spec), RTL lines, and that every table row shown is a row of the spec.
**Problem found and fixed while building D2 (record, because it would have fed the model wrong feedback).** (1) The monitor follows SVA's four-state rule (an `x` boolean is false, so an `x` consequent FAILS), so driving unspecified cells as `x` made reference properties "fail" on `...` stretches. (2) First fix, "a failure counts only if it happens under every fill (all 0, all 1, 4 random)", was also unsound: a term such as `tx == 0 && busy == 1` over two unknown cells is false under all-0 and all-1 and under about a third of random fills. It showed up as 10 "failing" properties for Nemotron E2 uart_tx s1 while that sample had 1 golden failure. Final method: record the value of every term per edge in a run with unspecified cells = `x` (four-state operators give 0/1 only when the answer does not depend on the unknown bits) and under 6 fills; an attempt fails for sure only if every antecedent term is 1 and, in each consequent alternative, some term is 0, in all runs. A regression test covers the conjunction case. The two scratch render folders from the first attempts (`1119-095848_routed`, `1119-095951_routed`, `1119-100215_routed`, `1119-100325_routed`) were deleted by me (my own uncommitted output, wrong numbers).
**Soundness and recall of the oracle** (`results/1119-100458_oracle_audit`, the four E1/E2 folders, 24 samples): of 206 properties PROVEN on the reference, 0 fail an example (an example is a real trace of the reference, so this is the soundness check); of 109 golden-FAILED asserts an example catches 40 (37%). So route D can only correct what the examples reach; the golden check stays the final judge.
**Icarus limitation.** Icarus cannot parse a unary operator directly before a reduction (`!|grant`); Yosys can. Such properties cannot be played on the examples: they are listed as `unchecked_icarus` in the round log and still face the golden check. The monitor generator was not changed.
**Choices made.** Base = `gated.props` (gate-accepted, not golden-checked); "no proposed assertion" = no gate-accepted assert with that requirement label; a property the model leaves out, or whose correction the gate rejects after the usual fix rounds, is dropped; a property that still fails an example after the last round stays in and is removed by the golden check; the failing edge is the monitor's completion edge and the attempt start is that edge minus the property's length; the model's helper registers that the failing properties read are shown with them (its own text, unchanged); at most 5 failing properties per request, 2 rounds, the coverage nudge only in the first request of round 1.
**REVIEW GATE D material (no API).** Rendered requests for every OK E2 sample: `results/1119-100916_routed` (E2 gpt-oss) and `results/1119-101026_routed` (E2 Nemotron), each `requests/<design>__<model>_s<k>__r<n>.txt` plus `report.md`. Properties failing an example per sample (gate-accepted set): gpt-oss rr_arbiter 3, 0, 4, uart_tx 2, 1, 1; Nemotron rr_arbiter 1, 1, 0, uart_tx 1, 1, 0. Requirements nudged: uart_tx 1-2 per sample, rr_arbiter 0 (Nemotron s2: 3).

## 2026-11-19 10:54 IST (2026-11-19): V3 M1: behaviour indicators, dev mutant lists FIXED BEFORE any sample is looked at
Chosen by reading the dev mutants' descriptions and RTL lines only (`designs/*/mutation/manifest.json`, `designs/*/rtl`); no sample result, held-out result or kill matrix was consulted. Dev split only (V3_SPEC M1).
* **uart_tx "data path captured"** = the sample's properties kill at least one of: `SAH_002_L35` (the byte is never latched: `shreg` keeps its old value), `CRP_009_L45` (`bit_idx` starts at 1 instead of 0), `SAH_008_L58` (`bit_idx` is not incremented), `SAH_009_L59` (`tx` keeps its old value instead of the next data bit), `CNI_005_L54` and `ROR_004_L54` (the "last data bit" test is negated: the frame leaves the data state after the wrong number of bits). Left out on purpose: tick/timing mutants (L38, L42, L43, L52, L62, L70, L68), state-machine ones (L25, L33, L35 start, L37, L48), because they change when, not what, tx sends.
* **rr_arbiter "reset priority captured"** = the sample's properties kill `SAH_001_L34` (the pointer `last` is not set to N-1 at reset, so requester 0 is no longer searched first). It is the only dev mutant that changes the pointer's reset value or the first-grant priority (the other dev mutants change the search, the grant for a request, or the update of `last` after a grant). One mutant makes the indicator coarse; say so wherever it is reported.
* Held-out lines these stand in for: uart_tx L46/L59 (data bits), rr_arbiter L34 (reset pointer). Held-out results were not used to pick the lists.

## 2026-11-19: V3 M2 code, route-D driver, REVIEW GATE D wording fix and oracle recall by design
* **Gate D wording fix** (reviewer 2026-11-19 11:05): the route-D request now says "Rows of Example E1, edges 1 to 3 (the property's window, including the edges it looks back at; rows marked ... are not specified)" and the first edge named is the first row actually shown (test added). No other prompt text changed.
* **Oracle recall by design** (`results/1119-100458_oracle_audit`, 24 E1/E2 samples): the examples catch 19 of 30 golden-failed uart_tx asserts (63%) and 21 of 79 rr_arbiter asserts (27%); 0 of 206 proven properties fail an example (no false alarms). The arbiter number is low because the failed arbiter properties are mostly wrong about order and starvation, which the four arbiter examples only partly cover.
* **M2 code** `veriloop/indicators.py` (`python -m veriloop indicators <folders>`): per sample, "captured" = kills at least one mutant of the lists logged above (dev split only), Wilson interval per arm; route-B (`+fb`) columns are skipped (rule 3). Run on the six E0c-E2 folders: `results/1119-105521_indicators`. uart_tx data path: E0c gpt-oss 2/3, E0 Nemotron (re-ask) 3/3, E1 gpt-oss 2/3, E1 Nemotron 2/3, E2 gpt-oss 3/3, E2 Nemotron 3/3. rr_arbiter reset priority: 0/3 in every arm except E2 Nemotron 1/3 (s0). Coarse (one mutant for the arbiter).
* **Route-D driver** `veriloop/route_d_driver.py` (`python -m veriloop route-d <sources...>`): pools finished folders with the same grammar and spec (E2 and E2more), numbers samples across sources (E2more s0-s4 become s3-s7), runs route D per sample (checkpoint per sample, `--resume`), then one held-out and one dev kill matrix per design with columns `<model>::s<k>` (route A as recorded), `+examples`, `+examples_split`. Identical property sets are judged once (aliases recorded), because the uart_tx kill matrix costs about 8 minutes per detector. Test: `tests/test_route_d_driver.py`.

## 2026-11-20: V3 R2 done, R3 summary written; E3 and route C DROPPED for v2 (reviewer decision 2026-11-20 09:55)
* **R3** (`results/1120-120216_v3_summary`, `python -m veriloop v3-summary --routed results/1119-172642_routed_run results/1120-042241_routed_run --splits results/1118-202111_split results/1119-141522_split results/1118-220624_split results/1120-020745_split`): n = 8 samples per model and design (Nemotron rr_arbiter n = 6: two E2more samples TRUNCATED at 20,000 reply tokens, infrastructure, not re-sampled; the arbiter makes Nemotron think far longer than the UART does). Held-out, pooled over samples (intervals too narrow: shared mutants): uart_tx gpt-oss A 163/200 = 82%, A+split 163, D 191/200 = 96%; Nemotron A 172/200 = 86%, A+split 188/200 = 94%, D 200/200 = 100%. rr_arbiter gpt-oss A 54/96 = 56%, D 58/96 = 60%; Nemotron A 37/72 = 51%, D 48/72 = 67%. Union of k: uart_tx 25/25 in every variant for both models; rr_arbiter gpt-oss 9/12 for A and D (never killed: AOR_004_L34, CRP_008_L34, CRP_009_L34), Nemotron A 11/12 (misses CNI_003_L37), D 12/12.
* **Reading.** Route D and splitting fix the UART's bad draws (the per-sample mean rises; the union of k was already 100%). Splitting adds nothing once route D is applied. On the arbiter route D helps in few samples (gpt-oss one, Nemotron two); the line-34 reset-pointer mutants stay unkilled by gpt-oss in all 8 samples, and Nemotron kills them only after route D.
* **E3 (per-requirement generation) and route C are dropped for v2**: sampling noise beats prompt-level changes; two method changes (split, route D) explain the UART and the arbiter's failures are logic errors that no input change moved; E3 is another input change and route C is another reference-informed route (like B). Both stay documented as built-but-not-run (code and tests remain).
* **Indicator bug fixed** (`veriloop/indicators.py`): the route-D driver judges identical property sets once; the indicators tool did not resolve those aliases and undercounted route-D samples. Now it does; test `test_route_d_aliases_count_for_every_sample_they_stand_for`.

## 2026-11-20: Q1, repair with both v2 models (same frozen plans, prompt r2, 3 attempts, reply budget 20,000, one run per case)
* gpt-oss on Cerebras (`results/q1_cerebras`, ~1 h, 0 infra, 0 truncations): full 34/37 = 92% [79-97%], weak 19/20 = 95% [76-99%]; PLAUSIBLE_INCORRECT 0/34 (full), 1/20 (weak, uart_tx ROR_003_L52). Unsolved under the full judge: uart_tx ROR_003_L52, ROR_004_L54, SAH_002_L35.
* Nemotron on NVIDIA (`results/q1_nvidia`, ~3.5 h): full 33/35 = 94% [81-98%] upper bound, 33/37 = 89% lower bound (2 uart_tx realistic case-runs TRUNCATED at 20,000, RB_UART_3 and RB_UART_5: infrastructure, bounds shown, not re-run); weak 20/20 = 100% [84-100%]; PLAUSIBLE_INCORRECT 0 in both. Unsolved: rr_arbiter LND_001_L23 and RB_ARB_2 (3 attempts, two of them COMPILE errors first). 6 recovered network/server errors, none ended a case-run.
* Comparison (`results/q1_combined.md`, made by `repair-compare` of p5_groq, p5_nvidia, q1_cerebras, q1_nvidia): different provider and budget (P5 4,800 vs Q1 20,000), so differences are not attributable to the weights. The P5 gpt-oss truncations (6 on the full judge) are gone at 20,000 (full lower bound 81% -> 92%). Gemma's weak-judge uart_tx PLAUSIBLE_INCORRECT rate (4 of 9) is not repeated by either v2 model (1 of 9 and 0 of 9). Caveat: the combined report's header text still says "reply budget 4,800 for both"; it is a fixed string in the tool and is wrong for the Q1 rows (not edited by hand; fix the tool text before quoting).

## 2026-11-20: Q1 item 1: hand check of gpt-oss's PLAUSIBLE_INCORRECT (uart_tx ROR_003_L52, weak judge, attempt 3)
* **What the bug was.** Evidence in the case: the weak judge's formal run failed `a_stop_bit` (ROR_003_L52 breaks the stop-bit logic). Attempts 1 and 2 stayed VISIBLE_FAIL (`a_accept`, `a_start_bit` failing: the model restructured the idle/start code and broke acceptance); attempt 3 (24 lines changed) passed the weak judge's visible checks.
* **Diff of attempt 3 against the reference RTL** (`results/q1_cerebras/uart_tx/weak_ablation/work/ROR_003_L52/attempt_3/uart_tx.sv`): the stop-bit bug is gone, but the model rewrote the data path. The reference sets `tx <= shreg[0]` on the START->DATA transition and `tx <= shreg[bit_idx + 1]` at each bit boundary, so each bit is on the line from the first edge of its period. The candidate instead sets `tx` only when `tick == 0` inside S_DATA, one clock late, and drives `tx <= 1'b0` every S_START cycle. Effect: every data bit appears one clock late (start bit B+1 cycles, bit 7 B-1 cycles), which violates R5 (`tx` = `tx_data[i]` at edges t+1+(i+1)B ... t+(i+2)B). The equivalence check says DIFFERENT, and still DIFFERENT with reset held inactive, so it is not a reset-only difference.
* **Is it the same family as Gemma's two?** No. Gemma's (AOR_004_L62, RB_UART_7) read the live `tx_data[0]` instead of the byte latched at acceptance (an R2 error, "capture vs live data"). This one latches correctly (`shreg <= tx_data`) and breaks the TIMING of the data bits (R5), a rewrite of the data path that was larger than the bug. What they share: the weak judge (ablation `no_data`: no data-bit properties, formal only, no testbench) cannot see any data-bit error, so any data-path damage passes it.
* **Post-hoc (not part of the campaign; labelled):** the full judge REJECTS this candidate: the testbench FAILS with 424 failed checks ("tx mismatch ... age=17"), and 8 of 8 data-bit properties (`a_data_bit0` ... `a_data_bit7`; 6 listed in the evidence) fail formally with a counterexample. Method: `repair.collect_evidence(design, candidate, work, FULL_JUDGE)` on the saved candidate, in a scratch folder outside `results/`.
* **Count for the RESUME.** Plausible-but-wrong of the weak judge's visible passes: Gemma 4/20 (P5 file: 4 of 20 case-runs), gpt-oss Groq 0/18 case-runs that passed, gpt-oss Cerebras 1/20, Nemotron 0/20 (the combined report counts: groq 0 of 18 visible passes).

## 2026-11-20: Q1 item 2: repair-compare header fixed
`veriloop/repair_report.py` `combined_report`: the header claimed "reply budget 4,800 for both", which is wrong for the Q1 rows. The reply budget and prompt version now come from each folder's results and appear in each row (`p5_*`: 4,800; `q1_*`: 20,000), and the header says rows with different budgets are compared only as labelled. Test updated. Regenerated into a NEW file, `results/q1_combined_v2.md` (`results/q1_combined.md` is kept as first generated, with the wrong header text; do not quote it).

## 2026-11-21: RESUME section 10 (v2 results) FROZEN at commit 321ed35
Reviewer's five corrections applied (route B is reference-informed and lives in the v1 sections, its accounting having been fixed on 2026-11-14; arbiter R6 is "No starvation"; all 4 of Gemma's plausible-but-wrong repairs were hand-checked in v1; gpt-oss Groq weak = 0/18; the select-after-call row rewritten). No number changed. The v2 headline: SVA route D, uart_tx gpt-oss 191/200 = 96%, Nemotron 200/200 = 100%, rr_arbiter gpt-oss 58/96 = 60%, Nemotron 48/72 = 67% (route A: 82%, 86%, 56%, 51%); repair Q1 full judge gpt-oss 34/37, Nemotron 33/35 upper / 33/37 lower, weak judge plausible-but-wrong 1/20 and 0/20.

## 2026-11-21: Phase 2 P1: sealed environment assumptions (formal and simulation); a model-written assume could constrain the golden check (fixed)
* **What was added** (`veriloop/assumptions.py`, design.json key `"assumptions": {"file", "sha256"}`): one hand-written file of `assume property` items per design, labels `env_*`, no helpers, frozen by a sha256 that is checked at every use (an edit after review breaks the seal; `python -m veriloop assumptions-check designs/<d> --seal` writes it after the reviewer has read the file). `run_formal` and `run_sim` add the assumptions to every property text automatically (the reference properties, a model's properties, the ablation sets, the mutant kill checks all see the same environment). A property text that itself contains an `assume`, or a label starting `env_`, is refused. Every assumption gets a reach cover (the whole sequence, antecedent and consequent), checked by formal on the reference design with ALL assumptions in force: NOT_REACHED means over-constraining or contradictory. The reference testbench is run against the assumptions: in simulation an assumption is a monitor printing `[VL_ASSUME_FAIL]`, and `run_sim` returns INCONCLUSIVE ("the testbench violated environment assumptions"), never PASS (this part of `judge.py` already existed).
* **Not yet covered:** equivalence checking of repair candidates (`equiv.py`) does not use the assumptions; it is added before the first APB repair run (needs the monitor on the miter's shared inputs). Designs without an assumptions key are unchanged.
* **Bug found while building it (`gen_sva._classify`):** a model's own `assume` item was passed into the golden formal run, where `run_formal` applies every assume to every other property's check, so a model could have constrained the judge (e.g. `assume !tx_start` turns a false property into a proven one). It was only filed under "assumes" afterwards. Now such items are split off BEFORE the formal run and only reported. Regression test `test_a_model_written_assume_never_reaches_the_formal_run` fails without the fix. Impact on past results: none found (0 of 508 recorded gensva property files contain the word "assume"; the prompts never mention assume), so no number changes.
* **Tests:** `tests/test_assumptions.py` (8: seal and tamper, model assume refused, reserved labels, assume-only file, reach-cover text, an assumption turns a FAILED property PROVEN, over-constraining caught by the cover, a testbench that breaks an assumption is INCONCLUSIVE, the classify regression) and the differential test extended (`test_assume_monitor_matches_reference_semantics`, 3 seeds: an assume fails on exactly the edges where the Python reference semantics says, printed as VL_ASSUME_FAIL, never as an assert). Related suites (judges, pipelines, subset, gate corpus, repair judges, per-requirement): 92 passed.

## 2026-11-23: Phase 2 REVIEW GATE P2 item 5: the sealed assumptions now apply to every equivalence check too
* `veriloop/equiv.py`: if the design has sealed assumptions, the miter instantiates the assumptions' monitor on the shared inputs (and the reference's outputs), so a mutant or candidate that differs only when the master breaks the protocol is EQUIVALENT. All equivalence paths go through `check_equivalence`: the mutant manifest (`qualify.build_manifest`), repair grading, realistic bugs, `distinguish`. Reference-property proofs, golden checks, ablation sets and kill matrices already used the assumptions through `run_formal` (P1); the testbench through `run_sim`.
* `veriloop/qualify.py`: the manifest records `assumptions_sha256` and `load_manifest` refuses to load under different assumptions ("rebuild the manifest"). Designs without assumptions record "" and are unchanged (existing manifests still load).
* `veriloop/assumptions.py`: the file may also hold hand-written `reach_*` covers (run only by `assumptions-check`, never merged into property runs), for scenarios the assumptions must leave possible (APB: reset falling right after a setup edge).
* Tests (`tests/test_assumptions.py`, now 12): a candidate that differs only when b = 0 (illegal under the assumption) is EQUIVALENT with the assumption and DIFFERENT without; a mutant that differs only under illegal traffic survives the kill check; manifest hash mismatch refused; hand-written covers run in the check only.

## 2026-11-23: Phase 2 P3 (APB timer): RTL, testbench, assumptions, reference and ablation properties, mutants built, baseline; NOT sealed (waiting for the reviewer's baseline check)
* **Spec changes from REVIEW GATE P2** (`designs/apb_timer/spec.md`): M2 and M3 now have the `rst_n`-low escape, reset may interrupt a transfer, and "a transfer interrupted by reset has no effect" is stated (also in R1). `spec_notes.md` records the reviewer's answers. The spec is unchanged otherwise. Examples E1-E5 are not written yet (they need the reference RTL, which now exists; to be written and checked next, from the requirements, not from the mutants).
* **Design files:** `rtl/apb_timer.sv` (77 lines), `tb/apb_timer_tb.sv` (model written from R1-R8, master obeys M1-M4, 40,000 cycles, coverage thresholds: expiries, one-shots, reloads, set-wins-over-clear, LOAD and CTRL writes at an expiry edge, unmapped transfers, resets right after a setup edge), `props/apb_timer.assume` (M1-M4 as sealed assumptions plus 4 hand-written reach covers, hash in design.json), `props/apb_timer.props` (24 asserts, 4 helpers: shadows of the software-written registers), `props/ablation_no_counting.props` (10 bus-level asserts: everything that needs the counter or the flag is removed; registered in `ABLATIONS` in `campaign.py` and `repair_plan.py`; the weak-judge choice is proposed here and must be frozen by the reviewer before any repair run).
* **Checks on the reference:** all 24 properties PROVEN and non-vacuous (30 s); `assumptions-check`: all 8 covers REACHED (including "reset falls right after a setup edge") and the testbench obeys the assumptions (`results/1123-185427_assumptions_apb_timer`); the testbench passes on the reference (160,008 checks, 0 errors; 4,041 expiries, 136 set-wins, 238 LOAD-at-expiry, 188 CTRL-at-expiry, 262 resets right after a setup edge).
* **Mutants** (`python -m veriloop mutants designs/apb_timer --build`, the equivalence checks run under the sealed assumptions): 90 candidates: 86 VALID (**43 dev, 43 held-out**; target 40-60 met), 2 EQUIVALENT (`SAC_004_L33`, `SAC_009_L40`: right-hand side stuck at 0 on a reset value that is already 0), 2 STILLBORN. Manifest records `assumptions_sha256`. It is committed but **not frozen**: the held-out seal is only to be treated as sealed after the reviewer's baseline check; if anything in the RTL, testbench or assumptions changes, the manifest is rebuilt.
* **Baseline** (`results/1123-185708_baseline`, all 86 valid mutants, dev + held-out): testbench 86/86 = 100% [96-100%]; reference properties 83/86 = 97% [90-99%]; ablation `no_counting` 56/86 = 65% [55-74%]. The 3 mutants the reference properties miss are reset-value mutants (`CRP_016_L48` load_q reset 8'h00 -> 8'h1, `CRP_017_L49` cnt reset 1'b0.. see list, `CRP_020_L52`: constants on the reset branch): properties are disabled while reset is low and cannot see the first edges after reset (the same limit as the UART's reset gap, `SAH_001_L25`).
* **Correction to the baseline bullet above (checked against the RTL):** the 3 mutants the reference properties miss are all constants on the reset branch: `CRP_016_L48` (the count resets to 1 instead of 0), `CRP_017_L49` (`enable` resets to 1), `CRP_020_L52` (`flag` resets to 1). The explanation stands (properties are disabled while reset is low and cannot see the first edges after it); the earlier wording "load_q" and "cnt reset 1'b0.." was wrong.

## 2026-11-23: APB timer: spec_v2.md examples E1-E5 written and checked; the 3 reference-property escapes stay unfixed (reviewer ruling 2026-11-23 20:15)
* **Examples** (`designs/apb_timer/spec_v2.md` = spec.md + section Examples): E1 LOAD = 2 with auto-reload (count, flag, irq; R2, R3, R5, R6, R7, R8), E2 one-shot expiry, enable cleared, flag cleared by writing 1 (R5, R7, R8), E3 unmapped read and write with PSLVERR and no effect (R3, R4, R5), E4 a LOAD write at the expiry edge wins over the reload (R5, R6, R7), E5 a write interrupted by reset has no effect (R1). Chosen from the requirements (as approved at P2), predicted by hand from the spec text, then run with `python -m veriloop spec-examples designs/apb_timer`: **5 of 5 PASS on the first run**, so the spec-vs-RTL cross-check found no disagreement (nothing changed in the RTL or the spec). No example was chosen or altered by looking at mutants.
* **The 3 reset-value escapes stay unfixed**: `CRP_016_L48` (dev), `CRP_017_L49` and `CRP_020_L52` (held-out) are missed by the reference properties and caught by the testbench. R1's second sentence is not checked by any reference property (registers are visible only through reads; the properties are disabled while reset is low). Patching after seeing held-out escapes would make the reference's held-out score non-blind; same decision as the UART on 2026-11-13. Rows added to `docs/JUDGE_ESCAPES.md`. **Third design, same lesson: reset behaviour needs its own checks.**

## 2026-11-23: APB timer SEALED (reviewer approval 2026-11-23 20:15); weak judge frozen
* **Seal.** The mutant manifest (`designs/apb_timer/mutation/manifest.json`, built 2026-11-23 18:57 under the sealed assumptions) is frozen: 86 VALID (43 dev, 43 held-out), 2 EQUIVALENT, 2 STILLBORN. Held-out seal `6002eaf717f56db46266b0843d0e00ec91a6dc6e12ccab03f7527752e2de8f19`; reference RTL sha256 `3dadbb9a5d6114dbee6b5e833486d5f3872ff812ed945d73e7e123a5a796992b`; assumptions sha256 `5e34ee358f9d432c830823dfcf14bb159deeae614b117f26df5ea998a423f215`. `load_manifest` verifies all three (reference hash, every mutant's hash, the held-out seal, the assumptions hash) and passed at sealing time. From now on the RTL, the assumptions file and the manifest do not change; a change would need a new, dated HISTORY entry and a rebuilt manifest (and would invalidate every result on held-out mutants).
* **Weak judge frozen:** `ablation_no_counting` (`props/ablation_no_counting.props`: the 10 bus-level properties, no counter or flag properties; written before any APB bug existed; approved by the reviewer). `ABLATIONS["apb_timer"] = "no_counting"` in `campaign.py` and `repair_plan.py`.
* **Full suite before sealing:** 263 passed (47 min 54 s), run on the commit that holds the examples (`e1e3e02`).

## 2026-11-23: P4b for apb_timer: 8 realistic bugs written and checked (DRAFT for the reviewer; NOT frozen)
* Bugs (`designs/apb_timer/bugs/RB_APB_1..8.sv`, `bugs.json` status DRAFT, no hashes): written from the spec's corner cases and common slave-design mistakes, before any model has seen the design; none identical to a manifest mutant (the check reported no duplicate).
  1. RB_APB_1 *write priority lost at expiry*: a LOAD write at the expiry edge loses to the auto-reload (R5, R7), multi-line (7).
  2. RB_APB_2 *clear beats set*: a STATUS write of 1 at the expiry edge clears the flag (set must win), multi-line (3).
  3. RB_APB_3 *missing state transition*: a one-shot never stops (expiry does not clear enable), multi-line (2).
  4. RB_APB_4 *address decode ignores low bits*: CTRL write decoded on `paddr[3:2]`, so unmapped 5, 6, 7 write CTRL, single-line.
  5. RB_APB_5 *forgotten reset*: LOAD not cleared by reset, single-line.
  6. RB_APB_6 *interrupt not gated*: `irq = flag` (ignores irq_enable), single-line.
  7. RB_APB_7 *read data in the setup phase*: read data driven at the setup edge (`rd = psel && !pwrite`), single-line.
  8. RB_APB_8 *write priority lost (CTRL)*: a CTRL write at a one-shot's expiry edge loses to the stop (enable cleared although written), multi-line (5).
  Split: 4 single-line, 4 multi-line (the report's "multi-line" counts at least two changed lines).
* **`bugs-check`** (`results/1123-210435_apb_bugcheck/bugcheck.json`, a copy of `runs/apb_timer/1123-210435_bugcheck/`; the equivalence checks run under the sealed assumptions): **8/8 fair cases**: every bug is caught by the full visible judge (testbench FAIL in all 8; reference properties catch 7 of 8) and is DIFFERENT from the reference. One judge escape logged in `docs/JUDGE_ESCAPES.md`: RB_APB_2 (clear beats set) is missed by the reference properties (the set-wins corner needs the count and the flag at the same edge, which no property observes) and caught by the testbench.
* **Tool bug found while running it:** `python -m veriloop bugs-check` (and `bugs-freeze`, `repair-plan`, `repair-run`, `equiv` and other commands that call `load_design`) crashed with UnboundLocalError since the P1 commit `0e19ff0`: the new `assumptions-check` branch had a function-local `from .design import load_design`, which makes the name local to the whole of `main()`. No run used those commands in between (Q1 ran earlier). Fixed (the local import is gone); `tests/test_cli_imports.py` fails on the broken version and passes on the fix. The full suite did not catch it because no test calls the CLI.
* Not done: freezing the bug set (the reviewer checks the DRAFT first) and the repair plan (`repair-plan`, eligibility under the full and weak judges).

## 2026-11-23: APB timer: the 8 realistic bugs FROZEN and the repair plan written (reviewer approval 2026-11-23 21:20)
* **Frozen** (`python -m veriloop bugs-freeze designs/apb_timer`; per-bug sha256 on LF-normalised text, reference hash, seal `401412ee7875cc0c...`, `bugs.json` status FROZEN, frozen 2026-11-23 21:14). The freeze re-ran the check first: 8/8 fair cases again (`results/1123-211414_apb_bugcheck/bugcheck.json`, copy of `runs/apb_timer/1123-211414_bugcheck/`); the RB_APB_2 judge-escape row is logged a second time by the tool for this run. After freezing the bug files do not change.
* **Repair plan** (`python -m veriloop repair-plan designs/apb_timer`, `designs/apb_timer/repair_plan.json`, plan seal `6f707cab408aa502...`): 8 realistic bugs + the 6 dev mutants chosen by the usual hash-order rule (`LOR_011_L55`, `LOR_007_L26`, `CRP_011_L38`, `ROR_001_L25`, `CRP_025_L66`, `CRP_008_L36`) = 14 cases. Eligibility (a case runs under a judge only if the buggy design FAILS it at the start; assumptions applied in every check):
  * **full judge** (testbench + all reference properties): all 14 fail it, so 14 cases are eligible;
  * **weak judge** (`ablation_no_counting`, formal only, no testbench): 10 eligible; **4 are blind to it** (the weak judge passes the buggy design): RB_APB_1 (LOAD write loses at expiry), RB_APB_2 (clear beats set), RB_APB_3 (one-shot never stops) and the mutant `LOR_007_L26`. These are exactly the counter and flag behaviours the ablation removes, so the weak-blind count is a result, not a defect.
  * So a repair campaign on the APB timer is 14 case-runs under the full judge and 10 under the weak judge = 24 case-runs per model (vs 57 for the three older designs).

## 2026-11-23: line endings (`.gitattributes`); weak-judge pattern on the APB bugs; APB indicator list FIXED BEFORE any APB sample exists
* **Line endings.** `.gitattributes` (`*.json *.md *.sv *.props *.assume text eol=lf`, commit `bd0f779`). The churn came from our own tools: Python writes text with CRLF on this machine, while the repository stores LF (`git ls-files --eol`: index LF everywhere). **Check that the rule does not change stored bytes or break a seal:** the commit changes only `.gitattributes` (`git diff --stat 28d17dd bd0f779`: 1 file, +5); the index was LF already, so no stored byte moves; the seal verifications (`load_manifest` of all four designs, `verify_frozen` for the bug sets, `verify_plan` for the repair plans, the APB assumptions hash) all pass in the working tree AND in a fresh `git clone` made after the commit (0 broken seals in both). The rule is therefore kept for all five types (no need to scope it to results and docs). Working files that tools wrote with CRLF no longer show as modified.
* **Weak judge on the APB bugs (reviewer note).** The weak judge (`ablation_no_counting`) misses 3 of the 8 realistic bugs (RB_APB_1, RB_APB_2, RB_APB_3), all priority or state-machine corner cases at the counter and flag, the same pattern as the other designs (the weak judges there miss the data path, the first grant, the data-bit timing).
* **APB indicator, fixed now.** "counting and expiry captured" = the sample's properties kill at least one of these six DEV mutants: `LOR_007_L26` (`expire = enable || cnt == 0`: expiry without the enable), `CRP_005_L26` (expiry at count 1), `ROR_007_L59` (`cnt != 0` inverted: the count does not decrement), `SAH_003_L60` (the count never decrements), `CRP_024_L60` (decrements by 2), `LND_004_L70` (the one-shot stop condition inverted). Chosen by reading the dev mutants' descriptions and RTL lines only (`designs/apb_timer/mutation/manifest.json`, `rtl/apb_timer.sv`); no APB sample, no held-out result and no kill matrix of a model was consulted (the baseline kill matrix of the REFERENCE properties exists but was not used). Dev split only. It is the counter progression and expiry rules that the weak judge cannot see and that a model must model from R6 and R7. `veriloop/indicators.py` has the list; `tests/test_indicators.py` checks that each id is a VALID dev mutant.
* **Example oracle on the APB examples:** the 24 reference properties pass all 5 examples (0 violations, 0 skipped, 0 unchecked): no false alarms, so route D can be used on the APB timer.

## 2026-11-27: helper-cap sensitivity tool (offline); `*.py` line endings; Windows path-limit finding (no prompt, grammar or environment change)
* **New offline tool** `python -m veriloop helper-cap <campaign folders> --cap 8` (`veriloop/helper_cap.py`), at the reviewer's request (2026-11-26 20:40).
  It re-gates only the helpers the gate dropped for the 4-helper cap of grammar v5 and the properties dropped only because they read one, with the
  cap raised for that call only (`raised_cap`; `MAX_HELPERS` stays 4), golden-checks them on the reference and re-scores held-out. It is a
  SENSITIVITY analysis: no new model answer, labelled "not the grammar used", never the headline, and never a reason to change the grammar
  (the held-out mutants stay sealed). Result on the APB timer (`results/1127-114001_helpercap`): 24 items passed the raised-cap gate, 6 proved
  (2 asserts), held-out unchanged for both models. Reading: the APB gap is the models, not the cap.
* **Tool details found on the way** (each made an uncommitted run unusable; all fixed before the reported run): `gate_dropped` stores texts cut to
  300 characters (`gen_sva.py:278`), so the tool restores them from the run's `response_<k>.txt`; a dropped draft can reuse a label accepted later
  ("superseded", left out); a sample whose matrix was not computed prints "not computed" (a power outage cut off one run).
* **Windows path limit:** kill matrices nest mutant/detector/property/sby/job folders; with a long run label and model-named detectors the path
  reached about 253 characters before SymbiYosys's deepest file and SymbiYosys failed ("Can't open output file"), making mutants INVALID (a tool
  error, never a model failure). The helper-cap tool uses short labels. The reported APB campaign, split and route-D matrices have 0 INVALID,
  so no reported number is affected; any new kill matrix with long names should be checked for INVALID mutants.
* **`.gitattributes`: `*.py text eol=lf`.** Python files were already stored LF; the rule stops CRLF working copies showing as changed. Stored
  bytes unchanged; seals re-verified (working tree and fresh clone).

## 2026-11-28: RESUME section 11 (APB timer) FROZEN at commit b3dc460; tag v2.0
Reviewer approval 2026-11-28 15:30, after run 5 of the helper-cap sensitivity (`results/1127-114001_helpercap`). No number changed at the freeze. The APB
headline: SVA route A held-out gpt-oss 79/344 = 23% [19-28%] (8 samples), Nemotron 147/301 = 49% [43-54%] (7; one truncated); route D 30% and 51%; union of k
route A 14/43 and 34/43; with a helper cap of 8 (sensitivity, not the grammar used) both unchanged. Repair, full judge: gpt-oss 11/14, Nemotron 11/14 lower /
11/11 upper; weak judge 10/10 both; 0 plausible-but-wrong. Annotated tag `v2.0` marks the frozen v1 + v2 + APB results (docs/RESUME.md sections 1-11).
