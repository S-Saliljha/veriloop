"""Worked examples in a spec (``spec_v2.md``), machine-checked against the reference RTL (V2_SPEC G).

Why: a spec's prose can be misread (level vs edge ``tx_start``, when the byte is captured, "within N" read as "at N").
A worked example is a small, concrete trace that pins the meaning down.  An example in the spec is only worth giving to
a model if it is TRUE, so every example is run against the reference design in simulation; a wrong example fails.

Format (one table per example, in a section ``## Examples``)::

    ### Example E1: all four request (requirements: R1, R5)
    Plain sentence(s).
    | edge | rst_n | req | grant |
    |---|---|---|---|
    | 0 | 0 | 4'b0000 | 4'b0000 |
    | ... |
    | 5 | 1 | 4'b1111 | - |

* ``edge`` numbers are the rising clock edges 0, 1, 2, ...  Inputs are the values the design sees AT that edge
  (they change on the falling edge before it, so they are stable at the edge).  Outputs are the values seen AT that
  edge before the edge's update, i.e. as a property samples them.  ``-`` = not specified.
* Literals: decimal, or ``4'b0101`` / ``8'hA5``.
* ``| ... |`` row: the inputs of the previous listed edge are held, and outputs are not checked, until the next listed edge.
* Every example starts with at least 2 edges of reset (``rst_n`` = 0).
"""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .design import Design, elaborate_ports

_HEADING = re.compile(r"^###\s+Example\s+(E\d+)\s*:\s*(.*?)\s*(?:\(requirements?:\s*([^)]*)\))?\s*$")
_LITERAL = re.compile(r"^(?:(\d+)'([bBdDhH])([0-9a-fA-F_xXzZ]+)|(\d+))$")


class ExampleError(ValueError):
    """The example table is malformed (reported with the example's name)."""


@dataclass
class Example:
    name: str                      # "E1"
    title: str
    requirements: list[str]
    columns: list[str]
    rows: list[dict | None]        # one dict per listed edge: {"edge": n, col: text}; None = a '...' row


@dataclass
class ExampleResult:
    name: str
    title: str
    passed: bool
    errors: list[str] = field(default_factory=list)
    checks: int = 0


def parse_examples(text: str) -> list[Example]:
    """All example tables of a spec file."""
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        m = _HEADING.match(lines[i].strip())
        if not m:
            i += 1
            continue
        name, title, reqs = m.group(1), m.group(2).strip(), m.group(3) or ""
        i += 1
        while i < len(lines) and not lines[i].strip().startswith("|"):
            if lines[i].startswith("#"):
                raise ExampleError(f"{name}: no table found")
            i += 1
        table = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            table.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
            i += 1
        if len(table) < 3:
            raise ExampleError(f"{name}: a table needs a header, a separator and rows")
        header = table[0]
        if header[0] != "edge" or header[1] != "rst_n":
            raise ExampleError(f"{name}: the first columns must be 'edge' and 'rst_n'")
        rows = []
        for r in table[2:]:
            if r[0] == "...":
                rows.append(None)
                continue
            if len(r) != len(header):
                raise ExampleError(f"{name}: row {r} has {len(r)} cells, the header has {len(header)}")
            if not r[0].isdigit():
                raise ExampleError(f"{name}: edge must be an integer, got {r[0]!r}")
            rows.append(dict(zip(header, r), edge=int(r[0])))
        out.append(Example(name, title, [x.strip() for x in reqs.split(",") if x.strip()], header, rows))
    return out


def _literal(text: str, width: int, where: str) -> str:
    """A Verilog literal of exactly ``width`` bits for a table cell."""
    m = _LITERAL.match(text)
    if not m:
        raise ExampleError(f"{where}: cannot read the value {text!r} (use a decimal number or 4'b0101 / 8'hA5)")
    if m.group(4) is not None:
        v = int(m.group(4))
        if v >= 1 << width:
            raise ExampleError(f"{where}: {v} does not fit in {width} bits")
        return f"{width}'d{v}"
    w = int(m.group(1))
    if w != width:
        raise ExampleError(f"{where}: {text} has {w} bits, the port has {width}")
    return f"{w}'{m.group(2).lower()}{m.group(3)}"


