# VeriLoop: notes for Claude sessions working in this repo

Owner: Shreyanshu (BITS Pilani, EEE). This is an interview-showcase project
for design-verification roles. Explain things in plain language and define
jargon; the owner studies the project top-down before interviews.

## What this is
A judge-centred loop: LLMs write SVA from a spec and propose RTL repairs; an
independent judge (Icarus simulation with a nonce-bound PASS, SymbiYosys formal:
k-induction, PDR, BMC, equivalence) decides every verdict. Quality is measured
by mutation testing on sealed held-out mutants. Start with `README.md`,
`docs/ARCHITECTURE.md` and `results/HISTORY.md` (the decision log).

## Rules that keep the results honest (do not break them)
1. **Held-out mutants are sealed.** Never change prompts, the grammar or the
   reference environment because of held-out escapes. Tune only from golden
   (reference) failures, gate errors and dev-split results.
2. **Never edit anything in `results/` or `runs/` by hand.** New run, new folder.
3. **Every prompt, grammar or environment change gets a dated entry in
   `results/HISTORY.md`** with the reason, and `PROMPT_VERSION` in
   `veriloop/prompts.py` is bumped for prompt changes.
4. **Route A (no feedback) is the headline number.** Route B (counterexample
   feedback, `--feedback N`) is reported separately.
5. **Infrastructure failures** (provider errors, timeouts, tool errors) are never
   counted as model failures.
6. **Only properties PROVEN on the reference are scored.** BOUNDED ones are set aside.
7. Single samples are not results; compare models with `--samples 3` or more.
8. Never print, log or commit API keys. Keys live in environment variables only.

## Environment (owner's machine)
Windows, VS Code terminal (PowerShell), project at
`C:\Users\jhash\Desktop\Veriloop\VeriLoop_v1.1\veriloop`. Load the tools first:
`. C:\oss-cad-suite\environment.ps1` (Yosys, SymbiYosys, Icarus, z3).
Python 3.15 with pyslang. Vivado XSim is available for `xsim-check`.
Windows forbids `:` in folder names: use `evidence.safe_name()` for any path
built from model or detector names.

## Common commands
```
python -m pytest -q                                   # ~4 min, all tests
python -m veriloop gen-sva designs/<d> --model <provider>:<model> [--feedback 3] --score
python -m veriloop campaign --models ... --designs rr_arbiter uart_tx --samples 3 --feedback 3 --no-repair
python -m veriloop campaign ... --resume results\<time>_campaign     # continue a crashed campaign
python -m veriloop list-models --provider nvidia --filter <text>
python -m veriloop xsim-check designs/<d> --mutants 15               # monitor compiler vs native SVA
```
Providers: `groq` (GROQ_API_KEY; free tier 8k tokens/request), `nvidia`
(NVIDIA_API_KEY, nvapi-...; slow queue; some listed models return 404),
`gemini`, `ollama`, `openrouter`.

## Open items (as of 2026-11-13)
- 3-model SVA campaign on rr_arbiter + uart_tx (gpt-oss-120b, gemma-4-31b-it; Nemotron 3 Super returned 404).
- `xsim-check` on all three designs (soundness of the monitor compiler against real SVA).
- Small repair campaign, then the full campaign; then résumé numbers (`docs/RESUME.md`).
