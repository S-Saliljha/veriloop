# REVIEW GATE E: commands and estimate for the v2 campaign (written 2026-11-16, before any v2 API call)

Status of the code (commit hashes in WORKLOG): grammar v5 (B, C), spec_v2 examples (G), per-requirement mode (D), route C building blocks (F),
`campaign --arm --grammar --spec --mode --max-tokens --timeout`, the dev-split consistency run (E4, automatic in every campaign), per-arm
labels in `results.json` and the report header. **Not built yet: the route-C driver (F5/F6: run `refine_route_c` on a finished arm's
samples and score the result on the held-out mutants as `<model>::s<k>+mutant_refine`); it is built after this gate is approved and
before the route-C step.** The E5/E6 summary report is built after the runs.

Models (Gemma dropped, owner 2026-11-16): `groq:openai/gpt-oss-120b` (reply budget 6,000 as in v1) and
`nvidia:nvidia/nemotron-3-ultra-550b-a55b` (reply budget **20,000**, request timeout 1,800 s, one budget in all its arms; comparisons with
gpt-oss are confounded by the budget and every table says so). Designs: rr_arbiter, uart_tx. 3 samples per model per design, temperature 0.3,
route A only.

## 0. A blocker the estimate found: Groq's 8,000-token request cap and the v2 prompts

Groq's free tier rejects a request when prompt tokens + `max_tokens` exceed 8,000 (the 413 that shaped the v1 repair budget). Prompt size per arm,
computed from the real prompt text (system + user, characters / 3.6, calibrated on v1: 4,401 chars was 1,219 tokens on gpt-oss):

| arm | rr_arbiter prompt | uart_tx prompt | + 6,000 reply | verdict on Groq |
|---|---|---|---|---|
| E0 (v1, v4 rules, spec v1) | ~1,220 tokens | ~1,320 | 7,220 / 7,320 | fits (as run in v1) |
| E1 (v5 rules, spec v1) | ~1,600 | ~1,700 | 7,600 / 7,700 | fits, margin 300-400 tokens |
| E2 (v5 rules, spec v2 with examples) | ~2,350 | ~2,600 | 8,350 / 8,600 | **413: over by 350-600** |
| E3 (E2 + one requirement per request) | ~2,450 | ~2,720 | 8,450 / 8,720 | **413: over by 450-720** |

(The estimate is +-5 %; the first real request will show the exact count.) So **gpt-oss cannot run E2 and E3 at a 6,000 reply budget on the free
tier.** Options for the reviewer and owner to choose from:
* (a) Run gpt-oss E2/E3 with a smaller, labelled reply budget: `8,000 - prompt - 250` = about 5,400 (arbiter) and 5,100 (uart_tx) for E2, about 5,300 / 5,000 for
  E3 (per-requirement answers are short, so E3 loses little). Risk: gpt-oss spent 3,700-6,000 tokens on one whole-mode answer in v1 (one of 8 was cut off at 6,000),
  so more E2 answers will be cut off; those are infrastructure (excluded and counted, with lower/upper bounds as in the repair report), which lowers n.
  The E2-vs-E1 comparison for gpt-oss is then confounded by the budget (6,000 vs about 5,000); say so in the tables.
* (b) Groq's paid developer tier (no 8k request cap; higher daily cap). Costs money; the owner decides. Then every arm runs at 6,000 and the E3 day-cap problem below goes away.
* (c) Drop gpt-oss from E2/E3 and run them on Nemotron only. Not recommended: the question is whether a v2 change helps across models.
**Recommendation: (a) for E2 and E3, with the budget stated per design in the run label; (b) only if the owner is happy to pay.**
Nemotron on NVIDIA has no such cap (20,000 reply budget).

## 1. Requests and tokens per arm (estimates, labelled as such)

Inputs: v1 gpt-oss usage records (route-A requests only): per OK sample 5.0k-10.3k tokens (prompt + completion), mean 7.8k; generate request 1,219-1,379 prompt +
3.7k-6.0k completion (hidden reasoning 2.8k-4.0k of it); a gate-fix round 0.9k-1.7k prompt + 1.0k-2.1k completion; 4 of 6 OK samples needed one fix round.
Nemotron smoke test (fifo, 20,000 budget): prompt 1,498, completion 3,752 (reasoning 1,755), 59 s; at a 6,000 budget the same model once spent 5,324 reasoning
tokens and was cut off, so one answer can cost anywhere from about 3.7k to 20k completion tokens. A "sample" = one design x one draw; an arm = 2 designs x 3 samples = 6 samples per model.

