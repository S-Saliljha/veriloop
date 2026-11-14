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
