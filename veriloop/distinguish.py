"""A distinguishing input sequence between the reference design and a buggy one, as a port table (V2_SPEC F1).

Built and tested; not used for any reported number (route C was dropped, see results/HISTORY.md).

Route C (mutation-guided refinement) shows a model WHAT a design bug does without showing any RTL: the equivalence
checker finds an input sequence on which the correct design and the buggy design produce different outputs, and this
module renders it as a table of inputs, the correct design's outputs and the buggy design's outputs.

How the miter names things: the formal wrapper ``vl_formal_top`` (see ``equiv.miter_text``) has the free inputs under
their own names, and for every output ``X`` a wire ``r_X`` (reference) and ``c_X`` (candidate = the buggy design).

Why the outputs are re-simulated (found 2026-11-16 while building this): in the formal waveform the registered outputs of a
row are one clock behind the inputs of the same row, compared with an ordinary simulation that samples outputs at the
rising edge before the edge's update (the convention properties and the spec examples use).  A table taken straight from
the waveform would therefore disagree with how a property reads the same ports.  So only the INPUT sequence is taken from
the formal trace; both designs are then simulated (Icarus) on it and the outputs in the table come from the simulation.
The simulation must show a difference (outputs that a design.json "care" condition excludes, such as the FIFO's ``rd_data``
while ``empty``, do not count); otherwise there is no table.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .design import Design, elaborate_ports
from .equiv import DIFFERENT, check_equivalence
from .sva_subset import tokenize
from .vcd import port_table


def _parse(table: str) -> tuple[list[str], list[list[str]]]:
    lines = table.splitlines()
    header = [c.strip() for c in lines[0].split("|")]
    return header, [[c.strip() for c in ln.split("|")] for ln in lines[2:]]


def _to_int(text: str, width: int) -> int:
    if text.startswith("0x"):
        return int(text, 16)
    return int(text, 2) if width > 1 else int(text)


def _care_ok(cond: str, ports, ref: dict) -> bool:
    """Evaluate a design.json care condition on the reference's outputs (``!empty``, ``count != 0``, ...)."""
    words = []
    for t in tokenize(cond):
        if t.kind == "id" and t.text in ports:
            v = ref.get(t.text)
            words.append(str(v if isinstance(v, int) else 0))
        else:
            words.append({"!": " not ", "&&": " and ", "||": " or "}.get(t.text, t.text))
    return bool(eval(" ".join(words), {"__builtins__": {}}, {}))  # noqa: S307 - the condition comes from design.json


def input_sequence(design: Design, trace: str) -> list[dict[str, int]]:
    """The free inputs per clock row of a formal trace (a VCD of the miter), as integers."""
    ports, _ = elaborate_ports(design)
    ins = [p for p in ports.values() if p.direction == "in" and p.name != design.clock]
    header, rows = _parse(port_table(trace, max_rows=10**6, signals=[p.name for p in ins], clock=design.clock))
    col = {n: i for i, n in enumerate(header)}
    seq = []
    for r in rows:
        seq.append({p.name: (_to_int(r[col[p.name]], p.width) if r[col[p.name]] not in ("-", "x") else 0) for p in ins})
    return seq


def simulate(design: Design, rtl: Path, seq: list[dict[str, int]], work: Path) -> list[dict[str, str]]:
    """Outputs seen at each rising edge (before the edge's update) when ``seq[k]`` is applied at edge k.

    Edge 0's inputs are applied at 1 ns (a real 1 -> 0 reset edge before the first clock edge at 5 ns); the others at the
    falling edge before their rising edge.  Values come back as lowercase hex strings ('x' where unknown).
    """
    ports, params = elaborate_ports(design)
    ins = [p for p in ports.values() if p.direction == "in" and p.name != design.clock]
    outs = [p for p in ports.values() if p.direction != "in"]
    L = ["`timescale 1ns/1ns", "module vl_distinguish_tb;", "  reg clk = 0;"]
    for p in ins:
        L.append(
            f"  reg [{p.width - 1}:0] {p.name} = {'1' if p.name == design.reset_port and design.reset_active_low else '0'};"
        )
    for p in outs:
        L.append(f"  wire [{p.width - 1}:0] {p.name};")
    pm = ", ".join(f".{k}({v})" for k, v in params.items())
    L.append(f"  {design.top} #({pm}) dut ({', '.join(f'.{p}({p})' for p in ports)});")
    L.append("  always #5 clk = ~clk;")
    L.append("  initial begin")
    for k, row in enumerate(seq):
        vec = " ".join(f"{p.name} = {p.width}'d{row[p.name]};" for p in ins)
        L.append(f"    {'#1' if k == 0 else '@(negedge clk)'} begin {vec} end")
    L.append("  end")
    fmt = " ".join(f"{p.name}=%0h" for p in outs)
    L.append("  integer e = 0;")
    L.append(
        f'  always @(posedge clk) begin $display("ROW %0d {fmt}", e, {", ".join(p.name for p in outs)}); '
        f"e = e + 1; if (e == {len(seq)}) $finish; end"
    )
    L.append("endmodule")
    work.mkdir(parents=True, exist_ok=True)
    tb = work / "tb.sv"
    tb.write_text("\n".join(L) + "\n", encoding="utf-8")
    exe = work / "sim.vvp"
    subprocess.run(
        ["iverilog", "-g2012", "-o", str(exe), str(tb), str(rtl)], check=True, capture_output=True, text=True
    )
    out = subprocess.run(["vvp", "-n", str(exe)], capture_output=True, text=True, timeout=60).stdout
    rows: list[dict[str, str]] = []
    for line in out.splitlines():
        m = re.match(r"ROW (\d+) (.*)", line)
        if m:
            rows.append(dict(kv.split("=") for kv in m.group(2).split()))
    return rows


