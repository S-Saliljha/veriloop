# Running the LLM campaigns on your machine

The build environment for this project could not reach any LLM API, so the
model experiments are run locally. Everything is one command. Expect 1.5–3
hours for the full campaign on a laptop (formal checks dominate, not the API).

## 1. Tools (once)

**Recommended: WSL2 (Ubuntu) on Windows.** All of this was developed and
tested on Linux.

```bash
# inside WSL2 Ubuntu
sudo apt update && sudo apt install -y python3-pip git
# OSS CAD Suite: Yosys + SymbiYosys + Icarus + solvers in one folder
# download the latest linux-x64 release from https://github.com/YosysHQ/oss-cad-suite-build/releases
tar -xzf oss-cad-suite-linux-x64-*.tgz
source oss-cad-suite/environment
pip install -r requirements.txt          # pyslang, pytest
python -m pytest -q                      # everything should pass
python -m veriloop baseline              # optional: reproduce the baseline (~30 min)
```

Native Windows with the OSS CAD Suite Windows build may work (run its
`environment.bat` first) but is untested.

## 2. API keys (never commit them)

| Model | Provider | Key variable | `--models` value |
|---|---|---|---|
| gpt-oss-120b | Groq | `GROQ_API_KEY` | `groq:openai/gpt-oss-120b` |
| Gemma (via Google AI Studio) | Gemini API | `GEMINI_API_KEY` | `gemini:gemma-3-27b-it` |
| Gemma (local, free, slower) | Ollama | none | `ollama:gemma3:27b` |
| Any model in NVIDIA's catalog | NVIDIA (build.nvidia.com) | `NVIDIA_API_KEY` (nvapi-...) | `nvidia:<model-id>`; list them with `python -m veriloop list-models --provider nvidia` |

Model names change. If Groq or Google have renamed or retired a model, list
the current ones in their console and pass the new name. Any OpenAI-compatible
endpoint works.

```bash
export GROQ_API_KEY=...       # in the shell only, not in a file in the repo
export GEMINI_API_KEY=...
```

## 3. Smoke test (2 minutes, a few API calls)

```bash
python -m veriloop gen-sva designs/fifo --model groq:openai/gpt-oss-120b
```

You should see `sample 0: OK kept=[...]`. If you see `PROVIDER_ERROR`, the
message includes a typed code (AUTH, RATE_LIMIT, BAD_REQUEST, ...).

## 4. The campaign

```bash
python -m veriloop campaign \
    --models groq:openai/gpt-oss-120b gemini:gemma-3-27b-it \
    --samples 3 --repair-cases 6
```

Smaller first run: `--designs fifo --samples 1 --repair-cases 2`.

Output: `results/<time>_campaign/report.md` (tables) and `results.json`;
`cassettes/` holds every request and raw response. Commit the `results/`
folder (no keys are in it); `runs/` is raw evidence and stays out of git.

If the free tier rate-limits you, the client backs off and retries. Persistent
limits show up as `PROVIDER_ERROR` rows, counted separately from model failures.
Rerun later; never edit a results folder by hand.

## 5. What to look at in the report

1. **Generated assertions:** how many were rejected by the gate, contradicted the
   reference, or were vacuous; the held-out kill rate vs the hand-written
   reference; and "kills the testbench missed".
2. **Repairs:** Correct / Plausible-but-INCORRECT / Visible-fail per model, and
   the count of candidates a testbench-only judge would have accepted.
3. Paste the report back to me and we will write the result lines for your
   résumé from your actual numbers.
