# VeriLoop: architecture

VeriLoop is a judge-centred loop for LLM-assisted RTL verification and repair. This file explains how the pieces fit,
from the one idea everything hangs on down to each module. The numbers it produced are in `docs/RESUME.md`; the reasons
behind each change are in `results/HISTORY.md`.

## The one idea everything hangs on

**The judge never trusts the thing it is judging.** The LLM proposes. The judge decides, using tools whose answers do not
depend on the LLM:

* a **simulator** (Icarus Verilog) running a trusted self-checking testbench whose PASS line carries a fresh random nonce;
* a **formal engine** (SymbiYosys + Yosys + an SMT solver) that proves a property for all time (k-induction or PDR),
  refutes it with a counterexample waveform, or reaches a cover;
* **formal equivalence** against the reference design, the hidden grade of a repair.

And the judge itself is checked: its property compiler against an independent Python model and against Vivado XSim's
native SVA, its gate against every property it ever accepted.

## Data flow (one picture)

```
  designs/<d>/spec_v2.md ----------------------------+--------------------------------------+
  (requirements R1..Rn + worked-example tables,      |                                      |
   each example checked on the reference: spec_examples)                                    |
        |                                            |                                      |
        v                                            |                                      v
  prompt (spec + port table + parameters;            |                    REPAIR: prompt (spec + buggy RTL +
  never RTL, tests, mutants or formal results)       |                    failing checks + counterexample table)
        |                                            |                                      |
        v                                            |                                      v
  LLM client (llm.py): cassette of every call, typed errors, network-wait guard,            LLM client (same)
  spend ledger, TRUNCATED = infrastructure                                                  |
        |                                            |                                      v
        v                                            |                    guard: same module and ports,
  GATE (sva_subset.py, grammar v5)                   |                    safety screen, compiles
  rejected -> error message -> fix round (<= 2)      |                                      |
        |                                            |                                      v
        |  ROUTE D only: example_oracle plays each   |                    VISIBLE JUDGE: full (testbench + all
        |  assert on the spec's example tables;  <---+                    reference properties) or weak
        |  contradictions -> feedback (<= 2 rounds)                       (ablation properties, formal only)
        v                                                                 fail -> next attempt (<= 3)
  GOLDEN CHECK on the reference RTL (formal.py)                                             |
  + sealed environment assumptions (assumptions.py)                                         v
  + automatic vacuity cover per implication                               HIDDEN GRADE: equiv.py, formal
  keep PROVEN, non-vacuous; set aside FAILED / VACUOUS / BOUNDED          equivalence vs the reference
        |                                                                 -> CORRECT / PLAUSIBLE_INCORRECT /
        |  offline: term splitting (split_rescore.py) keeps                  RESET_ONLY_DIFFERENCE
        |  the proven parts of a FAILED assert                                              |
        v                                                                                   v
  KILL MATRIX (qualify.py) on the sealed HELD-OUT mutants                 repair_report.py: upper / lower
  (formal kill mode, PDR limit 600 s; INVALID = tool error)               bounds for cut-off replies
        |
        v
  reports: campaign report, union of k (union.py), indicators on DEV mutants (indicators.py), v3_summary.py
```

## 1. The SVA subset: gate and compiler (`veriloop/sva_subset.py`, `refsem.py`)

Open-source Yosys cannot parse clocked SVA such as `assert property (@(posedge clk) a |=> b)`. Instead of depending on a
commercial front end, VeriLoop accepts a **strict subset** of SVA and compiles each property into plain synthesizable
monitor logic: history registers, delay pipelines and one checking condition. The same monitor runs in Icarus, in
SymbiYosys and in Vivado XSim.

```
[label:] assert|assume|cover property (
    @(posedge CLK) [disable iff (BOOL)]  SEQ [ |-> | |=> SEQ ] );
SEQ  := [##N] BOOL { ##N BOOL }                 N = fixed integer, at most 64
BOOL := expression over PORTS, PARAMETERS and helper registers,
        plus $past(port[,N]) $rose $fell $stable $changed $onehot $onehot0
```

* **The parser is the quality gate.** Anything outside the grammar is rejected with a specific message that teaches the
  allowed idiom. A grammar accepts a known-good language; a regex blacklist has to guess every bad pattern in advance.
* **Ports and parameters only.** Properties describe the spec at the boundary and never peek at internals, so they run
  unchanged on any candidate implementation.
* **Sound but slightly incomplete near reset.** An attempt is checked only if reset was inactive for its whole history
  window (`$past` could otherwise look back into reset). The Python reference semantics (`refsem.py`) implements the same
  rule; `tests/test_monitor_differential.py` compares the two on random properties and traces.

### Grammar v5 (v2): bounded ranges and helper registers

v4 (v1) had fixed delays only. v5 adds two things the models kept reaching for:

