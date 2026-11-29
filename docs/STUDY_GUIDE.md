# VeriLoop: top-down study guide

Seven parts, in the order you would explain the project at a whiteboard: the judge first (why anything can be trusted),
then the property compiler, formal, mutation scoring, the LLM routes, repair, and finally the results. Each part says what
to read and what to be able to say. Part 8 is the interview drill (15 questions); part 9 is the honest weaknesses.

Keep three files open: `README.md` (the overview), `docs/ARCHITECTURE.md` (the data-flow picture) and `docs/RESUME.md`
(every number, with its folder). Every term is defined the first time it appears.

## 0. The 30-second pitch (memorise this)

> "LLMs can write SystemVerilog assertions and propose RTL bug fixes, but they are confidently wrong often enough that you
> can't trust them. I built VeriLoop, a verification loop where an independent judge decides every verdict with tools the
> model can't fool: a nonce-bound testbench, formal proofs, and formal equivalence against a reference. I measure assertion
> quality by mutation testing on a sealed held-out bug set, and I grade repairs by equivalence, which catches fixes that
> pass the tests but are still wrong. On four designs, two models write assertions that catch 23-86% of held-out bugs,
> depending on the design, and a weak test environment accepted wrong fixes (4 of 20 for one model) where the full one
> accepted none."

---

## 1. The judge: why any verdict can be trusted

**Idea.** *Verification* means showing a design does what its spec says. You need an **oracle**, something that knows the
right behaviour independently of the design. The trap with LLMs is letting the thing being judged become its own oracle.
VeriLoop's rule: the model proposes, the judge decides, and the judge's tools do not depend on the model.

| Who might be wrong | What checks it |
|---|---|
| the model's assertions | grammar gate -> formal proof on the reference -> mutation testing on held-out bugs |
| the model's bug fix | visible checks (testbench, properties) -> hidden formal equivalence with the reference |
| a candidate design trying to cheat | safety screen (no `$display`, `initial`, hierarchical references) + a random nonce on the PASS line |
| my property compiler | differential testing vs a Python model; cross-check vs Vivado XSim's native SVA |
| my own test environment | mutation testing (it found holes in my arbiter environment) |
| the network or the provider | typed errors, cut-off replies = infrastructure, never a model failure |

**Read:** `veriloop/judge.py`, `veriloop/safety.py` (docstrings and `run_sim`). **Be able to say:** what PASS requires (one
result line with the right nonce, enough checks, zero errors) and why exit code 0 is not enough.

## 2. The SVA subset and its compiler

**Why.** Open-source Yosys can't parse clocked SVA. So VeriLoop accepts a strict subset and compiles each property into
plain Verilog: history registers, delay pipelines, one checking condition. One monitor runs in Icarus, SymbiYosys and XSim.

**SVA in plain words.** `@(posedge clk)`: sample just before each rising edge. `disable iff (!rst_n)`: off during reset.
`a |-> b`: if `a` now, `b` now. `a |=> b`: `b` next cycle. `##N`: N cycles later. `$past(x,N)`: x, N cycles ago.
**Vacuity**: `a |-> b` passes forever if `a` never happens.

**The gate.** The parser rejects anything outside the grammar with a message that teaches the allowed form. A grammar
accepts a known-good language; a blacklist has to guess every bad pattern.

