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
needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)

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
    port_changed = reference.replace(
        "input  logic                     rd_en,", "input  logic                     rd_en, input logic extra,"
    )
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
    c = ChatClient(
        "groq", base_url="http://127.0.0.1:9", cassette=tmp_path / "c.jsonl", max_retries=1, timeout_s=2, outage_max_s=0
    )  # guard off: this tests the plain error path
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
    assert fb["outcomes"] == {"a_r5_wrong": "recovered"} and fb["route_b_status"] == "complete"
    assert sorted(fb["kept_asserts"]) == ["a_r5_wrong", "a_r6_full"]
    assert "a_r5_wrong" in Path(fb["props_file"]).read_text()
    assert "a_r5_wrong" not in Path(r.props_file).read_text()
    prompt = client.calls[1][-1]["content"]
    assert "Counterexample" in prompt and "cycle |" in prompt  # a real port-value table
    for leak in ("always_ff", "wptr", "mem["):
        assert leak not in prompt, leak


class _RefusesFeedback(ScriptedClient):
    """Answers the first request, then the provider refuses every feedback request (like a revoked key)."""

    def complete(self, messages, *, temperature=0.2, max_tokens=4000, purpose=""):
        if purpose.startswith("sva_feedback"):
            self.calls.append([dict(m) for m in messages])
            raise ProviderError("AUTH", "HTTP 401: invalid key", 401)
        return super().complete(messages, temperature=temperature, max_tokens=max_tokens, purpose=purpose)


@needs_tools
def test_feedback_provider_error_is_infra_not_a_model_failure(tmp_path):
    client = _RefusesFeedback([FB_FIRST])
    r = generate_sva(load_design(FIFO), client, feedback_rounds=2, run_dir=tmp_path / "g")
    assert r.status == "OK" and r.kept_asserts == ["a_r6_full"]  # route A unaffected
    fb = r.feedback
    assert fb["outcomes"] == {"a_r5_wrong": "infra"}
    assert fb["by_outcome"]["still_failing"] == [] and fb["route_b_status"] == "all_infra"
    assert len(client.calls) >= 2  # it really asked, twice


@needs_tools
def test_feedback_reply_with_a_repeated_label_keeps_the_first(tmp_path):
    """Gemma uart_tx s1 (campaign 1113-204019) repeated a label in a feedback reply; the
    property compiler refused the batch and the whole sample, route A included, was lost."""
    dup = (
        "```sva\n"
        "a_r5_wrong: assert property (@(posedge clk) disable iff (!rst_n) rd_en && !empty && !wr_en && count == 1 |=> empty);\n"
        "a_r5_wrong: assert property (@(posedge clk) disable iff (!rst_n) rd_en |=> empty);\n```"
    )
    r = generate_sva(load_design(FIFO), ScriptedClient([FB_FIRST, dup]), feedback_rounds=1, run_dir=tmp_path / "g")
    assert r.status == "OK"
    assert r.feedback["outcomes"] == {"a_r5_wrong": "recovered"}
    assert r.feedback["rounds"][0]["duplicates_ignored"] == 1


@needs_tools
def test_route_b_crash_keeps_route_a(tmp_path, monkeypatch):
    import veriloop.gen_sva as gs

    def boom(*a, **k):
        raise RuntimeError("bug in route B")

    monkeypatch.setattr(gs, "_feedback_route", boom)
    r = generate_sva(load_design(FIFO), ScriptedClient([FB_FIRST]), feedback_rounds=2, run_dir=tmp_path / "g")
    assert r.status == "OK" and r.kept_asserts == ["a_r6_full"] and r.props_file
    assert r.feedback["route_b_status"] == "crashed" and r.feedback["outcomes"] == {"a_r5_wrong": "infra"}
    assert r.feedback["props_file"] == "" and "bug in route B" in r.feedback["error"]


