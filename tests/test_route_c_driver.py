"""Route-C driver (V2_SPEC F5/F6): refine a finished campaign's samples, score route A and route C on the held-out mutants."""

import json
import shutil
from pathlib import Path

import pytest

from veriloop import route_c
from veriloop.llm import ScriptedClient

needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)
BASE = "a_onehot: assert property (@(posedge clk) disable iff (!rst_n) $onehot0(grant));\n"
GOOD = "a_c_r4_wc: assert property (@(posedge clk) disable iff (!rst_n) $past(req) != 4'd0 |-> grant != 4'd0);\n"


def _fake_source(tmp_path: Path) -> Path:
    src = tmp_path / "src"
    src.mkdir()
    props = src / "s0.props"
    props.write_text(BASE, encoding="utf-8")
    bad = src / "s1.props"
    bad.write_text(BASE, encoding="utf-8")
    heldout = {"killed": 1, "valid": 12, "rate": 1 / 12, "ci95": [0, 0.3]}
    samples = [
        {
            "model": "fake:m",
            "sample": "0",
            "route": "plain",
            "gen": {"status": "OK", "props_file": str(props)},
            "heldout": heldout,
        },
        {
            "model": "fake:m",
            "sample": "0+feedback",
            "route": "feedback",
            "gen": {"status": "OK"},
            "heldout": {"killed": 2, "valid": 12, "rate": 1 / 6, "ci95": [0, 0.4]},
        },
        {
            "model": "fake:m",
            "sample": "1",
            "route": "plain",
            "gen": {"status": "TRUNCATED", "props_file": ""},
        },  # not refined
    ]
    (src / "results.json").write_text(
        json.dumps(
            {"grammar": "v4", "spec_file": "spec.md", "arm": "E0b", "sva": {"rr_arbiter": {"samples": samples}}}
        ),
        encoding="utf-8",
    )
    return src


@needs_tools
def test_driver_refines_ok_samples_scores_a_and_c_and_reports_route_b_beside_them(tmp_path, monkeypatch):
    src = _fake_source(tmp_path)
    monkeypatch.setattr(
        route_c, "_client", lambda spec, cassette, *a: ScriptedClient([f"```sva\n{GOOD}```"], label="scripted:fake")
    )
    monkeypatch.setattr(route_c, "_results_dir", lambda kind: (tmp_path / kind).mkdir() or (tmp_path / kind))
    out = route_c.run_route_c(src, rounds=1, batch=3, arm="C0b")
    res = json.loads((out / "results.json").read_text())
    assert len(res["samples"]) == 1  # only the OK route-A sample is refined
    r = res["samples"][0]
    assert r["route_b_heldout"]["killed"] == 2  # route B of the same first answer, reported beside it
    assert r["heldout_route_c"]["killed"] >= r["heldout_route_a"]["killed"]
    assert r["route_c"]["rounds"][0]["proven"] == 1
    assert set(r["route_c"]["dev_killed_end"]) > set(r["route_c"]["dev_killed_start"])
    rep = (out / "report.md").read_text()
    assert "Reference-informed" in rep and "Route C held-out" in rep and "s0" in rep
    # resume: the finished sample is not refined again (a client call would fail the test)
    monkeypatch.setattr(route_c, "_client", lambda *a: (_ for _ in ()).throw(AssertionError("refined again")))
    route_c.run_route_c(src, rounds=1, batch=3, arm="C0b", resume=out)
