# Build specification: SVA generation, part 3 (term splitting, spec-example feedback, union of k)

Written by the reviewer on 2026-11-18 for the code session (read, never edit). Same rules as
V2_SPEC.md and CLAUDE.md. Stop at every REVIEW GATE. Choices not written here: take the simplest
option and log "choice made: ...".

Why this part exists (owner's request, reviewer's analysis 2026-11-18): input changes (prompt wording,
grammar v5, examples) gave no consistent gain over sampling noise. Three causes: (1) samples are
bimodal (a sample either captures the data path or not), so 3 samples per arm can't show an effect;
(2) a long property is deleted whole if ONE of its terms is wrong; (3) route A gets no correctness
feedback, only deletion. This part attacks (2) and (3) and fixes the measurement (1).

Order: S1-S6 (no API) -> REVIEW GATE S. U1-U2 (no API). D1-D8 -> REVIEW GATE D (render one request).
M1-M3 (measurement). R1-R3 (runs, owner's go per run). E3 and route C are PAUSED until R is done.

---------------------------------------------------------------------------------------------------
## S. Term splitting ("salvage"): keep the correct terms of a property that fails as a whole

Fact used: for an assertion with an implication and a FIXED-delay consequent (no ranges),
`A |-> T1 ##d1 T2 ##d2 T3` holds exactly when each of `A |-> T1`, `A |-> ##d1 T2`, `A |-> ##(d1+d2) T3`
holds (each consequent term at its own fixed offset). So a failing property can be split into one
property per consequent term, and each term can be judged on its own.

S1. `sva_subset.split_consequent(p: Property) -> list[Property]`:
    - Only for `kind == "assert"`, `implication` in ('|->', '|=>'), `len(p.consequent) >= 2`,
      `p.alternatives == []`. Otherwise return `[p]`.
    - Part k: name `f"{p.name}__t{k}"`, same clock, disable, antecedent (same Terms and offsets),
      same implication, `consequent = [p.consequent[k]]` (its ABSOLUTE offset unchanged), helpers as
      the original. `source` = printed text (S2).
S2. `sva_subset.property_text(p) -> str`: print a Property back as subset text:
    `NAME: assert property (@(posedge CLK) disable iff (D) A0 ##a1 A1 ... |-> ##k TERM);` where the
    antecedent delays come from consecutive antecedent offsets, and k = TERM.offset - last antecedent
    offset (for `|=>`, print `|->` with k, which is the same check, or `|=>` with k-1 when k >= 1; pick
    one and log it). Covers/plain asserts print as they are. Test: for every multi-term property in the
    gate corpus, `parse_property(property_text(p))` has identical terms and offsets; and for every part
    from S1, `compile_monitor` accepts it.
S3. Soundness note (write it in the S1 docstring and HISTORY): each part is IMPLIED by the original, and
    the AND of the parts equals the original except near reset (a part has a shorter history window, so
    it is judged a few edges earlier after reset; it is never weaker). Only parts PROVEN on the reference
    are kept, as for every property, so scoring stays sound.
S4. In `gen_sva._classify` (golden step): new option `split_terms: bool`. After the normal golden check,
    for every assert that FAILED (golden) and splits into >= 2 parts: golden-check the parts (same judge,
    same limits, vacuity probe per part) and keep the PROVEN, non-vacuous parts. Record per sample:
    `split_from` = {original: [kept part names]}, counts of parts tried / kept. Passed, bounded and
    vacuous originals are NOT split.
S5. Offline rescore (no API): `rescore <folder> --split-terms` re-runs only the golden step on the
    already gate-accepted properties (`gated.props` of each sample; the model's answers are unchanged),
    then the held-out and dev kill matrices with route-A kept + kept parts. Label `<arm> + split`.
    Run it, alone on the machine, on: v1 (`results/1115-091512_rescore`), E0c, E0 (re-ask folder),
    E1 (both), E2 (both). Never edit the old folders; new folders.
S6. Report per arm and model: route A vs route A + split (held-out per sample and pooled), number of
    failed properties that yielded >= 1 kept part, and the 4 uart_tx data-bit mutants
    (SAH_005_L46, CRP_010_L46, AOR_003_L59, CRP_017_L59) and the 3 arbiter line-34 mutants: killed with
    split? by which part? HISTORY entry. Tests: S1-S4 with ScriptedClient (a property with one wrong
    term keeps its correct terms). REVIEW GATE S.

---------------------------------------------------------------------------------------------------
## U. Union of k samples as the pipeline's reported result (no API)

U1. Extend `union.py` so `union-report` works on any campaign/rescore folder (v2 arms included) and,
    if present, on the `+ split` variant. Per arm/model: single-sample mean, union of all k, and the
    number of samples k.
U2. In every summary from now on, report BOTH "per sample" and "pipeline = union of k" (with k), and say
    which is which. No selection by held-out results (all OK samples are included).

---------------------------------------------------------------------------------------------------
## D. Route D: feedback from the SPEC's worked examples (no reference RTL involved)

The spec_v2 example tables come from the specification. A property that fails on an example trace is
wrong by the spec itself. So the model can be told where it fails without showing it anything about the
reference design. That is the useful part of route B without its leakage.

D1. `veriloop/example_oracle.py`: `example_traces(design, spec_file) -> list[Trace]` from the spec's
    example tables (reuse `spec_examples.py`'s parser; expand edge ranges; `-` = unknown).
D2. `check_on_examples(design, props_text, helpers) -> dict[name, list[Violation]]`: build a "trace
    player" Verilog top that drives EVERY port (inputs AND outputs) of the design from the table, edge by
    edge (values change at the falling edge, as in spec_examples), instantiate the compiled monitor
    (`compile_monitor`, simulation branch) on those ports, and simulate in Icarus. NO RTL is compiled.
    Parse `[VL_SVA_FAIL] name t=...` into (example, edge). An output marked `-` at an edge makes a
    property that reads that output in its window "unknown" for that attempt: skip such failures (log
    them). Test: a correct UART data-bit property passes on uart E1; one with `$past(...,5)` at every
    cycle fails at a known edge; the reference properties (`props/*.props`) pass on all examples.
D3. Route D loop (in gen_sva, like `_feedback_route`, standalone requests): after route A's gate and fix
    rounds and BEFORE any golden check: run D2 on all gated asserts. For those that fail an example (and
    for requirements with no proposed assert at all, see D4), send up to 5 per request:
    context + spec (the arm's spec file) + for each failing property: its text, the example name, the
    failing edge, and the example rows from the attempt's start edge to the failing edge (from the spec
    table, so nothing new is revealed), with the sentence "Your property fails on Example Ek at edge N,
    so it contradicts the specification there. Correct it (same label) or drop it."
    Corrections go through the gate (with the usual fix round) and D2 again. At most 2 rounds.
D4. Coverage nudge (leak-free; part of route D, labelled): requirements with NO proposed assertion get one
    line in the first route-D request: "No assertion was written for R4, R6: add assertions for them
    (labels a_r4_..., a_r6_...)." Their new properties go through the gate and D2 like the rest.
D5. After route D: the golden check (+ split from S, optional and labelled), held-out and dev matrices.
    Label `<model>::s<k>+examples`. Route A of the same samples stays the headline-comparable number.
D6. Route D never uses the golden result, counterexamples from the reference, or mutants. Write that in
    the module docstring, and add a test asserting the request text contains no `r_`/`c_` miter names,
    no mutant ids and no RTL.
D7. Infrastructure rules as everywhere (TRUNCATED/provider errors = infra; checkpoints; resume).
D8. REVIEW GATE D: render one real route-D request (no API call) for a uart_tx and an arbiter sample.

---------------------------------------------------------------------------------------------------
## M. Measurement for the decisive comparisons

M1. Behaviour indicators per sample, defined from the DEV split only (no held-out use):
    uart_tx "data path captured" = the sample's properties kill at least one dev mutant that changes
    what `tx` sends during data bits (list the dev mutant ids, chosen by reading their descriptions and
    lines, BEFORE looking at any sample's results; log the list); rr_arbiter "reset priority captured" =
    kills a dev mutant that changes the round-robin pointer's reset value or first-grant priority (same
    procedure; if no such dev mutant exists, say so and skip the indicator).
M2. Report per arm/model: fraction of samples with each indicator, with a Wilson interval.
M3. For final comparisons use 8 samples per model per design.

---------------------------------------------------------------------------------------------------
## R. Runs (owner's go for each; one at a time; alone on the machine)

R1. After gate S: the offline split rescores (S5) and union reports (U). No API.
R2. After gate D: configuration = E2 (grammar v5, prompt v5, spec_v2, whole, budget 20,000).
    Add 5 more samples per model per design (`--arm E2 --samples` with sample indices 3-7, or a new arm
    label `E2more` that the summary pools with E2: same settings, so pooling is legitimate; log which).
    Then route D on ALL 8 samples per model (it reuses the route-A answers; only the feedback requests
    are new). gpt-oss on Cerebras, Nemotron on NVIDIA.
R3. Summary (`results/<time>_v3_summary/`): per design and model, n = 8 samples: route A, route A +
    split, route D, route D + split; each per sample, pooled, and as union of k; behaviour indicators
    (M2); requirement coverage; golden failures and gate drops per sample; infra and spend. HISTORY +
    ITERATIONS. Then the reviewer decides about E3 and route C.
