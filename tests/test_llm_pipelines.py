"""Offline tests of the LLM pipelines with a scripted fake model.

The scripted answers are hand-written to exercise each branch of the pipeline
(gate rejection and fix, golden failure, vacuity, guard rejection, visible
failure, correct repair).  They are test fixtures, never results.
"""
import json
import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.gen_sva import generate_sva
from veriloop.llm import ChatClient, ProviderError, ReplayClient, ScriptedClient
from veriloop.repair import repair_case

ROOT = Path(__file__).resolve().parent.parent
FIFO = ROOT / "designs" / "fifo"
needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")),
                                 reason="needs Icarus and SymbiYosys")

FIRST = """Here you go.
```sva
a_full_def: assert property (@(posedge clk) disable iff (!rst_n) full == (count == DEPTH));
a_uses_internal: assert property (@(posedge clk) disable iff (!rst_n) cnt <= DEPTH);
a_wrong: assert property (@(posedge clk) disable iff (!rst_n) rd_en |=> empty);
a_vacuous: assert property (@(posedge clk) disable iff (!rst_n) full && empty |-> wr_en);
c_full: cover property (@(posedge clk) disable iff (!rst_n) full);
```"""
FIX = """```sva
a_uses_internal: assert property (@(posedge clk) disable iff (!rst_n) count <= DEPTH);
```"""


@needs_tools
def test_generate_sva_pipeline_sorts_every_case(tmp_path):
    client = ScriptedClient([FIRST, FIX])
    r = generate_sva(load_design(FIFO), client, run_dir=tmp_path / "g")
    assert r.status == "OK", r
    assert r.proposed == 5 and r.gate_rejected_first == 1 and r.gate_fixed == 1
    assert sorted(r.kept_asserts) == ["a_full_def", "a_uses_internal"]
    assert r.golden_failed == ["a_wrong"]
    assert r.vacuous == ["a_vacuous"]
    assert r.kept_covers == ["c_full"]
    # the fix prompt contained only the gate's error, never RTL or formal results
    fix_prompt = client.calls[1][-1]["content"]
    assert "cnt" in fix_prompt and "unknown name" in fix_prompt and "module fifo" not in fix_prompt


@needs_tools
def test_prompt_never_contains_rtl_or_testbench(tmp_path):
    client = ScriptedClient(["```sva\nc_full: cover property (@(posedge clk) disable iff (!rst_n) full);\n```"])
    generate_sva(load_design(FIFO), client, run_dir=tmp_path / "g")
    prompt = json.dumps(client.calls[0])
    for leak in ("always_ff", "wptr", "rptr", "fifo_tb", "mem["):
        assert leak not in prompt, leak


def _code(text):
    return f"Fixed:\n```systemverilog\n{text}\n```"


@needs_tools
def test_repair_loop_guard_then_visible_fail_then_correct(tmp_path):
    design = load_design(FIFO)
    buggy = FIFO / "mutants" / "m5_data_inverted.sv"
    reference = (FIFO / "rtl" / "fifo.sv").read_text()
    port_changed = reference.replace("input  logic                     rd_en,",
                                     "input  logic                     rd_en, input logic extra,")
    client = ScriptedClient([_code(port_changed), _code(buggy.read_text()), _code(reference)])
    r = repair_case(design, buggy, client, tmp_path / "rep", attempts=3)
    outcomes = [a.outcome for a in r.attempts]
    assert outcomes == ["GUARD", "VISIBLE_FAIL", "CORRECT"], r.attempts
    assert r.final == "CORRECT" and r.solved_at == 3
    assert "a_write_empty_visible" in r.evidence_props_failed
    evidence = (tmp_path / "rep" / "evidence.txt").read_text()
    assert "Counterexample" in evidence


def test_provider_errors_are_typed_and_never_leak_the_key(monkeypatch, tmp_path):
    monkeypatch.setenv("GROQ_API_KEY", "sk-secret-123")
    c = ChatClient("groq", base_url="http://127.0.0.1:9", cassette=tmp_path / "c.jsonl", max_retries=1, timeout_s=2)
    with pytest.raises(ProviderError) as e:
        c.complete([{"role": "user", "content": "hi"}])
    assert e.value.code == "NETWORK"
    assert "sk-secret-123" not in (tmp_path / "c.jsonl").read_text()


def test_missing_key_is_auth_error(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ProviderError) as e:
        ChatClient("groq").complete([{"role": "user", "content": "hi"}])
    assert e.value.code == "AUTH"


