# Work log

Raw diary of every change, run and dead end, appended by the code session
(rule: CLAUDE.md "Workflow" 4, and `docs/NEXT_STEPS.md` standing rule).
Append only. Times are IST. Tidy run records live in `docs/ITERATIONS.md`.

### 2026-11-14 00:30 IST (approx., written up at 00:35): route-B accounting fix, code + unit tests (uncommitted)

**Why:** route B counted infrastructure-failed feedback requests (401/413) as
"contradict reference", and quietly left out properties the model dropped or
broke during feedback (see `results/HISTORY.md`, 2026-11-13 `--retry-failed` entry).

**Files touched:**
- `veriloop/gen_sva.py`: new `feedback_outcomes()` / `feedback_summary()`. They
  give every property sent for feedback one outcome (`fixed`, `still_failing`,
  `dropped`, `set_aside`, `infra`), read from the round log, so old checkpoints
  can be recounted without API calls. New round-log key `set_aside`
  (bounded or tool-error corrections). The `_feedback_route` result now also
  carries `outcomes`, `not_recovered`, `dropped`, `set_aside`, `infra`. Removed
  39 unreachable leftover lines at the end of the file.
- `veriloop/campaign.py`: `+feedback` rows use `feedback_summary`. "Contradict
  reference" = still_failing + dropped; new "Infra / set aside" column (on plain
  rows: tool errors + bounded-only). The render recomputes from the stored round
  log, so `results.json` written before the fix is recounted when rendered.
- `veriloop/__main__.py`: `gen-sva` prints not_recovered / infra / set_aside.
- `tests/test_llm_pipelines.py`: 3 pure unit tests on synthetic round logs
  shaped like the real cases (gate-rejected corrections, empty final reply,
  partial reply, all-401, 413 then success, formal-tool error, new log format).
  The existing feedback test also checks `outcomes`.
- `results/HISTORY.md` (2026-11-14 entry), `docs/ITERATIONS.md` (entry; test
  count to be appended).

**Commands:**
```
python -m pytest -q tests/test_llm_pipelines.py -k feedback_outcomes   # 3 passed, 0.22 s
python -m pytest -q                                                    # background, NOT FINISHED at time of writing
```
Plus a read-only recount script over `results/1113-204019_campaign/gens/*.json`
(nothing written).

**Outcome (recount, route-B accounting only; no kill rates):**

| checkpoint | old "still" | not recovered | dropped | infra | set aside | fixed |
|---|---|---|---|---|---|---|
| rr_arbiter gpt-oss s0 | 0 | 4 | 4 | 0 | 0 | 0 |
| rr_arbiter gpt-oss s1 | 0 | 0 | 0 | 0 | 4 | 6 |
| rr_arbiter gpt-oss s2 | 0 | 4 | 4 | 0 | 0 | 0 |
| rr_arbiter gemma s0 | 0 | 0 | 0 | 0 | 0 | 4 |
| rr_arbiter gemma s1 | 0 | 0 | 0 | 0 | 0 | 4 |
| rr_arbiter gemma s2 | 0 | 4 | 4 | 0 | 1 | 4 |
| uart_tx gpt-oss s0 | 8 | 5 | 0 | 3 | 0 | 2 |
| uart_tx gpt-oss s1 | 9 | 0 | 0 | 9 | 0 | 0 |
| uart_tx gpt-oss s2 (retried) | 8 | 3 | 0 | 5 | 0 | 2 |
| uart_tx gemma s0 | 8 | 9 | 1 | 0 | 0 | 3 |

413s recur on the retried uart_tx gpt-oss s2, so UART feedback requests still
sometimes exceed Groq's 8k-token limit.

**Half-done / differs from NEXT_STEPS item 2 (read at 00:35, after this work):**
1. **Dropped is counted against the model** here ("not recovered" = still_failing
   + dropped). The reviewer's spec says only `still_failing` counts against the
   model, with `dropped` separate. Needs changing: show `dropped` in its own
   column, not inside "Contradict reference".
2. **Extra outcome `set_aside`** (correction only bounded, or the formal tool
   failed on it), not in the reviewer's four. Kept because of rules 5 and 6;
   reviewer to confirm.
3. **Not done:** the offline ScriptedClient test where the feedback request
   raises ProviderError gives `infra` (only synthetic-log unit tests so far).