def build_testbench(design: Design, ex: Example) -> tuple[str, int]:
    """Icarus testbench for one example; returns (text, number of checks)."""
    ports, params = elaborate_ports(design)
    for c in ex.columns:
        if c != "edge" and c not in ports:
            raise ExampleError(f"{ex.name}: column {c!r} is not a port of {design.top}")
    ins = [p for p in ports.values() if p.direction == "in" and p.name != design.clock]
    outs = [p for p in ports.values() if p.direction != "in"]
    missing = [p.name for p in ins + outs if p.name not in ex.columns]
    if missing:
        raise ExampleError(f"{ex.name}: the table must have a column for every port; missing {missing}")
    listed = [r for r in ex.rows if r is not None]
    edges = [r["edge"] for r in listed]
    if not listed or edges[0] != 0 or edges != sorted(set(edges)):
        raise ExampleError(f"{ex.name}: edges must start at 0 and increase")
    if len(listed) < 2 or listed[0]["rst_n"] != "0" or listed[1]["rst_n"] != "0" or listed[1]["edge"] != 1:
        raise ExampleError(f"{ex.name}: an example starts with at least 2 edges of reset (edges 0 and 1, rst_n = 0)")
    # rows between a '...' row are held: expand to one input vector per edge
    cur: dict[str, str] = {}
    per_edge: dict[int, dict[str, str]] = {}
    last = edges[-1]
    by_edge = {r["edge"]: r for r in listed}
    for e in range(last + 1):
        if e in by_edge:
            cur = {p.name: _literal(by_edge[e][p.name], p.width, f"{ex.name} edge {e} {p.name}") for p in ins}
        per_edge[e] = dict(cur)
    L = ["`timescale 1ns/1ns", "module spec_example_tb;", "  reg clk = 0;"]
    for p in ins:
        L.append(f"  reg [{p.width - 1}:0] {p.name} = 0;" if p.name != "rst_n" else "  reg rst_n = 1;")
    for p in outs:
        L.append(f"  wire [{p.width - 1}:0] {p.name};")
    pm = ", ".join(f".{k}({v})" for k, v in params.items())
    conns = ", ".join(f".{p}({p})" for p in ports)
    L.append(f"  {design.top} #({pm}) dut ({conns});")
    L.append("  always #5 clk = ~clk;")
    L.append("  integer e = 0, errors = 0;")
    # inputs: edge 0 at 1 ns (a real 1 -> 0 reset edge before the first clock edge at 5 ns), then at each falling edge
    L.append("  initial begin")
    for e in range(last + 1):
        vec = " ".join(f"{p.name} = {per_edge[e][p.name]};" for p in ins)
        L.append(f"    {'#1' if e == 0 else '@(negedge clk)'} begin {vec} end")
    L.append("  end")
    # checks: at every rising edge, before the design's non-blocking updates take effect
    L.append("  always @(posedge clk) begin")
    n_checks = 0
    for r in listed:
        stmts = []
        for p in outs:
            cell = r[p.name]
            if cell == "-":
                continue
            lit = _literal(cell, p.width, f"{ex.name} edge {r['edge']} {p.name}")
            stmts.append(f"if ({p.name} !== {lit}) begin errors = errors + 1; "
                         f"$display(\"EX_FAIL edge {r['edge']}: {p.name} expected {cell} got %0b\", {p.name}); end")
            n_checks += 1
        if stmts:
            L.append(f"    if (e == {r['edge']}) begin " + " ".join(stmts) + " end")
    L.append("    e = e + 1;")
    L.append(f"    if (e == {last + 1}) begin $display(\"EX_DONE errors=%0d\", errors); $finish; end")
    L.append("  end")
    L.append("endmodule")
    return "\n".join(L) + "\n", n_checks


def run_example(design: Design, ex: Example, work: Path) -> ExampleResult:
    work.mkdir(parents=True, exist_ok=True)
    try:
        tb, n = build_testbench(design, ex)
    except ExampleError as exc:
        return ExampleResult(ex.name, ex.title, False, [f"malformed: {exc}"])
    tb_path = work / f"{ex.name}_tb.sv"
    tb_path.write_text(tb, encoding="utf-8")
    exe = work / f"{ex.name}.vvp"
    if not (shutil.which("iverilog") and shutil.which("vvp")):
        return ExampleResult(ex.name, ex.title, False, ["iverilog/vvp not found on PATH"])
    c = subprocess.run(["iverilog", "-g2012", "-o", str(exe), str(tb_path), *map(str, design.rtl)],
                       capture_output=True, text=True)
    if c.returncode != 0:
        return ExampleResult(ex.name, ex.title, False, ["compile error: " + c.stderr.strip()[:300]])
    out = subprocess.run(["vvp", "-n", str(exe)], capture_output=True, text=True, timeout=60).stdout
    errors = [l for l in out.splitlines() if l.startswith("EX_FAIL")]
    done = re.search(r"EX_DONE errors=(\d+)", out)
    if not done:
        errors.append("the testbench did not finish")
    return ExampleResult(ex.name, ex.title, not errors, errors, n)


def run_spec_examples(design: Design, spec_file: str = "spec_v2.md", work: Path | None = None) -> list[ExampleResult]:
    """Run every example in ``design.root / spec_file`` against the design's RTL."""
    import tempfile
    text = (design.root / spec_file).read_text(encoding="utf-8")
    exs = parse_examples(text)
    if not exs:
        return []
    base = work or Path(tempfile.mkdtemp(prefix="vl_spec_examples_"))
    return [run_example(design, ex, base / design.name) for ex in exs]