def test_replay_client_answers_from_cassette(tmp_path):
    from veriloop.llm import _request_key
    msgs = [{"role": "user", "content": "x"}]
    entry = {"key": _request_key(msgs, "m1", 0.2, 4000), "model": "m1", "text": "hello", "ok": True}
    (tmp_path / "c.jsonl").write_text(json.dumps(entry) + "\n")
    r = ReplayClient(tmp_path / "c.jsonl")
    assert r.complete(msgs).text == "hello"
    with pytest.raises(ProviderError):
        r.complete(msgs)


FB_FIRST = """```sva
a_r6_full: assert property (@(posedge clk) disable iff (!rst_n) full == (count == DEPTH));
a_r5_wrong: assert property (@(posedge clk) disable iff (!rst_n) rd_en |=> empty);
```"""
FB_FIX = """```sva
a_r5_wrong: assert property (@(posedge clk) disable iff (!rst_n) rd_en && !empty && !wr_en && count == 1 |=> empty);
```"""


@needs_tools
def test_feedback_route_repairs_from_counterexample(tmp_path):
    client = ScriptedClient([FB_FIRST, FB_FIX])
    r = generate_sva(load_design(FIFO), client, feedback_rounds=2, run_dir=tmp_path / "g")
    # route A is untouched by the feedback
    assert r.kept_asserts == ["a_r6_full"] and r.golden_failed == ["a_r5_wrong"]
    fb = r.feedback
    assert fb["recovered"] == ["a_r5_wrong"] and fb["still_failing"] == []
    assert sorted(fb["kept_asserts"]) == ["a_r5_wrong", "a_r6_full"]
    assert "a_r5_wrong" in Path(fb["props_file"]).read_text()
    assert "a_r5_wrong" not in Path(r.props_file).read_text()
    prompt = client.calls[1][-1]["content"]
    assert "Counterexample" in prompt and "cycle |" in prompt      # a real port-value table
    for leak in ("always_ff", "wptr", "mem["):
        assert leak not in prompt, leak


def test_connection_reset_is_a_retryable_network_error(monkeypatch, tmp_path):
    import veriloop.llm as llm
    calls = {"n": 0}

    def boom(*a, **k):
        calls["n"] += 1
        raise ConnectionResetError(10054, "An existing connection was forcibly closed by the remote host")

    monkeypatch.setattr(llm.urllib.request, "urlopen", boom)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-x")
    c = ChatClient("nvidia", "some/model", cassette=tmp_path / "c.jsonl", max_retries=3)
    assert c.timeout_s == 600
    with pytest.raises(ProviderError) as e:
        c.complete([{"role": "user", "content": "hi"}])
    assert e.value.code == "NETWORK" and calls["n"] == 3      # retried, then a typed error


@needs_tools
def test_campaign_survives_a_crashing_model_and_resumes(tmp_path, monkeypatch):
    import veriloop.campaign as campaign

    class Exploding:
        label = "boom:model"
        model = "model"

        def complete(self, *a, **k):
            raise ConnectionResetError("reset")

    good = ["```sva\na_r6_full: assert property (@(posedge clk) disable iff (!rst_n) full == (count == DEPTH));\n```"]

    def fake_client(spec, cassette):
        return Exploding() if spec.startswith("boom") else ScriptedClient(list(good), label="scripted:ok")

    monkeypatch.setattr(campaign, "_client", fake_client)
    monkeypatch.setattr(campaign, "_results_dir", lambda kind: (tmp_path / kind).mkdir() or (tmp_path / kind))
    out = campaign.run_campaign(["boom:model", "ok:model"], ["fifo"], samples=1, do_repair=False)
    res = __import__("json").loads((out / "results.json").read_text())
    assert res["infra_errors"] and res["infra_errors"][0]["model"] == "boom:model"
    assert "Infrastructure errors" in (out / "report.md").read_text()
    ok = [e for e in res["sva"]["fifo"]["samples"] if e["model"] == "ok:model"][0]
    assert ok["heldout"]["killed"] > 0
    # resume: nothing is regenerated (a client call would fail the test)
    monkeypatch.setattr(campaign, "_client", lambda *a: (_ for _ in ()).throw(AssertionError("regenerated")))
    out2 = campaign.run_campaign(["boom:model", "ok:model"], ["fifo"], samples=1, do_repair=False, resume=out)
    assert out2 == out