| arm | model | requests per sample | requests per arm | tokens per arm (prompt + completion) | API wall time (estimate) |
|---|---|---|---|---|---|
| E0 | Nemotron | 1 generate + ~0.7 fix = ~1.7 | ~10 | ~6 x (1.4k + 5k) + 4 fixes x 3k = ~50k (range 30k-130k) | 1-5 min per answer: 20-60 min |
| E1 | gpt-oss | 1 + ~0.7 | ~10 | 6 x 8.3k = ~50k | ~15 s per answer + Groq rate waits: 10-25 min |
| E1 | Nemotron | 1 + ~0.7 | ~10 | ~55k (30k-140k) | 20-60 min |
| E2 | gpt-oss | 1 + ~0.7 | ~10 (+ extra re-draws for cut-off answers are NOT made: infra is retried only with `--retry-failed`) | 6 x 9.0k = ~54k | 10-25 min |
| E2 | Nemotron | 1 + ~0.7 | ~10 | ~60k (35k-150k) | 20-60 min |
| E3 | gpt-oss | 6 (one per requirement) + ~1 fix | ~42 | 6 x (6 x (2.6k prompt + ~1.5k completion) + 3k) = ~170k | 20-40 min plus rate waits |
| E3 | Nemotron | 6 + ~1 fix | ~42 | 6 x (6 x (2.7k + ~4k) + 4k) = ~270k (range 150k-700k) | 1.5-4 h |

After the API part of each arm: golden check (formal, on the reference) and the held-out kill matrix (formal) plus the E4 dev-split matrix: no tokens;
from the v1 campaign about 10-20 min per design per arm on this machine, so 30-60 min per arm for both designs (estimate, not measured for v5).

## 2. Groq day plan for gpt-oss (200,000 tokens/day, counted as prompt + completion)

* **Day 1:** E1 (~50k) then E2 (~54k) = ~105k, if option (a) or (b) is taken for E2. Leaves ~95k: do not start E3.
* **Day 2:** E3 (~170k, close to the cap: if a retry is needed it goes to day 3).
* **Day 3:** route C F6a on gpt-oss's E0 samples (5 OK samples: 2 uart_tx + 3 rr_arbiter): per request about 2.2-2.6k prompt + up to 4,000 reply (the 8k cap again:
  6,000 does not fit, so 4,000 as the spec says), ~5.5k per request, ~7 requests per sample (survivors in batches of 3, 2 rounds, plus fix rounds) = ~38k per sample, ~190k total.
* **Day 4-5:** route C F6b on gpt-oss E2 samples (6 samples, ~230k): spills over one day; split by design.
* Counted conservatively: if the cap is hit, the client waits for the reset or the run stops and `--resume` continues; nothing is counted against the model.

## 3. Order (cheapest and most informative first, as the reviewer asked)

1. E0 Nemotron (it is the only missing baseline; also shows what a 20,000-budget reasoning model does on v1 prompts).
2. E1 gpt-oss, E1 Nemotron (the effect of grammar v5 + helpers).
3. E2 both models.
4. E3 both models.
5. Route C: F6a on gpt-oss E0, F6b on E2 (both models for E2 if the budget allows).
Each arm needs the owner's approval before it starts.

## 4. Exact commands (PowerShell, project folder, tools loaded with `. C:\oss-cad-suite\oss-cad-suite\environment.ps1`;
keys in environment variables `GROQ_API_KEY` and `NVIDIA_API_KEY`)

```
# E0, third model only (grammar v4, spec v1, whole mode)
python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E0 --grammar v4 --spec spec.md --mode whole --max-tokens 20000 --timeout 1800

# E1 (grammar v5, prompt v5, spec v1, whole)
python -m veriloop campaign --models groq:openai/gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E1 --grammar v5 --spec spec.md --mode whole
python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E1 --grammar v5 --spec spec.md --mode whole --max-tokens 20000 --timeout 1800

# E2 (E1 + spec_v2).  gpt-oss needs a reduced reply budget on Groq's free tier (option a): one command per design
python -m veriloop campaign --models groq:openai/gpt-oss-120b --designs rr_arbiter --samples 3 --no-repair --arm E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 5400
python -m veriloop campaign --models groq:openai/gpt-oss-120b --designs uart_tx    --samples 3 --no-repair --arm E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 5100
python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000 --timeout 1800

# E3 (E2 + one request per requirement); gpt-oss budget per design as in E2 (option a)
python -m veriloop campaign --models groq:openai/gpt-oss-120b --designs rr_arbiter --samples 3 --no-repair --arm E3 --grammar v5 --spec spec_v2.md --mode per_requirement --max-tokens 5300
python -m veriloop campaign --models groq:openai/gpt-oss-120b --designs uart_tx    --samples 3 --no-repair --arm E3 --grammar v5 --spec spec_v2.md --mode per_requirement --max-tokens 5000
python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E3 --grammar v5 --spec spec_v2.md --mode per_requirement --max-tokens 20000 --timeout 1800

# any crashed run: continue it
python -m veriloop campaign <same arguments> --resume results\<time>_campaign
# infrastructure failures only (never model failures), after an outage or the daily cap:
python -m veriloop campaign <same arguments> --resume results\<time>_campaign --retry-failed
```
The two per-design gpt-oss commands of one arm write two results folders; E5 pools them per arm. If the reviewer picks option (b), E2 and E3 use `--max-tokens 6000` and one command each.

## 5. What each arm records and what is free

