"""Sweep: everything the gate accepts must compile.

The corpus under tests/data/gate_corpus/ holds every distinct property the gate
accepted in runs/ up to 2026-11-14 (gated.props and feedback replies, all models).
Each one either is rejected by the current gate (with a message the model can act
on), or compiles to a monitor that Yosys reads with ``read -formal``.  A property
that passes the gate but fails in Yosys is our bug: it used to surface as a
"formal-tool error" and the property was silently set aside.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

from veriloop.design import elaborate_ports, load_design
from veriloop.sva_subset import PortInfo, SvaSubsetError, compile_monitor, parse_property, split_items, validate

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "tests" / "data" / "gate_corpus"


def _yosys_reads(props, ports, params, work: Path) -> bool:
    work.mkdir(parents=True, exist_ok=True)
    (work / "mon.sv").write_text(compile_monitor(props, ports, params), encoding="utf-8")
    r = subprocess.run(["yosys", "-q", "-p", "read -formal mon.sv"], cwd=work, capture_output=True, text=True)
    return r.returncode == 0


def _uncompilable(props, ports, params, work: Path) -> list:
    """Properties whose monitor Yosys cannot read (bisects a failing batch)."""
    if not props or _yosys_reads(props, ports, params, work):
        return []
    if len(props) == 1:
        return props
    mid = len(props) // 2
    return (_uncompilable(props[:mid], ports, params, work / "l")
            + _uncompilable(props[mid:], ports, params, work / "r"))


def gate_corpus(dn: str):
    """(accepted Property list, rejected (text, message) list) for one design's corpus."""
    ports, params = elaborate_ports(load_design(ROOT / "designs" / dn))
    accepted, rejected = [], []
    for k, it in enumerate(split_items((CORPUS / f"{dn}.props").read_text(encoding="utf-8"))):
        try:
            p = parse_property(it)
            validate(p, ports, params)
        except SvaSubsetError as exc:
            rejected.append((it, str(exc)))
            continue
        p.name = f"c{k}_{p.name}"          # labels repeat across samples; make them unique
        accepted.append(p)
    return accepted, rejected, ports, params


ARB = {n: PortInfo(n, "in", w) for n, w in [("clk", 1), ("rst_n", 1), ("req", 4), ("grant", 4)]}


def _gate_msg(text):
    try:
        validate(parse_property(text), ARB, {})
    except SvaSubsetError as exc:
        return str(exc)
    return None


@pytest.mark.parametrize("body", [
    "req[0] |-> ##1 grant[0] || ##2 grant[0]",               # Gemma rr_arbiter s0/s1 R6
    "req[0] |=> (grant[0] || ##1 grant[0])",                 # parenthesised: unwrapped, same mistake
    "(req[0] && ##1 req[0]) |=> grant[0]",
    "(req[0] && !$past(req[0])) |-> (grant[0] | ##1 grant[0])",
    "req[0] |=> grant[0] or grant[1]",
])
def test_gate_rejects_sequences_mixed_into_boolean_operators_and_teaches_the_idiom(body):
    msg = _gate_msg(f"a: assert property (@(posedge clk) disable iff (!rst_n) {body});")
    assert msg and "##[m:n]" in msg and "$past(g,2)" in msg, msg


def test_gate_accepts_logical_implication_in_parentheses_only():
    assert _gate_msg("a: assert property (@(posedge clk) disable iff (!rst_n) (grant[0] -> $past(req[0])));") is None
    assert _gate_msg("a: assert property (@(posedge clk) disable iff (!rst_n) (req[0] <-> grant[0]));") is None
    msg = _gate_msg("a: assert property (@(posedge clk) disable iff (!rst_n) grant[0] -> req[0]);")
    assert msg and "inside parentheses" in msg


@pytest.mark.parametrize("body", ["grant[0] grant[1]", "(grant[0] ||)", "req[0] ? grant[0]", "!"])
def test_gate_rejects_incomplete_expressions(body):
    assert _gate_msg(f"a: assert property (@(posedge clk) disable iff (!rst_n) {body});")


@pytest.mark.skipif(not shutil.which("yosys"), reason="needs Yosys")
@pytest.mark.parametrize("dn", ["fifo", "rr_arbiter", "uart_tx"])
def test_everything_the_gate_accepts_compiles(dn, tmp_path):
    accepted, _rejected, ports, params = gate_corpus(dn)
    assert accepted, "corpus should not be empty"
    bad = _uncompilable(accepted, ports, params, tmp_path / dn)
    assert not bad, "accepted by the gate but Yosys cannot read the monitor:\n" + "\n".join(p.source for p in bad)


# ---- found 2026-11-17 (Nemotron uart_tx): `$past(tx_data, 5)[0]` was accepted but neither Yosys nor Vivado XSim reads it.
# Decided by the tool: XSim rejects a select after a call (and after a parenthesised expression), accepts $past(x[0], 5).
@pytest.mark.parametrize("body,fix", [("req[0] |-> ##5 $past(req, 5)[0] == 1'b1", "$past(req[0], 5)"),
                                      ("req[0] |=> $past(req)[3]", "$past(req[3])"),
                                      ("req[0] |=> $past(req, 2)[3:2] == 2'd0", "$past(req[3:2], 2)"),
                                      ("req[0] |=> $stable(grant)[0]", "$stable(grant[0])")])
def test_gate_rejects_a_bit_select_after_a_sampled_function(body, fix):
    """The message is built from the offending text, so it never names another design's signal."""
    msg = _gate_msg(f"a: assert property (@(posedge clk) disable iff (!rst_n) {body});")
    assert msg == f"a bit-select after a sampled function is not allowed; put the select inside the call; write {fix}", msg
    assert "tx_data" not in msg


def test_gate_rejects_a_bit_select_after_a_parenthesised_expression_and_accepts_the_select_inside():
    msg = _gate_msg("a: assert property (@(posedge clk) disable iff (!rst_n) req[0] |=> (grant)[0]);")
    assert msg and "only follow a port or parameter name" in msg
    for ok in ("req[0] |-> ##5 $past(req[1], 5) == 1'b1", "req[0] |=> $past(req[3:2], 2) == 2'd0", "req[0] |=> grant[0] == $past(req[0])"):
        assert _gate_msg(f"a: assert property (@(posedge clk) disable iff (!rst_n) {ok});") is None, ok


@pytest.mark.skipif(not shutil.which("yosys"), reason="needs Yosys")
def test_the_accepted_select_inside_the_call_compiles(tmp_path):
    p = parse_property("a: assert property (@(posedge clk) disable iff (!rst_n) req[0] |-> ##5 $past(req[1], 5) == 1'b1);")
    validate(p, ARB, {})
    assert _yosys_reads([p], ARB, {}, tmp_path)
