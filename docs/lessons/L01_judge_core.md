# Lesson 1: The judge core

> **Update (M2):** the two FIFO properties described below as BOUNDED are now PROVEN by a third pass using PDR/IC3, which finds the missing internal invariant automatically. Sections 2c–2d still explain *why* k-induction alone could not close them. See `docs/STUDY_GUIDE.md` Day 2.

**Goal:** after this lesson you can explain every design decision in M1 on a
whiteboard, and answer the follow-up questions an interviewer will ask.
Budget about 3–4 hours. Read a section, then run the matching command and look
at the files it produces. Reading the evidence yourself is what makes this yours.

---

## 1. The problem everything else serves

Verification asks one question: *does this design do what the specification
says?* To answer it you need an **oracle**, something that tells you the right
behaviour independently of the design. Every technique below is a different
oracle:

| Oracle | Where in VeriLoop | Strength | Weakness |
|---|---|---|---|
| A reference model in the testbench | `fifo_tb.sv` (the circular-buffer model) | Checks complete data behaviour | Only on the input sequences you happened to simulate |
| Properties (assertions) | `fifo.props` | Precise, local, reusable; can be *proven* formally | Each one checks only a slice of the spec |
| A reference implementation | (M4) formal equivalence | Exact: same outputs for all inputs | Needs a trusted reference to exist |

**The weakness of both old projects in one sentence:** they let the design
under test be the oracle. "The assertion failed on the golden RTL, so the
assertion is wrong." VeriLoop's answer: properties come from the **spec**, and
the judge checks them with tools that do not care what the LLM thinks.

---

## 2. Simulation vs formal: the core idea

**Simulation** runs the design on specific input sequences and watches what
happens. Our FIFO testbench runs 3,000 cycles of random-but-biased traffic and
compares every output with its model. Simulation is fast and handles the whole
design, but it only ever proves "no bug *on these inputs*".

**Formal verification** lets a solver consider *every possible* input sequence.
You state a property, and the tool either proves it or hands you a
**counterexample**: a concrete input sequence (a waveform, `trace.vcd`) that
breaks it.

The tool we use, SymbiYosys (`sby`), drives Yosys (which turns the RTL into
logic) and an SMT solver (z3; SMT means "satisfiability modulo theories", a
solver for logic formulas with bit-vectors). Two techniques matter:

### 2a. Bounded model checking (BMC)
"Start in reset. Is there *any* sequence of N input steps that makes the
property false?" The solver unrolls N copies of the design and searches all
inputs at once. If it finds none: no bug within N cycles of reset. That is the
**base case**.

### 2b. k-induction (how you get "for all time")
Like proof by induction in maths:

* **Base case:** the property holds for the first k cycles after reset (that is BMC).
* **Induction step:** take *any* k consecutive states where the property held.
  Can the very next state break it? If no such run of states exists, the
  property can never break, so it holds forever.

The catch, and the most important thing in this lesson: the induction step
starts from **any** state, including states the real design can never reach.

### 2c. The `a_count_up` story (you will be asked about this)
`a_count_up` says: if only a write is accepted, then next cycle
`count == $past(count) + 1`.

First run: `BOUNDED`. No bug within 12 cycles, but induction failed. Why?
`count` is 4 bits. The solver picked an *unreachable* starting state with
`count = 15`. The FIFO is "not full" (full means count == 8), so a write is
accepted, and `count` wraps to 0. But `$past(count) + 1` is 16. So the
property is violated, starting from a state the real FIFO can never be in.

Fix: **lemma reuse.** `a_count_range` (`count <= DEPTH`) was already PROVEN.
A proven property is true in every reachable state, so we may *assume* it
while proving others. That rules out `count = 15`, and `a_count_up` becomes
PROVEN. This is sound because each lemma was proven in its own job with no
circular dependency. See the second-pass code in `veriloop/formal.py`.

