"""Route-D driver (V3_SPEC D5/R2): refine finished samples, score route A and route D on held-out and dev, pool sources."""

import json
import shutil
from pathlib import Path

import pytest

from veriloop import route_d_driver
from veriloop.llm import ScriptedClient

needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)
ONEHOT = "a_onehot: assert property (@(posedge clk) disable iff (!rst_n) $onehot0(grant));"
WRONG = "a_r4_req: assert property (@(posedge clk) disable iff (!rst_n) $past(req) != 4'b0000 |=> |grant);"
GOOD = WRONG.replace("|=>", "|->")


def _fake_source(tmp_path: Path, name: str) -> Path:
    src = tmp_path / name
    run = src / "run"
    run.mkdir(parents=True)
    (run / "gated.props").write_text(f"{ONEHOT}\n\n{WRONG}\n", encoding="utf-8")
    kept = src / "final.props"
    kept.write_text(ONEHOT + "\n", encoding="utf-8")  # route A: the wrong property was golden-failed and dropped
    samples = [
        {
            "model": "fake:m",
            "sample": "0",
            "route": "plain",
            "gen": {
                "status": "OK",
                "props_file": str(kept),
                "run_dir": str(run),
                "grammar": "v5",
                "spec_file": "spec_v2.md",
            },
        },
        {"model": "fake:m", "sample": "1", "route": "plain", "gen": {"status": "TRUNCATED", "props_file": ""}},
    ]
    (src / "results.json").write_text(
        json.dumps(
            {"grammar": "v5", "spec_file": "spec_v2.md", "arm": name, "sva": {"rr_arbiter": {"samples": samples}}}
        ),
        encoding="utf-8",
    )
    return src


def test_sample_numbers_continue_across_sources(tmp_path):
    a, b = _fake_source(tmp_path, "E2"), _fake_source(tmp_path, "E2more")
    items = route_d_driver.source_samples([a, b], None, None)
    assert [(i["source"], i["source_sample"], i["sample"]) for i in items] == [("E2", 0, 0), ("E2more", 0, 2)]


@needs_tools
def test_driver_scores_route_a_and_route_d_and_resumes(tmp_path, monkeypatch):
    src = _fake_source(tmp_path, "E2")
    monkeypatch.setattr(
        route_d_driver,
        "_client",
        lambda spec, cassette, *a: ScriptedClient([f"```sva\n{GOOD}\n```"], label="scripted:fake"),
    )
    monkeypatch.setattr(route_d_driver, "_results_dir", lambda kind: (tmp_path / kind).mkdir() or (tmp_path / kind))
    out = route_d_driver.run_route_d([src], rounds=2, arm="Dtest")
    res = json.loads((out / "results.json").read_text())
    r = res["samples"][0]
    assert len(res["samples"]) == 1
    rd = r["route_d"]
    assert rd["rounds"][0]["failing"] == ["a_r4_req"] and rd["rounds"][0]["replaced"] == ["a_r4_req"]
    assert sorted(rd["kept_asserts"]) == ["a_onehot", "a_r4_req"] and rd["examples_failing_end"] == []
    assert r["heldout_examples"]["killed"] >= r["heldout_route_a"]["killed"]
    assert r["dev_examples"]["killed"] >= r["dev_route_a"]["killed"]
    assert "kill_matrix_dev" in res["designs"]["rr_arbiter"]
    rep = (out / "report.md").read_text()
    assert "Leak-free" in rep and "Route D held-out" in rep
    monkeypatch.setattr(route_d_driver, "_client", lambda *a: (_ for _ in ()).throw(AssertionError("refined again")))
    route_d_driver.run_route_d([src], rounds=2, arm="Dtest", resume=out)


def test_driver_refuses_other_grammar_or_spec(tmp_path):
    src = _fake_source(tmp_path, "E2")
    r = json.loads((src / "results.json").read_text())
    r["spec_file"] = "spec.md"
    (src / "results.json").write_text(json.dumps(r), encoding="utf-8")
    with pytest.raises(ValueError):
        route_d_driver.run_route_d([src])