def _first_difference(design: Design, ports, ref_rows, bug_rows) -> int | None:
    care = (design.extra.get("equiv") or {}).get("care", {})
    outs = [p for p in ports.values() if p.direction != "in"]
    for i, (r, b) in enumerate(zip(ref_rows, bug_rows)):
        refv = {p.name: (int(r[p.name], 16) if "x" not in r[p.name] else None) for p in outs}
        for p in outs:
            if care.get(p.name) and not _care_ok(care[p.name], ports, refv):
                continue
            if "x" in r[p.name] + b[p.name]:  # unknown (e.g. a register the buggy design never resets): not a behaviour
                continue
            if r[p.name] != b[p.name]:
                return i
    return None


def _lit(value: int | str, width: int) -> str:
    """A SystemVerilog literal as in the spec examples: 1-bit as 0/1, up to 4 bits as 4'b0101, wider as 8'h02."""
    if isinstance(value, str):
        if "x" in value or "z" in value:
            return "x"
        value = int(value, 16)
    if width == 1:
        return str(value)
    return f"{width}'b{value:0{width}b}" if width <= 4 else f"{width}'h{value:0{(width + 3) // 4}x}"


MAX_TABLE_ROWS = 40


def distinguishing_result(
    design: Design, mutant_rtl: Path, work: Path, max_rows: int = MAX_TABLE_ROWS
) -> tuple[str | None, str]:
    """(table, reason): the table, or None with the reason there is none (``equivalent``, ``no simulated difference``,
    ``too long`` ...).

    Columns: ``edge | <input ports> | <each output: correct> | <each output: buggy>`` with SystemVerilog literals; the first
    edge at which a (cared-for) output differs is marked ``<- first difference``.  The table starts at edge 0 (the start of the
    trace is never cut off) and ends one edge after the first difference.  Runs of 3 or more consecutive edges on which every
    input and every output (both designs) is unchanged are compressed to ``first row``, ``... (k identical edges skipped)``,
    ``last row``.  A table that is still longer than ``max_rows`` rows is not truncated: it is not produced.
    """
    if not (shutil.which("iverilog") and shutil.which("vvp")):
        return None, "iverilog not found"
    ports, _ = elaborate_ports(design)
    work = Path(work).resolve()
    res = check_equivalence(design, mutant_rtl, work / "equiv", ports=ports)
    if res.status != DIFFERENT or not res.trace:
        return None, f"not shown different ({res.status})"
    seq = input_sequence(design, res.trace)
    if not seq:
        return None, "no input sequence in the trace"
    # the formal row and the simulation edge can be one clock apart: try the sequence as given, then shifted by one
    # (a repeated first row, or without the first row) and keep the first alignment on which the simulation shows a difference
    for n, cand in enumerate((seq, [seq[0]] + seq, seq[1:])):
        if len(cand) < 2:
            continue
        ref_rows = simulate(design, design.rtl[0], cand, work / f"sim_ref_{n}")
        bug_rows = simulate(design, Path(mutant_rtl), cand, work / f"sim_bug_{n}")
        first = _first_difference(design, ports, ref_rows, bug_rows)
        if first is not None:
            break
    else:
        return None, "no simulated difference (e.g. only an unreset register differs)"
    ins = [p for p in ports.values() if p.direction == "in" and p.name != design.clock]
    outs = [p for p in ports.values() if p.direction != "in"]
    end = min(len(cand), first + 2)  # up to the first difference and one edge after it
    head = (
        ["edge"] + [p.name for p in ins] + [f"{p.name} (correct)" for p in outs] + [f"{p.name} (buggy)" for p in outs]
    )
    body = []  # (edge, cells)
    for i in range(end):
        body.append(
            (
                i,
                [_lit(cand[i][p.name], p.width) for p in ins]
                + [_lit(ref_rows[i][p.name], p.width) for p in outs]
                + [_lit(bug_rows[i][p.name], p.width) for p in outs],
            )
        )
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    i = 0
    while i < len(body):
        j = i
        while j + 1 < len(body) and body[j + 1][1] == body[i][1] and j + 1 != first:
            j += 1
        run = j - i + 1
        keep = [i] if run == 1 else [i, j] if run == 2 else [i, None, j]
        for k in keep:
            if k is None:
                lines.append(f"| ... ({run - 2} identical edges skipped) |")
            else:
                e, cells = body[k]
                lines.append(
                    "| " + " | ".join([str(e)] + cells) + " |" + ("  <- first difference" if e == first else "")
                )
        i = j + 1
    if len(lines) - 2 > max_rows:
        return None, f"too long ({len(lines) - 2} rows after compression, limit {max_rows})"
    return chr(10).join(lines), "ok"


def distinguishing_table(design: Design, mutant_rtl: Path, work: Path, max_rows: int = MAX_TABLE_ROWS) -> str | None:
    """The table of :func:`distinguishing_result`, or None."""
    return distinguishing_result(design, mutant_rtl, work, max_rows)[0]