def test_report_leaves_incomplete_route_b_samples_out_of_the_pooled_rate():
    from veriloop.campaign import render_campaign

    def gen(fb):
        return {
            "status": "OK",
            "proposed": 2,
            "gate_rejected_first": 0,
            "gate_fixed": 0,
            "golden_failed": [],
            "vacuous": [],
            "kept_asserts": ["x"],
            "gate_dropped": [],
            "uncovered_requirements": [],
            "feedback": fb,
        }

    ok_fb = _fb([{"round": 1, "batch": 1, "sent": ["a"], "returned": ["a"], "fixed": ["a"]}], still=[], recovered=["a"])
    infra_fb = _fb([{"round": 1, "batch": 1, "sent": ["a"], "error": "AUTH: HTTP 401"}], still=["a"])
    h = {"killed": 3, "valid": 4}
    rep = {
        "models": ["m"],
        "samples": 2,
        "repair": {},
        "infra_errors": [],
        "sva": {
            "d": {
                "reference": h,
                "tb": h,
                "samples": [
                    {"model": "m", "sample": "0+feedback", "route": "feedback", "gen": gen(ok_fb), "heldout": h},
                    {
                        "model": "m",
                        "sample": "1+feedback",
                        "route": "feedback",
                        "gen": gen(infra_fb),
                        "heldout": {"killed": 0, "valid": 4},
                    },
                ],
            }
        },
    }
    md = render_campaign(rep)
    pooled = next(l for l in md.splitlines() if l.startswith("| d | m (+feedback)"))
    assert "3/4" in pooled and "s1 (all_infra)" in pooled
    assert "| d | m | 1+feedback | 1 | 0 | 0 | 0 | 1 | 0 | all_infra |" in md


def test_report_shows_partial_infra_samples_as_lower_bounds_never_pooled():
    from veriloop.campaign import render_campaign

    def gen(fb):
        return {
            "status": "OK",
            "proposed": 2,
            "gate_rejected_first": 0,
            "gate_fixed": 0,
            "golden_failed": [],
            "vacuous": [],
            "kept_asserts": ["x"],
            "gate_dropped": [],
            "uncovered_requirements": [],
            "feedback": fb,
        }

    ok_fb = _fb([{"round": 1, "batch": 1, "sent": ["a"], "returned": ["a"], "fixed": ["a"]}], still=[], recovered=["a"])
    part_fb = _fb(
        [
            {"round": 1, "batch": 1, "sent": ["a"], "returned": ["a"], "fixed": ["a"]},
            {"round": 1, "batch": 2, "sent": ["b"], "error": "REQUEST_TOO_LARGE: HTTP 413"},
        ],
        still=["b"],
        recovered=["a"],
    )
    rep = {
        "models": ["m"],
        "samples": 2,
        "repair": {},
        "infra_errors": [],
        "sva": {
            "d": {
                "reference": {"killed": 4, "valid": 4},
                "tb": {"killed": 4, "valid": 4},
                "samples": [
                    {
                        "model": "m",
                        "sample": "0+feedback",
                        "route": "feedback",
                        "gen": gen(ok_fb),
                        "heldout": {"killed": 3, "valid": 4},
                    },
                    {
                        "model": "m",
                        "sample": "1+feedback",
                        "route": "feedback",
                        "gen": gen(part_fb),
                        "heldout": {"killed": 2, "valid": 4},
                    },
                ],
            }
        },
    }
    md = render_campaign(rep).splitlines()
    pooled = next(l for l in md if l.startswith("| d | m (+feedback) |"))
    assert "3/4" in pooled and "| 1 |" in pooled  # only the complete sample is pooled
    lower = next(l for l in md if l.startswith("| d | m (+feedback), s1 |"))
    assert "lower bound 2/4" in lower and "1 feedback request(s) lost" in lower and "not pooled" in lower


def test_set_aside_keeps_its_reason():
    from veriloop.gen_sva import feedback_summary

    s = feedback_summary(
        _fb(
            [
                {
                    "round": 1,
                    "batch": 1,
                    "sent": ["a", "b", "c"],
                    "returned": ["a", "b", "c"],
                    "fixed": [],
                    "set_aside": ["a", "b"],
                    "set_aside_reason": {"a": "bounded", "b": "tool_error"},
                }
            ],
            still=["c"],
        )
    )
    assert s["set_aside_reasons"] == {"a": "bounded", "b": "tool_error"}
    s = feedback_summary(
        _fb([{"round": 1, "batch": 1, "sent": ["a"], "returned": ["a"], "error": "sby crashed"}], still=[])
    )
    assert s["set_aside_reasons"] == {"a": "tool_error"}


