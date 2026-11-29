"""V3 Phase 2, P1: sealed environment assumptions (hash, model never writes them, reach covers, testbench obeys, formal uses them)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from veriloop.assumptions import (
    AssumptionError,
    check_assumptions,
    load_assumptions,
    reach_cover,
    seal,
    with_assumptions,
)
from veriloop.design import load_design
from veriloop.formal import FAILED, PROVEN, run_formal
from veriloop.judge import INCONCLUSIVE, PASS, run_sim
from veriloop.sva_subset import READ_GRAMMAR, parse_items

needs_sim = pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus")
needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)

TOY_RTL = """module toy (input clk, input rst_n, input a, input b, output reg y);
    always @(posedge clk or negedge rst_n) if (!rst_n) y <= 1'b0; else y <= a & b;
endmodule
"""
TOY_TB = """`timescale 1ns/1ps
module toy_tb;
    logic clk = 0, rst_n = 0, a = 0, b = 1;
    wire y;
    toy dut (.clk(clk), .rst_n(rst_n), .a(a), .b(b), .y(y));
`ifdef VL_PROPS
    `include "vl_props_inst.svh"
`endif
    always #5 clk = ~clk;
    reg [63:0] nonce = 64'h0;
    integer checks = 0, errors = 0, i;
    initial begin
        if (!$value$plusargs("NONCE=%h", nonce)) nonce = 64'h0;
        #12 rst_n = 1;
        for (i = 0; i < 20; i = i + 1) begin
            @(negedge clk); a = i[0]; b = BEXPR; checks = checks + 1;
        end
        $display("VL_RESULT nonce=%016h checks=%0d errors=%0d", nonce, checks, errors);
        $finish;
    end
