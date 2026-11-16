"""Route C building block (V2_SPEC F1): a distinguishing input sequence as a table, without any RTL."""
import shutil
import tempfile
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.distinguish import distinguishing_table
from veriloop.mutate import Mutant
from veriloop.qualify import load_manifest
from veriloop.spec_examples import Example, run_example

ROOT = Path(__file__).resolve().parent.parent
needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")),
                                 reason="needs Icarus and SymbiYosys")


def _mutant_file(d, mutant_id, work: Path) -> Path:
    e = next(x for x in load_manifest(d)["mutants"] if x["id"] == mutant_id)
    m = Mutant(**{k: e[k] for k in ("id", "family", "line", "original", "replacement", "start", "end", "sha256", "description")})
    p = work / "mut.sv"
    p.write_bytes(m.apply(d.rtl[0].read_bytes()))
    return p


def _rows(table):
    head = [c.strip() for c in table.splitlines()[0].strip().strip("|").split("|")]
    body = [[c.strip() for c in ln.replace("<- first difference", "").strip().strip("|").split("|")]
            for ln in table.splitlines()[2:]]
    return head, body


@needs_tools
def test_table_for_a_fifo_dev_mutant(tmp_path):
    d = load_design(ROOT / "designs" / "fifo")
    table = distinguishing_table(d, _mutant_file(d, "LOR_001_L23", tmp_path), tmp_path / "work")
    head, rows = _rows(table)
    assert head[:5] == ["edge", "rst_n", "wr_en", "wr_data", "rd_en"]
    assert "count (correct)" in head and "count (buggy)" in head and "rd_data (buggy)" in head
    lines = table.splitlines()
    marked = [i for i, ln in enumerate(lines) if "<- first difference" in ln]
    assert len(marked) == 1 and len(lines) - marked[0] <= 2          # ends at most one edge after the first difference
    assert "module" not in table and "always" not in table            # no RTL, only ports
    # the 'correct' columns equal an independent reference simulation of the same inputs
    ports = ["rd_data", "full", "empty", "count"]
    cells = []
    for r in rows:
        cells.append({h: v for h, v in zip(head, r)})
    ex_rows = []
    for c in cells:
        row = {"edge": c["edge"], "rst_n": c["rst_n"], "wr_en": c["wr_en"], "rd_en": c["rd_en"], "wr_data": c["wr_data"]}
        for p in ports:
            v = c[f"{p} (correct)"]
            row[p] = "-" if v == "x" or p == "rd_data" else (v if not v.startswith("0x") else str(int(v, 16)))
        ex_rows.append(dict(row, edge=int(c["edge"])))
    for r in ex_rows:
        for k in ("wr_data",):
            r[k] = str(int(r[k], 16)) if r[k].startswith("0x") else r[k]
    ex = Example("T", "t", [], ["edge", "rst_n", "wr_en", "wr_data", "rd_en", "rd_data", "full", "empty", "count"], ex_rows)
    res = run_example(d, ex, tmp_path / "ref")
    assert res.passed, res.errors


@needs_tools
def test_no_table_for_an_equivalent_design(tmp_path):
    d = load_design(ROOT / "designs" / "fifo")
    same = tmp_path / "same.sv"
    same.write_bytes(d.rtl[0].read_bytes())
    assert distinguishing_table(d, same, tmp_path / "work") is None


# ---------------------------------------------------------------- route C loop (V2_SPEC F4/F7)
BASE = ("a_onehot: assert property (@(posedge clk) disable iff (!rst_n) $onehot0(grant));\n")
GOOD = ("a_c_r4_wc: assert property (@(posedge clk) disable iff (!rst_n) $past(req) != 4'd0 |-> grant != 4'd0);\n"
        "a_c_bad: assert property (@(posedge clk) disable iff (!rst_n) grant == 4'd1);\n")


@needs_tools
def test_route_c_adds_a_killing_property_drops_a_golden_failure_and_never_shows_heldout(tmp_path):
    from veriloop.gen_sva import refine_route_c
    from veriloop.llm import ProviderError, ScriptedClient
    d = load_design(ROOT / "designs" / "rr_arbiter")
    (tmp_path / "start.props").write_text(BASE, encoding="utf-8")
    client = ScriptedClient([f"```sva\n{GOOD}```"])
    out = refine_route_c(d, client, tmp_path / "start.props", rounds=1, batch=3, run_dir=tmp_path / "rc")
    rec = out["rounds"][0]
    assert rec["proposed"] == 2 and rec["proven"] == 1 and rec["golden_failed"] == 1      # the bad one fails the golden check
    assert "a_c_r4_wc" in Path(out["props_file"]).read_text() and "a_c_bad" not in Path(out["props_file"]).read_text()
    gained = set(out["dev_killed_end"]) - set(out["dev_killed_start"])
    assert gained, "the new property should kill at least one more dev mutant"
    # no request contains any mutant id, any RTL, or a held-out mutant
    manifest = load_manifest(d)
    held = [e["id"] for e in manifest["mutants"] if e.get("split") == "heldout"]
    text = "\n".join(m["content"] for call in client.calls for m in call)
    assert not any(h in text for h in held) and "always_ff" not in text and "module rr_arbiter" not in text
    assert "<- first difference" in text and "(correct)" in text and "(buggy)" in text


@needs_tools
def test_route_c_infrastructure_failure_is_not_a_model_failure(tmp_path):
    from veriloop.gen_sva import refine_route_c
    from veriloop.llm import ProviderError, ScriptedClient
    d = load_design(ROOT / "designs" / "rr_arbiter")
    (tmp_path / "start.props").write_text(BASE, encoding="utf-8")
    out = refine_route_c(d, ScriptedClient([ProviderError("TRUNCATED", "cut off")]), tmp_path / "start.props",
                         rounds=1, batch=50, run_dir=tmp_path / "rc")
    assert out["infra_errors"] and out["rounds"][0]["proven"] == 0 and out["rounds"][0]["infra"] > 0
    assert out["dev_killed_end"] == out["dev_killed_start"]
