"""LLM access: one small client for any OpenAI-compatible chat endpoint.

Presets (pass ``--provider``; override the model with ``--model``):

  groq    https://api.groq.com/openai/v1                     key: GROQ_API_KEY
          e.g. openai/gpt-oss-120b
  gemini  https://generativelanguage.googleapis.com/v1beta/openai   key: GEMINI_API_KEY
          e.g. gemma-3-27b-it  (Google serves Gemma through the Gemini API)
  ollama  http://localhost:11434/v1                          no key (local models, e.g. gemma3:27b)
  openrouter https://openrouter.ai/api/v1                    key: OPENROUTER_API_KEY
  nvidia  https://integrate.api.nvidia.com/v1                key: NVIDIA_API_KEY (starts with nvapi-)
          one key, many models: run `python -m veriloop list-models --provider nvidia`

Design rules (lessons from the earlier projects):

* Every call is recorded to a *cassette* (JSON lines): the request without the
  key, the raw response text, the HTTP status, timing and token usage.  A run
  can be re-scored later from its cassette with no API access
  (``ReplayClient``), and nothing the model said is ever lost.
* Failures are classified with a typed code (RATE_LIMIT, AUTH, BAD_REQUEST,
  SERVER, NETWORK, TIMEOUT, BAD_RESPONSE) and a sanitised message, never a
  bare exception class.  Provider failures are infrastructure failures and are
  reported separately from model failures.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

PRESETS = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "gemma-3-27b-it"),
    "ollama": ("http://localhost:11434/v1", None, "gemma3:27b"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "google/gemma-3-27b-it"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", None),
    # Cerebras, "limited credits" tier: 5 requests/minute (paced below); $0.35/M input, $0.75/M output tokens (veriloop.spend)
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", "gpt-oss-120b"),
}

# Minimum seconds between two requests to a provider (shared by every client in the process), from its rate limit
TOKENS_PER_MIN = {"cerebras": 30000}  # tokens-per-minute limit; a request is held back until its tokens fit
MIN_INTERVAL_S = {"cerebras": 13.0}  # 5/min = 12 s; 1 s margin for network jitter
_LAST_REQUEST: dict[str, float] = {}
_TOKEN_BUCKET: dict[
    str, tuple[float, float]
] = {}  # provider -> (remaining tokens this minute per its last reply, time of that reply)
_PACE_LOCK = threading.Lock()


def _pace(provider: str, interval: float, est_tokens: float = 0.0) -> None:
    """Wait so that requests to ``provider`` are at least ``interval`` seconds apart (no bursts) and, where the provider
    reports its remaining tokens-per-minute, until this request's tokens (prompt estimate + the whole reply budget, the
    worst case) fit in what has refilled since the last reply.  A big reply budget therefore spaces requests out instead of
    drawing a stream of 429s."""
    if interval <= 0:
        return
    with _PACE_LOCK:
        wait = _LAST_REQUEST.get(provider, 0.0) + interval - time.monotonic()
        limit = TOKENS_PER_MIN.get(provider)
        if limit and provider in _TOKEN_BUCKET:
            remaining, at = _TOKEN_BUCKET[provider]
            have = min(limit, remaining + (time.monotonic() - at) * limit / 60.0)
            if est_tokens > have:
                wait = max(wait, (min(est_tokens, limit) - have) * 60.0 / limit + 1.0)
        if wait > 0:
            time.sleep(wait)
        _LAST_REQUEST[provider] = time.monotonic()


def _note_tokens(provider: str, rate_h: dict) -> None:
    """Remember the provider's remaining tokens-per-minute from a reply's headers (for _pace)."""
    v = (rate_h or {}).get("x-ratelimit-remaining-tokens-minute")
    if v is not None:
        try:
            _TOKEN_BUCKET[provider] = (float(v), time.monotonic())
        except ValueError:
            pass


def _rate_headers(headers) -> dict:
    """Rate-limit headers of a response (never the key; kept in the cassette so a run can show what the provider said)."""
    try:
        return {k.lower(): v for k, v in headers.items() if k.lower().startswith(("x-ratelimit", "retry-after"))}
    except AttributeError:
        return {}


def list_models(provider: str) -> list[str]:
    """Model IDs the provider offers to this key (GET /models)."""
    url, env, _ = PRESETS[provider]
    key = os.environ.get(env, "") if env else ""
    if env and not key:
        raise ProviderError("AUTH", f"environment variable {env} is not set")
    headers = {"User-Agent": "veriloop/1.0"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{url}/models", headers=headers), timeout=60) as r:
            data = json.loads(r.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        raise ProviderError("AUTH" if exc.code in (401, 403) else "BAD_REQUEST", f"HTTP {exc.code}", exc.code)
    except urllib.error.URLError as exc:
        raise ProviderError("NETWORK", _sanitise(str(exc.reason), key))
    return sorted(m.get("id", "") for m in data.get("data", []) if m.get("id"))


class ProviderError(RuntimeError):
    def __init__(self, code: str, message: str, http_status: int | None = None):
        super().__init__(f"{code}: {message}")
        self.code, self.message, self.http_status = code, message, http_status


@dataclass
class Completion:
    text: str
    model: str
    usage: dict = field(default_factory=dict)
    latency_s: float = 0.0
    attempts: int = 1
    finish_reason: str = ""


def finish_reason_of(entry: dict) -> str:
    """Why a recorded reply ended ('stop', 'length', ...).  Older cassettes did not record it
    separately, but ``response_raw`` has it."""
    fr = entry.get("finish_reason")
    if fr:
        return fr
    try:
        return json.loads(entry["response_raw"])["choices"][0].get("finish_reason") or ""
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        return ""


def truncation_message(max_tokens, usage: dict) -> str:
    """Why a reply was cut off, for the typed TRUNCATED error.  A reply that hits the budget is OUR
    constraint (reasoning models spend much of it before writing), never a model failure."""
    details = (usage or {}).get("completion_tokens_details") or {}
    reasoning = details.get("reasoning_tokens")
    return (
        f"the reply was cut off by the {max_tokens}-token reply budget "
        f"({(usage or {}).get('completion_tokens')} completion tokens"
        + (f", {reasoning} of them hidden reasoning" if reasoning is not None else "")
        + ")"
    )


def _request_key(messages, model, temperature, max_tokens) -> str:
    blob = json.dumps({"m": messages, "model": model, "t": temperature, "n": max_tokens}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def _retry_after(header: str | None, body: str) -> float | None:
    """Seconds to wait, from a Retry-After header or a 'try again in 12.3s' message."""
    import re as _re

    if header:
        try:
            return float(header)
        except ValueError:
            pass
    m = _re.search(r"try again in (?:(\d+)m)?([\d.]+)s", body or "")
    if m:
        return 60 * int(m.group(1) or 0) + float(m.group(2))
    return None


def _sanitise(text: str, secret: str | None) -> str:
    text = text or ""
    if secret:
        text = text.replace(secret, "***")
    return text[:500]


class ChatClient:
    """Minimal OpenAI-compatible chat client with recording, retries and typed errors."""

    def __init__(
        self,
        provider: str = "groq",
        model: str | None = None,
        *,
        base_url: str | None = None,
        api_key_env: str | None = None,
        cassette: Path | None = None,
        max_retries: int = 6,
        timeout_s: int | None = None,
        probe_interval_s: float = 60.0,
        outage_max_s: float = 8 * 3600,
    ):
        if provider not in PRESETS and not base_url:
            raise ValueError(f"unknown provider {provider!r}; use one of {sorted(PRESETS)} or pass base_url")
        p_url, p_env, p_model = PRESETS.get(provider, (base_url, api_key_env, model))
        self.provider = provider
        self.base_url = (base_url or p_url).rstrip("/")
        self.key_env = api_key_env if api_key_env is not None else p_env
        self.model = model or p_model
        if not self.model:
            raise ValueError(
                f"provider {provider!r} needs an explicit model, e.g. --model {provider}:<model-id>; "
                f"see `python -m veriloop list-models --provider {provider}`"
            )
        self.cassette = Path(cassette) if cassette else None
        self.max_retries = max_retries
        # NVIDIA's free tier queues requests for minutes; others answer in seconds
        self.timeout_s = timeout_s or (600 if provider == "nvidia" else 180)
        # Network-wait guard (reviewer, 2026-11-15 21:45): on a campus network a login portal can answer for the
        # provider for minutes or hours.  Certificate checking stays ON (with it off, the API key would go to the
        # portal); instead the client waits, probing without the key, and then retries the same request.
        self.probe_interval_s = probe_interval_s
        self.outage_max_s = outage_max_s
        self.min_interval_s = MIN_INTERVAL_S.get(provider, 0.0)

    @property
    def label(self) -> str:
        return f"{self.provider}:{self.model}"

    def _provider_reachable(self) -> bool:
        """Probe the provider WITHOUT the API key.  True once it answers over a valid TLS connection.

        Any HTTP answer counts (a 401 for the missing key is the expected one); a certificate failure, a dropped
        connection or a timeout does not."""
        try:
            urllib.request.urlopen(
                urllib.request.Request(f"{self.base_url}/models", headers={"User-Agent": "veriloop/1.0"}), timeout=15
            ).close()
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:  # noqa: BLE001 - any failure to reach the real provider is "still down"
            return False

    def _wait_for_provider(self, purpose: str, reason: str) -> bool:
        """Wait out a network outage; log it (start, end, duration) in the cassette.  False if it never ended."""
        start, t0 = time.strftime("%Y-%m-%dT%H:%M:%S"), time.perf_counter()
        recovered = False
        while time.perf_counter() - t0 < self.outage_max_s:
            time.sleep(self.probe_interval_s)
            if self._provider_reachable():
                recovered = True
                break
        self._record(
            {
                "outage": True,
                "ok": False,
                "error_code": "OUTAGE",
                "purpose": purpose,
                "provider": self.provider,
                "model": self.model,
                "reason": reason[:200],
                "start": start,
                "end": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "duration_s": round(time.perf_counter() - t0, 1),
                "recovered": recovered,
            }
        )
        return recovered

    def _record(self, entry: dict) -> None:
        if self.cassette:
            self.cassette.parent.mkdir(parents=True, exist_ok=True)
            with self.cassette.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")

    def complete(
        self, messages: list[dict], *, temperature: float = 0.2, max_tokens: int = 4000, purpose: str = ""
    ) -> Completion:
        key = os.environ.get(self.key_env, "") if self.key_env else ""
        if self.key_env and not key:
            raise ProviderError("AUTH", f"environment variable {self.key_env} is not set")
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        data = json.dumps(body).encode()
        headers = {"Content-Type": "application/json", "User-Agent": "veriloop/1.0"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        rkey = _request_key(messages, self.model, temperature, max_tokens)
        from . import spend

        spend.check(self.provider, messages, max_tokens)  # priced providers only: stop before the cap
        t0 = time.perf_counter()
        last_err: ProviderError | None = None
        timeouts = outages = attempt = 0
        while attempt < self.max_retries:
            attempt += 1
            status, raw, wait_hint, rate_h = None, "", None, {}
            _pace(self.provider, self.min_interval_s, len(data) / 3.0 + max_tokens)
            try:
                req = urllib.request.Request(f"{self.base_url}/chat/completions", data=data, headers=headers)
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    status = resp.status
                    rate_h = _rate_headers(getattr(resp, "headers", None))
                    _note_tokens(self.provider, rate_h)
                    raw = resp.read(4_000_000).decode("utf-8", errors="replace")
            except urllib.error.HTTPError as exc:
                status = exc.code
                rate_h = _rate_headers(getattr(exc, "headers", None))
                raw = exc.read(20_000).decode("utf-8", errors="replace") if exc.fp else ""
                code = (
                    "RATE_LIMIT"
                    if status == 429
                    else "AUTH"
                    if status in (401, 403)
                    else "REQUEST_TOO_LARGE"
                    if status == 413
                    else "SERVER"
                    if status >= 500
                    else "BAD_REQUEST"
                )
                last_err = ProviderError(code, f"HTTP {status}: {_sanitise(raw, key)}", status)
                wait_hint = _retry_after(exc.headers.get("retry-after") if exc.headers else None, raw)
            except urllib.error.URLError as exc:
                last_err = ProviderError("NETWORK", _sanitise(str(exc.reason), key))
            except TimeoutError:
                last_err = ProviderError("TIMEOUT", f"no response within {self.timeout_s}s")
            except (ConnectionError, OSError, http.client.HTTPException) as exc:
                # dropped/reset connections, truncated replies: transient, retry
                last_err = ProviderError("NETWORK", f"{type(exc).__name__}: {_sanitise(str(exc), key)}")
            else:
                try:
                    payload = json.loads(raw)
                    text = payload["choices"][0]["message"].get("content") or ""
                    finish = payload["choices"][0].get("finish_reason") or ""
                except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
                    last_err = ProviderError(
                        "BAD_RESPONSE", f"{type(exc).__name__}: {_sanitise(raw, key)[:200]}", status
                    )
                else:
                    latency = time.perf_counter() - t0
                    self._record(
                        {
                            "key": rkey,
                            "purpose": purpose,
                            "provider": self.provider,
                            "model": self.model,
                            "request": body,
                            "status": status,
                            "response_raw": raw,
                            "text": text,
                            "usage": payload.get("usage", {}),
                            "latency_s": round(latency, 3),
                            "finish_reason": finish,
                            "attempt": attempt,
                            "ok": True,
                            **({"rate_headers": rate_h} if rate_h else {}),
                        }
                    )
                    spend.add(self.provider, self.model, payload.get("usage", {}), purpose)
                    if finish == "length":
                        # cut off by OUR reply budget: infrastructure, not a model failure (rule 5)
                        raise ProviderError(
                            "TRUNCATED", truncation_message(max_tokens, payload.get("usage", {})), status
                        )
                    if not text.strip():
                        raise ProviderError("BAD_RESPONSE", "empty completion text", status)
                    return Completion(
                        text, payload.get("model", self.model), payload.get("usage", {}), latency, attempt, finish
                    )
            self._record(
                {
                    "key": rkey,
                    "purpose": purpose,
                    "provider": self.provider,
                    "model": self.model,
                    "status": status,
                    "error_code": last_err.code,
                    "error": last_err.message,
                    "attempt": attempt,
                    "ok": False,
                    **({"rate_headers": rate_h} if rate_h else {}),
                }
            )
            if last_err.code == "NETWORK" and outages < 20 and self.outage_max_s > 0:
                # the network, or a login portal answering for the provider, is down: wait until the real provider
                # answers over valid TLS, then retry the same request.  Outage time does not use up retries.
                if self._wait_for_provider(purpose, last_err.message):
                    outages += 1
                    attempt -= 1
                    continue
            if last_err.code in ("AUTH", "BAD_REQUEST", "REQUEST_TOO_LARGE"):
                break
            if last_err.code == "TIMEOUT":
                timeouts += 1
                if timeouts >= 2:  # a queue this slow will not clear by waiting longer
                    break
            if last_err.code == "RATE_LIMIT":
                # tokens-per-minute limits: wait as long as the provider asks (at least 10 s)
                time.sleep(min(90, max(10.0, wait_hint or 0) + 1))
            else:
                time.sleep(min(60, 2**attempt))
        raise last_err  # type: ignore[misc]


class ReplayClient:
    """Answers from a recorded cassette instead of the network (offline re-scoring and tests)."""

    def __init__(self, cassette: Path, label: str = "replay"):
        self.entries = [json.loads(l) for l in Path(cassette).read_text(encoding="utf-8").splitlines() if l.strip()]
        self.entries = [e for e in self.entries if e.get("ok")]
        self.by_key: dict[str, list[dict]] = {}
        for e in self.entries:
            self.by_key.setdefault(e["key"], []).append(e)
        self.model = self.entries[0]["model"] if self.entries else "replay"
        self._label = label

    @property
    def label(self) -> str:
        return f"replay:{self.model}"

    def complete(self, messages, *, temperature=0.2, max_tokens=4000, purpose=""):
        k = _request_key(messages, self.model, temperature, max_tokens)
        if not self.by_key.get(k):
            raise ProviderError("REPLAY_MISS", f"no recorded response for this request ({purpose})")
        e = self.by_key[k].pop(0)
        finish = finish_reason_of(e)
        if finish == "length":  # replays are faithful: a reply that was cut off is still cut off
            raise ProviderError("TRUNCATED", truncation_message(max_tokens, e.get("usage", {})))
        return Completion(e["text"], e["model"], e.get("usage", {}), e.get("latency_s", 0.0), finish_reason=finish)


class ScriptedClient:
    """Returns pre-written answers in order. For tests only; never used to report results."""

    def __init__(self, answers: list[str], label: str = "scripted:test"):
        self.answers = list(answers)
        self.calls: list[list[dict]] = []
        self.model = label
        self._label = label

    @property
    def label(self) -> str:
        return self._label

    def complete(self, messages, *, temperature=0.2, max_tokens=4000, purpose=""):
        self.calls.append([dict(m) for m in messages])
        if not self.answers:
            raise ProviderError("REPLAY_MISS", "scripted client ran out of answers")
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):  # a scripted failure, e.g. ProviderError("TRUNCATED", ...)
            raise answer
        return Completion(answer, self.model)
