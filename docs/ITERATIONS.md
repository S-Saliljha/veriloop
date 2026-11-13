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
