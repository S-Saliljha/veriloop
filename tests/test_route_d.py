"""V3_SPEC D: example oracle (D1-D2) and route D (D3-D6).  Offline: ScriptedClient, Icarus (and SymbiYosys for the end-to-end)."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.example_oracle import check_on_examples, example_traces
from veriloop.llm import ProviderError, ScriptedClient
from veriloop.prompts import SVA_SYSTEM
from veriloop.route_d import refine_route_d

ROOT = Path(__file__).resolve().parent.parent
needs_sim = pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus")
needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys")

HELPER = "helper byte_q [7:0] = tx_data when tx_start && !busy;"
GOOD_BIT0 = "a_r5_bit0: assert property (@(posedge clk) disable iff (!rst_n) tx_start && !busy |-> ##5 tx == byte_q[0]);"
WRONG_BIT0 = GOOD_BIT0.replace("byte_q[0]", "byte_q[1]")           # reads bit 1 where bit 0 is on the line
IDLE = "a_r1_idle: assert property (@(posedge clk) disable iff (!rst_n) !busy |-> tx);"
ARB_WRONG = "a_r5_first: assert property (@(posedge clk) disable iff (!rst_n) req == 4'b1111 |=> grant == 4'b0010);"


def _d(name):
    return load_design(ROOT / "designs" / name)


@needs_sim
@pytest.mark.parametrize("dn", ["uart_tx", "rr_arbiter"])
def test_reference_properties_pass_every_example(dn):
    d = _d(dn)
    assert check_on_examples(d, (d.root / "props" / f"{dn}.props").read_text(encoding="utf-8")) == {}


@needs_sim
def test_traces_cover_every_port_and_hide_unspecified_outputs():
    d = _d("uart_tx")
    t = {x.name: x for x in example_traces(d)}["E1"]
    assert set(t.values) == {"rst_n", "tx_start", "tx_data", "tx", "busy"} and t.edges == 44
    assert t.values["tx"][3] == "1'd0" and t.values["tx"][4] is None        # edge 4 is inside a `...` stretch
    assert t.values["tx_data"][4] == "8'hFF"                                  # inputs are held


@needs_sim
def test_correct_helper_property_passes_and_wrong_one_fails_at_a_known_edge():
    d = _d("uart_tx")
    ok = check_on_examples(d, f"{HELPER}\n{GOOD_BIT0}\n")
    assert ok == {}
    bad = check_on_examples(d, f"{HELPER}\n{WRONG_BIT0}\n")
    v = bad["a_r5_bit0"][0]
    assert (v.example, v.edge) == ("E1", 7)                                   # accepted at edge 2, bit 0 on the line at edge 7


@needs_sim
def test_unknown_outputs_are_skipped():
    d = _d("uart_tx")
    e1 = [t for t in example_traces(d) if t.name == "E1"]
    # tx at edge 4 is not specified in E1: this wrong claim about it must be skipped, not reported
    prop = "a_unknown: assert property (@(posedge clk) disable iff (!rst_n) tx_start && !busy |-> ##2 tx);"
    sk = []
    assert check_on_examples(d, prop, e1, skipped=sk) == {}
    # the same claim two edges earlier lands on a specified edge (edge 3, tx = 0): reported
    prop2 = prop.replace("##2", "##1")
    assert "a_unknown" in check_on_examples(d, prop2, e1)


@needs_sim
def test_arbiter_wrong_priority_fails_example_e1():
    d = _d("rr_arbiter")
    v = check_on_examples(d, ARB_WRONG)["a_r5_first"][0]
    assert (v.example, v.edge) == ("E1", 3)


@needs_sim
def test_a_property_icarus_cannot_parse_is_listed_not_fatal():
    d = _d("rr_arbiter")
    hard = "a_r4_none: assert property (@(posedge clk) disable iff (!rst_n) $past(req) == 4'b0000 |=> !|grant);"
    un = []
    out = check_on_examples(d, hard + "\n" + ARB_WRONG + "\n", unchecked=un)
    assert un == ["a_r4_none"] and "a_r5_first" in out


class _Dummy:
    label = "scripted:dummy"


def _write(tmp, text):
    f = tmp / "gated.props"
    f.write_text(text, encoding="utf-8")
    return f


@needs_sim
@pytest.mark.parametrize("dn,props", [("uart_tx", f"{HELPER}\n{WRONG_BIT0}\n{IDLE}\n"), ("rr_arbiter", ARB_WRONG + "\n")])
def test_rendered_request_has_no_reference_information(tmp_path, dn, props):
    d = _d(dn)
    out = refine_route_d(d, _Dummy(), _write(tmp_path, props), grammar="v5", run_dir=tmp_path / "rd", render_only=True)
    reqs = out["rendered"]
    assert reqs
    text = "\n".join(r["request"] for r in reqs)
    assert "contradicts the specification there" in text and "Example E1 at edge" in text
    assert "No assertion was written for" in text                              # D4 coverage nudge
    assert not re.search(r"\b[rc]_(?:grant|req|rst_n|tx|busy|tx_data|tx_start)\b", text)    # equivalence miter names
    assert not re.search(r"\b[A-Z]{3}_\d{3}_L\d+\b", text)                      # mutant ids
    added = text.replace(SVA_SYSTEM, "").replace((d.root / "spec_v2.md").read_text(encoding="utf-8"), "")   # what route D adds
    assert not re.search(r"counterexample|golden|mutant|reference design|\bformal\b|\bRTL\b", added, re.I), added
    rtl_lines = {l.strip() for f in d.rtl for l in f.read_text(encoding="utf-8").splitlines() if len(l.strip()) >= 25}
    spec_lines = {l.strip() for l in (d.root / "spec_v2.md").read_text(encoding="utf-8").splitlines()}
    leaked = [l for l in rtl_lines if l in text and l not in spec_lines]
    assert not leaked, leaked


@needs_sim
def test_rows_shown_are_rows_of_the_spec_table(tmp_path):
    d = _d("rr_arbiter")
    out = refine_route_d(d, _Dummy(), _write(tmp_path, ARB_WRONG + "\n"), grammar="v5", run_dir=tmp_path / "rd",
                         render_only=True)
    req = out["rendered"][0]["request"]
    spec = (d.root / "spec_v2.md").read_text(encoding="utf-8")
    assert "Rows of Example E1, edges 1 to 3 (the property's window, including the edges it looks back at" in req
    shown = [l for l in req.splitlines() if re.match(r"^\| \d+ \| ", l)]
    assert shown and all(l in spec.splitlines() for l in shown)


@needs_tools
def test_route_d_end_to_end_corrects_one_property_and_nudges_the_rest(tmp_path):
    d = _d("uart_tx")
    client = ScriptedClient([f"```sva\n{GOOD_BIT0}\n```"])
    out = refine_route_d(d, client, _write(tmp_path, f"{HELPER}\n{WRONG_BIT0}\n{IDLE}\n"), grammar="v5", run_dir=tmp_path / "rd")
    assert len(client.calls) == 1
    sent = client.calls[0][-1]["content"]
    assert HELPER in sent                                                      # the model's own helper is shown with the property
    assert "byte_q[1]" in sent and "No assertion was written for" in sent and "R5," not in sent.split("No assertion")[1]
    r1 = out["rounds"][0]
    assert r1["failing"] == ["a_r5_bit0"] and r1["replaced"] == ["a_r5_bit0"] and r1["dropped"] == []
    assert out["examples_failing_end"] == [] and out["golden_failed"] == []
    assert sorted(out["kept_asserts"]) == ["a_r1_idle", "a_r5_bit0"]
    assert "a_r5_bit0" in Path(out["props_file"]).read_text(encoding="utf-8")


@needs_tools
def test_route_d_drops_a_property_the_model_leaves_out_and_treats_provider_errors_as_infra(tmp_path):
    d = _d("uart_tx")
    f = _write(tmp_path, f"{HELPER}\n{WRONG_BIT0}\n{IDLE}\n")
    out = refine_route_d(d, ScriptedClient(["```sva\n```"]), f, grammar="v5", run_dir=tmp_path / "a")
    assert out["rounds"][0]["dropped"] == ["a_r5_bit0"] and "a_r5_bit0" not in out["kept_asserts"]
    out = refine_route_d(d, ScriptedClient([ProviderError("TRUNCATED", "cut"), ProviderError("TRUNCATED", "cut")]), f,
                         grammar="v5", run_dir=tmp_path / "b")
    assert out["infra_errors"] and "a_r5_bit0" in out["golden_failed"]        # kept as it was; the golden check removes it


@needs_sim
def test_conjunctions_over_unspecified_cells_are_not_reported():
    """Regression: two unknown bits in one term (tx == 0 && busy == 1) must not look 'false under every fill'."""
    d = _d("uart_tx")
    e1 = [t for t in example_traces(d) if t.name == "E1"]
    prop = ("a_conj: assert property (@(posedge clk) disable iff (!rst_n) (tx_start && !busy) |=> "
            "(tx == 1'b0 && busy == 1'b1) ##1 (tx == 1'b0 && busy == 1'b1) ##1 (tx == 1'b0 && busy == 1'b1) "
            "##1 (tx == 1'b0 && busy == 1'b1));")
    assert check_on_examples(d, prop, e1) == {}
    # and the same shape that really is false on a specified edge IS reported (edge 3 has tx = 0, busy = 1)
    wrong = prop.replace("tx == 1'b0 && busy == 1'b1)", "tx == 1'b1 && busy == 1'b1)", 1)
    assert "a_conj" in check_on_examples(d, wrong, e1)