endmodule
"""
PROP = "p_y: assert property (@(posedge clk) disable iff (!rst_n) a |=> y);"
ENV_B = "env_b_high: assume property (@(posedge clk) disable iff (!rst_n) b);"
ENV_NB = "env_b_low: assume property (@(posedge clk) disable iff (!rst_n) !b);"


def _toy(tmp_path: Path, assume_text: str | None, *, sealed: bool = True, bexpr: str = "1'b1"):
    (tmp_path / "rtl").mkdir()
    (tmp_path / "tb").mkdir()
    (tmp_path / "props").mkdir()
    (tmp_path / "rtl" / "toy.sv").write_text(TOY_RTL)
    (tmp_path / "tb" / "toy_tb.sv").write_text(TOY_TB.replace("BEXPR", bexpr))
    (tmp_path / "props" / "toy.props").write_text(PROP + "\n")
    m = {
        "name": "toy",
        "top": "toy",
        "rtl": ["rtl/toy.sv"],
        "clock": "clk",
        "reset": {"port": "rst_n", "active_low": True},
        "tb": {"files": ["tb/toy_tb.sv"], "top": "toy_tb", "min_checks": 1, "timeout_s": 30},
        "props": "props/toy.props",
        "formal": {"depth": 8},
        "formal_cover_depth": 12,
    }
    if assume_text is not None:
        (tmp_path / "props" / "toy.assume").write_text(assume_text + "\n")
        m["assumptions"] = {"file": "props/toy.assume"}
    (tmp_path / "design.json").write_text(json.dumps(m, indent=2))
    if assume_text is not None and sealed:
        seal(tmp_path)
    return load_design(tmp_path)


def test_assumptions_must_be_sealed_and_an_edit_breaks_the_seal(tmp_path):
    d = _toy(tmp_path, ENV_B, sealed=False)
    with pytest.raises(AssumptionError, match="not sealed"):
        load_assumptions(d)
    seal(tmp_path)
    d = load_design(tmp_path)
    assert [p.name for p in load_assumptions(d)] == ["env_b_high"]
    (tmp_path / "props" / "toy.assume").write_text(ENV_B + "\n" + ENV_NB + "\n")  # an edit after review
    with pytest.raises(AssumptionError, match="changed since it was sealed"):
        load_assumptions(load_design(tmp_path))


def test_a_model_cannot_bring_its_own_assumptions_or_use_reserved_labels(tmp_path):
    d = _toy(tmp_path, ENV_B)
    with pytest.raises(AssumptionError, match="only from the sealed assumptions file"):
        with_assumptions(d, PROP + "\nmine: assume property (@(posedge clk) !a);\n")
    with pytest.raises(AssumptionError, match="reserved"):
        with_assumptions(d, "env_sneaky: assert property (@(posedge clk) disable iff (!rst_n) a |=> y);\n")
    merged = with_assumptions(d, PROP + "\n")
    assert PROP in merged and ENV_B in merged
    plain = _toy(tmp_path / "x", None) if (tmp_path / "x").mkdir() is None else None
    assert with_assumptions(plain, PROP + "\n") == PROP + "\n"  # no assumptions: text unchanged


def test_the_assumptions_file_holds_labelled_assumes_only(tmp_path):
    with pytest.raises(AssumptionError, match="items .and .reach_"):
        load_assumptions(_toy(tmp_path, "env_x: assert property (@(posedge clk) a |=> y);"))
    (tmp_path / "b").mkdir()
    with pytest.raises(AssumptionError, match="labels must start with"):
        load_assumptions(_toy(tmp_path / "b", "oops: assume property (@(posedge clk) b);"))


def test_reach_cover_is_the_whole_sequence_with_its_delays(tmp_path):
    d = _toy(tmp_path, "env_seq: assume property (@(posedge clk) disable iff (!rst_n) a ##1 b |=> ##1 !a);")
    (p,) = load_assumptions(d)
    c = reach_cover(p)
    (_, (cp,)) = parse_items(c, READ_GRAMMAR)
    assert cp.kind == "cover" and cp.name == "reach_env_seq"
    assert sorted(t.offset for t in cp.antecedent) == sorted(t.offset for t in p.terms) == [0, 1, 3]


@needs_tools
def test_an_assumption_turns_a_failing_property_into_a_proven_one(tmp_path):
    d = _toy(tmp_path, ENV_B)
    (tmp_path / "free").mkdir()
    free = _toy(tmp_path / "free", None)
    r = {
        x.name: x.status
        for x in run_formal(free, props_text=PROP + "\n", run_dir=tmp_path / "f0").results
        if x.kind == "assert"
    }
    assert r["p_y"] == FAILED  # b may be 0: y stays 0 after a
    r = {
        x.name: x.status
        for x in run_formal(d, props_text=PROP + "\n", run_dir=tmp_path / "f1").results
        if x.kind == "assert"
    }
    assert r["p_y"] == PROVEN  # with the sealed assumption b = 1


@needs_tools
def test_every_assumption_gets_a_reach_cover_and_over_constraining_is_caught(tmp_path):
    ok = check_assumptions(_toy(tmp_path, ENV_B), simulate=False, out=tmp_path / "o1")
    assert ok["all_reached"] and ok["covers"]["reach_env_b_high"]["status"] == "REACHED"
    (tmp_path / "c").mkdir()
    bad = check_assumptions(_toy(tmp_path / "c", ENV_B + "\n" + ENV_NB), simulate=False, out=tmp_path / "o2")
    assert not bad["all_reached"] and bad["unreached"] and not bad["ok"]  # b and !b together: no legal traffic left


@needs_tools
def test_the_testbench_must_obey_the_assumptions(tmp_path):
    good = _toy(tmp_path, ENV_B)
    v = run_sim(good, with_props=True, run_dir=tmp_path / "s1")
    assert v.status == PASS and not v.assume_failures
    (tmp_path / "bad").mkdir()
    broken = _toy(
        tmp_path / "bad", ENV_B, bexpr="(i == 10) ? 1'b0 : 1'b1"
    )  # drives b = 0 once: illegal under the assumption
    v = run_sim(broken, with_props=True, run_dir=tmp_path / "s2")
    assert v.status == INCONCLUSIVE and "env_b_high" in v.assume_failures
    assert "violated environment assumptions" in " ".join(v.reasons)
    rep = check_assumptions(broken, out=tmp_path / "o3")
    assert not rep["testbench_obeys"] and not rep["ok"]


@needs_tools
def test_a_model_written_assume_never_reaches_the_formal_run(tmp_path):
    """Regression: gen_sva._classify used to pass a model's `assume` into the golden formal run, where it would constrain the
    check of every other property (here it would turn a false property into a proven one)."""
    from veriloop.gen_sva import _classify

    d = load_design(Path(__file__).resolve().parent.parent / "designs" / "uart_tx")
    false_prop = "a_false: assert property (@(posedge clk) disable iff (!rst_n) tx_start |-> 1'b0);"
    sneaky = "env_free: assume property (@(posedge clk) disable iff (!rst_n) !tx_start);"
    items = [(p, t) for t in (false_prop, sneaky) for p in [parse_items(t, READ_GRAMMAR)[1][0]]]
    out = _classify(d, items, tmp_path / "cl")
    assert [p.name for p, _ in out["failed"]] == ["a_false"]  # still FAILS: the assume did not constrain it
    assert [p.name for p, _ in out["assumes"]] == ["env_free"] and out["keep"] == []


CAND_IGNORES_B = TOY_RTL.replace("y <= a & b;", "y <= a;")  # differs from the reference only when b = 0


@needs_tools
def test_a_candidate_that_differs_only_when_the_master_breaks_the_rules_is_equivalent(tmp_path):
    """Every equivalence path (mutant manifest, repair grading, realistic bugs, distinguishing traces) goes through
    check_equivalence: under the sealed assumption b = 1 the candidate is EQUIVALENT; without it, DIFFERENT."""
    from veriloop.equiv import DIFFERENT, EQUIVALENT, check_equivalence

    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    cand = tmp_path / "cand.sv"
    cand.write_text(CAND_IGNORES_B)
    with_env = _toy(tmp_path / "a", ENV_B)
    assert check_equivalence(with_env, cand, tmp_path / "e1").status == EQUIVALENT
    free = _toy(tmp_path / "b", None)
    assert check_equivalence(free, cand, tmp_path / "e2").status == DIFFERENT


@needs_tools
def test_a_mutant_that_differs_only_under_illegal_traffic_survives_the_kill_check(tmp_path):
    """Kill matrices: a property that respects the protocol cannot kill a mutant whose difference needs an illegal master."""
    kill = "p_nb: assert property (@(posedge clk) disable iff (!rst_n) !b |=> !y);"  # true for the reference with or without b = 1
    (tmp_path / "m").mkdir()
    (tmp_path / "f").mkdir()
    mut = tmp_path / "mut.sv"
    mut.write_text(CAND_IGNORES_B)
    for sub, assume, expect in (("m", ENV_B, "PROVEN"), ("f", None, "FAILED")):
        d = _toy(tmp_path / sub, assume)
        dm = d.with_rtl([mut])
        r = run_formal(dm, props_text=kill + "\n", mode="kill", run_dir=tmp_path / f"k_{sub}")
        st = {x.name: x.status for x in r.results if x.kind == "assert"}["p_nb"]
        assert st == expect or (expect == "PROVEN" and st in ("PROVEN", "BOUNDED")), (
            sub,
            st,
        )  # b is never 0: the mutant survives


def test_the_mutant_manifest_checks_the_assumptions_it_was_built_under(tmp_path):
    import hashlib

    from veriloop import qualify
    from veriloop.evidence import sha256_file

    d = _toy(tmp_path, ENV_B)
    mp = qualify.manifest_path(d)
    mp.parent.mkdir(parents=True, exist_ok=True)
    man = {
        "reference_rtl": d.rtl[0].name,
        "reference_sha256": sha256_file(d.rtl[0]),
        "assumptions_sha256": d.assumptions_sha256,
        "mutants": [],
        "heldout_seal": hashlib.sha256(b"").hexdigest(),
    }
    mp.write_text(json.dumps(man))
    assert qualify.load_manifest(d)["assumptions_sha256"] == d.assumptions_sha256
    man["assumptions_sha256"] = "0" * 64  # built under other assumptions
    mp.write_text(json.dumps(man))
    with pytest.raises(qualify.ManifestError, match="environment assumptions differ"):
        qualify.load_manifest(d)


@needs_tools
def test_hand_written_reach_covers_run_in_the_check_but_never_in_other_runs(tmp_path):
    scenario = "reach_a_then_not_b: cover property (@(posedge clk) a ##1 !a);"
    d = _toy(tmp_path, ENV_B + "\n" + scenario)
    assert "reach_a_then_not_b" not in with_assumptions(
        d, PROP + "\n"
    )  # only the assume items are merged into property runs
    rep = check_assumptions(d, simulate=False, out=tmp_path / "o")
    assert rep["all_reached"] and "reach_a_then_not_b" in rep["covers"] and "reach_env_b_high" in rep["covers"]
    (tmp_path / "x").mkdir()
    with pytest.raises(AssumptionError, match="must be labelled"):
        load_assumptions(_toy(tmp_path / "x", ENV_B + "\nsomecover: cover property (@(posedge clk) a);"))
