"""Grammar v5 (V2_SPEC B: ranged delays in a consequent; C: helper registers): parser, gate messages, regression.

The regression guarantee: everything grammar v4 accepts, v5 accepts and compiles to the SAME monitor text.
"""

from pathlib import Path

import pytest
from test_gate_corpus import CORPUS

from veriloop.design import elaborate_ports, load_design
from veriloop.gen_sva import _gate, _write_props
from veriloop.sva_subset import (
    PortInfo,
    SvaSubsetError,
    compile_monitor,
    helper_ports,
    parse_helper,
    parse_items,
    parse_property,
    split_items,
    used_helpers,
    validate,
)

ROOT = Path(__file__).resolve().parent.parent
ARB = {n: PortInfo(n, "in", w) for n, w in [("clk", 1), ("rst_n", 1), ("req", 4), ("grant", 4)]}
PRE = "@(posedge clk) disable iff (!rst_n)"


def prop(body, grammar="v5", name="a"):
    return parse_property(f"{name}: assert property ({PRE} {body});", grammar=grammar)


def err(body, grammar="v5", ports=ARB):
    try:
        validate(prop(body, grammar), ports, {})
    except SvaSubsetError as exc:
        return str(exc)
    return None


# ---------------------------------------------------------------- regression: v4 corpus unchanged under v5
@pytest.mark.parametrize("dn", ["fifo", "rr_arbiter", "uart_tx"])
def test_v5_accepts_and_compiles_identically_everything_v4_accepts(dn):
    ports, params = elaborate_ports(load_design(ROOT / "designs" / dn))
    n_acc = n_rej = 0
    for k, it in enumerate(split_items((CORPUS / f"{dn}.props").read_text(encoding="utf-8"))):
        try:
            p4 = parse_property(it)
            validate(p4, ports, params)
        except SvaSubsetError:
            n_rej += 1
            continue
        p5 = parse_property(it, grammar="v5")
        validate(p5, ports, params)
        assert p5.alternatives == []
        p4.name = p5.name = f"c{k}"
        assert compile_monitor([p4], ports, params) == compile_monitor([p5], ports, params), it
        n_acc += 1
    assert n_acc > 20
    print(f"{dn}: {n_acc} accepted by v4 and v5 (identical monitors), {n_rej} rejected by v4")


# ---------------------------------------------------------------- B: ranges
def test_range_in_consequent_gives_one_branch_per_delay():
    p = prop("req[0] |-> ##[1:3] grant[0]")
    assert [[t.offset for t in b] for b in p.alternatives] == [[1], [2], [3]]  # consequent terms only
    assert p.consequent == [] and p.length == 3
    validate(p, ARB, {})


def test_two_ranges_multiply():
    p = prop("req[0] |-> ##[0:1] grant[0] ##[1:3] grant[1]")
    assert len(p.alternatives) == 6


def test_leading_range_in_consequent_after_overlapped_and_nonoverlapped():
    assert len(prop("req[0] |-> ##[0:2] grant[0]").alternatives) == 3
    assert [b[-1].offset for b in prop("req[0] |=> ##[0:1] grant[0]").alternatives] == [1, 2]


def test_v4_still_rejects_ranges_with_the_old_message():
    msg = err("req[0] |-> ##[1:3] grant[0]", "v4")
    assert msg.startswith("ranged delays like ##[a:b] are not in the subset; use a fixed ##N.")


def test_range_in_antecedent_is_rejected_with_exact_message():
    assert (
        err("req[0] ##[1:2] req[1] |-> grant[0]")
        == "ranged delays ##[m:n] are allowed only after |-> or |=> (in the consequent)"
    )


def test_range_in_cover_is_rejected_with_exact_message():
    with pytest.raises(SvaSubsetError) as e:
        parse_property(f"c: cover property ({PRE} req[0] ##[1:2] grant[0]);", grammar="v5")
    assert str(e.value) == "ranged delays ##[m:n] are allowed only after |-> or |=> (in the consequent)"


def test_range_in_plain_assertion_is_rejected():
    assert "only after |-> or |=>" in err("req[0] ##[1:2] grant[0]")


def test_too_many_alternatives_rejected():
    msg = err("req[0] |-> ##[0:2] grant[0] ##[0:10] grant[1]")  # 3 * 11 = 33
    assert msg == "too many alternatives (33); narrow the ranges"
    assert err("req[0] |-> ##[0:3] grant[0] ##[0:7] grant[1]") is None  # 4 * 8 = 32 is the limit


def test_unbounded_range_rejected():
    assert err("req[0] |-> ##[1:$] grant[0]") == "unbounded ranges (##[m:$]) are not in the subset; give an upper bound"


@pytest.mark.parametrize(
    "body",
    [
        "req[0] |-> ##[3:1] grant[0]",
        "req[0] |-> ##[0:17] grant[0]",
        "req[0] |-> ##[1:65] grant[0]",
        "req[0] |-> ##[a:2] grant[0]",
    ],
)
def test_bad_ranges_rejected(body):
    assert err(body)


