"""Syntax-tree mutation of RTL.

A *mutant* is a copy of the design with one small, deliberate fault, the kind
of slip a designer makes: a wrong comparison, a flipped condition, an
off-by-one constant, a missing register update.  A good verification
environment should notice (``kill``) most of them.

Mutation sites come from pyslang's syntax tree, not from regex matches against
the source text.  Every site is a real operator, literal, condition or
assignment, located by exact byte offset.  Declarations, port lists,
parameter values and bit-range dimensions are never mutated: changing those
produces compile errors or different interfaces, not functional bugs.

Operators (the classic mutation-testing families, adapted to HDL):

  ROR  relational operator replacement      ==  ->  !=,  <  ->  <=, ...
  LOR  logical operator replacement         &&  ->  ||
  AOR  arithmetic operator replacement      +   ->  -
  BOR  bitwise operator replacement         &   ->  |
  LND  logical negation deletion            !x  ->  x
  CNI  condition negation insertion         if (c)  ->  if (!(c))
  CRP  constant replacement                 1'b1 -> 1'b0,  2'b10 -> 2'b11,  '0 -> '1
  SAH  stuck-at-hold (missing update)       x <= e  ->  x <= x
  SAC  stuck-at-constant right-hand side    assign y = e  ->  assign y = '0
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, asdict
from pathlib import Path

BINARY_SWAPS = {
    "==": ["!="],
    "!=": ["=="],
    "<": ["<=", ">"],
    "<=": ["<"],
    ">": [">=", "<"],
    ">=": [">"],
    "&&": ["||"],
    "||": ["&&"],
    "+": ["-"],
    "-": ["+"],
    "&": ["|"],
    "|": ["&"],
    "^": ["|"],
    "<<": [">>"],
    ">>": ["<<"],
}
FAMILY = {
    "==": "ROR",
    "!=": "ROR",
    "<": "ROR",
    "<=": "ROR",
    ">": "ROR",
    ">=": "ROR",
    "&&": "LOR",
    "||": "LOR",
    "+": "AOR",
    "-": "AOR",
    "&": "BOR",
    "|": "BOR",
    "^": "BOR",
    "<<": "BOR",
    ">>": "BOR",
}

EXCLUDED_ZONES = (
    "ParameterPortList",
    "AnsiPortList",
    "NonAnsiPortList",
    "ParameterDeclaration",
    "VariableDimension",
    "RangeDimensionSpecifier",
    "EventControl",
    "PortDeclaration",
)


@dataclass
class Mutant:
    id: str
    family: str
    line: int
    original: str
    replacement: str
    start: int  # byte offset of the replaced span
    end: int
    sha256: str = ""
    description: str = ""

    def apply(self, src: bytes) -> bytes:
        return src[: self.start] + self.replacement.encode() + src[self.end :]


def _kind(node) -> str:
    return str(node.kind).split(".")[-1]


def _literal_mutations(text: str) -> list[str]:
    t = text.strip()
    if t in ("'0", "'1"):
        return ["'1" if t == "'0" else "'0"]
    m = re.fullmatch(r"(\d+)'([bBdDhH])([0-9a-fA-F_]+)", t)
    if m:
        width, base, digits = int(m.group(1)), m.group(2).lower(), m.group(3).replace("_", "")
        value = int(digits, {"b": 2, "d": 10, "h": 16}[base])
        mask = (1 << width) - 1
        cands = [value ^ 1, (value + 1) & mask] if width > 1 else [value ^ 1]
        out = []
        for v in cands:
            if v != value:
                s = f"{width}'{base}{format(v, {'b': 'b', 'd': 'd', 'h': 'x'}[base])}"
                if s not in out:
                    out.append(s)
        return out
    if re.fullmatch(r"\d+", t):
        v = int(t)
        return [str(v + 1)] + ([str(v - 1)] if v > 0 else [])
    return []


def find_mutants(path: str | Path, max_per_family: int | None = None) -> list[Mutant]:
    """Enumerate single-fault mutants of one RTL file, in source order."""
    from pyslang import syntax

    path = Path(path)
    src = path.read_bytes()
    tree = syntax.SyntaxTree.fromFile(str(path))
    excluded: list[tuple[int, int]] = []
    nodes = []

    def visit(n):
        if not hasattr(n, "sourceRange"):
            return True
        k = _kind(n)
        sr = n.sourceRange
        if any(z in k for z in EXCLUDED_ZONES):
            excluded.append((sr.start.offset, sr.end.offset))
        nodes.append((k, n, sr.start.offset, sr.end.offset))
        return True

    tree.root.visit(visit)

    def in_excluded(a, b):
        return any(s <= a and b <= e for s, e in excluded)

    def line_of(off):
        return src.count(b"\n", 0, off) + 1

    raw: list[Mutant] = []

    def add(family, start, end, replacement, desc):
        original = src[start:end].decode(errors="replace")
        if original == replacement or in_excluded(start, end):
            return
        raw.append(Mutant("", family, line_of(start), original, replacement, start, end, description=desc))

    for k, n, s, e in nodes:
        op = getattr(n, "operatorToken", None)
        if op is not None and k.endswith("Expression") and "Assignment" not in k and "Unary" not in k:
            text = op.rawText
            for rep in BINARY_SWAPS.get(text, []):
                o = op.location.offset
                add(FAMILY[text], o, o + len(text), rep, f"operator {text} -> {rep}")
        elif k in ("UnaryLogicalNotExpression", "UnaryBitwiseNotExpression"):
            o = op.location.offset
            add("LND", o, o + len(op.rawText), "", f"delete {op.rawText}")
        elif k == "ConditionalPredicate":
            body = src[s:e].decode()
            add("CNI", s, e, f"!({body})", f"negate condition ({body})")
        elif k in ("IntegerVectorExpression", "IntegerLiteralExpression", "UnbasedUnsizedLiteralExpression"):
            for rep in _literal_mutations(src[s:e].decode()):
                add("CRP", s, e, rep, f"constant {src[s:e].decode().strip()} -> {rep}")
        elif k == "NonblockingAssignmentExpression":
            lhs, rhs = n.left, n.right
            ls, le = lhs.sourceRange.start.offset, lhs.sourceRange.end.offset
            rs, re_ = rhs.sourceRange.start.offset, rhs.sourceRange.end.offset
            lhs_text, rhs_text = src[ls:le].decode().strip(), src[rs:re_].decode().strip()
            if lhs_text != rhs_text and not re.fullmatch(r"'[01]|\d+'[bdh][0-9a-fA-F]+", rhs_text):
                add("SAH", rs, re_, lhs_text, f"{lhs_text} keeps its old value (missing update)")
        elif k == "AssignmentExpression":
            rhs = n.right
            rs, re_ = rhs.sourceRange.start.offset, rhs.sourceRange.end.offset
            rhs_text = src[rs:re_].decode().strip()
            if not re.fullmatch(r"'[01]", rhs_text):
                add("SAC", rs, re_, "'0", f"right-hand side stuck at '0")

    # Deduplicate identical edits, keep source order, assign stable ids.
    seen, out, counters = set(), [], {}
    for m in sorted(raw, key=lambda m: (m.start, m.end, m.replacement)):
        key = (m.start, m.end, m.replacement)
        if key in seen:
            continue
        seen.add(key)
        counters[m.family] = counters.get(m.family, 0) + 1
        if max_per_family and counters[m.family] > max_per_family:
            continue
        m.id = f"{m.family}_{counters[m.family]:03d}_L{m.line}"
        m.sha256 = hashlib.sha256(m.apply(src)).hexdigest()
        out.append(m)
    return out


def mutant_dict(m: Mutant) -> dict:
    return asdict(m)
