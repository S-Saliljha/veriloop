"""A reply cut off by the reply budget is infrastructure (TRUNCATED), never a model failure.

Found 2026-11-15: gpt-oss uart_tx s0 in campaign 1113-204019 hit its 6000-token reply budget
(3107 of them hidden reasoning), was scored 6/25 = 24%, and was pooled as if it were a result.
"""

import json
import shutil
import urllib.request
from pathlib import Path

import pytest

from veriloop.campaign import RETRYABLE, generation_truncated, render_campaign, scan_truncation
from veriloop.design import load_design
from veriloop.gen_sva import generate_sva
from veriloop.llm import ChatClient, ProviderError, ReplayClient, ScriptedClient, _request_key, finish_reason_of
from veriloop.repair import repair_case

ROOT = Path(__file__).resolve().parent.parent
FIFO = ROOT / "designs" / "fifo"
needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)

MSGS = [{"role": "user", "content": "hi"}]


def _raw(finish, text="partial", completion=6000, reasoning=3107):
    return json.dumps(
        {
            "model": "m",
            "choices": [{"message": {"content": text}, "finish_reason": finish}],
            "usage": {"completion_tokens": completion, "completion_tokens_details": {"reasoning_tokens": reasoning}},
        }
    )


class _Resp:
    status = 200

    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        return self.raw.encode()


def test_chat_client_raises_truncated_and_records_finish_reason(monkeypatch, tmp_path):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=None: _Resp(_raw("length")))
    c = ChatClient("groq", "m", cassette=tmp_path / "c.jsonl")
    with pytest.raises(ProviderError) as e:
        c.complete(MSGS, max_tokens=6000, purpose="sva_generate")
    assert e.value.code == "TRUNCATED" and "6000-token reply budget" in str(e.value) and "3107" in str(e.value)
    entry = json.loads((tmp_path / "c.jsonl").read_text().splitlines()[-1])
    assert entry["ok"] and entry["finish_reason"] == "length"  # the reply is kept as evidence


def test_chat_client_normal_reply_records_stop(monkeypatch, tmp_path):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=None: _Resp(_raw("stop", "done", 100, 10)))
    c = ChatClient("groq", "m", cassette=tmp_path / "c.jsonl")
    out = c.complete(MSGS, max_tokens=6000)
    assert out.text == "done" and out.finish_reason == "stop"
    assert json.loads((tmp_path / "c.jsonl").read_text().splitlines()[-1])["finish_reason"] == "stop"


def test_replaying_an_old_cassette_entry_is_still_truncated(tmp_path):
    """Cassettes written before 2026-11-15 have no finish_reason key; response_raw has it."""
    entry = {
        "key": _request_key(MSGS, "m", 0.2, 6000),
        "model": "m",
        "ok": True,
        "text": "partial",
        "response_raw": _raw("length"),
        "usage": {"completion_tokens": 6000},
    }
    assert finish_reason_of(entry) == "length"
    (tmp_path / "c.jsonl").write_text(json.dumps(entry) + "\n")
    with pytest.raises(ProviderError) as e:
        ReplayClient(tmp_path / "c.jsonl").complete(MSGS, max_tokens=6000)
    assert e.value.code == "TRUNCATED"


def test_truncated_generation_is_status_truncated_not_a_provider_error_and_is_retryable(tmp_path):
    r = generate_sva(
        load_design(FIFO), ScriptedClient([ProviderError("TRUNCATED", "cut off by the budget")]), run_dir=tmp_path / "g"
    )
    assert r.status == "TRUNCATED" and r.kept_asserts == [] and r.golden_failed == []
    assert "TRUNCATED" in RETRYABLE


def test_truncated_gate_fix_answer_makes_the_sample_incomplete_not_a_model_failure(tmp_path):
    first = "```sva\na_bad: assert property (@(posedge clk) disable iff (!rst_n) hidden_signal <= DEPTH);\n```"
    r = generate_sva(
        load_design(FIFO), ScriptedClient([first, ProviderError("TRUNCATED", "fix cut off")]), run_dir=tmp_path / "g"
    )
    assert r.status == "TRUNCATED" and "fix round 1" in r.error
    assert r.golden_failed == [] and r.gate_dropped is not None


