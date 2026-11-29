# Build specification: v1 item A and the v2 SVA experiment

Written by the reviewer on 2026-11-16 for the code session. The code session reads it and
never edits it. Do the work in the order of the "Work order" section. At each REVIEW GATE,
stop, log in WORKLOG, commit, and wait for the reviewer. Every rule in CLAUDE.md still
applies (held-out mutants sealed, never edit results/ or runs/ by hand, HISTORY entry per
change, infrastructure never counts against a model, hashes quoted from `git log`).

Where a choice is not written here, pick the simplest option and write it in WORKLOG as
"choice made: ...". Don't redesign anything this file specifies.

---------------------------------------------------------------------------------------
## Work order
1. A1-A4 (v1, no API). REVIEW GATE A.
2. B1-B7 (ranged delays). C1-C9 (helper registers). Run the full suite, the gate corpus and
   xsim-check. REVIEW GATE BC.
3. G1-G5 (spec v2 with checked examples). REVIEW GATE G (the reviewer reads every example).
4. D1-D4 (per-requirement mode). H1-H3 (third model, chosen by the owner).
5. F1-F7 (route C: mutation-guided refinement on DEV mutants). REVIEW GATE F
   (the reviewer reads one rendered route-C prompt before any API call).
6. E1-E5 (the v2 campaign arms). REVIEW GATE E: commands and token/time estimate,
   owner approval, then run. Then E6 (report).

---------------------------------------------------------------------------------------
## A. v1: pooled-sample ("union") scoring. No API calls, no new formal runs needed.

Idea: a set of properties kills a mutant if ANY property in it fails on that mutant. Every
kept property was already proven on the reference, so the union of several samples' kept
properties is still sound, and its kill set is the OR of the samples' kill sets. Nothing
is selected using held-out information: ALL scored samples are included.

