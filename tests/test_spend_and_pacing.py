"""Cerebras preset, request pacing, rate-limit headers and the spend guard (reviewer's ruling 2026-11-16 21:25)."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from veriloop import llm, spend
from veriloop.llm import PRESETS, ChatClient, ProviderError

KEY = "csk-test-key-not-real"


class _Server:
    def __init__(self):
        self.posts = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                self.rfile.read(length)
                outer.posts.append(time.monotonic())
                body = json.dumps(
                    {
                        "model": "m",
                        "usage": {"prompt_tokens": 1000, "completion_tokens": 2000},
                        "choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}],
                    }
                ).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("x-ratelimit-remaining-requests-day", "99")
                self.send_header("x-ratelimit-limit-requests-minute", "5")
                self.end_headers()
                self.wfile.write(body)

        self.server = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture
def srv(monkeypatch, tmp_path):
    s = _Server()
    monkeypatch.setenv("CEREBRAS_API_KEY", KEY)
    monkeypatch.setattr(spend, "LEDGER_DIR", tmp_path / "ledger")
    monkeypatch.setattr(llm, "_LAST_REQUEST", {})
    yield s
    s.server.shutdown()


def test_cerebras_preset():
    url, env, model = PRESETS["cerebras"]
    assert url == "https://api.cerebras.ai/v1" and env == "CEREBRAS_API_KEY" and model == "gpt-oss-120b"
    assert llm.MIN_INTERVAL_S["cerebras"] >= 12.0  # 5 requests per minute


def test_requests_are_paced_not_burst(srv):
    c = ChatClient("cerebras", base_url=srv.url)
    c.min_interval_s = 0.4
    for _ in range(3):
        c.complete([{"role": "user", "content": "hi"}], purpose="t")
    gaps = [b - a for a, b in zip(srv.posts, srv.posts[1:])]
    assert len(srv.posts) == 3 and all(g >= 0.3 for g in gaps), gaps


def test_rate_limit_headers_are_logged_and_the_key_never_is(srv, tmp_path):
    c = ChatClient("cerebras", base_url=srv.url, cassette=tmp_path / "c.jsonl")
    c.min_interval_s = 0
    c.complete([{"role": "user", "content": "hi"}], purpose="smoke")
    entry = json.loads((tmp_path / "c.jsonl").read_text().splitlines()[0])
    assert entry["rate_headers"] == {
        "x-ratelimit-remaining-requests-day": "99",
        "x-ratelimit-limit-requests-minute": "5",
    }
    for f in [tmp_path / "c.jsonl", *(tmp_path / "ledger").glob("*")]:
        assert KEY not in f.read_text()


def test_spend_is_ledgered_at_tokens_times_price(srv, tmp_path):
    c = ChatClient("cerebras", base_url=srv.url)
    c.min_interval_s = 0
    c.complete([{"role": "user", "content": "hi"}], purpose="p1")
    c.complete([{"role": "user", "content": "hi"}], purpose="p2")
    one = (1000 * 0.35 + 2000 * 0.75) / 1e6
    assert spend.total("cerebras") == pytest.approx(2 * one)
    assert spend.summary() == {"cerebras": pytest.approx(2 * one)}


def test_spend_guard_stops_before_the_cap_and_sends_nothing(srv, monkeypatch):
    c = ChatClient("cerebras", base_url=srv.url)
    c.min_interval_s = 0
    monkeypatch.setattr(spend, "CAP_USD", 0.001)  # a request with a 6,000-token reply costs up to $0.0045
    with pytest.raises(ProviderError) as e:
        c.complete([{"role": "user", "content": "hi"}], max_tokens=6000, purpose="p")
    assert e.value.code == "SPEND_CAP" and srv.posts == []


def test_unpriced_providers_are_not_guarded(srv, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setattr(spend, "CAP_USD", 0.0)
    c = ChatClient("groq", "m", base_url=srv.url)
    assert c.complete([{"role": "user", "content": "hi"}], purpose="p").text == "hello"
    assert spend.total("groq") == 0.0


def test_a_large_reply_budget_waits_for_the_tokens_per_minute_to_refill(srv, monkeypatch):
    """The provider reports its remaining tokens per minute; a request whose tokens do not fit is held back (no 429 storm)."""
    monkeypatch.setattr(llm, "TOKENS_PER_MIN", {"cerebras": 6000})  # refills 100 tokens/s
    monkeypatch.setattr(llm, "_TOKEN_BUCKET", {})
    c = ChatClient("cerebras", base_url=srv.url)
    c.min_interval_s = 0.01
    llm._TOKEN_BUCKET["cerebras"] = (0.0, time.monotonic())  # the bucket is empty right now
    t0 = time.monotonic()
    c.complete([{"role": "user", "content": "hi"}], max_tokens=300, purpose="t")  # ~300 tokens: needs ~3 s of refill
    assert time.monotonic() - t0 >= 2.5
