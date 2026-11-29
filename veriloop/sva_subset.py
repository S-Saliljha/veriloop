"""A strict SVA subset: parser, validator and monitor compiler.

Why this exists
---------------
Open-source Yosys cannot parse clocked concurrent SVA such as
``assert property (@(posedge clk) a |=> b)``.  Rather than depend on a
commercial front end, VeriLoop accepts a small subset of SVA and compiles each
property into plain synthesizable logic: history registers, delay pipelines
and one checking condition.  The same monitor text works in Icarus (simulation),
Yosys/SymbiYosys (formal) and Vivado.

The parser is also the quality gate: anything outside the grammar is rejected
with a specific message.  A grammar accepts a known-good language; a regex
blacklist has to guess every bad pattern in advance.

Grammar (whitespace and // comments ignored)::

    item   := [LABEL ':'] KIND 'property' '(' clock [disable] body ')' ';'
    KIND   := 'assert' | 'assume' | 'cover'
    clock  := '@' '(' 'posedge' PORT ')'
    disable:= 'disable' 'iff' '(' BOOL ')'
    body   := seq [ ('|->' | '|=>') seq ]          (cover: seq only)
    seq    := ['##' INT] BOOL { '##' INT BOOL }    (leading ## only in a consequent)
    BOOL   := expression over ports, parameters, literals and the sampled
              functions $past(PORT[,INT]) $rose(PORT) $fell(PORT)
              $stable(PORT) $changed(PORT), plus $onehot(e) $onehot0(e).
              Logical implication (a -> b) and equivalence (a <-> b) are
              allowed inside parentheses; they compile to (!(a) || (b)) and
              ((!(a)) == (!(b))).  Each BOOL must be a complete expression:
              '||', '&&', '|' ... join booleans, never sequences.

Semantics of the compiled monitor
---------------------------------
An *attempt* starts at every clock edge.  Each term of the property sits at a
fixed offset from the attempt start.  With L = the last offset, the attempt is
judged at edge t+L, where a term at offset o is the term's value delayed by
L-o cycles.  For ``A |-> C`` the check is ``!(all A terms) || (all C terms)``.

An attempt is judged only if the disable condition was false at every edge of
its *history window* (the attempt's own span plus however far the sampled
functions look back).  That is slightly weaker than SVA immediately after
reset: SVA lets ``$past`` look into the reset period, we skip those attempts.
It can miss a bug in the first few cycles after reset.  It never reports a
false failure because of reset.

Unknown values (simulation only; formal is 2-state): as in SVA, a term holds
only if it is exactly 1, so an X antecedent does not trigger a check and an X
consequent fails it; $stable/$changed/$rose/$fell compare with case equality,
so X -> 5 is a change and X -> 1 a rise.  Checked against Vivado XSim.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

MAX_DELAY = 64  # largest single ##N or $past depth accepted
MAX_WINDOW = 120  # largest total history window per property

SAMPLED = {"$past", "$rose", "$fell", "$stable", "$changed"}
COMBINATIONAL_FUNCS = {"$onehot", "$onehot0"}
KEYWORDS = {"assert", "assume", "cover", "property", "posedge", "disable", "iff"}
ALLOWED_OPS = {
    "(",
    ")",
    "[",
    "]",
    ":",
    "?",
    ",",
    "!",
    "~",
    "&",
    "|",
    "^",
    "~&",
    "~|",
    "~^",
    "^~",
    "&&",
    "||",
    "==",
    "!=",
    "===",
    "!==",
    "<",
    "<=",
    ">",
    ">=",
    "+",
    "-",
    "*",
    "<<",
    ">>",
    "{",
    "}",
    "->",
    "<->",
}
UNARY_OPS = {"!", "~", "&", "|", "^", "~&", "~|", "~^", "^~", "-", "+"}
BINARY_OPS = {
    "&&",
    "||",
    "==",
    "!=",
    "===",
    "!==",
    "<",
    "<=",
    ">",
    ">=",
    "+",
    "-",
    "*",
    "<<",
    ">>",
    "&",
    "|",
    "^",
    "~^",
    "^~",
    "?",
    ":",
}
SEQUENCE_WORDS = {
    "or",
    "and",
    "intersect",
    "throughout",
    "within",
    "first_match",
    "until",
    "s_until",
    "eventually",
    "s_eventually",
    "nexttime",
    "always",
    "implies",
    "not",
}
WITHIN_IDIOM = (
    "To say 'within N cycles', hold the trigger and look back with $past, e.g. "
    "`req ##1 req ##1 req ##1 req |=> g || $past(g) || $past(g,2) || $past(g,3)`"
)
SEQUENCE_OPS_MSG = (
    "Ranged delays ##[m:n] and the sequence operators or/and/intersect/throughout/within "
    "are not in the subset. " + WITHIN_IDIOM
)

# ---- grammar v5 (V2_SPEC B and C): bounded ranges in a consequent, and helper registers.  v4 stays as above.
GRAMMARS = ("v4", "v5")
READ_GRAMMAR = "v5"  # used to READ property files that were already gated: v5 accepts everything v4 accepts
MAX_RANGE_SPAN = 16  # N - M of one ##[M:N]
MAX_BRANCHES = 32  # alternatives (combinations of chosen delays) per property
MAX_HELPERS = 4
WITHIN_IDIOM_V5 = (
    "To say 'within N cycles' after a single-event trigger, use a bounded range in the consequent, e.g. "
    "`start |-> ##[1:4] done`. If the trigger must STAY high, hold it and look back with $past, e.g. "
    "`req ##1 req ##1 req ##1 req |=> g || $past(g) || $past(g,2) || $past(g,3)`"
)
SEQUENCE_OPS_MSG_V5 = (
    "The sequence operators or/and/intersect/throughout/within and unbounded ranges (##[m:$]) are not in "
    "the subset; a bounded range ##[m:n] is allowed only in a consequent (after |-> or |=>). " + WITHIN_IDIOM_V5
)
SELECT_AFTER_CALL_MSG = "a bit-select after a sampled function is not allowed; put the select inside the call"


def _select_after_call_msg(func: str, target, depth_text: str | None, tokens, k: int) -> str:
    """Teaching message built from the offending text, e.g. `$past(req, 2)[3]` -> write $past(req[3], 2)."""
    end = k
    while end < len(tokens) and tokens[end].text != "]":
        end += 1
    sel = "".join(t.text for t in tokens[k : end + 1])
    inner = "".join(t.text for t in target) + sel
    fix = f"{func}({inner}{', ' + depth_text if depth_text else ''})"
    return f"{SELECT_AFTER_CALL_MSG}; write {fix}"


RANGE_NOT_ALLOWED = "ranged delays ##[m:n] are allowed only after |-> or |=> (in the consequent)"
RANGE_UNBOUNDED = "unbounded ranges (##[m:$]) are not in the subset; give an upper bound"
# Verilog/SystemVerilog words a helper register may not be named (the name becomes a Verilog identifier)
RESERVED_NAMES = {
    "always",
    "and",
    "assign",
    "begin",
    "case",
    "default",
    "else",
    "end",
    "endcase",
    "endmodule",
    "for",
    "function",
    "if",
    "initial",
    "inout",
    "input",
    "integer",
    "localparam",
    "logic",
    "module",
    "nand",
    "negedge",
    "nor",
    "not",
    "or",
    "output",
    "parameter",
    "posedge",
    "real",
    "reg",
    "signed",
    "task",
    "time",
    "unsigned",
    "while",
    "wire",
    "xnor",
    "xor",
    "helper",
    "when",
    "bit",
    "byte",
    "int",
    "enum",
}


def _msgs(grammar: str) -> tuple[str, str]:
    """(within idiom, sequence-operator message) for a grammar; v4 messages are unchanged."""
    return (WITHIN_IDIOM_V5, SEQUENCE_OPS_MSG_V5) if grammar == "v5" else (WITHIN_IDIOM, SEQUENCE_OPS_MSG)


_TOKEN_RE = re.compile(
    r"""
    (?P<ws>\s+|//[^\n]*|/\*.*?\*/)
  | (?P<impl>\|->|\|=>)
  | (?P<delay>\#\#)
  | (?P<str>"(?:\\.|[^"\\])*")
  | (?P<num>\d*'[sS]?[bBoOdDhH][0-9a-fA-F_xXzZ?]+|'[01xXzZ]|\d[\d_]*)
  | (?P<sys>\$[A-Za-z_][A-Za-z0-9_]*)
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op><->|->|===|!==|==|!=|<=|>=|&&|\|\||<<|>>|~&|~\||~\^|\^~|[()\[\]:?,!~&|^<>+\-*{};@.=])
""",
    re.X | re.S,
)


class SvaSubsetError(ValueError):
    """The text is outside the accepted SVA subset (or refers to unknown names)."""


@dataclass
class Tok:
    kind: str
    text: str
    pos: int


def tokenize(text: str) -> list[Tok]:
    out, i = [], 0
    while i < len(text):
        m = _TOKEN_RE.match(text, i)
        if not m:
            if text[i] == "$" and out and out[-1].text == ":" and re.match(r"\$\s*\]", text[i:]):
                out.append(Tok("dollar", "$", i))  # the '$' of ##[m:$]: parsed (and rejected) with a clear message
                i += 1
                continue
            raise SvaSubsetError(f"unexpected character {text[i]!r} at offset {i}")
        kind = m.lastgroup
        if kind != "ws":
            out.append(Tok(kind, m.group(), i))
        i = m.end()
    return out


@dataclass
class Term:
    """One boolean expression at a fixed cycle offset within the property."""

    tokens: list[Tok]
    offset: int

    @property
    def text(self) -> str:
        return " ".join(t.text for t in self.tokens)


@dataclass
class Property:
    name: str
    kind: str  # assert | assume | cover
    clock: str
    disable: list[Tok] | None
    antecedent: list[Term]  # for cover / plain assert: the sequence itself
    implication: str | None  # '|->', '|=>' or None
    consequent: list[Term] = field(default_factory=list)
    source: str = ""
    # v5 (V2_SPEC B1): a consequent with a bounded range ##[M:N] is a list of branches, one list of Terms per
    # combination of chosen delays, at absolute offsets.  No range: alternatives == [] and `consequent` is used as before.
    alternatives: list[list[Term]] = field(default_factory=list)
    grammar: str = "v4"

    @property
    def terms(self) -> list[Term]:
        return self.antecedent + self.consequent + [t for branch in self.alternatives for t in branch]

    @property
    def length(self) -> int:
        return max(t.offset for t in self.terms)

    @property
    def disable_text(self) -> str:
        return " ".join(t.text for t in self.disable) if self.disable else "1'b0"


@dataclass
class Helper:
    """A helper (capture) register, grammar v5 (V2_SPEC C): ``helper NAME [W-1:0] = EXPR when COND;``.

    A register, initial value 0, updated at every rising clock edge: ``if (COND) NAME <= EXPR;``.  It ignores reset.  A
    property that reads NAME at edge t sees the value captured at the most recent EARLIER edge where COND was true.
    """

    name: str
    msb: list[Tok]  # tokens of W-1 (a literal or a parameter expression); [] means a 1-bit register
    expr: list[Tok]
    cond: list[Tok]
    source: str = ""
    width: int = 0  # set by validate_helper (or at parse time for a literal width)


# --------------------------------------------------------------------- parsing
def _expect(toks, i, text, what):
    if i >= len(toks) or toks[i].text != text:
        got = toks[i].text if i < len(toks) else "end of input"
        raise SvaSubsetError(f"expected {what!r} but found {got!r}")
    return i + 1


def _matching_paren(toks, i):
    """Index of the ')' matching the '(' at toks[i]."""
    depth = 0
    for j in range(i, len(toks)):
        if toks[j].text == "(":
            depth += 1
        elif toks[j].text == ")":
            depth -= 1
            if depth == 0:
                return j
    raise SvaSubsetError("unbalanced parentheses")


def _split_top(toks, kind):
    """Split a token list at depth-0 tokens of the given kind; return (parts, separators)."""
    parts, seps, cur, depth = [], [], [], 0
    for t in toks:
        if t.text in "([{":
            depth += 1
        elif t.text in ")]}":
            depth -= 1
        if depth == 0 and t.kind == kind:
            parts.append(cur)
            seps.append(t)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    return parts, seps


def _unwrap_sequence(toks):
    """`(a ##1 b)` -> `a ##1 b`: legal SVA wraps whole sequences in parentheses."""
    while (
        len(toks) >= 2
        and toks[0].text == "("
        and _matching_paren(toks, 0) == len(toks) - 1
        and any(t.kind == "delay" for t in toks)
    ):
        toks = toks[1:-1]
    return toks


_PAIRS = {"(": ")", "[": "]", "{": "}"}


def _matching_bracket(toks, i):
    """Index of the bracket closing the one at toks[i] ('(', '[' or '{')."""
    depth = 0
    for j in range(i, len(toks)):
        if toks[j].text in _PAIRS:
            depth += 1
        elif toks[j].text in _PAIRS.values():
            depth -= 1
            if depth == 0:
                return j
    raise SvaSubsetError("unbalanced brackets")


def _split_on(toks, sep):
    """Split a token list at depth-0 tokens whose text is ``sep``."""
    parts, cur, depth = [], [], 0
    for t in toks:
        if t.text in _PAIRS:
            depth += 1
        elif t.text in _PAIRS.values():
            depth -= 1
        if depth == 0 and t.text == sep:
            parts.append(cur)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    return parts


def _desugar_implication(toks, top=True):
    """Boolean ``a -> b`` / ``a <-> b`` (SystemVerilog logical implication / equivalence)
    into ``(!(a) || (b))`` / ``((!(a)) == (!(b)))``, which every tool reads.

    They have the lowest precedence and associate to the right.  The subset
    requires them inside parentheses, so that their extent is never in doubt.
    """
    out, k = [], 0
    while k < len(toks):
        t = toks[k]
        if t.text in _PAIRS:
            close = _matching_bracket(toks, k)
            out += [t, *_desugar_implication(toks[k + 1 : close], top=False), toks[close]]
            k = close + 1
        else:
            out.append(t)
            k += 1
    for i, t in enumerate(out):  # brackets are folded already: any '->' left is at depth 0
        if not (t.kind == "op" and t.text in ("->", "<->")):
            continue
        if top:
            raise SvaSubsetError(
                f"logical {'implication' if t.text == '->' else 'equivalence'} '{t.text}' must "
                f"be inside parentheses, e.g. (a {t.text} b); for a property-level "
                f"implication use |-> or |=>"
            )
        a, b = out[:i], _desugar_implication(out[i + 1 :], top=False)
        if not a or not b:
            raise SvaSubsetError(f"'{t.text}' needs an expression on both sides")

        def op(x):
            return Tok("op", x, t.pos)

        if t.text == "->":
            return [op("("), op("!"), op("("), *a, op(")"), op("||"), op("("), *b, op(")"), op(")")]
        return [
            op("("),
            op("("),
            op("!"),
            op("("),
            *a,
            op(")"),
            op(")"),
            op("=="),
            op("("),
            op("!"),
            op("("),
            *b,
            op(")"),
            op(")"),
            op(")"),
        ]
    return out


def _check_expression(toks, where, grammar="v4"):
    """Raise unless ``toks`` is one complete expression (operand, operator, operand ...).

    The gate promises that everything it accepts compiles.  A dangling
    operator (``g ||``) or two operands in a row must be caught here, not by Yosys.
    """
    if not toks:
        raise SvaSubsetError(f"empty expression in {where}")
    expect_operand, k, ternary = True, 0, 0
    while k < len(toks):
        t = toks[k]
        if not expect_operand:
            if t.kind == "op" and t.text in BINARY_OPS:
                ternary += (t.text == "?") - (t.text == ":")
                expect_operand = True
                k += 1
                continue
            raise SvaSubsetError(f"missing operator between {toks[k - 1].text!r} and {t.text!r} in {where}")
        if t.kind == "op" and t.text in UNARY_OPS:
            k += 1
            continue
        if t.kind in ("id", "num"):
            k += 1
        elif t.kind == "sys":
            if k + 1 >= len(toks) or toks[k + 1].text != "(":
                raise SvaSubsetError(f"{t.text} needs '(' in {where}")
            close = _matching_bracket(toks, k + 1)
            if t.text in COMBINATIONAL_FUNCS:
                _check_expression(toks[k + 2 : close], where, grammar)
            k = close + 1
        elif t.text == "(":
            close = _matching_bracket(toks, k)
            _check_expression(toks[k + 1 : close], where, grammar)
            k = close + 1
        elif t.text == "{":
            close = _matching_bracket(toks, k)
            for part in _split_on(toks[k + 1 : close], ","):
                if len(part) >= 2 and part[1].text == "{" and _matching_bracket(part, 1) == len(part) - 1:
                    _check_expression(part[:1], where, grammar)  # replication {N{...}}
                    for sub in _split_on(part[2:-1], ","):
                        _check_expression(sub, where, grammar)
                else:
                    _check_expression(part, where, grammar)
            k = close + 1
        else:
            extra = f". {_msgs(grammar)[1]}" if t.kind == "delay" else ""
            raise SvaSubsetError(f"expected a value but found {t.text!r} in {where}{extra}")
        while k < len(toks) and toks[k].text == "[":  # bit / part selects
            close = _matching_bracket(toks, k)
            for sub in _split_on(toks[k + 1 : close], ":"):
                _check_expression(sub, where, grammar)
            k = close + 1
        expect_operand = False
    if expect_operand:
        raise SvaSubsetError(f"expression ends with the operator {toks[-1].text!r} in {where}")
    if ternary:
        raise SvaSubsetError(f"unmatched '?' / ':' in {where}")


def _parse_range(part, grammar):
    """``[ M : N ] rest...`` -> (M, N, rest tokens).  ``part`` starts with '['."""
    close = _matching_bracket(part, 0)
    inner = part[1:close]
    if any(t.kind == "dollar" for t in inner):
        raise SvaSubsetError(RANGE_UNBOUNDED)
    bounds = _split_on(inner, ":")
    if len(bounds) != 2 or any(len(b) != 1 or b[0].kind != "num" or not b[0].text.isdigit() for b in bounds):
        raise SvaSubsetError("a range must be ##[M:N] with two plain integers")
    m, n = int(bounds[0][0].text), int(bounds[1][0].text)
    if not 0 <= m <= n <= MAX_DELAY:
        raise SvaSubsetError(f"range ##[{m}:{n}] must satisfy 0 <= M <= N <= {MAX_DELAY}")
    if n - m > MAX_RANGE_SPAN:
        raise SvaSubsetError(f"range ##[{m}:{n}] is too wide: N - M may be at most {MAX_RANGE_SPAN}")
    return m, n, part[close + 1 :]


def _parse_sequence(toks, start_offset, allow_leading_delay, allow_range=False, grammar="v4"):
    """Parse ``[##N] b {##N b}`` into BRANCHES: a list of Term lists with absolute offsets.

    Without a range there is exactly one branch.  A bounded range ``##[M:N]`` (grammar v5, consequent only) forks every
    branch into N-M+1 copies, one per chosen delay.
    """
    idiom, seqmsg = _msgs(grammar)
    toks = _unwrap_sequence(toks)
    parts, seps = _split_top(toks, "delay")
    branches = [([], start_offset)]  # (terms so far, current offset)
    for idx, part in enumerate(parts):
        if idx > 0:
            # part begins with what followed '##': an integer, or a range [M:N]
            if part and part[0].text == "[":
                if grammar != "v5":
                    raise SvaSubsetError("ranged delays like ##[a:b] are not in the subset; use a fixed ##N. " + idiom)
                if not allow_range:
                    raise SvaSubsetError(RANGE_NOT_ALLOWED)
                m, n, part = _parse_range(part, grammar)
                branches = [(terms, off + k) for terms, off in branches for k in range(m, n + 1)]
                if len(branches) > MAX_BRANCHES:
                    raise SvaSubsetError(f"too many alternatives ({len(branches)}); narrow the ranges")
            else:
                if not part or part[0].kind != "num" or not part[0].text.isdigit():
                    raise SvaSubsetError("'##' must be followed by a plain integer")
                n = int(part[0].text)
                if n > MAX_DELAY:
                    raise SvaSubsetError(f"delay ##{n} exceeds the limit of {MAX_DELAY}")
                branches = [(terms, off + n) for terms, off in branches]
                part = part[1:]
        if part and idx < len(parts) - 1 and part[-1].kind == "op" and part[-1].text in BINARY_OPS | UNARY_OPS:
            raise SvaSubsetError(
                f"'{part[-1].text}' before '##' mixes a sequence into a boolean expression: "
                f"'{part[-1].text}' joins boolean expressions, not sequences. " + seqmsg
            )
        if part and idx > 0 and part[0].kind == "op" and part[0].text in BINARY_OPS - UNARY_OPS:
            raise SvaSubsetError(f"'{part[0].text}' after '##N' mixes a sequence into a boolean expression. " + seqmsg)
        if not part:
            if idx == 0 and len(parts) > 1:
                if not allow_leading_delay:
                    raise SvaSubsetError("a sequence may start with ##N only in a consequent")
                continue
            raise SvaSubsetError("empty boolean expression in sequence")
        body = _desugar_implication(part)
        branches = [(terms + [Term(body, off)], off) for terms, off in branches]
    if not branches or not branches[0][0]:
        raise SvaSubsetError("empty sequence")
    return [terms for terms, _ in branches]


def parse_property(text: str, default_name: str = "p", grammar: str = "v4") -> Property:
    if grammar not in GRAMMARS:
        raise ValueError(f"unknown grammar {grammar!r}")
    toks = tokenize(text)
    if not toks:
        raise SvaSubsetError("empty property")
    i, name = 0, default_name
    if len(toks) > 1 and toks[0].kind == "id" and toks[1].text == ":":
        name, i = toks[0].text, 2
    if i >= len(toks) or toks[i].text not in ("assert", "assume", "cover"):
        raise SvaSubsetError("a property must start with 'assert', 'assume' or 'cover' (optionally labelled)")
    kind = toks[i].text
    i = _expect(toks, i + 1, "property", "property")
    if i >= len(toks) or toks[i].text != "(":
        raise SvaSubsetError("expected '(' after 'property'")
    close = _matching_paren(toks, i)
    tail = toks[close + 1 :]
    if [t.text for t in tail] != [";"]:
        raise SvaSubsetError(
            "expected ';' right after the property's closing ')'; "
            "action blocks and 'else' clauses are not in the subset"
        )
    inner = toks[i + 1 : close]

    # clocking event
    j = _expect(inner, 0, "@", "@(posedge clk)")
    j = _expect(inner, j, "(", "@(")
    j = _expect(inner, j, "posedge", "posedge")
    if j >= len(inner) or inner[j].kind != "id":
        raise SvaSubsetError("expected a clock port name after 'posedge'")
    clock = inner[j].text
    j = _expect(inner, j + 1, ")", ")")

    disable = None
    if j < len(inner) and inner[j].text == "disable":
        j = _expect(inner, j + 1, "iff", "iff")
        if j >= len(inner) or inner[j].text != "(":
            raise SvaSubsetError("expected '(' after 'disable iff'")
        dclose = _matching_paren(inner, j)
        disable = inner[j + 1 : dclose]
        if not disable:
            raise SvaSubsetError("empty 'disable iff' condition")
        disable = _desugar_implication(disable)
        j = dclose + 1

    body = inner[j:]
    if not body:
        raise SvaSubsetError("empty property body")
    for t in body:
        if t.text in ("property", "sequence", "assert", "cover", "assume", "disable", "@"):
            raise SvaSubsetError(f"{t.text!r} may not appear inside a property body")
    sides, seps = _split_top(body, "impl")
    if len(seps) > 1:
        raise SvaSubsetError("only one implication (|-> or |=>) is allowed per property")
    if seps and kind == "cover":
        raise SvaSubsetError("cover properties take a sequence, not an implication")
    ant = _parse_sequence(sides[0], 0, allow_leading_delay=False, allow_range=False, grammar=grammar)[0]
    implication, cons, alts = None, [], []
    if seps:
        implication = seps[0].text
        last = max(t.offset for t in ant)
        branches = _parse_sequence(
            sides[1],
            last + (1 if implication == "|=>" else 0),
            allow_leading_delay=True,
            allow_range=True,
            grammar=grammar,
        )
        if len(branches) == 1:  # no range: exactly the v4 shape (keeps v4 properties byte-identical)
            cons = branches[0]
        else:
            alts = branches
    source = " ".join(re.sub(r"//[^\n]*|/\*.*?\*/", " ", text, flags=re.S).split())
    return Property(
        name, kind, clock, disable, ant, implication, cons, source=source, alternatives=alts, grammar=grammar
    )


def _seq_text(terms: list[Term]) -> str:
    """Terms at absolute offsets -> `T0 ##d1 T1 ...` (the first term's own offset is not printed)."""
    out, prev = [], None
    for t in terms:
        out.append(t.text if prev is None else f"##{t.offset - prev} {t.text}")
        prev = t.offset
    return " ".join(out)


def property_text(p: Property) -> str:
    """Print a Property back as subset text (V3_SPEC S2).

    A property with a range (``alternatives``) is returned as its recorded source: it has no single term list.
    Choice made: an implication is always printed as ``|->`` with an explicit ``##k`` before the consequent, where
    k = (first consequent offset) - (last antecedent offset); for ``|=>`` that is k >= 1, the same check."""
    if p.alternatives:
        return p.source
    head = f"{p.name}: {p.kind} property (@(posedge {p.clock}) "
    if p.disable:
        head += f"disable iff ({p.disable_text}) "
    if p.implication is None:
        return head + _seq_text(p.antecedent) + ");"
    last = max(t.offset for t in p.antecedent)
    cons, prev = [], last
    for i, t in enumerate(p.consequent):
        d = t.offset - prev
        cons.append((f"##{d} " if (d > 0 or i > 0) else "") + t.text)
        prev = t.offset
    return head + f"{_seq_text(p.antecedent)} |-> {' '.join(cons)});"


def split_consequent(p: Property) -> list[Property]:
    """Split an implication with a fixed-delay, multi-term consequent into one property per consequent term (V3_SPEC S1).

    `A |-> T1 ##d1 T2 ##d2 T3` holds exactly when `A |-> T1`, `A |-> ##d1 T2` and `A |-> ##(d1+d2) T3` all hold, each
    consequent term being checked at its own (absolute) offset.  Soundness (S3): every part is IMPLIED by the original
    property, and the AND of the parts equals the original except near reset: a part reads a shorter history window, so after
    a reset it is judged a few edges earlier, never more weakly.  Only parts PROVEN on the reference are kept by the caller,
    so scoring stays sound.  Not split: covers, plain asserts, a consequent of one term, ranges (``alternatives``)."""
    if p.kind != "assert" or p.implication not in ("|->", "|=>") or len(p.consequent) < 2 or p.alternatives:
        return [p]
    parts = []
    for k, term in enumerate(p.consequent):
        q = Property(
            f"{p.name}__t{k}", p.kind, p.clock, p.disable, list(p.antecedent), p.implication, [term], grammar=p.grammar
        )
        q.source = " ".join(property_text(q).split())
        parts.append(q)
    return parts


HELPER_FORM = "helper NAME [W-1:0] = EXPR when COND;"


def _is_helper_item(text: str) -> bool:
    try:
        toks = tokenize(text)
    except SvaSubsetError:
        return False
    return bool(toks) and toks[0].text == "helper" and not (len(toks) > 1 and toks[1].text == ":")


def parse_helper(text: str) -> Helper:
    """``helper NAME [W-1:0] = EXPR when COND;`` -> Helper (names and widths are checked by validate_helper)."""
    toks = tokenize(text)
    if not toks or toks[0].text != "helper":
        raise SvaSubsetError(f"a helper register looks like `{HELPER_FORM}`")
    if toks[-1].text != ";":
        raise SvaSubsetError(f"a helper register ends with ';': `{HELPER_FORM}`")
    toks = toks[:-1]
    if len(toks) < 2 or toks[1].kind != "id":
        raise SvaSubsetError(f"helper needs a name: `{HELPER_FORM}`")
    name, i, msb = toks[1].text, 2, []
    if i < len(toks) and toks[i].text == "[":
        close = _matching_bracket(toks, i)
        inner = toks[i + 1 : close]
        parts = _split_on(inner, ":")
        if len(parts) != 2 or [t.text for t in parts[1]] != ["0"] or not parts[0]:
            raise SvaSubsetError(f"a helper width is written [W-1:0] (the low bound must be 0): `{HELPER_FORM}`")
        msb, i = parts[0], close + 1
    if i >= len(toks) or toks[i].text != "=":
        raise SvaSubsetError(f"expected '=' after the helper name: `{HELPER_FORM}`")
    rest = toks[i + 1 :]
    whens = [k for k, t in enumerate(rest) if t.kind == "id" and t.text == "when"]
    if len(whens) != 1:
        raise SvaSubsetError(f"a helper needs exactly one 'when COND' clause: `{HELPER_FORM}`")
    expr, cond = rest[: whens[0]], rest[whens[0] + 1 :]
    if not expr:
        raise SvaSubsetError(f"empty helper expression: `{HELPER_FORM}`")
    if not cond:
        raise SvaSubsetError(f"empty helper condition after 'when': `{HELPER_FORM}`")
    source = " ".join(re.sub(r"//[^\n]*|/\*.*?\*/", " ", text, flags=re.S).split())
    return Helper(name, msb, expr, cond, source=source)


def _eval_msb(toks, params) -> int:
    """Value of a width expression: integers and parameters joined by + and - only."""
    total, sign, expect_operand = 0, 1, True
    for t in toks:
        if expect_operand:
            v = _const(t, params)
            if v is None:
                raise SvaSubsetError(f"a helper width must use only integers and parameters (got {t.text!r})")
            total += sign * v
            expect_operand = False
        elif t.text in ("+", "-"):
            sign, expect_operand = (1 if t.text == "+" else -1), True
        else:
            raise SvaSubsetError(f"a helper width must use only integers, parameters, + and - (got {t.text!r})")
    if expect_operand:
        raise SvaSubsetError("incomplete helper width")
    return total


def validate_helper(h: Helper, ports: dict[str, PortInfo], params: dict[str, int], taken=()) -> Helper:
    """Check one helper against the design's ports/parameters (NOT other helpers); sets and returns h with its width."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", h.name) or h.name.startswith("vl_"):
        raise SvaSubsetError(f"helper name {h.name!r} is not allowed (letters, digits, '_'; may not start with 'vl_')")
    if (
        h.name in ports
        or h.name in params
        or h.name in KEYWORDS
        or h.name in SEQUENCE_WORDS
        or h.name in RESERVED_NAMES
        or h.name in taken
    ):
        raise SvaSubsetError(
            f"helper name {h.name!r} is reserved or already used (ports, parameters, keywords "
            f"and other helpers cannot be reused)"
        )
    width = _eval_msb(h.msb, params) + 1 if h.msb else 1
    if not 1 <= width <= 64:
        raise SvaSubsetError(f"helper {h.name} width {width} must be 1..64 bits")
    for what, toks in (("expression", h.expr), ("condition", h.cond)):
        if any(t.kind == "sys" for t in toks):
            raise SvaSubsetError(
                f"helper {h.name} {what}: system functions ($past, $display, ...) are not allowed; "
                f"use only ports, parameters and literals"
            )
        where = f"helper {h.name} {what}"
        _analyse_bool(toks, ports, params, where, "v5")
        _check_expression(toks, where, "v5")
    from .safety import screen_text  # second layer: the helper text goes verbatim into generated Verilog

    findings = screen_text(" ".join(t.text for t in h.expr + h.cond), f"helper {h.name}")
    if findings:
        raise SvaSubsetError(
            f"helper {h.name} failed the safety screen ({findings[0].rule}: {findings[0].text}); "
            f"use only ports, parameters and literals"
        )
    h.width = width
    return h


def helper_ports(helpers, ports: dict[str, PortInfo], params: dict[str, int]) -> dict[str, PortInfo]:
    """Validate the helpers and return ports + one direction-'aux' PortInfo per helper (properties may read them)."""
    helpers = list(helpers)
    if len(helpers) > MAX_HELPERS:
        raise SvaSubsetError(f"too many helper registers ({len(helpers)}); at most {MAX_HELPERS}")
    ext, seen = dict(ports), []
    for h in helpers:
        validate_helper(h, ports, params, taken=seen)
        seen.append(h.name)
        ext[h.name] = PortInfo(h.name, "aux", h.width)
    return ext


def used_helpers(props, helpers) -> list[Helper]:
    """The helpers (in their original order) whose name is read by at least one of the properties."""
    names = set()
    for p in props:
        for t in p.terms:
            names |= {x.text for x in t.tokens if x.kind == "id"}
        names |= {x.text for x in (p.disable or []) if x.kind == "id"}
    return [h for h in helpers if h.name in names]


def split_items(text: str) -> list[str]:
    """Split a properties file into individual items at top-level ';'."""
    items, depth, start = [], 0, 0
    clean = re.sub(r"//[^\n]*|/\*.*?\*/", lambda m: " " * len(m.group()), text, flags=re.S)
    for k, ch in enumerate(clean):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == ";" and depth == 0:
            piece = text[start : k + 1].strip()
            if re.sub(r"//[^\n]*|/\*.*?\*/", "", piece, flags=re.S).strip(" ;\n\t"):
                items.append(piece)
            start = k + 1
    if re.sub(r"//[^\n]*|/\*.*?\*/", "", text[start:], flags=re.S).strip():
        raise SvaSubsetError("trailing text after the last ';'")
    return items


# ------------------------------------------------------------------ validation
@dataclass
class PortInfo:
    name: str
    direction: str  # 'in' | 'out' | 'inout'
    width: int
    signed: bool = False


@dataclass
class SampledUse:
    func: str
    port: str
    depth: int  # how many cycles back the function looks


def _analyse_bool(tokens, ports, params, where, grammar="v4") -> list[SampledUse]:
    """Check one boolean expression; return the sampled-function uses inside it."""
    uses, k = [], 0
    while k < len(tokens):
        t = tokens[k]
        if t.kind == "sys":
            if t.text in SAMPLED:
                if k + 1 >= len(tokens) or tokens[k + 1].text != "(":
                    raise SvaSubsetError(f"{t.text} needs '(' in {where}")
                close = _matching_paren(tokens, k + 1)
                arg = tokens[k + 2 : close]
                commas = [a for a in arg if a.text == ","]
                if t.text == "$past":
                    if len(commas) > 1:
                        raise SvaSubsetError(f"$past takes (port) or (port, N) in {where}")
                    if commas:
                        ci = arg.index(commas[0])
                        target, nexpr = arg[:ci], arg[ci + 1 :]
                        if len(nexpr) != 1 or not nexpr[0].text.isdigit():
                            raise SvaSubsetError(f"$past depth must be a plain integer in {where}")
                        depth = int(nexpr[0].text)
                        if not 1 <= depth <= MAX_DELAY:
                            raise SvaSubsetError(f"$past depth must be 1..{MAX_DELAY} in {where}")
                    else:
                        target, depth = arg, 1
                else:
                    if commas:
                        raise SvaSubsetError(f"{t.text} takes exactly one argument in {where}")
                    target, depth = arg, 1
                pname, _sel, width = _sampled_target(target, ports, params, t.text, where)
                if t.text in ("$rose", "$fell") and width != 1:
                    raise SvaSubsetError(f"{t.text} is only allowed on 1-bit signals; {pname} is {width} bits")
                uses.append(SampledUse(t.text, pname, depth))
                k = close + 1
                if k < len(tokens) and tokens[k].text == "[":
                    # found 2026-11-17: `$past(tx_data, 5)[0]` was accepted but neither Yosys nor Vivado XSim can read it
                    dtxt = str(depth) if (t.text == "$past" and commas) else None
                    raise SvaSubsetError(_select_after_call_msg(t.text, target, dtxt, tokens, k))
                continue
            if t.text in COMBINATIONAL_FUNCS:
                if k + 1 >= len(tokens) or tokens[k + 1].text != "(":
                    raise SvaSubsetError(f"{t.text} needs '(' in {where}")
                close = _matching_paren(tokens, k + 1)
                inner = tokens[k + 2 : close]
                if any(x.kind == "sys" for x in inner):
                    raise SvaSubsetError(f"{t.text} argument may not contain system functions in {where}")
                uses.extend(_analyse_bool(inner, ports, params, where, grammar))
                k = close + 1
                if k < len(tokens) and tokens[k].text == "[":
                    raise SvaSubsetError(
                        f"a bit-select after {t.text}(...) is not allowed; select inside the argument or compare the whole value"
                    )
                continue
            raise SvaSubsetError(f"system function {t.text} is not in the subset (in {where})")
        if t.kind == "id":
            if k + 1 < len(tokens) and tokens[k + 1].text == ".":
                raise SvaSubsetError(
                    f"hierarchical references like {t.text}.<name> are not allowed in {where}: "
                    f"properties may use only design ports and parameters"
                )
            if t.text in KEYWORDS:
                raise SvaSubsetError(f"keyword {t.text!r} cannot appear inside an expression ({where})")
            if t.text in SEQUENCE_WORDS and t.text not in ports and t.text not in params:
                raise SvaSubsetError(
                    f"'{t.text}' is a sequence/property operator and is not in the subset "
                    f"({where}). " + _msgs(grammar)[1]
                )
            if t.text not in ports and t.text not in params:
                raise SvaSubsetError(
                    f"unknown name {t.text!r} in {where}: properties may use only design "
                    f"ports and parameters (internal signals are not visible)"
                )
        elif t.kind == "op" and t.text == "[" and k > 0 and tokens[k - 1].text == ")":
            raise SvaSubsetError(
                f"a bit-select can only follow a port or parameter name, not a parenthesised expression ({where}): "
                f"write x[0], or $past(x[0], N) for an earlier value of one bit"
            )
        elif t.kind == "op" and t.text == ".":
            raise SvaSubsetError(
                f"hierarchical references like a.b are not allowed in {where}: "
                f"properties may use only design ports and parameters"
            )
        elif t.kind == "op" and t.text == "=":
            raise SvaSubsetError(f"assignment '=' is not allowed in {where}; did you mean '=='?")
        elif t.kind == "str":
            raise SvaSubsetError(f"string literals are not allowed in {where}")
        elif t.kind == "op" and t.text not in ALLOWED_OPS:
            raise SvaSubsetError(f"operator {t.text!r} is not allowed in {where}")
        elif t.kind in ("impl", "delay"):
            raise SvaSubsetError(
                f"{t.text!r} cannot appear inside a boolean expression ({where}); a sequence "
                f"may be parenthesised as a whole, but not mixed into &&, || or other operators"
            )
        k += 1
    depth = 0
    for t in tokens:
        depth += t.text in "([{"
        depth -= t.text in ")]}"
        if depth < 0:
            raise SvaSubsetError(f"unbalanced brackets in {where}")
    if depth:
        raise SvaSubsetError(f"unbalanced brackets in {where}")
    return uses


def _const(tok, params):
    if tok.text.isdigit():
        return int(tok.text)
    if tok.kind == "id" and tok.text in params:
        return int(params[tok.text])
    return None


def _sampled_target(target, ports, params, func, where):
    """Argument of a sampled function: PORT, PORT[c] or PORT[c:c] with constant c."""
    if not target or target[0].kind != "id":
        raise SvaSubsetError(
            f"{func} argument must be a port name (optionally with a constant bit-select) in "
            f"{where} (got {' '.join(x.text for x in target) or 'nothing'})"
        )
    pname = target[0].text
    if pname not in ports:
        raise SvaSubsetError(f"{func}({pname}): {pname!r} is not a port of the design")
    rest = target[1:]
    if not rest:
        return pname, "", ports[pname].width
    if len(rest) == 3 and rest[0].text == "[" and rest[2].text == "]" and _const(rest[1], params) is not None:
        return pname, f"[{rest[1].text}]", 1
    if (
        len(rest) == 5
        and rest[0].text == "["
        and rest[2].text == ":"
        and rest[4].text == "]"
        and _const(rest[1], params) is not None
        and _const(rest[3], params) is not None
    ):
        hi, lo = _const(rest[1], params), _const(rest[3], params)
        return pname, f"[{rest[1].text}:{rest[3].text}]", abs(hi - lo) + 1
    raise SvaSubsetError(
        f"{func} argument must be a single port name or a constant bit-select of one in "
        f"{where} (got {' '.join(x.text for x in target)})"
    )


def validate(prop: Property, ports: dict[str, PortInfo], params: dict[str, int]) -> None:
    if prop.clock not in ports or ports[prop.clock].direction != "in" or ports[prop.clock].width != 1:
        raise SvaSubsetError(f"clock {prop.clock!r} must be a 1-bit input port")
    if prop.disable:
        if any(t.kind == "sys" for t in prop.disable):
            raise SvaSubsetError("system functions are not allowed in 'disable iff'")
        _analyse_bool(prop.disable, ports, params, "disable iff", prop.grammar)
        _check_expression(prop.disable, "disable iff", prop.grammar)
    for n, term in enumerate(prop.terms):
        _analyse_bool(term.tokens, ports, params, f"{prop.name} term {n}", prop.grammar)
        _check_expression(term.tokens, f"{prop.name} term {n}", prop.grammar)
    if history_window(prop, ports, params) > MAX_WINDOW:
        raise SvaSubsetError(f"{prop.name}: history window exceeds {MAX_WINDOW} cycles")
    if prop.kind in ("assert", "assume") and prop.implication is None and len(prop.terms) > 1:
        # `assert property (a ##4 b)` means "a holds on EVERY cycle, and b four cycles
        # after each": almost never what is meant.  Style rule of this subset: a
        # multi-cycle assertion must say what triggers it.
        raise SvaSubsetError(
            f"{prop.name}: a multi-cycle assertion needs a trigger: write `TRIGGER |-> SEQ` "
            f"or `TRIGGER |=> SEQ`. Without |->/|=> the first term must hold on every cycle"
        )


def _term_lookback(term: Term, ports, params) -> int:
    uses = _analyse_bool(term.tokens, ports, params, "term")
    return max((u.depth for u in uses), default=0)


def history_window(prop: Property, ports, params) -> int:
    """Edges before the judging edge whose disable must be false (see module docstring)."""
    L = prop.length
    return max((L - t.offset) + _term_lookback(t, ports, params) for t in prop.terms)


# ----------------------------------------------------------------- compilation
def _rewrite_term(term: Term, hist, four_state: bool = False) -> str:
    """Expression text with sampled functions replaced by history registers.

    ``hist(port, n)`` returns the name of the register holding port's value n
    cycles before the term is evaluated (n == 0 means the live port).

    ``four_state`` (simulation only): sampled-value functions compare with case
    equality, as the SVA standard defines them, so X -> value counts as a change
    and X -> 1 as a rise.  Formal is 2-state, where both forms are the same.
    """
    toks, out, k = term.tokens, [], 0
    while k < len(toks):
        t = toks[k]
        if t.kind == "sys" and t.text in SAMPLED:
            close = _matching_paren(toks, k + 1)
            arg = toks[k + 2 : close]
            port = arg[0].text
            commas = [i for i, a in enumerate(arg) if a.text == ","]
            sel_toks = arg[1 : commas[0]] if commas else arg[1:]
            sel = "".join(x.text for x in sel_toks)
            n = int(arg[commas[0] + 1].text) if commas else 1

            def h(d):
                return f"{hist(port, d)}{sel}"

            if t.text == "$past":
                out.append(f"({h(n)})")
            elif four_state and t.text == "$rose":
                out.append(f"(({h(0)} === 1'b1) && ({h(1)} !== 1'b1))")
            elif four_state and t.text == "$fell":
                out.append(f"(({h(0)} === 1'b0) && ({h(1)} !== 1'b0))")
            elif four_state and t.text == "$stable":
                out.append(f"({h(0)} === {h(1)})")
            elif four_state:  # $changed
                out.append(f"({h(0)} !== {h(1)})")
            elif t.text == "$rose":
                out.append(f"({h(0)} && !{h(1)})")
            elif t.text == "$fell":
                out.append(f"(!{h(0)} && {h(1)})")
            elif t.text == "$stable":
                out.append(f"({h(0)} == {h(1)})")
            else:  # $changed
                out.append(f"({h(0)} != {h(1)})")
            k = close + 1
            continue
        if t.kind == "sys" and t.text in COMBINATIONAL_FUNCS:
            close = _matching_paren(toks, k + 1)
            inner = _rewrite_term(Term(toks[k + 2 : close], term.offset), hist, four_state)
            if t.text == "$onehot":
                out.append(f"((({inner}) != 0) && ((({inner}) & (({inner}) - 1'b1)) == 0))")
            else:
                out.append(f"(((({inner}) & (({inner}) - 1'b1)) == 0))")
            k = close + 1
            continue
        out.append(t.text)
        k += 1
    return " ".join(out)


def _vlog_id(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def compile_monitor(
    props: list[Property], ports: dict[str, PortInfo], params: dict[str, int], module_name: str = "vl_props", helpers=()
) -> str:
    """Emit one synthesizable checker module for the given properties.

    Under `ifdef FORMAL` the checks become Yosys immediate assert/assume/cover
    statements; otherwise they print `[VL_SVA_FAIL] name` (simulation).

    ``helpers`` (grammar v5): helper registers, emitted as ``reg NAME`` inside the module; properties may read them
    like ports.  The module's ports are unchanged.
    """
    helpers = list(helpers)
    design_ports = ports
    ports = helper_ports(helpers, design_ports, params) if helpers else design_ports
    for p in props:
        validate(p, ports, params)
    clocks = {p.clock for p in props}
    if len(clocks) > 1:
        raise SvaSubsetError(f"all properties must use one clock; found {sorted(clocks)}")

    lines = []
    port_decls = []
    for pi in design_ports.values():
        rng = f"[{pi.width - 1}:0] " if pi.width > 1 else ""
        sgn = "signed " if pi.signed else ""
        port_decls.append(f"    input wire {sgn}{rng}{pi.name}")
    lines.append(f"module {module_name} (\n" + ",\n".join(port_decls) + "\n);")
    for name, value in params.items():
        lines.append(f"    localparam integer {name} = {value};")
    if not props:
        lines.append("endmodule")
        return "\n".join(lines) + "\n"
    clk = props[0].clock
    for h in helpers:
        rng = f"[{h.width - 1}:0] " if h.width > 1 else ""
        lines.append(f"    // helper: {h.source[:150]}")
        lines.append(f"    reg {rng}{h.name} = 0;")
        lines.append(
            f"    always @(posedge {clk}) if ({' '.join(t.text for t in h.cond)}) "
            f"{h.name} <= {' '.join(t.text for t in h.expr)};"
        )

    # Shared history registers for sampled functions. Each port only needs as
    # much history as its deepest $past/$rose/... use, because whole-term delays
    # are done afterwards with 1-bit pipelines.
    port_hist: dict[str, int] = {}
    for p in props:
        for t in p.terms:
            for u in _analyse_bool(t.tokens, ports, params, p.name):
                port_hist[u.port] = max(port_hist.get(u.port, 0), u.depth)
    for port, depth in sorted(port_hist.items()):
        pi = ports[port]
        rng = f"[{pi.width - 1}:0] " if pi.width > 1 else ""
        sgn = "signed " if pi.signed else ""
        for n in range(1, depth + 1):
            lines.append(f"    reg {sgn}{rng}vl_h_{port}_{n} = 0;")
        lines.append(f"    always @(posedge {clk}) begin")
        for n in range(depth, 0, -1):
            src = port if n == 1 else f"vl_h_{port}_{n - 1}"
            lines.append(f"        vl_h_{port}_{n} <= {src};")
        lines.append("    end")

    def hist(port, n):
        return port if n == 0 else f"vl_h_{port}_{n}"

    # One saturating 'age' counter per distinct disable condition.
    ages: dict[str, str] = {}
    for p in props:
        if p.disable_text not in ages:
            ages[p.disable_text] = f"vl_age_{len(ages)}"
            nm = ages[p.disable_text]
            lines.append(f"    // {nm} = consecutive earlier edges at which ({p.disable_text}) was false")
            lines.append(f"    reg [7:0] {nm} = 0;")
            lines.append(f"    always @(posedge {clk}) begin")
            lines.append(f"        if ({p.disable_text}) {nm} <= 0;")
            lines.append(f"        else if ({nm} != 8'd255) {nm} <= {nm} + 1'b1;")
            lines.append("    end")

    lines.append("`ifndef FORMAL")
    lines.append("    integer vl_fail_count = 0;")
    lines.append("`endif")

    for p in props:
        pid = _vlog_id(p.name)
        L = p.length
        H = history_window(p, ports, params)
        lines.append(f"    // ---- {p.source[:150]}")
        refs = []
        for n, t in enumerate(p.terms):
            expr = _rewrite_term(t, hist)
            expr4 = _rewrite_term(t, hist, four_state=True)
            w = f"vl_{pid}_t{n}"
            if expr4 == expr:
                lines.append(f"    wire {w} = ({expr});")
            else:  # simulation: SVA's 4-state sampled-value functions
                lines += ["`ifdef FORMAL", f"    wire {w} = ({expr});", "`else", f"    wire {w} = ({expr4});", "`endif"]
            shift = L - t.offset
            for s in range(1, shift + 1):
                lines.append(f"    reg {w}_d{s} = 1'b0;")
            if shift:
                lines.append(f"    always @(posedge {clk}) begin")
                for s in range(shift, 0, -1):
                    src = w if s == 1 else f"{w}_d{s - 1}"
                    lines.append(f"        {w}_d{s} <= {src};")
                lines.append("    end")
            refs.append(f"{w}_d{shift}" if shift else w)
        n_ant = len(p.antecedent)
        ant = " && ".join(refs[:n_ant]) or "1'b1"
        # Simulation: a term holds only if it is exactly 1.  SVA treats a boolean that
        # evaluates to X or Z as false, so an X antecedent does not trigger the check
        # and an X consequent fails it (formal is 2-state: no X).
        ant4 = " && ".join(f"({r} === 1'b1)" for r in refs[:n_ant]) or "1'b1"
        if p.alternatives:  # ranged delay: the consequent holds if ANY branch holds completely
            cons_parts, cons4_parts, k = [], [], n_ant
            for branch in p.alternatives:
                rs = refs[k : k + len(branch)]
                k += len(branch)
                cons_parts.append("(" + " && ".join(rs) + ")")
                cons4_parts.append("(" + " && ".join(f"({r} === 1'b1)" for r in rs) + ")")
            cons = " || ".join(cons_parts)
            cons4 = " || ".join(cons4_parts)
        else:
            cons = " && ".join(refs[n_ant:])
            cons4 = " && ".join(f"({r} === 1'b1)" for r in refs[n_ant:])
        guard = f"!({p.disable_text}) && ({ages[p.disable_text]} >= 8'd{H})"
        lines.append(f"    wire vl_{pid}_guard = {guard};")
        if p.kind == "cover":
            cond = f"vl_{pid}_guard && ({ant})"
            lines.append(f"    wire vl_{pid}_hit = {cond};")
            lines.append("`ifdef FORMAL")
            lines.append(f"    always @(posedge {clk}) {pid}: cover (vl_{pid}_hit);")
            lines.append("`else")
            lines.append(f"    wire vl_{pid}_hit4 = vl_{pid}_guard && ({ant4});")
            lines.append(f"    reg vl_{pid}_seen = 0;")
            lines.append(
                f"    always @(posedge {clk}) if (vl_{pid}_hit4 && !vl_{pid}_seen) begin "
                f'vl_{pid}_seen <= 1; $display("[VL_COVER_HIT] {p.name} t=%0t", $time); end'
            )
            lines.append("`endif")
            continue
        ok = f"(!({ant}) || ({cons}))" if p.implication else f"({ant})"
        lines.append(f"    wire vl_{pid}_ok = {ok};")
        tag = "VL_SVA_FAIL" if p.kind == "assert" else "VL_ASSUME_FAIL"
        lines.append("`ifdef FORMAL")
        stmt = "assert" if p.kind == "assert" else "assume"
        lines.append(f"    always @(posedge {clk}) if (vl_{pid}_guard) {pid}: {stmt} (vl_{pid}_ok);")
        lines.append("`else")
        ok4 = f"(!({ant4}) || ({cons4}))" if p.implication else f"({ant4})"
        lines.append(f"    wire vl_{pid}_ok4 = {ok4};")
        lines.append(
            f"    always @(posedge {clk}) if (vl_{pid}_guard && !vl_{pid}_ok4) begin "
            f'vl_fail_count = vl_fail_count + 1; $display("[{tag}] {p.name} t=%0t", $time); end'
        )
        lines.append("`endif")
        if p.implication:
            # Vacuity probe: can the antecedent ever complete while the check is armed?
            lines.append(f"    wire vl_{pid}_trig = vl_{pid}_guard && ({ant});")
            lines.append("`ifdef FORMAL")
            lines.append("`ifdef VL_VACUITY")
            lines.append(f"    always @(posedge {clk}) {pid}__trigger: cover (vl_{pid}_trig);")
            lines.append("`endif")
            lines.append("`else")
            lines.append(f"    wire vl_{pid}_trig4 = vl_{pid}_guard && ({ant4});")
            lines.append(f"    reg vl_{pid}_trig_seen = 0;")
            lines.append(
                f"    always @(posedge {clk}) if (vl_{pid}_trig4 && !vl_{pid}_trig_seen) begin "
                f'vl_{pid}_trig_seen <= 1; $display("[VL_TRIGGERED] {p.name} t=%0t", $time); end'
            )
            lines.append("`endif")
    lines.append("endmodule")
    return "\n".join(lines) + "\n"


def instance_text(ports: dict[str, PortInfo], module_name: str = "vl_props", scope: str = "dut") -> str:
    """Instantiation that connects the monitor to `scope`'s ports by hierarchical reference."""
    conns = ",\n".join(f"        .{p}({scope}.{p})" for p in ports)
    return f"    {module_name} u_vl_props (\n{conns}\n    );\n"


def parse_items(text: str, grammar: str = "v4") -> tuple[list[Helper], list[Property]]:
    """Parse a properties file into (helpers, properties).  Helpers are accepted only in grammar v5."""
    helpers, props, names, n = [], [], set(), 0
    for item in split_items(text):
        if _is_helper_item(item):
            if grammar != "v5":
                raise SvaSubsetError("helper registers are not in the subset (grammar v4)")
            helpers.append(parse_helper(item))
            continue
        p = parse_property(item, default_name=f"p{n}", grammar=grammar)
        n += 1
        if p.name in names:
            raise SvaSubsetError(f"duplicate property label {p.name!r}")
        names.add(p.name)
        props.append(p)
    return helpers, props


def parse_file(text: str, grammar: str = "v4") -> list[Property]:
    return parse_items(text, grammar)[1]
