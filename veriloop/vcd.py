"""Tiny VCD reader: turns a counterexample waveform into a cycle-by-cycle table."""

from __future__ import annotations

import re
from pathlib import Path


def port_table(
    vcd_path: str | Path,
    scope: str = "vl_formal_top",
    max_rows: int = 24,
    signals: list[str] | None = None,
    clock: str | None = "clk",
) -> str:
    """One row per rising clock edge (the clock column itself is dropped).

    Formal traces record both clock phases; values on the row where the clock is
    high are the values sampled at that rising edge.
    """
    text = Path(vcd_path).read_text(encoding="utf-8", errors="replace")
    ids: dict[str, tuple[str, int]] = {}
    stack: list[str] = []
    for m in re.finditer(
        r"\$scope\s+\w+\s+(\S+)\s+\$end|\$upscope\s+\$end|\$var\s+\w+\s+(\d+)\s+(\S+)\s+(\S+)(?:\s+\[[^\]]*\])?\s+\$end",
        text,
    ):
        if m.group(1):
            stack.append(m.group(1))
        elif m.group(0).startswith("$upscope"):
            stack.pop() if stack else None
        else:
            width, ident, name = int(m.group(2)), m.group(3), m.group(4)
            if stack and stack[-1] == scope and (signals is None or name in signals):
                ids.setdefault(ident, (name, width))
    if not ids:
        return "(no signals found in counterexample)"
    body = text.split("$enddefinitions", 1)[-1]
    values: dict[str, str] = {}
    rows: list[tuple[int, dict]] = []
    time = None
    for tok in body.split():
        if tok.startswith("#"):
            if time is not None:
                rows.append((time, dict(values)))
            time = int(tok[1:])
        elif tok[0] in "01xzXZ" and tok[1:] in ids:
            values[tok[1:]] = tok[0]
        elif tok[0] in "bB":
            pending = tok[1:]
            values["__pending__"] = pending
        elif "__pending__" in values and tok in ids:
            values[tok] = values.pop("__pending__")
    if time is not None:
        rows.append((time, dict(values)))
    names = sorted(ids.items(), key=lambda kv: kv[1][0])
    clk_id = next((i for i, (n, _) in names if n == clock), None) if clock else None
    if clk_id is not None:
        rows = [r for r in rows if r[1].get(clk_id) == "1"]
        names = [kv for kv in names if kv[0] != clk_id]

    def fmt(v, w):
        if v is None:
            return "-"
        if w == 1:
            return v
        try:
            return hex(int(v, 2))
        except ValueError:
            return v

    header = "cycle | " + " | ".join(n for _, (n, _) in names)
    lines = [header, "-" * len(header)]
    # one row per distinct timestamp, numbered as cycles
    for cyc, (_, vals) in enumerate(rows[:max_rows]):
        lines.append(f"{cyc:5d} | " + " | ".join(fmt(vals.get(i), w) for i, (_, w) in names))
    return "\n".join(lines)