A1. New module `veriloop/union.py` with
    `union_report(src: Path, out: Path) -> dict`, where `src` is a campaign or rescore
    results folder. Use `results/1115-091512_rescore` (the frozen v1 SVA numbers).
    For each design in `results.json["sva"]`:
    - Load the held-out kill matrix JSON that the section's `kill_matrix` / `run_dir` points
      to (`kill_matrix.json`, rows -> `detectors` -> `{"outcome": "KILLED" | ...}`).
    - Route-A detectors only: keys `llm::<model>::s<k>` (exclude every `+feedback` /
      route-B key). Include only samples whose `gen.status == "OK"` in results.json
      (TRUNCATED, PROVIDER_ERROR, INFRA_ERROR, NO_PROPERTIES are excluded; list them).
    - For every mutant row: killed_by_sample[k] = (outcome == "KILLED").
    - Compute, per model and for "both models":
        * single: mean over samples of (killed / valid), plus each sample's k/n;
        * union of every 2-sample combination: mean k/n over the combinations;
        * union of all samples: k/n with a Wilson 95% interval (`stats.wilson`).
      "valid" = rows whose reference outcome is not invalid (use the same denominator the
      section's `heldout.valid` uses; assert they are equal).
    - Also list the held-out mutants that NO sample of either model kills (expect uart_tx:
      SAH_005_L46, CRP_010_L46, AOR_003_L59, CRP_017_L59).
A2. Sanity check (one design, real formal run): for rr_arbiter, concatenate the kept route-A
    properties (`final.props`) of all OK samples of one model into one props text, renaming
    each label `<label>__s<k>` and dropping exact duplicate bodies (whitespace-normalised
    `Property.source`). Run `run_kill_matrix(d, {"union": text}, split=HELDOUT, ...)`. Its
    killed count MUST equal the OR computed in A1. If not, stop and log it (that would mean
    properties interact, and A1's method is wrong).
A3. CLI: `python -m veriloop union-report <results folder>` writes
    `results/<time>_union/report.md` and `results.json`. Test: a tiny fake kill matrix (3
    mutants, 2 samples) gives the expected single/union numbers.
A4. HISTORY entry; ITERATIONS entry; RESUME.md is frozen, so append a section
    "9. Added after the freeze (2026-11-16)" with the union numbers, n, CI, folder and commit,
    and the note that pooled samples share mutants (intervals too narrow, as in section 3).
REVIEW GATE A.

---------------------------------------------------------------------------------------
## B. Grammar v2a: bounded ranged delays in the CONSEQUENT only

Syntax: `##[M:N]` with integers 0 <= M <= N <= MAX_DELAY, allowed only after `|->` or `|=>`
(inside the consequent, including as its leading delay). Not allowed: in an antecedent, in a
cover, `$` as an upper bound, or N - M > 16.
Meaning (SVA): the consequent holds if AT LEAST ONE way of choosing the delays matches.

Data model and compile scheme (keep every v4 property's compiled text BYTE-IDENTICAL):
B1. `Property` gets `alternatives: list[list[Term]] = field(default_factory=list)`.
    - No range in the consequent: `alternatives == []` and `consequent` is used exactly as today.
    - With a range: `consequent = []` and `alternatives` holds one list of Terms per
      combination of chosen delays (the "branches"), at absolute offsets.
    - `terms` returns antecedent + consequent + every term of every alternative.
    - `length` = max offset over all of those terms (unchanged formula on the new `terms`).
    Cap: at most 32 branches per property (else SvaSubsetError "too many alternatives (K);
    narrow the ranges"). MAX_WINDOW still applies via `history_window`.
B2. Parser: in `_parse_sequence`, a part that starts with `[` after a `##` is a range.
    Parse `[ M : N ]` from the tokens (num ':' num ']'). Build branches: keep a list of
    (terms, offset) partial branches; a fixed `##n` adds n to every branch; a range forks
    every branch into N-M+1 copies with offset + k for k in M..N. Return the list of
    branches. Give `_parse_sequence` a new parameter `allow_range: bool`. `parse_property`
    passes `allow_range=False` for the antecedent and covers and `True` for the consequent.
    If a range appears where it's not allowed, raise with this exact text:
    "ranged delays ##[m:n] are allowed only after |-> or |=> (in the consequent)".
    `$` in a range: "unbounded ranges (##[m:$]) are not in the subset; give an upper bound".
    If the consequent yields exactly one branch (no range), put it in `consequent` and leave
    `alternatives` empty (that is what keeps old properties byte-identical).
B3. Compiler (`compile_monitor`): build term wires and delay pipelines for every term in
    `terms` exactly as now (each term delayed by L - offset). Then
      ant  = AND of antecedent refs (as now)
      cons = AND of consequent refs                       (no alternatives)
      cons = OR over branches of ( AND of that branch's refs )   (with alternatives)
    Same for the 4-state simulation forms (`=== 1'b1` per ref). Everything else (guard,
    ages, vacuity probe, covers) unchanged.
B4. `refsem.py`: `RefProperty` gets `alternatives: list[list[RefTerm]] = None`. In
    `failing_edges`, if alternatives: ok = (not ant) or any(all(t.fn(...) for t in br) for br
    in alternatives); `length`/`window` must include all branch terms.
B5. Differential test: in `_random_property`, with probability 0.3 put one range
    `##[m:n]` (m in 0..2, n in m..m+3) into the consequent (leading or between terms).
    Build the SV text and the RefProperty branches from the same random choices. 5 seeds x
    30 properties, as now, must match exactly.
B6. Prompt rules: a new `SUBSET_RULES_V5` (keep `SUBSET_RULES` for v4 unchanged):
    add the line
      "SEQ in a consequent may use bounded ranges ##[M:N] (0 <= M <= N <= 64, N-M <= 16):
       the consequent holds if any choice of delays matches. Ranges are not allowed before
       |->/|=> or in covers."
    and remove "ranged delays (##[1:3])" from the "Not allowed" line. Update `WITHIN_IDIOM`
    use in gate messages ONLY when the v5 grammar is active (v4 messages unchanged).
    Grammar version switch: `sva_subset.GRAMMAR = "v4" | "v5"` passed explicitly
    (`parse_file(text, grammar="v4")` default v4). The v4 gate must reject ranges as it does today.
B7. Tests:
    - Gate corpus: all 640 properties v4 accepts are accepted by v5, and `compile_monitor`
      output for each is byte-identical between v4 and v5 (regression guarantee).
    - Unit tests: `a |-> ##[1:3] b` accepted with 3 branches; a range in an antecedent or a
      cover rejected with the exact message; 33 branches rejected; `##[1:$]` rejected.
    - xsim-check: extend the native-SVA rendering so ranges are emitted as-is (XSim
      supports `##[m:n]`); add 3 range properties per design to the xsim-check probe set
      (e.g. arbiter `req[0] && !req[1] && !req[2] && !req[3] |=> ##[0:1] grant[0]`).
      Required: identical verdicts.
    Expected limitation to record in HISTORY (don't try to fix it): arbiter R6 "a request
    that STAYS high is granted within N cycles" still needs the hold-and-look-back idiom,
    because `req |-> ##[1:N] grant` is false when the request drops (that needs
    `throughout`, which stays out of the subset). Ranges help "within N" requirements
    whose trigger is a single event.

---------------------------------------------------------------------------------------
## C. Grammar v2b: helper (capture) registers

Purpose: let a property refer to "the value captured when X happened" without $past
arithmetic. This is the industry practice of auxiliary modelling code next to assertions.

Syntax (one item, ends with ';', may appear anywhere among the properties in the sva block):
    helper NAME [W-1:0] = EXPR when COND;
    helper NAME = EXPR when COND;          (1-bit)
- NAME: identifier, not a port, parameter or keyword name; unique; at most 4 helpers.
- W: 1..64, a literal integer, or a parameter expression the gate can evaluate (`_const`).
- EXPR, COND: boolean/arithmetic expressions over PORTS, PARAMETERS and literals only, with
  constant bit-selects. NO sampled functions, NO other helpers, no `##`, no `->`.
Meaning: a register, initial value 0, updated at every rising clock edge:
`if (COND) NAME <= EXPR;`. It ignores reset. A property that reads NAME at edge t sees
the value from before edge t's update, i.e. the value captured at the most recent EARLIER
edge where COND was true (normal register timing).
Example for the UART: `helper byte_q [7:0] = tx_data when tx_start && !busy;` and then
`a_r5_bit3: assert property (@(posedge clk) disable iff (!rst_n)
    (tx_start && !busy) |-> ##17 (tx == byte_q[3]) ##1 ... );`

C1. `sva_subset.py`: `@dataclass class Helper: name, width, expr: list[Tok], cond: list[Tok],
    source`. `parse_helper(text) -> Helper`. `split_items` already splits at top-level ';'.
    Add `parse_items(text, grammar) -> tuple[list[Property], list[Helper]]`: an item whose
    first token is `helper` is a helper (v5 only; in v4 raise "helper registers are not in
    the subset").
C2. Validation: `validate_helper(h, ports, params)` uses `_check_expression` and
    `_analyse_bool` on EXPR and COND with sampled functions forbidden (raise "helpers may
    use only ports, parameters and literals; no $past/$rose/..."). Width check 1..64.
C3. Properties may use helper names as signals, including inside sampled functions
    (`$past(byte_q)`, `$stable(byte_q)`). Implementation: before validating properties,
    extend the ports dict with `PortInfo(name, "aux", width)` for each helper. Every
    function that reads `ports` must accept direction "aux".
C4. Compiler: `compile_monitor(props, ports, params, module_name, helpers=())`.
    - Port list: unchanged (helpers are NOT ports).
    - After the localparams, for each helper:
        `reg [W-1:0] vl_aux_NAME = 0;`
        `always @(posedge CLK) if (COND) vl_aux_NAME <= (EXPR);`
      and refer to it everywhere as `vl_aux_NAME` (rewrite NAME tokens in terms, and in
      history registers `vl_h_vl_aux_NAME_n`, or simpler: name the reg exactly NAME but
      only after checking that NAME can't clash with any `vl_` name or port; choose one
      and write it in WORKLOG).
    - With no helpers, the output must be byte-identical to today (corpus test).
C5. Keep only the helpers a kept property uses: `_write_props` writes the helpers referenced
    by the kept properties (by name), followed by the properties. Everything that reads
    props text later (kill matrix, repair judge, xsim-check) must go through `parse_items`.
C6. Safety: the existing safety screen must also run on helper text (no system tasks, no
    hierarchical names). Add a test: a helper containing `$display` or `a.b` is rejected.
C7. `refsem.py`: a helper is simulated in Python: `vals[0] = 0`; for e >= 1:
    `vals[e] = expr(trace[e-1]) if cond(trace[e-1]) else vals[e-1]`, and a leaf reading it
    at edge e uses `vals[e]`. Add helpers to the trace as an extra key before evaluation.
C8. Differential test: add 2 random helpers per random property set
    (EXPR chosen from: x, y, x ^ y, {a,b,a,b}; COND chosen from: a, a && !b, 1'b1) and
    leaves that use them (`h1 == x`, `$past(h2) != y`, `h1[1]`). Must match exactly.
C9. xsim-check: emit helper registers as plain Verilog in the native-SVA checker module
    (same text), plus 2 helper-based properties per design in the probe set (UART:
    `byte_q` example above, with B = 4). Required: identical verdicts.
    Prompt rules (`SUBSET_RULES_V5`) get a "Helper registers" paragraph with the syntax, the
    timing sentence ("a property reading NAME at an edge sees the value captured at the most
    recent earlier edge where COND was true"), and the UART-agnostic example
    `helper last_req [3:0] = req when |req;`.
    Gate messages for misuse must say what IS allowed.
REVIEW GATE BC (run first: full suite, gate corpus, differential test, xsim-check on all
three designs; log the counts).

---------------------------------------------------------------------------------------
## G. Spec v2: worked examples, machine-checked against the reference RTL

The v1 `spec.md` is never changed. Create `designs/<d>/spec_v2.md` = spec.md + a new section
"## Examples" at the end. Designs: rr_arbiter and uart_tx (the v2 campaign designs).

G1. Example format (machine-readable). Each example is:
    ### Example E<k>: <one-line title>  (requirements: R<a>, R<b>)
    <one or two plain sentences>
    | edge | rst_n | <every input port> | <every output port> |
    |---|---|---|---|
    | 0 | 0 | ... | ... |
    Edges are consecutive integers from 0. Inputs are the values sampled at that rising
    edge; outputs are the values seen at that edge (before the edge's update, as properties
    sample them). Literals: decimal or 4'b0101 / 8'hA5. `-` in an output = "not specified".
    Every example starts with at least 2 edges of reset (rst_n = 0). UART tables may skip
    unchanging stretches with a row `| ... |`: the checker then holds the inputs constant and
    doesn't check outputs until the next listed edge.
G2. Which examples (write exactly these; content follows from the requirements, never from
    mutants or the RTL's internals):
    rr_arbiter (N = 4):
      E1 R1+R5: reset, then all four request from edge 2 onward: grants rotate 0,1,2,3,0.
      E2 R3+R4: a single request at one edge -> grant at the NEXT edge; no request -> grant 0.
      E3 R5 (idle): requester 2 is granted, then two edges with no requests, then 1 and 3
         request together: requester 3 wins (priority continues from 2+1, unchanged by idle edges).
      E4 R6: requester 0 holds its request while 1, 2, 3 also request; show it is granted
         within N = 4 edges.
    uart_tx (CLKS_PER_BIT = 4):
      E1 R2+R5: accept 8'hA5 at edge t; list tx for the start bit, data bits 0-2 and the stop
         bit edges explicitly (use `...` rows between), showing tx_data CHANGING after edge t
         while tx still sends A5's bits.
      E2 R2: tx_start held high for several edges while busy is 1: no second frame starts
         (level-sensitive request, not edge-triggered).
      E3 R3+R6: busy timing at the end of the frame, and a request on the first edge with
         busy 0 is accepted (back-to-back).
G3. `veriloop/spec_examples.py`: parse every example table in spec_v2.md; for each example,
    generate a small testbench (Icarus) that drives the inputs at each edge (inputs change
    on the falling edge, so they are stable at the rising edge) and checks every specified
    output at each rising edge with `!==`; run it against the reference RTL. CLI:
    `python -m veriloop spec-examples designs/<d>`. Every example must PASS. Test: one
    deliberately wrong example (a flipped output bit) FAILS.
G4. `gen_sva.generate_sva(..., spec_file="spec.md")`. The campaign passes it through
    (`--spec spec_v2.md`). Results record `spec_version` ("v1" for spec.md, "v2" for spec_v2.md).
G5. HISTORY entry: why (the golden-failure misreadings: level vs edge `tx_start`, byte
    capture timing, "within N" written as "at N", idle priority), and that the examples were
    checked against the reference RTL by simulation.
REVIEW GATE G: the reviewer reads every example table before any API call.

---------------------------------------------------------------------------------------
## D. Per-requirement generation mode (does it help?)

D1. `generate_sva(..., mode="whole" | "per_requirement")`. In per_requirement mode:
    - Requirements = the `**R<k> ...**` bullets of the spec file in use (reuse `_REQ_SPEC`;
      the requirement text is the bullet's full text, sub-bullets included).
    - One request per requirement, with the same system prompt and a user prompt =
      SVA_USER (same rules, ports, params and FULL spec) + one extra paragraph:
      "Write properties ONLY for requirement R<k>: <bullet text>. Every label must start
      with a_r<k>_ or c_r<k>_. Other requirements are handled separately."
    - Concatenate all answers' sva blocks, then continue EXACTLY as today (gate, the same
      fix rounds over all rejected items, de-duplicate labels, golden check, coverage).
    - Reply budget per request: the same `max_tokens` as whole mode.
D2. Infrastructure: if any requirement's request fails (PROVIDER_ERROR or TRUNCATED), the
    sample's status is that infra status (the sample is incomplete), and it is retryable
    with `--retry-failed`. Record per-requirement usage in `res.usage` with purpose
    `sva_generate_r<k>`.
D3. CLI/campaign flag `--mode per_requirement`; results record `mode`.
D4. Tests with ScriptedClient: 6 requirements -> 6 requests, each containing its requirement
    text and the full spec; the answers are merged; one TRUNCATED request makes the sample
    TRUNCATED.

---------------------------------------------------------------------------------------
## H. More model compute: a third, larger model

Groq's free tier caps a request at 8,000 tokens and this account at 200,000 tokens a day,
so "more reasoning for gpt-oss" (reasoning_effort high) would mostly produce cut-off
replies. Record that in HISTORY and don't attempt it.
H1. The owner runs `python -m veriloop list-models --provider nvidia` and sends the list.
    Shortlist (reviewer picks with the owner): the largest general or code models listed,
    for example names containing qwen3, deepseek, llama-3.1-405b, nemotron-ultra, kimi.
H2. Smoke test, 1 call each, owner-approved: `gen-sva designs/fifo --model nvidia:<id>
    --samples 1`. Keep a model only if it returns OK (no 404, no TRUNCATED at max_tokens 6000).
H3. The chosen third model runs on arm E0 (v4, for comparability) and on the v5 arms (E5).
    Reply budget: the same as the other models in each arm.

---------------------------------------------------------------------------------------
## F. Route C: refine against DEV mutants the properties miss (mutation-guided refinement)

Idea: for a dev mutant that a sample's properties do NOT kill, the equivalence checker
finds an input sequence on which the correct and the buggy design differ. Show the model
that sequence as a port table (inputs, the correct design's outputs, the buggy design's
outputs), never any RTL, and ask for NEW properties that a correct design satisfies and the
buggy behaviour violates. New properties go through the same gate and golden check. The
result is scored on the sealed HELD-OUT mutants, so the score measures whether learning from
dev bugs generalises to unseen bugs.
Route C is reported SEPARATELY, like route B: the tables show the correct design's behaviour,
so they leak information about the reference. Held-out mutants are never used, shown or
looked at in route C.

F1. `veriloop/distinguish.py`: `distinguishing_table(design, mutant_rtl: Path, work: Path,
    max_rows=24) -> str | None`. Run `check_equivalence(design, mutant_rtl, work)`. If it
    returns DIFFERENT with a trace, render a markdown table with one row per rising clock
    edge: `edge | <input ports> | <each output port: correct> | <each output port: buggy>`,
    marking the first edge where any output differs with `<- first difference`. Read the
    miter's signal names from `miter_text` (find how the reference and candidate outputs are
    named in the VCD; write the mapping in WORKLOG). Keep the last `max_rows` edges up to and
    including the first difference + 1. Return None if not DIFFERENT. Use `vcd.port_table`
    with its clock filter if it fits; otherwise read the VCD the same way it does.
    Test: on one fifo dev mutant, the table has the right columns, ends just after the first
    difference, and the reference columns equal a reference simulation of the same inputs.
F2. Dev kill matrix per sample: `run_kill_matrix(d, detectors, split="dev", ...)` with the
    sample's route-A kept properties (E4 already needs this; reuse it).
F3. Prompt `SVA_MUTANT` in prompts.py (new constant; existing prompts unchanged):
        You wrote SystemVerilog assertions from the specification below.
        {context}
        Specification:
        -----
        {spec}
        -----
        Your current properties (all proven true on a design that meets the specification):
        {kept_properties}
        Each table below shows an input sequence on which a design that MEETS the
        specification (columns "correct") and a design with a BUG (columns "buggy")
        produce different outputs. None of your properties notices the difference.
        For each table, work out which requirement the buggy behaviour breaks, and write
        NEW properties that every correct design satisfies and that this buggy behaviour
        violates. Use new labels starting with a_c_ (e.g. a_c_r5_...). Don't repeat or change
        your current properties. If a difference can't be expressed in the subset, skip it.
        Output ONLY one fenced `sva` code block with the new properties.
        {tables}
    `{context}` and the subset rules are the arm's own (v4 rules for E0, v5 for later arms).
F4. `refine_route_c(design, client, sample_result, rounds=2, batch=3)` in gen_sva.py:
    round r: surviving dev mutants (sorted by mutant id) in batches of 3 tables per request;
    gate (with the same fix-round logic), de-duplicate labels against the current set,
    golden check; kept new properties join the set. After each round, recompute which dev
    mutants survive (dev kill matrix with the enlarged set) and continue with the survivors.
    Record per round: mutants shown, new properties proposed / gated / proven / failed
    golden, dev mutants killed. Infra rules as for route B (a request with no answer = infra
    for those mutants, never a model failure; TRUNCATED likewise).
F5. Scoring: route-C property set = route-A kept + route-C kept. Score it on HELD-OUT exactly
    like route A, label `<model>::s<k>+mutant_refine`. Report: route A, route C, and dev kills
    before/after ("trained on") next to held-out ("generalisation").
F6. Where it runs (decided now, before any result): (a) on the E0 samples (the existing v1
    route-A answers of gpt-oss and Gemma; no new generation needed), so route C can be
    compared with route B on the same first answers; (b) on the E2 samples. Same 2 rounds,
    batch 3, reply budget 6,000 (follow-up budget as route B: 4,000 on Groq if the request
    plus 6,000 would exceed 8,000; measure the prompt first, as in the repair pilot).
F7. Tests (ScriptedClient): a scripted new property that kills the shown dev mutant joins the
    set; a property that fails golden is dropped; held-out mutant ids never appear in any
    request text (assert on the recorded request).
HISTORY entry: route C's purpose, the leakage caveat, and that it uses dev mutants only.
REVIEW GATE F: render one real route-C request (no API call) and log it in WORKLOG.

---------------------------------------------------------------------------------------
## E. The v2 campaign: a ladder of arms on the same sealed held-out mutants

Designs: rr_arbiter, uart_tx. 3 samples per model per design. Route A only (`--feedback 0`):
route B stays a v1 result. Temperature 0.3. Reply budget 6,000 for whole-mode requests
on every model (as v1), per-requirement requests 6,000 each.
Arms (each a separate results folder; labels recorded in results.json):
  E0 = v1 (existing results, gpt-oss + Gemma). Third model only: run v4/whole/spec v1.
  E1 = grammar v5 (B+C), prompt v5 (SUBSET_RULES_V5), spec v1, whole mode.
  E2 = E1 + spec v2 (G).
  E3 = E2 + per-requirement mode (D).
Comparisons: E1 vs E0 = effect of grammar+helpers; E2 vs E1 = effect of examples; E3 vs E2 =
effect of per-requirement generation; third model vs the others in each arm = effect of a
larger model. Post-hoc split of E1's gain between B and C: re-score E1's kept properties
without those that use `##[` and without those that use a helper, reported as "attribution,
not causal".
E1. `PROMPT_VERSION = "v5"`, plus `GRAMMAR_VERSION`, `spec_version` and `mode` in every
    results.json and report header.
E2. Token/time estimate per arm and model (from v1 usage records), checked against Groq's
    daily cap: schedule gpt-oss arms on separate days if needed. Give the owner the exact
    commands. REVIEW GATE E.
E3. Run (owner approves each arm). Checkpointing, `--resume`, `--retry-failed` (infra only),
    the network guard and truncation detection as in v1.
E4. A dev-split check that costs nothing: also run each arm's kept properties against the
    DEV mutants and report it next to held-out (consistency check; held-out remains the score).
E5. Report `results/<time>_v2_summary/`: a table per design of arm x model, held-out kill
    rate (pooled over samples, Wilson CI, n samples) AND the union score (A) per arm; route C
    (F) rows for E0 and E2, next to route B for E0, clearly marked as reference-informed; the 4
    always-missed uart_tx mutants, which arms kill them, and with which property type (range /
    helper / plain); requirement coverage per arm (which requirements end with a proven
    property, R6 in particular); truncation and infra counts.
E6. HISTORY + ITERATIONS. Interpretation rules: say "suggests" unless intervals separate;
    no model ranking from 3 samples; report every arm, including ones that did worse.