Every `results.json` and report header carries: arm, grammar (v4/v5), prompt version (v4/v5), spec file, mode, reply budget (`max_tokens`), timeout; every sample
carries the same plus per-request token usage and latency (including reasoning tokens) so the report can show what "more compute" cost. Every arm also runs its kept
properties against the DEV mutants (E4, no API cost) and stores the dev kill counts next to the held-out ones. Truncation and provider errors are infrastructure
(excluded, counted, retried only with `--retry-failed`); held-out mutants are never shown to a model.

---------------------------------------------------------------------------------------------------------------
## ADDENDUM 2026-11-16 21:50: gpt-oss now runs on Cerebras (reviewer's FINAL ruling 21:25); sections 0, 2 and the gpt-oss commands above are superseded

Smoke tests on Cerebras (owner-approved, 2 runs, 5 requests, $0.0111 by the ledger; no 429, no retries; replies finished with `stop`):
* fifo, grammar v4, spec v1, whole, 6,000: prompt 1,503 tokens, completion 4,576 (3,825 hidden reasoning), then one fix round (762 + 614); 18 properties, 4 kept, 5 failed golden.
* uart_tx, grammar v5, spec v2 (E2 style), whole, 6,000: **prompt 3,272 tokens** (my estimate was 2,604: the example tables tokenise worse than prose), completion 4,522 (3,275 reasoning), two fix rounds; 27 properties, 16 kept, 3 failed golden.
No size error on a 3,272-token prompt, so the 8k cap is gone. (On Groq's 8,000-token cap this prompt plus a 6,000 reply would have been 9,272: the move to Cerebras was needed, and the "fit the prompts into Groq" plan would have had to cut about 1,300 tokens, not 400-770.)
Rate-limit headers: the `/models` endpoint returns none, and `gen-sva` keeps no cassette; the campaign records the headers of every reply in its cassettes, so the first campaign run shows them. Pacing is 13 s between requests regardless.

Cost on Cerebras ($0.35/M in, $0.75/M out), from these two samples (about 11k tokens per uart_tx E2 sample): about $0.005-0.01 per whole-mode sample; E3 (6 requests per sample at ~3.4k prompt + ~1.5k completion) about $0.03-0.04 per sample. Per arm (6 samples): E0b ~ $0.05 (with route B 3 rounds), E1 ~ $0.05, E2 ~ $0.06, E3 ~ $0.25; route C (F6a, F6b) about $0.3-0.5 in all; the whole gpt-oss v2 plan is well under $1.5. The spend guard stops at $4. Time: the 13 s pacing dominates the API part (~36-45 requests per arm = 8-10 min), then the formal scoring (30-60 min per arm).

Commands (PowerShell; load the key into the process first, it is never printed):
```
$env:CEREBRAS_API_KEY=[Environment]::GetEnvironmentVariable('CEREBRAS_API_KEY','User')
# E0b: the gpt-oss baseline on Cerebras (grammar v4, spec v1, whole, route A + route B with 3 rounds)
python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --feedback 3 --arm E0b --grammar v4 --spec spec.md --mode whole
# E1, E2, E3 (route A only; reply budget 6,000 everywhere)
python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E1 --grammar v5 --spec spec.md --mode whole
python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E2 --grammar v5 --spec spec_v2.md --mode whole
python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E3 --grammar v5 --spec spec_v2.md --mode per_requirement
```
(`--resume`, `--retry-failed` as before.) The Nemotron commands above are unchanged. One note: E0b with `--feedback 3` is route A + route B on the same first answers; route-B numbers stay out of the résumé until the feedback accounting issue in CLAUDE.md rule 3 is fixed (the reviewer's list says it was fixed in v1 rescoring; the E0b numbers use the current accounting).
Order: Nemotron E0, E0b, then E1 (both), E2 (both), E3 (both), route C on the E0b samples (needs the route-C driver, built while the first arms run).

---------------------------------------------------------------------------------------------------------------
## ADDENDUM 2026-11-17: reply budget 20,000 for gpt-oss, arms one at a time, baseline E0c (reviewer's ruling 07:00)

Every `--max-tokens 6000` / "reply budget 6,000" for gpt-oss above is superseded: **gpt-oss on Cerebras uses `--max-tokens 20000` in every arm (E0c, E1, E2, E3, route C)**, the same as Nemotron. The baseline is **E0c** (E0b stays a recorded run). **Arms run one at a time**;
no kill matrix while another heavy job runs. Commands (PowerShell, key loaded into the process first):
```
python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --feedback 3 --arm E0c --grammar v4 --spec spec.md --mode whole --max-tokens 20000
python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E1 --grammar v5 --spec spec.md --mode whole --max-tokens 20000
python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E1 --grammar v5 --spec spec.md --mode whole --max-tokens 20000 --timeout 1800
(E2: --spec spec_v2.md --arm E2; E3: --spec spec_v2.md --mode per_requirement --arm E3; same two models, one command at a time)
```
Cost: gpt-oss only spends the tokens it needs (E0b whole arm: $0.0985); the spend guard assumes the whole reply budget per request (worst case $0.015 for a 20,000 reply) and stops at $4.
