"""Differential test: compiled monitor (in Icarus) vs. the Python reference semantics.

Random properties are built twice from the same random choices: once as SVA
subset text (compiled to a monitor and simulated) and once as a RefProperty
(evaluated in Python).  Both see the same random trace.  The failing clock
edges must match exactly, property by property.
"""

import random
import re
import shutil
import subprocess

import pytest

from veriloop.refsem import RefProperty, RefTerm, failing_edges
from veriloop.sva_subset import PortInfo, compile_monitor, parse_file

PORTS = {
    n: PortInfo(n, d, w)
    for n, d, w in [
        ("clk", "in", 1),
        ("rst_n", "in", 1),
        ("a", "in", 1),
        ("b", "in", 1),
        ("x", "in", 4),
        ("y", "in", 4),
    ]
}


def _pop(v):
    return bin(v).count("1")


LEAVES = [
    ("a", lambda t, e: t[e]["a"] == 1, 0),
    ("!b", lambda t, e: t[e]["b"] == 0, 0),
    ("a && b", lambda t, e: t[e]["a"] == 1 and t[e]["b"] == 1, 0),
    ("a || !b", lambda t, e: t[e]["a"] == 1 or t[e]["b"] == 0, 0),
    ("x == 4'd3", lambda t, e: t[e]["x"] == 3, 0),
    ("y > x", lambda t, e: t[e]["y"] > t[e]["x"], 0),
    ("$rose(a)", lambda t, e: t[e]["a"] == 1 and t[e - 1]["a"] == 0, 1),
    ("$fell(b)", lambda t, e: t[e]["b"] == 0 and t[e - 1]["b"] == 1, 1),
    ("$stable(x)", lambda t, e: t[e]["x"] == t[e - 1]["x"], 1),
    ("$changed(y)", lambda t, e: t[e]["y"] != t[e - 1]["y"], 1),
    ("$past(x, 2) == y", lambda t, e: t[e - 2]["x"] == t[e]["y"], 2),
    ("$past(a) != b", lambda t, e: t[e - 1]["a"] != t[e]["b"], 1),
    ("$onehot(x)", lambda t, e: _pop(t[e]["x"]) == 1, 0),
    ("$onehot0(y)", lambda t, e: _pop(t[e]["y"]) <= 1, 0),
    ("$rose(x[1])", lambda t, e: (t[e]["x"] >> 1) & 1 == 1 and (t[e - 1]["x"] >> 1) & 1 == 0, 1),
    ("$past(y[2:1], 3) != x[2:1]", lambda t, e: ((t[e - 3]["y"] >> 1) & 3) != ((t[e]["x"] >> 1) & 3), 3),
    # logical implication / equivalence (compiled to !(a) || (b) and (!(a)) == (!(b)))
    ("(a -> b)", lambda t, e: t[e]["a"] == 0 or t[e]["b"] == 1, 0),
    ("(!b -> $past(a))", lambda t, e: t[e]["b"] == 1 or t[e - 1]["a"] == 1, 1),
    ("(x == 4'd3 <-> $rose(a))", lambda t, e: (t[e]["x"] == 3) == (t[e]["a"] == 1 and t[e - 1]["a"] == 0), 1),
    ("(y <-> x)", lambda t, e: (t[e]["y"] != 0) == (t[e]["x"] != 0), 0),
    ("(a -> b -> x[0])", lambda t, e: t[e]["a"] == 0 or t[e]["b"] == 0 or t[e]["x"] & 1 == 1, 0),
]


def _random_seq(rng, start, allow_lead):
    sv, terms, off = [], [], start
    n = rng.randint(1, 3)
    if allow_lead and rng.random() < 0.3:
        d = rng.randint(1, 3)
        sv.append(f"##{d}")
        off += d
    for k in range(n):
        if k:
            d = rng.randint(1, 3)
            sv.append(f"##{d}")
            off += d
        text, fn, lb = rng.choice(LEAVES)
        sv.append(f"({text})")
        terms.append(RefTerm(fn, off, lb))
    return " ".join(sv), terms