def test_v5_messages_name_the_range_idiom_and_v4_messages_do_not():
    bad = "req[0] |=> grant[0] or grant[1]"
    assert "bounded range" in err(bad, "v5")
    assert "bounded range" not in err(bad, "v4")


# ---------------------------------------------------------------- C: helpers
def test_helper_parses_and_gets_width():
    h = parse_helper("helper last [3:0] = req when |req;")
    helper_ports([h], ARB, {})
    assert (h.name, h.width) == ("last", 4)
    h1 = parse_helper("helper seen = req[0] when grant[0];")
    helper_ports([h1], ARB, {})
    assert h1.width == 1


def test_helper_width_may_use_parameters():
    h = parse_helper("helper v [W-1:0] = req when 1'b1;")
    helper_ports([h], ARB, {"W": 4})
    assert h.width == 4


@pytest.mark.parametrize(
    "text,needle",
    [
        ("helper h [3:0] = $past(req) when 1'b1;", "system functions"),
        ("helper h [3:0] = req when $rose(grant[0]);", "system functions"),
        ('helper h [3:0] = req when 1\'b1 ; $display("x");', "system functions"),
        ("helper h [3:0] = req when dut.x;", ""),
        ("helper h [3:0] = a.b when 1'b1;", ""),
        ("helper h [3:0] = $display(req) when 1'b1;", "system functions"),
        ("helper h [65:0] = req when 1'b1;", "width"),
        ("helper req [3:0] = req when 1'b1;", "reserved or already used"),
        ("helper vl_x [3:0] = req when 1'b1;", "vl_"),
        ("helper begin [3:0] = req when 1'b1;", "reserved"),
        ("helper h [3:0] = nothere when 1'b1;", "unknown name"),
        ("helper h [3:0] = req;", "when"),
    ],
)
def test_bad_helpers_rejected(text, needle):
    with pytest.raises(SvaSubsetError) as e:
        helper_ports([parse_helper(text)], ARB, {})
    assert needle in str(e.value)


def test_helpers_cannot_read_other_helpers_or_repeat_names():
    h1 = parse_helper("helper h1 [3:0] = req when 1'b1;")
    h2 = parse_helper("helper h2 [3:0] = h1 when 1'b1;")
    with pytest.raises(SvaSubsetError, match="unknown name"):
        helper_ports([h1, h2], ARB, {})
    with pytest.raises(SvaSubsetError, match="reserved or already used"):
        helper_ports([h1, parse_helper("helper h1 [3:0] = req when 1'b1;")], ARB, {})


def test_at_most_four_helpers():
    hs = [parse_helper(f"helper h{i} [3:0] = req when 1'b1;") for i in range(5)]
    helper_ports(hs[:4], ARB, {})
    with pytest.raises(SvaSubsetError, match="too many helper"):
        helper_ports(hs, ARB, {})


def test_v4_rejects_helper_items():
    with pytest.raises(SvaSubsetError, match="helper registers are not in the subset"):
        parse_items("helper h [3:0] = req when 1'b1;", "v4")


def test_properties_read_helpers_and_unused_helpers_are_not_emitted():
    text = (
        "helper h [3:0] = req when |req;\nhelper unused [3:0] = grant when 1'b1;\n"
        f"a: assert property ({PRE} grant[0] |-> $past(h) == req);"
    )
    helpers, props = parse_items(text, "v5")
    assert [h.name for h in used_helpers(props, helpers)] == ["h"]
    mon = compile_monitor(props, ARB, {}, helpers=used_helpers(props, helpers))
    assert "reg [3:0] h = 0;" in mon and "unused" not in mon
    with pytest.raises(SvaSubsetError, match="not a port"):
        compile_monitor(props, ARB, {})  # without the helper the name is unknown


def test_monitor_ports_are_unchanged_by_helpers():
    helpers, props = parse_items(f"helper h [3:0] = req when 1'b1;\na: assert property ({PRE} h == req);", "v5")
    with_h = compile_monitor(props, ARB, {}, helpers=helpers)
    head = with_h.split(");")[0]
    assert "input wire [3:0] req" in head and " h" not in head


def test_gate_accepts_helpers_and_the_props_file_keeps_only_used_ones(tmp_path):
    items = [
        "helper h [3:0] = req when |req;",
        "helper unused = grant[0] when 1'b1;",
        f"a: assert property ({PRE} grant[0] |-> $past(h) == req);",
    ]
    hl = []
    ok, bad = _gate(items, ARB, {}, "v5", hl)
    assert not bad and len(ok) == 1 and len(hl) == 2
    _write_props(tmp_path / "f.props", ok, "test", hl)
    out = (tmp_path / "f.props").read_text()
    assert "helper h " in out and "unused" not in out
    # v4 gate: helper items are rejected, and the message says so
    ok4, bad4 = _gate(items[:1], ARB, {}, "v4", [])
    assert not ok4 and bad4


def test_gate_message_for_a_property_that_names_an_unknown_helper_is_actionable():
    ok, bad = _gate([f"a: assert property ({PRE} h == req);"], ARB, {}, "v5", [])
    assert not ok and "unknown name 'h'" in bad[0][1]
