"""Spend guard for paid providers (reviewer's ruling 2026-11-16 21:25: Cerebras, $5 credit, keep auto-recharge OFF).

Every successful request of a priced provider adds one line (time, purpose, model, tokens, dollars) to an append-only
ledger ``ledger/spend_<provider>.jsonl``.  Before every request the client checks that the running total plus the WORST-CASE
cost of this request (estimated prompt tokens + the whole reply budget) stays under the cap; if not, the request is not sent
and a typed ``SPEND_CAP`` error is raised (infrastructure, never a model failure).  The account's remaining credit is not
exposed by the API, so the ledger is our own count: tokens x the owner's prices.  No API key is ever written here.
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

# USD per million (input, output) tokens, as shown on the owner's account on 2026-11-16
PRICES = {"cerebras": (0.35, 0.75)}
CAP_USD = 4.0  # stop before the running total would pass this (the account holds $5)
LEDGER_DIR = Path(__file__).resolve().parent.parent / "ledger"
_LOCK = threading.Lock()


def ledger_path(provider: str) -> Path:
    return LEDGER_DIR / f"spend_{provider}.jsonl"


def total(provider: str) -> float:
    """Dollars spent so far on ``provider`` according to the ledger (0 for an unpriced provider)."""
    p = ledger_path(provider)
    if provider not in PRICES or not p.exists():
        return 0.0
    return round(sum(json.loads(l)["usd"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()), 6)


def cost(provider: str, prompt_tokens: float, completion_tokens: float) -> float:
    pin, pout = PRICES[provider]
    return (prompt_tokens * pin + completion_tokens * pout) / 1e6


def check(provider: str, messages: list[dict], max_tokens: int, cap: float | None = None) -> None:
    """Raise ``ProviderError('SPEND_CAP')`` if sending this request could take the total past the cap."""
    if provider not in PRICES:
        return
    from .llm import ProviderError

    cap = CAP_USD if cap is None else cap
    est_prompt = len(json.dumps(messages)) / 3.0  # generous: real code is about 3.5 characters per token
    worst = cost(provider, est_prompt, max_tokens)
    now = total(provider)
    if now + worst > cap:
        raise ProviderError(
            "SPEND_CAP",
            f"spend guard: ${now:.4f} spent on {provider} plus up to ${worst:.4f} for this request "
            f"would pass the ${cap:.2f} cap; nothing was sent",
        )


def add(provider: str, model: str, usage: dict, purpose: str = "") -> float:
    """Record one finished request; returns its dollar cost (0 for an unpriced provider)."""
    if provider not in PRICES:
        return 0.0
    usd = cost(provider, (usage or {}).get("prompt_tokens") or 0, (usage or {}).get("completion_tokens") or 0)
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "provider": provider,
        "model": model,
        "purpose": purpose,
        "prompt_tokens": (usage or {}).get("prompt_tokens") or 0,
        "completion_tokens": (usage or {}).get("completion_tokens") or 0,
        "usd": round(usd, 6),
    }
    with _LOCK:
        LEDGER_DIR.mkdir(parents=True, exist_ok=True)
        with ledger_path(provider).open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    return usd


def summary() -> dict[str, float]:
    """Dollars spent per priced provider (for result files and report headers)."""
    return {p: total(p) for p in PRICES}