* **Bounded ranges in a consequent**: `start |-> ##[1:4] done`. Compiled as alternatives: each choice of delay is one
  branch, and the consequent holds if any branch holds (at most 16 delays per range, 32 branches per property).
  Unbounded ranges (`##[1:$]`) and the sequence operators (`or`, `intersect`, `throughout`, ...) stay out.
* **Helper registers**: `helper NAME [W-1:0] = EXPR when COND;` declares a register that captures `EXPR` at every edge
  where `COND` is true. A property can then compare against "the value latched when the request was accepted", which
  ports alone cannot say. **At most 4 helpers per answer** (`MAX_HELPERS`); the cap was fixed before the APB timer
  existed, binds there, and an offline sensitivity check (`helper_cap.py`, cap 8) showed it is not what limits the scores.

## 2. Judge: simulation (`judge.py`, `safety.py`)

* The safety screen (pyslang syntax tree) rejects candidate RTL with system tasks (`$display`, `$finish`, ...),
  hierarchical references or `initial` blocks, so a design cannot print a fake PASS.
* A fresh 64-bit nonce and a seed go to the testbench through plusargs. PASS requires exactly one result line with the
  right nonce, at least `min_checks` checks, zero testbench errors and zero monitor failures. Exit code 0 alone is never success.
* Statuses: PASS, FAIL, COMPILE_ERROR, TIMEOUT, INCONCLUSIVE, REJECTED_UNSAFE, INTERNAL_ERROR. Every input file is hashed
  into the evidence record.
* The monitor follows SVA's four-state rule: an unknown (`x`) boolean is false, so an `x` consequent fails (this exposed
  a time-0 reset race in all three original testbenches, since fixed).

## 3. Judge: formal (`formal.py`)

One SymbiYosys job per assertion:

* **PROVEN**: holds for all time (k-induction with lemma reuse, then PDR if induction does not close).
* **FAILED**: a counterexample waveform (VCD) exists.
* **BOUNDED**: no failure up to depth N, but no proof. Weaker evidence; never scored.
* **ERROR**: the tool failed. Never counted as a pass; in a kill matrix it makes the mutant INVALID for that detector.

Every implication also gets a **vacuity cover** on its antecedent: an assertion whose trigger can never fire proves
nothing. Time limits: golden PDR 600 s; kill-mode PDR 600 s since 2026-11-17 (a check that runs out falls back and is
recorded, so a near-limit verdict is visible).

### Sealed environment assumptions (`assumptions.py`, v3 phase 2)

Some designs are specified only for legal traffic. An APB slave assumes the master keeps `PADDR` stable through the access
phase and raises `PENABLE` only after `PSEL`. A formal tool that may drive any input finds "counterexamples" no real master
produces. So:

* the assumptions are **hand-written in one file** (`designs/apb_timer/props/apb_timer.assume`, 4 assumes), **hashed** in
  `design.json`, and the hash is checked at every use;
* they are merged into every formal run, simulation and equivalence check;
* **the model never writes assumptions**: a model-written `assume` is refused and kept out of the golden check (otherwise a
  model could "prove" its property by assuming it);
* every assumption has a **cover** that must be reached with all assumptions in force, which shows they do not
  over-constrain (`assumptions-check`).

## 4. Mutation qualification (`mutate.py`, `qualify.py`)

* Mutants come from the pyslang syntax tree (9 operator families: ROR, LOR, AOR, BOR, LND, CNI, CRP, SAH, SAC), never
  from regex, so port lists and widths are never mutated.
* **Stillborn** mutants (do not synthesize) and **equivalent** mutants (formally proven identical to the reference, so no
  test can catch them) are excluded.
* Each valid mutant goes to **dev** or **held-out** by a hash of its content. The manifest stores every mutant's SHA-256
  and a seal of the held-out set; editing the RTL or moving a mutant makes loading fail. Nothing is tuned on held-out.
* A **kill matrix** runs every detector (a property set, a testbench) against every mutant and reports kill rates with
  Wilson 95% intervals (`stats.py`).

## 5. The LLM pipelines

### Assertion generation, route A (`gen_sva.py`, `prompts.py`)

Spec + port table -> model -> gate with up to 2 fix rounds (only syntax errors go back) -> golden check on the reference
-> kept properties scored on held-out. FAILED properties are set aside and never fed back in route A. Route A is the headline.

### Term splitting (`split_rescore.py`, offline)

An assertion `a |-> (b && c)` implies `a |-> b` and `a |-> c`. If the whole fails on the reference because one term is
wrong, the parts are golden-checked separately and the proven, non-vacuous ones are kept. Sound because each part is
implied by the original and proven on its own. It rescues one wrong late term in a long UART frame property; it does
nothing for single-term logic errors (the arbiter, the APB timer).