def _random_property(rng, name):
    ant_sv, ant = _random_seq(rng, 0, allow_lead=False)
    kind = rng.choice(["|->", "|=>", None])
    if kind is None:
        # the subset only allows a single boolean without an implication
        text, fn, lb = rng.choice(LEAVES)
        sv = f"{name}: assert property (@(posedge clk) disable iff (!rst_n) ({text}));"
        return sv, RefProperty([RefTerm(fn, 0, lb)], [], False, lambda s: s["rst_n"] == 0)
    last = max(t.offset for t in ant)
    cons_sv, cons = _random_seq(rng, last + (1 if kind == "|=>" else 0), allow_lead=True)
    sv = f"{name}: assert property (@(posedge clk) disable iff (!rst_n) {ant_sv} {kind} {cons_sv});"
    return sv, RefProperty(ant, cons, True, lambda s: s["rst_n"] == 0)


def _random_trace(rng, n):
    tr = []
    for i in range(n):
        tr.append(
            {
                "rst_n": 0 if i < 2 or rng.random() < 0.03 else 1,
                "a": int(rng.random() < 0.6),
                "b": int(rng.random() < 0.5),
                "x": rng.choice([3, 3, 1, 2, 4, 8, 0, rng.randrange(16)]),
                "y": rng.choice([3, 0, 1, 2, rng.randrange(16)]),
            }
        )
    return tr