4. **Not done:** excluding all-infra samples (uart_tx gpt-oss s1) from the pooled
   route-B rate, with a note in the report.
5. **Not done:** re-scoring the existing campaign without API calls. The render
   recounts at render time, but report.md in `1113-204019_campaign` was written
   by the running process with the old code. No re-render tool exists yet.
6. **Edited `veriloop/` while the campaign ran** (the owner asked for it, before
   NEXT_STEPS item 1 said not to). The running process loaded the old code at
   start. If it crashes and is resumed, it will load the new code, which is
   complete, not half-edited. No further `veriloop/` edits until the run ends.
7. Nothing committed. The route-B counts above are accounting checks, not results.

### 2026-11-14 00:36 IST: work-log rule added to CLAUDE.md; WORKLOG.md created

**Files touched:** `CLAUDE.md` (Workflow rule 4: read NEXT_STEPS.md and
WORKLOG.md at the start of every owner message; append to WORKLOG.md after
every change), `docs/WORKLOG.md` (new).
**Commands:** none beyond reading `docs/NEXT_STEPS.md`; `Get-Date` for the time.
**Outcome:** rule in place. Campaign check at 00:33 IST: Gemma uart_tx s1 not
checkpointed yet (only s0, 23:48 IST on 11-13); the resume (background task)
has printed nothing yet.
**Uncommitted:** CLAUDE.md (Workflow 1-4 and the OSS CAD Suite path fix),
docs/ITERATIONS.md, docs/WORKLOG.md, and all route-B code. `docs/NEXT_STEPS.md`
is untracked; it belongs to the reviewer, so I haven't touched it.

### 2026-11-14 00:34 IST: full test suite for the route-B accounting fix: 67 passed

**Files touched:** `docs/ITERATIONS.md` (test-run line appended under the 2026-11-14 entry), `docs/WORKLOG.md`.
**Command:** `. C:\oss-cad-suite\oss-cad-suite\environment.ps1; python -m pytest -q` (background; started before the WORKLOG rule existed).
**Outcome:** 67 passed, 0 failed, 0 skipped, 425 s. Ran alongside the campaign resume (CPU shared; no interference seen).
**Still open:** the reviewer-alignment points 1-5 in the 00:30 entry; nothing committed; campaign still waiting on Gemma uart_tx s1/s2.

### 2026-11-14 01:05 IST: campaign liveness check (read-only)

**Commands:** `Get-Process python`; listing of `results/1113-204019_campaign/cassettes/` and the newest `runs/uart_tx/` folder.
**Outcome:** resume process alive (started 00:22 IST after the PC restart). Gemma uart_tx s1 (`runs/uart_tx/1114-002201_gensva_gemma-4-31b-it_s1`) is in feedback round 3; last Gemma answer recorded 01:02. No checkpoint yet for s1/s2. Nothing written.

### 2026-11-14 01:05 IST: campaign checkpoint: Gemma uart_tx s1 saved (status INFRA_ERROR)

**Outcome:** `results/1113-204019_campaign/gens/uart_tx__nvidia_google_gemma-4-31b-it__s1.json` written by the resume process. s2 is next, then the uart_tx held-out kill matrix. Nothing edited by me.

### 2026-11-14 01:20 IST (approx.): Gemma uart_tx s1 lost to a tool bug, not to the provider

**Finding (read-only):** the s1 checkpoint status is `INFRA_ERROR: SvaSubsetError: duplicate property label 'a_r5_bit0'`.
In feedback round 3, Gemma returned two versions of `a_r5_bit0`
(`runs/uart_tx/1114-002201_gensva_gemma-4-31b-it_s1/feedback_3_response.txt`).
`_feedback_route` passes both to `_classify`, and the property compiler raises
on the duplicate label (`veriloop/sva_subset.py:632`). Nothing catches it, so
`generate_sva` raises, and the campaign's catch-all records the whole sample as
INFRA_ERROR. **Route A for s1 had already finished** (`final.props` exists in
that run folder), but it is lost from scoring too.