### The example oracle and route D (`spec_examples.py`, `example_oracle.py`, `route_d.py`, `route_d_driver.py`)

The spec (`spec_v2.md`) contains worked examples: small tables of port values per clock edge. Each example is first
**checked on the reference design in simulation**, so only true examples are given to a model.

The example oracle plays such a table into the compiled property monitor (a small "trace player", no design file at all).
A property that fails on an example contradicts the spec itself. Unspecified cells (`-`, or edges hidden in a `...` row)
are handled carefully: every term is evaluated with the unknowns as `x` and under 6 fills (all zeros, all ones, 4 random),
and a failure counts only if no unknown value could change it. Audit: 0 of 206 proven properties are flagged (no false alarms).

**Route D** sends each contradicted assert back to the model with the example rows where it fails, plus one line per
requirement with no assertion; up to 2 rounds; then the normal golden check. **Leak-free by construction**: no request
contains the golden result, a counterexample from the reference, a mutant or any RTL (`tests/test_route_d.py` checks a
rendered request). Route B, by contrast, feeds counterexamples from the reference and is reported only in the v1 sections.

### Repair (`repair.py`, `repair_plan.py`, `bugs.py`, `equiv.py`, `vcd.py`)

* **Cases, frozen first.** Hand-written realistic bugs (each checked fair: caught by the full judge, not equivalent to the
  reference; then hashed) plus dev-split mutants. The plan lists, per judge, which cases the buggy design fails at the start;
  a case the weak judge cannot see is not run under it.
* **Loop**: failing checks + a counterexample table (`vcd.py`) -> the model returns the whole module -> guard -> visible
  judge -> up to 3 attempts.
* **Hidden grade**: formal equivalence (a miter: both designs, same inputs, outputs equal every cycle; with *care
  conditions* where the spec leaves an output undefined, like the FIFO's `rd_data` when empty). CORRECT, PLAUSIBLE_INCORRECT,
  or RESET_ONLY_DIFFERENCE.

## 6. Infrastructure that keeps the numbers honest (`llm.py`, `spend.py`, `repair_report.py`)

* **Cassettes.** Every request and raw reply (tokens, finish reason) is appended to a cassette. Offline commands
  (`rescore`, `split`, `helper-cap`, reports) replay them without the API, and a replay is faithful: a cut-off reply stays cut off.
  Not all of them run on a fresh clone: `split`, `helper-cap` and some reports also read run folders under `runs/`, which is
  not committed (README, "What works on a fresh clone").
* **Typed errors.** RATE_LIMIT, AUTH, NETWORK, TIMEOUT, SERVER, SPEND_CAP, TRUNCATED, ... with the API key scrubbed from
  every message. They are **infrastructure, never model failures**.
* **Truncation.** A reply that ends with `finish_reason = length` hit *our* token budget (mostly hidden reasoning). It raises
  TRUNCATED; the sample is excluded from SVA pooling, and repair reports give an upper bound (excluded) and a lower bound
  (counted as a failure). Found in v1, where one cut-off reply had been scored as a 24% sample.
* **Network-wait guard.** On a campus network a login portal can answer in place of the provider. Certificate checking stays
  on (otherwise the key would go to the portal); the client probes the provider *without* the key until it answers, logs the
  outage in the cassette, and retries the same request.
* **Spend ledger.** For a paid provider every request adds a line (time, purpose, tokens, dollars) to an append-only ledger.
  Before each request the running total plus the worst-case cost of that request must stay under a cap, or the request is not
  sent (SPEND_CAP). No key is ever written there.
* **Rate pacing** per provider (Cerebras: one request per 13 s).
* **Windows path limit.** Kill-matrix folders nest deeply; names are kept short so SymbiYosys's paths stay under 260 characters.

## 7. Offline tools and reports

`union.py` (a mutant counts if any sample's kept properties kill it; sound because every kept property is proven),
`indicators.py` (behaviour indicators from DEV mutants only, lists fixed before any sample was examined), `v3_summary.py`,
`helper_cap.py`, `killaudit.py` (re-ran old kill checks that hit the time limit: 0 changed outcomes), `xsim_check.py`
(compiled monitor vs native SVA in Vivado XSim: 48/48 identical), `audit.py`, `repair_report.py`.

## Benchmarks

| Design | Why it is there |
|---|---|
| Synchronous FIFO | control plus data path; data properties need PDR |
| Round-robin arbiter | fairness and one-hot properties; reset-priority corner cases |
| UART transmitter | long (40-cycle) frames; data captured at acceptance |
| APB timer | a bus protocol with a register map; state visible only through reads; needs environment assumptions |

Every design ships with a spec, reference RTL, a self-checking testbench, reference properties, a sealed mutation manifest,
frozen realistic bugs and a frozen repair plan. The model gets the spec only, never the reference RTL.
