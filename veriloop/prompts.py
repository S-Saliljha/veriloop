"""Prompt templates.  Kept in one file so prompt changes are visible in review.

The SVA generator sees ONLY the specification, the port list and the parameter
values.  It never sees the RTL, the testbench, the mutants or any formal result
(beyond syntax errors from the gate).  The properties therefore come from the spec,
not from the implementation they will be judged against.
"""

# v2 (2026-11-13): after the first gpt-oss run on the FIFO, two kinds of
# golden failures came from the prompt itself: (1) reset requirements were
# forced under `disable iff`, which makes them say "always"; (2) "ignored
# request => count unchanged" properties forgot the other port.  v2 allows
# reset properties without `disable iff` and adds a same-cycle reminder.
# Decided from gold-standard (golden) failures only; no mutant results were seen.
# v3 (2026-11-13): states the new grammar rule (multi-cycle assertions need |-> or
# |=>), after gpt-oss wrote `$rose(busy) ##4 ...` without a trigger on the UART.
# v4 (2026-11-13): follow-up messages (gate fixes, counterexample feedback) are
# standalone and short instead of re-sending the whole conversation, which broke
# Groq's 8k-tokens-per-request free tier.  The first prompt is unchanged from v3.
PROMPT_VERSION = "v4"
# v5 (2026-11-16, V2_SPEC E1): the first prompt of the v2 arms E1-E3 uses SUBSET_RULES_V5 (grammar v5: bounded ranges in
# consequents and helper registers; see below).  v4 arms (E0) keep SUBSET_RULES unchanged.  A sample records the version it used.
PROMPT_VERSIONS = {"v4": "v4", "v5": "v5"}      # grammar -> prompt version

SUBSET_RULES = """\
Write properties in this restricted subset of SystemVerilog Assertions. Anything else is rejected.

    LABEL: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) SEQ |-> SEQ);
    LABEL: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) SEQ |=> SEQ);
    LABEL: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) BOOL);
    LABEL: cover  property (@(posedge CLK) disable iff (RESET_ACTIVE) SEQ);

    SEQ  := BOOL { ##N BOOL }        N is a fixed integer 0..64 (a consequent may start with ##N)
    BOOL := a SystemVerilog boolean expression using ONLY the design's ports, its parameters
            and literals, plus these functions:
              $past(SIG) $past(SIG, N) $rose(SIG) $fell(SIG) $stable(SIG) $changed(SIG)
              $onehot(expr) $onehot0(expr)
            SIG is a port name, optionally with a constant bit-select: x, x[3], x[7:4].
            $rose/$fell need a 1-bit SIG.

Not allowed: internal signal names, hierarchical names (a.b), ranged delays (##[1:3]),
repetition ([*n]), unbounded operators (s_eventually, until), sequence/property
declarations, local variables, action blocks (else $error), $countones, assignments.
|-> checks the consequent in the same cycle the antecedent ends; |=> one cycle later.
An assertion spanning several cycles must have a trigger (|-> or |=>); a plain
assertion may only be a single boolean that must hold on every cycle.
Use labels a_<name> for assertions and c_<name> for covers. Labels must be unique."""

# Grammar v5 rules (V2_SPEC B6 + C9, added 2026-11-16).  SUBSET_RULES above is unchanged and stays the v4 text.
SUBSET_RULES_V5 = """\
Write properties in this restricted subset of SystemVerilog Assertions. Anything else is rejected.

    LABEL: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) SEQ |-> SEQ);
    LABEL: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) SEQ |=> SEQ);
    LABEL: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) BOOL);
    LABEL: cover  property (@(posedge CLK) disable iff (RESET_ACTIVE) SEQ);

    SEQ  := BOOL { ##N BOOL }        N is a fixed integer 0..64 (a consequent may start with ##N)
    BOOL := a SystemVerilog boolean expression using ONLY the design's ports, its parameters,
            literals and helper registers (see below), plus these functions:
              $past(SIG) $past(SIG, N) $rose(SIG) $fell(SIG) $stable(SIG) $changed(SIG)
              $onehot(expr) $onehot0(expr)
            SIG is a port name or helper register, optionally with a constant bit-select: x, x[3], x[7:4].
            $rose/$fell need a 1-bit SIG.

SEQ in a consequent may use bounded ranges ##[M:N] (0 <= M <= N <= 64, N-M <= 16): the consequent holds if any
choice of delays matches. Ranges are not allowed before |->/|=> or in covers, and not unbounded (##[1:$]).
Example: `a_r3_done: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) start |=> ##[0:3] done);`
(a range follows ONE trigger event; it cannot say that a trigger that stays high is answered within N cycles).

Helper registers. A line of the form
    helper NAME [W-1:0] = EXPR when COND;       (or  helper NAME = EXPR when COND;  for 1 bit)
declares a register NAME (at most 4; W is 1..64) that starts at 0 and, at every rising clock edge where COND is
true, takes the value of EXPR. EXPR and COND use only ports, parameters and literals (no $past/$rose/..., no other
helpers). The helper's width must match the expression's width; extra bits are dropped. A property that reads NAME at an edge sees the value captured at the most recent EARLIER edge where COND
was true. The register ignores reset. Use it to remember a value, e.g. `helper last_req [3:0] = req when |req;`
and then `a_r4_x: assert property (@(posedge CLK) disable iff (RESET_ACTIVE) ... last_req ...);`.
Properties may read NAME like a port, also inside $past/$stable/$changed.

Not allowed: internal signal names, hierarchical names (a.b), repetition ([*n]), unbounded operators (s_eventually,
until), the sequence operators or/and/intersect/throughout/within, sequence/property declarations, local variables,
action blocks (else $error), $countones, assignments.
|-> checks the consequent in the same cycle the antecedent ends; |=> one cycle later.
An assertion spanning several cycles must have a trigger (|-> or |=>); a plain
assertion may only be a single boolean that must hold on every cycle.
Use labels a_<name> for assertions and c_<name> for covers. Labels must be unique."""