### 2d. Why `a_head_stable` stays BOUNDED (an honest limit)
It needs the internal invariant "`cnt` equals `wptr - rptr`". Without it,
induction can start in a state where the write pointer equals the read
pointer while the FIFO is half full, so a write overwrites the head. The ports
cannot express that invariant, so no port-only lemma can rule it out. Industry
answer: add **white-box helper assertions** on internal signals. We chose
port-only properties (section 4), so we report BOUNDED rather than pretend.

**Interview line:** "BOUNDED means no counterexample up to depth 12 from
reset, but induction did not close. I report it separately from PROVEN
because it is weaker evidence."

---

## 3. SVA in plain words

SVA (SystemVerilog Assertions) describes behaviour over clock cycles.

```systemverilog
a_count_up: assert property (@(posedge clk) disable iff (!rst_n)
    (wr_en && !full) && !(rd_en && !empty) |=> count == $past(count) + 1);
```

* `@(posedge clk)`: values are **sampled** at each rising edge, i.e. the
  value just *before* the edge updates registers.
* `disable iff (!rst_n)`: while reset is active, the check is switched off.
* `A |-> B` (**overlapping implication**): whenever A holds at an edge, B must hold *at the same edge*.
* `A |=> B` (**non-overlapping**): whenever A holds, B must hold *one edge later*. It is exactly `A |-> ##1 B`.
* `##N`: wait N clock edges.
* `$past(x)`: x's sampled value one edge earlier. `$rose(a)`: a was 0, is now 1. `$stable(x)`: x did not change.

**Rule of thumb for `|->` vs `|=>`:** if B describes what a *register* does
because of A, the effect shows up after the edge, so use `|=>`. If B is a
*combinational* fact about the same cycle (`full == (count == DEPTH)`), use
`|->` or no implication at all.

### Vacuity: the trap that makes assertions lie
`A |-> B` passes whenever A is false. If A can *never* be true, the
assertion passes forever and checks nothing. That is **vacuous** success.
VeriLoop guards against it twice:

* in formal, every implication gets a **vacuity job**: a cover on its
  antecedent ("can the trigger happen at all?");
* in simulation, every implication reports `[VL_TRIGGERED]` the first time
  its antecedent completes, and the judge lists any that `never_triggered`.

---

## 4. The SVA subset: the main design decision of M1

**Fact discovered on day one:** open-source Yosys cannot parse
`assert property (@(posedge clk) ...)`. Commercial formal front ends
(Verific, inside Jasper or VC Formal) can.

Options:

1. Use only immediate assertions inside `always` blocks. That loses the temporal language the LLM will write.
2. Install a newer front end plugin. Fragile, and still partial.
3. **Define a strict subset of SVA and compile it ourselves into plain logic.** Chosen.

What the subset allows: one clock, an optional `disable iff`, a sequence of
boolean terms joined by fixed `##N`, at most one `|->` or `|=>`, and the
sampled functions `$past $rose $fell $stable $changed` on single ports
(plus `$onehot`, `$onehot0`). Only **ports and parameters** may appear.

Why this is a *good* decision, not a workaround:

* **The parser is the quality gate.** The old project used regex rules to
  reject bad assertions, and the LLM kept finding forms the rules missed
  (`!arvalid` slipped past a rule written for `!(arvalid && arready)`). A
  grammar *accepts a known-good language*, so there is nothing to slip past.
  Try `python -m veriloop check designs/fifo --props <file>` with a property
  that uses an internal signal or `##[1:3]`. Read the error message.
* **Ports-only properties describe the spec, not the implementation.** They can
  be run unchanged against *any* candidate implementation, which is exactly what
  judging an LLM repair (M4) needs.
* **One monitor, three tools.** The compiled monitor uses only registers
  and wires, so Icarus and Yosys run identical checking logic (Vivado should too; untested).

### How compilation works (read this with the code open)
Here is `a_count_up` compiled (trimmed):

