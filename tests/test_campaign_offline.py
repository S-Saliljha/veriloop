"""The full campaign path (generate -> kill matrix -> repair -> report), offline.

A scripted fake model stands in for the API.  This checks the plumbing and the
report, not any model's ability.  Marked slow: it runs real formal checks.
"""
import shutil
from pathlib import Path

import pytest

import veriloop.campaign as campaign
from veriloop.llm import ScriptedClient

ROOT = Path(__file__).resolve().parent.parent
needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")),
                                 reason="needs Icarus and SymbiYosys")

SVA = """```sva
a_full_def: assert property (@(posedge clk) disable iff (!rst_n) full == (count == DEPTH));
a_empty_def: assert property (@(posedge clk) disable iff (!rst_n) empty == (count == 0));
```"""


@needs_tools
def test_campaign_end_to_end_with_scripted_model(tmp_path, monkeypatch):
    reference = (ROOT / "designs" / "fifo" / "rtl" / "fifo.sv").read_text()
    answers = {"sva": [SVA], "repair": [f"```systemverilog\n{reference}\n```"]}

    def fake_client(spec, cassette):
        kind = "repair" if "__repair__" in cassette.name else "sva"
        return ScriptedClient(list(answers[kind]), label=f"scripted:{kind}")

    monkeypatch.setattr(campaign, "_client", fake_client)
    monkeypatch.setattr(campaign, "ROOT", ROOT)
    real_results_dir = campaign._results_dir
    monkeypatch.setattr(campaign, "_results_dir", lambda kind: (tmp_path / kind).mkdir() or (tmp_path / kind))
    out = campaign.run_campaign(["fake:model"], ["fifo"], samples=1, repair_n=1)
    report = (out / "report.md").read_text()
    assert "Generated assertions" in report and "Repairs" in report
    sva = __import__("json").loads((out / "results.json").read_text())["sva"]["fifo"]
    s0 = sva["samples"][0]
    assert s0["gen"]["kept_asserts"] == ["a_full_def", "a_empty_def"]
    # two flag-definition properties catch some, not all, held-out bugs
    assert 0 < s0["heldout"]["killed"] < s0["heldout"]["valid"]
    rep = __import__("json").loads((out / "results.json").read_text())["repair"]["fifo"]
    assert rep[0]["final"] == "CORRECT"
    assert real_results_dir  # keep reference