@needs_tools
def test_truncated_repair_reply_is_graded_truncated(tmp_path):
    design = load_design(FIFO)
    buggy = FIFO / "mutants" / "m5_data_inverted.sv"
    r = repair_case(
        design, buggy, ScriptedClient([ProviderError("TRUNCATED", "cut off")]), tmp_path / "rep", attempts=3
    )
    assert r.final == "TRUNCATED" and [a.outcome for a in r.attempts] == ["TRUNCATED"]
    assert r.solved_at is None


def _cassette(tmp_path, entries):
    p = tmp_path / "cassettes" / "uart_tx__m.jsonl"
    p.parent.mkdir()
    p.write_text("\n".join(json.dumps(e) for e in entries) + "\n")
    return p.parent, p


def test_scan_and_per_sample_detection_use_response_raw(tmp_path):
    cut = {
        "ok": True,
        "purpose": "sva_generate",
        "text": "cut text",
        "response_raw": _raw("length", "cut text"),
        "request": {"max_tokens": 6000},
        "usage": {"completion_tokens": 6000},
    }
    fine = {
        "ok": True,
        "purpose": "sva_generate",
        "text": "fine text",
        "response_raw": _raw("stop", "fine text", 100, 5),
        "request": {"max_tokens": 6000},
        "usage": {"completion_tokens": 100},
    }
    failed_call = {"ok": False, "purpose": "sva_generate", "error": "503"}
    cdir, cas = _cassette(tmp_path, [failed_call, cut, fine])
    scan = scan_truncation(cdir)
    assert scan["replies"] == 2 and [t["line"] for t in scan["truncated"]] == [1]
    s0, s1 = tmp_path / "s0", tmp_path / "s1"
    s0.mkdir(), s1.mkdir()
    (s0 / "response_0.txt").write_text("cut text\r\n")  # CRLF on disk, LF in the cassette
    (s1 / "response_0.txt").write_text("fine text")
    assert "6000-token reply budget" in generation_truncated(cas, s0)
    assert generation_truncated(cas, s1) == ""


def test_report_excludes_a_truncated_sample_from_the_pooled_rate_and_says_so():
    ok = {
        "status": "OK",
        "proposed": 5,
        "gate_rejected_first": 0,
        "gate_fixed": 0,
        "golden_failed": [],
        "vacuous": [],
        "kept_asserts": ["a"],
        "gate_dropped": [],
        "uncovered_requirements": [],
    }
    cut = {"status": "TRUNCATED", "error": "the reply was cut off by the 6000-token reply budget", "proposed": 14}
    h = {"killed": 21, "valid": 25}
    rep = {
        "models": ["m"],
        "samples": 3,
        "repair": {},
        "infra_errors": [],
        "truncated_samples": [{"design": "d", "model": "m", "sample": 0, "why": cut["error"]}],
        "cassette_scan": {
            "replies": 93,
            "truncated": [{"file": "f.jsonl", "line": 0, "purpose": "sva_generate", "message": cut["error"]}],
        },
        "sva": {
            "d": {
                "reference": {"killed": 25, "valid": 25},
                "tb": {"killed": 24, "valid": 25},
                "samples": [
                    {"model": "m", "sample": "0", "route": "plain", "gen": cut},
                    {"model": "m", "sample": "1", "route": "plain", "gen": ok, "heldout": h},
                    {"model": "m", "sample": "2", "route": "plain", "gen": ok, "heldout": h},
                ],
            }
        },
    }
    md = render_campaign(rep)
    after = md.split("### Pooled held-out kill rate per model", 1)[1]
    pooled = next(l for l in after.splitlines() if l.startswith("| d | m |"))
    assert "42/50 = 84%" in pooled and "| 2 |" in pooled  # two samples pooled, the cut-off one left out
    assert "93 successful replies, 1 cut off" in md and "never pooled" in md