**Grammar v5** added bounded ranges in a consequent (`##[1:4]`, compiled as alternatives) and **helper registers**
(`helper last_load [7:0] = pwdata when (psel && penable && pwrite && paddr == 4'h0);` latches the value written to
LOAD, so a property can compare against it later, e.g. `(psel && penable && !pwrite && paddr == 4'h0) |-> (prdata ==
last_load)`; both accepted by the gate, grammar v5, on apb_timer's ports), at most 4 per answer.

**Reset rule.** An attempt is checked only if reset was off for its whole history window: sound (no false failure),
slightly incomplete.

**Read:** `veriloop/sva_subset.py` (module docstring; `parse_property`, `compile_monitor`), `tests/test_monitor_differential.py`,
`docs/lessons/L01_judge_core.md`. **Be able to say:** how `a |=> b` becomes a register and a condition.

## 3. Formal verification

* **BMC** (bounded model checking): is there any input sequence of N steps from reset that breaks the property?
* **k-induction**: base case = BMC; step = if the property held for k cycles in a row from *any* state, can it fail next?
  If not, it holds forever. It fails on correct designs when it starts from **unreachable states** (FIFO: `count = 15`
  in a 4-bit counter). Fix: **lemma reuse** (assume already-proven properties) or PDR.
* **PDR / IC3**: builds an inductive invariant automatically instead of using a fixed depth. Proved the FIFO data
  properties and the UART's 40-cycle frame properties.
* **Verdicts**: PROVEN, FAILED (with a counterexample waveform), BOUNDED (no proof; never scored), ERROR (never a pass).
* **Covers and vacuity**: every implication gets a cover on its trigger; unreachable means vacuous, and the property is set aside.
* **Environment assumptions** (APB): `assume property` says which inputs are legal (the bus master's rules). Hand-written,
  hashed, never written by the model, and each one has a cover to show it does not over-constrain.

**Read:** `veriloop/formal.py` (docstring, `run_formal`), `veriloop/assumptions.py`. **Result to know:** all reference
assertions PROVEN unbounded (`results/1116-115513_golden_reference` for the first three designs).

## 4. Mutation testing: how quality is measured

* A **mutant** is the design with one small deliberate bug (from the syntax tree: `==`->`!=`, `&&`->`||`, a constant
  changed, a register update removed, ...). A property set **kills** a mutant if one of its properties fails on it.
* **Fairness**: *stillborn* mutants (do not synthesize) and *equivalent* mutants (formally identical to the reference, so
  nothing could ever catch them) are excluded.
* **Sealing**: each mutant goes to dev or held-out by a hash of its content; the manifest stores every hash and a seal of
  the held-out set. Anything you look at while improving stops being an unbiased test, so prompts, grammar and environment
  are tuned only on dev results and reference failures.
* **Statistics**: small n, so every rate has a **Wilson 95% interval** (17/17 is "82-100%", not "100%"). Pooling samples
  over the same mutants makes intervals too narrow; the docs say so each time.

**Read:** `veriloop/mutate.py`, `veriloop/qualify.py` (`load_manifest`, `run_kill_matrix`), `veriloop/stats.py`.
**Story:** mutation testing found that nothing in my arbiter environment checked behaviour during reset or the first grant
after it; I fixed it and marked that reference score as no longer blind (`results/HISTORY.md`, 2026-11-13).

## 5. The LLM routes for assertions

* **Route A** (headline): spec + ports -> gate (2 fix rounds for syntax only) -> golden check -> keep the proven -> score
  on held-out. Failed properties are never fed back.
* **Route B** (v1 only): feedback with counterexamples from the reference. It leaks the reference's behaviour, so it is reported apart.
* **Route D**: feedback from the spec's own **worked examples** (tables of port values per clock edge, each checked true on
  the reference first). A property that fails on an example contradicts the spec, so it can go back to the model without any
  RTL, counterexample or mutant. Unknown cells are handled so that no false failure is ever sent (0 of 206 proven properties flagged).
* **Term splitting** (offline): `a |-> b && c` failed? Check `a |-> b` and `a |-> c` separately and keep what proves.
* **Union of k**: a mutant counts if any of k samples kills it (sound, since each kept property is proven).

**Read:** `veriloop/gen_sva.py` (`generate_sva`, `_gate`, `_classify`), `veriloop/route_d.py`, `veriloop/example_oracle.py`,
`veriloop/split_rescore.py`.

## 6. Repair

* **Cases frozen before any model call**: hand-written realistic bugs (checked fair, then hashed) and dev mutants.
* **Loop**: failing checks + a counterexample table -> the model returns the whole module -> guard (same ports, safe,
  compiles) -> **visible judge** -> up to 3 attempts.
* **Hidden grade**: formal equivalence. A **miter** runs both designs on the same inputs and asserts equal outputs every
  cycle; **care conditions** skip outputs the spec leaves undefined (FIFO `rd_data` when empty). Passes visible + equivalent
  = CORRECT; passes visible + different = **PLAUSIBLE_INCORRECT**.
* **Two visible judges**: full (testbench + all properties) and weak (a reduced property set, no testbench).

**Read:** `veriloop/repair.py`, `veriloop/equiv.py`, `veriloop/repair_plan.py`, `veriloop/repair_report.py`.

## 7. The results (quote these with their folders)

| What | Number | Where |
|---|---|---|
| SVA route A, held-out, pooled (gpt-oss / Nemotron) | UART 82% / 86%; arbiter 56% / 51%; APB 23% / 49% | RESUME 10.1, 11.2 |
| Route D (same order) | UART 96% / 100%; arbiter 60% / 67%; APB 30% / 51% | RESUME 10.1, 11.2 |
| Reference properties on the same held-out mutants | UART 25/25, arbiter 12/12, APB 41/43 | RESUME 1, 11.1 |
| Repair, full judge, solved | v2: gpt-oss 34/37, Nemotron 33/37 (lower); APB: 11/14 each (lower) | RESUME 10.2, 11.3 |
| Wrong fixes passing the full judge | 0 in every run | RESUME 4, 10.2, 11.3 |
| Weak judge: cases it cannot see | 17/37 = 46% [31-62%] | RESUME 4 |
| Weak judge: wrong fixes it passed | Gemma 4/20, gpt-oss 1/20, Nemotron 0/20 (UART); 0/20 (APB) | RESUME 4, 10.2, 11.3 |
| Checking the checker | 24/660 uncompilable accepted properties (fixed); XSim 48/48 identical | RESUME 2 |
| APB helper-cap sensitivity | cap 4 -> 8: held-out unchanged | RESUME 11.2, `results/1127-114001_helpercap` |

**Three findings to tell as stories:** (1) *UART vs arbiter*: UART failures were one wrong late term or a contradiction
with an example, fixed by splitting and route D (96-100%); arbiter failures are logic errors nothing moved. (2) *Weak
verification fails twice*: it misses bugs outright, and it accepts fixes that break something it cannot see (all of
Gemma's 4 wrong fixes made the same data-path mistake). (3) *I caught my own errors*: a cut-off reply scored as a 24%
sample, a gate that accepted uncompilable properties, a `$past(x,5)[0]` form that is not legal SVA.

---

## 8. Interview drill: the 15 most likely questions

1. **Walk me through VeriLoop.**
   Pitch (part 0), then the data-flow picture in `docs/ARCHITECTURE.md`, then one result: on the UART both models reach
   82-86% held-out kill rate from the spec alone, and 96-100% with feedback from the spec's examples
   (`results/1120-120216_v3_summary`). End with what it does not claim (part 9).

2. **Why not trust an assertion that passes on the RTL?**
   Passing on the RTL means "true of this implementation", not "required by the spec"; if the RTL has a bug, the assertion
   may encode it. So assertions come from the spec only, are kept only if proven on a reference, and are scored on bugs the
   model never saw. Code: `gen_sva.py` (`_classify`); folders: any `results/*_campaign`.

3. **How do you measure assertion quality?**
   Mutation testing: inject small bugs, count how many the assertions catch. Stillborn and equivalent mutants are excluded,
   the held-out set is sealed by hash, and every rate has a Wilson interval. Code: `mutate.py`, `qualify.py`, `stats.py`;
   e.g. `results/1123-213337_campaign` (APB, gpt-oss: 79/344 = 23% [19-28%]).

4. **What is vacuity and how do you detect it?**
   An implication whose trigger can never happen passes forever and proves nothing. Every implication gets an automatic
   formal cover on its antecedent; if the cover is unreachable, the property is set aside as VACUOUS. Code: `formal.py`
   (vacuity covers); the helper-cap run found 2 vacuous recovered properties (`results/1127-114001_helpercap`).

5. **Explain k-induction and why it fails on correct designs.**
   Base: no failure in the first k cycles. Step: k good cycles from any state imply a good next cycle. The step can start from
   unreachable states (a FIFO count of 15 in a 4-bit counter), so a true property "fails". Fix with lemmas (assume proven
   facts) or PDR, which finds the invariant itself. Code: `formal.py`; `results/1116-115513_golden_reference` (25 by
   induction, 10 by PDR).

6. **Why your own SVA subset instead of full SVA?**
   Open-source Yosys can't parse clocked SVA. The subset compiles to plain Verilog that runs in Icarus, SymbiYosys and XSim,
   and the parser doubles as a quality gate. The cost: no unbounded delays or sequence operators, ports only plus 4 helpers.
   Code: `sva_subset.py`.

7. **How do you know your compiler is right?**
   Three checks: differential testing against an independent Python semantics on random properties and traces
   (`tests/test_monitor_differential.py`); a cross-check against Vivado XSim's native SVA, 48/48 identical after fixing an X
   difference and a testbench reset race (`results/1116-114716_xsim_check`); and a sweep of all 660 accepted properties,
   which found 24 that did not compile (fixed).

8. **What is an equivalent mutant and why exclude it?**
   A mutant that behaves exactly like the original, for example a changed reset value of a register that is always reloaded
   before use. No test can catch it, so counting it would unfairly lower every score. It is proven equivalent formally and
   excluded. Code: `qualify.py`, `equiv.py`; counts in RESUME 1 and 11.1.

9. **How do you grade a repair, and what is a plausible-but-incorrect fix?**
   Visible judge first (testbench + properties). A fix that passes is then checked by formal equivalence with the reference
   (a miter, with care conditions). Passes but not equivalent = plausible-but-incorrect. Example: Gemma fixed the reported
   UART bug and made `tx` read the live input instead of the latched byte (`results/1116-114703_posthoc_full_judge`).

10. **What did the weak judge show?**
    Weak verification fails twice: 17 of 37 bugs never reach repair because the weak judge cannot see them, and some fixes
    it accepts break something it cannot see (Gemma 4/20 on the UART; the full judge rejects all 4). Under the full judge,
    0 wrong fixes in every run. Folders: `results/p5_nvidia`, `results/q1_cerebras`, `results/q2_*`.

11. **Why seal the held-out set, and what can you tune on?**
    Anything you look at while improving stops being an unbiased test. Prompts, grammar and environment change only because
    of dev results, reference failures or gate errors, never held-out escapes, and every change is logged with its reason in
    `results/HISTORY.md`. The mutant manifest's seal makes a moved or edited mutant fail to load (`qualify.load_manifest`).

12. **How do you give the model feedback without leaking the answer?**
    Route D: the spec contains worked examples (checked true on the reference). A property that fails on an example
    contradicts the spec, so it goes back with the example rows, never with RTL, a counterexample from the reference or a
    mutant. Unknown cells cannot cause a false failure. Code: `route_d.py`, `example_oracle.py`; audit
    `results/1119-100458_oracle_audit` (0 of 206 flagged).

13. **Why did the UART go to 100% but the arbiter didn't?**
    UART failures were fixable by method: one wrong late term in a long frame property (term splitting rescues it) or a
    misread of the spec (an example contradicts it). Arbiter failures are logic errors: gpt-oss never checks the first grant
    after reset in any of 8 samples, and no input change moved that. RESUME 10.1; `results/1120-120216_v3_summary`.

14. **On the APB timer, is the gap the grammar or the model?**
    The models declare more helper registers than the grammar's cap of 4 allows. An offline check raised the cap to 8 and
    re-gated only what the cap had dropped: 24 items passed, 6 proved, 16 failed on the reference, and no held-out score
    changed. So it is the models. `helper_cap.py`; `results/1127-114001_helpercap`.

15. **What would you do differently, or with commercial tools?**
    More designs written by someone else, more samples and models, and repeated repair runs. With Jasper or VC Formal: full
    SVA (sequences, unbounded liveness), white-box helper assertions, and sequential equivalence on bigger blocks. For an AXI
    subsystem: protocol assumptions as here, a scoreboard model, multiple clocks.

## 9. Honest weaknesses (say them before you are asked)

* **Same author everywhere.** I wrote the specs, the reference RTL, the testbenches, the reference properties and the
  realistic bugs. Mutants are mechanical and sealed, but the environment they score against is mine, and a reviewer session
  (not an independent team) checked it.
* **Small n.** 6-8 samples per model and design, one repair run per case. Pooled intervals share mutants and are too narrow.
  Differences of a few points between models or routes are noise.
* **Two models per phase, each on one provider.** Model and provider are confounded; no ranking is claimed.
* **Four small single-clock designs**, and a subset of SVA. The results describe these benchmarks.
* **Bounded and timing effects.** Some kill checks end near the 600 s limit; one APB mutant's verdict flips between runs
  (147 vs 148), and that is reported, not hidden.
* **Route B leaks** the reference's behaviour; it is reported only in the v1 section, never as a headline.

**Code-reading map** (if asked to show code): gate `sva_subset.parse_property`; compiler `compile_monitor`; nonce
`judge.run_sim`; proofs `formal.run_formal`; miter `equiv.miter_text`; seal `qualify.load_manifest`; assumptions
`assumptions.with_assumptions`; example oracle `example_oracle.check_on_examples`; route D `route_d.refine_route_d`.