```systemverilog
reg [3:0] vl_h_count_1;                         // history: count one edge ago
always @(posedge clk) vl_h_count_1 <= count;

wire vl_a_count_up_t0 = (wr_en && !full) && !(rd_en && !empty);  // antecedent, offset 0
reg  vl_a_count_up_t0_d1;                       // ...delayed by one edge
always @(posedge clk) vl_a_count_up_t0_d1 <= vl_a_count_up_t0;
wire vl_a_count_up_t1 = (count == (vl_h_count_1) + 1);  // consequent, offset 1

wire guard = !(!rst_n) && (vl_age_0 >= 1);      // see "reset" below
wire ok    = !(vl_a_count_up_t0_d1) || vl_a_count_up_t1;
always @(posedge clk) if (guard) a_count_up: assert (ok);   // formal
// simulation: if (guard && !ok) $display("[VL_SVA_FAIL] a_count_up ...")
```

The idea: every term sits at a fixed **offset** from the start of an attempt.
Judge the attempt at its *last* offset L. Any earlier term is delayed by
(L − offset) cycles through a chain of 1-bit registers. `$past(x, n)` becomes
an n-deep history register of x.

### Reset handling: sound but slightly incomplete
`vl_age_0` counts how many consecutive edges reset has been inactive. An
attempt is judged only if its whole history window is reset-free. Real SVA
would let `$past` look back into the reset period. We skip those few
attempts instead. Consequence: we can miss a bug in the first cycles after
reset, but we never report a false failure. Say this unprompted in an interview.

### "Who checks the checker?" Differential testing
A compiler bug would make every verdict wrong. So `veriloop/refsem.py`
re-implements the subset's meaning directly in Python, sharing no code with
the compiler. `tests/test_monitor_differential.py` builds 30 random
properties per seed, drives a random 400-cycle trace into both, and demands
the *same failing edges*. 5 seeds × 30 properties: identical. That is
**differential testing**: two independent implementations of one
specification, checked against each other.

When this test first ran, it failed. The cause was a test-harness timescale
bug (times printed in picoseconds), not the compiler. It is worth knowing
that the first thing a differential test catches is often its own setup.

---

## 5. The simulation judge: PASS needs positive evidence

Read `veriloop/judge.py` top to bottom; it is short.

* **Nonce.** Each run makes a fresh random 64-bit number and passes it to the
  testbench (`+NONCE=`). The testbench must print
  `VL_RESULT nonce=<that number> checks=N errors=0`. A stale log, a replayed
  log, or a line printed by the design cannot carry the right nonce.
  `test_result_with_stale_nonce_is_inconclusive` proves the rule.
* **Safety screen** (`safety.py`). Candidate RTL may not contain `$display`,
  `$finish`, `initial`, hierarchical references, `` `include `` and so on.
  Mutant `m6_unsafe_print` tries to print a fake `VL_RESULT` and is
  `REJECTED_UNSAFE` before it compiles. It is a screen, not a sandbox.
* **Statuses.** `FAIL` means a real functional failure was *observed*.
  `COMPILE_ERROR`, `TIMEOUT` and `INCONCLUSIVE` mean "we learned nothing about
  function". In mutation scoring (M2) only `FAIL` counts as a kill.
  This rule was in your old project; it is the most important habit to keep.
* **Minimum checks.** A testbench that exits after 3 checks proves nothing.
  Fewer than `min_checks` → `INCONCLUSIVE`.
* **Evidence.** Each run writes `evidence.json` with SHA-256 hashes of every
  input, the tool versions, both command lines, the nonce and the seed.

## 6. The testbench: two industry habits

* **Drive on the falling edge.** The testbench changes inputs at `negedge clk`,
  so on the rising edge the design and the monitors all see settled values.
  Driving on the same edge the design samples creates **race conditions**:
  results depend on the simulator's event order.
* **Coverage closure, for real.** At first, seed 11 never hit
  `c_empty_after_full` (full, then empty exactly 8 cycles later). Random traffic
  almost never issues 8 reads in a row. Fix: a **directed burst** every 1,000
  cycles (fill, then drain). After the fix, 20 out of 20 seeds hit all four
  covers. That loop is the daily routine of DV work: random stimulus finds
  most things, coverage shows the holes, directed tests fill them.

---

## 7. Numbers you should be able to quote

| What | Result |
|---|---|
| Golden simulation | 20/20 seeds PASS, ~5,500 checks each, all covers hit |
| Golden formal | 6/8 assertions PROVEN (one via lemma), 2 BOUNDED (need internal invariant), 0 FAILED; all covers and vacuity probes REACHED |
| 5 functional hand mutants | caught by both simulation and formal |
| Forged-PASS mutant | rejected before compiling |
| Monitor compiler | matches independent semantics on 150 random properties |

Caveat to state yourself: five hand mutants is a sanity check, not a mutation
score. M2 produces a real score with a confidence interval.

---

## 8. Interview questions, with answers to practise

1. **What is the difference between `|->` and `|=>`?**
   `|->` checks the consequent on the same edge as the antecedent ends; `|=>` checks it one edge later. `a |=> b` equals `a |-> ##1 b`.
