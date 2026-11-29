"""Screen candidate RTL before it is ever compiled next to trusted assets.

A candidate design (for example an LLM-proposed repair) must not be able to
influence the verdict except through its behaviour at its ports.  So we reject:

* system tasks/functions that print, end the simulation, read plusargs or
  touch files ($display, $finish, $value$plusargs, $fopen, ...);
* `initial` and `final` blocks, `force`/`release`, `bind`, classes and programs;
* hierarchical references (``a.b`` used as a value) that could reach the testbench;
* preprocessor `include` / `define` / `undef` and macro uses.

This is deliberately strict and fails closed: a legitimate design that uses a
struct member access is rejected too, and the report says why.  It is a
screen, not a sandbox: run untrusted HDL in an isolated machine regardless.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ALLOWED_SYSTEM_FUNCS = {"$clog2", "$bits", "$signed", "$unsigned", "$high", "$low", "$size", "$left", "$right"}
FORBIDDEN_KEYWORDS = {"initial", "final", "force", "release", "bind", "class", "program", "fork", "deassign"}

_STRIP = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', re.S)
_TOK = re.compile(r"`[A-Za-z_]\w*|\$[A-Za-z_]\w*|[A-Za-z_]\w*|\.|\(|,|\S")


@dataclass
class SafetyFinding:
    file: str
    line: int
    rule: str
    text: str


def screen_text(text: str, filename: str = "<rtl>") -> list[SafetyFinding]:
    findings = []
    stripped = _STRIP.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)
    toks = [(m.group(), stripped.count("\n", 0, m.start()) + 1) for m in _TOK.finditer(stripped)]
    for i, (tok, line) in enumerate(toks):
        if tok.startswith("`"):
            findings.append(SafetyFinding(filename, line, "preprocessor", tok))
        elif tok.startswith("$") and tok not in ALLOWED_SYSTEM_FUNCS:
            findings.append(SafetyFinding(filename, line, "system_task", tok))
        elif tok in FORBIDDEN_KEYWORDS:
            findings.append(SafetyFinding(filename, line, "forbidden_construct", tok))
        elif tok == "." and 0 < i < len(toks) - 1:
            prev, nxt = toks[i - 1][0], toks[i + 1][0]
            # '.name(' after '(' or ',' is a named port/parameter connection: allowed.
            if re.fullmatch(r"[A-Za-z_]\w*|\]|\)", prev) and re.fullmatch(r"[A-Za-z_]\w*", nxt):
                findings.append(SafetyFinding(filename, line, "hierarchical_reference", f"{prev}.{nxt}"))
    return findings


def screen_files(paths: list[Path]) -> list[SafetyFinding]:
    out = []
    for p in paths:
        out.extend(screen_text(Path(p).read_text(encoding="utf-8", errors="replace"), str(Path(p).name)))
    return out
