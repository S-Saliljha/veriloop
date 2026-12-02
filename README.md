# VeriLoop

**A judge-centred loop for LLM-assisted RTL verification and repair.**

LLMs can write SystemVerilog Assertions (SVA) from a specification and propose fixes for buggy RTL. They are also
confidently wrong often enough that nothing they produce can be taken on trust. VeriLoop puts an **independent judge**
in the middle. The model proposes; the judge decides, using evidence the model cannot fake:

* a **simulation** PASS from a trusted self-checking testbench, bound to a fresh random nonce;
* a **formal** proof, refutation or cover (SymbiYosys: k-induction, PDR/IC3, BMC);
* a **formal equivalence** check against a reference design, used as the hidden grade of a repair.

Assertion quality is measured by **mutation testing**: how many small injected bugs (mutants) the assertions catch, on a
**sealed held-out** set the model never saw and nothing was tuned on. Every rate is given with n and a 95% Wilson interval.

Open-source tools only: Icarus Verilog, Yosys, SymbiYosys, z3, pyslang (Python 3).

```
                     spec.md (requirements + checked worked examples)
                        |                                   |
          LLM writes assertions                  LLM repairs a buggy design
          (spec + port list only)                (spec + buggy RTL + failing evidence)
                        |                                   |
          SVA-subset gate (grammar)              guard: same ports, safe, compiles
                        +------------->  JUDGE  <-----------+
               simulation (nonce-bound) . formal prove / cover / vacuity
               sealed environment assumptions . equivalence vs the reference
                                          |
             mutation scoring: sealed dev / held-out mutants, Wilson 95% intervals
```

## The four designs

| Design | What it is | Reference properties | Valid mutants (dev / held-out) |
|---|---|---|---|
| `fifo` | synchronous FIFO, control + data path | 8 asserts | 33 (16 / 17) |
| `rr_arbiter` | 4-way round-robin arbiter | 14 | 24 (12 / 12) |
| `uart_tx` | UART transmitter, 40-cycle frames | 13 | 44 (19 / 25) |
| `apb_timer` | APB slave with an 8-bit down counter, 4 registers, interrupt | 24 | 86 (43 / 43) |

Each design folder (`designs/<d>/`) holds the spec, reference RTL, a self-checking testbench, the reference properties,
the sealed mutation manifest, hand-written realistic bugs and the frozen repair plan. The APB timer also has **sealed
environment assumptions** (the APB master's rules), because without them the formal tool drives the bus illegally.
All reference assertions are proven unbounded on their reference designs.

## The three experiments

1. **Assertion generation.** The model gets the spec and the port list, never the RTL. Its properties pass a strict
   grammar gate (syntax errors go back for up to two fix rounds), are checked on the reference design (only properties
   **proven** there are kept), and are scored on the held-out mutants. Variants, always reported separately:
   * **route A**: no feedback. **This is the headline.**
   * **route D**: feedback from the spec's own worked-example tables (no reference RTL, no counterexample from the
     reference, no mutant: leak-free by construction).
   * **term splitting**: an offline rescore; a failed property `a |-> b && c` is split into its parts, and parts that
     prove are kept.
   * route B (counterexample feedback from the reference) is reference-informed; it is reported only in the v1 section of
     `docs/RESUME.md`.
2. **RTL repair.** The model fixes a buggy design (hand-written realistic bugs and dev mutants, never held-out), up to
   3 attempts. A fix that passes the **visible judge** is then graded by hidden formal equivalence: CORRECT, or
   **PLAUSIBLE_INCORRECT** (passes every visible check, still wrong).
3. **Judge strength.** Every repair case runs under two visible judges: **full** (testbench + all reference properties)
   and **weak** (a reduced property set, no testbench, chosen before any bug existed). The weak judge shows what weak
   verification lets through.

## Headline numbers

Frozen in [`docs/RESUME.md`](docs/RESUME.md) (sections 1-11, tag `v2.0`); every number there names its results folder.
Pooled rates add kills over samples against the same mutants, so their intervals are narrower than the real uncertainty.

**Assertion generation, route A, held-out mutants, pooled over samples (final configuration: grammar v5, spec with
worked examples, reply budget 20,000 tokens).**

