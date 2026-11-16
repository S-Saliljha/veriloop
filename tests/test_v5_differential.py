"""Differential test for grammar v5: ranged delays (step B) and helper registers (step C).

Same idea as test_monitor_differential: the compiled monitor (Icarus) must fail at exactly the cycles the Python
reference semantics (refsem) says it should.  Ranges: ``##[M:N]`` in the consequent is "any one of the delays holds".
Helpers: ``helper NAME [3:0] = EXPR when COND;`` is a register that, at edge e, holds the value captured at the
most recent EARLIER edge where COND was true (initially 0, ignores reset).
"""
import itertools
import random
import shutil

import pytest

from test_monitor_differential import LEAVES, PORTS, _random_trace, _simulate
from veriloop.refsem import RefProperty, RefTerm, failing_edges, with_helpers
from veriloop.sva_subset import compile_monitor, parse_items

# helper EXPR / COND candidates: (SV text, python function of one trace row)
H_EXPRS = [
    ("x", lambda r: r["x"]),
    ("y", lambda r: r["y"]),
    ("x ^ y", lambda r: r["x"] ^ r["y"]),
    ("{a, b, a, b}", lambda r: (r["a"] << 3) | (r["b"] << 2) | (r["a"] << 1) | r["b"]),
]
H_CONDS = [
    ("a", lambda r: r["a"] == 1),
    ("a && !b", lambda r: r["a"] == 1 and r["b"] == 0),
    ("1'b1", lambda r: True),
]


def _helper_leaves(names):
    h1, h2 = names
    return [
        (f"{h1} == x", lambda t, e: t[e][h1] == t[e]["x"], 0),
        (f"$past({h2}) != y", lambda t, e: t[e - 1][h2] != t[e]["y"], 1),
        (f"{h1}[1]", lambda t, e: (t[e][h1] >> 1) & 1 == 1, 0),
        (f"{h2} > y", lambda t, e: t[e][h2] > t[e]["y"], 0),
    ]


def _seq(rng, start, allow_lead, leaves, allow_range):
    """Like the v4 generator, plus (with allow_range) ranged delays: returns SV text and a list of BRANCHES."""
    sv, branches, n = [], [([], start)], rng.randint(1, 3)
    if allow_lead and rng.random() < 0.3:
        d = rng.randint(1, 3)
        sv.append(f"##{d}")
        branches = [(t, o + d) for t, o in branches]
    for k in range(n):
        if k:
            if allow_range and rng.random() < 0.3:
                m = rng.randint(0, 2)
                nn = m + rng.randint(1, 3)
                sv.append(f"##[{m}:{nn}]")
                branches = [(t, o + d) for t, o in branches for d in range(m, nn + 1)]
            else:
                d = rng.randint(1, 3)
                sv.append(f"##{d}")
                branches = [(t, o + d) for t, o in branches]
        text, fn, lb = rng.choice(leaves)
        sv.append(f"({text})")
        branches = [(t + [RefTerm(fn, o, lb)], o) for t, o in branches]
    return " ".join(sv), [t for t, _ in branches]


def _property(rng, name, leaves, allow_range):
    ant_sv, ant_b = _seq(rng, 0, False, leaves, False)
    ant = ant_b[0]
    kind = rng.choice(["|->", "|=>"])
    last = max(t.offset for t in ant)
    cons_sv, cons_b = _seq(rng, last + (1 if kind == "|=>" else 0), True, leaves, allow_range)
    sv = f"{name}: assert property (@(posedge clk) disable iff (!rst_n) {ant_sv} {kind} {cons_sv});"
    if len(cons_b) == 1:
        return sv, RefProperty(ant, cons_b[0], True, lambda s: s["rst_n"] == 0), len(cons_b)
    return sv, RefProperty(ant, [], True, lambda s: s["rst_n"] == 0, alternatives=cons_b), len(cons_b)


def _run(seed, tmp_path, with_ranges, with_helper_regs):
    rng = random.Random(seed)
    leaves = list(LEAVES)
    helper_lines, helper_defs = [], []
    if with_helper_regs:
        names = ["h1", "h2"]
        for nm in names:
            et, ef = rng.choice(H_EXPRS)
            ct, cf = rng.choice(H_CONDS)
            helper_lines.append(f"helper {nm} [3:0] = {et} when {ct};")
            helper_defs.append((nm, ef, cf, 4))
        leaves += _helper_leaves(names) * 3          # make helper leaves common
    items, refs, ranged = [], {}, 0
    for k in range(30):
        name = f"p{k}"
        sv, ref, nb = _property(rng, name, leaves, with_ranges)
        items.append(sv)
        refs[name] = ref
        ranged += nb > 1
    text = "\n".join(helper_lines + items)
    helpers, props = parse_items(text, "v5")
    monitor = compile_monitor(props, PORTS, {}, helpers=helpers)
    trace = _random_trace(rng, 400)
    got = _simulate(monitor, trace, tmp_path)
    rtrace = with_helpers(trace, helper_defs)
    total = 0
    for name, ref in refs.items():
        expected = failing_edges(ref, rtrace)
        total += len(expected)
        assert got.get(name, []) == expected, f"{name}: {items[int(name[1:])]}\n{text}"
    assert total > 20
    return ranged


@pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus Verilog")
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_ranges_match_reference_semantics(seed, tmp_path):
    ranged = _run(seed, tmp_path, with_ranges=True, with_helper_regs=False)
    assert ranged >= 3, "the generator should produce several ranged properties"


@pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus Verilog")
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_helpers_match_reference_semantics(seed, tmp_path):
    _run(seed, tmp_path, with_ranges=False, with_helper_regs=True)


@pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus Verilog")
@pytest.mark.parametrize("seed", [11, 12, 13])
def test_ranges_and_helpers_together(seed, tmp_path):
    _run(seed, tmp_path, with_ranges=True, with_helper_regs=True)
