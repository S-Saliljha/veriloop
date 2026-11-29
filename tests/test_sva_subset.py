"""Parser/gate tests: what the subset accepts, and what it refuses (and why)."""

import pytest

from veriloop.sva_subset import (
    PortInfo,
    SvaSubsetError,
    compile_monitor,
    history_window,
    parse_file,
    parse_property,
    validate,
)

PORTS = {
    n: PortInfo(n, d, w)
    for n, d, w in [
        ("clk", "in", 1),
        ("rst_n", "in", 1),
        ("a", "in", 1),
        ("b", "in", 1),
        ("x", "in", 4),
        ("y", "out", 4),
    ]
}
PARAMS = {"DEPTH": 8}


def ok(text):
    p = parse_property(text)
    validate(p, PORTS, PARAMS)
    return p


def bad(text, needle):
    with pytest.raises(SvaSubsetError) as e:
        ok(text)
    assert needle in str(e.value), str(e.value)


def test_overlapping_and_non_overlapping_offsets():
    p = ok("p: assert property (@(posedge clk) disable iff (!rst_n) a |-> b);")
    assert [t.offset for t in p.terms] == [0, 0]
    p = ok("p: assert property (@(posedge clk) disable iff (!rst_n) a |=> b);")
    assert [t.offset for t in p.terms] == [0, 1]


def test_sequence_offsets_accumulate():
    p = ok("p: assert property (@(posedge clk) a ##2 b |=> ##1 x == 3 ##3 y == 0);")
    assert [t.offset for t in p.terms] == [0, 2, 4, 7]
    assert p.length == 7


def test_history_window_counts_lookback():
    p = ok("p: assert property (@(posedge clk) disable iff (!rst_n) $rose(a) |=> y == $past(x, 3));")
    # judged at offset 1; the antecedent term is 1 cycle old and looks back 1; the consequent looks back 3
    assert history_window(p, PORTS, PARAMS) == 3


def test_parameters_allowed():
    ok("p: assert property (@(posedge clk) y <= DEPTH);")


def test_cover_sequence():
    p = ok("c: cover property (@(posedge clk) a ##1 !a ##1 a);")
    assert p.kind == "cover" and p.implication is None


@pytest.mark.parametrize(
    "text,needle",
    [
        ("p: assert property (@(posedge clk) a |-> dut.secret);", "hierarchical references"),
        ("p: assert property (@(posedge clk) a |-> internal_sig);", "unknown name"),
        ("p: assert property (@(posedge clk) a |-> ##[1:3] b);", "ranged delays"),
        (
            "p: assert property (@(posedge clk) a |-> s_eventually b);",
            "sequence/property operator",
        ),  # since item 0: named, with the allowed idiom
        ("p: assert property (@(posedge clk) a |-> b |-> a);", "only one implication"),
        ("p: assert property (@(posedge clk) $rose(x) |-> b);", "only allowed on 1-bit"),
        ("p: assert property (@(posedge clk) a |-> ##65 b);", "exceeds the limit"),
        ("p: assert property (@(posedge clk) $rose(a) ##4 b);", "needs a trigger"),
        ("p: assert property (@(posedge clk) $past(x + 1) == y);", "single port name"),
        ("p: assert property (@(posedge clk) $past(x[a]) == y);", "constant bit-select"),
        ("p: assert property (@(posedge clk) $rose(x[1:0]));", "only allowed on 1-bit"),
        ("p: assert property (@(posedge clk) $past(x, n) == y);", "plain integer"),
        ("p: assert property (@(posedge clk) $countones(x) == 1);", "not in the subset"),
        ("p: assert property (@(negedge clk) a);", "expected 'posedge'"),
        ('p: assert property (@(posedge clk) a) else $error("x");', "action blocks"),
        ("c: cover property (@(posedge clk) a |-> b);", "not an implication"),
        ("p: assert property (@(posedge clk) ##1 a);", "only in a consequent"),
        ("p: assert property (@(posedge clk) a |-> (b);", "unbalanced"),
        ("p: assert property (@(posedge clk) a = b);", "did you mean '=='"),
        ("p: assert property (@(posedge x) a);", "1-bit input port"),
    ],
)
def test_rejections_are_specific(text, needle):
    bad(text, needle)


def test_the_old_projects_bad_rresp_pattern_is_at_least_expressible_and_checkable():
    # The gate is about *language*, not meaning.  `!a |=> $stable(y)` is legal SVA
    # and is accepted; whether it is TRUE of the spec is decided by formal/mutation.
    ok("p: assert property (@(posedge clk) !a |=> $stable(y));")


def test_duplicate_labels_rejected():
    with pytest.raises(SvaSubsetError, match="duplicate"):
        parse_file("p: assert property (@(posedge clk) a); p: assert property (@(posedge clk) b);")


def test_monitor_mentions_every_property():
    props = parse_file("""
        p1: assert property (@(posedge clk) disable iff (!rst_n) a |=> b);
        c1: cover property (@(posedge clk) a ##1 b);
        e1: assume property (@(posedge clk) !(a && b));
    """)
    text = compile_monitor(props, PORTS, PARAMS)
    assert "p1: assert" in text and "c1: cover" in text and "e1: assume" in text
    assert "$past" not in text, "the monitor must not depend on $past (Icarus cannot run it)"


def test_bit_selects_in_sampled_functions():
    p = ok("p: assert property (@(posedge clk) $rose(x[2]) |=> y[3:0] == $past(x[3:0], 2));")
    text = compile_monitor([p], PORTS, PARAMS)
    assert "vl_h_x_2[3:0]" in text and "vl_h_x_1[2]" in text


def test_parenthesised_sequences_are_accepted():
    p = ok("p: assert property (@(posedge clk) (a ##1 a ##1 a) |=> (b ##2 !b));")
    assert [t.offset for t in p.terms] == [0, 1, 2, 3, 5]
    c = parse_property("c: cover property (@(posedge clk) (a ##1 b));")
    assert len(c.terms) == 2
    bad("p: assert property (@(posedge clk) (a ##1 b) && a |-> b);", "parenthesised as a whole")
