"""Judge properties against the SPEC's worked examples, with NO reference RTL (V3_SPEC D1-D2).

The tables in a spec (``spec_v2.md``, section ``## Examples``) are traces that a correct design produces.  A property
that FAILS on such a trace contradicts the specification itself, so it can be called wrong without looking at the
reference design at all.  That is what route D uses to give the model feedback without the leak that route B has.

How: every port of the design (inputs AND outputs) is driven from the table by a small Verilog "trace player", edge by
edge (values change at the falling edge before each rising edge, exactly as in ``spec_examples``).  The compiled
property monitor (``compile_monitor``, the simulation branch) watches those ports, and Icarus runs it.  No design file is
compiled or read: only the monitor and the player.

Unknown values: a cell ``-`` and every edge hidden inside a ``...`` row is "not specified".  The compiled monitor
follows SVA's four-state rule (a boolean that is ``x`` is false, so an ``x`` consequent FAILS), so its own failure report
cannot tell "false" from "unknown".  Therefore the value of every term of every property is recorded per edge in a run
where the unspecified cells are ``x`` (Verilog's four-state operators then give 0 or 1 only when the answer does not depend
on the unknown bits: ``x && 0`` is 0, ``x == 1`` is ``x``), and the same is recorded for several fills (all zeros, all ones,
``RANDOM_FILLS`` random).  An attempt FAILS for sure when every antecedent term is 1 and, in each alternative of the
consequent, some term is 0, with that value in the ``x`` run and under every fill.  (The fills guard the one case the
``x`` run does not cover: a helper register whose capture condition is ``x`` is not updated in four-state simulation.)  A
failure that the monitor reports but that is not sure is skipped and listed in ``skipped``.

Uses nothing but the spec file and the model's own properties: no golden result, no counterexample, no mutant, no RTL.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .design import Design, elaborate_ports
from .spec_examples import Example, ExampleError, _literal, parse_examples
from .sva_subset import READ_GRAMMAR, _vlog_id, compile_monitor, parse_items, used_helpers

_FAIL = re.compile(r"\[VL_SVA_FAIL\] (\w+) t=\s*(\d+)")
_TERM = re.compile(r"^\[T\] (\d+) (\d+) (\d+) ([01xz])$", re.M)
_FIRST_EDGE_NS, _PERIOD_NS = 5, 10          # rising edge e is at 5 + 10 e ns in the player below
RANDOM_FILLS = 4


@dataclass
class Trace:
    name: str                                   # "E1"
    title: str
    requirements: list[str]
    edges: int                                  # number of rising edges (0 .. edges-1)
    values: dict[str, list[str | None]]         # port -> one Verilog literal per edge, None = unknown (x)
    example: Example = field(repr=False, default=None)


@dataclass
class Violation:
    prop: str
    example: str
    edge: int


def example_traces(design: Design, spec_file: str = "spec_v2.md") -> list[Trace]:
    """One trace per example table of ``design.root / spec_file``.  Inputs are held between listed edges; an output is
    known only at the edges where its cell is listed and is not ``-``."""
    text = (design.root / spec_file).read_text(encoding="utf-8")
    ports, _ = elaborate_ports(design)
    pl = [p for p in ports.values() if p.name != design.clock]
    out = []
    for ex in parse_examples(text):
        for c in ex.columns:
            if c != "edge" and c not in ports:
                raise ExampleError(f"{ex.name}: column {c!r} is not a port of {design.top}")
        missing = [p.name for p in pl if p.name not in ex.columns]
        if missing:
            raise ExampleError(f"{ex.name}: the table must have a column for every port; missing {missing}")
        listed = [r for r in ex.rows if r is not None]
        edges = [r["edge"] for r in listed]
        if not listed or edges[0] != 0 or edges != sorted(set(edges)):
            raise ExampleError(f"{ex.name}: edges must start at 0 and increase")
        last = edges[-1]
        by_edge = {r["edge"]: r for r in listed}
        values: dict[str, list[str | None]] = {p.name: [] for p in pl}
        held: dict[str, str | None] = {}
        for e in range(last + 1):
            for p in pl:
                cell = by_edge[e][p.name] if e in by_edge else None
                lit = None if cell is None or cell == "-" else _literal(cell, p.width, f"{ex.name} edge {e} {p.name}")
                if p.direction == "in":                      # inputs are held; '-' on a listed input row is unknown
                    if e in by_edge:
                        held[p.name] = lit
                    values[p.name].append(held.get(p.name))
                else:                                        # outputs are known only where listed
                    values[p.name].append(lit)
        out.append(Trace(ex.name, ex.title, ex.requirements, last + 1, values, ex))
    return out


def player_text(design: Design, trace: Trace, ports, props=()) -> str:
    """Verilog top: drives every port from the trace and instantiates the monitor ``vl_props``."""
    L = ["`timescale 1ns/1ns", "module ex_top;", "  reg clk = 0;"]
    for p in ports.values():
        if p.name != design.clock:
            L.append(f"  reg [{p.width - 1}:0] {p.name} = 0;")
    conns = ", ".join(f".{p}({'clk' if p == design.clock else p})" for p in ports)
    L.append(f"  vl_props u_mon ({conns});")
    L.append("  always #5 clk = ~clk;")
    for pi, p in enumerate(props):                            # value of every term of every property, per edge
        for n in range(len(p.terms)):
            L.append(f"  always @(posedge clk) $display(\"[T] {pi} {n} %0d %b\", $time, u_mon.vl_{_vlog_id(p.name)}_t{n});")
    L.append("  integer fillmode;")
    L.append("  initial if (!$value$plusargs(\"FILL=%d\", fillmode)) fillmode = 0;")
    L.append("  function [63:0] unk; input dummy; begin")
    L.append("    case (fillmode) 0: unk = 64'd0; 1: unk = ~64'd0; 2: unk = {64{1'bx}}; default: unk = {$random, $random}; endcase")
    L.append("  end endfunction")
    L.append("  initial begin")
    for e in range(trace.edges):
        vec = " ".join(f"{n} = {v[e] if v[e] is not None else 'unk(0)'};" for n, v in trace.values.items())
        L.append(f"    {'#1' if e == 0 else '@(negedge clk)'} begin {vec} end")
    L.append("    @(posedge clk); #1 $finish;")
    L.append("  end")
    L.append("endmodule")
    return "\n".join(L) + "\n"


def check_on_examples(design: Design, props_text: str, traces: list[Trace] | None = None, *,
                      spec_file: str = "spec_v2.md", work: Path | None = None,
                      skipped: list[Violation] | None = None,
                      unchecked: list[str] | None = None) -> dict[str, list[Violation]]:
    """Run the properties of ``props_text`` (helper lines included) on every example trace.  Returns
    ``{property name: [Violation, ...]}`` for the assert properties that FAIL on specified values somewhere (properties
    that never fail are absent), in (example, edge) order.  Failures that depend on an unspecified value are appended to
    ``skipped`` when a list is passed; properties Icarus cannot compile go to ``unchecked``."""
    if not (shutil.which("iverilog") and shutil.which("vvp")):
        raise RuntimeError("iverilog/vvp not found on PATH")
    ports, params = elaborate_ports(design)
    helpers, props = parse_items(props_text, READ_GRAMMAR)
    props = [p for p in props if p.kind == "assert"]
    if not props:
        return {}
    traces = traces if traces is not None else example_traces(design, spec_file)
    base = Path(work) if work else Path(tempfile.mkdtemp(prefix="vl_example_oracle_"))
    base.mkdir(parents=True, exist_ok=True)

    def build(subset):
        return compile_monitor(subset, ports, params, helpers=used_helpers(subset, helpers))

    def icarus_ok(subset) -> bool:
        f = base / "probe.sv"
        f.write_text("`timescale 1ns/1ns\n" + build(subset), encoding="utf-8")
        return subprocess.run(["iverilog", "-g2012", "-o", str(base / "probe.vvp"), str(f)],
                              capture_output=True, text=True).returncode == 0

    if not icarus_ok(props):
        # Icarus cannot parse some forms the formal tools accept (a unary operator directly before a reduction, e.g.
        # `!|grant`).  Such a property cannot be played here: it is left out of the example check (it still faces the golden
        # check) and listed in ``unchecked``.  The monitor generator is not changed.
        playable = [p for p in props if icarus_ok([p])]
        if unchecked is not None:
            unchecked += [p.name for p in props if p not in playable]
        props = playable
        if not props:
            return {}
    monitor = build(props)
    (base / "vl_props.sv").write_text("`timescale 1ns/1ns\n" + monitor, encoding="utf-8")
    found: dict[str, list[Violation]] = {}
    for tr in traces:
        top = base / f"{tr.name}_top.sv"
        top.write_text(player_text(design, tr, ports, props), encoding="utf-8")
        exe = base / f"{tr.name}.vvp"
        c = subprocess.run(["iverilog", "-g2012", "-o", str(exe), "-s", "ex_top", str(top), str(base / "vl_props.sv")],
                           capture_output=True, text=True)
        if c.returncode != 0:
            raise RuntimeError(f"example player did not compile ({tr.name}): {c.stderr.strip()[:300]}")
        fails, terms = [], []
        for fill in range(3 + RANDOM_FILLS):          # 0 = zeros, 1 = ones, 2 = x, 3.. = random
            log = subprocess.run(["vvp", "-n", str(exe), f"+FILL={fill}"], capture_output=True, text=True,
                                 timeout=120).stdout
            if fill != 2:                                   # the monitor counts an x consequent as a failure
                fails.append({(n, (int(t) - _FIRST_EDGE_NS) // _PERIOD_NS) for n, t in _FAIL.findall(log)})
            terms.append({(int(pi), int(n), (int(t) - _FIRST_EDGE_NS) // _PERIOD_NS): v for pi, n, t, v in _TERM.findall(log)})
        byname = {p.name: (pi, p) for pi, p in enumerate(props)}

        def sure(pi, n, e, want):             # term n of property pi at edge e has value `want` under every fill
            return all(t.get((pi, n, e)) == want for t in terms)

        def certain(name, f):
            pi, p = byname[name]
            L = p.length
            idx = {id(t): i for i, t in enumerate(p.terms)}
            at = lambda t: f - L + t.offset
            if not p.implication:
                return any(sure(pi, idx[id(t)], at(t), "0") for t in p.antecedent)
            if not all(sure(pi, idx[id(t)], at(t), "1") for t in p.antecedent):
                return False
            branches = p.alternatives or [p.consequent]
            return all(any(sure(pi, idx[id(t)], at(t), "0") for t in br) for br in branches)
        cands = set.intersection(*fails)
        for name, edge in sorted(cands, key=lambda x: (x[1], x[0])):
            if certain(name, edge):
                found.setdefault(name, []).append(Violation(name, tr.name, edge))
            elif skipped is not None:
                skipped.append(Violation(name, tr.name, edge))
        if skipped is not None:
            for name, edge in sorted(set.union(*fails) - cands, key=lambda x: (x[1], x[0])):
                skipped.append(Violation(name, tr.name, edge))
    return found
