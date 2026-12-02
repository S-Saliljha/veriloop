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

### 2026-11-14 02:25 IST (approx.): committed the campaign results folder (b6b4bc3)

**Command:** `git add results/1113-204019_campaign; git commit -m "campaign 1113-204019: results"` (NEXT_STEPS item 1).
**Checked first:** regex scan of the folder for key-like strings (nvapi-, gsk_, AIza, sk-or-, Bearer): none.
**Commit:** b6b4bc3, results folder only. The commit message says the route-B rows in report.md use pre-fix accounting.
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

### 2026-11-14 09:08 IST: committed route-B work (5a737e9) and gate corpus (e66f462)

**Owner asked:** commit the working tree changes.
**Commits:**
- `5a737e9` route B: four-outcome accounting, duplicate-label fix, offline rescore. Contents: `veriloop/{gen_sva,campaign,__main__}.py`, `tests/test_llm_pipelines.py`, CLAUDE.md, HISTORY.md, ITERATIONS.md, WORKLOG.md. Suite at that state: 71 passed.
- `e66f462` gate sweep: corpus + `tests/test_gate_corpus.py`. **Not run yet**; expected to fail until the item-0 fix.

**Left out on purpose:**
- `results/1114-084821_rescore/`: still running (no report.md yet). To be committed alone when it finishes, as the reviewer ruled.
- `docs/NEXT_STEPS.md`: the reviewer's file, stays untracked.

**This entry** is uncommitted (written after the commits).

### 2026-11-14 09:37 IST: read the 09:15 rulings; planned the time-limit change (no edits yet)

**Commands (read-only):** read `docs/NEXT_STEPS.md` and `veriloop/formal.py` (limits), and checked the rescore's progress.
**Finding:** `run_formal(pdr_timeout=120)` is shared by golden prove mode (pass 3) and kill mode (`qualify.py:201`, `repair.py:83`). The plan is two constants: golden 600 s, kill 120 s (unchanged, as ruled). Final results keep only the last pass's timing, so I'll add a per-check record of {name, pass, engine, limit_s, wall_s, status} to the formal evidence.
**Waiting on:** `1114-084821_rescore`, at mutant 19 of 25 of the uart_tx kill matrix (09:37). Slower than the original 43 min; CPU was shared with my scratch replay and the test suite earlier.
**Order once it finishes:**
1. Commit the rescore folder.
2. Sweep test before the fix, to get the "before" count.
3. Time-limit change, timing evidence and the near-limit line.
4. Set-aside reason, plus the lower-bound rows.
5. Item-0 gate/compiler fix and sweep after the fix.
6. Item-0 rescore with route-A replay of all samples and the per-reason breakdown.
7. HISTORY and commits.

### 2026-11-14 09:58 IST: rescore 1114-084821 finished and committed (9b8583c); ITERATIONS entry

**Command (background since 08:48):** `python -m veriloop rescore results\1113-204019_campaign --replay uart_tx nvidia:google/gemma-4-31b-it 1 45-55`. Exit 0.
**Outcome:**
- Gemma uart_tx s1: route A recovered (21/25), route B all_infra.
- Unchanged uart_tx samples reproduced exactly in the re-run kill matrix.
- Gemma uart_tx route A is now 49/75 = 65% [54-75%] (n = 3). The other route-A pools are unchanged.
- Route-B pools are in ITERATIONS.

**Checked first:** key scan of the folder, 0 hits.
**Commit:** 9b8583c (the folder only).
**Files touched:** `docs/ITERATIONS.md`, `docs/WORKLOG.md` (uncommitted).
**Next:** sweep test before the fix.

### 2026-11-14 09:59 IST: sweep BEFORE the fix: 24 of 660 gate-accepted properties cannot compile

**Command:** `. C:\oss-cad-suite\oss-cad-suite\environment.ps1; python -m pytest -q tests/test_gate_corpus.py`: 1 failed (rr_arbiter), 2 passed, 14 s. A bisect script listed the failing properties.
**Counts:**
- fifo: 0 of 47.
- **rr_arbiter: 24 of 278.**
- uart_tx: 0 of 335.
- **Total: 24 of 660.**

**The 24, by shape:**
- 4 use `->` (`(grant[i] -> $past(req[i]))`, gpt-oss R3).
- 20 mix `||`, `|` or `&&` with `##` (R6 "within N cycles" attempts). Three shapes:
  - unparenthesised: `req |-> ##1 g || ##2 g`;
  - parenthesised consequent: `|=> (g || ##1 g)` and `(g | ##1 g | ...)`;
  - parenthesised antecedent: `(req && ##1 req && ...) |=> g`.

**New detail vs the review:** a parenthesised sequence like `(g || ##1 g)` is also accepted, because `_unwrap_sequence` strips the outer parentheses whenever they contain a `##`. The reviewer's rejected example `(##1 a) || (##2 a)` differs: there, each `##` sits inside its own parentheses.
**Fix plan:** a well-formedness check on every term and on disable iff (an operand/operator state machine), which catches all three shapes, with teaching messages.

### 2026-11-14 10:04 IST: golden PDR limit 600 s, per-check timing, set-aside reasons, lower-bound rows (09:15 rulings; uncommitted)