**Classification:** this is our bug (route A de-duplicates labels and keeps the
first; route B doesn't), not a provider failure and not a scored model failure.

**Plan (no code edits until the run ends, per NEXT_STEPS item 1):**
1. De-duplicate labels in feedback replies (keep the first, as route A does), and
   make sure no error inside route B can discard a finished route A.
2. Recover s1 by **replaying its recorded answers from the cassette**
   (`cassettes/uart_tx__nvidia_google_gemma-4-31b-it.jsonl`, ReplayClient), with
   no new API calls. **Not `--retry-failed`**: that would draw a new sample to
   replace one the model already answered (NEXT_STEPS item 2: never regenerate a
   sample to fix it). This conflicts with NEXT_STEPS item 1's "retry if a new
   INFRA_ERROR appears"; flagged for the reviewer and the owner.

### 2026-11-14 01:43 IST: campaign checkpoint: Gemma uart_tx s2 saved (status OK)

**Outcome:** `results/1113-204019_campaign/gens/uart_tx__nvidia_google_gemma-4-31b-it__s2.json`, status OK. All six uart_tx samples are now checkpointed (s1 Gemma = INFRA_ERROR tool bug, see 01:20 entry). The resume is now running the uart_tx held-out kill matrix. Nothing edited by me.

### 2026-11-14 02:05 IST: liveness check during uart_tx kill matrix (read-only)

**Outcome:** python (2) and yosys-abc (2) running; kill-matrix folder `runs/uart_tx/1114-014337_campaign/` is being written. Waiting for the resume to print `results: ...`.

### 2026-11-14 02:20 IST (approx.): campaign 1113-204019 finished; route-A numbers logged

**Command (background since 00:22 IST):** `python -m veriloop campaign --models groq:openai/gpt-oss-120b nvidia:google/gemma-4-31b-it --designs rr_arbiter uart_tx --samples 3 --feedback 3 --no-repair --resume results\1113-204019_campaign`. Exit 0, printed `results: results\1113-204019_campaign`.
**Outcome:** route-A held-out, uart_tx: gpt-oss pooled 48/75 = 64% [53-74%]; gemma pooled 28/50 = 56% [42-69%] (n = 2 samples, s1 lost to the duplicate-label bug). rr_arbiter unchanged: both 21/36 = 58% [42-73%]. Infra errors: uart_tx gpt-oss s2 (401, retried OK), uart_tx gemma s1 (our bug). Full table in ITERATIONS.md.
**Files touched:** `docs/ITERATIONS.md` (run entry), `docs/WORKLOG.md`.
**Uncertain / new:** route-A formal-tool errors on rr_arbiter R3/R6 properties (gpt-oss s0, gemma s0, s1); may explain part of the R6 blind spot. Not investigated.

### 2026-11-14 02:25 IST (approx.): committed the campaign results folder (56c5255)

**Command:** `git add results/1113-204019_campaign; git commit -m "campaign 1113-204019: results"` (NEXT_STEPS item 1).
**Checked first:** regex scan of the folder for key-like strings (nvapi-, gsk_, AIza, sk-or-, Bearer): none.
**Commit:** 56c5255, results folder only. The commit message says the route-B rows in report.md use pre-fix accounting.
**Still uncommitted:** route-B accounting code + tests, `results/HISTORY.md`, `CLAUDE.md`, `docs/ITERATIONS.md`, `docs/WORKLOG.md`. `docs/NEXT_STEPS.md` stays untracked (the reviewer's file).
**Next (owner to confirm):** align route B with NEXT_STEPS item 2 (dropped in its own column, offline ProviderError test, all-infra samples left out of the pooled rate), fix the duplicate-label bug, recover Gemma uart_tx s1 by cassette replay, re-score without API calls, then NEXT_STEPS item 3 (the `$past`-depth finding in HISTORY.md).

### 2026-11-14 08:48 IST: route B aligned with NEXT_STEPS item 2; duplicate-label bug fixed; `rescore` command (uncommitted)

**Owner said "Yes, go ahead"** to the route-B follow-ups listed at 02:25.

**Files touched:**
- `veriloop/gen_sva.py`:
  - Outcomes renamed to the reviewer's names: `recovered`, `still_failing`, `dropped`, `infra`, plus `set_aside` (kept: bounded-only or formal-tool error on the correction, rules 5/6; reviewer to confirm).
  - `feedback_summary()` now returns `outcomes`, `by_outcome` and `route_b_status`: complete / nothing_sent / partial_infra / all_infra / crashed. The old `not_recovered` key is gone, and only `still_failing` counts against the model.
  - Duplicate labels in a feedback reply: the first is kept and `duplicates_ignored` is logged; before, the property compiler refused the batch.
  - Any exception inside route B is caught in `generate_sva`. Route A is kept, and route B is recorded as `crashed`, with all entered properties counted as `infra` (our tool, rule 5).
  - New `entered` key: the properties that went into route B.
- `veriloop/campaign.py`:
  - Scoring code split into `_detectors` / `_arms` / `_section`, with behaviour unchanged.
  - New `rescore_campaign()`, which writes a new folder `results/<time>_rescore/`. It copies checkpoints and recomputes counts, and makes no API calls. With `--replay` it regenerates a sample from a slice of its cassette.
  - Report changes:
    - New "Dropped" column.
    - "Contradict reference" on +feedback rows is now still_failing only.
    - New table "Route B: outcome of every property sent back".
    - The pooled table lists the samples left out when route B is incomplete.
- `veriloop/__main__.py`: `rescore` subcommand; gen-sva prints the new outcomes.
- `tests/test_llm_pipelines.py`:
  - Existing tests updated to the new names.
  - 4 new tests:
    - Feedback ProviderError (AUTH 401) gives `infra` and `all_infra` (ScriptedClient subclass; NEXT_STEPS item 2).
    - A repeated label in a reply keeps the first.
    - A route-B crash keeps route A.
    - The report leaves an all_infra sample out of the pooled route-B rate.

**Commands:**
```
. C:\oss-cad-suite\oss-cad-suite\environment.ps1; python -m pytest -q tests/test_llm_pipelines.py -k "feedback or route_b or pooled"   # 8 passed, 16 s
```
Read-only check that cassette lines 45-55 of `cassettes/uart_tx__nvidia_google_gemma-4-31b-it.jsonl` are Gemma uart_tx s1. Every reply in `runs/uart_tx/1114-002201_gensva_gemma-4-31b-it_s1/` matches byte for byte after CRLF normalisation (response_0, response_1, feedback 1_1, 1_2, 2_1, 2_2, 3). The cassette also holds interleaved entries from earlier attempts; the five `sva_generate` answers (lines 1, 11, 37, 45, 58) share one request key. That is why replay uses a line slice and not the whole cassette.

**Started (background):**
- `python -m veriloop rescore results\1113-204019_campaign --replay uart_tx nvidia:google/gemma-4-31b-it 1 45-55` (API keys removed from the process environment first, so no network call is possible).
- Full `python -m pytest -q`.

**Decision to flag for the reviewer:** I treat a *partial*-infra sample (some feedback requests failed, e.g. uart_tx gpt-oss s0 and s2 lost 3 and 5 properties to 413s) as not poolable, like the all-infra s1. Its route-B kill rate is pulled down by requests the model never saw. Under this rule, uart_tx gpt-oss has no poolable route-B sample.
**Also flagged:** if the last round a property was sent in hit infra, its outcome is `infra`, even if an earlier round got an answer that still failed. This is generous to the model; the alternative is "last answered round decides".

### 2026-11-14 09:20 IST: full test suite 71 passed; replay of Gemma uart_tx s1 recovers route A only (two judge-reproducibility findings)

**Read first:** NEXT_STEPS (09:00 rulings + new item 0). No `veriloop/` edits since 08:48: the reviewer kept the "no edits while a run is going" rule, and rescore `1114-084821_rescore` is still running its uart_tx kill matrix.

**Test run:** `. C:\oss-cad-suite\oss-cad-suite\environment.ps1; python -m pytest -q`: **71 passed**, 0 failed, 0 skipped, 515 s (ran alongside the rescore).

**Replay result** (`runs/uart_tx/1114-084821_gensva_gemma-4-31b-it_s1`):
- Route A replayed (no API calls): status OK, 6 kept asserts.
- **Route B did not replay**: all 6 feedback requests were REPLAY_MISS, so all 10 properties are `infra` and the status is `all_infra`. The sample is left out of the pooled route B, which is correct accounting, but the route-B answers are not recovered.

**Finding 1: route-A verdict depends on CPU load (PDR timeout race).**
- The replay kept 2 asserts the original run did not: `a_r3_busy_end` and `a_r5_stop_bit`.
- In the original run (00:27 IST, alongside the test suite and campaign), k-induction returned UNKNOWN on both, then PDR proved them in **120.3 s**.
- Our `pdr_timeout` is **120 s** (`veriloop/formal.py:167`, used at :241). The Python subprocess timeout fired first, so the result was recorded as a timeout and the properties were set aside.
- Evidence: `runs/uart_tx/1114-002201_gensva_gemma-4-31b-it_s1/golden_formal/assert_a_r3_busy_end_pdr/sby/job/engine_0/logfile.txt` says "Property proved. Time = 120.29 sec".
- In the replay (less load), PDR finished in time.
- So whether a correct property is scored depends on machine load. **Not fixed; reviewer to decide.** A larger PDR timeout is an environment change: HISTORY entry, and it could change earlier route-A numbers.

**Finding 2: counterexample traces are not reproducible, so a cassette replay of route B cannot work in general.**
- Request parts checked, all identical between the original and the replay:
  - system prompt, context, spec, model, temperature, max_tokens;
  - gated.props;
  - the property texts.
- The only difference is the counterexample table for `a_r5_bit0`: z3 returned a different base-case trace.
- Generating the same counterexample on its own gave the recorded trace. Inside the full replay it gave a different one.
- Both runs pick the same file (`engine_0/trace.vcd`; `_find_trace` sorts), so this is not our file selection. Root cause not found (z3/yosys nondeterminism, or a path or hash effect).
- Route-A requests contain no formal output (first prompt and gate-fix only), so **route-A replay is unaffected**. This matters for item 0 step 4.

**Commands (all read-only or scratchpad, no API):**
- Scratchpad scripts `cexdiff.py`, `reqdiff.py`, `capture.py` (in the session scratchpad, not the repo).
- `capture.py` re-ran the replay into `scratchpad/cap_run` with API keys removed and diffed the first feedback request.

**Consequence for the ruling "replay, not retry":** for a sample whose route B was lost to our bug, replay recovers route A but usually not route B. Gemma uart_tx s1 route B is therefore `all_infra`, left out, and unrecoverable without new API calls.

**Next:**
1. When the rescore finishes, commit route-B code + tests + docs, then the rescore folder (as the reviewer said).
2. Then the 09:00 rulings in code: keep the set-aside reason (bounded vs tool_error); report partial-infra samples as separate lower-bound rows.
3. Then item 0.

### 2026-11-14 08:59 IST: correction

The entry above is headed 09:20 IST by mistake; it was written at 08:59 IST (system clock). Left as is (append-only).

### 2026-11-14 09:03 IST: item 0 started: gate regression corpus + sweep test written (not run yet)

**Files touched:**
- `tests/data/gate_corpus/{fifo,rr_arbiter,uart_tx}.props` (new): every distinct property the current gate accepts, collected from all `runs/**/gated.props` and `runs/**/feedback_*_response.txt`. Counts: fifo 47, rr_arbiter 278, uart_tx 335. Properties only. Key scan (nvapi-, gsk_, AIza, sk-or-, Bearer): none.
- `tests/test_gate_corpus.py` (new): for each design, everything the gate accepts must compile to a monitor that `yosys read -formal` reads. A failing batch is bisected down to the offending properties.

**Command:** scratchpad script `build_corpus.py`; it only reads runs/ and writes tests/data/.

**Diagnosis (read-only, `veriloop/sva_subset.py`):**
- `->` is not a token. The tokenizer emits `-` `>`, the gate's operator check accepts both, and the monitor gets `grant [ 0 ] - > (...)`.
- Unparenthesised `req |-> ##1 g || ##2 g`: `_parse_sequence` splits at every depth-0 `##`, giving the terms `g ||` (offset 1) and `g` (offset 3). Nothing checks that a term is a complete expression, so the dangling `||` reaches Yosys.
- Parenthesised `(##1 a) || (##2 a)` is caught only because the `##` stays inside the parentheses, and `_analyse_bool` rejects `##` inside an expression.

**Not run yet:** the sweep (yosys load would compete with the rescore's kill matrix, see the PDR timeout race at 08:59).

**Waiting on:** `1114-084821_rescore` (uart_tx kill matrix, 8 of 25 mutants at 09:00).
