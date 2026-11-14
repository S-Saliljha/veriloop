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