| Design | gpt-oss-120b (Cerebras) | Nemotron 3 Ultra (NVIDIA) | Route D (same order) | Folder |
|---|---|---|---|---|
| uart_tx | 163/200 = 82% [76-86%], n = 8 | 172/200 = 86% [81-90%], n = 8 | 96%, 100% | `results/1120-120216_v3_summary` |
| rr_arbiter | 54/96 = 56% [46-66%], n = 8 | 37/72 = 51% [40-63%], n = 6 | 60%, 67% | same |
| apb_timer | 79/344 = 23% [19-28%], n = 8 | 147/301 = 49% [43-54%], n = 7 | 30%, 51% | `results/1123-213337_campaign`, `results/1124-000551_campaign` |

The reference properties kill 25/25 (uart_tx), 12/12 (rr_arbiter) and 41/43 (apb_timer) of the same held-out mutants. The v1 models (gpt-oss on Groq,
Gemma 4 31B) are in RESUME section 3.

**Repair, full judge (solved; lower bound counts cut-off replies as failures).** UART/arbiter/FIFO (37 cases):
gpt-oss 34/37 = 92%, Nemotron 33/37 = 89% lower, 33/35 = 94% upper (`results/q1_cerebras`, `results/q1_nvidia`).
APB (14 cases): gpt-oss 11/14 = 79%, Nemotron 11/14 lower, 11/11 upper (`results/q2_cerebras`, `results/q2_nvidia`).
**No wrong fix passed the full judge in any run.**

**Weak judge.** It cannot see 17 of the 37 v1 repair cases at all (they pass it unrepaired). Of the fixes it accepted on
the UART, some were wrong: Gemma 4/20 = 20% [8-42%] (v1), gpt-oss on Groq 0/18 (v1), gpt-oss on Cerebras 1/20 (v2),
Nemotron 0/20 (v2); the full judge rejects all
of them. On the APB, 0 of 20 weak-judge passes were wrong.

**Findings worth telling**
* **The judge was checked, not trusted.** A sweep of 660 accepted assertions found 24 the compiler could not compile
  (fixed); the compiled monitors match Vivado XSim's native SVA on 48/48 cases; a bit-select after `$past(...)` was
  accepted by the gate but is not legal SVA (fixed); a reply cut off by the token budget had been scored as a model
  failure (now infrastructure, with upper and lower bounds).
* **UART vs arbiter.** UART failures were fixable by method (term splitting, route D take both models to 96-100% pooled);
  arbiter failures are logic errors no input change moved (gpt-oss never checks the first grant after reset, 0/8).
* **APB: the gap is the models, not the grammar.** Raising the grammar's helper-register cap from 4 to 8 (an offline
  sensitivity check) recovered 6 proven properties and changed no held-out score (`results/1127-114001_helpercap`).

## Reproduce

Load the tools first (Windows: `. C:\oss-cad-suite\oss-cad-suite\environment.ps1`; Linux: `source oss-cad-suite/environment`).

```
pip install -r requirements.txt
python -m pytest -q                                          # 270 tests
python -m veriloop baseline                                  # testbench / reference / ablation kill matrices
python -m veriloop golden-reference                          # prove every reference assertion
python -m veriloop formal designs/uart_tx                    # one design's proofs
python -m veriloop campaign --models cerebras:gpt-oss-120b --designs apb_timer --samples 8 --no-repair \
    --arm APB-E2 --grammar v5 --spec spec_v2.md --mode whole --max-tokens 20000          # route A (needs an API key)
python -m veriloop route-d results/<campaign> --models cerebras:gpt-oss-120b --arm D --max-tokens 20000
python -m veriloop rescore results/<campaign>                                            # offline; works on a fresh clone
python -m veriloop rescore results/<campaign> --split-terms                              # offline; needs the author's runs/ (below)
python -m veriloop repair-run designs/apb_timer --model cerebras:gpt-oss-120b --judge full --max-tokens 20000 --out results/<name>
python -m veriloop helper-cap results/<campaign> --cap 8                                 # offline; needs the author's runs/ (below)
```

API keys live in environment variables only (`CEREBRAS_API_KEY`, `NVIDIA_API_KEY`, `GROQ_API_KEY`, ...). Every model
call is recorded to a cassette, so `rescore` re-scores a finished run without the API. More in
[`docs/RUNNING_CAMPAIGNS.md`](docs/RUNNING_CAMPAIGNS.md). To add your own design, see
[`docs/ADDING_A_DESIGN.md`](docs/ADDING_A_DESIGN.md).

### What works on a fresh clone

