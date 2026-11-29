"""Route-A replay rule for gate-fix rounds, and kill-mode timing summaries (2026-11-14 11:35 review)."""

import json

import pytest

from veriloop.campaign import _RouteAReplay, rejected_labels
from veriloop.llm import ProviderError, _request_key
from veriloop.qualify import timing_summary


def _fix_msgs(items, msg="Error: bad"):
    errs = "\n\n".join(f"Property:\n{it}\n{msg}" for it in items)
    return [{"role": "system", "content": "s"}, {"role": "user", "content": f"Fix these.\n\n{errs}"}]


A = "a_1: assert property (@(posedge clk) x |-> y);"
B = "b_2: assert property (@(posedge clk) x |-> ##1 y || ##2 y);"


def _cassette(tmp_path, msgs):
    e = {
        "key": _request_key(msgs, "m", 0.3, 4000),
        "purpose": "sva_fix_1",
        "model": "m",
        "ok": True,
        "text": "```sva\nfixed\n```",
        "request": {"messages": msgs},
    }
    p = tmp_path / "c.jsonl"
    p.write_text(json.dumps(e) + "\n")
    return p


def test_rejected_labels_reads_fix_requests():
    assert rejected_labels(_fix_msgs(["// note\n" + A, B])[-1]["content"]) == ["a_1", "b_2"]


def test_exact_request_uses_the_recording(tmp_path):
    msgs = _fix_msgs([A])
    c = _RouteAReplay(_cassette(tmp_path, msgs))
    assert c.complete(msgs, temperature=0.3, purpose="sva_fix_1").text.startswith("```sva")
    assert c.rounds == [{"round": "sva_fix_1", "case": "exact", "rejected": ["a_1"]}]


def test_same_rejected_set_with_new_message_text_reuses_the_answer(tmp_path):
    c = _RouteAReplay(_cassette(tmp_path, _fix_msgs([A], "Error: old wording")))
    assert c.complete(_fix_msgs([A], "Error: new wording"), temperature=0.3, purpose="sva_fix_1").text
    assert c.rounds[0]["case"] == "same_set"


def test_different_rejected_set_uses_no_recorded_answer(tmp_path):
    c = _RouteAReplay(_cassette(tmp_path, _fix_msgs([A])))
    with pytest.raises(ProviderError):
        c.complete(_fix_msgs([A, B]), temperature=0.3, purpose="sva_fix_1")
    assert c.rounds[0]["case"] == "set_differs" and c.rounds[0]["new_only"] == ["b_2"]


def test_no_recorded_fix_round(tmp_path):
    c = _RouteAReplay(_cassette(tmp_path, _fix_msgs([A])))
    with pytest.raises(ProviderError):
        c.complete(_fix_msgs([B]), temperature=0.3, purpose="sva_fix_2")
    assert c.rounds[0]["case"] == "no_recording" and c.rounds[0]["new_only"] == ["b_2"]


def test_timing_summary_flags_survivals_after_a_pdr_fallback():
    def det(outcome, near=(), cut=()):
        return {
            "outcome": outcome,
            "timing": {"checks": 3, "max_wall_s": 130.0, "near_limit": list(near), "pdr_fell_back": list(cut)},
        }

    rows = [
        {"id": "M1", "detectors": {"tb": {"outcome": "KILLED"}, "p": det("SURVIVED", ["a"], ["a"])}},
        {"id": "M2", "detectors": {"tb": {"outcome": "KILLED"}, "p": det("KILLED", ["b"], ["b"])}},
        {"id": "M3", "detectors": {"tb": {"outcome": "SURVIVED"}, "p": det("SURVIVED")}},
    ]
    t = timing_summary(rows, ["tb", "p"])
    assert "tb" not in t  # simulation detectors have no formal timing
    assert t["p"]["near_limit_checks"] == 2 and t["p"]["pdr_fell_back"] == 2
    assert t["p"]["survived_after_fallback"] == ["M1"]
