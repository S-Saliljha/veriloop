# VeriLoop

**A judge-centred loop for AI-assisted RTL verification and repair.**

LLMs can write SystemVerilog Assertions and propose RTL bug fixes. They are
also confidently wrong often enough that their output cannot be taken on
trust. VeriLoop puts an **independent judge** in the middle: every verdict
rests on evidence the model cannot fake, namely a simulation PASS bound to a
fresh random nonce, a formal proof, or a formal counterexample. Assertion
quality is measured by **mutation testing on sealed held-out bug sets**. Bug
fixes are graded by **formal equivalence against a reference**, which exposes
fixes that pass every visible test and are still wrong.

Open-source toolchain only: Icarus Verilog, Yosys, SymbiYosys (k-induction,
PDR/IC3, BMC), z3, pyslang.

```
          spec.md (requirements)
             |                    |
   LLM writes assertions     LLM fixes a buggy design
   (sees the spec only)      (spec + buggy RTL + evidence)
             |                    |
     SVA-subset gate         guard: same ports, safe, compiles
             +-----> JUDGE <------+
        simulation (nonce-bound) . formal (prove / cover / vacuity)
        formal equivalence vs reference (hidden repair grade)
                       |
        mutation qualification: sealed dev / held-out mutants,
        kill rates with 95% Wilson confidence intervals
```

## Results

### Baseline: how good is the hand-written verification environment?

| Design | Valid mutants | Equivalent (excluded) | Stillborn | Testbench | Reference properties (formal) | Ablated properties |
|---|---|---|---|---|---|---|
| fifo | 33 | 0 | 2 | 33/33 = 100% [95% CI 90-100%] | 33/33 = 100% [95% CI 90-100%] | control_only: 20/33 = 61% [95% CI 44-75%] |
| rr_arbiter | 24 | 2 | 2 | 24/24 = 100% [95% CI 86-100%] | 24/24 = 100% [95% CI 86-100%] | safety_only: 8/24 = 33% [95% CI 18-53%] |
| uart_tx | 44 | 4 | 2 | 43/44 = 98% [95% CI 88-100%] | 43/44 = 98% [95% CI 88-100%] | no_data: 37/44 = 84% [95% CI 71-92%] |

In the UART, each detector misses exactly one reset bug (the testbench doesn't check during reset; the properties use `disable iff`), and together they catch 44/44. Testbench and formal properties complement each other.

Mutants come from the syntax tree (9 operator families are implemented; 8 produce mutants in these three designs, none produced a BOR mutant). Mutants that do not
synthesize are *stillborn*; mutants formally proven equivalent to the
reference are excluded, since no test could ever detect them.

What the baseline showed:

* **The metric discriminates.** Removing a design's most important properties
  (ablation column) drops the kill rate sharply. Control-only FIFO assertions
  miss data-path bugs.
* **Mutation testing found holes in my own environment.** In the arbiter, wrong
  reset values survived both the testbench and the properties, because nothing
  checked behaviour during reset or the first grant after it. The environment
  was fixed and the history is recorded in [`results/HISTORY.md`](results/HISTORY.md),
  including the caveat that the fixed reference score is no longer blind.
* **Every reference property is proven for all time** (FIFO 8/8, arbiter 14/14,
  UART 13/13). The data-path and 40-cycle UART frame properties need PDR/IC3,
  because fixed-depth k-induction cannot close them.

### LLM experiments

The assertion-generation and repair campaigns (Groq `gpt-oss-120b` vs Gemma)
are run with one command: [`docs/RUNNING_CAMPAIGNS.md`](docs/RUNNING_CAMPAIGNS.md).
Results are written to `results/<time>_campaign/report.md`.

## How the judge stays independent

| Risk | Defence |
|---|---|
| LLM writes assertions in a form a checker cannot handle, or that peek at internals | A strict SVA subset: ports and parameters only, fixed delays. The parser is the gate; rejected items get a specific error message |
| Assertion is true of this implementation but not required by the spec | The model sees only the spec. Properties that fail on the reference are removed and listed for review, never fed back. Scoring is on held-out mutants the model never saw |
| Vacuous assertion (its trigger never happens) | Every implication gets an automatic formal cover on its antecedent |
| Fix passes the tests but is wrong | Hidden formal equivalence against the reference (with spec *care conditions*) |
| Candidate RTL fakes a PASS | Safety screen (no system tasks, `initial`, hierarchical references); a per-run nonce on the result line |
| The checker compiler itself is wrong | Differential testing against an independent Python model of the property semantics |
| Results quietly change | Sealed mutant manifests (SHA-256 per mutant plus a held-out seal); every LLM call recorded to a replayable cassette; typed provider errors counted as infrastructure |

## Quick start

```bash
# tools: OSS CAD Suite (Yosys, SymbiYosys, Icarus, z3); Python 3.10+
pip install -r requirements.txt
python -m pytest -q                               # unit, differential, end-to-end tests
python -m veriloop formal designs/uart_tx         # prove the UART's properties
python -m veriloop sim designs/fifo --rtl designs/fifo/mutants/m5_data_inverted.sv
python -m veriloop mutants designs/rr_arbiter --show
python -m veriloop baseline                       # kill matrices for every design
python -m veriloop campaign --models groq:openai/gpt-oss-120b gemini:gemma-3-27b-it
```

## Repository

```
veriloop/      sva_subset (gate + compiler), refsem, judge, formal, equiv, mutate,
               qualify, llm, prompts, gen_sva, repair, vcd, campaign, stats
designs/       fifo, rr_arbiter, uart_tx: spec, rtl, tb, props, sealed mutation manifest
results/       baseline and campaign reports (small, committed); HISTORY.md
docs/          ARCHITECTURE, ROADMAP, STUDY_GUIDE, RUNNING_CAMPAIGNS, ITERATIONS, lessons/
tests/         57 tests
```

## Honest limits

* Three small single-clock designs. Results are evidence about these benchmarks, not a general claim.
* The SVA subset cannot express ranged or unbounded delays, repetition, internal signals or multiple clocks.
* The monitor skips attempts whose history reaches into reset (sound, slightly incomplete).
* Bounded results are always labelled as bounded. Equivalence falls back to bounded checking if PDR times out.
* The safety screen is a screen, not a sandbox.
* LLM results depend on the provider, the model version and the prompt; every call is recorded so they can be re-examined.