Run on 2026-12-02 in a fresh clone (clean virtual environment) with the author's own repository folder made unreadable to
the program, so nothing could be found by accident (the full outputs are in the author's working notes, which are not
published). Many results files record
the location of their run folders as absolute paths on the author's machine, and `runs/` is not committed (only the five
`uart_tx` kill-matrix audits and two dev kill matrices are tracked). A command that follows such a path needs those files.

| Command | Fresh clone | What was run |
|---|---|---|
| `rescore results/<campaign>` (replays the recorded model answers from the cassettes in `results/<campaign>/cassettes`, no API) | works | 5 folders: `1123-213337_campaign` (79/344, byte-identical to the earlier baseline report), `1124-000551_campaign` (147/301 as in RESUME), `1119-120251_campaign` (35/60 and 94/125 as in HISTORY), `1113-204019_campaign`, `1117-171531_campaign` (ran without error; numbers not compared) |
| `repair-report`, `repair-compare` | works | `q1_cerebras`, `q1_nvidia`, `q2_cerebras`, `q2_nvidia`, `p5_groq`; compare of the two `q2` folders |
| `posthoc-judge results/p5_nvidia` | works | 8 min; re-judges the recorded candidates |
| `formal designs/uart_tx`, `baseline --designs fifo` | works | 13 asserts PROVEN (2 min); fifo 33/33 (96 s). One design each; the full `baseline` was not repeated, and `golden-reference` was not run (it has no one-design form) |
| `indicators results/1118-101140_campaign` | works | its two dev kill matrices are committed |
| `indicators` on any other folder | needs the author's `runs/` | `1123-213337_campaign`, `1124-000551_campaign`, `1119-120251_campaign`: FileNotFoundError on a recorded `kill_matrix.json` |
| `rescore ... --split-terms` | needs the author's `runs/` | 2 folders: FileNotFoundError on `runs/<design>/<sample folder>/gated.props` |
| `helper-cap`, `route-d-render`, `oracle-audit` | needs the author's `runs/` | same error (`gated.props`) |
| `union-report`, `v3-summary` | needs the author's `runs/` | FileNotFoundError on a recorded `kill_matrix.json` |

Not run: everything that calls a model (`gen-sva`, `campaign`, `route-d`, `repair-run`; needs an API key), `xsim-check`
(needs Vivado), `repair-plan`, `bugs-check`, `assumptions-check`.

So the finished runs can be re-scored from committed files alone with plain `rescore` (the cassettes are in `results/`).
The splitting, route-D rendering, helper-cap, oracle-audit, union and summary tools cannot. The committed results record
286 run folders under `runs/`; in the author's copy, their `kill_matrix.json` files add up to about 7 MB and their
`gated.props` and reply texts to about 1 MB, while the folders as a whole are about 56 GB of simulator and formal output.
The headline numbers in `docs/RESUME.md` are not affected: they are frozen text, each with its results folder.

## What is NOT claimed

* **No model ranking.** Two models per phase, 6-8 samples per design, one repair run per case, one prompt version. Model and
  provider are confounded (each model ran on one provider).
* **Not a general law.** Four small single-clock designs. Results describe these benchmarks.
* **Not blind authorship.** The same person wrote the specs, the reference RTL, the testbenches, the reference properties
  and the realistic bugs. The mutants are generated mechanically and sealed, but the environment they test is the author's.
* **The SVA subset is limited:** no unbounded delays, no sequence operators, ports and parameters only (plus up to 4 helper
  registers), one clock. Bounded results are labelled BOUNDED and are never scored.
* **The safety screen is a screen, not a sandbox.**

## Repository

```
veriloop/   judge (judge, formal, equiv, safety), SVA subset (sva_subset, refsem), mutation (mutate, qualify),
            LLM pipelines (llm, prompts, gen_sva, route_d, example_oracle, repair), reports and offline tools;
            route_c and distinguish: built and tested; not used for any reported number (route C was dropped,
            see results/HISTORY.md)
designs/    fifo, rr_arbiter, uart_tx, apb_timer
examples/   updown_counter: the worked example of docs/ADDING_A_DESIGN.md (not a benchmark; no reported number uses it)
results/    committed reports; HISTORY.md is the decision log
docs/       ARCHITECTURE, RESUME (frozen numbers), ADDING_A_DESIGN, ITERATIONS, RUNNING_CAMPAIGNS,
            lessons/
tests/      270 tests (unit, differential, offline end-to-end)
```