SVA_SYSTEM = """\
You are a senior design-verification engineer. You write precise, non-vacuous
SystemVerilog assertions from a written specification. You never guess at
implementation details that the specification does not state."""

SVA_USER = """\
Write a set of assertions and covers that together check the specification below
as completely as possible, including the data path, not just control signals.

{rules}

Design: module `{top}`
Clock: `{clock}` (rising edge). Reset: `{reset_port}`, active {reset_level}.
Use `disable iff ({reset_active})` on every property EXCEPT properties about what
happens during reset itself: those must NOT have `disable iff` and should say so
directly, e.g. `a_r1_reset: assert property (@(posedge {clock}) ({reset_active}) |-> <reset values>);`.

Ports:
{ports}

Parameter values for this verification run: {params}

Specification:
-----
{spec}
-----

Guidance:
- One requirement may need several properties; name each after its requirement (e.g. a_r5_count_up).
- Prefer properties that would FAIL if the design were subtly wrong (off-by-one, wrong
  bit order, wrong condition), but that are TRUE for every design meeting the specification.
- For every property, ask what each OTHER input may be doing in the same cycle
  (e.g. a request that is ignored on one port while another port is active).
- Add a few covers showing the important scenarios can happen.
- Output ONLY one fenced code block tagged `sva` containing the properties, nothing else."""

SVA_CONTEXT = """\
{rules}

Design `{top}`. Clock `{clock}` (rising edge). Reset `{reset_port}`, active {reset_level};
use `disable iff ({reset_active})` except on properties about reset itself.
Ports:
{ports}
Parameter values: {params}"""

SVA_FIX = """\
You wrote SystemVerilog assertions for the design below. Some were rejected by the
syntax checker. Fix ONLY these, keep the same labels and intent, and output ONLY one
fenced `sva` code block with the corrected properties.

{context}

Rejected properties and the checker's messages:

{errors}"""

SVA_CEX = """\
You wrote SystemVerilog assertions from the specification below.
{context}

Specification:
-----
{spec}
-----

A formal checker tested your properties on a design that MEETS the
specification. The properties below are wrong: a correct design violates them, or
they can never trigger. For each one, work out from the counterexample which part
of the specification you misread, then write a corrected property with the SAME label.
If you conclude a property cannot be expressed correctly in the subset, leave it out.
Output ONLY one fenced `sva` code block containing the corrected properties.

{items}"""

# Route C (V2_SPEC F3, added 2026-11-16): mutation-guided refinement.  A NEW constant; no existing prompt changes.
SVA_MUTANT = """\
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

{tables}"""

# Route D (V3_SPEC D3/D4, added 2026-11-19): feedback from the spec's own worked examples.  A NEW constant; no existing
# prompt changes (PROMPT_VERSION stays).  It shows nothing but the spec, the model's own properties and rows of the spec's
# example tables: no reference counterexample, no mutant, no RTL.
SVA_EXAMPLE = """\
You wrote SystemVerilog assertions from the specification below.
{context}

Specification:
-----
{spec}
-----

The worked examples in the specification show behaviour that every correct design has. {intro}
Output ONLY one fenced `sva` code block containing the corrected or new properties.

{items}"""

SVA_EXAMPLE_INTRO_FAIL = (
    "Some of your properties FAIL on an example, so they contradict the specification there. For each one, work out which "
    "part of the specification you misread, then write a corrected property with the SAME label, or leave it out if it "
    "cannot be expressed in the subset.")
SVA_EXAMPLE_INTRO_NUDGE_ONLY = "Some requirements have no assertion yet."
SVA_EXAMPLE_NUDGE = "No assertion was written for {reqs}: add assertions for them (labels {labels})."

REPAIR_SYSTEM = """\
You are a senior RTL design engineer fixing a bug in SystemVerilog RTL. You make the
smallest change that makes the design meet its specification. You do not add
testbench code, system tasks ($display, $finish, ...), initial blocks, or new ports."""

REPAIR_USER = """\
The module below has a bug: it does not meet its specification. Find and fix it.

Specification:
-----
{spec}
-----

Parameter values used for verification: {params}

Buggy RTL (file {filename}):
```systemverilog
{rtl}
```

Evidence from the verification run:
{evidence}

Return the COMPLETE corrected module in ONE fenced code block tagged `systemverilog`.
Keep the module name, parameters and ports exactly as they are. Change as few lines as possible."""

REPAIR_RETRY = """\
Your previous fix was not accepted.

{feedback}

Return the COMPLETE corrected module again, in ONE fenced `systemverilog` code block."""
# r1 (above): the retry was a longer conversation (every earlier whole-module reply re-sent).  Never run
# against a provider.  r2 (below, 2026-11-15): every retry is a STANDALONE request, so its size does not
# grow with the attempt number (Groq's free tier allows 8,000 tokens per request, reply budget included).
REPAIR_PROMPT_VERSION = "r2"

REPAIR_USER_RETRY = """\
The module below has a bug: it does not meet its specification. Earlier fix attempts were not accepted.

Specification:
-----
{spec}
-----

Parameter values used for verification: {params}

ORIGINAL buggy RTL (file {filename}):
```systemverilog
{rtl}
```

Your latest attempt (it was NOT accepted):
{candidate}

What happened to each attempt so far:
{history}

Evidence from the verification run on your latest attempt:
{evidence}

Return the COMPLETE corrected module in ONE fenced code block tagged `systemverilog`.
Keep the module name, parameters and ports exactly as they are. Change as few lines as possible.
Do not repeat a fix that already failed."""
