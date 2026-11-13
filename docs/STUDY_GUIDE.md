# VeriLoop: top-down study guide

Five days, about 3–4 hours each. Each day starts from the big picture and
goes one level deeper. By day 5 you can whiteboard the whole system and
answer the follow-up questions. Every term is defined the first time it appears.

Keep `results/` open alongside: the numbers you will quote live there.

---

## Day 1: The story and the architecture

### 1.1 The 30-second pitch (memorise this)

> "LLMs can write SystemVerilog assertions and propose RTL bug fixes, but they
> are confidently wrong often enough that you can't trust them. I built
> VeriLoop, a verification loop where an *independent judge* decides every
> verdict using tools the model cannot fool: simulation with a self-checking
> testbench, and formal verification. I measure quality with mutation testing
> on sealed held-out bug sets, and I grade repairs by formal equivalence
> against a reference, which exposes fixes that pass the tests but are still wrong."

### 1.2 The problem in plain words

*Verification* = showing a design does what its specification says. You need an
**oracle**: something that tells you the correct behaviour *independently* of
the design. The trap in AI-assisted verification is letting the design under
test become its own oracle ("the assertion failed on the RTL, so the
assertion must be wrong"). Every part of VeriLoop exists to keep the oracle
independent:

| Who might be wrong | What checks it |
|---|---|
| The LLM's assertions | a strict grammar gate, then formal proof on the reference design, then mutation testing on bugs the model never saw |
| The LLM's bug fix | the visible checks (testbench and properties), then a *hidden* formal equivalence check against the reference |
| A candidate design trying to cheat | the safety screen (no `$display`, `initial`, hierarchical references) and a random nonce on the PASS line |
| My own checker compiler | differential testing against an independent Python model |
| My own verification environment | mutation testing (it found two real holes in my arbiter environment, see Day 3) |

### 1.3 Architecture (draw this from memory)

```
             spec.md (requirements, human-written)
                 |                  |
        LLM writes assertions   LLM proposes a fix for a buggy design
          (sees spec only)       (sees spec + buggy RTL + evidence)
                 |                  |
          SVA-subset gate       guard: same ports, safe, compiles
                 |                  |
                 +------> JUDGE <---+
                 simulation (Icarus, nonce-bound PASS)
                 formal (SymbiYosys: k-induction, PDR, BMC, covers)
                 equivalence (two designs side by side, outputs must match)
                          |
             mutation qualification: sealed dev / held-out bug sets,
             kill rates with 95% confidence intervals
```

### 1.4 Repository map

| File | One-line purpose |
|---|---|
| `veriloop/sva_subset.py` | Parses the allowed SVA subset, rejects everything else, compiles properties into plain monitor logic |
| `veriloop/refsem.py` | Independent Python meaning of the subset (to test the compiler) |
| `veriloop/judge.py` | Simulation judge: safety screen, nonce, statuses |
| `veriloop/formal.py` | Formal judge: prove / cover / vacuity / lemma reuse / PDR / kill mode |
| `veriloop/equiv.py` | Formal equivalence checker (miter) with care conditions |
| `veriloop/mutate.py` | Syntax-tree mutation operators |
| `veriloop/qualify.py` | Golden gate, manifest sealing, kill matrix |
| `veriloop/llm.py`, `prompts.py` | Provider client (Groq, Gemini/Gemma, Ollama), cassettes, typed errors |
| `veriloop/gen_sva.py` | LLM assertion pipeline |
| `veriloop/repair.py`, `vcd.py` | LLM repair loop, counterexample tables |
| `veriloop/campaign.py` | Baseline and LLM campaigns, the results report |
| `designs/<d>/` | `spec.md`, `vplan.md` (FIFO), `rtl/`, `tb/`, `props/`, `mutation/manifest.json` |

**Do today:** install OSS CAD Suite and run `python -m pytest -q`. Then run
`python -m veriloop sim designs/fifo` and `python -m veriloop formal designs/fifo`
and read the `evidence.json` each writes.

---

## Day 2: Simulation, formal and assertions

### 2.1 Simulation vs formal
* **Simulation** runs chosen input sequences. It is fast and covers the whole
  design, but it proves nothing about inputs you never tried.
* **Formal verification** lets a solver consider *every* input sequence. It
  either proves a property or returns a **counterexample** (a waveform that breaks it).

### 2.2 The three formal techniques used
* **BMC (bounded model checking):** "Is there any input sequence of N steps
  from reset that breaks the property?" No means no bug within N cycles.
* **k-induction:** base case = BMC; step = "if the property held for k cycles in a
  row from *any* state, can it fail next?" If not, it holds forever. It fails on
  correct designs when it starts from **unreachable states**.
  * FIFO example: `a_count_up` failed induction from the impossible state `count = 15`,
    where a 4-bit counter wraps. Fix: **lemma reuse**. Assume already-proven
    properties (`count <= DEPTH`) to rule out those states.
* **PDR / IC3** (property-directed reachability): builds an *inductive invariant*
  automatically, clause by clause, instead of using a fixed depth. It proved
  the FIFO data properties (which need the internal fact "count = write
  pointer − read pointer") and the UART's 40-cycle frame properties, where
  12-deep induction cannot reach. It also makes equivalence checking fast.

### 2.3 Assertions (SVA) in plain words
* `@(posedge clk)`: values are **sampled** just before each rising edge.
* `disable iff (!rst_n)`: checks are off during reset.
* `a |-> b`: if `a` holds, `b` must hold the same cycle. `a |=> b`: next cycle.
* `##N`: wait N cycles. `$past(x)`, `$rose`, `$fell`, `$stable`.
* **Vacuity:** `a |-> b` passes forever if `a` never happens. Every implication
  gets an automatic *cover* on its trigger; unreachable means vacuous.

### 2.4 Why a custom SVA subset and compiler
Open-source Yosys cannot parse clocked SVA. Instead of a commercial tool,
VeriLoop accepts a strict subset (ports and parameters only, fixed delays,
listed functions) and compiles each property into registers plus one checking
condition. The same monitor runs in Icarus and Yosys formal (and, being plain Verilog, should run in Vivado, untested so far). The
parser doubles as the **quality gate**: a grammar only accepts known-good
forms, unlike your old project's regex blacklist that the LLM kept slipping
past (`!arvalid` vs `!(arvalid && arready)`).

**Who checks the checker?** `tests/test_monitor_differential.py` builds
random properties, runs the compiled monitor in Icarus and an independent
Python model on the same random trace, and requires identical failing cycles.
This is *differential testing*.

**Read:** `docs/lessons/L01_judge_core.md`, sections 2–4, for the worked
compilation example and reset handling ("sound but slightly incomplete after reset").

---

## Day 3: Mutation testing and what it found

### 3.1 Mutation testing
A **mutant** is a copy of the design with one small deliberate bug. A
verification environment **kills** a mutant if it detects it. The kill rate
estimates how good the environment is at catching real slips.

### 3.2 Operators (from the syntax tree, not regex)
ROR (`==`→`!=`, `<`→`<=`), LOR (`&&`→`||`), AOR (`+`→`-`), BOR (`&`→`|`),
LND (delete `!`), CNI (negate an `if` condition), CRP (change a constant),
SAH (missing register update), SAC (right-hand side stuck at 0). Sites come
from pyslang's syntax tree, so port lists, parameters and bit widths are never mutated.

### 3.3 Filtering: the fairness step
* **Stillborn:** does not synthesize. Example: flipping the async-reset
  condition makes Yosys reject it ("async reset yields non-constant value").
* **Equivalent mutant:** behaves identically to the original, so no test can
  ever detect it. Proven by formal equivalence and excluded, not counted as a
  miss. Example: the UART reset values of `tick`, `bit_idx`, `shreg` do not
  matter because each is reloaded before use.

### 3.4 Equivalence checking (also used to grade repairs)
Put the reference and the candidate side by side with the same inputs (a
**miter**), start both in reset, and assert their outputs match every cycle.
**Care conditions:** the FIFO's `rd_data` is unspecified when empty, so it is
compared only when `!empty`.

### 3.5 Sealing and statistics
* Each valid mutant goes to **dev** or **held-out** by a hash of its content.
  The manifest stores every mutant's SHA-256 and a *seal* hash of the held-out
  set. Changing the RTL or moving a mutant makes loading fail.
* Small samples: 17 held-out mutants with all killed is not "100%". The
  **Wilson 95% interval** says roughly 82–100%. Always quote the interval.

### 3.6 Findings you can tell as stories
1. **Ablation shows the metric is real.** Removing the FIFO's two data-path
   properties drops the kill rate sharply. Control-only assertions miss
   data-path bugs, the same finding as your old AXI project, now measured.
2. **Mutation testing found holes in my own environment.** In the arbiter,
   mutants that reset the grant or the priority pointer to the wrong value
   survived both the testbench and the properties. Cause: nothing checked
   behaviour *during* reset or the *first* grant after reset. I added two
   properties and testbench checks (v2). Because I had seen held-out escapes,
   I report the v2 reference score as no longer blind (`results/HISTORY.md`).

---

## Day 4: The LLM parts

### 4.1 Assertion generation (`gen_sva.py`)
1. The prompt has the spec, the port list and parameters only. The model never
   sees RTL, the testbench, mutants or formal results. (A test checks this.)
2. **Gate**, then up to two fix rounds where only syntax errors go back.
3. **Golden formal:** a property that *fails* on the reference is removed and
   listed for review, never fed back. Vacuous ones are removed.
4. The survivors are scored on the **held-out** mutants, attributed separately
   from the testbench ("kills the testbench missed" column).

### 4.2 Repair (`repair.py`)
1. **Localise:** failing properties, first testbench errors, and a counterexample
   table (port values per cycle).
2. The model returns the **whole module**; we diff it. (Your Agent A's snippet
   anchoring caused most of its rejections.)
3. **Guard:** same name and ports, safe, compiles.
4. **Visible judge:** testbench PASS and no property fails → *plausible*.
5. **Hidden grade:** formal equivalence with the reference → *correct*, or
   **plausible but incorrect** (passed every visible check, still wrong).

### 4.3 Engineering that makes results trustworthy
* Every model call is recorded to a **cassette** (request, raw response, tokens).
* Typed provider errors (RATE_LIMIT, AUTH, NETWORK, ...), with the API key
  scrubbed. Provider failures are counted as infrastructure, not model failure.
* Benchmarks were written after the models' training cutoffs, so they cannot be memorised.

**Do today:** run the campaign (`docs/RUNNING_CAMPAIGNS.md`) and read your own `results/<time>_campaign/report.md`.

---

## Day 5: Interview drill

Answer aloud, then check.

1. **Walk me through VeriLoop.** Pitch, then the diagram, then one result.
2. **Why not trust the LLM's assertions if they pass on the RTL?** Passing on the
   RTL means true of *this implementation*, not required by the spec. That is
   why they come from the spec and are scored on held-out bugs.
3. **|-> vs |=>?** Same cycle vs next cycle.
4. **What is vacuity and how do you detect it?** A trigger that never happens; cover the antecedent.
5. **Explain k-induction and why it fails on correct designs.** Unreachable start states; fix with lemmas or PDR.
6. **What does PDR do differently?** Learns an inductive invariant instead of a fixed depth.
7. **What is an equivalent mutant and why exclude it?** Undetectable by any test; counting it would unfairly lower scores.
8. **How do you prove two designs equivalent?** Miter, same inputs, outputs equal every cycle, formal proof.
9. **What is a care condition?** An output only compared when the spec defines it.
10. **Why seal the held-out set?** Anything you look at while improving stops being an unbiased test.
11. **Why Wilson intervals?** Small n; the normal approximation breaks near 0% and 100%.
12. **Plausible vs correct patch?** Passes visible checks vs equivalent to the reference.
13. **Why might formal catch what the testbench misses?** It covers every input; the testbench only covers what it generates.
14. **What can't your SVA subset express?** Ranged/unbounded delays, repetition, internal signals, multiple clocks.
15. **Why ports-only properties?** Spec-level, reusable on any candidate implementation; the cost is needing PDR or white-box lemmas for some proofs.
16. **How do you stop a candidate from faking a PASS?** Safety screen plus a per-run nonce.
17. **What did mutation testing teach you about your own testbench?** The arbiter reset holes.
18. **Biggest limitation?** Three small designs; single clock; open-source formal limits; LLM results depend on provider and prompt.
19. **What would you do with Jasper or VC Formal?** Full SVA, white-box helper assertions, sequential equivalence on bigger designs.
20. **How would this scale to an AXI subsystem?** Assumptions (`assume`) for the protocol environment, more designs, a proper scoreboard model, and multi-clock.

**Code-reading map** (if asked to show code): gate → `sva_subset.parse_property`;
compiler → `compile_monitor`; nonce → `judge.run_sim`; lemma/PDR passes →
`formal.run_formal`; miter → `equiv.miter_text`; seal → `qualify.load_manifest`.