2. **What is a vacuous pass and how do you detect it?**
   An implication whose antecedent never occurs passes without checking anything. Detect it with a cover on the antecedent; here, a formal vacuity job plus `[VL_TRIGGERED]` tracking in simulation.
3. **Explain k-induction. Why can it fail on a correct design?**
   Base case: holds for k cycles from reset. Step: k good states cannot lead to a bad one. It fails on correct designs because the step may start in unreachable states. The fix is to strengthen with invariants or lemmas (the `count = 15` example).
4. **What does BOUNDED mean, and is it good enough?**
   No failure within N cycles of reset; not a full proof. Good enough only if N exceeds the design's sequential depth, which is about how many cycles it takes to reach any state. Otherwise report it as weaker evidence.
5. **Why did you write your own SVA compiler?**
   Open-source Yosys does not parse concurrent SVA. A strict subset gives one checking implementation across three tools, and makes the parser itself the quality gate for LLM output. It is validated by differential testing.
6. **What can your subset NOT express?**
   Unbounded or ranged delays (`##[1:$]`, liveness), repetition (`[*n]`), internal signals, multiple clocks, local variables in sequences.
7. **Why ports only?**
   Spec-level, implementation-independent, reusable on any candidate design. Cost: some properties cannot be proven without white-box lemmas.
8. **Why a nonce?**
   So a PASS line cannot be faked or replayed. Only the current run knows the number.
9. **Why is a simulator exit code of 0 not a PASS?**
   Simulators exit 0 after `$finish` even when checks failed, and a testbench can end early. PASS needs positive evidence.
10. **What is a race condition in a testbench and how did you avoid it?**
    When the result depends on the order the simulator processes same-time events. Drive inputs on the opposite edge from the one the design samples.
11. **How do you know your checker is right?**
    Differential testing against an independent Python model of the semantics, plus mutants that each judge must catch.
12. **What would you do with a commercial formal tool?**
    Use full SVA natively, add white-box helper assertions to close the BOUNDED data properties, and use its equivalence checker for repair grading.

## 9. Exercises (do these yourself, then tell me your answers)

1. Run `python -m veriloop formal designs/fifo` and open one `vacuity_*` and one
   `assert_*` folder under `runs/`. Find the `.sby` file, the generated monitor,
   and the log line that gave the verdict.
2. Write one new property for requirement R4 in the subset. Run `check`, then
   `formal`. If it fails, open `trace.vcd` (GTKWave or the Vivado viewer) and
   explain the counterexample in words.
3. Deliberately write a *vacuous* property, one whose antecedent cannot happen
   (hint: `full && empty`). What does each judge say?
4. Make mutant m7 yourself: change one line of `rtl/fifo.sv` so that a simulation
   with seed 1 still PASSes but formal finds a FAIL. Explain why simulation missed it.
5. Without looking: draw the compiled monitor for
   `a |-> ##2 b` on paper (registers and the final check).
