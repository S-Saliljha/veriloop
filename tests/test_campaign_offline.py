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
needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)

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


@needs_tools
def test_resume_retry_failed_regenerates_only_infra_failures(tmp_path, monkeypatch):
    """Sample 1 hits a provider error; --retry-failed regenerates only it, rescores
    the design, archives the failed checkpoint and keeps its error record."""
    import json

    script = {}  # sample-call order -> answers for that client
    calls = []

    def fake_client(spec, cassette):
        answers = script.get(len(calls), [])
        calls.append(spec)
        return ScriptedClient(list(answers), label="scripted:sva")  # no answers -> REPLAY_MISS (ProviderError)

    kill_matrix_runs = []
    real_km = campaign.run_kill_matrix

    def counting_km(*a, **k):
        kill_matrix_runs.append(1)
        return real_km(*a, **k)

    monkeypatch.setattr(campaign, "_client", fake_client)
    monkeypatch.setattr(campaign, "run_kill_matrix", counting_km)
    monkeypatch.setattr(campaign, "ROOT", ROOT)
    monkeypatch.setattr(campaign, "_results_dir", lambda kind: (tmp_path / kind).mkdir() or (tmp_path / kind))

    # 1st run: sample 0 answers, sample 1 gets a provider error
    script.update({0: [SVA]})
    out = campaign.run_campaign(["fake:model"], ["fifo"], samples=2, do_repair=False)
    res = json.loads((out / "results.json").read_text())
    assert [e["gen"]["status"] for e in res["sva"]["fifo"]["samples"]] == ["OK", "PROVIDER_ERROR"]
    assert len(res["infra_errors"]) == 1 and res["infra_errors"][0]["sample"] == 1
    first_error = res["infra_errors"][0]

    with pytest.raises(ValueError):
        campaign.run_campaign(["fake:model"], ["fifo"], samples=2, do_repair=False, retry_failed=True)

    # plain resume: the design is finished, so nothing is regenerated or rescored
    calls.clear()
    kill_matrix_runs.clear()
    script.clear()
    campaign.run_campaign(["fake:model"], ["fifo"], samples=2, do_repair=False, resume=out)
    assert calls == [] and kill_matrix_runs == []

    # retry: only sample 1 is regenerated, and the design is rescored once
    calls.clear()
    kill_matrix_runs.clear()
    script.update({0: [SVA]})
    campaign.run_campaign(["fake:model"], ["fifo"], samples=2, do_repair=False, resume=out, retry_failed=True)
    assert (
        len(calls) == 1 and len(kill_matrix_runs) == 2
    )  # rescored once: a held-out matrix and the E4 dev-split matrix
    res = json.loads((out / "results.json").read_text())
    samples = res["sva"]["fifo"]["samples"]
    assert [e["gen"]["status"] for e in samples] == ["OK", "OK"]
    assert all("heldout" in e for e in samples)
    assert res["infra_errors"] == [first_error]  # old record kept, nothing new failed
    gens = out / "gens"
    assert (gens / "fifo__fake_model__s1.failed1.json").exists()
    assert json.loads((gens / "fifo__fake_model__s1.failed1.json").read_text())["status"] == "PROVIDER_ERROR"
    assert "PROVIDER_ERROR" not in (out / "report.md").read_text().split("## Infrastructure")[0]

    # retry again with nothing failed: no calls, no rescoring
    calls.clear()
    kill_matrix_runs.clear()
    campaign.run_campaign(["fake:model"], ["fifo"], samples=2, do_repair=False, resume=out, retry_failed=True)
    assert calls == [] and kill_matrix_runs == []

    # resuming with different settings is refused
    with pytest.raises(ValueError):
        campaign.run_campaign(["fake:model"], ["fifo"], samples=3, do_repair=False, resume=out)


def test_route_a_replay_reasks_only_unanswerable_fix_rounds(tmp_path):
    """With a live client, a fix round whose rejected set differs from the recording is asked live; others replay."""
    import json as _json
    from veriloop.campaign import _RouteAReplay
    from veriloop.llm import ScriptedClient, _request_key

    msgs = [{"role": "user", "content": "x"}]
    old_req = "Property:\na1: assert property (x);\nError: bad\n"
    entry = {
        "ok": True,
        "key": "k",
        "model": "m",
        "purpose": "sva_fix_1",
        "text": "OLD",
        "usage": {},
        "request": {"messages": [{"role": "user", "content": old_req}]},
    }
    cas = tmp_path / "c.jsonl"
    cas.write_text(_json.dumps(entry) + "\n", encoding="utf-8")
    live = ScriptedClient(["NEW"])
    rp = _RouteAReplay(cas, live=live)
    new_req = "Property:\na1: assert property (x);\nError: bad\nProperty:\nb2: assert property (y);\nError: worse\n"
    got = rp.complete([{"role": "user", "content": new_req}], purpose="sva_fix_1")
    assert got.text == "NEW" and rp.rounds[-1]["case"].startswith("reasked")
    assert len(live.calls) == 1
    # without a live client the same round is a replay miss
    rp2 = _RouteAReplay(cas)
    import pytest
    from veriloop.llm import ProviderError

    with pytest.raises(ProviderError):
        rp2.complete([{"role": "user", "content": new_req}], purpose="sva_fix_1")