**Files touched:**
- `veriloop/formal.py`:
  - `GOLDEN_PDR_TIMEOUT = 600`, `KILL_PDR_TIMEOUT = 120`. `run_formal(pdr_timeout=None)` picks by mode, so kill mode (qualify, repair) is unchanged. Golden prove mode now also covers `qualify.py:55` (the reference's own golden check) and the `formal` CLI.
  - `FormalReport.checks` records every check that ran in every pass: name, kind, job, engine, limit_s, wall_s, status.
  - `FormalReport.near_limit()` lists checks with wall_s >= limit_s / 2.
- `veriloop/gen_sva.py`:
  - `GenResult.near_limit_checks` (route A); route-B round entries get `set_aside_reason` {name: bounded | tool_error}; `fb["near_limit_checks"]`.
  - `feedback_summary` adds `set_aside_reasons` (old logs: tool_error if the batch errored, otherwise "unrecorded (older log)") and `requests_lost`.
- `veriloop/campaign.py`:
  - +feedback rows split set_aside into bounded_only / tool_errors by reason, with `infra` on its own.
  - Route-B table shows the reasons.
  - Pooled table: (a) complete samples pooled; (b) one "lower bound … (n feedback request(s) lost)" row per partial_infra sample, never pooled; (c) all_infra/crashed listed as excluded.
  - New line: "Golden checks finishing within 2x of their time limit", per design, or "not recorded" for older samples.
- `tests/test_llm_pipelines.py`: 3 new tests (lower-bound row, set-aside reason, limits + near_limit rule).

**Command:** `python -m pytest -q tests/test_llm_pipelines.py`: 19 passed, 192 s.
**Not done yet:** HISTORY entry for the limit change (comes with item 0's HISTORY entry); full suite.

### 2026-11-14 10:07 IST: item-0 gate/compiler fix; sweep AFTER the fix: 0 of 638 accepted properties uncompilable

**Files touched:**
- `veriloop/sva_subset.py`:
  - `->` and `<->` are now tokens. Inside parentheses, `_desugar_implication` rewrites them to `(!(a) || (b))` and `((!(a)) == (!(b)))` (right-associative, lowest precedence). At term top level they are rejected with "must be inside parentheses".
  - New `_check_expression` (operand/operator state machine; handles calls, concat/replication, bit selects, ternary) runs on every term and on disable iff.
  - `_parse_sequence` rejects a part ending in an operator before `##`, or starting with a binary operator after `##N`. The message teaches: "##[m:n] and or/and/intersect/throughout/within are not in the subset", plus the hold-and-look-back idiom.
  - Sequence words (or, and, intersect ...) used as names get the same message, and the ranged-delay message now includes the idiom.
- `veriloop/refsem.py`: docstring only (leaves are Python callables, so `->`/`<->` live in the test's leaf table).
- `tests/test_monitor_differential.py`: 5 new leaves with `->` / `<->`.
- `tests/test_gate_corpus.py`: 10 new gate-message tests (sequence mixing in 5 shapes, `->` only in parentheses, incomplete expressions).
- Scratchpad: `patch_subset.py` (applied the edit), `spot.py`.

**Commands:**
- `python -m pytest -q tests/test_gate_corpus.py`: 3 passed (the sweep).
- `python -m pytest -q tests/test_gate_corpus.py tests/test_monitor_differential.py`: 18 passed.

**Sweep, before vs after:**

| | Before | After |
|---|---|---|
| fifo | 0 of 47 uncompilable | 47 accepted, 0 uncompilable |
| rr_arbiter | 24 of 278 uncompilable | 258 accepted (20 now rejected, all the sequence-mixing R6 ones), 0 uncompilable |
| uart_tx | 0 of 335 uncompilable | 335 accepted, 0 uncompilable |

The 4 `->` properties (gpt-oss R3) are now accepted and compile. No other corpus property changed status.
**Started:** full test suite (background).
**Next:** item-0 rescore (route-A replay of all 12 samples, new gate + 600 s golden PDR limit), with a per-reason breakdown.

### 2026-11-14 10:09 IST: item-0 rescore tooling: `rescore --route-a-all` (uncommitted, not run yet)

**Files touched:**
- `veriloop/campaign.py`: new `replay_route_a(src)`, `_RouteAReplay`, `_route_a_answers`, `_prop_status`, `_pdr_over`.
  - It reads gens from a rescore folder and cassettes from the campaign named in its `rescored_from`.
  - Each sample's recorded answers are picked by matching the `response_*.txt` files in its run folder.
  - It replays route A (feedback 0) with the current gate and judge and re-runs both kill matrices.
  - A changed gate-fix request reuses the recorded answer to that round (logged as `fix_answers_reused`). Properties only the new gate rejects get no fix round (as ruled).
  - Every assertion whose status changed is classified:
    - gate/compiler fix: now gate-rejected, or was tool_error;
    - time limit: was bounded or tool_error, and the new PDR check took > 120 s;
    - other (run-to-run difference).
  - The report gets a "three reasons" note, the replay list and the per-property change table.
- `veriloop/__main__.py`: `rescore <folder> --route-a-all`.

**Check (read-only):** answers found for all 12 samples. Gemma rr_arbiter s0/s1 recorded no gate-fix round, so their newly rejected R6 properties will be gate-rejected with no fix round.
**Waiting on:** the full test suite (background, started after the gate fix). The rescore starts only if the suite passes.

### 2026-11-14 10:24 IST: full suite 86 passed / 1 failed (message wording); fixed; item-0 rescore started

**Command:** `python -m pytest -q` (background, 969 s): **86 passed, 1 failed**.
**The failure:** `tests/test_sva_subset.py::test_rejections_are_specific[... s_eventually b ...]`. It expected "unknown name"; the gate now says "'s_eventually' is a sequence/property operator and is not in the subset" (item-0 message change). The property is still rejected.
**Fix:** `tests/test_sva_subset.py:57`, expected text is now "sequence/property operator". `python -m pytest -q tests/test_sva_subset.py`: 30 passed. Suite total: 87 passed, counting the 86 from the full run on unchanged code; only the test's expected text changed since then.
**Started (background):** `python -m veriloop rescore results\1114-084821_rescore --route-a-all`, API keys removed from the process. It writes a new `results/<time>_rescore/` folder.
**No `veriloop/` edits until it finishes.**

### 2026-11-14 11:19 IST: item-0 rescore finished (results/1114-102431_rescore): no route-A kill rate changed; classifier and wording fixes

**Command (background):** `python -m veriloop rescore results\1114-084821_rescore --route-a-all`, exit 0.
**Outcome:**
- All 12 samples replayed OK.
- Gemma rr s0/s1: `fix round 1: REPLAY_MISS` (no recorded fix round), as expected and ruled.
- Route-A pools are identical to before (table in ITERATIONS).
- 13 status changes: 12 gate fix, 1 time limit.
- Near-limit checks: 0.

**Two mistakes in that folder's report (folder left untouched, rule 2):**
1. Gemma uart s1 `a_r3_busy_duration` is labelled "other", but it is the time limit. Its PDR job was cut off at 120 s in both earlier runs (no `sby.log`), and passed in 118.2 s now.
2. The "kill rates carried over unless replayed" sentence is wrong for a full route-A replay.

**Fixes (code):**
- `campaign._pdr_timed_out` detects cut-off PDR jobs in the previous run, and the classifier uses it.
- `render_campaign` omits the "carried over" line for route-A replays.
- 2 new tests; the 7 related tests pass.

**Files touched:** `veriloop/campaign.py`, `tests/test_llm_pipelines.py`, `results/HISTORY.md` (time-limit and gate-bug entries), `docs/ITERATIONS.md`.
**Started:** full suite (background), before committing item 0.

### 2026-11-14 11:28 IST: full suite 89 passed; item 0 committed (d6e55f9) and rescore folder committed (ec4b31b)

**Command:** `python -m pytest -q` (background): **89 passed**, 0 failed, 504 s.
**Commits:**
- `d6e55f9` item 0: gate/compiler fix, golden PDR limit 600 s + per-check timing, set-aside reasons, lower-bound rows, `rescore --route-a-all`, tests and docs.
- `ec4b31b` `results/1114-102431_rescore` only (key scan: 0 hits).

**Dead end:** the first attempt at the ec4b31b commit failed. The double quotes in the PowerShell here-string message broke argument passing (git read part of the message as a pathspec). Re-done with `git commit -F <file>`. Nothing was lost; the folder stayed staged.
**State:** working tree clean except `docs/NEXT_STEPS.md` (the reviewer's, untracked) and this entry.
**Next in the reviewer's queue:** item 3 (`xsim-check`, needs Vivado; the owner may run it), item 4 (small repair campaign).

### 2026-11-14 11:35 IST: owner said "Yes, run it" (xsim-check, item 3); read the 11:35 rulings; replay-rule compliance check

**Read:** NEXT_STEPS 11:35. New rulings:
- **Gate-fix replay:** reuse a recorded fix answer only if the round's gate-rejected label set is identical. Otherwise count the newly rejected properties as "gate-rejected, no fix round", and log per sample which case applied.
- **Kill-mode timing:** record elapsed time for kill-mode checks too, and show a near-limit count in the kill-matrix report.
- Phase 2 is locked until items 0-3 are done.

**Check (read-only)** of `results/1114-102431_rescore/results.json`: `fix_answers_reused` is empty for all 12 samples, so the purpose fallback never fired.
- **Identical set (exact request match, recorded fix answers re-judged):** rr gpt s0 (1 fix round), rr gemma s2 (2), all six uart_tx samples (1 each). The other two rr samples had no fix round.
- **Set differs, no recording:** rr gemma s0 and s1. Their newly rejected R6 properties (4 each, listed in the report's change table) count as gate-rejected with no fix round.

So 1114-102431 conforms to the rule. The code does not enforce it yet (the fallback reuses by purpose without comparing sets); I'll fix that after xsim.
**Tools:** Vivado 2026.1 at `C:\AMDDesignTools\2026.1\Vivado\bin` (xvlog/xelab/xsim on PATH).
**Starting (background):** `python -m veriloop xsim-check designs/<d> --mutants 15` for fifo, rr_arbiter, uart_tx, in sequence. No `veriloop/` edits until it finishes.

### 2026-11-14 11:37 IST: xsim-check first attempt failed (XSIM_ERROR, our command line); fixed; restarting

**Dead end:** `xsim-check designs/fifo` gave `golden icarus=[] xsim=XSIM_ERROR` (run folder `runs/fifo/1114-113559_xsimcheck`, abandoned). xvlog and xelab passed; xsim printed "Expected a switch but found 0" and its usage text.
**Cause:** on Windows, Vivado's tools are .bat wrappers, and cmd.exe splits arguments at '='. So `-testplusarg NONCE=0123456789abcdef` reached xsim as two arguments.
**Confirmed** in the scratchpad (`xsim_args.py`): unquoted gives the usage error; `"SEED=1"` runs (exit 0, plusarg seen).
**Fix:** `veriloop/xsim_check.py`, new `_bat_safe()`. It quotes arguments containing '=' when the tool is a .bat; real executables (Linux) are untouched. New `tests/test_xsim_args.py`: 2 passed.
**Stopped:** the background task (it would have given XSIM_ERROR for every case). No Vivado processes left.
**Restarting:** xsim-check for fifo, rr_arbiter, uart_tx (--mutants 15), in the background.

### 2026-11-14 11:40 IST: xsim-check fifo done: 15/16 identical, 0 false alarms, 1 XSim-only, explained as an X-handling difference

**Run:** `runs/fifo/1114-113738_xsimcheck/xsim_check.json` (golden + 15 mutants, seed 1).
**Result:** 16 cases. 15 identical. 0 false alarms (monitor fails, native SVA does not). 1 "XSim only": `ROR_002_L27`, `a_head_stable`, one failure at t = 65 ns.
**Not the documented reset gap.** Reset is released at 30 ns and the clock period is 10 ns. The attempt judged at 65 ns has a 1-cycle history window, which reset left 3 edges earlier.
**Cause:** the fifo memory is not reset (spec R1), so `rd_data = mem[rptr]` is X until written. The mutant inverts `empty`, so `a_head_stable` (`!empty && !rd_en |=> $stable(rd_data)`) is armed from the start.
- Native SVA (LRM): sampled-value functions compare with case equality, so X -> value is a change and the assertion fails. A boolean that evaluates to X counts as false.
- Our monitor emits `h0 == h1` and `if (guard && !ok)`. With X, `ok` is X and `if (X)` does not fire, so the monitor passes silently.

**Confirmed by a minimal experiment** (scratchpad `xprobe/run.py`; d is X then 5, b is X then 1):

| Probe | Icarus monitor | XSim native |
|---|---|---|
| `1 |-> d == 5` | no failure | fails at 25, 35, 45, 55 ns |
| `1 |=> $stable(d)` | no failure | fails at 65 ns |
| `$rose(b) |-> 0` | no failure | fails at 65 ns |

**Direction:** the monitor can miss, but never raises a false alarm. Formal (Yosys) is 2-state, so the formal judge and every kill rate are unaffected. It matters only for simulation verdicts.
**Not fixed.** A change to the monitor's simulation semantics is a judge change: reviewer to rule. Proposed fix, simulation branch only:
- each term counts only if `=== 1'b1` (X counts as false, as in SVA);
- `$stable`/`$changed` use `===`/`!==`;
- `$rose` = `h0 === 1 && h1 !== 1`; `$fell` = `h0 === 0 && h1 !== 0`;
- add X leaves to the differential test;
- re-run xsim-check.

**Still running:** rr_arbiter (4/4 identical so far), then uart_tx.

### 2026-11-14 11:43 IST: xsim-check finished on all three designs: 47/48 identical, 0 false alarms

**Results:**
- fifo: 15/16 identical (1 XSim-only, the X case).
- rr_arbiter: 16/16 identical.
- uart_tx: 16/16 identical.
- Total: 0 false alarms. Table in ITERATIONS.

**Files touched:** `docs/ITERATIONS.md` (item-3 entry); earlier this turn `veriloop/xsim_check.py` and `tests/test_xsim_args.py`.
**Open, for reviewer/owner:**
1. The X-semantics fix in the monitor's simulation branch (proposal in the entry above).
2. Enforce the 11:35 replay rule in code: compare the gate-rejected label sets before reusing a recorded fix answer.
3. Kill-mode timing and near-limit count in the kill-matrix report (11:35 ruling).

### 2026-11-14 11:47 IST: owner said "Fix it now": monitor's simulation branch now handles X like native SVA (uncommitted)

**Read first:** NEXT_STEPS (no change since 11:35). The owner decided directly, so I didn't wait for a reviewer ruling.
**Files touched:**
- `veriloop/sva_subset.py`, simulation branch only (`ifndef FORMAL`):
  - each term counts only if `=== 1'b1` (X antecedent: no trigger; X consequent: fail), used by the assert check, the cover hit and the trigger probe (new wires `_ok4`, `_hit4`, `_trig4`);
  - `$stable`/`$changed` now use `===`/`!==`;
  - `$rose` = `h0 === 1 && h1 !== 1`; `$fell` = `h0 === 0 && h1 !== 0` (term wires get an ifdef FORMAL/else pair only where they differ);
  - the FORMAL branch is unchanged; docstring updated.
- `tests/test_monitor_differential.py`: new `test_monitor_handles_x_like_native_sva`. Six probes, with expected failures pinned from XSim (X boolean, X antecedent, $stable, $changed, $rose, $fell).

**Evidence:** scratchpad `xprobe/run.py`, extended to 6 probes. Icarus (new monitor) and XSim (native) give the same 11 failures at the same times. Before the fix, the monitor gave 0.
**Commands:** `python -m pytest -q tests/test_monitor_differential.py tests/test_gate_corpus.py tests/test_sva_subset.py`: 49 passed (the Yosys sweep still reads every monitor).
**Effect on numbers:** none on formal (every kill rate is formal). Simulation with properties is used by the repair judge and by xsim-check. No repair campaign has run yet, so no committed number changes.
**Next:** re-run xsim-check on all three designs, then the full suite, then HISTORY + commit.

### 2026-11-14 11:55 IST: X fix re-checked with xsim-check: fifo and uart_tx now 16/16, but rr_arbiter has a false alarm in EVERY case (time-0 reset race); fix NOT committed

**Command:** `python -m veriloop xsim-check designs/<d> --mutants 15` for all three (background).

| Design | Result | Folder |
|---|---|---|
| fifo | 16/16 identical (the X case is fixed) | `runs/fifo/1114-114717_xsimcheck` |
| uart_tx | 16/16 identical | `runs/uart_tx/1114-115046_xsimcheck` |
| rr_arbiter | **0/16 identical**: `a_reset_grant_zero` (`!rst_n |-> grant == 0`, no disable iff) fails in Icarus at t = 5 ns in every case, golden included | `runs/rr_arbiter/1114-114902_xsimcheck` |

**Root cause (scratchpad `t0probe/`): a simulator difference at time 0, not the monitor.**
- The testbenches start reset with a declaration initializer (`logic rst_n = 0`, in all three tbs), and the arbiter's reset is asynchronous (`negedge rst_n`).
- With the design in its own module, XSim turns the time-0 X -> 0 on the `rst_n` port into a negedge, so the reset runs at time 0 and `grant` = 0000 at 4 ns. Icarus does not, so `grant` = xxxx until the first clock edge at 5 ns (probe `t2.sv`, the same structure run in both).
- At the 5 ns edge, Icarus therefore really has `grant` = X during reset, and under SVA rules the property fails. XSim with the assertion in the same module as the flop also fails at 5 ns (probe `t1.sv`). Only the port structure makes XSim reset at time 0.
- Before the fix, this X passed silently in Icarus. So the reference testbench's R1-during-reset check at the first edge never really checked anything in Icarus.

**Consequence:** `python -m veriloop sim designs/rr_arbiter` (golden, with reference properties) now **FAILS** (a_reset_grant_zero x1); fifo and uart_tx PASS. Golden simulation is a gate in the pipeline (repair judge), so the fix must not be committed alone.
**Options (owner to decide):**
- (A) Remove the time-0 race in the testbenches. Start `rst_n = 1` and drive it to 0 at #1, before the first clock edge, so every simulator sees a real negedge. This is an environment change: HISTORY entry, then re-run the baseline to confirm testbench kill rates are unchanged.
- (B) Revert the X fix, keep the documented difference, and fix the testbench race separately.

**State:** the X fix and its test are in the working tree, uncommitted. The full suite has not been run with it.

### 2026-11-14 12:05 IST: 12:05 ruling: keep the X fix, fix the testbench reset race in all three testbenches (uncommitted)

**Read:** NEXT_STEPS 12:05. Keep the X fix; testbench fix as option 1; baseline re-run for all three; three commits. Also a correction to my 11:57 entry, and the 4 uncaught data-bit mutant IDs for the `$past` finding.
**Correction verified:** the arbiter testbench's reset check is `if (grant !== '0)` at the negedges (10/20/30 ns), so it does catch X. Its first check is after the 5 ns posedge, where the reset branch has already cleared `grant`. The silent pass was in the PROPERTY at the first sampled edge (5 ns), not in the testbench check. My 11:57 wording ("the testbench's check never really checked anything") was wrong.
**Files touched:** `designs/{fifo,rr_arbiter,uart_tx}/tb/*_tb.sv`: `rst_n` declared 1, and `#1 rst_n = 0;` at the start of the stimulus initial block, with a comment explaining why. The reset release is unchanged (3rd negedge, 30 ns), so the reset covers the same posedges (5/15/25 ns).
**Check:** `python -m veriloop sim designs/<d>` (golden + reference properties): fifo PASS 5427 checks, rr_arbiter PASS 4003, uart_tx PASS 6000. Check counts are the same as before.
**Seals:** the manifests hash only the reference RTL and the mutants (`qualify.py:133-166`); testbench hashes go only into per-run evidence. Manifests and seals are untouched.
**Next, in sequence (no parallel load):** xsim-check x3, then the full suite, then `python -m veriloop baseline`.

### 2026-11-14 12:11 IST: xsim-check after the X fix + testbench race fix: 48/48 identical, 0 false alarms

**Command:** `python -m veriloop xsim-check designs/<d> --mutants 15` for all three.
**Result:**

| Design | Identical | Folder |
|---|---|---|
| fifo | 16/16 | `runs/fifo/1114-120559_xsimcheck` |
| rr_arbiter | 16/16 | `runs/rr_arbiter/1114-120734_xsimcheck` |
| uart_tx | 16/16 | `runs/uart_tx/1114-120916_xsimcheck` |

0 false alarms, 0 XSim-only.
**Also:** `results/HISTORY.md` gets two entries: X handling + reset race; the `$past` addendum with the 4 mutant IDs. The IDs were verified against `runs/uart_tx/1114-103641_rescore/kill_matrix.json`. The testbench also kills all four, and attribution to the data-bit properties is the reviewer's, not measured (attribution off), as the entry says.
**Next:** full suite, then the baseline.

### 2026-11-14 12:20 IST: full suite 92 passed; baseline re-run started

**Command:** `python -m pytest -q`: **92 passed**, 0 failed, 504 s. This includes the X regression test, the differential test and the gate sweep.
**Started (background, nothing else running):** `python -m veriloop baseline`, all three designs, all valid mutants, testbench + reference properties + ablation.
**Expected:** identical to `results/baseline_20261113_045912`:

| Design | Testbench | Reference properties | Ablation |
|---|---|---|---|
| fifo | 33/33 | 33/33 | 20/33 |
| rr_arbiter | 24/24 | 24/24 | 8/24 |
| uart_tx | 43/44 | 43/44 | 37/44 |

Any difference gets mutant IDs and an explanation before anything else.

### 2026-11-14 12:40 IST: baseline re-run identical (results/1114-122014_baseline); committing in three parts

**Command:** `python -m veriloop baseline`, exit 0, nothing else running.
**Outcome:**
- Every detector x split (dev / heldout / all) count is equal to `results/baseline_20261113_045912` on all three designs.
- Escapes: uart_tx testbench `CRP_001_L26`, uart_tx reference properties `SAH_001_L25` (both documented in HISTORY on 2026-11-13); none on fifo or rr_arbiter.
- The old run's kill matrices point to /home/claude/... (another machine), so a row-by-row comparison was not possible.

**12:05 "done when", all met:** golden simulation passes on all three; xsim-check 48/48, 0 false alarms; the X regression test and the full suite pass (92); baseline logged.
**Files touched:** `docs/ITERATIONS.md`.

### 2026-11-14 12:40 IST: committed the 12:05 ruling in three parts

**Commits:**
- `965f32f`: monitor X semantics (simulation branch) + X regression test.
- `f22de78`: testbench reset race fix (all three) + HISTORY (X/race, `$past` addendum) + ITERATIONS + WORKLOG.
- `e801c4c`: `results/1114-122014_baseline` (key scan: 0 hits).

**State:** working tree clean except `docs/NEXT_STEPS.md` (the reviewer's) and this entry.
**Still open (11:35 ruling, "do after this"):**
1. Enforce the label-set comparison before reusing a recorded fix answer in `replay_route_a`.
2. Kill-mode timing and near-limit counts in the kill-matrix report.

Then item 4 (small repair campaign). Phase 2 stays locked until items 0-3 are reviewed.

### 2026-11-14 20:56 IST: owner said "Yes, do them": replay label-set rule enforced; kill-mode timing (11:35 ruling) (uncommitted)

**Read first:** NEXT_STEPS (no change since 12:05).
**Files touched:**
- `veriloop/campaign.py`:
  - new `rejected_labels(fix_request)`;
  - `_RouteAReplay` rewritten. Per gate-fix round it logs one case: `exact` (recording used), `same_set` (same rejected-label multiset, new message text: recorded answer reused and re-judged), `set_differs` or `no_recording` (no recorded answer used; `new_only` lists the newly rejected properties);
  - replay records store `fix_rounds` and the report lists the case per round; the "three reasons" note now states the rule;
  - `_section` keeps `kill_timing`, and the campaign report gets a "Mutant (kill) checks" line (near limit, PDR fall-backs, survived after fall-back).
- `veriloop/qualify.py`:
  - each formal detector cell gets `timing` {checks, max_wall_s, near_limit, pdr_fell_back};
  - new `timing_summary()` in `kill_matrix.json` (`timing`) and a "Timing (formal kill checks)" table in `kill_matrix.md`.
- `tests/test_replay_and_timing.py` (new): 6 tests (label extraction, the four replay cases, timing summary).

**Checks:**
- `rejected_labels` on all 12 recorded fix requests in `results/1113-204019_campaign/cassettes`: labels found as expected. One unlabelled item, starting with a stray code fence, is keyed by its normalised text; repeated labels are compared as multisets.
- `python -m pytest -q tests/test_replay_and_timing.py`: 6 passed.

**Effect:** none on committed numbers. Rescore `1114-102431` already met the rule (no recorded answer was reused), and the timing fields only appear in new kill matrices.
**Started:** full suite (background).

### 2026-11-14 21:05 IST: full suite 98 passed; committing the replay rule + kill-mode timing

**Command:** `python -m pytest -q`: **98 passed**, 0 failed, 541 s.
**Commit:** see the next `git log` entry ("replay: enforce label-set rule; kill-mode timing").
**Open:** nothing from the 11:35 or 12:05 rulings. Next in the queue: item 4 (small repair campaign). Phase 2 is locked until the reviewer signs off items 0-3.

### 2026-11-14 21:43 IST: read NEXT_STEPS 21:30 (old item 4 cancelled; P4b first); P4b (a) and (d) done (uncommitted)

**Read:** NEXT_STEPS 21:30.
- New rule: quote commit hashes only from `git log`. Noted: my summary at 21:05 quoted `fc4a06f`; the real commit is `90187e7`.
- Queue: P4b (a, d, e, then b for review before freezing, then c) -> P5 on three designs -> freeze v1 -> Phase 2.

**(a) Files touched:**
- `veriloop/campaign.py`: `repair_cases` now draws VALID DEV mutants (same hash order); docstring and module note updated.
- New repair cases: fifo SAC_003_L28, CRP_011_L41, CRP_010_L41, AOR_004_L41, LOR_001_L23, ROR_001_L26; rr_arbiter CRP_005_L24, LOR_001_L23, LND_001_L23, SAH_003_L37, ROR_001_L22, SAH_001_L34; uart_tx SAH_002_L35, AOR_004_L62, ROR_003_L52, CRP_006_L37, AOR_005_L70, ROR_004_L54.
- HISTORY entry. No repair campaign has run, so no held-out mutant was exposed.

**(d) Files touched:**
- `veriloop/repair.py`: new `VisibleJudge` (name, props_text or None for the reference properties, testbench on/off), `FULL_JUDGE` (default, unchanged behaviour) and `visible_pass()`. `collect_evidence` and `repair_case` take `judge`; the tb status is `NOT_RUN` when the testbench is off; `RepairResult.judge` added.
- `tests/test_repair_judges.py` (new), 3 tests:
  - weak judge (fifo control_only, no tb) + scripted fix reading `mem[wptr]` gives **PLAUSIBLE_INCORRECT**, equivalence DIFFERENT;
  - the full judge rejects the same fix (VISIBLE_FAIL);
  - repair_cases never returns held-out mutants.

**Dead end:** first test run, 1 failed. `collect_evidence` still returned `sim.status` when the testbench was skipped (UnboundLocalError). Fixed to `tb_status`.
**Command:** `python -m pytest -q tests/test_repair_judges.py tests/test_llm_pipelines.py -k "judge or held_out or repair_loop"`: 4 passed, 48 s.
**Next:** (e) equivalence-as-grade review per design.

### 2026-11-14 21:45 IST: P4b (e) equivalence-as-grade review written (designs/*/spec_notes.md, new; uncommitted)

**Method:** read each `spec.md`, the reference RTL, `design.json` care conditions and `equiv.miter_text`. The miter forces reset only on the first cycle; afterwards `rst_n` and all inputs are free, and every output is compared on every edge, including during reset.
**Verdicts:**
- **fifo:** fair. The only freedom (`rd_data` while empty, R8) is covered by the care condition `rd_data: !empty`; reset forces `empty` = 1, so that is covered too.
- **rr_arbiter:** fair, `grant` determined at every edge (R1, R3, R4, R5); async reset is stated, so a sync-reset candidate is correctly different.
- **uart_tx:** fair except **two reset gaps** that the reference resolves conventionally and the spec never states:
  - (1) `busy` while reset is low;
  - (2) behaviour after a reset in the middle of a frame (abort or resume).

  Equivalence compares both. **Reviewer to decide:** state them in `spec.md` R1 (a spec change, so a HISTORY entry; spec.md is a prompt input), or keep the spec and flag reset-only distinguishing traces for hand check. Mutant `SAH_001_L25` sits in this gap.

**Files:** `designs/{fifo,rr_arbiter,uart_tx}/spec_notes.md` (new; no code reads them, so they reach no prompt).
**Started:** full suite (background).

### 2026-11-14 21:54 IST: full suite 101 passed; committed P4b (a, d, e)

**Command:** `python -m pytest -q`: 101 passed, 526 s.
**Commit (from git log):** `ef80d52`.
**Next:** P4b (b), draft realistic bugs and log them for the reviewer before freezing.

### 2026-11-14 21:55 IST: P4b (b) DRAFT realistic bugs written (19); checker added; check running (uncommitted, NOT frozen)

**Files touched:**
- `designs/{fifo,rr_arbiter,uart_tx}/bugs/*.sv` + `bugs.json` (new), status "DRAFT: not frozen, not hashed, not shown to any model". Each file is a full copy of the reference RTL with exact text replacements (scratchpad `draft_bugs.py`, each replacement asserted to apply once).
- `veriloop/bugs.py` (new): `check_bug` / `check_bugs`. Fair case = compiles with the same ports, the FULL visible judge catches it (tb fails or a reference property fails), and equivalence is DIFFERENT.
- `veriloop/__main__.py`: `bugs-check <design>`.

**The 19 drafts:**

fifo:
- RB_FIFO_1 rptr not reset.
- RB_FIFO_2 read accepted without checking empty.
- RB_FIFO_3 write while full accepted if a read happens on the same edge (R4).
- RB_FIFO_4 mem written on wr_en, not on an accepted write (overwrites the head when full).
- RB_FIFO_5 full one word early.
- RB_FIFO_6 rd_data registered (not first-word fall-through).

rr_arbiter:
- RB_ARB_1 pointer not reset.
- RB_ARB_2 search starts at the last winner.
- RB_ARB_3 loop one short (a lone repeat request is never granted).
- RB_ARB_4 pointer advances when idle.
- RB_ARB_5 grant combinational, not registered.
- RB_ARB_6 the holder keeps the grant while it requests (no rotation).

uart_tx:
- RB_UART_1 MSB first.
- RB_UART_2 stop bit skipped.
- RB_UART_3 request while busy re-latches the byte.
- RB_UART_4 tx_data used live, not latched.
- RB_UART_5 stop bit one cycle short.
- RB_UART_6 tx not reset high.
- RB_UART_7 busy drops in the last stop cycle, but the request is still ignored.

**Running (background):** `python -m veriloop bugs-check designs/<d>` for all three.

### 2026-11-14 22:09 IST: draft bugs checked: 19/19 fair cases; owner asked to log judge escapes: docs/JUDGE_ESCAPES.md added (uncommitted)

**Bug check:** `python -m veriloop bugs-check designs/<d>`:

| Design | Fair | Report |
|---|---|---|
| fifo | 6/6 | `runs/fifo/1114-215546_bugcheck` |
| rr_arbiter | 6/6 | `runs/rr_arbiter/1114-215641_bugcheck` |
| uart_tx | 7/7 | `runs/uart_tx/1114-215752_bugcheck` |

Every draft compiles with the same ports, is caught by the FULL visible judge, and is DIFFERENT from the reference.
**Two single-detector escapes:**
- **RB_ARB_4** (pointer advances when idle): testbench catches it; **0 reference properties fail**. No property states R5's "when nothing is granted, the priority order does not change".
- **RB_UART_6** (tx not reset high): properties catch it (1); **testbench PASSES**. This is the same blind spot as mutant CRP_001_L26 (the testbench does not check during reset).

**Owner's request:** log every bug missed by the judge, testbench or properties, for analysing the agent.
- `veriloop/bugs.py`: `check_bug` now records `tb_caught` / `props_caught`. New `escapes()` and `log_escapes(report)`; `check_bugs` appends escapes automatically.
- `docs/JUDGE_ESCAPES.md` (new, append-only): one row per escape with time, design, bug, category, missed by, caught by, equivalence and evidence folder. It has a hand-written section above the table with the two baseline mutant escapes (CRP_001_L26 testbench, SAH_001_L25 properties).
- `python -m veriloop bugs-check --log-only <bugcheck.json>` backfills from an existing report. Backfilled the three reports: 2 rows. A re-run adds 0 (deduplicated per run).
- `tests/test_bugs.py` (new): 2 tests, passed.

**Dead end:** my first patch to `bugs.py` (via a bash heredoc) turned `\n` into real newlines inside two string literals (syntax error). Fixed with Edit before anything ran.
**For the reviewer:** the 19 drafts (list in the 21:55 entry) are ready for checking. **Not frozen.** Also: RB_ARB_4 and RB_UART_6 show judge gaps. Do not fix the judge from them without a ruling.
**Started:** full suite (background).

### 2026-11-14 22:19 IST: full suite 103 passed; committed P4b (b) drafts + bugs-check + escape log

**Command:** `python -m pytest -q`: 103 passed, 521 s.
**Commit (from git log):** `b89e21a P4b (b): 19 DRAFT realistic bugs, bugs-check, judge-escape log`.
**Waiting on:** the reviewer to check the 19 drafts before freezing; a ruling on the two judge gaps (RB_ARB_4, RB_UART_6) and the two uart_tx spec reset gaps. Then P4b (c).

### 2026-11-14 23:15 IST: 22:45 review applied: RB_ARB_3 replaced, measured sizes, LF hashing, duplicate check, freeze tool, RESET_ONLY_DIFFERENCE (uncommitted; not frozen yet)

**Read:** NEXT_STEPS 22:45, the review of the 19 drafts.
**Bug fixes (scratchpad generator `draft_bugs.py`, regenerated):**
- **RB_ARB_3 replaced.** The old one (loop bound `<=` -> `<`) duplicated dev mutant ROR_001_L22. The new one is a wrong wrap-around: `% (N - 1)` instead of `% N` in all three places, 3 lines.
- **lines_changed recomputed with a real diff on LF text.** The cause was two bugs of mine: the old count compared lines by position, so every line after an insertion or deletion counted as changed (stored 18/37/51 for RB_FIFO_1/RB_UART_3/RB_UART_6; real 1/2/1); and the files were CRLF because Python's text mode on Windows writes CRLF.
  - Files are now written LF, like the reference; 0 CRLF files left.
  - The reference RTL bytes are untouched.
- **Labels:** "(multi-line)" removed from all categories. A measured `lines_changed` and `size` field replace it. 13 single-line; 6 multi-line: RB_ARB_3 (3), RB_ARB_5 (2), RB_ARB_6 (6), RB_UART_1 (2), RB_UART_3 (2), RB_UART_4 (2). RB_FIFO_6 and RB_ARB_2 were mislabelled; both are 1 line.

**Code (`veriloop/bugs.py`):**
- `lf_text` / `lf_sha256`: hashes on LF-normalised text.
- `duplicate_of_mutant`: whitespace- and line-ending-insensitive comparison with every manifest mutant applied to the reference. It flags the old RB_ARB_3 as ROR_001_L22; none of the 19 current bugs is a duplicate. A duplicate is not a fair case.
- `verify_frozen`, `seal_of`.
- `freeze_bugs` + CLI `bugs-freeze <design>`: runs the check, refuses on any unfair case, and writes per-bug sha256, reference_sha256_lf, seal, frozen_at and the check report. Once frozen, `bugs-check` verifies the hashes first.

**RESET_ONLY_DIFFERENCE (22:45 ruling, option 2 automated):**
- `equiv.check_equivalence(reset_held_inactive=True)` adds `assume(!(reset_active))` after the first cycle.
- In `repair.py`, a DIFFERENT candidate gets this second check; if EQUIVALENT or BOUNDED_EQUIVALENT there, its grade is `RESET_ONLY_DIFFERENCE` (not solved, not incorrect). New `RepairResult.equivalence_reset_held`.
- The campaign repair table has a new column.

**Tests:**
- New: uart_tx candidate with `busy = (state != S_IDLE) || !rst_n` gives RESET_ONLY_DIFFERENCE.
- New: duplicate detected despite an extra space and CRLF.
- New: LF hash ignores line endings.
- `python -m pytest -q tests/test_repair_judges.py tests/test_bugs.py`: 8 passed, 213 s.

**Dead ends:** two more heredoc escaping errors (a generator patch that wrote nothing, and `\n` inside an f-string in `equiv.py`). Both fixed with the editor. From now on I edit code with the editor, not heredocs.
**Interrupted:** my previous turn ended right after the tests, before this entry. The owner said "Try again".
**Next:** spec_notes (uniform reset rule) + HISTORY; `bugs-freeze` x3; full suite; commit.

### 2026-11-14 23:29 IST: realistic bugs FROZEN (19/19 fair); spec_notes reset rule; HISTORY entry

**Command:** `python -m veriloop bugs-freeze designs/<d>` for all three (each re-runs the full check first).

| Design | Fair | Seal (first 16) | Check report |
|---|---|---|---|
| fifo | 6/6 | `44e2726273a943b4` | `runs/fifo/1114-231530_bugcheck` |
| rr_arbiter | 6/6 | `5b78a08cb16f99ab` | `runs/rr_arbiter/1114-231626_bugcheck` |
| uart_tx | 7/7 | `b6d60c2591b5e143` | `runs/uart_tx/1114-231812_bugcheck` |

- The new RB_ARB_3 is caught by the testbench and 5 properties.
- Escapes are unchanged (RB_ARB_4 by properties, RB_UART_6 by the testbench), logged again for these runs.
- `verify_frozen`: no problems on all three.

**Files touched:**
- `designs/*/spec_notes.md`: uniform RESET_ONLY_DIFFERENCE rule; uart_tx also notes SAH_001_L25.
- `results/HISTORY.md`: realistic-bug fixes + no judge patch + RESET_ONLY_DIFFERENCE.
- `designs/*/bugs/bugs.json` (frozen).

**Next:** full suite, then commit. After that, P4b (c): choose and freeze the weakened judge per design (proposal for the reviewer first).

### 2026-11-14 23:42 IST: full suite 106 passed; committed the frozen bugs + RESET_ONLY_DIFFERENCE

**Command:** `python -m pytest -q`: 106 passed, 758 s.
**Commit (from git log):** `c22b59c P4b (b) frozen: 19 realistic bugs; duplicate check; RESET_ONLY_DIFFERENCE`.
**Next:** P4b (c), propose a frozen weakened judge per design for the reviewer.

### 2026-11-15 00:01 IST: P4b (c) ruling read; repair-plan tool built (uncommitted); eligibility run starting

**Read:** NEXT_STEPS 00:05.
- Weak judge = the existing ablation set, formal only, no testbench, named `weak_ablation` (fifo control_only, rr_arbiter safety_only, uart_tx no_data).
- Eligibility rule: run a case under a judge only if it fails that judge at the start.
- Freeze the judges and case lists before any API call.
- P5 shape: 19 bugs + 6 dev mutants per design, both judges, 2 models, 1 run x 3 attempts per case.

**Files touched:**
- `veriloop/repair_plan.py` (new):
  - `judges` and `judge_files` (props file, testbench flag, LF sha256 of every input, POSIX paths);
  - `cases` (frozen realistic bugs, verified against their seal, + `repair_cases(design, 6)` dev mutants, with measured size);
  - `build_plan` runs `collect_evidence` under each judge (no API), records fails_at_start, and writes a frozen `designs/<d>/repair_plan.json` (case lists per judge, blind lists, input hashes, bug seal, mutant held-out seal, plan seal). It refuses to overwrite an existing plan.
- `veriloop/__main__.py`: `repair-plan <design>`.

**Starting (background):** `python -m veriloop repair-plan designs/<d>` for all three. No `veriloop/` edits while it runs.

### 2026-11-15 00:31 IST: repair plans frozen for all three designs (eligibility table in ITERATIONS); plan test added

**Command:** `python -m veriloop repair-plan designs/<d>` x3 (no API).
**Outcome:**
- Full judge: 37/37 eligible.
- weak_ablation: 20 eligible (fifo 9, rr_arbiter 2, uart_tx 9); 17 weak-blind.
- Weak-blind by kind: realistic 11/19, mutants 6/18.
- Plan seals: fifo `e7de908023ba8904`, rr_arbiter `2730b6d6ebc67f73`, uart_tx `ec29c529c2245281`.
- Evidence: `runs/<d>/*_repairplan/eligibility.json`.

**Files touched:**
- `designs/*/repair_plan.json` (new, frozen).
- `tests/test_repair_plan.py` (new): each plan's input hashes, bug seal, mutant seal and plan seal still match; weak judge has no testbench; 3 passed.
- `docs/ITERATIONS.md`.

**Note for the reviewer:** the rr_arbiter weak judge sees only 2 cases (RB_ARB_5, LOR_001_L23), so its weak-judge result will have n = 2.
**Next:** commit; then build the P5 runner (plan-driven, checkpoint and resume per case) and give the owner the command and a time estimate.

### 2026-11-15 00:41 IST: read the 01:05 URGENT finding (truncated answer scored as a model failure); verified independently, nothing edited yet

**Read:** NEXT_STEPS 01:05, in two parts. (1) The urgent truncation finding and its six steps. (2) The 00:45 ruling: plans approved; the repair reply budget is one value for both models, TRUNCATED is infrastructure.
**Verified (read-only):** scanned `finish_reason` in `response_raw` of every successful reply in `results/*/cassettes`: **93 replies, exactly 1 not "stop"**: `uart_tx__groq_openai_gpt-oss-120b.jsonl` line 0, `sva_generate`, finish_reason `length`, 6000 of 6000 completion tokens, 3107 of them reasoning. This is the gpt-oss uart_tx s0 answer, the sample scored 6/25 = 24%. It matches the reviewer exactly.
**Plan:** (1) `llm.py` records finish_reason; TRUNCATED is typed infrastructure; (2) gen_sva/repair statuses; (3) rescore detects truncation from old cassettes; (4) budgets and provider check; (5) HISTORY; (6) check older one-off runs. Order: commit the approved plans first.
**Held:** no `veriloop/` edits while the background full suite (started after the plan freeze) is still running.

### 2026-11-15 00:43 IST: truncation finding: items 4 and 6 checked read-only (no code edits yet)

**Item 6 (older one-off runs):** no raw replies exist under `runs/` (0 cassettes), but all 91 gensva `gen_result.json` record completion tokens per call. Only two `sva_generate` answers reached the 6000 budget: `runs/uart_tx/1113-222120_gensva_gpt-oss-120b_s0` (the campaign's s0) and `1114-102916_gensva_gpt-oss-120b_s0` (its replay, the same answer). The early uart_tx one-offs behind HISTORY's "84% then 20%" used 4730 (v2, 84%) and 4539 / 4595 (v3, 20%) completion tokens, so they were **not** cut off. The 20% run was a real model misreading (`tx_start` as edge-triggered). Caveat: inferred from token counts, because `finish_reason` was not recorded then; a reply that stops below its budget did not hit the limit. The budget default is 6000 since the v1.10 baseline commit, and the early runs used > 4000 tokens, so it was at least 4730 then.
**Item 4 (provider check):** `python -m veriloop list-models --provider nvidia --filter gpt-oss` gives only `openai/gpt-oss-20b` (1 model); gpt-oss-120b is **not** on NVIDIA. gpt-oss-20b is a different model and cannot stand in for it. So by the reviewer's fallback: gpt-oss-120b stays on Groq, Gemma on NVIDIA, one shared reply budget, and every truncation is counted and reported. (NVIDIA key loaded into the process only; nothing printed or written.)
**Also relevant to the budget:** on Groq's free tier a request's prompt + reply budget must fit 8000 tokens. Measuring the real repair prompts comes after the code change.
**Held:** background full suite still running; no `veriloop/` edits yet. Next: commit the approved plans, then implement TRUNCATED (llm, gen_sva, repair, campaign, rescore) + tests.

### 2026-11-15 00:45 IST: full suite 109 passed; committed the frozen repair plans. STOPPED: usage limit reached

**Command:** `python -m pytest -q`: 109 passed, 834 s.
**Commit (from git log):** `e86156d P4b (c): frozen repair plans (full vs weak_ablation judges)`.
**NOT started (all of the 01:05 URGENT finding is still open):** `finish_reason` in llm.py/cassettes and typed TRUNCATED (gen_sva, repair, campaign RETRYABLE, report); rescore of the campaign with gpt-oss uart_tx s0 = TRUNCATED (expected route A 42/50 = 84
### 2026-11-15 00:45 IST: full suite 109 passed; committed the frozen repair plans (e86156d). STOPPED: usage limit reached

**Command:** `python -m pytest -q`: 109 passed, 834 s. **Commit (from git log):** `e86156d`.
**NOT started (the whole 01:05 URGENT finding is still open):**
- `finish_reason` in llm.py, Completion and cassettes; typed TRUNCATED (infrastructure) in gen_sva (status, in RETRYABLE), repair, campaign report; a test with a scripted truncated reply.
- Rescore of the campaign into a new folder with gpt-oss uart_tx s0 = TRUNCATED, excluded from pooling (expected route A 42/50 = 84 percent, n = 2; Gemma unchanged).
- Repair prompt sizes per design (first request and the retries, which grow with each earlier reply), then ONE reply budget for both models: min(8000 - largest prompt - 500, 8000); shorten evidence (not spec/RTL) if under ~3000.
- HISTORY entry: the finding, the corrected number, and the weak-blind wording (11/19 realistic vs 6/18 mutants, both Wilson CIs, not significant).
**Already checked read-only:** 1 of 93 recorded replies was truncated (gpt-oss uart_tx s0); older one-off runs were not (token counts); NVIDIA has no gpt-oss-120b (only 20b, not a substitute).
**Do not run P5 before the TRUNCATED work and the budget are done.**

Note: the entry just above the last one is cut off mid-sentence (a shell formatting error while writing it); the last entry is the complete version. Append-only, so both stay.

### 2026-11-15 09:15 IST: truncation fix (01:05 URGENT finding, items 1-2): typed TRUNCATED end to end (uncommitted)

**Context:** the owner said "continue" after the usage-limit pause; the suite from before had passed 109/109 and the plans were committed (e86156d).
**Files touched:**
- `veriloop/llm.py`:
  - `Completion.finish_reason`; every cassette entry now records `finish_reason`.
  - A reply with finish_reason `length` is recorded (ok, kept as evidence) and then raises `ProviderError("TRUNCATED", ...)`, naming the budget, completion tokens and hidden reasoning tokens. It is never retried.
  - `finish_reason_of(entry)` reads old cassettes via `response_raw`; `ReplayClient` raises TRUNCATED for a cut-off entry, so replays are faithful.
  - `ScriptedClient` can script a failure (an Exception instance in the answer list).
- `veriloop/gen_sva.py`:
  - A cut-off generation gives status `TRUNCATED`, not PROVIDER_ERROR.
  - A cut-off gate-fix answer also makes the sample TRUNCATED. Otherwise the properties it would have fixed would count as the model's dropped properties. A cut-off feedback answer is already `infra` via the existing ProviderError path.
- `veriloop/repair.py`: a cut-off repair reply gives final/attempt `TRUNCATED` (not solved, not a failure).
- `veriloop/campaign.py`:
  - `TRUNCATED` is in RETRYABLE, with a comment: a retry with the same budget would likely truncate again, so a re-run needs a new budget and is a new, labelled run.
  - The repair table gains a "Truncated (our reply budget)" column, excluded from the rates.
  - `scan_truncation` and `generation_truncated`.
  - `rescore` marks a sample whose first answer was cut off as TRUNCATED, records it in infra_errors, drops its old scores, and reports the cassette scan.
  - The report lists the truncated samples and the scan.
- `tests/test_truncation.py` (new), 8 tests:
  - A faked HTTP reply with finish_reason length raises TRUNCATED and the cassette keeps it.
  - A normal reply records "stop".
  - An old-format cassette entry still replays as TRUNCATED.
  - A truncated generation and a truncated fix are status TRUNCATED.
  - A truncated repair reply is graded TRUNCATED.
  - The scan and per-sample detection work on LF/CRLF text.
  - The report pools 2 samples (42/50 = 84 percent) and says what was excluded.

**Dead end:** the first run of that last test failed because the test matched a per-sample row instead of the pooled row; fixed the test, not the code.
**Commands:** `python -m pytest -q tests/test_truncation.py` then `... tests/test_truncation.py tests/test_llm_pipelines.py -k "truncat or provider or connection or replay"`: 14 passed.
**Next:** rescore (no API) of campaign 1113-204019 via `results\1114-084821_rescore` into a new folder.

### 2026-11-15 09:15 IST: rescore with truncation detection (no API): gpt-oss uart_tx s0 = TRUNCATED, excluded; route A 42/50 = 84 percent (n = 2)

**Command (API keys removed from the process):** `python -m veriloop rescore results\1114-084821_rescore`. Exit 0. Folder: `results/1115-091512_rescore/` (kill-rate numbers carried over; no kill matrix re-run needed because no sample's detectors changed).
**Outcome:**
- Cassette scan of campaign 1113-204019: 76 successful replies, 1 cut off (`uart_tx__groq_openai_gpt-oss-120b.jsonl` line 0). My 93 earlier counted the crashed first campaign 1113-180614 as well (17 replies, 0 cut off), so the totals agree: 93 replies, 1 cut off.
- gpt-oss uart_tx s0 is TRUNCATED (6000 of 6000 tokens, 3107 hidden reasoning), left out of pooling, added to infra_errors (the old checkpoint is kept as `.was_ok.json`).
- Route A: **gpt-oss uart_tx 42/50 = 84 percent [71-92 percent], n = 2 samples** (was 48/75 = 64 percent [53-74 percent] with s0). **Gemma uart_tx unchanged: 49/75 = 65 percent [54-75 percent].** rr_arbiter unchanged (58 percent both). No other reply was truncated.
- Route B is carried over from `1114-084821_rescore` with s0's route B dropped along with s0.
**Key scan of the folder:** 0 hits.
**Still to do:** repair prompt sizes + one shared reply budget; HISTORY and ITERATIONS entries; full suite; commits (code first, then this folder).

### 2026-11-15 09:42 IST: repair request sizes measured (no API): the ruled remedy does not close the gap; budget NOT set, needs a ruling

**Command (background, no API):** scratchpad `measure_repair.py`: builds the real repair messages for all plan cases under both judges (full 37, weak 20) with the real evidence text; 2.2 chars/token (densest of 25 recorded Groq calls: min 2.20, median 3.08).
**Result (largest request, tokens; reply budget that fits with a 500 margin):**
- fifo 2,742 / 4,215 / 5,688 for attempts 1/2/3; budgets 4,758 / 3,285 / 1,812.
- rr_arbiter 2,238 / 3,586 / 4,934; budgets 5,262 / 3,914 / 2,566.
- uart_tx 3,190 / 5,347 / 7,504; budgets 4,310 / 2,153 / **-4**.
- Evidence is 665-824 tokens: shortening it cannot help. The growth is the whole-module reply re-sent with every retry.
**Consequence:** under the loop as built, uart_tx cannot run 3 attempts on Groq's free tier at any budget, and 2 attempts leave 2,153. gpt-oss's 3-5k hidden reasoning would truncate often.
**For the reviewer/owner:** option A = standalone retries (spec + RTL + latest candidate + latest failure; every request about attempt-1 size, worst 3,190, budget 4,310 for both models). It changes what a retry shows the model, so it needs a ruling, a HISTORY entry and a version. Other options: 2 attempts (budget 2,153, likely many truncations), or a provider tier without the 8k cap. I did not build or choose any of them. No repair run has happened.
**HISTORY and ITERATIONS entries written** (docs only). **Next:** full suite, then commits (code, then rescore folder 1115-091512).

### 2026-11-15 09:55 IST: full suite 117 passed; committed the truncation fix and the rescore folder

**Command:** `python -m pytest -q`: 117 passed, 731 s.
**Commits (from git log):** `720a75b` truncation fix + tests + HISTORY/ITERATIONS/WORKLOG; `8cfd2e0` `results/1115-091512_rescore` (key scan 0 hits).
**Done from the 01:05 URGENT finding:** items 1, 2, 5, 6 and the provider check (4, first half). Item 3: s0 was not re-run.
**Open, needs a ruling before any P5 API call:** the shared repair reply budget (item 4, second half). The measurement shows retries grow with each earlier reply; uart_tx cannot run 3 attempts on Groq's 8k tier at any budget. Candidate: standalone retries (budget 4,310, both models). Not built, not chosen. See the 'repair request sizes' entry above and HISTORY 2026-11-15.
**Other open items:** none from the reviewer's earlier queues. P5 itself is blocked on the budget ruling and needs the owner's approval for API use (commands and time estimate to be given first).

### 2026-11-15 10:24 IST: owner said "read NEXT_STEPS.md, run api calls here, I'll approve it": 10:30 ruling read; r2 standalone retries built (uncommitted); API calibration + pilot next

**Read:** NEXT_STEPS 10:30. Decision: standalone retries + a short attempt history + a pilot (about 6-10 calls: gpt-oss on Groq, one case per design, uart_tx first, full judge); measure with real `usage.prompt_tokens`; budget = 8000 - largest measured prompt - 300; if more than 1 pilot reply truncates, gpt-oss with `reasoning_effort: low` for repair only, labelled; keep 3 attempts; pilot results never pooled. The reviewer also asks me to check that the weak-judge eligibility wording is in HISTORY: it is (with both Wilson CIs, 11/19 [36-77%] vs 6/18 [16-56%]).
**Files touched:**
- `veriloop/prompts.py`: `REPAIR_USER_RETRY`, `REPAIR_PROMPT_VERSION = "r2"` (SVA `PROMPT_VERSION` stays v4, because the SVA prompts did not change; a repair-specific version avoids a false "v5" on past SVA campaigns; reviewer asked for "bump PROMPT_VERSION", flagged).
- `veriloop/repair.py`: retries are standalone (system + one user message); `attempt_history`, `_retry_request`; `RepairResult` gets `repair_prompt_version`, `max_tokens`, `usage` (per call: tokens, reasoning, finish_reason).
- `veriloop/repair_plan.py`: `verify_plan`, `run_cases` (per-case checkpoints, resume, infra retried only with `--retry-infra`, refuses cases the judge does not fail at the start); `cases()` made idempotent.
- `veriloop/__main__.py`: `repair-run` (--pilot, --max-tokens required, same budget for every model).
- `tests/test_repair_retries.py` (new), 4 tests. `results/HISTORY.md`: r2 entry.
**Dead end:** the first run of the runner test failed: `cases()` created mutant folders without exist_ok, so a resume would have crashed. Fixed; the test passes.
**Commands:** `python -m pytest -q tests/test_repair_retries.py tests/test_repair_judges.py`: 7 passed, 1 failed (the bug above); re-run of the runner test: passed.
**Next:** real-token calibration (6 prompt-only API calls, max_tokens 1: initial and retry-form request for the largest case per design), then the pilot. Keys: GROQ_API_KEY loaded into the process from User scope, never printed.

### 2026-11-15 10:27 IST: real-token calibration done (6 prompt-only Groq calls, max_tokens 1): retry requests are 2.1-2.6k tokens; pilot budget 4800

**Command (API, owner-approved; GROQ_API_KEY loaded into the process from User scope, never printed):** scratchpad `calibrate_repair.py groq:openai/gpt-oss-120b`. Folder `results/1115-102503_pilot/` (calibration.json + cassette). Key scan: 0 hits. The calls are prompt-only (reply budget 1, so each ends TRUNCATED by design); they are not results.
**Real `usage.prompt_tokens` (initial / retry-form request) for the largest case per design:**
- uart_tx RB_UART_7: 1,861 / **2,649** (3.44 / 3.65 chars per token).
- rr_arbiter RB_ARB_5: 1,560 / 2,093 (3.04 / 3.12).
- fifo RB_FIFO_2: 1,809 / 2,396 (3.23 / 3.33).
The 2.2 chars/token estimate was far too pessimistic (it said 4,500 for the uart_tx retry), as the reviewer expected.
**Budget:** the ruled formula gives 8000 - 2649 - 300 = 5,051. A model's rewritten module may be longer than the buggy RTL I used as the candidate (+~250 tokens at +30 percent), so the pilot uses **4800** (about 500 margin). One budget for both models.
**Next (API):** pilot: gpt-oss-120b on Groq, full judge, RB_UART_7, RB_ARB_5, RB_FIFO_2, 3 attempts, max_tokens 4800, into the same pilot folder; record prompt/reasoning/completion tokens and finish_reason per call.

### 2026-11-15 10:28 IST: pilot attempt 1 failed before any API call (my command: bare design names); re-started

**Dead end:** `repair-run uart_tx ...` failed with FileNotFoundError (`veriloop\uart_tx\design.json`): the command takes the design folder (`designs/uart_tx`) like every other command. It failed in `load_design`, before a client was built, so **no API call was made** and nothing was written to the pilot folder besides the calibration.
**Re-started (background):** `python -m veriloop repair-run designs/<d> --model groq:openai/gpt-oss-120b --judge full --cases <case> --max-tokens 4800 --out results\1115-102503_pilot --pilot` for uart_tx RB_UART_7, rr_arbiter RB_ARB_5, fifo RB_FIFO_2.

### 2026-11-15 10:34 IST: PILOT 1 IS INVALID (my harness bug): relative output path made every simulation INCONCLUSIVE; fixed; pilot re-run into a new folder

**What the first pilot (`results/1115-102503_pilot`, 8 model calls to Groq) showed:**
- gpt-oss-120b, full judge, reply budget 4800: 9 successful repair replies in the cassettes, 1 cut off (uart_tx RB_UART_7 attempt 2: prompt 2195, 4213 reasoning of 4800 completion tokens, finish `length`). The other 8 stopped normally. Prompt sizes were flat across attempts (rr_arbiter 1050, 1513, 1578; fifo 1387, 1930, 1948), as r2 intends.
- **But every attempt's testbench verdict was INCONCLUSIVE** (sim.log: `sim.vvp: Unable to open input file`). I passed `--out results\1115-102503_pilot` (relative). The simulator runs from inside its own folder, so the compiled file was not found. Every VISIBLE_FAIL outcome in that folder is a harness artifact, and the initial evidence the model saw said "Testbench result: INCONCLUSIVE" instead of the real testbench errors. **Ignore the three case results in that folder** (they must never be pooled or quoted as results). Only calibration.json and the token/finish_reason data of the calls remain informative, and the prompts differ from the real ones. Folder left as written (rule 2); the re-run is a new folder.
**Why my tests missed it:** all scripted tests used absolute `tmp_path` folders.
**Fixes (uncommitted):**
- `judge.run_sim`, `formal.run_formal`, `equiv.check_equivalence`, `repair_case` and `run_cases` resolve their output folder to an absolute path.
- `repair_case` refuses a case, before any model call, if the testbench gives neither PASS nor FAIL on the ORIGINAL buggy design.
- A simulator-wrapper `INTERNAL_ERROR` on a candidate is outcome `TOOL_ERROR` (infrastructure, in INFRA_FINALS), not VISIBLE_FAIL.
- 3 new tests in `tests/test_repair_retries.py` (relative folder gives real PASS; the guard stops before any call; TOOL_ERROR). `python -m pytest -q tests/test_repair_retries.py`: 7 passed, 72 s.
**Open question for the reviewer:** other `INCONCLUSIVE` causes (forged nonce, too few checks) can be candidate-caused, so I left them as VISIBLE_FAIL.
**Next:** re-run the pilot (same 3 cases, same budget, same command with `--pilot` and a fresh folder).

### 2026-11-15 11:41 IST: pilot 2 (`results/pilot2_1115-103434`, fixed harness): uart_tx RB_UART_7 CORRECT on attempt 1; the other two cases hit a transient TLS error (infrastructure); retrying them

**Command (API, Groq, owner-approved):** `python -m veriloop repair-run designs/<d> --model groq:openai/gpt-oss-120b --judge full --cases <case> --max-tokens 4800 --out results\pilot2_1115-103434 --pilot` for uart_tx RB_UART_7, rr_arbiter RB_ARB_5, fifo RB_FIFO_2. Key scan of the folder: 0 hits.
**Outcome:**
- **uart_tx RB_UART_7: CORRECT on attempt 1.** One reply: prompt 1,861 tokens (equal to the calibration, so the testbench evidence is real now), completion 1,430 of which 751 hidden reasoning, finish `stop` (budget 4,800).
- **rr_arbiter RB_ARB_5 and fifo RB_FIFO_2: PROVIDER_ERROR on attempt 1, no reply at all.** Every one of the 6 tries per case (12 calls) failed with `[SSL: CERTIFICATE_VERIFY_FAILED] Hostname mismatch, certificate is not valid for 'api.groq.com'` (code NETWORK). The uart_tx call had succeeded minutes before.
**Diagnosis (read-only; no key or request sent):** a TLS handshake to api.groq.com now shows a valid certificate for api.groq.com (issuer Google Trust Services; NVIDIA also fine). So the failure is transient on this network (DNS suffix bits-pilani.ac.in; a campus proxy or captive portal presenting a wrong certificate for a while). It is infrastructure (rule 5): never a model result. **Certificate verification was NOT disabled and must not be.**
**Retrying (background):** the same two cases with `--retry-infra` into the same folder; the failed checkpoints are kept as `.failed1.json`; the finished uart_tx case is not re-run.

### 2026-11-15 11:43 IST: retry of the two TLS-failed pilot cases crashed on a runner bug (no API calls); fixed; re-running

**Dead end:** the retry crashed with `FileExistsError` on `.../work/RB_ARB_5` and `.../work/RB_FIFO_2`: `run_cases --retry-infra` archived the old checkpoint but not the old work folder, and `repair_case` refuses an existing folder. No model call was made, so nothing was spent or lost.
**Fix:** `veriloop/repair_plan.py` `run_cases` renames a stale work folder to `work/<case>.failedN` next to the archived checkpoint (`<case>.failedN.json`). New test (`tests/test_repair_retries.py`): a case that ended on a scripted network error is not re-run without `--retry-infra`, and is re-run with it, keeping both old artifacts. Runner tests: 3 passed, 75 s.
**Re-running (background, API):** `repair-run designs/<d> ... --cases <case> --max-tokens 4800 --out results\pilot2_1115-103434 --pilot --retry-infra` for rr_arbiter RB_ARB_5 and fifo RB_FIFO_2.

### 2026-11-15 11:45 IST: pilot 2 complete and clean; budget 4800 decided by the reviewer's rule; HISTORY/ITERATIONS written

**Re-run (API, Groq):** rr_arbiter RB_ARB_5 and fifo RB_FIFO_2 with `--retry-infra`: both **CORRECT on attempt 1**, testbench PASS, finish `stop`. Pilot 2 total: 3 cases, 3 successful replies, **0 cut off**; reasoning 490-751, completion 918-1,430 of 4,800; first-request prompts 1,861 / 1,560 / 1,809 = the calibration. 12 failed calls, all NETWORK (TLS hostname mismatch). Key scan of the folder: 0 hits. Old failed artifacts kept as `.failed1`.
**Decision:** reviewer's rule (0-1 truncations -> that budget for both models): **4,800**. Caveat written in HISTORY: the pilot solved everything on attempt 1, so retries and harder reasoning were not exercised.
**API usage so far today:** 6 calibration + 8 (invalid pilot 1) + 3 successful (pilot 2) + 12 failed TLS calls (no tokens spent).
**Next:** full suite, commit (code; docs; the two pilot folders, pilot 1 documented as invalid), then P5 commands and time estimate for the owner. No P5 call has been made.

### 2026-11-15 12:00 IST: full suite 125 passed; committed r2 + runner + path fixes (0520352) and the pilot data (a358215). P5 not started; commands and estimate below

**Command:** `python -m pytest -q`: 125 passed, 866 s. **Commits (from git log):** `0520352` code, tests, HISTORY/ITERATIONS/WORKLOG; `a358215` pilot data (cassettes, per-case result files, calibration only; the raw `work/` and `_cases/` folders, about 50 MB, stay untracked as for runs/). Key scans: 0 hits.
**P5 plan (not started; needs the owner's go-ahead):** both models, both judges, all eligible cases of the frozen plans, 3 attempts, reply budget 4,800 for both.
- Case-runs per model: full 37 (fifo 12, rr_arbiter 12, uart_tx 13) + weak_ablation 20 (fifo 9, rr_arbiter 2, uart_tx 9) = 57.
- **One `--out` folder per model** (checkpoints are keyed by design/judge/case, not by model, so a shared folder would make the second model skip every case).
- Estimate (a guess; the pilot solved everything on attempt 1, so retries are unmeasured): about 85-110 calls per model. gpt-oss on Groq about 2-3 h (the formal and equivalence checks dominate, plus Groq rate-limit waits). Gemma on NVIDIA minutes per call: about 6-9 h, so overnight.
- Do not run the test suite or other heavy jobs at the same time (CPU load once flipped a PDR timing verdict).
- Not done: .gitignore for `work/` and `_cases/` (they show as untracked).

### 2026-11-15 16:21 IST: owner said "Yes, start gpt-oss": P5 gpt-oss run on Groq STARTED

**Read first:** NEXT_STEPS (unchanged since 10:30).
**Command (API, background; GROQ_API_KEY loaded into the process from the User environment, never printed):** `foreach designs fifo, rr_arbiter, uart_tx; foreach judge full, weak_ablation: python -m veriloop repair-run designs/<d> --model groq:openai/gpt-oss-120b --judge <j> --max-tokens 4800 --out results\p5_groq` (57 case-runs: full 37, weak_ablation 20; 3 attempts; prompt r2; reply budget 4,800).
**Folder:** `results/p5_groq` (cassettes, one checkpoint per case). Resume by re-running the same command; infrastructure outcomes are re-run only with `--retry-infra`.
**Rules for this run:** no tests or heavy jobs at the same time; certificate checking stays on; truncated replies and provider errors are infrastructure.

### 2026-11-15 18:05 IST: P5 gpt-oss run finished (57/57 case-runs): fifo and rr_arbiter all CORRECT; uart_tx has 7 TRUNCATED + 3 rate-limit errors; retrying the 2 cases with no model reply

**Folder:** `results/p5_groq` (key scan: 0 hits). Command as logged at the start; exit 0; 61 successful replies, 37 failed calls (all RATE_LIMIT, 429).
**Outcomes (case-runs):**
- full (37): CORRECT 30, TRUNCATED 6, VISIBLE_FAIL 1.
- weak_ablation (20): CORRECT 16, TRUNCATED 1, PROVIDER_ERROR 3.
- fifo 21/21 and rr_arbiter 14/14 CORRECT (full 12 + 12, weak 9 + 2). **Every non-correct case-run is uart_tx** (22 case-runs: 11 CORRECT, 7 TRUNCATED, 3 PROVIDER_ERROR, 1 VISIBLE_FAIL).
- 45 of the 46 CORRECT cases needed 1 attempt; 1 needed 2.
- **PLAUSIBLE_INCORRECT: 0 of 46 visible passes under either judge** (weak: 0 of 16). RESET_ONLY_DIFFERENCE: 0.
- The one genuine model failure: uart_tx RB_UART_4 (realistic, multi-line, full judge): 3 attempts, all VISIBLE_FAIL, finish `stop`.
**Truncation:** 7 of 61 replies (11 percent) cut off, in 7 of 57 case-runs, all uart_tx: full CRP_006_L37, RB_UART_3, RB_UART_6, RB_UART_7, ROR_004_L54, SAH_002_L35; weak RB_UART_5. Each hit the budget on hidden reasoning (4,441-4,798 of 4,800 tokens); finished replies had median 684, max 3,737. So truncation hits the hardest cases (selection effect: excluding them as infrastructure flatters the CORRECT rate). Four of the seven (RB_UART_3, RB_UART_6, SAH_002_L35, and weak RB_UART_7's provider error) were cut off or failed on attempt 2 after a real VISIBLE_FAIL on attempt 1.
**Provider errors (3, weak_ablation uart_tx):** AOR_005_L70 and ROR_003_L52 (attempt 1, no reply), RB_UART_7 (attempt 2, after a real attempt-1 VISIBLE_FAIL). Cause: Groq 429 rate limit outlasting the client's 6 tries.
**Decision I made (flagged):** re-run only AOR_005_L70 and ROR_003_L52 with `--retry-infra` (no model answer existed, so this replaces nothing). NOT re-run: RB_UART_7 weak (a real attempt exists; a re-run would re-draw it) and the 7 TRUNCATED (same budget would likely truncate again; the Groq 8k cap leaves at most about 4.7k, so a bigger budget is impossible).
**For the reviewer:** your 10:30 fallback (more than 1 truncation -> `reasoning_effort: low`, repair only, labelled, re-pilot) now applies to the campaign, not just the pilot. Not built or run.
**Running (background):** `repair-run designs/uart_tx --judge weak_ablation --cases AOR_005_L70 ROR_003_L52 --max-tokens 4800 --out results\p5_groq --retry-infra`.

### 2026-11-15 18:18 IST: P5 gpt-oss complete (after the retry): report tool added; Groq DAILY token cap reached; HISTORY/ITERATIONS written; running the full suite

**Retry result:** uart_tx weak AOR_005_L70 now CORRECT (attempt 1); ROR_003_L52 hit 429 again. **Cause: Groq's daily token cap (TPD) for gpt-oss-120b: "Limit 200000, Used 198135"** (40 of the 45 rate-limit errors were TPD, 5 were TPM). No more Groq calls are possible until the quota resets, so ROR_003_L52 waits. Today's earlier calls (calibration, two pilots) also used quota.
**Final P5 gpt-oss tally (57 case-runs):** full CORRECT 30 / TRUNCATED 6 / VISIBLE_FAIL 1; weak CORRECT 17 / TRUNCATED 1 / PROVIDER_ERROR 2. Key scan of `results/p5_groq`: 0 hits.
**Files:** `veriloop/repair_plan.py` `repair_report` + CLI `repair-report <folder>` (n and Wilson CIs per judge/design/kind/size, infrastructure and truncation block, list of unsolved case-runs; infra never counted against the model); `tests/test_repair_retries.py` +1 test; HISTORY and ITERATIONS entries. The report is `results/p5_groq/report.md`.
**Open for the reviewer:** (1) low-reasoning-effort re-run for the 7 truncated case-runs (needs a ruling, a new labelled run, a re-pilot, and fresh Groq quota); (2) Gemma on NVIDIA (overnight, owner's go-ahead; its quota is separate); (3) ROR_003_L52 retry after the quota resets; (4) weak RB_UART_7: real attempt 1 failed, attempt 2 hit the rate limit: left as infrastructure, not re-drawn.
**Running (background):** full suite.

### 2026-11-15 18:35 IST: full suite 126 passed; committed the repair-report tool (df083f1) and the P5 gpt-oss data (6db8bc9)

**Command:** `python -m pytest -q`: 126 passed, 858 s. **Commits (from git log):** `df083f1` report tool, test, HISTORY/ITERATIONS/WORKLOG; `6db8bc9` `results/p5_groq` (cassettes, per-case result files, report.md; raw work folders untracked).
**Dead end (harmless):** a `du` over the raw work folders ran past the 120 s tool limit and was stopped.
**State:** nothing from the owner's queue is half-done. Waiting on: (1) reviewer ruling on the low-reasoning-effort re-run for the 7 truncated uart_tx case-runs (needs fresh Groq quota); (2) the owner's go-ahead for Gemma on NVIDIA (about 6-9 h); (3) the one pending retry after the Groq daily quota resets: uart_tx weak ROR_003_L52 (`repair-run designs/uart_tx --model groq:openai/gpt-oss-120b --judge weak_ablation --cases ROR_003_L52 --max-tokens 4800 --out results\p5_groq --retry-infra`).

### 2026-11-15 20:04 IST: owner said "Yes, start Gemma": P5 Gemma run on NVIDIA STARTED

**Read first:** NEXT_STEPS (unchanged since 10:30). Tree clean at `9cb5e1c`.
**Command (API, background; NVIDIA_API_KEY loaded into the process from the User environment, never printed):** `foreach designs fifo, rr_arbiter, uart_tx; foreach judge full, weak_ablation: python -m veriloop repair-run designs/<d> --model nvidia:google/gemma-4-31b-it --judge <j> --max-tokens 4800 --out results\p5_nvidia`.
**Same conditions as gpt-oss:** frozen plans (full 37 + weak 20 = 57 case-runs), 3 attempts, prompt r2, reply budget 4,800 for both models. Separate `--out` folder (checkpoints are not keyed by model).
**Expectations:** slow (NVIDIA queues minutes per call; client timeout 10 min, at most 2 timeouts per request); about 6-9 h. Provider errors and cut-off replies are infrastructure. No tests or other heavy jobs while it runs. Certificate checking stays on.

### 2026-11-15 20:20 IST: read the 20:15 rulings; bounds report + HISTORY findings + .gitignore done while Gemma runs; commit 1679a0d

**Read:** NEXT_STEPS 20:15 (rulings 1-6). Ruling 6: no code edits to the repair path while Gemma runs. I kept to that: the repair path (`repair.py`, `repair_plan.py`, the runner) is untouched; the Gemma process loaded its modules at the start. The only code changes are a NEW module `veriloop/repair_report.py` and the one-line CLI switch in `veriloop/__main__.py` (report only). The old `repair_plan.repair_report` is left in place until Gemma ends, then to be deleted (cleanup after the run).
**Done:**
1. **Bounds** (`veriloop/repair_report.py`, 4 tests): upper = solved/scored, lower = solved/(scored + TRUNCATED), provider/tool errors excluded from both; gpt-oss full 30/31 = 97 percent vs 30/37 = 81 percent, weak 17/17 vs 17/18 = 94 percent, as the reviewer computed. The text says the true rate lies between. Applies to Gemma's report too.
2. **No `reasoning_effort: low` re-run**; recorded as optional future work. HISTORY: RB_UART_7 (full): identical 1,861-token request, 751 reasoning tokens in pilot 2 (solved) vs 4,798 in P5 (cut off).
3. **HISTORY main finding:** 17 of 37 cases invisible to the weak judge; the zero read as "when the checks fail, the model fixes the real bug".
4. **RB_UART_4 / `$past` family note** in HISTORY (no causation claim).
5. **Housekeeping:** `.gitignore` now ignores `results/**/work/` and `results/**/_cases/` (they no longer show as untracked). **Fresh-clone check passed:** a clone of HEAD, with only committed files, runs `repair-report results/p5_groq` and gives a report.md identical to the committed one.
**Light tests only:** `pytest tests/test_repair_report.py tests/test_bugs.py tests/test_repair_plan.py`: 11 passed. **The full suite was not run** (the Gemma run is using the CPU; a heavy job once flipped a formal timing verdict). To do when Gemma ends: full suite, delete the old `repair_plan.repair_report`, Gemma report with bounds, combined table of both models.
**Regenerated by the tool:** `results/p5_groq/report.md` (same data, new rendering with bounds); not a hand edit.

### 2026-11-16 09:08 IST: Gemma P5 run finished (57/57 case-runs); first PLAUSIBLE_INCORRECT repairs found and hand-checked; 4 no-reply provider errors to re-run; building the network-wait guard

**Read:** NEXT_STEPS 21:45: campus Wi-Fi drops (captive portal) cause the CERTIFICATE_VERIFY_FAILED / hostname-mismatch errors; never disable certificate checking; build a network-wait guard in ChatClient only when no API run is in progress (none is now); in the morning list the PROVIDER_ERROR cases with no model reply and re-run only those; never re-run a case with any real reply.
**Gemma results (`results/p5_nvidia`, key scan 0 hits):** 62 successful replies, **0 cut off** (Gemma does not spend hidden reasoning tokens). full: CORRECT 35, VISIBLE_FAIL 1 (uart_tx RB_UART_7, 3 real attempts), PROVIDER_ERROR 1 (rr_arbiter CRP_005_L24, HTTP 504). weak_ablation: CORRECT 15, **PLAUSIBLE_INCORRECT 2**, PROVIDER_ERROR 3. Failed calls: 48 HTTP 504, 17 + 1 certificate errors (portal), 3 timeouts at 600 s, 2 connection resets.
**The 4 PROVIDER_ERROR case-runs all have 0 model replies (re-runnable under the rule):** full rr_arbiter CRP_005_L24; weak uart_tx AOR_005_L70, CRP_006_L37, ROR_004_L54.
**The two PLAUSIBLE_INCORRECT (weak judge, uart_tx): AOR_004_L62 and RB_UART_7.** Equivalence DIFFERENT in both, and still DIFFERENT with reset held inactive, so neither is a reset-only difference. Hand check (diff against the reference): in both, Gemma repaired the real bug (the reference line is restored: `+` for AOR_004_L62, the `busy` expression for RB_UART_7) and ALSO changed `tx <= shreg[0]` to `tx <= tx_data[0]` in the start-to-data transition: the first data bit reads the live `tx_data` instead of the byte latched at acceptance (violates R2). The weak judge (ablation `no_data`: no data-bit properties, formal only, no testbench) cannot see that. RB_UART_7's reply also left a rambling comment block in the code. Same family as RB_UART_4 (byte not latched) and the SVA `$past` mistake.
**Post-hoc check (not part of the campaign):** the full judge's testbench FAILS on both accepted candidates, so the full judge would have rejected them. (The formal-property half did not demonstrably run in that shell, so only the testbench result is quoted.)
**Next:** network guard in `ChatClient` + test; then re-run only the 4 no-reply cases; then the Gemma report with bounds and the combined table.

### 2026-11-16 09:10 IST: network-wait guard built and tested (uncommitted); re-running the 4 no-reply Gemma cases

**Files:**
- `veriloop/llm.py`: `ChatClient` gets `probe_interval_s` (60 s) and `outage_max_s` (8 h; 0 turns the guard off). On a NETWORK error (including certificate failures) it probes `<base_url>/models` WITHOUT the API key every 60 s until the provider answers over valid TLS (any HTTP answer, even 401, counts), then retries the SAME request. Outage time does not use up retries (at most 20 outages per request). Each outage is logged in the cassette (`outage`, start, end, duration_s, recovered). **Certificate checking is never disabled** (a test greps the module for CERT_NONE, _create_unverified_context and check_hostname).
- `veriloop/repair_report.py`: the report lists outages (count, total seconds, not recovered) and does not count them as failed calls.
- `tests/test_network_guard.py` (new, 4 tests: a local server drops the first 4 connections, then recovers: the same request is re-sent, probes carry no key, outage logged; permanent outage gives a typed NETWORK error and is logged as not recovered; guard off; no certificate bypass in the module); `tests/test_repair_report.py` +1; the two existing network-error tests now pass `outage_max_s=0` (they test the plain retry path, and one stubs sleep, which would make the guard spin).
- Tests: 4 + report tests passed; 2 skipped tests were unrelated ones that need the formal tools on this shell's PATH. The full suite is not run yet.
**Running next (API, NVIDIA, background):** the 4 case-runs that ended PROVIDER_ERROR with no model reply, with `--retry-infra`: full rr_arbiter CRP_005_L24; weak uart_tx AOR_005_L70, CRP_006_L37, ROR_004_L54 (`--out results\p5_nvidia`, same budget 4,800). Cases with any real reply are not re-run.

### 2026-11-16 09:53 IST: Gemma re-runs done: ALL 57 case-runs scored, 4 plausible-but-wrong (same mistake); guard worked in real use; HISTORY/ITERATIONS written; running the full suite (nothing else running)

**Re-run (API, NVIDIA):** CRP_005_L24 (full) CORRECT; uart_tx weak CRP_006_L37 CORRECT, **AOR_005_L70 and ROR_004_L54 PLAUSIBLE_INCORRECT**. Key scan of `results/p5_nvidia`: 0 hits. The guard waited out one network outage (2026-11-16 09:11:46 to 09:37:47, 1561 s) and the run continued.
**Final Gemma tally:** full 36 solved / 1 VISIBLE_FAIL; weak 16 solved / **4 PLAUSIBLE_INCORRECT**; 0 infra, 0 cut off. The 4 wrong fixes are identical in kind (diffs checked for all four): `shreg[0]` -> `tx_data[0]` with a comment about `shreg` updating "at the same edge".
**Comparison:** weak-judge wrong fixes among visible passes: Gemma 4/20 [8-42%] vs gpt-oss 0/17 [0-18%]; Fisher exact two-sided p = 0.109: suggestive, not significant; confounded by provider, tokenizer, hidden reasoning, and gpt-oss's 3 unscored weak uart_tx case-runs.
**Files:** `veriloop/repair_report.py` `combined_report` + CLI `repair-compare`; the old `repair_plan.repair_report` removed (the old test of it replaced by `tests/test_repair_report.py` tests); `results/p5_nvidia/report.md` and `results/p5_combined.md` generated by the tools; `results/HISTORY.md`, `docs/ITERATIONS.md`.
**Open:** the full suite (starting now); then commits; the gpt-oss ROR_003_L52 retry waits for the Groq daily quota; weak RB_UART_7 (gpt-oss) stays infrastructure (a real attempt exists).

### 2026-11-16 10:10 IST: full suite 135 passed; committed the network guard + combined report (54d36f3) and the Gemma P5 data (6bcd896)

**Command:** `python -m pytest -q`: 135 passed, 959 s (nothing else was running). **Commits (from git log):** `54d36f3` code, tests, HISTORY/ITERATIONS/WORKLOG; `6bcd896` `results/p5_nvidia` (cassettes, per-case result files incl. .failedN archives, report.md) and `results/p5_combined.md`. Raw work folders are ignored. Key scan: 0 hits.
**State:** P5 is complete for both models, except gpt-oss uart_tx weak `ROR_003_L52` (needs Groq's daily quota, then `repair-run designs/uart_tx --model groq:openai/gpt-oss-120b --judge weak_ablation --cases ROR_003_L52 --max-tokens 4800 --out results\p5_groq --retry-infra`) and gpt-oss weak `RB_UART_7` (real attempt-1 failure; not re-drawn).
**Queue after P5 (NEXT_STEPS "Queue"):** freeze v1: draft docs/RESUME.md numbers from committed results folders only, every number with n, CI and folder; the reviewer checks it. Then Phase 2 (P1 assumptions, P2 apb_timer ...). Not started.

### 2026-11-16 10:51 IST: owner said "Yes, draft it": docs/RESUME.md drafted from committed results only (docs only; for the reviewer's check)

**Read first:** NEXT_STEPS (the "Queue: freeze v1" item: numbers from committed results folders only, every number with n, CI and folder).
**Files:** `docs/RESUME.md` rewritten (the old placeholder template stays in git history). Sections: 1 environment and baseline (`results/1114-122014_baseline`), 2 judge soundness (gate sweep 24/660 -> 0; xsim 47/48 -> 48/48; 135 tests; faults found in my own tooling), 3 SVA route A (`results/1115-091512_rescore`; the truncation correction 64% -> 84%, n = 2), 4 repair (plans, weak-blind 17/37, both models, bounds, the Gemma wrong fixes and the comparison with Fisher p = 0.11), 5 judge gaps, 6 draft résumé lines, 7 reproduction, 8 what is NOT traceable or not claimed.
**Method:** numbers were read from the committed files (baseline results.json, rescore results.json, the plans, the p5 reports, p5_combined.md) and every interval was computed with the project's own `fmt_rate`; counts of reference assertions (8 + 14 + 13 = 35) and mutation families (8 in the manifests) were counted from the files.
**Self-correction while writing:** my first draft said every provider error was uart_tx; Gemma's first-pass one in rr_arbiter (`CRP_005_L24`, HTTP 504) was not (re-run, solved). Fixed before committing.
**Not traceable (section 8, for the reviewer):** (1) the xsim-check run folders are under `runs/` (untracked); only ITERATIONS records them; committing the three `xsim_check.json` would close it. (2) The old template's "all 35 reference properties proven for all time": 35 assertions verified, "proven" status not in a committed folder, so not claimed. (3) "9 operator families" (also in README): manifests show 8. (4) Provider confound; single runs; default reasoning effort for gpt-oss repair.
**Not done:** the reviewer's check; the README's "57 tests" and "9 families" lines were not touched; the two unresolved gpt-oss weak-judge uart_tx case-runs.

### 2026-11-16 11:44 IST: read the 11:20 review of RESUME.md (7 items); starting with the cheap checks, README, and the gpt-oss ROR_003_L52 retry

**Read:** NEXT_STEPS 11:20 (and the 09:50 ruling whose item 1 was not done). Items: (1) HISTORY correction entry; (2) gate-sweep wording; (3) post-hoc full-judge check on ALL 4 Gemma wrong fixes, testbench AND formal, committed as results/<time>_posthoc_full_judge; (4) section 6 line 5; (5) close the traceability gaps: xsim json, golden formal on the 35 reference assertions, README families; (6) ROR_003_L52 retry; (7) mark FROZEN v1.
**Measured (item 2):** the gate corpus now: accepted 640 (fifo 47, rr_arbiter 258, uart_tx 335), rejected 20 (all rr_arbiter, the sequence-mixing R6 ones), sum 660; the sweep test confirms 0 of the 640 fail to compile. The reviewer wrote 638; the measured figure is 640 and will be used.
**Item 5c verified:** `veriloop/mutate.py` defines 9 families (ROR, LOR, AOR, BOR, LND, CNI, CRP, SAH, SAC); the committed manifests contain 8 (no BOR mutant generated). README line changed to "9 operator families are implemented; 8 produce mutants in these three designs, none produced a BOR mutant".
**Order:** the Groq retry first (short API job), then the post-hoc and golden formal runs (heavy), then docs and commits.

### 2026-11-16 11:47 IST: ROR_003_L52 retry CORRECT; audit tools built; starting the post-hoc full-judge check (4 Gemma candidates) and golden formal (heavy, background)

**Item 6 done (API, Groq):** `repair-run designs/uart_tx --model groq:openai/gpt-oss-120b --judge weak_ablation --cases ROR_003_L52 --max-tokens 4800 --out results\p5_groq --retry-infra`: **CORRECT on attempt 1** (prompt 1,483, reasoning 1,609, completion 2,281, finish stop; the old failed result is kept as .failed2.json). gpt-oss weak judge is now 18 solved / 1 cut off / 1 provider error (RB_UART_7, excluded as ruled). The reports and the RESUME numbers need regenerating (pending).
**New code (no API):** `veriloop/audit.py`: `posthoc_full_judge` (testbench + EVERY reference property, formal, in kill mode; records `properties_checked`, `formal_error`, `formal_ran` so "no property failed" cannot mean "formal did not run"; keeps a copy of each judged candidate; writes `results/<time>_posthoc_full_judge/posthoc.{json,md}`) and `golden_reference` (the current judge's golden formal per design, per-property status, covers, near-limit count; writes `results/<time>_golden_reference/golden.{json,md}`). CLI `posthoc-judge <folder> --judge weak_ablation` and `golden-reference`. `tests/test_audit.py` (1 test: a known-wrong candidate is rejected and formal_ran is true; passed with the tools on PATH).
**Why the earlier post-hoc result was incomplete:** my 11-16 check printed "properties failed: []" from a shell where the formal tools were probably missing, which I flagged then; it could not distinguish "no property failed" from "formal did not run". The new tool does.
**Starting (background, sequential, heavy: no other jobs meanwhile):** `python -m veriloop posthoc-judge results/p5_nvidia --judge weak_ablation`, then `python -m veriloop golden-reference`.

### 2026-11-16 11:58 IST: audits finished: full judge rejects 4/4 Gemma wrong fixes; all 35 reference assertions PROVEN (unbounded); HISTORY correction and RESUME edits written; full suite running

**Post-hoc full-judge check (`posthoc-judge results/p5_nvidia --judge weak_ablation`, no API):** all 4 Gemma wrong fixes (AOR_004_L62, AOR_005_L70, RB_UART_7, ROR_004_L54): testbench FAIL **and** formal `a_data_bit0` fails; 13 assertions checked per candidate, formal ran (no property error). Full judge rejects 4/4. Folder `results/1116-114703_posthoc_full_judge` (posthoc.json/md, the 4 judged candidate files; the 45 MB `work/` part is ignored). Key scan 0 hits.
**Golden formal (`golden-reference`, no API):** fifo 8/8, rr_arbiter 14/14, uart_tx 13/13 PROVEN; 25 by k-induction and 10 by PDR; covers 11/11; 0 checks within 2x of their limit; slowest assertion 57 s; total 14 + 8 + 79 s. Folder `results/1116-115513_golden_reference`. Key scan 0 hits.
**Items of the 11:20 review:** (1) done: new HISTORY entry quoting the withdrawn sentences; (2) done: gate sweep stated exactly (640 accepted, 0 uncompilable, 20 rejected; the reviewer's 638 was a miscount, measured 640); (3) done; (4) done; (5a, 5b, 5c) done; (6) done (ROR_003_L52 CORRECT); (7) pending the commits.
**Also fixed on my own initiative:** RESUME's heading "The weak judge cannot see most of the bugs" (17/37 = 46% is not most) now reads "cannot see 17 of the 37 bugs".
**HISTORY entry also holds** the recurring-theme finding (09:50 ruling item 2, not done before): data captured at acceptance vs read live later, in the SVA `$past` mistake, gpt-oss RB_UART_4 and Gemma's four wrong fixes.
**Files:** `docs/RESUME.md`, `results/HISTORY.md`, `docs/ITERATIONS.md`, `README.md` (families line), `results/p5_groq` (report, new ROR_003_L52 result, .failed2 archive, cassette), `results/p5_combined.md`, `results/1116-114716_xsim_check`, the two audit folders.
**Running:** the full suite (135 + the new audit test). Then commits; then the FROZEN marker.

### 2026-11-16 12:14 IST: full suite 136 passed (906 s); committing the review fixes and the audit data
**Command:** `python -m pytest -q`: 136 passed, 0 failed (135 before + the audit test). RESUME's test count updated to 136 from this result.

### 2026-11-16 12:14 IST: review fixes committed (8e9c1ab, e350d71); docs/RESUME.md marked FROZEN v1 at commit e350d71

**Commits (from git log):** `8e9c1ab` code (audit.py, CLI, test), README, RESUME, HISTORY correction, ITERATIONS, WORKLOG; `e350d71` the data folders (posthoc full judge, golden reference, xsim_check, p5_groq update, p5_combined). Suite: 136 passed. Key scans: 0 hits.
**Item 7 (freeze):** `docs/RESUME.md` header now reads FROZEN v1, 2026-11-16, commit `e350d71`; any later change to a number needs a HISTORY entry first.
**State:** the reviewer's 11:20 list is complete (items 1-7). Open and not blocking: gpt-oss weak `RB_UART_7` (excluded as ruled); a low-effort gpt-oss re-run (optional future work, needs a ruling and quota); Phase 2 (APB timer) only if the owner asks.

### 2026-11-16 12:49 IST: owner: "read NEXT_STEPS.md; follow docs/V2_SPEC.md from step A": read both; starting A1-A4 (no API), then stopping at REVIEW GATE A

**Read:** NEXT_STEPS 12:45 ("owner's decision: v1 item A, then v2 = B, C, G, H, and test D"; V2_SPEC.md is reviewer-owned, never edited by me; stop at every review gate) and the whole of docs/V2_SPEC.md (work order: A -> gate A; B+C -> gate BC; G -> gate G; D, H; F -> gate F; E -> gate E). Tree clean at efad56c apart from the two new reviewer files.
**Scope of this turn:** step A only (A1 union.py, A2 formal sanity on rr_arbiter, A3 CLI + test, A4 HISTORY/ITERATIONS/RESUME section 9), then REVIEW GATE A. B onward is NOT started.
**Data checked first (read-only):** `results/1115-091512_rescore/results.json` sections point to different kill-matrix folders (rr_arbiter: runs/rr_arbiter/1113-221531_campaign; uart_tx: runs/uart_tx/1114-085212_rescore; both exist locally and are the ones the section's heldout numbers came from). The uart_tx matrix still holds the gpt-oss s0 (TRUNCATED) detector; it is excluded by gen.status, as the spec says.
**Choices made (V2_SPEC: "where a choice is not written, pick the simplest and log it"):** (1) besides single / all-pairs / all-samples, `both models` also reports the cross-model pairs (one sample from each model), labelled as an extra; (2) a sample detector with outcome INVALID counts as not killed and is counted and reported, and the spec's assertion (matrix killed/valid == results.json heldout) is enforced loudly, so an INVALID row stops the run instead of being absorbed; (3) A2 runs for rr_arbiter with gpt-oss (its samples differ most: 75/25/75), then Gemma if time allows.

### 2026-11-16 12:53 IST: V2_SPEC A1-A3 done, A2 passed; HISTORY and ITERATIONS written; running the full suite (RESUME section 9 follows the commit)

**A1 (union.py):** `union_report` reads the matrix each section names, keeps route A and status OK only, asserts matrix killed/valid == results.json heldout per sample (any mismatch stops the run), and reports single / all-pairs / all-samples (+ extra cross-model pairs) with Wilson CIs and the never-killed list. **A2 (real formal run):** gpt-oss 9/12 and Gemma 7/12 on the concatenated properties; killed sets EQUAL to the OR for both (so no interaction). **A3:** CLI `union-report`; `tests/test_union.py` (single, pairs, union, route-B ignored, TRUNCATED excluded and listed, matrix/results mismatch stops the run): 3 passed.
**Result:** union = best single sample everywhere; never-killed: uart_tx 4 (as the spec predicted), rr_arbiter 3 (all on RTL line 34, the priority pointer's reset value, R1). Folder `results/1116-125120_union`; key scan 0 hits.
**Dead end:** my first run overwrote the first model's concatenated .props with the second's (same file name) and printed "over 1 pairs"; fixed (per-design-and-model file names, singular/plural), the first folder (uncommitted, mine) deleted, re-run into 1116-125120_union with identical numbers.
**Choices made (logged per V2_SPEC):** (1) extra cross-model-pairs line; (2) an INVALID detector row counts as not killed and the matrix-vs-results.json assertion makes it stop loudly (none occurred: invalid_rows 0 everywhere); (3) A2 for both models on rr_arbiter, not one.
**Next:** full suite; commit (code, tests, union folder, HISTORY, ITERATIONS, WORKLOG); then RESUME.md section 9 citing that commit (HISTORY entry already exists); then REVIEW GATE A. B, C, G, D, H, F, E are NOT started.

### 2026-11-16 IST (time not read: the shell tools were unavailable): full suite for step A: 139 passed, 0 failed (899.6 s)

**Result:** `python -m pytest -q` (tools on PATH, nothing else running): **139 passed** (136 + the 3 union tests), 0 failed. Read from the task output file.
**Interruption (logged as a dead end):** right after this, both the Bash and PowerShell tools returned "auto mode classifier gave no verdict (error)" (a transient failure of the safety check, not a refusal). Read-only file tools still worked, so this entry was written with the editor. The commit and RESUME section 9 follow once a shell works; nothing was committed or run in the meantime.

### 2026-11-16 13:26 IST: step A committed (45b97d9); RESUME.md section 9 appended; REVIEW GATE A reached

**Interruption resolved:** the shell tools came back after the owner said "Continue now"; the working tree was exactly as left (nothing lost), `git status` showed only the step-A files.
**Commit (from git log):** `45b97d9` (union.py, CLI, tests, `results/1116-125120_union`, HISTORY, ITERATIONS, WORKLOG). Suite: 139 passed. Key scan of the folder: 0 hits. NEXT_STEPS.md and V2_SPEC.md stay untracked (reviewer-owned).
**A4:** HISTORY entry (before the RESUME change, as the freeze rule requires) and ITERATIONS entry committed in 45b97d9; `docs/RESUME.md` section "9. Added after the freeze (2026-11-16)" appended with the union numbers, n, Wilson CIs, the share-the-mutants caveat, the folder and commit `45b97d9`. Nothing above section 9 was changed.
**REVIEW GATE A. For the reviewer:** (1) union = best single sample in every cell (rr_arbiter gpt-oss 9/12, Gemma 7/12, both 9/12; uart_tx 21/25 for both); (2) never killed: uart_tx 4 as predicted, rr_arbiter 3 (all RTL line 34, the priority pointer's reset value, R1); (3) A2: the real formal kill matrix on the concatenated properties is set-equal to the OR for both models; (4) choices made: extra cross-model-pairs line; INVALID counts as not killed but the matrix-vs-results.json assertion stops the run (none occurred); A2 for both models. B, C, G, D, H, F, E are NOT started: waiting for the reviewer.

### 2026-11-16 13:46 IST: owner: "gate A approved, continue with B and C": read the gate-A review; follow-ups done; starting B1-B7 and C1-C9

**Read:** NEXT_STEPS 13:45 (gate A approved; the reviewer recomputed the union independently and it matches).
**Follow-ups:** (1) RESUME.md line endings: `git status` is clean for it and my two commits changed only 27 and 4 lines (`git show --numstat`), so there is no whole-file line-ending change to restore and no .gitattributes change is needed (core.autocrlf=true only makes git print warnings). (2) The reviewer's interpretation is appended to HISTORY as a dated addendum (HISTORY entries are not edited). (3) **Carry to E5 (report items to add):** for the 3 arbiter line-34 mutants (`AOR_004_L34`, `CRP_008_L34`, `CRP_009_L34`) as for the 4 uart_tx ones, which arms kill them and with which property type (range / helper / plain).
**Scope now:** V2_SPEC B1-B7 (ranged delays in consequents) and C1-C9 (helper registers), then the full suite, gate corpus, differential test and xsim-check on all three designs (counts logged), then REVIEW GATE BC. G, D, H, F, E are not started.

### 2026-11-16 15:00 IST: B1-B7 and C1-C9 done (grammar v5); full suite, corpus, differential and xsim-check run; REVIEW GATE BC

**Files:** see ITERATIONS (sva_subset, refsem, prompts, gen_sva, formal, judge, repair, union, xsim_check, __main__, 3 probe files, 2 test files, HISTORY).
**Commands:** `python -m pytest -q` (190 passed, 16 min); `python -m veriloop xsim-check designs/<d> --mutants 15` x3 (16/16 identical each); corpus test printed 47+258+335 = 640 accepted, 20 rejected.
**Spec discrepancy:** B7 says 638 properties v4 accepts; I measure 640 accepted (20 rejected of 660). All 640 pass under v5 with identical monitors.
**Choices made:** helper reg named exactly NAME (not `vl_aux_NAME`); consumers read files with grammar v5; route B refused under v5; `PROMPT_VERSION` left "v4" (SUBSET_RULES_V5 added, bumped at E1); probes in `designs/<d>/props/probe_v5.props`, appended to the properties in xsim-check; `Helper` has `msb` tokens + `width` set at validation; `parse_items` returns (helpers, props) (spec wrote the reverse order).
**Dead ends:** bash heredoc patches mangled backslashes twice (one left a syntax error in repair.py, caught by the suite's collection error and fixed); a test-expectation fix for 4 of my own new tests.
**Uncertain:** campaign.py was not touched (it still calls generate_sva with the v4 default); grammar choice per arm comes with step E.

### 2026-11-16 14:52 IST (clock read): owner: "gate BC approved, continue with G": spec v2 examples built and checked; REVIEW GATE G

**Read:** NEXT_STEPS 14:50 (gate BC approved; 640 is right; add width sentence to SUBSET_RULES_V5; read WORKLOG times from the clock). Done: width sentence added; the earlier BC entry says 15:00 but the clock was ~14:20 (reviewer is right; not editing the old entry, append only).
**Files:** `veriloop/spec_examples.py` (new), `veriloop/gen_sva.py` (spec_file, spec_version), `veriloop/campaign.py`, `veriloop/__main__.py` (`--spec`, `spec-examples`), `veriloop/prompts.py`, `designs/rr_arbiter/spec_v2.md`, `designs/uart_tx/spec_v2.md`, `tests/test_spec_examples.py`, HISTORY, ITERATIONS.
**Commands:** `python -m veriloop spec-examples designs/rr_arbiter` (4/4 PASS), `designs/uart_tx` (3/3 PASS); subset pytest 80 passed.
**Choices made:** examples contain reset-level `rst_n` column and every port of the design; the uart E1/E2/E3 list first and last edge of each bit with `...` between; rr_arbiter E4 shows requester 0 granted at edge 3 and again at edge 7 (N = 4 edges later) to demonstrate the worst case; `spec_version` is "v1"/"v2" by file name; `--spec` applies to every design in a campaign.
**Uncertain / not done:** the full suite was not re-run after G (only the affected subset); nothing committed yet at this entry; D, H, F, E not started.

### 2026-11-16 15:22 IST (clock read): owner: "gate G approved": step D built, full suite run, H1 model list; stopping before H2 (needs owner OK)

**Read:** NEXT_STEPS 15:05 (gate G approved; continue with D, then H1, then F; add pre-registration notes to HISTORY; run the FULL suite before E).
**Done:** (1) HISTORY addendum to the G entry (pre-registration of the example list, arbiter E3 and RB_ARB_4). (2) Step D: `generate_sva(mode="whole"|"per_requirement")`, `split_requirements`, `--mode` on gen-sva and campaign, `mode` recorded and checked on `--resume`; `tests/test_per_requirement.py` (5 tests). Dead end: my patch script leaked a variable (`NL`) and a regex `\b` became a backspace character; caught by the new tests and fixed with Edit. (3) FULL suite: `python -m pytest -q` = **203 passed** in 17 min (190 before + 8 spec-example + 5 per-requirement). (4) H1: `python -m veriloop list-models --provider nvidia` (no tokens).
**Files:** veriloop/gen_sva.py, campaign.py, __main__.py, tests/test_per_requirement.py, results/HISTORY.md, docs/ITERATIONS.md.
**H1 full NVIDIA list (33 models):**
    bigcode/starcoder2-15b
    deepseek-ai/deepseek-v4.1-flash
    google/gemma-3-12b-it
    google/gemma-3-4b-it
    google/gemma-4-31b-it
    meta/muse-glimmer-30b
    minimaxai/minimax-m3.1-flash
    mistralai/mistral-large-4-1t-a52b
    nvidia/ai-synthetic-video-detector
    nvidia/cosmos-reason2-8b
    nvidia/embed-qa-4
    nvidia/ising-calibration-1.5-31b
    nvidia/llama-3.1-nemoguard-8b-topic-control
    nvidia/llama-3.1-nemotron-safety-guard-8b-v3
    nvidia/llama-3.2-nemoretriever-1b-vlm-embed-v1
    nvidia/llama-3.2-nv-embedqa-1b-v1
    nvidia/nemotron-3-embed-1b
    nvidia/nemotron-3-nano-omni-30b-a3b-reasoning
    nvidia/nemotron-3-ultra-550b-a55b
    nvidia/nemotron-3.5-bolt-e4b
    nvidia/nemotron-3.5-content-safety
    nvidia/nemotron-3.5-embed-1b
    nvidia/nemotron-3.5-embed-8b
    nvidia/nemotron-3.5-lightning-30b-a3b
    nvidia/nemotron-3.5-super-vl-120b-a12b
    nvidia/nv-embedqa-mistral-7b-v2
    nvidia/nvclip
    nvidia/riva-translate-4b-instruct-v2
    openai/gpt-oss-20b
    poolside/laguna-xs-2.1
    snowflake/arctic-embed-l
    stepfun-ai/step-5-preview
    z-ai/glm-5.3-flash
    (33 models)
**H1 shortlist proposal (at most 3, largest general/code models; for the owner and reviewer to pick):** (a) `mistralai/mistral-large-4-1t-a52b` (1T total, 52B active; general, strong at code); (b) `nvidia/nemotron-3-ultra-550b-a55b` (550B; note the earlier `nemotron-3 super` returned 404 on this account, so the smoke test may fail); (c) `deepseek-ai/deepseek-v4.1-flash` (code-strong; "flash" may be a smaller variant). Others seen: `z-ai/glm-5.3-flash`, `minimaxai/minimax-m3.1-flash`, `stepfun-ai/step-5-preview`. Reasoning models may spend many tokens thinking and truncate at max_tokens 6000; the smoke test (H2) shows it.
**Not done:** H2 smoke tests (1 call each) need the owner's OK; F not started (spec says D, H1, then F; I stopped here to let the owner pick, F can start next). Commit: see below.

### 2026-11-16 15:57 IST (clock read): owner: "Run all 3": H2 smoke tests, 1 call each, fifo, max_tokens 6000

**Commands:** `python -m veriloop gen-sva designs/fifo --model nvidia:<id> --samples 1` for the three shortlisted models, started 15:25 IST in parallel.
**Results (none kept under the H2 rule):**
- `mistralai/mistral-large-4-1t-a52b`: TRUNCATED; 6000 completion tokens, 5999 hidden reasoning, nothing written. Folder `runs/fifo/1116-152520_gensva_mistral-large-4-1t-a52b_s0`.
- `nvidia/nemotron-3-ultra-550b-a55b`: TRUNCATED; 6000 completion tokens, 5324 hidden reasoning. Folder `runs/fifo/1116-152520_gensva_nemotron-3-ultra-550b-a55b_s0`.
- `deepseek-ai/deepseek-v4.1-flash`: PROVIDER_ERROR (HTTP 500, backend_status 500) after about 40 minutes of retries; no model reply was received (infrastructure, not a model result). Folder `runs/fifo/1116-152521_gensva_deepseek-v4.1-flash_s0`.
**Interpretation:** the two big models are reasoning models that spend the whole 6000-token budget thinking; raising the budget for one model would break the same-budget rule (H3) and Groq/NVIDIA limits, so they are not usable as is. DeepSeek is untested, not failed: a retry later is allowed (no model answer was received).
**Not done / for the owner and reviewer:** choose between retrying deepseek, trying another candidate (`z-ai/glm-5.3-flash`, `minimaxai/minimax-m3.1-flash`, `stepfun-ai/step-5-preview`, `openai/gpt-oss-20b` is a smaller sibling of gpt-oss), or dropping H. Nothing committed for this step except this log.

### 2026-11-16 16:53 IST (clock read): owner: "read NEXT_STEPS.md; I approve the 2 smoke-test calls" and "meanwhile start F": H re-test launched, F1-F4 + F7 built, request rendered for REVIEW GATE F

**Read:** NEXT_STEPS 16:40 ruling (third model gets a larger labelled reply budget; smoke test again with max_tokens 20000 and timeout 1800 s for mistral-large-4-1t and nemotron-3-ultra-550b; keep the model whose reply finishes and passes the gate; record reasoning/completion tokens and latency; do NOT retry deepseek; start F meanwhile).
**H smoke tests (owner approved 2 calls):** added `--max-tokens` and `--timeout` to `gen-sva` and `campaign` (recorded in every GenResult / campaign report as `max_tokens`; resume refuses a different value; follow-up requests use the same budget when it is above 6000). Commands (fifo, 1 sample each, started 16:35 IST): `python -m veriloop gen-sva designs/fifo --model nvidia:<id> --samples 1 --max-tokens 20000 --timeout 1800`.
- `nvidia/nemotron-3-ultra-550b-a55b`: status OK, finish stop: prompt 1498 tokens, completion 3752 (reasoning 1755), latency 59.3 s; 27 properties proposed, 0 gate rejections, 11 kept, 9 failed golden, 0 vacuous. Folder `runs/fifo/1116-163540_gensva_nemotron-3-ultra-550b-a55b_s0`. (At 6000 the same model had been cut off with 5324 reasoning tokens: reasoning length varies a lot between calls.)
- `mistralai/mistral-large-4-1t-a52b`: still waiting for a reply at 16:53 IST (queue; 1800 s timeout).
- **Dead end / deviation to flag:** I had already started a retry of `deepseek-ai/deepseek-v4.1-flash` (the owner said "Retry DeepSeek" before the reviewer's ruling said not to). It is still running with no reply (the earlier attempt ended in HTTP 500). Its result will be logged but is not part of the selection unless the reviewer says so.
**F (route C), built without any API call:** `veriloop/distinguish.py` (F1), `SVA_MUTANT` (F3), `refine_route_c` (F4) and tests in `tests/test_distinguish.py` (F7). **Miter mapping (asked for in F1):** vl_formal_top has the free inputs under their names and, per output X, wires r_X (reference) and c_X (candidate). **Finding:** in the formal waveform the registered outputs of a row are one clock behind the same row's inputs compared with a simulation sampled at the rising edge; so only the INPUT sequence is read from the trace and both designs are re-simulated (Icarus) for the table (details in HISTORY). Dead ends: a first version took outputs from the VCD and its "correct" columns disagreed with an independent simulation (caught by my cross-check); one test run failed 3 tests because my `--timeout` plumbing changed the `_client` call that tests monkeypatch (fixed: pass the argument only when set).
**Tests:** `tests/test_distinguish.py` 4 passed; the affected subset (distinguish, per_requirement, campaign_offline, llm_pipelines, truncation, v5_grammar, spec_examples) passes after the fix (llm_pipelines + campaign_offline 23 passed). Full suite not re-run for F.
**REVIEW GATE F material (no API call):** one real route-C request, committed at `results/1116-1646_routec_render/request_1_gemma_uart_tx_s0.txt` (8,128 characters): Gemma's v1 uart_tx sample 0 (route-A kept set, 5 of the 19 dev mutants killed), 3 tables (dev mutants AOR_004_L62, AOR_005_L70, CNI_004_L52; ids are NOT in the request), 5 requests in round 1 for the survivors; SAH_001_L25 has no table (differs only through an unreset register). The request shows the properties' file header comment "Generated by nvidia:google/gemma-4-31b-it ..." because route A's props file has it; harmless, but the reviewer may want it stripped for the real run.
**Not done:** F5 scoring and F6 runs belong to E; nothing run against a model for F. Commit: see git log.

### 2026-11-16 17:03 IST (clock read): DeepSeek retry ended: PROVIDER_ERROR (HTTP 504)

`deepseek-ai/deepseek-v4.1-flash` retry (owner's request, before the reviewer's "don't retry deepseek" ruling): PROVIDER_ERROR, HTTP 504 after retries; no model reply (infrastructure, not a model result). Folder `runs/fifo/1116-163101_gensva_deepseek-v4.1-flash_s0`. Two infrastructure failures (500, 504) in a row; per the ruling no further retries. Mistral Large 20000-token call still pending at this time.

### 2026-11-16 18:13 IST (clock read): owner: "Gemma is dropped from v2": gate-F fixes done, request re-rendered, full suite run, HISTORY entry

**Read:** NEXT_STEPS 17:50 (Gemma dropped from v2, overrides V2_SPEC; v2 models = gpt-oss on Groq at 6,000 and the third NVIDIA model at 20,000; third model needs its own E0 run; route C runs on gpt-oss E0 samples only; choose Mistral Large only if its pending call finishes OK with fewer tokens, else Nemotron; log the choice) and 17:30 (gate F approved with 3 fixes).
**Done:** (1) HISTORY entry "Gemma is dropped from v2". (2) The 3 gate-F fixes in `veriloop/distinguish.py` (`distinguishing_result` returns (table, reason); no truncation, compression of runs of 3+ identical edges, SV literals) and `refine_route_c` (strips the "Generated by" header; `no_table` is now a dict mutant -> reason); tests: new `test_a_long_uart_trace_keeps_the_start_and_is_compressed` (45 edges: edge 0 and 2 kept, compressed, 40-row limit, too long -> None with reason) plus the SV-literal check; `tests/test_distinguish.py` 5 passed. (3) Re-rendered the same request (Gemma uart_tx s0, no API): `results/1116-1820_routec_render_v2/request_1_gemma_uart_tx_s0.txt`; Table 2 now starts at edge 0, shows the acceptance at edge 2 and the first difference at 41 in 17 rows; SAH_001_L25 still has no table (reason logged). (4) FULL suite: `python -m pytest -q` = **209 passed** in 21m43s (203 before + 6).
**Dead end:** my first patch script mangled a newline again (SyntaxError caught at import); fixed with Edit.
**Third-model choice (pending):** Mistral Large's 20,000-token call has been running since 16:35 IST with no reply (client timeout 1800 s, two attempts); Nemotron 3 Ultra finished OK (3,752 completion tokens, 59 s). Per the ruling Nemotron is chosen unless Mistral finishes OK with fewer tokens; if Mistral's call ends with an error I will log it. **Provisional choice: `nvidia/nemotron-3-ultra-550b-a55b`, reply budget 20,000 for all its arms.** Only one sample was drawn, so the token comparison is a single observation (Nemotron's earlier 6,000-token call was cut off, so its token use varies between calls).
**Not done:** nothing for E yet; E's gate (commands and time estimate) comes next per the reviewer.

### 2026-11-16 20:14 IST (clock read): owner: "go to E1-E2": E1 built, E2 estimate and commands written for REVIEW GATE E (no v2 API call)

**Read:** NEXT_STEPS 19:30 (gate-F fixes approved; third model fixed = Nemotron 3 Ultra at 20,000; Mistral's silence logged as infrastructure; produce E1 and the E2 commands/estimate; order Nemotron E0, E1 both, E2, E3, route C).
**Mistral Large 4 (20,000-token call, started 16:35):** ended after ~3 h with `NETWORK: RemoteDisconnected`, no reply (infrastructure); folder `runs/fifo/1116-163540_gensva_mistral-large-4-1t-a52b_s0`. Third-model choice recorded in HISTORY with the smoke-test numbers.
**E1 built:** `PROMPT_VERSIONS` (v4 arms keep prompt v4; grammar v5 = prompt v5), `grammar`/`prompt_version` in every GenResult, `campaign --arm --grammar`, header and `results.json` record arm/grammar/prompt/spec/mode/max_tokens/timeout, `--resume` refuses changed settings, route B refused under v5, **E4** (dev-split kill matrix of every sample's kept properties, stored as `dev` next to `heldout`). Files: veriloop/prompts.py, gen_sva.py, campaign.py, __main__.py, tests/test_llm_pipelines.py (+1 test), tests/test_campaign_offline.py (one assertion updated: a design is now rescored with 2 matrices, held-out + dev), HISTORY, ITERATIONS.
**E2 written:** `docs/E_GATE.md`: commands per arm, requests/tokens/time per arm and model, Groq day plan, arm order. **Finding to decide before running: with the v5 rules and the spec_v2 examples the gpt-oss prompt is ~2,350-2,600 tokens (E2) and ~2,450-2,720 (E3); with a 6,000 reply budget that exceeds Groq's 8,000-token request cap (413).** E1 fits (7.6-7.7k). Options (a) reduced labelled budget about 5,000-5,400 for gpt-oss E2/E3, (b) Groq paid tier, (c) Nemotron only for E2/E3; recommendation (a). Also: E3 for gpt-oss (~170k tokens) fills one Groq day (200k cap).
**Tests:** full suite = 209 passed + 1 failed (the retry-failed campaign test, which counted kill-matrix runs; fixed by expecting 2: held-out and dev); that test file re-run: 2 passed; the added campaign-arm test passed earlier. Full suite not re-run after the one-line fix.
**Not done / waiting:** nothing run against a model; the route-C driver (F5/F6) is not built (needs the reviewer's gate E approval first); E5 report not built.

### 2026-11-16 21:28 IST (clock read): owner: "Cerebras is set up and the key is in CEREBRAS_API_KEY": Cerebras preset, pacing, spend guard built; key checked with a no-token call; smoke test waits for the owner's OK

**Read:** NEXT_STEPS 21:25 (FINAL: Cerebras plan ACTIVE, "fit into Groq" plan CANCELLED; gpt-oss ladder E0b (v4, spec v1, whole, `--feedback 3`) -> E1 -> E2 -> E3 on Cerebras at 6,000; route C on the E0b samples; smoke test = 2 calls with the owner's OK; log rate-limit headers/429s; pace requests; spend guard with a $4 stop; never print/log/commit the key).
**Built:** `cerebras` preset (`CEREBRAS_API_KEY`, `gpt-oss-120b`); pacing 13 s between requests (5/min documented, 1 s margin) shared by every client in the process; `rate_headers` recorded per reply in the cassette; `veriloop/spend.py` (ledger `ledger/spend_cerebras.jsonl`, price $0.35/$0.75 per M tokens, cap $4, typed `SPEND_CAP` before sending, `spend_usd` in every results.json); `gen-sva --grammar`; HISTORY entry (why the provider changed; v2 gpt-oss conclusions are Cerebras-only); ITERATIONS entry; `tests/test_spend_and_pacing.py` (6). Fix after a test run: two older fake-HTTP tests have no `.headers` (made the header read tolerant).
**Key check (no tokens):** the user-level `CEREBRAS_API_KEY` is set but this app's processes do not inherit it (set after the app started); loaded into the process from PowerShell for Cerebras commands, never printed. `list-models --provider cerebras` -> gpt-oss-120b, qwen-3.8-27b (key valid, model available).
**Tests:** tests/test_spend_and_pacing, test_network_guard, test_truncation, test_replay_and_timing: 23 passed, 1 skipped. Full suite not re-run yet (the reviewer asked for one full run before the first arm; it will be run before E0b).
**Not done:** the 2 smoke-test calls (1: `gen-sva designs/fifo --model cerebras:gpt-oss-120b --samples 1`; 2: the longest v2 prompt, uart_tx whole mode with spec_v2 and grammar v5, about 2,600 prompt tokens, to prove no size error; est. cost under $0.02 in total) need the owner's explicit OK; nothing sent to Cerebras yet. Campaign commands for E0b..E3 on Cerebras are not yet written into docs/E_GATE.md.

### 2026-11-16 21:43 IST (clock read): owner: "Run both": Cerebras smoke tests done (2 runs, 5 requests, $0.0111)

**Commands (PowerShell, key loaded from the user-level variable into the process, never echoed):** `python -m veriloop gen-sva designs/fifo --model cerebras:gpt-oss-120b --samples 1`; `python -m veriloop gen-sva designs/uart_tx --model cerebras:gpt-oss-120b --samples 1 --grammar v5 --spec spec_v2.md --mode whole`.
**Results:** both OK, finish stop, no 429 and no retries, no size error. fifo (v4, spec v1): prompt 1,503, completion 4,576 (3,825 reasoning) + one fix round; 18 proposed, 4 kept, 5 failed golden. uart_tx (v5, spec v2, E2 style): **prompt 3,272 tokens** (estimate was 2,604), completion 4,522 (3,275 reasoning) + 2 fix rounds; 27 proposed, 16 kept, 3 failed golden, 1 gate-dropped. Folders: runs/fifo/1116-213626_gensva_gpt-oss-120b_s0, runs/uart_tx/1116-213706_gensva_gpt-oss-120b_s0. Spend ledger total $0.0111 (ledger/spend_cerebras.jsonl).
**Rate limits:** no 429 seen. Rate-limit headers were NOT captured: gen-sva has no cassette and GET /models sends no x-ratelimit headers; the campaign cassettes will record them on the first run (pacing stays 13 s).
**Finding:** the real E2 prompt is 26 % larger than my character-based estimate; the Groq route would have failed by about 1,300 tokens. Logged in HISTORY and docs/E_GATE.md (addendum with the Cerebras cost estimate, about $0.05 per whole-mode arm, $0.25 for E3, whole gpt-oss plan well under $1.5, and the PowerShell commands for E0b-E3).
**Not done:** no campaign run yet (each arm needs the owner's go; the reviewer wants one full-suite run before the first arm, and a short look after each arm); route-C driver not built.

### 2026-11-16 21:43 IST (clock read): housekeeping after the smoke tests
A first commit of the smoke-test entries also staged the two reviewer-owned files (`docs/NEXT_STEPS.md`, `docs/V2_SPEC.md`) by mistake (`git add -A docs`); I undid it before anything else (`git reset --soft`, unstaged both) and recommitted without them; they are untracked again, unchanged. The spend ledger `ledger/spend_cerebras.jsonl` (tokens and dollars only, no key) is now committed so every dollar is traceable.

### 2026-11-16 22:26 IST (clock read): owner: "go for the full suite and the two baseline runs" and "while they run build the route c driver"

**Read:** NEXT_STEPS 22:00 (go: full suite, then E0b gpt-oss on Cerebras with `--feedback 3` and E0 Nemotron on NVIDIA, which may run at the same time; log each arm in ITERATIONS; stop for a short reviewer look; build the route-C driver meanwhile).
**Full suite:** 217 passed (27m26s), 21:55 start.
**Runs started 22:23 IST:** E0b: `python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 3 --no-repair --feedback 3 --arm E0b --grammar v4 --spec spec.md --mode whole` (PowerShell, key loaded into the process, output to the temp file e0b.txt) -> folder `results/1116-222344_campaign`. E0: `... --models nvidia:nvidia/nemotron-3-ultra-550b-a55b ... --arm E0 --grammar v4 --spec spec.md --mode whole --max-tokens 20000 --timeout 1800` started at the same second and **failed at once with FileExistsError (both campaigns wanted the same results folder name)**: fixed `_results_dir` (numeric suffix) and restarted E0 at ~22:27 (its folder is the next one listed by `ls results`). Dead end logged; nothing was lost.
**Route-C driver built** while they run: `veriloop/route_c.py`, `route-c` CLI, `tests/test_route_c_driver.py` (1 test, passed, 2m25s). It is not run yet (needs the finished E0b folder; reviewer's ruling: route C runs on the E0b samples).
**Not done:** both arms still running; per-arm numbers go to ITERATIONS when they finish; then stop for the reviewer's look. Commit: code and docs only (no run folders yet).

### 2026-11-16 23:45 IST (clock read): both baseline arms finished; numbers logged in ITERATIONS; stopping for the reviewer's short look

**Done:** E0b (gpt-oss on Cerebras, `results/1116-222344_campaign`) and E0 (Nemotron on NVIDIA, `results/1116-222638_campaign`) finished. Held-out route A: E0b arbiter 7/12, 7/12, one TRUNCATED; uart_tx 21/25, TRUNCATED, 7/25. E0 Nemotron: arbiter 9/12 x3, uart_tx 5/25, 6/25, 6/25 (pooled 17/75 = 23%). Route B (E0b only, separate): arbiter 9/12 and 7/12, uart_tx 21/25 and 23/25. Details, dev checks, truncation (2 in E0b, 0 in E0), kill-timing caveat and spend ($0.0985 for E0b; ledger total $0.1096) are in the ITERATIONS entry. Rate limits seen on Cerebras: 5/min, 150/h, 2,400/day, 30k tokens/min, 1M/h and day; no 429.
**Commit:** results folders and ledger committed (key scan 0 hits). Nothing else run; route C (needs the E0b samples) and E1 wait for the reviewer's look and the owner's go.
**Open question for the reviewer:** the two truncated E0b samples (retry at the same 6,000 budget or accept n = 2 in those cells).

### 2026-11-17 11:14 IST (clock read): owner: "stop before E1, do the three fixes": fix 1 (gate) done, rule 2 and budget 3 recorded, full suite 224, E0 replay done; waiting for the go on E0c and for the reviewer on the replay result

**Read:** NEXT_STEPS 07:00 (STOP before E1; (i) fix 1 a-d + full suite, (ii) offline replay of E0 on a quiet machine, (iii) E0c gpt-oss alone with the owner's go, (iv) E1 one at a time).
**Fix 1:** XSim decided (probe in Vivado XSim: `$past(x,5)[0]`, `$past(x)[3]`, `$past(x,2)[7:4]`, `((x))[0]` all give VRFC 10-4982 syntax error; `$past(x[0],5)`, `$past(x[7:4],2)` compile) -> the gate REJECTS with "a bit-select after a sampled function is not allowed; write $past(tx_data[0], 5)" (also a select after $onehot(...) and after a parenthesised expression, with messages that say what is allowed; both grammars). Tests added to tests/test_gate_corpus.py (the 4 rejected forms, the parenthesised case, the accepted select-inside form compiles in Yosys); no differential leaf (rejected). Corpus rebuilt from ALL runs: 1,315 distinct items seen; old gate accepted 1,035 with 3 uncompilable (the three Nemotron frame properties); new gate accepts 1,032 with 0 uncompilable; `tests/data/gate_corpus/*.props` regenerated (97 / 456 / 479). HISTORY entry written with the s0 property and the Yosys error (`runs/uart_tx/1116-224559_gensva_nemotron-3-ultra-550b-a55b_s0/golden_formal/assert_a_r3_r5_frame/sby/sby.log`).
**Rule 2** (one arm at a time; no kill matrix beside another heavy job) and **fix 3** (gpt-oss reply budget 20,000 in every v2 arm; E0c = baseline; E0b stays recorded) written to HISTORY and docs/E_GATE.md. Extra engineering for big budgets: the Cerebras client now also waits until its request's tokens fit in the remaining tokens/minute the last reply reported (30,000/min limit; a 20,000 reply budget would otherwise draw 429s), with a test.
**Other changes:** `rescore --route-a-all` now keeps grammar/arm/prompt_version and runs the dev matrix too.
**Full suite:** 224 passed (26m47s, alone on the machine). Commit `5bd4f70`.
**E0 replay (no API, idle machine):** `results/1117-104246_rescore`: arbiter 9/12 x3 (unchanged); uart_tx 2/25, 6/25, 2/25 = 10/75 (13%) vs 5, 6, 6 before. **The drop is an artifact of the replay's label-set rule**: the newly rejected frame property changes the rejected set, so the recorded fix answers of samples 0 and 2 no longer match and three properties the model had correctly fixed (`a_r1_idle_tx`, `a_r1_idle`, `a_r3_busy_rise`) are lost: 13% is a lower bound. Details and the proposed remedy (re-ask the gate-fix round for the 3 uart_tx samples: 3 small requests with only the gate errors, a new draw, needs your go) in ITERATIONS.
**Not done:** E0c (needs the owner's go, alone on the machine); E1 not started; the 3-request fix-round re-ask (new model answers).

### 2026-11-17 14:41 IST (clock read): E0 Nemotron fix round re-asked after the gate fix: uart_tx 75/75, arbiter unchanged

**Read:** NEXT_STEPS 13:40 (approved the 3-request re-ask, then E0c; 600 s kill-mode PDR limit item noted, not yet done).
**Files:** veriloop/campaign.py (`_RouteAReplay(live=)`, `replay_route_a(reask_fix=)`), veriloop/__main__.py (`--reask-fix`), tests/test_campaign_offline.py (1 test, passed).
**Command:** `python -m veriloop rescore results\1117-104246_rescore --route-a-all --reask-fix` (alone, tools on PATH). **Folder:** `results/1117-134226_rescore`.
**Outcome:** 3 live requests (uart_tx s0-s2 sva_fix_1), 0 for rr_arbiter, 0 infra errors. Held-out route A: arbiter 9/12 x3; uart_tx 25/25 x3 (75/75 = 100%); dev 19/19 uart_tx, 11/12 arbiter per sample. Details in ITERATIONS. Full suite not re-run (one test added; the replay path is otherwise unchanged).
**Open:** the 600 s kill-mode PDR limit change and the list of fall-back survivors in old matrices (NEXT_STEPS item 3) not started; this run still used 120 s. Next: commit, then E0c.

### 2026-11-17 14:52 IST (clock read): kill-mode PDR limit 120 -> 600 s; starting E0c
**Files:** veriloop/formal.py (KILL_PDR_TIMEOUT 600), veriloop/campaign.py (report header line), tests/test_llm_pipelines.py (constant), results/HISTORY.md (dated entry). `pytest tests/test_llm_pipelines.py tests/test_campaign_offline.py`: 14 passed, 11 skipped. Full suite not re-run yet (constant only).
**Not done:** audit of old kill matrices for fall-back survivors and offline 600 s re-runs (pending, overnight, no API).

### 2026-11-17 15:58 IST (clock read): E0c finished (gpt-oss, Cerebras, 20,000, alone on machine)
**Command/folder/numbers:** see ITERATIONS 15:58. Route A held-out arbiter 23/36, uart_tx 52/75; route B 27/36 and 67/75 (separate); 0 truncations, 0 infra; spend ledger $0.2103. Files: results/1117-143737_campaign, ledger/spend_cerebras.jsonl, docs. Stopping before E1 (needs reviewer look + owner go).

### 2026-11-17 17:30 IST (clock read): reviewer's gate-message fix (17:20); starting E1 Nemotron
**Read:** NEXT_STEPS 17:20 (go for E1, one model at a time, Nemotron first, kill limit 600 s; message built from the offending text; audit of old matrices tonight, not while an arm runs).
**Change:** veriloop/sva_subset.py: the select-after-call message is now built from the offending text (`$past(req, 2)[3]` -> "write $past(req[3], 2)"), no design-specific example; tests/test_gate_corpus.py parametrised (4 cases + "tx_data" never in the message): 15 passed, 4 skipped (Yosys-gated ones skipped here: tools not on PATH in this shell). Behaviour of the gate (accept/reject) unchanged; no re-run needed.

### 2026-11-17 18:50 IST (clock read): E1 Nemotron finished (alone on machine)
**Command/folder/numbers:** see ITERATIONS 18:50. Held-out route A arbiter 21/36 (7/12 x3), uart_tx 55/75 (5, 25, 25); 0 truncations, 0 infra; helpers used in uart_tx only (1 each), no ranges. Nemotron spend not in the Cerebras ledger (NVIDIA). Next: reviewer look; gpt-oss E1 needs the owner's go; old-matrix audit tonight.

### 2026-11-17 21:05 IST (clock read): E1 gpt-oss finished (alone on machine)
**Command/folder/numbers:** see ITERATIONS 21:05. Held-out route A arbiter 23/36, uart_tx 46/75; 0 truncations, 0 infra; ledger $0.2489. Stopped for the reviewer's look; E2 not started; old-matrix audit still pending (tonight, no arm running).

### 2026-11-17 22:30 IST (clock read): E2 Nemotron started; audit tool written (not run)
**Read:** NEXT_STEPS 22:05 (go for E2, Nemotron then gpt-oss; old-matrix audit when no arm is running). Owner: run the audit automatically after the Nemotron E2 finishes.
**Started:** `python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 3 --no-repair --arm E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000 --timeout 1800` (alone on the machine; kill limit 600 s).
**Written while it runs (no heavy job):** veriloop/killaudit.py (lists committed kill matrices with mutants that survived after a PDR fall-back; re-runs only the affected detectors offline at the current 600 s limit into new folders; compares per mutant; report in results/<time>_killaudit). Listing only (cheap) found 5 matrices with such survivors, all uart_tx: `1116-224012_campaign` (held-out; gpt-oss E0b s0: SAH_005_L46, CRP_010_L46, CRP_017_L59) and 4 dev matrices (SAH_001_L25, the mutant in the known reset-spec gap). Matrices before the timing record existed (v1) carry no fall-back data: stated limitation.

### 2026-11-17 21:59 IST (clock read): correction: the previous entry's time "22:30" was wrong; the clock read 21:59 when it was written.

### 2026-11-18 09:20 IST (clock read): E2 Nemotron finished; audit of old kill matrices started
**E2:** numbers in ITERATIONS 09:20 (arbiter 20/36, uart_tx 72/75; 0 truncations, 0 infra). Folder results/1117-215857_campaign.
**Started (alone on the machine, offline, no API):** `python -m veriloop.killaudit` (5 matrices with fall-back survivors, re-run at 600 s into new folders; report in results/<time>_killaudit).

### 2026-11-18 10:10 IST (clock read): kill-matrix audit finished: 0 changed outcomes
**Command:** `python -m veriloop.killaudit`; folder results/1118-091913_killaudit (+ runs/uart_tx/1118-09*_killaudit600). HISTORY and ITERATIONS entries written. gpt-oss E2 waits for the owner's go.

### 2026-11-18 11:22 IST (clock read): E2 gpt-oss finished (alone on machine)
**Numbers/folder:** ITERATIONS 11:22; results/1118-101140_campaign: arbiter 19/36, uart_tx 69/75; 0 truncations, 0 infra; ledger $0.3024. Stopped for the reviewer's look; E3 not started (needs the owner's go).

### 2026-11-18 (clock read below): V3 step S built: term splitting (S1-S5 code + tests); runs not started
**Read:** NEXT_STEPS 15:15 (NEW DIRECTION: follow docs/V3_SPEC.md; E3 and route C paused; stop at gate S and gate D) and V3_SPEC (S, U, D, M, R).
**Files:** veriloop/sva_subset.py (`property_text`, `split_consequent`; S3 soundness note in the docstring), veriloop/gen_sva.py (`split_failed`, `generate_sva(split_terms=)`, `GenResult.split`), veriloop/split_rescore.py (new: `rescore --split-terms`, report), veriloop/__main__.py (flag), tests/test_split_terms.py (new).
**Choices made:** (1) `property_text` prints every implication as `|->` with an explicit `##k` (same check as `|=>`; for a range property it returns the recorded source); (2) the split rescore does NOT re-run the base route-A golden verdict: it uses the recorded final.props as is and golden-checks only the parts of the asserts recorded as golden_failed, so the only difference between the two columns is the kept parts; (3) both columns are scored in one kill matrix at the 600 s limit.
**Tests:** `pytest tests/test_split_terms.py tests/test_gate_corpus.py` (tools on PATH) 24 passed: round-trip of every non-range corpus property, every part compiles, a uart_tx property with one wrong last term keeps its correct first term (ScriptedClient). Full suite not re-run yet.

### 2026-11-18 15:50 IST (clock read): V3 step U code (union report for any arm and for + split); split batch running
**Started (alone, offline, background):** `python -m veriloop rescore <folder> --split-terms` for E0c (1117-143737_campaign), E0 re-ask (1117-134226_rescore), E1 gpt-oss (1117-200209_campaign), E1 Nemotron (1117-171531_campaign), E2 gpt-oss (1118-101140_campaign), E2 Nemotron (1117-215857_campaign), v1 (1115-091512_rescore), one after another, log split_batch.log (scratch). Each writes results/<time>_split.
**U1/U2 code:** veriloop/union.py: `union_report` also accepts a `+ split` folder (route A vs + split, per sample and pipeline = union of k); the standard table is relabelled "PER SAMPLE" / "PIPELINE = union of all k samples". Not yet run (no heavy job beside the batch); `import veriloop.union` ok.

### 2026-11-18 15:33 IST (clock read): correction: the previous entry is headed 15:50 but the clock read 15:33 when it was written.

### 2026-11-19 02:26 IST: V3 S6 done: seven split rescores + union reports (offline)
Files: results/HISTORY.md, docs/ITERATIONS.md, results/*_split (7), results/1119-02*_union (7). Commands: rescore --split-terms x7; union-report x7 (one same-minute folder clash, re-run). Outcome: see HISTORY 2026-11-19; uart_tx gains in E1 and v1 Gemma, none on arbiter. Full pytest running. Not committed yet.

### 2026-11-19 03:01 IST: full suite after V3 S/U: 230 passed (35 min); committing S6 results
Files: results/*_split, results/1119-02*_union, HISTORY, ITERATIONS. Stopping at REVIEW GATE S.

### 2026-11-19 10:10 IST: V3 step D built: example_oracle.py, route_d.py, SVA_EXAMPLE prompt, CLI route-d-render / oracle-audit, tests/test_route_d.py
Files: veriloop/example_oracle.py, veriloop/route_d.py, veriloop/prompts.py (new constants only), veriloop/__main__.py, tests/test_route_d.py, results/HISTORY.md, docs/ITERATIONS.md. Commands: pytest tests/test_route_d.py (13 passed); oracle-audit (1119-100458_oracle_audit); route-d-render x2 (1119-100916_routed, 1119-101026_routed). Dead ends: fill-only unknown handling gave false positives (10 vs 1 golden failure); fixed with x-run term values; deleted my own 4 wrong scratch render folders. Full pytest running; not committed yet. Stopping at REVIEW GATE D after the commit.

### 2026-11-19 10:44 IST: full suite after step D: 243 passed (33 min); committing D
Stopping at REVIEW GATE D.

### 2026-11-19 10:54 IST: V3 M1: indicator dev-mutant lists logged in HISTORY BEFORE computing anything
uart_tx data path: SAH_002_L35, CRP_009_L45, SAH_008_L58, SAH_009_L59, CNI_005_L54, ROR_004_L54. rr_arbiter reset priority: SAH_001_L34 (only candidate). Also: route D wording fix (rows header) per NEXT_STEPS; recall numbers by design from oracle audit: uart_tx 19/30 (63
### 2026-11-19 11:04 IST: V3 M done in code, route-D driver built, gate-D wording fixed; waiting for the owner go on R2
Files: veriloop/indicators.py, veriloop/route_d_driver.py, veriloop/route_d.py (rows header), veriloop/__main__.py, tests/test_indicators.py, tests/test_route_d_driver.py, tests/test_route_d.py, results/HISTORY.md, docs/ITERATIONS.md. Commands: pytest on the three new/changed test files (17 passed); indicators run (1119-105521_indicators). No API calls. Dead end: first indicators run listed route-B columns; filtered them (rule 3) and deleted that scratch folder 1119-105507_indicators. Not committed yet.

### 2026-11-19 12:02 IST: R2 approved by the owner (gpt-oss first, then Nemotron, one at a time): exact commands, posted BEFORE starting
Environment for every command (PowerShell, alone on the machine, kill-mode PDR limit 600 s): `. C:\oss-cad-suite\oss-cad-suite\environment.ps1`; keys are already in the user environment (not printed).
**gpt-oss on Cerebras**
1. `python -m veriloop campaign --models cerebras:gpt-oss-120b --designs rr_arbiter uart_tx --samples 5 --no-repair --arm E2more --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000` (E2 settings; samples numbered 0-4 in its folder, s3-s7 when pooled with E2 `results/1118-101140_campaign`)
2. `python -m veriloop rescore <E2more gpt-oss folder> --split-terms` (offline)
3. `python -m veriloop route-d results\1118-101140_campaign <E2more gpt-oss folder> --models cerebras:gpt-oss-120b --arm D --max-tokens 20000`
**Nemotron on NVIDIA (after all of the above has finished)**
4. `python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs rr_arbiter uart_tx --samples 5 --no-repair --arm E2more --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000 --timeout 1800` (pools with E2 `results/1117-215857_campaign`)
5. `python -m veriloop rescore <E2more Nemotron folder> --split-terms`
6. `python -m veriloop route-d results\1117-215857_campaign <E2more Nemotron folder> --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --arm D --max-tokens 20000 --timeout 1800`
Rules: one command at a time; a crashed campaign or route-D run continues with `--resume <its folder>`; infrastructure errors (provider, truncation, timeout) are never model failures. Starting step 1 now.

### 2026-11-19 14:15 IST: R2 step 1 finished: E2more gpt-oss (5 more samples per design), results/1119-120251_campaign
Command: step 1 as posted above (exit 0, log e2more_gptoss.log). All 10 samples status OK, 0 infra errors, no truncation.
Held-out route A: rr_arbiter s0-s4 7/12, 9/12, 7/12, 3/12, 9/12 (pooled 35/60 = 58%, CI 46-70%); uart_tx 22/25, 6/25, 25/25, 22/25, 19/25 (pooled 94/125 = 75%, CI 67-82%). Golden checks near limit: 0; kill checks near limit: 0, 0 PDR fall-backs.
Dev indicators (results/1119-141507_indicators): uart_tx data path captured 4/5; rr_arbiter reset priority 0/5.
Spend (Cerebras ledger, cumulative): $0.376 of the $4 cap. Not yet committed/scored further; next is step 2 (offline split rescore).

### 2026-11-19 17:26 IST: R2 step 2 finished: split rescore of E2more gpt-oss, results/1119-141522_split
Command: python -m veriloop rescore results\1119-120251_campaign --split-terms (exit 0, offline, no API).
Outcome: splitting changed no held-out or dev number on any of the 10 samples. Failed asserts per sample: rr_arbiter 5/4/6/7/5, uart_tx 12/1/2/2/3; only uart_tx s3 had splittable parts (1 failed prop, 38 parts tried, 37 kept) and its kill count stayed 22/25. Pooled held-out unchanged: rr_arbiter 35/60, uart_tx 94/125. The three arbiter line-34 mutants are killed by none of the 5 samples. Next: step 3 (route D).

### 2026-11-19 23:56 IST: R2 step 3 finished: route D on 8 gpt-oss samples (E2 s0-2 + E2more s3-7), results/1119-172642_routed_run
Command: python -m veriloop route-d results\1118-101140_campaign results\1119-120251_campaign --models cerebras:gpt-oss-120b --arm D --max-tokens 20000 (exit 0; ~6.5 h wall).
Pooled held-out over 8 samples: rr_arbiter route A 54/96 = 56% [46-66%], route D 58/96 = 60% [50-70%], D+split 58/96 (unchanged); uart_tx route A 163/200 = 82% [76-86%], route D 191/200 = 96% [92-98%], D+split 191/200. Pooled intervals are too narrow (shared mutants). uart_tx gain comes from s3, s4 (6/25 -> 25/25), s7; rr_arbiter gain only from s0 (3/12 -> 7/12).
Infra: 1 truncation (uart_tx s0 request, 20000-token budget, 8186 hidden reasoning); that property stayed as it was. Spend: Cerebras $0.376 -> $0.445 (cap $4).
Indicators (results/1119-235616_indicators): uart_tx data path captured, route A 7/8, route D 8/8; rr_arbiter reset priority 0/8 for route A and none under route D (no line-34 kill). CAVEAT: the indicators tool reads only non-aliased columns; identical property sets were judged once, so the "examples" rows in that report undercount samples (aliases not resolved). Route-D indicator numbers must come from the driver's aliases, to be fixed before R3.

### 2026-11-20 02:07 IST: R2 step 4 finished: E2more Nemotron (5 more samples per design), results/1119-235635_campaign
Command: step 4 as posted (adds --timeout 1800; exit 0, ~2.2 h wall). 8 of 10 samples OK; rr_arbiter s0 and s2 TRUNCATED at the 20000-token reply budget (18654 and 20000 hidden-reasoning tokens): infrastructure, not counted as model failures, not re-sampled (no decision taken; the reviewer can ask for it).
Held-out route A: rr_arbiter s1/s3/s4 3/12, 7/12, 7/12 (pooled over 3 samples 17/36 = 47% [32-63%]); uart_tx s0-s4 22/25, 22/25, 25/25, 6/25, 25/25 (pooled 100/125 = 80% [72-86%]). Spend: NVIDIA not in the Cerebras ledger. Next: step 5 (split rescore).

### 2026-11-20 04:22 IST: R2 step 5 finished: split rescore of E2more Nemotron, results/1120-020745_split
Command: python -m veriloop rescore results\1119-235635_campaign --split-terms (exit 0, offline).
Pooled held-out: rr_arbiter 17/36 unchanged with split (no splittable parts); uart_tx route A 100/125 = 80% -> +split 116/125 = 93% [87-96%]. The whole gain is uart_tx s3: 6/25 -> 22/25 (10 of 12 failed asserts kept some part, 40 tried / 30 kept); s1 had 1 splittable prop with no kill change. Next: step 6 (route D, Nemotron, --timeout 1800).

### 2026-11-20 10:11 IST: R2 step 6 finished: route D on 8 Nemotron samples, results/1120-042241_routed_run; indicators alias fix
Command: python -m veriloop route-d results\1117-215857_campaign results\1119-235635_campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --arm D --max-tokens 20000 --timeout 1800 (exit 0, ~6 h wall). 0 infra errors, 0 driver errors.
Pooled held-out: uart_tx (8 samples) route A 172/200 = 86% [81-90%] -> route D 200/200 = 100% [98-100%], split adds nothing; rr_arbiter (6 samples: E2more s0 and s2 truncated, so labels s3 and s5 absent) route A 37/72 = 51% [40-63%] -> route D 48/72 = 67% [55-76%], split adds nothing. Gains: arbiter s4 (3/12 -> 11/12) and s6, uart_tx s6 (6/25 -> 25/25). Intervals too narrow (shared mutants).
Code change: veriloop/indicators.py now resolves the driver's aliases (identical property sets judged once), so route-D columns count every sample. tests/test_indicators.py passes. Indicators (1120-101044_indicators, both routed runs): uart_tx data path captured, gpt-oss A 7/8 -> D 8/8, Nemotron A 7/8 -> D 8/8; rr_arbiter reset priority, gpt-oss 0/8 -> 0/8, Nemotron A 1/6 -> D 2/6 (s0, s4). The earlier gpt-oss indicator numbers in this log with the caveat are superseded by these.
Not done: full test suite not rerun since the new tests; R3 summary not started.

### 2026-11-20 10:12 IST: correction to the entry above: indicators fix had a bug, now fixed
Commit 13bb172 claimed the indicators test passed; it did not: older results.json files have a list under "designs" and the new alias lookup called .get on it (AttributeError). Fixed with an isinstance check; tests/test_indicators.py now passes (1 passed). The route-D indicator numbers in the entry above came from the working path (routed folders have dict designs). A re-check run left one extra indicators folder (1120-101140_indicators, Nemotron routed run only); I could not delete it (blocked), so it stays and is committed as an ordinary run.

### 2026-11-20 11:16 IST: full test suite after R2 and the indicators fix
Command: python -m pytest -q. Outcome: 247 passed, 0 failed (13 warnings), 1 h 02 min (slower than the usual ~4 min because the route-D driver and end-to-end tests run Icarus/SymbiYosys). No code changed by this run. R2 is complete; R3 not started.

### 2026-11-20 12:02 IST: R3 summary built and alias test added
Files: new veriloop/v3_summary.py and CLI `v3-summary`; tests/test_indicators.py (+1 test: aliases count for every sample); results/HISTORY.md (R3 entry; E3 and route C dropped for v2).
Command: python -m veriloop v3-summary --routed results/1119-172642_routed_run results/1120-042241_routed_run --splits results/1118-202111_split results/1119-141522_split results/1118-220624_split results/1120-020745_split -> results/1120-120216_v3_summary (offline, no API). tests/test_indicators.py: 2 passed.
Numbers: see HISTORY (held-out pooled and union of k per variant, indicators, golden failures/gate drops/coverage per sample). All matrix counts cross-checked against the route-D records (the code raises on a mismatch).
Not done: the RESUME v2 draft (NEXT_STEPS says it follows R3); full suite not rerun after v3_summary (only the indicators tests).

### 2026-11-20 12:03 IST: Q1 (repair with both v2 models): exact commands and estimate, posted BEFORE starting
Environment: `. C:\oss-cad-suite\oss-cad-suite\environment.ps1`; keys already in the user environment (not printed). Same frozen repair_plan.json files, repair prompt r2, 3 attempts, one run per case, reply budget 20,000 for both models, 57 case-runs per model (full judge 37, weak_ablation 20), alone on the machine, one model at a time.
**A. gpt-oss on Cerebras (first):** `foreach ($d in fifo,rr_arbiter,uart_tx) { foreach ($j in full,weak_ablation) { python -m veriloop repair-run designs/$d --model cerebras:gpt-oss-120b --judge $j --max-tokens 20000 --out results\q1_cerebras } }`, then `python -m veriloop repair-report results\q1_cerebras`.
**B. Nemotron on NVIDIA (after A):** same loop with `--model nvidia:nvidia/nemotron-3-ultra-550b-a55b --max-tokens 20000 --out results\q1_nvidia` (add --retry-infra afterwards for infrastructure-only case-runs, as in P5), then `repair-report`, then `repair-compare` against results\p5_groq and results\p5_nvidia (labelled as different provider and budget).
**Estimate (gpt-oss):** P5 on Groq made 63 calls for 57 case-runs (about 1.8k prompt and 2.0k completion tokens per call at a 4,800 cap). Expected: ~65-80 calls, ~150k prompt + 0.3-0.5M completion tokens = about $0.25-0.45; worst case (every case-run uses 3 calls that all run to 20,000 tokens) ~3.4M completion tokens = about $2.7. Cerebras spend so far $0.445 of the $4 cap, so the cap holds even in the worst case. Wall time: 1-3 h (dominated by the equivalence and judge runs). Nemotron: free, slow, probably overnight (a single request once stalled 9.7 h; the NVIDIA client now has the network guard from P5).
Rules: infrastructure (provider error, truncation, timeout) is never a model failure; truncations are reported as bounds. Starting A now.

### 2026-11-20 13:21 IST: Q1 A finished: gpt-oss (Cerebras, 20,000 budget) repair, results/q1_cerebras
Commands: step A as posted (loop over fifo, rr_arbiter, uart_tx x full, weak_ablation; exit 0, ~1 h) and `python -m veriloop repair-report results\q1_cerebras`. 57/57 case-runs scored, 0 infrastructure, 0 truncations (68 replies; hidden reasoning median 869, max 8,778 tokens).
Full judge: 34/37 = 92% [79-97%] solved (fifo 12/12, rr_arbiter 12/12, uart_tx 10/13); realistic 19/19, mutant 15/18; 0 PLAUSIBLE_INCORRECT of 34 visible passes. Unsolved (VISIBLE_FAIL x3 attempts): uart_tx ROR_003_L52, ROR_004_L54, SAH_002_L35.
Weak judge: 19/20 = 95% [76-99%] solved; 1 PLAUSIBLE_INCORRECT of 20 visible passes (uart_tx ROR_003_L52, third attempt). RESET_ONLY 0. Single- vs multi-line: full 28/31 vs 6/6, weak 18/19 vs 1/1 (multi-line n small).
Spend: Cerebras ledger now see ledger (cap $4). Not yet compared with P5 (repair-compare to be run after Nemotron). Scratch log deleted. Next: Nemotron (B).

### 2026-11-20 16:54 IST: Q1 B finished: Nemotron (NVIDIA, 20,000) repair, results/q1_nvidia; combined comparison
Commands: step B as posted (exit 0, ~3.5 h), `python -m veriloop repair-report results\q1_nvidia`, `python -m veriloop repair-compare results/p5_groq results/p5_nvidia results/q1_cerebras results/q1_nvidia --out results/q1_combined.md`.
Nemotron: full 33/35 = 94% upper / 33/37 = 89% lower (2 truncations, uart_tx RB_UART_3 and RB_UART_5, infrastructure, not re-run: a re-run of a 20,000-token cut-off would just repeat it); weak 20/20 = 100%; 0 PLAUSIBLE_INCORRECT. Unsolved: rr_arbiter LND_001_L23, RB_ARB_2. Failed calls: 1 SERVER, 5 NETWORK, all recovered. Hidden reasoning: median 3,360, max 17,943 (the two cut-offs 20,000).
Caveat found: the repair-compare header says "reply budget 4,800 for both"; wrong for these rows (tool text, not edited by hand). To fix before quoting.
Q1 complete. Not done: RESUME v2 draft; full suite rerun after v3_summary (only indicators tests run); the compare-header fix.

### 2026-11-20 22:08 IST: NEXT_STEPS items 1 and 2 done
1. Hand check of gpt-oss PLAUSIBLE_INCORRECT (uart_tx ROR_003_L52, weak, attempt 3): diff against the reference, post-hoc full judge (script in the session scratchpad, calls repair.collect_evidence with FULL_JUDGE on the saved candidate): testbench FAIL (424 checks), 8/8 data-bit props fail. Family differs from Gemma's (timing of data bits by one clock, not capture of live tx_data). Written in HISTORY. Nothing in results/ changed.
2. repair-compare header fix: veriloop/repair_report.py + tests/test_repair_report.py (6 passed); new file results/q1_combined_v2.md. Commit follows.
Next: item 3 (full suite, background), then item 4 (RESUME v2 draft), then stop for review.

### 2026-11-20 22:10 IST: NEXT_STEPS item 4: RESUME v2 section drafted (docs/RESUME.md section 10), for the reviewer
Appended section 10 "v2 results (DRAFT)" (sections 1-9 untouched): 10.1 SVA (route A / split / route D / union, both models, n, Wilson CIs, folders and commits; arbiter-versus-UART contrast; dropped arms and why), 10.2 repair Q1 (both models, both judges, compared with P5 with provider and budget per row; plausible-but-wrong counts per model), 10.3 tooling bugs fixed in v2, 10.4 open items. Every number was read from the committed summary/report folders; commits quoted from git log.
Things for the reviewer to decide or reconcile: (a) gpt-oss on Groq weak judge shows 0/18 visible passes in the committed report, the reviewer's note says 0/17; (b) two of Gemma's four plausible-but-wrong repairs are not hand-checked here (only AOR_004_L62 and RB_UART_7 were, in P5); (c) tooling-bug table rows cite commits I matched by message (5bd4f70, 1075665, 6433af3, 81fa185, ad041f4, 1427db3, d821ae0); the "kill limit" and "select-after-call" descriptions are from my reading of those messages and HISTORY, please check the wording; (d) results/q1_combined_v2.md is committed with items 1-2 (055e7e5), not with this draft.
Item 3 (full suite) is running in the background (log suite_v2.log); its count will be logged when it ends. Stopping here for the RESUME review as instructed.

### 2026-11-20 22:55 IST: NEXT_STEPS item 3 done: full suite after v3_summary, repair_report and indicator changes
Command: python -m pytest -q (run in the background while items 1, 2 and 4 were worked; the code was at commit 055e7e5). Outcome: 248 passed, 0 failed, 13 warnings, 46 min 43 s. (The test file for the RESUME section is docs-only; no code changed afterwards.) Scratch log suite_v2.log deleted. All four items done; stopped for the RESUME review.

### 2026-11-21 19:13 IST: RESUME section 10: the reviewer's five corrections applied
docs/RESUME.md only. (1) Route B described as reference-informed, reported in the v1 sections, accounting fixed 2026-11-14 (5a737e9, 9b8583c); both "accounting open" statements (10.1, 10.4) replaced. (2) arbiter R6 = "No starvation". (3) all 4 of Gemma's plausible-but-wrong repairs were hand-checked in v1 (same tx <= tx_data[0] change, full judge rejects 4/4, results/1116-114703_posthoc_full_judge); "not hand-checked" removed in 10.2 and 10.4. (4) gpt-oss on Groq weak = 0/18; reconcile notes removed. (5) 10.3 first row rewritten: gate ACCEPTED $past(tx_data, 5)[0], Yosys syntax error -> TOOL_ERROR in the frame property of all 3 Nemotron E0 uart_tx samples, E0 uart_tx 23% (17/75); XSim showed the form is not legal SVA; gate now rejects it; with the gate-fix round re-asked 75/75 (the 13% replay was a floor from the label-set rule). Commits cited from git log (53f663a, 5bd4f70, 1075665, 6433af3, 9477011). The 23%/17/75 and 13% figures come from the reviewer's note and HISTORY (the 23% is in HISTORY; 17/75 and 13% only from the note): flagged for a check. No number changed.

### 2026-11-21 19:13 IST: RESUME section 10 marked FROZEN v2 (commit 321ed35); HISTORY entry
docs/RESUME.md header and status line, results/HISTORY.md. Next: Q2 (APB timer) at P1, stopping at the P2 spec review before any RTL.

### 2026-11-21 19:28 IST: Q2 / Phase 2 P1 done: sealed environment assumptions
Files: new veriloop/assumptions.py; veriloop/design.py (assumptions_file/sha256 from design.json), formal.py and judge.py (merge sealed assumptions into every property text), gen_sva.py (_classify: model assume kept out of the formal run), __main__.py (assumptions-check [--seal] [--no-sim]); tests/test_assumptions.py (new, 8), tests/test_monitor_differential.py (+1 test x 3 seeds); results/HISTORY.md.
Commands: python -m pytest -q tests/test_assumptions.py tests/test_monitor_differential.py -> 17 passed; related suites 92 passed (7 min 26 s). Regression test confirmed to FAIL with the gen_sva fix stashed.
Found: a model's assume reached the golden formal run (fixed; 0 of 508 recorded property files had one; no number changes). Not done: equiv.py with assumptions (before the first APB repair); full suite rerun (do after P2 files). Next: P2, the APB timer spec draft (spec.md only, no RTL), then stop for the spec review.

### 2026-11-21 19:30 IST: Q2 / Phase 2 P2: APB timer spec drafted (no RTL), for the reviewer's spec review
Files: designs/apb_timer/spec.md (ports, master rules M1-M4, register map, requirements R1-R8), designs/apb_timer/spec_notes.md (choices, the sealed-assumptions plan A1-A4, 5 questions for the reviewer). No design.json, RTL, testbench, properties, mutants or assumptions file yet; nothing sealed. No tests run for this step (documents only).
Open questions for the reviewer are in spec_notes.md: (1) reset falling in the middle of a transfer (add M5?), (2) read-only VALUE write gives no error, (3) the example set for spec_v2 (written only after the reference RTL exists, because examples are checked by simulation), (4) mutant count target, (5) equiv.py must apply the assumptions before the first APB repair run.
Stopping here as instructed (before any RTL). Not done: full suite rerun after the P1 code (only the related subsets: 92 + 17 passed).

### 2026-11-23 18:50 IST: P2 review item 5 done: sealed assumptions in every equivalence check
Files: veriloop/equiv.py (monitor on the miter), veriloop/qualify.py (manifest records/checks assumptions_sha256), veriloop/assumptions.py (hand-written reach_* covers; merge only assume items), tests/test_assumptions.py (12 tests), results/HISTORY.md. Command: python -m pytest -q tests/test_assumptions.py -> 12 passed. Full suite not rerun yet (will run at the end of P3).
Next: spec changes (M2/M3 escape for reset, interrupted-transfer sentence), then the RTL, testbench, assumptions file, reference props, ablation, baseline, mutants; stop before sealing.

### 2026-11-23 19:09 IST: P3 done up to the baseline (NOT sealed): APB timer RTL, testbench, assumptions, properties, mutants, baseline
Spec: M2/M3 reset escape and the interrupted-transfer sentence (designs/apb_timer/spec.md); spec_notes.md has the reviewer's answers. Files: designs/apb_timer/{rtl/apb_timer.sv, tb/apb_timer_tb.sv, props/apb_timer.assume, props/apb_timer.props, props/ablation_no_counting.props, design.json, mutation/manifest.json}; veriloop/campaign.py and veriloop/repair_plan.py (ABLATIONS gets apb_timer: no_counting); results/HISTORY.md.
Commands (tools loaded): python -m veriloop assumptions-check designs/apb_timer --seal (then without --seal, with sim): all 8 covers REACHED, testbench obeys; formal on the reference: 24/24 PROVEN, non-vacuous, 30 s; testbench on the reference: PASS 160,008 checks; python -m veriloop mutants designs/apb_timer --build -> 86 VALID (43 dev, 43 held-out), 2 EQUIVALENT, 2 STILLBORN; python -m veriloop baseline --designs apb_timer -> results/1123-185708_baseline: TB 86/86, ref props 83/86 (97%), ablation no_counting 56/86 (65%).
Dead end: a first assumptions-check ran before the tools were on PATH (sby missing) and left an empty failing result folder; deleted (my own scratch). Not done: examples E1-E5 (spec_v2.md) which need the reference RTL (it exists now); the full test suite (not rerun since P1; last related runs passed); the repair-case plan and realistic bugs (P4b) for apb_timer; the SVA campaign. The weak-judge ablation (no_counting) is a proposal for the reviewer to freeze.
STOPPED before sealing, as instructed. For the reviewer's baseline check: mutants missed by the reference properties: CRP_016_L48, CRP_017_L49, CRP_020_L52 (reset-value constants); the testbench kills all 86.

### 2026-11-23 19:09 IST: correction to the P3 entry: the 3 missed mutants
Checked against the RTL: CRP_016_L48 = count resets to 1, CRP_017_L49 = enable resets to 1, CRP_020_L52 = flag resets to 1 (HISTORY had a wrong description of the first two; corrected there by an appended bullet).

### 2026-11-23 20:06 IST: APB timer: examples E1-E5 written and checked (5/5 PASS); escapes documented
Files: designs/apb_timer/spec_v2.md (new; spec.md plus the Examples section), docs/JUDGE_ESCAPES.md (3 rows), results/HISTORY.md. Command: python -m veriloop spec-examples designs/apb_timer (tools loaded) -> E1-E5 PASS. Traces were predicted by hand from the spec before the first run; no disagreement, so neither RTL nor spec changed. Next: full test suite (item 3), then seal the manifest and freeze the weak judge (item 4).

### 2026-11-23 20:55 IST: APB timer sealed; weak judge frozen; full suite 263 passed
Full suite (python -m pytest -q, tools loaded) at commit e1e3e02: 263 passed, 0 failed, 47 min 54 s. load_manifest(designs/apb_timer) verified OK. Seal hashes logged in HISTORY: held-out seal 6002eaf717f56db46266b0843d0e00ec91a6dc6e12ccab03f7527752e2de8f19, reference RTL 3dadbb9a5d6114dbee6b5e833486d5f3872ff812ed945d73e7e123a5a796992b, assumptions 5e34ee358f9d432c830823dfcf14bb159deeae614b117f26df5ea998a423f215. Weak judge = ablation_no_counting (frozen). Scratch log suite_apb.log deleted.
Not done: item 5 (P4b realistic bugs for apb_timer, DRAFT for the reviewer, then the repair plan after review) and everything after (SVA and repair campaigns on apb_timer). Nothing is half-done.

### 2026-11-23 21:09 IST: P4b for apb_timer: 8 realistic bugs written and checked (DRAFT, not frozen); found and fixed a CLI crash
Files: designs/apb_timer/bugs/{RB_APB_1..8.sv, bugs.json (status DRAFT)}; veriloop/__main__.py (removed the local load_design import in the assumptions-check branch); tests/test_cli_imports.py (new; fails on the broken version); docs/JUDGE_ESCAPES.md (RB_APB_2 row, written by the tool); results/1123-210435_apb_bugcheck/bugcheck.json (copy of runs/apb_timer/1123-210435_bugcheck); results/HISTORY.md.
Commands (tools loaded): python -m veriloop bugs-check designs/apb_timer -> first attempt crashed (UnboundLocalError load_design; no bugs checked), fixed, rerun: fair cases 8/8, 0 duplicates of mutants, testbench catches 8/8, reference properties 7/8, all DIFFERENT under the assumptions. pytest tests/test_cli_imports.py: 1 passed (and fails with the old __main__.py).
Dead end: the first run's crash shows the full suite has no CLI smoke test; only the import-shadowing check was added. Not done: freeze (after the reviewer's check), repair plan, full suite rerun (last run 263 passed before this fix; this commit changes only __main__.py and adds a test).

### 2026-11-23 21:26 IST: APB bugs frozen; repair plan written (eligibility logged)
Commands (tools loaded): git checkout -- results/1123-210435_apb_bugcheck/bugcheck.json (reviewer item 1: only line endings differed; the modified-file state is gone); python -m veriloop bugs-freeze designs/apb_timer -> 8/8 fair, frozen, seal 401412ee7875cc0c...; python -m veriloop repair-plan designs/apb_timer -> full 14 cases, weak_ablation 10, weak-blind 4 (RB_APB_1, RB_APB_2, RB_APB_3, LOR_007_L26), plan seal 6f707cab408aa502...
Files: designs/apb_timer/bugs/bugs.json (frozen), designs/apb_timer/repair_plan.json (new), docs/JUDGE_ESCAPES.md (RB_APB_2 row again), results/1123-211414_apb_bugcheck/bugcheck.json (copy), results/HISTORY.md. No tests run (no code change).
Next (NEXT_STEPS item 3): the two APB campaigns, each needing commands plus a token/time estimate posted BEFORE running and the owner's go. The APB SVA campaign also needs an indicator from the DEV split (mutant list logged BEFORE computing). Nothing is half-done.

### 2026-11-23 21:31 IST: line endings fixed (.gitattributes, bd0f779); APB indicator fixed; APB CAMPAIGN PLAN POSTED (no run started)
Line endings: git checkout of bugcheck.json was already clean (the file is committed LF; the CRLF came from the tool's own write). Added .gitattributes (json, md, sv, props, assume: text eol=lf) as its own commit bd0f779; stored bytes unchanged (git diff --stat 28d17dd bd0f779: 1 file); seals verified in the working tree and in a fresh clone (scratch script in the session scratchpad: load_manifest x4 designs, verify_frozen, verify_plan, assumptions hash): 0 broken. Scratch clones deleted.
Indicator list for apb_timer logged in HISTORY BEFORE computing (6 dev mutants: LOR_007_L26, CRP_005_L26, ROR_007_L59, SAH_003_L60, CRP_024_L60, LND_004_L70); veriloop/indicators.py + tests/test_indicators.py (3 passed). Oracle check: reference props pass the 5 examples (0 violations).
**APB CAMPAIGN PLAN (posted BEFORE running; each step needs the owner's go; one at a time, alone on the machine; environment: . C:\oss-cad-suite\oss-cad-suite\environment.ps1; keys already in the user environment):**
**A. SVA, gpt-oss on Cerebras (final v2 form; 8 samples, one run)**
 A1. python -m veriloop campaign --models cerebras:gpt-oss-120b --designs apb_timer --samples 8 --no-repair --arm APB-E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000
 A2. python -m veriloop rescore <A1 folder> --split-terms   (offline)
 A3. python -m veriloop route-d <A1 folder> --models cerebras:gpt-oss-120b --arm D --max-tokens 20000
 A4. python -m veriloop indicators <A1 folder> <A3 folder>; python -m veriloop v3-summary --routed <A3 folder> --splits <A2 folder>  (offline; if v3-summary needs a change for one design I will say so)
**B. SVA, Nemotron on NVIDIA (after all of A):** the same four steps with --models nvidia:nvidia/nemotron-3-ultra-550b-a55b, plus --timeout 1800 on B1 and B3.
**C. Repair, gpt-oss then Nemotron (Q1 form; frozen plan: 14 full + 10 weak case-runs = 24 per model; 3 attempts; budget 20,000):**
 C1. foreach ($j in "full","weak_ablation") { python -m veriloop repair-run designs/apb_timer --model cerebras:gpt-oss-120b --judge $j --max-tokens 20000 --out results\q2_cerebras }; python -m veriloop repair-report results\q2_cerebras
 C2. the same with --model nvidia:nvidia/nemotron-3-ultra-550b-a55b --out results\q2_nvidia (add --retry-infra afterwards only for infrastructure-only case-runs, never for a TRUNCATED reply)
**Estimates (from the earlier runs of the same pipeline; the formal checks dominate, not the tokens):**
 A1 gpt-oss: 8 samples, ~1.5-2.5 h (E2more took 2 h 12 min for 10 samples); ~$0.10-0.25 (about 7-8k completion tokens + a fix round per sample at $0.35/$0.75 per M tokens). A2: ~1-1.5 h (86 mutants x the sample and split columns; the APB baseline did 3 detectors on 86 mutants in 12 min). A3: ~2-3 h (E2 route D took 6.5 h for two designs; one design with short requests), $0.03-0.08. A4: minutes. Total A: about 5-7 h, about $0.15-0.35 of the Cerebras ledger (now $0.61 of the $4 cap).
 B Nemotron: free; ~6-10 h in all (the arbiter made Nemotron think very long and 2 of 5 samples were cut off at 20,000; the APB spec is closer to the arbiter than to the UART, so expect some TRUNCATED samples: they are infrastructure and are not re-sampled, as in E2more).
 C1: 24 case-runs, ~30-45 min, ~$0.07-0.15 (Q1: 57 case-runs cost $0.16 in 1 h). C2: ~1.5-2.5 h (Q1: 57 case-runs took 3.5 h).
Risks, said up front: (1) campaign, route-d and indicators were only run on fifo/rr_arbiter/uart_tx so far; the APB-specific parts (grammar v5 helpers with ternary, 11-column examples) passed the offline checks above but a first run may need a fix, which I would log, and not touch prompts, grammar or the held-out set (sealed). (2) Held-out mutants stay sealed: no prompt, grammar or environment change from APB held-out results. (3) Route A is the headline; routes D and split are reported separately; infrastructure is never a model failure.
Waiting for the owner's go (which of A, B, C first; the reviewer's order is A, then B, then C).

### 2026-11-23 22:26 IST: APB A1 finished: gpt-oss SVA campaign, results/1123-213337_campaign
Command: A1 as posted (exit 0, ~52 min wall: 21:33-22:25). 8 of 8 samples OK, 0 infrastructure errors, no truncation. Route A held-out per sample (of 43 valid): 11, 10, 11, 10, 11, 3, 10, 13; pooled 79/344 = 23% [19-28%]. The hand-written reference properties kill 41/43 = 95% and the testbench 43/43. Cerebras ledger 0.609 -> 0.702 (+$0.093). Many properties fail the golden check (5-14 per sample) and every sample leaves R7 and R8 without a kept assert.
Next: A2 (split rescore).

### 2026-11-23 23:01 IST: APB A2 finished: split rescore of the gpt-oss samples, results/1123-222603_split
Command: python -m veriloop rescore results\1123-213337_campaign --split-terms (exit 0, offline, ~35 min). Splitting changed no held-out or dev count on any of the 8 samples: pooled 79/344 = 23% [19-28%] both ways. The failed asserts are single-term logic errors (failed asserts per sample 5-14; only s3 and s5 had splittable parts: 6 parts tried, 0 kept). Next: A3 (route D).

### 2026-11-24 00:05 IST: APB A3 + A4 done: route D on gpt-oss (8 samples), indicators, v3-summary
Files: results/1123-230147_routed_run, results/1124-000533_indicators, results/1124-000534_v3_summary (new folders; nothing hand-edited). Scratch apb_a3.log deleted.
Commands: python -m veriloop route-d results\1123-213337_campaign --models cerebras:gpt-oss-120b --arm D --max-tokens 20000; python -m veriloop indicators <A1> <A3>; python -m veriloop v3-summary --routed <A3> --splits <A2>.
Outcome (held-out, pooled 8 samples): route A 79/344 = 23% [19-28%]; route D 102/344 = 30% [25-35%]; route D + split 102/344 = 30%. 0 infra errors. Indicator "counting and expiry captured": route A 0/8, route D 1/8 (s1). Cerebras ledger 0.702 -> 0.833 (cap 4). v3-summary worked unchanged for one design.
Uncertain: route D gain is real but small; s1 gains most (23% -> 44%).

### 2026-11-24 06:23 IST: APB B1 + B2 done: Nemotron SVA campaign and split rescore
Files: results/1124-000551_campaign (B1), results/1124-032552_split (B2). Scratch logs deleted.
Commands: python -m veriloop campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --designs apb_timer --samples 8 --no-repair --arm APB-E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000 --timeout 1800; python -m veriloop rescore results\1124-000551_campaign --split-terms.
Outcome: B1 route A held-out pooled 147/301 = 49% [43-54%] over 7 samples; s5 TRUNCATED at the 20000 budget (18809 hidden reasoning tokens) = infrastructure, not re-sampled. Per sample 33-67%; testbench kills 43/43 on golden. B2 split: no change (148/301 = 49%).
Uncertain: B2's route-A recount is 148 vs 147 in B1 (one mutant differs): PDR kill checks near the time limit (9 near limit, 4 PDR fall-backs in B1), so a mutant verdict can flip between runs. Reporting 147 (B1) as the headline; flagged.

### 2026-11-24 10:02 IST: APB B3 + B4 done: Nemotron route D, indicators, v3-summary
Files: results/1124-062326_routed_run (B3), results/1124-100155_indicators, results/1124-100155_v3_summary. Scratch logs deleted.
Commands: route-d results\1124-000551_campaign --models nvidia:nvidia/nemotron-3-ultra-550b-a55b --arm D --max-tokens 20000 --timeout 1800; indicators <B1> <B3>; v3-summary --routed <B3> --splits <B2>.
Outcome (held-out pooled, 7 samples): route A 148/301 = 49% [44-55%]; route D 154/301 = 51% [46-57%]; D+split 154/301. Only s4 improved (33% -> 47%). 1 infra: s6 route-D reply TRUNCATED at 20000 (all hidden reasoning); that sample keeps its route-A score, not retried. Indicator "counting and expiry captured": 6/7 (route A and D alike; s4 no). Cerebras ledger unchanged at 0.833.
Uncertain: route-A recount is 148 here and in B2 vs 147 in B1 (PDR near limit).

### 2026-11-24 10:26 IST: APB C1 done: gpt-oss repair on apb_timer (full + weak_ablation)
Files: results/q2_cerebras (new). Commands: for j in full, weak_ablation: python -m veriloop repair-run designs/apb_timer --model cerebras:gpt-oss-120b --judge $j --max-tokens 20000 --out results\q2_cerebras; python -m veriloop repair-report results\q2_cerebras.
Outcome: full judge 11/14 = 79% [52-92%] solved (realistic 5/8, mutant 6/6; single-line 9/10, multi-line 2/4); weak judge 10/10 = 100% [72-100%]. Unsolved (VISIBLE_FAIL after 3 attempts): RB_APB_1, RB_APB_3 (multi-line), RB_APB_5 (single-line). PLAUSIBLE_INCORRECT 0, reset-only 0. 0 infra, 0 truncated; 31 successful replies; hidden reasoning median 1848, max 8221.
Note: weak-judge n=10 excludes the 4 weak-blind cases; one model, one attempt set (no repeats), so a single result.

### 2026-11-24 11:47 IST: APB C2 done: Nemotron repair on apb_timer (full + weak_ablation)
Files: results/q2_nvidia (new). Commands: for j in full, weak_ablation: python -m veriloop repair-run designs/apb_timer --model nvidia:nvidia/nemotron-3-ultra-550b-a55b --judge $j --max-tokens 20000 --out results\q2_nvidia; python -m veriloop repair-report results\q2_nvidia.
Outcome: full judge 11/14 solved lower bound = 79% [52-92%]; upper bound 11/11 = 100% [74-100%] (3 case-runs TRUNCATED at 20000: RB_APB_4, RB_APB_5, RB_APB_8, all hidden reasoning; infrastructure, not retried per plan). Weak judge 10/10 = 100% [72-100%]. PLAUSIBLE_INCORRECT 0, visible fail 0. Finished replies: median 5684 hidden-reasoning tokens, max 15529.
Compare with C1 (gpt-oss): same lower bound 11/14; gpt-oss failed RB_APB_1, 3, 5 on the merits; Nemotron solved every case it finished but ran out of budget on 3. Not a ranking: one run per case.

### 2026-11-24 11:48 IST: RESUME section 11 (APB) drafted for the reviewer
Files: docs/RESUME.md (section 11 appended; sections 1-10 untouched). No new commands; numbers copied from the committed folders A1-C2. Not re-verified: the repair-run Cerebras spend (said so in 11.4) and the reference-properties/testbench kill rates (from the A1 report). The "route D helps gpt-oss ~7 points, Nemotron ~2" line is arithmetic on the pooled rows.

### 2026-11-26 20:31 IST: helper-cap sensitivity tool added and started; section 11 fixes 3 and 4 applied
Files: veriloop/helper_cap.py (new), veriloop/__main__.py (subcommand helper-cap), tests/test_helper_cap.py (2 tests), docs/RESUME.md (11.2 union of k; 11.4 kill-limit wording).
Commands: python -m pytest -q tests/test_helper_cap.py tests/test_cli_imports.py -> 3 passed. Started: python -m veriloop helper-cap results\1123-213337_campaign results\1124-000551_campaign --cap 8 (offline, no API; running).
Design: the cap is enforced only by the gate (gen_sva._gate); formal and the monitor compiler accept any number of helpers, so the tool raises gen_sva.MAX_HELPERS only inside a context manager for the re-gate (the test checks it is back to 4). The grammar is NOT changed.
Drop tally (gate_dropped after fixes, from the campaign gens): gpt-oss: helper itself over the cap 6, property reads an over-cap helper 10, $past of an expression 7, undeclared names (SEQ, BOOL) 4; affected samples s1 (2 helpers, 0 props), s5 (4 helpers, 10 props). Nemotron: over the cap 7, reads an over-cap helper 15, $past 2, too many alternatives 1; affected s2 (2 helpers, 0 props), s6 (2, 2), s7 (3, 13). First-try gate rejections per sample: gpt-oss 13,15,24,10,0,12,16,13; Nemotron 6,2,13,11,0,(s5 truncated),8,18.
Note for the reviewer: the internal-register names in the drops (ctrl_reg, last_status, prev_timer_value, ...) are the model's own OVER-CAP HELPERS, not RTL internals; only gpt-oss s6's 4 drops are truly undeclared names.
Union of k verified from the v3_summary folders: gpt-oss A 14/43, D 24/43; Nemotron A 34/43, D 34/43 (matches the reviewer).

### 2026-11-26 20:38 IST: helper-cap run 1 crashed (duplicate label); fixed and restarted
First run (results/1126-203110_helpercap, not committed, deleted) failed with "duplicate property label 'a_r8_irq_asserted'" building the Nemotron kill matrix: Nemotron s7's dropped draft of a_r8_irq_asserted reused a label the gate accepted later in a fix round. Fix in veriloop/helper_cap.py: a recovered item whose label is already accepted is reported as "superseded" and not added (the accepted version is already in route A). tests/test_helper_cap.py: 2 passed. Partial numbers seen before the crash (gpt-oss s5: 5 re-gated OK, 3 covers kept, 0 asserts) will be re-produced by the rerun.

### 2026-11-26 21:41 IST: helper-cap run 2 unusable (two problems); fixed, run 3 started
Run 2 (results/1126-203829_helpercap, not committed, deleted) finished but: (1) my bug: the second kill matrix also re-ran gpt-oss s5 (rows filtered by design, not by source campaign); (2) Nemotron s6/s7 columns had 15-24 INVALID mutants, also in the plain route-A column (the campaign had 0): SymbiYosys "Can't open output file ../model/design_prep.il" = the Windows 260-character path limit (run label 'helpercap_cerebras_gpt-oss-120b' + detector 'nvidia_nvidia_nemotron-3-ultra-550b-a55b_s6+cap8' + long property names; 253 chars before the deepest file). A tool error, correctly INVALID, not a model failure, but it voids the numbers.
Fix (veriloop/helper_cap.py): rows filtered by source; kill-matrix label 'hcap' and detector names r0/r0c... (mapped back in results.json 'kill_columns'). Tests 2 passed. Valid from run 2 (golden side, no kill matrix): gpt-oss s5 re-gated 5, kept 3 covers, 2 asserts FAILED; Nemotron s6 re-gated 2, kept 2 asserts; s7 re-gated 8 (+1 superseded), kept 1 cover, 7 asserts FAILED; gpt-oss s1 and Nemotron s2: over-cap helpers had no dependent properties (s1's 2 helper names were accepted later with other definitions).
Open question for the reviewer: other kill matrices with long labels could hit the same limit; the campaign/split/route-D matrices for APB show 0 INVALID, so none of the reported numbers are affected.

### 2026-11-26 17:38 IST: helper-cap run 3 finished but unusable (cut texts); fixed, run 4 started
- Run 3 (`results/1126-214130_helpercap`, deleted, never committed) finished with 0 INVALID in every kill-matrix column and route-A columns equal to the
  recorded scores (gpt-oss s5 3/43, Nemotron s6 29/43, s7 21/43). But `gen_sva` stores each `gate_dropped` text cut to 300 characters
  (`gen_sva.py:278`), so long dropped properties were re-gated from cut text and rejected as "unbalanced parentheses" (gpt-oss s5 5 items, Nemotron s7 4).
- Fix: `veriloop/helper_cap.py` `full_texts()` restores each cut text by prefix match against the newest `response_<k>.txt` in the sample's run folder.
  Checked on both campaigns: 19 cut texts, 19 restored, 0 missing. New test in `tests/test_helper_cap.py` (3 passed).
- Run 4 started: `python -m veriloop helper-cap results\1123-213337_campaign results\1124-000551_campaign --cap 8 *> apb_hcap.log`.
- RESUME 11.2 gained the gate paragraph (item 1) and a sensitivity bullet written from run 3; it will be rewritten from run 4's numbers.

### 2026-11-27 11:40 IST: run 4 interrupted by the power outage; tool fix ("not computed"); run 5 started
- **Correction:** the entry headed "2026-11-26 17:38 IST" was written at about 23:08 IST on 11-26 (Git Bash's `date` gave UTC). From now on the time is
  read with PowerShell `Get-Date` (the machine clock, IST).
- Run 4 (`results/1126-230808_helpercap`, started 23:08 IST 11-26, never committed) was cut off by the power outage: the Nemotron kill matrix
  (`runs/apb_timer/1126-231009_hcap`) stopped at 21 of 43 mutants, yet report.md printed s6 "with cap 8: 29/43" (the recorded route-A value).
  Deleted, with both its `runs/apb_timer/1126-23*_hcap` folders and `apb_hcap.log`.
- Tool fix (reviewer item 1), `veriloop/helper_cap.py`: new `scores()`; a sample with recovered properties but no computed matrix prints
  "not computed" in both held-out columns, and the pooled line pools only samples with both scores and names the missing ones. On run 4's
  results.json it prints s6/s7 "not computed" and "Nemotron (5 of 7 samples) ... NOT COMPUTED: s6, s7". Test added:
  `python -m pytest -q tests/test_helper_cap.py` -> 4 passed.
- Run 5 started, alone on the machine: `python -m veriloop helper-cap results\1123-213337_campaign results\1124-000551_campaign --cap 8 *> apb_hcap.log`.

### 2026-11-27 15:22 IST: run 5 done; seals and full tests pass; .gitattributes; RESUME 11.2; HISTORY
- Run 5: `results/1127-114001_helpercap`, both kill matrices complete (`kill_matrix.json` present), 0 INVALID; route-A columns equal the recorded scores.
  Re-gated OK 24 (gpt-oss 10, Nemotron 14), proven 6 (gpt-oss 3 covers; Nemotron 2 asserts + 1 cover), FAILED 16, vacuous 2; still rejected: 3 helpers whose
  names the model re-used for helpers accepted earlier (gpt-oss s1 2, s5 1); superseded 1 (Nemotron s7). Held-out with cap 8: gpt-oss 79/344, Nemotron 147/301,
  both unchanged. Cut texts restored: all; not restored: 0.
- Why run 3 showed Nemotron s6 30/43: mutant AOR_001_L60 was killed in run 3's cap column by the route-A property a_r7_autoreload_count in 592 s
  (limit 600 s); in run 5 the same check went past the limit and fell back (SURVIVED). The same near-limit wobble as 147/148; the 2 recovered asserts kill
  no held-out mutant in either run.
- .gitattributes: `*.py text eol=lf` (reviewer item 4). All 68 .py files were already stored LF (`git ls-files --eol`); git status shows no new changes.
  Seal check (scratch verify_seals.py: manifests x4, verify_frozen, verify_plan, assumptions): working tree 0 broken. Fresh-clone check after the commit.
- `python -m pytest -q` -> 269 passed, 0 failed, but it took 85 min (usually ~4 min); cause not looked into (run alone, right after the helper-cap run).
- RESUME 11.2: sensitivity bullet rewritten from run 5. results/HISTORY.md: 2026-11-27 entry (tool, path limit, .gitattributes). ITERATIONS: entry added.

### 2026-11-27 15:23 IST: committed b3dc460; fresh-clone seal check 0 broken
- `git commit` b3dc460: .gitattributes, veriloop/helper_cap.py, veriloop/__main__.py, tests/test_helper_cap.py, docs/RESUME.md, docs/WORKLOG.md,
  docs/ITERATIONS.md, results/HISTORY.md, results/1127-114001_helpercap. NEXT_STEPS/V2_SPEC/V3_SPEC not staged.
- Fresh clone of b3dc460 (scratchpad, deleted after): verify_seals.py -> 0 broken (4 designs). apb_hcap.log deleted.
- Section 11 is ready for the reviewer's final read (11.2: gate paragraph, union of k, sensitivity from run 5; 11.4: PDR-limit wording).

### 2026-11-28 15:26 IST: RESUME section 11 FROZEN (commit d4556ca, tag v2.0)
- docs/RESUME.md: section 11 header "FROZEN, 2026-11-28, commit `b3dc460`", status paragraph rewritten (no number changed). results/HISTORY.md: 2026-11-28 freeze entry.
- `git commit` d4556ca; `git tag -a v2.0 -m "Frozen v1 + v2 + APB results (docs/RESUME.md sections 1-11)"` on d4556ca. Not pushed.
- Next: the documentation pass (README, ARCHITECTURE, STUDY_GUIDE); not committed until the reviewer reads them.

### 2026-11-28 15:29 IST: documentation pass drafted (README, ARCHITECTURE, STUDY_GUIDE); NOT committed, waiting for the reviewer
- README.md rewritten: what the project is, the four designs, the judge, the three experiments (SVA routes A/D/split, B pointer; repair;
  full/weak judges), headline numbers with folders (all read from RESUME sections 1-11), reproduce commands (taken from the commands
  actually run in this log), what is NOT claimed. Test count 269.
- docs/ARCHITECTURE.md rewritten: one data-flow diagram (SVA and repair paths) plus sections for grammar v5 (ranges, helpers, cap 4),
  sealed assumptions, term splitting, spec examples + example oracle + route D, repair, cassettes/typed errors/truncation bounds,
  network-wait guard, spend ledger, rate pacing, path-limit note. Removed the stale AXI benchmark row and "Vivado untested".
- docs/STUDY_GUIDE.md rewritten: top-down order (judge -> SVA compiler -> formal -> mutation -> LLM routes -> repair -> results),
  15 interview questions with 3-5 line answers and file/folder pointers, honest-weaknesses section.
- Checked: every function in the code-reading map exists; every results folder cited exists; key names, --judge choices,
  route-D and fix-round defaults, RANDOM_FILLS = 4 (so 6 fills) read from the code. No code changed; no tests run.

### 2026-11-29 16:23 IST: reviewer's 4 documentation fixes (2026-11-29 16:30) applied; docs committed
- README: reference kills written per design in table order ("25/25 (uart_tx), 12/12 (rr_arbiter) and 41/43 (apb_timer)");
  weak-judge line now lists all four counts (Gemma 4/20, gpt-oss Groq 0/18, gpt-oss Cerebras 1/20, Nemotron 0/20), as in RESUME 10.2.
- STUDY_GUIDE part 0: pitch says "accepted wrong fixes (4 of 20 for one model) where the full one accepted none" (no percentage).
- STUDY_GUIDE part 2: helper example checked with the gate (`gen_sva._gate`, grammar v5, apb_timer ports) together with an assert
  that reads it, `(psel && penable && !pwrite && paddr == 4'h0) |-> (prdata == last_load)`: helper accepted, assert accepted, 0 rejected.
  Text now says "both accepted by the gate". Gate only; not golden-checked (the example illustrates the syntax).
- Commit: README.md, docs/ARCHITECTURE.md, docs/STUDY_GUIDE.md, docs/WORKLOG.md in one commit after the tag; tag v2.0 not moved; not pushed.
  Build phase done per the reviewer: no new experiments unless the owner asks.

### 2026-11-29 17:56 IST: tidy-up T0, baseline recorded before any code change
- Outputs kept outside the repo in the session scratchpad, folder `tidy/T0/` (pytest.txt, seals.txt, rescore.log, 1129-165249_rescore/).
- (a) `python -m pytest -q -p no:cacheprovider` (tools loaded): 269 passed, 13 warnings (third-party DeprecationWarnings), 63 min wall time.
- (b) `python verify_seals.py <repo>` (4 designs): BROKEN SEALS: 0.
- (c) `python -m veriloop rescore results/1123-213337_campaign`: apb_timer | cerebras:gpt-oss-120b | 79/344 = 23% [95% CI 19-28%] | 8, as frozen.
  The new folder `results/1129-165249_rescore` was moved out of the repo to the scratchpad (git status clean of it).
- `helper-cap` has no `--no-kill` flag (it always recomputes kill matrices), so per the reviewer only the rescore is the offline reproduction.

### 2026-11-29 17:58 IST: tidy-up T1, MIT licence and repo-local author name
- Added `LICENSE` (MIT, "Copyright (c) 2026 Shreyanshu Salil Jha").
- `git config user.name "Shreyanshu Salil Jha"` (this repo only; e-mail unchanged). Old commits not touched.

### 2026-11-29 18:01 IST: tidy-up T2, pyproject.toml
- New `pyproject.toml`: name veriloop, version 2.0.0, description = README tagline, requires-python >=3.12 (CI runs 3.12,
  owner 3.15), licence MIT, dependencies copied from requirements.txt (kept), package `veriloop`;
  `[tool.pytest.ini_options] testpaths = ["tests"]`; ruff line-length 120, target py312, select E F W I.
- Checked: TOML parses; `python -m pytest --collect-only -q` collects 269 tests (same as T0).

### 2026-11-29 18:49 IST: tidy-up T3, ruff format commit (logged here because T3's commit holds only the formatting)
- `pip install ruff` (ruff 0.17.6); `ruff format veriloop tests`: 69 files reformatted, 1 unchanged.
- Proof of no behaviour change: the syntax tree (`ast.dump`, which includes every string and docstring) of each of the 69
  files is identical before and after (script in the session scratchpad, `astcmp.py`): 0 differences.
- Commit `6e66620d738621f715d4f42a0df740bb535e0632` "style: ruff format (no behaviour change)", formatting only.
- `python -m pytest -q -p no:cacheprovider` (tools loaded, alone on the machine): 269 passed, same as T0 (23 min).

### 2026-11-29 18:49 IST: tidy-up T4, lint commit
- `ruff check veriloop tests --fix` (safe fixes only): 31 fixed in 22 files: 21 import blocks sorted (I001), 9 unused imports
  removed (F401: tests `_request_key`, `tempfile`, `ProviderError`, `BOUNDED`, `itertools`; veriloop `campaign.wilson`,
  `gen_sva.PROVEN`, `helper_cap._is_helper_item`, `killaudit.sys`; checked first that no module or test reads any of them
  through the importing module), 1 f-string without placeholders made a plain string (F541, `mutate.py`, same value).
- By hand: F841, the unused `msgs` list in `tests/test_campaign_offline.py` (removed). No E711/E712 or bare `except:` found.
- Not fixed (not on the reviewer's by-hand list and not purely mechanical; fixing them would edit code or prompt text):
  E501 line too long 205 (long strings and comments the formatter cannot split; most in helper_cap, assumptions,
  repair_report, v3_summary, union, route_d_driver), E741 ambiguous name such as `l` 25, E731 lambda assigned to a name 6.
  **Judgment call for the reviewer:** instead of 236 per-line `# noqa` comments, these three rules are set aside in
  `pyproject.toml` (`[tool.ruff.lint] ignore = ["E501", "E731", "E741"]`, with a comment). `ruff check veriloop tests`:
  All checks passed; `ruff format --check veriloop tests`: 70 files already formatted.
- Syntax-tree compare against T3: 18 of 22 files differ only by the import changes above; string constants identical except
  the 4 strings of the removed `msgs` line.
- `.git-blame-ignore-revs` added with the T3 hash (and a comment line).
- `python -m pytest -q -p no:cacheprovider`: 269 passed, same as T0 (27.5 min).

### 2026-11-29 18:53 IST: tidy-up T5, module docstrings
- Survey (`ast.get_docstring` on every `veriloop/*.py`): only `veriloop/__init__.py` had none (the file was empty); added
  a one-line docstring. No other docstring changed except the two below; no code changed.
- `veriloop/route_c.py`, `veriloop/distinguish.py`: added after the first docstring line "Built and tested; not used for any
  reported number (route C was dropped, see results/HISTORY.md)" (HISTORY 2026-11-20 records the drop).
- README Repository section: the same note for route_c and distinguish.
- Checks: `ruff check` clean, `ruff format --check` clean; `python -m pytest -q tests/test_cli_imports.py tests/test_distinguish.py`:
  6 passed. (`__main__` uses its own `__doc__` for the help text; that docstring is unchanged.) Full suite runs in T9.

### 2026-11-29 18:55 IST: tidy-up T6, .gitignore consistent with the tracked runs files
- `runs/` became `runs/*` plus `!runs/uart_tx/`, `runs/uart_tx/*`, `!runs/uart_tx/*_killaudit600/`, and
  `runs/uart_tx/*_killaudit600/mutants/` (each of those five folders also holds a local `mutants/` folder, never committed).
  A comment line says why. (Git cannot re-include files below an ignored folder, so `runs/` itself had to become `runs/*`.)
- `git check-ignore -v`: a tracked `kill_matrix.json` is not ignored (also with `--no-index`); `.../mutants/x`, `runs/fifo/x`
  and `runs/uart_tx/1117-000000_campaign/x` are ignored by the expected lines. `git status --untracked-files=all runs`: 0 entries.
- `ledger/` holds only `spend_cerebras.jsonl` (tracked); no lock file exists, so no ledger rule was added.

### 2026-11-29 19:02 IST: T6 correction, nested runs/ folders were un-ignored by d16e3d0
- Mistake in T6: the old line `runs/` (no leading slash) matched a `runs` folder at ANY depth; `runs/*` only matches the
  top level, so 16 local `results/<folder>/runs/` scratch folders showed up as untracked (seen in `git status` at T7; none was
  added or committed). Fix: one more line `*/**/runs/` (every `runs` folder below the top level), with a comment.
- Checked: `git status --short` again shows only the untracked docs (as before T6); `git check-ignore -v`
  `results/1118-153225_split/runs/x` is ignored by the new line; the tracked kill_matrix files are still not ignored;
  no tracked file lies in a nested runs/ folder (0).

### 2026-11-29 19:04 IST: tidy-up T7, indexes for a visitor; reviewer's documents committed
- `results/README.md`: one table row per committed results folder (75, from `git ls-files results`), what it is, and the
  RESUME section(s) citing it by full name or by its timestamp alone (RESUME cites four campaigns that way), else
  "superseded (HISTORY <date>)" or "not cited"; plus the 4 top-level files. 39 folders cited; 1 superseded
  (`1115-102503_pilot`, INVALID per HISTORY 2026-11-15); 35 not cited (inputs, audits, renders, intermediate runs).
  Generator: `mkresindex.py` in the session scratchpad (not committed). Read by eye; two false matches found and fixed in the
  generator before writing: `1124-100155_indicators` shared its timestamp with the cited `1124-100155_v3_summary`, and
  `q1_combined` matched inside `q1_combined_v2` (RESUME cites both files, checked by hand). Descriptions come from each
  report's header (model, arm, grammar, spec) and the HISTORY/ITERATIONS lines that name the folder.
- `docs/README.md`: one line per document in the reviewer's two groups. Two documents the ruling did not name were added to
  "How it was built": `E_GATE.md` (review gate E plan for the v2 campaign) and `ROADMAP.md` (milestone table); also
  `results/HISTORY.md` and a link to `results/README.md`. Every link checked to exist.
- `docs/NEXT_STEPS.md`, `docs/V2_SPEC.md`, `docs/V3_SPEC.md` committed as they are (not edited).

### 2026-11-29 19:08 IST: tidy-up T8, CI runs ruff and judges apb_timer
- `.github/workflows/ci.yml`: before pytest, `pip install ruff==0.17.6` then a step running `ruff check veriloop tests` and
  `ruff format --check veriloop tests`. Pinned to the version that made the format commit (the ruling said `pip install
  ruff`; pinning keeps a newer ruff from failing CI on layout alone; noted for the reviewer).
- apb_timer added to the "judges on every benchmark" loop. Measured here, alone on the machine, the loop's two commands:
  apb_timer `check` 0.6 s + `sim --seed 7` 5.3 s (both exit 0); uart_tx for comparison 0.7 s + 2.2 s. A comment in the file
  gives the measured time. pytest here took 23-63 min (T0, T3, T4); CI time on ubuntu is not known.
- YAML parses (PyYAML, 7 steps). **CI cannot be shown green until the owner pushes**; not run on GitHub.

### 2026-11-30 15:51 IST: reviewer's 2026-11-30 16:00 additions to T9-T10, part 1 (stray folder, CI time limit)
- **Corrections to 11-29 entries.** (1) The times on the three entries "19:02 IST" (T6 correction), "19:04 IST" (T7) and
  "19:08 IST" (T8) were written without reading the clock; Git Bash `date` read 18:56 IST right after the T8 commit, so all
  three happened between about 18:53 and 18:56. Times are read from the clock before each entry from now on.
  (2) The T8 entry says the CI file has "7 steps"; PyYAML counts 8.
- **The interrupted T9 run (2026-11-29, started 18:56).** One PowerShell job ran: seal check -> BROKEN SEALS: 0; then
  `python -m veriloop rescore results/1123-213337_campaign` -> exit 0, folder `results/1129-185700_rescore` (79/344 = 23%
  [19-28%], as frozen); then the full pytest, which stopped at 26% (job exit code 4; cause not known, the session ended).
  That rescore folder is the stray folder the reviewer found: moved out of the repo to the scratchpad
  (`tidy/T9_interrupted/`, with that run's seals.txt, rescore.log and partial pytest.txt). T9 is redone in full below.
- `.github/workflows/ci.yml`: `timeout-minutes` 45 -> 120, with a comment giving the local pytest times (23-63 min). No test
  marked or skipped. YAML parses; timeout reads 120.

### 2026-11-30 16:17 IST: tidy-up T9 (same results after) and T10 (secret and privacy scan); committed, not pushed
- **T9 command** (one PowerShell job, tools loaded, alone on the machine, 15:51-16:16): `python verify_seals.py .`;
  `python -m veriloop rescore results/1123-213337_campaign`; `python -m pytest -q -p no:cacheprovider --durations=20`.
  Outputs in the session scratchpad, `tidy/T9/`.
- (a) pytest: **269 passed**, 13 warnings, 24.3 min (T0: 269 passed). (b) **BROKEN SEALS: 0** (T0: 0).
- (c) rescore: 79/344 = 23% [95% CI 19-28%], n = 8, as frozen. The new folder `results/1130-155143_rescore` was moved to
  the scratchpad. `diff -r` of T0's `1129-165249_rescore` against T9's `1130-155143_rescore`: **no output, exit 0** (10 files
  each, byte-identical). The interrupted 11-29 run's folder `1129-185700_rescore` is byte-identical to T0's too.
  Console logs (`rescore.log`): two lines differ, the folder name (a timestamp) and a byte-order mark at the start of the T9
  log (PowerShell's `*>` redirection writes it; not program output):
  ```
  1c1
  < # LLM campaign
  ---
  > ﻿# LLM campaign
  42c42
  < results: ...\results\1129-165249_rescore
  ---
  > results: ...\results\1130-155143_rescore
  ```
- Proof kept from T3: the format commit `6e66620` left the syntax tree of all 69 reformatted files identical (0 differences,
  strings and docstrings included); T4's tree changes were only the listed import edits, one f-string -> plain string with
  the same value, and the removed unused test variable.
- **The 20 slowest tests** (`--durations=20`; 7 tests over 1 min account for 17 of the 24 min):
  ```
  230.85s tests/test_campaign_offline.py::test_resume_retry_failed_regenerates_only_infra_failures
  208.11s tests/test_repair_judges.py::test_difference_only_through_reset_is_graded_reset_only
  175.62s tests/test_route_d_driver.py::test_driver_scores_route_a_and_route_d_and_resumes
  126.41s tests/test_route_c_driver.py::test_driver_refines_ok_samples_scores_a_and_c_and_reports_route_b_beside_them
   97.31s tests/test_campaign_offline.py::test_campaign_end_to_end_with_scripted_model
   94.33s tests/test_llm_pipelines.py::test_campaign_arm_label_grammar_prompt_version_and_dev_check_are_recorded
   87.58s tests/test_llm_pipelines.py::test_campaign_survives_a_crashing_model_and_resumes
   33.50s tests/test_distinguish.py::test_route_c_adds_a_killing_property_drops_a_golden_failure_and_never_shows_heldout
   30.14s tests/test_distinguish.py::test_route_c_infrastructure_failure_is_not_a_model_failure
   29.90s tests/test_llm_pipelines.py::test_repair_loop_guard_then_visible_fail_then_correct
   29.69s tests/test_repair_retries.py::test_a_case_that_ended_on_infrastructure_can_be_retried_without_losing_the_old_evidence
   23.06s tests/test_repair_retries.py::test_a_relative_output_folder_still_gets_real_testbench_verdicts
   22.14s tests/test_repair_retries.py::test_run_cases_checkpoints_resumes_and_refuses_cases_the_judge_does_not_fail
   19.08s tests/test_assumptions.py::test_an_assumption_turns_a_failing_property_into_a_proven_one
   18.46s tests/test_repair_retries.py::test_retry_requests_are_standalone_and_do_not_grow
   15.11s tests/test_judges_fifo.py::test_golden_formal
   12.47s tests/test_repair_judges.py::test_full_judge_rejects_the_same_wrong_fix
   11.32s tests/test_mutation_and_equiv.py::test_equivalence_reference_vs_itself_and_a_bug
   10.50s tests/test_repair_judges.py::test_weak_judge_accepts_a_wrong_fix_that_equivalence_rejects
   10.44s tests/test_judges_fifo.py::test_mutants_caught_by_both_judges[m2_write_when_full-expect_formal1]
  ```
  No test marked or skipped.
- **T10 scan.** `git log -p --all --no-color` (124 commits, 32.5 MB) searched with a fixed-string count per pattern:
  `gsk_` 3, `nvapi-` 9, `csk-` 2, `sk-` 17, `Bearer ` 7, `api_key=` 1 lines. Each line read (with any token after the prefix
  masked): all are mentions, none a key. They are scan descriptions in docs, fake test keys (`nvapi-x`, `sk-secret-123`,
  `csk-test-key-not-real`, `Bearer test-key-not-real`), the code line `f"Bearer {key}"`, and the option `--reask-fix`
  (contains `sk-`). Lines where the prefix is followed by 20 or more key characters: **0**.
- E-mail addresses: author/committer fields hold only the BITS address (248 = 124 commits x 2; kept, owner's decision).
  In content: `noreply@anthropic.com` (co-author lines), `claire@yosyshq.com` (Yosys's copyright banner inside committed tool
  logs under `results/1123-185427_assumptions_apb_timer/formal/`), and pytest decorators the regex caught. The BITS domain
  appears once in file content (WORKLOG, as the campus network's DNS suffix, not an address). **Personal (non-BITS) e-mail: 0.**
- Cassettes: 53 tracked cassette files, **0** contain `Authorization` (case-insensitive). The only tracked files with an
  Authorization header are `veriloop/llm.py` (builds it from the environment) and `tests/test_network_guard.py` (fake key).
- Commit: `.github/workflows/ci.yml` (timeout 120), `docs/WORKLOG.md`, and the reviewer's current `docs/NEXT_STEPS.md` as it
  is (not edited; +15 lines from the reviewer). **Not pushed.** The only branch is `master`; the ruling's push command says
  `main` (`git push -u origin main`): the owner must either push `master` or rename it first (`git branch -m master main`).
  Tag `v2.0` is still on `d4556ca`; `git push --tags` publishes it. CI is not yet shown green (needs the push).

### 2026-12-01 17:24 IST: onboarding guide docs/ADDING_A_DESIGN.md, proven on examples/updown_counter (reviewer 2026-12-01 17:20, E1-E5)
- **E1 checks first.** `load_design` takes any folder (`veriloop/design.py`), so the single-design commands (`check`, `sim`,
  `formal`, `mutants`, `killmatrix`, `gen-sva`, `spec-examples`, `assumptions-check`, `bugs-check`, `repair-plan`) accept
  `examples/updown_counter`. Nothing globs `designs/`; `campaign`, `baseline`, `route-c`, `helper-cap`, `golden-reference`
  and the audits use fixed name lists (`campaign.DESIGNS`, `audit.golden_reference` defaults) or `ROOT/designs/<name>`, so
  they cannot pick the example up (and cannot take it: written in the guide, no code changed). CI loops name designs
  explicitly. Run folders go to `runs/updown_counter/` (ignored by `runs/*`).
- **E1 files (new, `examples/`):** `updown_counter/` with `rtl/updown_counter.sv` (31 lines; priority reset > load > en;
  registered `wrap`), `spec.md` (R1-R5, apb_timer's style), `design.json`, `tb/updown_counter_tb.sv` (model from the spec,
  nonce/VL_RESULT protocol copied from apb_timer's testbench, 20,000 cycles, coverage floor, min_checks 1000),
  `props/updown_counter.props` (7 asserts, 1 helper `last_load`, 3 covers; `$past` in 6 asserts), `props/gate_demo.props`
  (1 good item, 1 `assume`, 4 the gate rejects), `mutation/manifest.json` (built by the tool); `examples/gate_check.py`
  (calls `gen_sva._gate` with grammar v5; there is no CLI command for the gate). No assumptions, bugs or repair plan.
- **E2 commands and real outputs** (tools loaded, alone on the machine; outputs in the session scratchpad, `e2/`):
  `python -m veriloop check examples/updown_counter` -> ACCEPTED: 10 properties.
  `python -m veriloop sim examples/updown_counter --seed 7` -> PASS (40004 checks, 0 errors, 0 property failures), covers_hit
  c_wrap_down, c_wrap_up (not c_load_over_count); VL_STATS wrap_up=241 wrap_down=366 loads=918 resets=241.
  `python -m veriloop formal examples/updown_counter` -> 7 asserts PROVEN (k-induction, depth 10), 7 vacuity + 3 covers REACHED; 10 s.
  `python -m veriloop mutants examples/updown_counter --build` -> VALID 23 (dev 10, held-out 13), STILLBORN 2, EQUIVALENT 0;
  held-out seal 0444210d166883c9...; 26 s. `--show` lists them.
  `python -m veriloop killmatrix examples/updown_counter --split heldout` -> tb 13/13 = 100% [77-100%], ref_props 13/13 =
  100% [77-100%], combined 13/13; 0 invalid, 0 PDR fall-backs; 36 s.
  `python -m examples.gate_check examples/updown_counter <props>` -> reference: 10 accepted, 1 helper, 0 rejected;
  demo: 2 accepted (g_ok, g_assume), 4 rejected (unbounded range, internal signal, `##` inside a boolean, ##70 > 64).
- **Findings that became pitfalls** (each tested, not only read from code):
  (1) **Line endings.** The Write tool made every file CRLF on disk; the first manifest (built 17:17) sealed the CRLF RTL hash,
  which a fresh clone (LF, `.gitattributes`) would not match. Converted all example files to LF, deleted that uncommitted
  manifest, re-ran the whole E2 sequence (17:19-17:21): identical results and identical held-out seal; the new manifest's
  `reference_sha256` (9611786c8055d77c...) equals the LF file's hash. The first run's logs are kept in `e2/pre_lf/`.
  (2) On a scratch copy: a second `--build` refuses ("a sealed manifest is never regenerated silently"); one comment line
  appended to the RTL -> "reference RTL changed since the manifest was sealed". Both are Python tracebacks.
  (3) `gen-sva` defaults to `--grammar v4`. (4) A cover not hit in simulation does not fail `sim`. (5) `killmatrix --split
  heldout` also prints a "Split: all" table repeating held-out. (6) `python examples/gate_check.py` -> "No module named
  'veriloop'"; run as `python -m examples.gate_check`. (7) **My mistake, caught by a test:** I believed the `$past(rst_n)`
  guard was needed; formal and sim with and without it both pass (PROVEN / 0 failures), because VeriLoop's `disable iff`
  skips any attempt whose `$past` window touches reset (sva_subset.py docstring). The guards stay (they keep the meaning in
  standard SVA) and the props comment says exactly that. (8) The model gate ACCEPTS an `assume`; it is removed one step later
  (`gen_sva._classify`, recorded as "assume properties are not accepted from the model"). The guide says that, not "refused
  by the gate". (9) `ABLATIONS` in `repair_plan.py` is keyed by design name: the weak judge for a new design needs one code
  line (written in the guide's L3 outline; not done).
- **E3** `docs/ADDING_A_DESIGN.md`: sections 1-7 as ruled (limits, levels L1-L3, layout and every design.json field,
  testbench contract, steps 5.1-5.7 with the outputs above, L3 outline pointing at apb_timer's files, "not re-run for the
  counter", model call marked "needs an API key; not run in this guide", pitfalls). Not run: `gen-sva` (no API calls),
  any L3 command.
- **E4** README: a sentence under Reproduce, `examples/` in the repository tree, ADDING_A_DESIGN in the docs line;
  docs/README.md: one line.
- **E5** `ruff check veriloop tests examples`: All checks passed; `ruff format --check veriloop tests examples`: 72 files
  already formatted. No file under veriloop/ or tests/ changed. `python -m pytest -q -p no:cacheprovider tests/test_cli_imports.py
  tests/test_gate_corpus.py tests/test_v5_grammar.py tests/test_spec_examples.py tests/test_assumptions.py
  tests/test_judges_fifo.py tests/test_mutation_and_equiv.py`: 96 passed (1.8 min). designs/, results/, seals, RESUME untouched.
- Commit: guide, example, README lines, WORKLOG, ITERATIONS, and the reviewer's NEXT_STEPS.md as it is. Not pushed.

### 2026-12-01 17:27 IST: fresh-clone check of the example; diagnosis of the owner's first CI run (no fix made)
- Commit `eac3d27` (guide + example). Fresh clone of the repo (`git clone . <temp>`), then
  `python -m veriloop mutants examples/updown_counter --show`: exit 0, held-out seal 0444210d166883c9... (the LF seal holds).
  The committed RTL blob hashes to 9611786c8055d77c..., the manifest's `reference_sha256`.
- `ci_failure.txt` appeared untracked in the repository root (from the owner; left as it is, not committed). It is the log of
  the GitHub CI pytest step: **268 passed, 1 failed in 11.5 min** (Python 3.12.16, ubuntu). Failing test:
  `tests/test_indicators.py::test_indicators_on_recorded_e2_folder_skip_route_b_and_use_listed_mutants`,
  FileNotFoundError on `C:\Users\...\runs\rr_arbiter\1118-101626_campaign_dev/kill_matrix.json`.
- Cause (read-only check): the test reads the committed `results/1118-101140_campaign/results.json`, whose
  `kill_matrix_dev` entries are absolute Windows paths into `runs/` (`indicators._dev_matrix_paths`). `runs/` is not committed
  (`git ls-files runs/rr_arbiter`: 0 files), so the test can pass only on the owner's machine. Not a behaviour change from
  the tidy-up: it would have failed on any other machine before too.
- **Not fixed; needs the reviewer.** Options I see, none taken: (a) commit the two dev matrices the test needs under
  `runs/` (as was done for the five killaudit600 matrices) plus a path fallback in `indicators.py` that maps a recorded
  absolute `...\runs\...` path to `ROOT/runs/...`; (b) a test fixture with a small copied matrix; (c) skip when the matrix is
  absent (the 11-30 ruling said not to skip tests). `results/` is not edited in any option. Other indicator/route-D tests
  may read recorded paths the same way; CI shows only this one failing.
- CI time: the full suite took 11.5 min on GitHub (local: 23-63 min), well under the 120-min limit set on 11-30.

### 2026-12-01 17:26 IST: correction
- The entry above says 17:27 IST; the clock read 17:25 when it was written (time read in parallel, not first). No other change.

### 2026-12-01 17:53 IST: CI FIX FIRST (reviewer 2026-12-01 17:35): recorded kill matrices read portably; full suite on a fresh clone
- **Step 1, findings (read-only).** Tracked kill matrices before the fix: only the 10 killaudit600 files
  (`runs/uart_tx/*_killaudit600/kill_matrix.{json,md}`); no copy of the two the test needs anywhere. The test reads
  `results/1118-101140_campaign/results.json` -> `indicators._dev_matrix_paths` -> two absolute Windows paths:
  `runs\rr_arbiter\1118-101626_campaign_dev` (kill_matrix.json 24,420 bytes) and `runs\uart_tx\1118-105642_campaign_dev`
  (37,475 bytes); each local folder holds kill_matrix.json, kill_matrix.md and a `mutants/` folder. Only
  `tests/test_indicators.py` reads committed results data. Recorded absolute paths: 80 committed `results/*/results.json`
  files contain one (`C:\Users\...` or the v1 `/home/claude/...`). Offline tools that open a recorded run path, NOT changed
  (listed per the ruling): `union._load_matrix` (union-report), `v3_summary` (kill matrices), `helper_cap` (`run_dir`,
  responses), `split_rescore` (`run_dir`), `route_d` / `route_d_driver` (`gated.props`), `audit` (repair attempts),
  `__main__ killmatrix` (its own fresh run, fine). They work on the owner's machine and would need the same fallback (and
  the data) elsewhere. No source file in veriloop/, tests/, examples/ or .github/ holds an absolute path (only untracked
  `__pycache__` files match).
- **Step 2, code.** `veriloop/evidence.py`: new `resolve_recorded(path, runs_root=None)`: the recorded path if it exists,
  else `<repo>/runs/<design>/<folder>` from its last two parts (splitting on both `\` and `/`, so a Windows path also
  resolves on Linux), else the recorded path unchanged. `veriloop/indicators.py:55` uses it. No committed results file
  edited. New test `tests/test_indicators.py::test_recorded_run_paths_resolve_on_another_machine` (Windows-style and
  POSIX-style recorded paths resolve to a temp runs folder; a missing one keeps its recorded path).
- **Step 3, data.** Committed the two `kill_matrix.json` files (JSON only; `kill_matrix.md` and `mutants/` stay local).
  `.gitignore`: narrow exceptions for exactly those two files, with a comment. `git check-ignore --no-index`: the two JSON
  files not ignored; their `.md` and `mutants/`, other rr_arbiter/uart_tx runs, `runs/fifo/x` and nested
  `results/*/runs/` still ignored; the killaudit files unchanged.
- **Step 6 (part).** `ci.yml`: `timeout-minutes` 120 -> 60, comment gives 11.5 min on GitHub, 23-63 min locally.
  Commit `85eff24` "fix: indicators read recorded kill matrices portably; CI on a fresh clone".
- **Step 4, proof on a fresh clone.** `git clone . %TEMP%\vlc` (short path), clean venv
  (`python -m venv .venv`; `pip install -r requirements.txt`: pyslang 12.2.0, pytest 9.2.0; Python 3.15.0; tools loaded).
  `python -m pytest -q tests/test_indicators.py`: 4 passed. Because the recorded absolute paths still exist on this machine,
  that alone does not show the fallback; so the run was repeated with a wrapper that makes `Path.exists` false for
  everything under the original repository folder (`C:\Users\...\Desktop\Veriloop`), as on a machine that never had it:
  both matrices resolved to the clone's committed copies (`%TEMP%\vlc\runs\rr_arbiter\...`, `...\uart_tx\...`), 4 passed.
  **Full suite in the clone, same wrapper:** `270 passed in 1342.29s (0:22:22)`: the 269 of before plus the new test; 0
  skipped, 0 failed.
- **Step 5, CI's benchmark loop in the clone.** Run first exactly as written (Bash script from ci.yml, `bash -e`, Git Bash on
  Windows): stopped after `check fifo` (ACCEPTED: 12) because `sim fifo` was INCONCLUSIVE "expected exactly one VL_RESULT
  with this run's nonce, found 0"; sim.log empty. Cause checked: in Git Bash the PATH starts `/ucrt64/bin /usr/bin` before
  oss-cad-suite, and `vvp -V` there exits 139 (segmentation fault); in PowerShell `vvp -V` works. A Windows/Git Bash
  problem, not CI's (Ubuntu + setup-oss-cad-suite). The same 8 commands from PowerShell in the clone: check fifo 12,
  rr_arbiter 17, uart_tx 17, apb_timer 24 properties ACCEPTED; sim PASS fifo 5,479 / rr_arbiter 4,003 / uart_tx 6,000 /
  apb_timer 160,008 checks, 0 errors; all exit 0; 5 s. The Linux run of this step is still unverified until the owner pushes.
- Added that Git Bash finding as a pitfall in `docs/ADDING_A_DESIGN.md` (onboarding section: every failure becomes a pitfall).
- `ruff check veriloop tests examples`: All checks passed; `ruff format --check`: 72 files already formatted.
- **Onboarding guide section:** unchanged text, already done and committed in `eac3d27` (11-30/12-01 entries above); the
  only change today is the Git Bash pitfall. No number, frozen text, seal or design file changed. Not pushed.
  `ci_failure.txt` (owner's) left untracked.

### 2026-12-02 10:08 IST: RECONCILE WITH GITHUB (reviewer 2026-12-02 10:15, R0-R8): local history rebuilt on the rewritten origin/main; NOT pushed
Owner's standing decisions applied: the rewritten GitHub history is kept; docs/STUDY_GUIDE.md is the owner's private file; no commit
message carries a Co-Authored-By or Claude-Session line from now on (this entry's commit too).
- **R0 safety.** Other session in the app ("Next steps task") runs in another project (green-quantum-satlink), none in this
  folder. `git bundle create ..\before-reconcile.bundle --all` (4,644,150 bytes, `git bundle verify`: okay).
  `..\repo-backup.git` and `..\repo-clean.git` exist (with `filter-repo\commit-map`, 127 lines incl. header).
  NEXT_STEPS.md SHA-256 before the stash: 1A7F7FF3A69015924E90427735CB1C4022771DABB9DF271772D241710FD3C25E; stashed.
- **R1.** `docs\STUDY_GUIDE.md` copied to `..\private\STUDY_GUIDE.md` (folder created, outside the repo, never committed);
  SHA-256 9EC4A608...737D identical for both.
- **R2.** `git fetch origin`: `origin/main` = 9551267373b040a1282dd78547748fb970c4c8d3 = `..\repo-clean.git` main.
  `git diff --stat 61aa1af origin/main`: only docs/STUDY_GUIDE.md, 238 deletions. (Old tree f3cf879..., new tree 0e9cdb9...)
- **R3.** `git rebase --onto origin/main 61aa1af main`: clean, no conflict (none of the 5 commits touched the guide). Trailers
  removed with `git filter-branch -f --msg-filter "python strip_trailers.py" origin/main..main` (drops lines starting
  Co-Authored-By: or Claude-Session:, any case, then trailing blank lines; script kept in the session scratchpad). The
  `refs/original` backup ref filter-branch leaves was deleted so `git log --all` has no trailer; the old commits stay in the
  bundle and the reflog. Checks: (a) trailer lines over all of main: 0 (before: 5); (b) `git diff --stat c4b05a3 main`: only
  docs/STUDY_GUIDE.md deleted; (c) 5 commits, subjects identical to before. Old -> new: 135735c -> eac3d27, a665783 -> de39410,
  2130971 -> b0702c4, 3139e4a -> 85eff24, c4b05a3 -> fd63771.
- **R4.** Commit bd80f30 "docs: study guide is no longer part of the repository": removed `STUDY_GUIDE` from the `docs/` line of
  README's Repository section and the STUDY_GUIDE bullet of docs/README.md (links rechecked: none missing). Left, as ruled:
  history mentions in WORKLOG/NEXT_STEPS, and one passing mention in docs/lessons/L01_judge_core.md ("STUDY_GUIDE Day 2").
- **R5.** Commit 4533c38 "docs: cited commit IDs updated after the history clean-up (hashes only)". Files: docs/RESUME.md,
  docs/WORKLOG.md, docs/ITERATIONS.md, results/HISTORY.md, .git-blame-ignore-revs only. Script `remap_ids.py` (scratchpad):
  token = 7-40 lowercase hex, no hex character before or after, prefix of exactly one OLD id. The map = commit-map's changed
  pairs (126 lines; 3 unchanged ids dropped from the lookup, none cited) PLUS the 5 pairs above from my own rebase: those 5
  old ids were cited in WORKLOG too and the commit-map (made at 61aa1af) cannot know them; taken from git, not guessed.
  Result: 72 distinct tokens replaced; occurrences RESUME 49, WORKLOG 89, ITERATIONS 5, HISTORY 7, blame-ignore 1; 0 ambiguous.
  `git diff --stat`: .git-blame-ignore-revs 2, ITERATIONS 10, RESUME 56, WORKLOG 120, HISTORY 10 changed lines (99+/99-).
  Left alone (18 distinct tokens with no old id as prefix): seal and file digests (ec904d074a89, a2364b97f8c3, 553e38db6a22,
  e7de908023ba8904, 2730b6d6ebc67f73, ec29c529c2245281, 44e2726273a943b4, 5b78a08cb16f99ab, b6d60c2591b5e143, 401412ee7875cc0c,
  6f707cab408aa502, 0444210d166883c9, 9611786c8055d77c), 0123456789abcdef, the date 20261113, the words "feedbac" and "cceeded",
  and fc4a06f (the hash that never existed, recorded as a mistake in NEXT_STEPS). Proof: for every changed line, replacing all
  hex tokens by X in old and new gives identical text (0 failing lines); a second, independent script (HEAD vs working tree,
  whole files, CR/LF-normalised) agrees for all 5 files, finds 0 old commit ids left, and every new token is in the history.
  `python verify_seals.py .` (4 designs): BROKEN SEALS: 0. No number or frozen sentence edited (hashes only).
  Not changed, as ruled: NEXT_STEPS, results folders, designs/, tests/, veriloop/ (old ids found there: none reported).
- **R6.** `v2.0` was on old 99b6f53 (annotated, old tag object eeaf2d7). Map: 99b6f53 -> d4556ca2426449b06c17d018df417d1007e51473
  (subject now reads "FROZEN at b3dc460": filter-repo rewrote the cited id inside the message, as the map says).
  `git tag -d v2.0`; `git tag -a v2.0 d4556ca2426449b06c17d018df417d1007e51473 -m "Frozen v1 + v2 + APB results (docs/RESUME.md sections 1-11)"`.
  GitHub already has a v2.0 tag (`git ls-remote --tags origin`: tag object df4e817 -> d4556ca, the same commit); my tag object
  is a different one, so the owner has to replace it (R8).
- **R7 proof on a fresh clone.** First a plain `git clone .` (hard-links the whole object folder, so `git fsck` listed
  dangling old commits; exit 0): not the GitHub view. Redone with `git clone --no-local . %TEMP%\vlc2`: HEAD 4533c38, tag v2.0 ->
  d4556ca; `git fsck --full`: no output, exit 0; seals (first clone): BROKEN SEALS: 0; `python -m pytest -q
  tests/test_indicators.py tests/test_cli_imports.py`: 5 passed; `ruff check veriloop tests examples`: All checks passed;
  `ruff format --check`: 72 files already formatted; trailer lines over `git log --all`: 0; "claude" in messages (information):
  2, both subjects about CLAUDE.md. The full suite was not re-run (no code changed since the 270-passed fresh-clone run; the
  7 commits to push contain 2 doc-link edits and a hashes-only edit on top of it).
  `git stash pop`: NEXT_STEPS.md SHA-256 identical to the one above; stash list empty. `ci_failure.txt` (owner's) still untracked.
- **R8 not pushed.** `git merge-base --is-ancestor origin/main main`: yes (fast-forward); 7 commits to push, 0 with trailers.
  Exact commands for the owner, in this order:
  1. `git push origin main` (must be a fast-forward; if git says rejected the owner must NOT force: report to the reviewer)
  2. `git push origin :refs/tags/v2.0`
  3. `git push origin v2.0`
  Afterwards, when GitHub looks right, the owner moves `..\repo-backup.git` and `..\repo-clean.git` out of the project folder
  (kept, not deleted). `..\before-reconcile.bundle` and `..\private\` are also outside the repo.
  GitHub was only read (`fetch`, `ls-remote`); nothing was sent.

### 2026-12-02 10:35 IST: CI fix reviewed (reviewer 2026-12-01 18:50): the README's offline commands on a fresh clone; documented, NOT fixed
- **Setup.** `git clone --no-local` of main (91d736a) into `%TEMP%\vlc3`, clean venv from requirements.txt (pyslang 12.2.0, pytest
  9.2.0), tools loaded. Every command ran through `hide_cli.py` (session scratchpad): it makes `open`, `os.stat`, `os.listdir`,
  `os.scandir`, `Path.exists/is_file/is_dir` and `os.path.exists/isfile/isdir` fail for anything under
  `C:\Users\jhash\Desktop\Veriloop` (stronger than the earlier wrapper, which only hid `Path.exists`; a command that opened the
  author's file directly could have succeeded then). Self-test: open, read_text, listdir, scandir blocked, exists False; the
  clone's own README readable. Limits: subprocesses (yosys, iverilog) are not covered; none was handed a recorded path.
- **What README "Reproduce" and RUNNING_CAMPAIGNS name that is offline:** `rescore`, `rescore --split-terms`, `helper-cap`,
  `formal`, `baseline`, `golden-reference` (RUNNING_CAMPAIGNS names only baseline, gen-sva and campaign). Also run, because the
  reviewer named them as the same bug class: `union-report`, `v3-summary`, `indicators`, `route-d-render`, `oracle-audit`,
  `repair-report`, `repair-compare`, `posthoc-judge`. Not run: model calls, `xsim-check`, `repair-plan`, `bugs-check`,
  `assumptions-check`, `golden-reference` (no one-design form; the ruling asks only a spot check).
- **Results (exit code, time; outputs in the scratchpad `recon\repro\`).**
  works: `rescore` 1123-213337_campaign (0, 1 s; report byte-identical to T0's baseline report, 79/344), 1124-000551 (0; 147/301 as
  RESUME), 1119-120251 (0; 35/60 and 94/125 as HISTORY), 1113-204019 and 1117-171531 (0; no error, numbers not compared);
  `repair-report` q2_cerebras, q1_cerebras, q1_nvidia, q2_nvidia, p5_groq (0); `repair-compare` q2 pair (0);
  `posthoc-judge results/p5_nvidia` (0, 483 s); `formal designs/uart_tx` (0, 131 s; 13 PROVEN, 13 vacuity and 4 covers REACHED);
  `baseline --designs fifo` (0, 96 s; fifo 33/33); `indicators results/1118-101140_campaign` (0; the two committed matrices).
  fail on a recorded `runs/` path: `rescore --split-terms` (1123-213337 and 1118-101140; `gated.props` of a `..._gensva_...` sample
  folder); `route-d-render`, `oracle-audit` (1118-101140; `gated.props`); `helper-cap` 1123-213337 (`gated.props`);
  `union-report` 1118-101140 (`runs/rr_arbiter/1118-101509_campaign/kill_matrix.json`); `v3-summary` APB (`runs/apb_timer/
  1123-234353_routed_dev/kill_matrix.json`); `indicators` 1123-213337 (`runs/apb_timer/1123-221351_campaign_dev/kill_matrix.json`),
  and 1124-000551 and 1119-120251 (FileNotFoundError on a recorded matrix, seen on the rerun).
- **My slips, caught by reading the logs.** First `oracle-audit designs/rr_arbiter` was a wrong argument (it takes campaign
  folders); redone with `results/1118-101140_campaign`: still fails on `gated.props`. Two `indicators` runs in the second batch
  failed with FileExistsError because results folders have second resolution and the runs finished within one second (a
  harness artefact, not recorded paths); rerun 3 s apart gave the real FileNotFoundError. Batch 2 summary (`_summary2.txt`)
  therefore shows exit 1 for lines 25-26 for that reason; the table in README uses the rerun.
- **Size of what the failing tools need** (`measure_runs.py` over every committed results `*.json`): 286 distinct recorded run
  folders (233 exist in the author's copy). Files: `kill_matrix.json` 7,314 KB in total (campaign 1,133; campaign_dev 917;
  routed 902; routed_dev 825; split 2,764; hcap 98; killaudit 81; other 595), `gated.props` 475 KB and `response_*.txt` 737 KB in
  115 sample folders. Whole folders: about 56 GB. Code sites that open a recorded path: `union._load_matrix`,
  `v3_summary` (kill matrices), `helper_cap`, `split_rescore`, `route_d`, `route_d_driver` (`run_dir`, `gated.props`), `audit`.
- **Decision (ruling item 3): no fix.** The fix would touch 7 modules (not "the same two lines"), and the data is 7.3 MB of
  kill-matrix JSON in ~120 folders plus ~1.2 MB of text in 115 sample folders, i.e. about 230 new `.gitignore` exceptions (one per folder), and
  gated.props/response files are text, not JSON. I did not try to see whether further files in those folders are needed after
  the first one is found (I cannot check that without committing the data). Options for the reviewer, none taken:
  (a) `resolve_recorded` at the ~9 sites + commit only the files listed above; (b) the same, but the tools first look at a
  small copy inside `results/<campaign>/` (needs a code change per tool and new files in `results/`); (c) leave as documented.
  No frozen file, seal, number or design changed.
- **README.** Reproduce comments changed (`rescore` works on a fresh clone; `--split-terms` and `helper-cap` need the author's
  `runs/`); new subsection "What works on a fresh clone" with the table above, "Not run" line, and what can be re-scored from
  committed files alone (plain `rescore`, cassettes under `results/`); test count 269 -> 270 (two places; the fallback test of
  12-01). docs/ARCHITECTURE.md (Cassettes bullet): one sentence that split, helper-cap and some reports also read `runs/`.
- `ruff check` / `ruff format --check`: clean. Scratch clone removed. Not pushed. NEXT_STEPS.md (reviewer's, uncommitted, +72
  lines) left as it is and not committed in this commit.