def _simulate(monitor, trace, tmp_path, tag="VL_SVA_FAIL"):
    lines = [
        "`timescale 1ns/1ns",
        "module diff_tb;",
        "  reg clk = 0; reg rst_n, a, b; reg [3:0] x, y;",
        "  vl_props u (.clk(clk), .rst_n(rst_n), .a(a), .b(b), .x(x), .y(y));",
        "  initial begin",
    ]
    for s in trace:
        lines.append(f"    rst_n={s['rst_n']}; a={s['a']}; b={s['b']}; x={s['x']}; y={s['y']}; #5 clk=1; #5 clk=0;")
    lines += ["    $finish;", "  end", "endmodule"]
    (tmp_path / "diff_tb.sv").write_text("\n".join(lines))
    (tmp_path / "mon.sv").write_text(monitor)
    exe = tmp_path / "d.vvp"
    subprocess.run(
        ["iverilog", "-g2012", "-o", str(exe), str(tmp_path / "diff_tb.sv"), str(tmp_path / "mon.sv")],
        check=True,
        capture_output=True,
        text=True,
    )
    out = subprocess.run(["vvp", "-n", str(exe)], check=True, capture_output=True, text=True).stdout
    got: dict[str, list[int]] = {}
    for m in re.finditer(rf"\[{tag}\] (\w+) t=(\d+)", out):
        got.setdefault(m.group(1), []).append((int(m.group(2)) - 5) // 10)
    return got


@pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus Verilog")
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_monitor_matches_reference_semantics(seed, tmp_path):
    rng = random.Random(seed)
    sv_items, refs = [], {}
    for k in range(30):
        name = f"p{k}"
        sv, ref = _random_property(rng, name)
        sv_items.append(sv)
        refs[name] = ref
    props = parse_file("\n".join(sv_items))
    monitor = compile_monitor(props, PORTS, {})
    trace = _random_trace(rng, 400)
    got = _simulate(monitor, trace, tmp_path)
    total_expected = 0
    for name, ref in refs.items():
        expected = failing_edges(ref, trace)
        total_expected += len(expected)
        assert got.get(name, []) == expected, f"{name}: {sv_items[int(name[1:])]}"
    assert total_expected > 20, "the random trace should make plenty of properties fail"


@pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus Verilog")
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_assume_monitor_matches_reference_semantics(seed, tmp_path):
    """P1: an `assume` is checked in simulation exactly like an assert (same failing edges), but reported as VL_ASSUME_FAIL, so a
    testbench that drives illegal traffic is caught on the same edges where the property would fail."""
    rng = random.Random(100 + seed)
    sv_items, refs = [], {}
    for k in range(30):
        name = f"env_p{k}"
        sv, ref = _random_property(rng, name)
        sv_items.append(sv.replace(": assert property", ": assume property", 1))
        refs[name] = ref
    props = parse_file("\n".join(sv_items))
    assert all(p.kind == "assume" for p in props)
    monitor = compile_monitor(props, PORTS, {})
    trace = _random_trace(rng, 400)
    assert _simulate(monitor, trace, tmp_path, "VL_SVA_FAIL") == {}  # assumes never print as asserts
    got = _simulate(monitor, trace, tmp_path, "VL_ASSUME_FAIL")
    total = 0
    for name, ref in refs.items():
        expected = failing_edges(ref, trace)
        total += len(expected)
        assert got.get(name, []) == expected, f"{name}: {sv_items[int(name[5:])]}"
    assert total > 20


X_PROPS = """
p_stable:  assert property (@(posedge clk) disable iff (!rst_n) 1'b1 |=> $stable(d));
p_rose:    assert property (@(posedge clk) disable iff (!rst_n) $rose(b) |-> 1'b0);
p_x_cons:  assert property (@(posedge clk) disable iff (!rst_n) 1'b1 |-> d == 8'd5);
p_x_ant:   assert property (@(posedge clk) disable iff (!rst_n) d == 8'd5 |-> 1'b0);
p_fell:    assert property (@(posedge clk) disable iff (!rst_n) $fell(b) |-> 1'b0);
p_changed: assert property (@(posedge clk) disable iff (!rst_n) 1'b1 |=> !$changed(d));
"""
# Failures reported by Vivado XSim 2026.1 running the same properties as native SVA on the
# same stimulus (2026-11-14): d and b are X until 60 ns, then d = 5 and b = 1.
X_EXPECTED = {
    "p_x_cons": [25, 35, 45, 55],  # X in a consequent fails (SVA: X/Z boolean is false)
    "p_x_ant": [65, 75, 85, 95],  # X in an antecedent does NOT trigger the check
    "p_stable": [65],  # X -> 5 is a change (case equality)
    "p_changed": [65],
    "p_rose": [65],  # X -> 1 is a rise
}  # p_fell: X -> 1 is not a fall, so never


@pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus Verilog")
def test_monitor_handles_x_like_native_sva(tmp_path):
    """The compiled monitor must treat X as SVA does in simulation (found by xsim-check, fifo ROR_002_L27)."""
    ports = {n: PortInfo(n, "in", w) for n, w in [("clk", 1), ("rst_n", 1), ("d", 8), ("b", 1)]}
    (tmp_path / "mon.sv").write_text(compile_monitor(parse_file(X_PROPS), ports, {}))
    (tmp_path / "tb.sv").write_text("""`timescale 1ns/1ns
module tb;
  reg clk = 0, rst_n = 0; reg [7:0] d; reg b;
  always #5 clk = ~clk;
  vl_props u (.clk(clk), .rst_n(rst_n), .d(d), .b(b));
  initial begin
    repeat (2) @(negedge clk); rst_n = 1;
    repeat (4) @(negedge clk); d = 8'd5; b = 1'b1;
    repeat (4) @(negedge clk); $finish;
  end
endmodule
""")
    exe = tmp_path / "x.vvp"
    subprocess.run(
        ["iverilog", "-g2012", "-o", str(exe), str(tmp_path / "tb.sv"), str(tmp_path / "mon.sv")],
        check=True,
        capture_output=True,
        text=True,
    )
    out = subprocess.run(["vvp", "-n", str(exe)], check=True, capture_output=True, text=True).stdout
    got: dict[str, list[int]] = {}
    for m in re.finditer(r"\[VL_SVA_FAIL\] (\w+) t=(\d+)", out):
        got.setdefault(m.group(1), []).append(int(m.group(2)))
    assert got == X_EXPECTED