def test_golden_pdr_limit_is_generous_and_kill_limit_unchanged():
    from veriloop.formal import GOLDEN_PDR_TIMEOUT, KILL_PDR_TIMEOUT, FormalReport

    assert GOLDEN_PDR_TIMEOUT == 600 and KILL_PDR_TIMEOUT == 600
    r = FormalReport(
        "d",
        "x",
        checks=[
            {
                "name": "p",
                "kind": "assert",
                "job": "j",
                "engine": "abc pdr",
                "limit_s": 120,
                "wall_s": 120.3,
                "status": "TIMEOUT",
            },
            {
                "name": "q",
                "kind": "assert",
                "job": "j",
                "engine": "z3",
                "limit_s": 300,
                "wall_s": 151.0,
                "status": "PASS",
            },
            {
                "name": "r",
                "kind": "assert",
                "job": "j",
                "engine": "z3",
                "limit_s": 300,
                "wall_s": 20.0,
                "status": "PASS",
            },
        ],
    )
    assert [c["name"] for c in r.near_limit()] == ["p", "q"]


def test_pdr_job_cut_off_by_its_time_limit_is_detected(tmp_path):
    from veriloop.campaign import _pdr_timed_out

    gf = tmp_path / "golden_formal"
    (gf / "assert_a_pdr" / "sby").mkdir(parents=True)  # killed: no sby.log written
    (gf / "assert_b_pdr" / "sby").mkdir(parents=True)
    (gf / "assert_b_pdr" / "sby" / "sby.log").write_text("DONE (PASS, rc=0)")
    assert _pdr_timed_out(str(tmp_path)) == {"a"}


def test_route_a_replay_report_does_not_claim_kill_rates_were_carried_over():
    from veriloop.campaign import render_campaign

    rep = {
        "models": ["m"],
        "samples": 1,
        "repair": {},
        "infra_errors": [],
        "sva": {},
        "rescored_from": "x",
        "route_a_replay": True,
        "replayed": [],
        "changes": [],
    }
    md = render_campaign(rep)
    assert "carried over" not in md and "three reasons" in md


def _fb(rounds, still, recovered=()):
    return {"rounds": rounds, "still_failing": list(still), "recovered": list(recovered)}


def test_feedback_outcomes_keep_dropped_properties_apart():
    """Round logs shaped like campaign 1113-204019 (old log format, no 'set_aside' key)."""
    from veriloop.gen_sva import feedback_summary

    # every correction gate-rejected (rr_arbiter gpt-oss s0): the old code reported 0 still failing
    s = feedback_summary(
        _fb(
            [
                {
                    "round": 1,
                    "batch": 1,
                    "sent": ["a", "b"],
                    "returned": [],
                    "gate_rejected": ["unknown name 'or'", "unknown name 'or'"],
                }
            ],
            still=[],
        )
    )
    by = s["by_outcome"]
    assert by["dropped"] == ["a", "b"] and by["still_failing"] == [] and by["infra"] == []
    # failing for two rounds, then nothing returned in round 3 (gpt-oss s2)
    s = feedback_summary(
        _fb(
            [{"round": r, "batch": 1, "sent": ["a"], "returned": ["a"], "fixed": []} for r in (1, 2)]
            + [{"round": 3, "batch": 1, "sent": ["a"], "returned": [], "gate_rejected": []}],
            still=[],
        )
    )
    assert s["outcomes"] == {"a": "dropped"}
    # partial reply: one returned but neither failed nor fixed (bounded), four gate-rejected,
    # another batch fixed in round 2 (gemma s2)
    s = feedback_summary(
        _fb(
            [
                {"round": 1, "batch": 1, "sent": ["x", "p0", "p1"], "returned": ["x"], "fixed": []},
                {"round": 1, "batch": 2, "sent": ["n0"], "returned": ["n0"], "fixed": []},
                {"round": 2, "batch": 1, "sent": ["n0"], "returned": ["n0"], "fixed": ["n0"]},
            ],
            still=[],
            recovered=["n0"],
        )
    )
    assert s["outcomes"] == {"x": "set_aside", "p0": "dropped", "p1": "dropped", "n0": "recovered"}
    assert sorted(s["by_outcome"]["dropped"]) == ["p0", "p1"] and s["route_b_status"] == "complete"


