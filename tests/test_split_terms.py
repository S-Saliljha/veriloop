"""Term splitting (V3_SPEC S1-S4): a property with one wrong consequent term keeps its correct terms."""

import shutil
from pathlib import Path

import pytest

from tests.test_gate_corpus import gate_corpus
from veriloop.design import load_design
from veriloop.gen_sva import generate_sva
from veriloop.llm import ScriptedClient
from veriloop.sva_subset import compile_monitor, parse_property, property_text, split_consequent

ROOT = Path(__file__).resolve().parent.parent
needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)


def _shape(p):
    f = lambda ts: [(t.text, t.offset) for t in ts]
    return (p.kind, p.clock, p.implication is None, p.disable_text, f(p.antecedent), f(p.consequent))


@pytest.mark.parametrize("dn", ["fifo", "rr_arbiter", "uart_tx"])
def test_property_text_round_trips_and_parts_compile(dn):
    accepted, _rej, ports, params = gate_corpus(dn)
    multi = 0
    for p in accepted:
        if p.alternatives:
            continue
        q = parse_property(property_text(p), grammar=p.grammar)
        assert _shape(q) == _shape(p), property_text(p)
        parts = split_consequent(p)
        if len(parts) > 1:
            multi += 1
            for part in parts:
                assert part.name.startswith(p.name + "__t")
                assert compile_monitor([part], ports, params)
                assert _shape(parse_property(part.source)) == _shape(part)  # the printed part means the same thing
            assert [t.offset for part in parts for t in part.consequent] == [t.offset for t in p.consequent]
    assert multi > 0 or dn == "fifo"


def test_split_only_where_defined():
    ok = "a: assert property (@(posedge clk) disable iff (!rst_n) req[0] |-> ##1 grant[0] ##1 !busy);"
    one = "b: assert property (@(posedge clk) disable iff (!rst_n) req[0] |-> ##1 grant[0]);"
    cov = "c: cover property (@(posedge clk) disable iff (!rst_n) req[0] ##1 grant[0]);"
    rng = "d: assert property (@(posedge clk) disable iff (!rst_n) req[0] |-> ##1 grant[0] ##[1:2] grant[1]);"
    assert len(split_consequent(parse_property(ok))) == 2
    assert len(split_consequent(parse_property(one))) == 1
    assert len(split_consequent(parse_property(cov))) == 1
    assert len(split_consequent(parse_property(rng, grammar="v5"))) == 1


WRONG_LAST = """```sva
a_bit0: assert property (@(posedge clk) disable iff (!rst_n)
    tx_start && !busy |-> ##5 tx == $past(tx_data[0], 5) ##3 tx == $past(tx_data[1], 8));
```"""


@needs_tools
def test_a_property_with_one_wrong_term_keeps_its_correct_term(tmp_path):
    r = generate_sva(
        load_design(ROOT / "designs" / "uart_tx"),
        ScriptedClient([WRONG_LAST]),
        run_dir=tmp_path / "g",
        split_terms=True,
    )
    assert r.golden_failed == ["a_bit0"] and r.kept_asserts == []
    assert r.split["tried"] == 2 and r.split["kept_n"] == 1
    assert r.split["split_from"] == {"a_bit0": ["a_bit0__t0"]}
    assert r.split["kept_names"] == ["a_bit0__t0"]
    assert "a_bit0__t0" in Path(r.split["props_file"]).read_text(encoding="utf-8")
