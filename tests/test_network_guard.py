"""Network-wait guard (reviewer, 2026-11-15 21:45): a campus login portal answers for the provider for a while.

The client must wait for the REAL provider (probing without the API key), then retry the same request, without
using up its retries, and without ever turning certificate checking off.  Tested against a local server that
drops the first N connections and then recovers.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from veriloop.llm import ChatClient, ProviderError


class _Flaky:
    """A local 'provider': drops the first `drop` connections (like a portal or a dead network), then works."""

    def __init__(self, drop):
        self.drop, self.seen = drop, []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _serve(self):
                outer.seen.append((self.command, self.path, self.headers.get("Authorization")))
                if len(outer.seen) <= outer.drop:
                    self.connection.close()  # no answer at all: a NETWORK error
                    return
                if self.command == "GET":  # the probe: 401 without a key is expected
                    body, code = b'{"error":"no key"}', 401
                else:
                    length = int(self.headers.get("Content-Length", 0))
                    self.rfile.read(length)
                    body = json.dumps(
                        {
                            "model": "m",
                            "usage": {"completion_tokens": 3, "prompt_tokens": 5},
                            "choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}],
                        }
                    ).encode()
                    code = 200
                self.send_response(code)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST = _serve

        self.server = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()


@pytest.fixture
def flaky(request):
    srv = _Flaky(request.param)
    yield srv
    srv.close()


@pytest.mark.parametrize("flaky", [4], indirect=True)
def test_client_waits_out_an_outage_probes_without_the_key_and_retries_the_same_request(flaky, monkeypatch, tmp_path):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    c = ChatClient(
        "groq",
        "m",
        base_url=flaky.url,
        cassette=tmp_path / "c.jsonl",
        max_retries=2,
        probe_interval_s=0.05,
        outage_max_s=30,
    )
    out = c.complete([{"role": "user", "content": "hi"}], purpose="repair_1")
    assert out.text == "hello"  # max_retries=2 alone could not have survived 4 drops
    posts = [s for s in flaky.seen if s[0] == "POST"]
    probes = [s for s in flaky.seen if s[0] == "GET"]
    assert len(posts) == 2 and len(probes) >= 1  # the same request, sent again after the outage
    assert all(s[2] is None for s in probes)  # the probes carried NO API key
    assert all(s[2] == "Bearer test-key-not-real" for s in posts)
    entries = [json.loads(l) for l in (tmp_path / "c.jsonl").read_text().splitlines()]
    outage = next(e for e in entries if e.get("outage"))
    assert outage["recovered"] is True and outage["duration_s"] >= 0 and outage["start"] <= outage["end"]
    assert outage["purpose"] == "repair_1" and outage["error_code"] == "OUTAGE"


@pytest.mark.parametrize("flaky", [10**6], indirect=True)
def test_a_permanent_outage_ends_with_a_typed_network_error_and_is_logged_as_not_recovered(
    flaky, monkeypatch, tmp_path
):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    c = ChatClient(
        "groq",
        "m",
        base_url=flaky.url,
        cassette=tmp_path / "c.jsonl",
        max_retries=2,
        probe_interval_s=0.02,
        outage_max_s=0.2,
    )
    with pytest.raises(ProviderError) as e:
        c.complete([{"role": "user", "content": "hi"}])
    assert e.value.code == "NETWORK"
    outages = [json.loads(l) for l in (tmp_path / "c.jsonl").read_text().splitlines() if '"outage"' in l]
    assert outages and all(o["recovered"] is False for o in outages)


def test_the_guard_can_be_switched_off(monkeypatch, tmp_path):
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    c = ChatClient(
        "groq",
        "m",
        base_url="http://127.0.0.1:9",
        cassette=tmp_path / "c.jsonl",
        max_retries=1,
        timeout_s=2,
        outage_max_s=0,
    )
    with pytest.raises(ProviderError) as e:
        c.complete([{"role": "user", "content": "hi"}])
    assert e.value.code == "NETWORK"
    assert not any('"outage"' in l for l in (tmp_path / "c.jsonl").read_text().splitlines())


def test_certificate_checking_is_never_disabled_in_the_client():
    import inspect

    import veriloop.llm as llm

    src = inspect.getsource(llm)
    assert "CERT_NONE" not in src and "_create_unverified_context" not in src and "check_hostname" not in src