def test_feedback_outcomes_never_count_provider_errors_against_the_model():
    from veriloop.gen_sva import feedback_summary

    auth = "AUTH: HTTP 401: invalid key"
    # every request refused (uart_tx gpt-oss s1): the old code reported all of them as contradicting
    s = feedback_summary(
        _fb([{"round": r, "batch": 1, "sent": ["a", "b"], "error": auth} for r in (1, 2, 3)], still=["a", "b"])
    )
    assert s["by_outcome"]["infra"] == ["a", "b"] and s["by_outcome"]["still_failing"] == []
    assert s["route_b_status"] == "all_infra"
    # a 413 on one batch, a genuine failure in the other, then the 413 batch gets through and fails
    s = feedback_summary(
        _fb(
            [
                {"round": 1, "batch": 1, "sent": ["a"], "returned": ["a"], "fixed": []},
                {"round": 1, "batch": 2, "sent": ["b", "c"], "error": "REQUEST_TOO_LARGE: HTTP 413"},
                {"round": 2, "batch": 1, "sent": ["a", "b"], "returned": ["a", "b"], "fixed": []},
                {"round": 2, "batch": 2, "sent": ["c"], "error": "REQUEST_TOO_LARGE: HTTP 413"},
            ],
            still=["a", "b", "c"],
        )
    )
    assert s["outcomes"] == {"a": "still_failing", "b": "still_failing", "c": "infra"}
    assert s["route_b_status"] == "partial_infra"
    # formal tool error on the corrections: set aside, not a model failure
    s = feedback_summary(
        _fb([{"round": 1, "batch": 1, "sent": ["a"], "returned": ["a"], "error": "sby crashed"}], still=[])
    )
    assert s["outcomes"] == {"a": "set_aside"}


def test_feedback_outcomes_new_log_format_marks_set_aside_explicitly():
    from veriloop.gen_sva import feedback_summary

    s = feedback_summary(
        _fb(
            [
                {
                    "round": 1,
                    "batch": 1,
                    "sent": ["a", "b", "c"],
                    "returned": ["a", "b", "c"],
                    "fixed": ["a"],
                    "set_aside": ["b"],
                }
            ],
            still=["c"],
            recovered=["a"],
        )
    )
    assert s["outcomes"] == {"a": "recovered", "b": "set_aside", "c": "still_failing"}


def test_connection_reset_is_a_retryable_network_error(monkeypatch, tmp_path):
    import veriloop.llm as llm

    calls = {"n": 0}

    def boom(*a, **k):
        calls["n"] += 1
        raise ConnectionResetError(10054, "An existing connection was forcibly closed by the remote host")

    monkeypatch.setattr(llm.urllib.request, "urlopen", boom)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-x")
    c = ChatClient("nvidia", "some/model", cassette=tmp_path / "c.jsonl", max_retries=3, outage_max_s=0)  # guard off
    assert c.timeout_s == 600
    with pytest.raises(ProviderError) as e:
        c.complete([{"role": "user", "content": "hi"}])
    assert e.value.code == "NETWORK" and calls["n"] == 3  # retried, then a typed error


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


@needs_tools
def test_campaign_arm_label_grammar_prompt_version_and_dev_check_are_recorded(tmp_path, monkeypatch):
    import json as _json

    import veriloop.campaign as campaign

    good = (
        "```sva\nhelper last_wr [DATA_W-1:0] = wr_data when wr_en && !full;\n"
        "a_r6_full: assert property (@(posedge clk) disable iff (!rst_n) full == (count == DEPTH));\n"
        "a_x_rng: assert property (@(posedge clk) disable iff (!rst_n) wr_en && !full |-> ##[1:3] !empty || count != 0);\n```"
    )
    monkeypatch.setattr(campaign, "_client", lambda spec, cassette: ScriptedClient([good], label="scripted:ok"))
    monkeypatch.setattr(campaign, "_results_dir", lambda kind: (tmp_path / kind).mkdir() or (tmp_path / kind))
    out = campaign.run_campaign(["ok:model"], ["fifo"], samples=1, do_repair=False, grammar="v5", arm="E1")
    res = _json.loads((out / "results.json").read_text())
    assert (res["arm"], res["grammar"], res["prompt_version"], res["spec_file"], res["mode"]) == (
        "E1",
        "v5",
        "v5",
        "spec.md",
        "whole",
    )
    e = res["sva"]["fifo"]["samples"][0]
    assert e["gen"]["grammar"] == "v5" and e["gen"]["prompt_version"] == "v5" and "a_x_rng" in e["gen"]["kept_asserts"]
    assert "killed" in e["dev"] and e["heldout"]["killed"] >= 0  # E4: the dev-split consistency check
    assert "Arm: **E1**; grammar v5, prompt v5" in (out / "report.md").read_text()
    with pytest.raises(ValueError, match="grammar v5"):
        campaign.run_campaign(["ok:model"], ["fifo"], samples=1, do_repair=False, grammar="v5", feedback=1)
