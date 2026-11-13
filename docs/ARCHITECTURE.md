# VeriLoop — architecture

VeriLoop is a judge-centred loop for AI-assisted RTL verification and repair.
It merges the best ideas of two earlier projects:

| Earlier project | Idea kept | Idea dropped |
|---|---|---|
| RTL Verification Agent (SVA generator) | Separate attribution of who caught a bug (LLM SVA vs tool checks vs scoreboard); golden-run gate before mutation; nonce-bound simulation markers | Regex lint as the main quality gate; mutants anchored to exact source text; held-out mutants seen by the designer; DUT-cycle-copying reference model |
| Agent A (repair agent) | Model output is untrusted; raw responses kept; fail-closed statuses; replay results get no benchmark credit | Snippet-anchored text patches; grading by testbench pass or byte-exact hash; single-prompt repair with no bug localisation |

## The one idea everything hangs on

**The judge never trusts the thing it is judging.** The LLM proposes. The judge
decides, using tools whose answers do not depend on the LLM:

* a simulator (Icarus Verilog; the plain-Verilog monitors are also meant for Vivado XSim, not yet tested there) running a self-checking testbench whose PASS marker carries a fresh random nonce;
* a formal engine (SymbiYosys + Yosys + an SMT solver) that proves or refutes properties over *all* input sequences up to a depth, and by k-induction for all time;
* formal equivalence against a reference implementation, for grading repairs (M4).

## Components

```
                 spec.md  (requirements, human-written)
                    |
        +-----------+------------+
        v                        v
  LLM SVA generator         LLM repair proposer
  (M3, untrusted)           (M4, untrusted)
        |                        |
        v                        v
  SVA-subset gate  <---- the JUDGE ---->  RTL safety screen
  (parser/compiler)        |              (pyslang AST)
                           |
          +----------------+-----------------+
          v                v                 v
     simulation        formal prove      formal equivalence
     (nonce-bound)     / cover / BMC     vs reference (M4)
          \                |                 /
           +---------- evidence + verdict --+
                           |
                   mutation qualification (M2):
                   does this property set / testbench
                   actually detect injected bugs?
```

### 1. SVA subset gate (`veriloop/sva_subset.py`)

Open-source Yosys cannot parse clocked SVA such as
`assert property (@(posedge clk) a |=> b)`. Commercial formal tools can.
Instead of depending on one, VeriLoop defines a **small, strict subset** of
SVA and compiles it into plain synthesizable monitor logic (registers plus a
checking condition). One generated monitor runs unchanged in Icarus, in
Yosys formal and, being plain Verilog, should also run in Vivado (not yet tested).

The subset:

```
[label:] assert|assume|cover property (
    @(posedge CLK) [disable iff (BOOL)]  SEQ [ |-> | |=> SEQ ] );
SEQ  := [##N] BOOL { ##N BOOL }          N = fixed integer
BOOL := SystemVerilog boolean expression over PORTS and PARAMETERS,
        plus $past(port[,N]) $rose(port) $fell(port) $stable(port)
        $changed(port) $onehot(expr) $onehot0(expr)
```

Deliberate restrictions:

* **Ports and parameters only.** Properties describe the specification seen at the boundary. They do not peek at internals. That makes them reusable on any candidate implementation, which is exactly what judging a repair needs.
* **Fixed delays only** (`##2`, not `##[1:$]`). Unbounded "eventually" is a liveness property and needs different proof machinery.
* Anything outside the grammar is **rejected by the parser**, with a specific error message. This replaces the regex blacklist of the old project: the gate accepts a known-good language instead of trying to list every bad pattern.

The generated monitor is **sound but slightly incomplete near reset**. An
attempt is checked only if reset was inactive for its whole history window.
SVA's `disable iff` covers the attempt's duration, but `$past` may look back
into reset. We skip those few checks rather than risk a false failure. The
Python reference evaluator implements the same rule, and the tests compare
them.

### 2. Judge — simulation (`veriloop/judge.py`)

* Screens candidate RTL with pyslang: no system tasks such as `$display`, `$finish` or `$value$plusargs` in the design, no hierarchical references, no `initial` blocks. A design cannot print a fake PASS.
* Passes a fresh 64-bit nonce and a seed to the testbench through plusargs.
* PASS requires: compiled, finished, exactly one `VL_RESULT` line carrying the right nonce, at least `min_checks` checks, zero testbench errors, zero monitor failures.
* Statuses: `PASS`, `FAIL`, `COMPILE_ERROR`, `TIMEOUT`, `INCONCLUSIVE`, `REJECTED_UNSAFE`, `INTERNAL_ERROR`. An exit code of 0 is never treated as success on its own.
* Every input file is SHA-256 hashed into the evidence record.

### 3. Judge — formal (`veriloop/formal.py`)

For each assertion it runs one SymbiYosys job:

* `PROVEN`: k-induction succeeded, so the property holds for all time.
* `FAILED`: a counterexample trace (VCD waveform) was found.
* `BOUNDED`: no failure up to depth N, but induction did not close. That is weaker evidence, and the report says so.
* `ERROR`: the tool failed. This is never counted as a pass.

For each implication it also runs a **vacuity cover**: can the antecedent
happen at all? An assertion whose trigger can never fire proves nothing.

## Benchmarks

| Design | Why it is there | Milestone |
|---|---|---|
| Synchronous FIFO | Control plus data path; classic interview topic | M1 |
| AXI4-Lite slave (from the old project, licensed) | Real protocol, independent channels | M5 |
| Round-robin arbiter | Fairness and one-hot properties; small enough for full proofs | M5 |

Every design ships with `spec.md` (requirements), `vplan.md` (verification
plan), reference RTL, a self-checking testbench and hand-written reference
properties. The LLM gets the spec only, never the reference RTL.
