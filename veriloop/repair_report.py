"""Report of a repair run folder, with BOUNDS for the cut-off replies (reviewer ruling, 2026-11-15 20:15).

A reply cut off by the reply budget (TRUNCATED) is infrastructure: our constraint, not a model failure.  But
truncation is not random: it hits the cases where the model reasons most, so excluding those case-runs flatters
the solved rate.  A cut-off case-run's true outcome is unknown, so for every group two rates are given:

  * upper bound: solved / scored          (truncated case-runs excluded)
  * lower bound: solved / (scored + truncated)   (every truncation counted as a failure)

The true rate lies between them.  Provider errors and tool errors stay excluded from both.

    python -m veriloop repair-report results/<folder>
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from .repair_plan import INFRA_FINALS
from .stats import fmt_rate

SOLVED = ("CORRECT", "CORRECT_BOUNDED")
VISIBLE_PASS = SOLVED + ("PLAUSIBLE_INCORRECT", "RESET_ONLY_DIFFERENCE")


def tally(rows: list[dict]) -> dict:
    c = Counter(r["result"]["final"] for r in rows)
    infra = sum(c[k] for k in INFRA_FINALS)
    scored = len(rows) - infra
    return {
        "cases": len(rows),
        "counts": dict(c),
        "infra": infra,
        "truncated": c["TRUNCATED"],
        "scored": scored,
        "solved": sum(c[k] for k in SOLVED),
        "visible_pass": sum(c[k] for k in VISIBLE_PASS),
        "plausible_incorrect": c["PLAUSIBLE_INCORRECT"],
        "reset_only": c["RESET_ONLY_DIFFERENCE"],
    }


def bounds(t: dict) -> dict:
    """Upper = solved / scored; lower = solved / (scored + truncated).  Provider and tool errors excluded from both."""
    return {"upper": (t["solved"], t["scored"]), "lower": (t["solved"], t["scored"] + t["truncated"])}


def _rate(pair: tuple[int, int]) -> str:
    return fmt_rate(*pair) if pair[1] else "-"


HEAD = [
    "| Group | Case-runs | Provider/tool errors | Cut off (TRUNCATED) | Scored | Solved: upper bound (cut-off excluded) | "
    "Solved: lower bound (cut-off counted as failures) | Visible fail | Passed the visible judge | PLAUSIBLE_INCORRECT | "
    "Not equivalent, of the visible passes | Reset-only |",
    "|---|---|---|---|---|---|---|---|---|---|---|---|",
]


def row_line(name: str, rs: list[dict]) -> str:
    t = tally(rs)
    b = bounds(t)
    wi = fmt_rate(t["plausible_incorrect"], t["visible_pass"]) if t["visible_pass"] else "-"
    return (
        f"| {name} | {t['cases']} | {t['infra'] - t['truncated']} | {t['truncated']} | {t['scored']} | "
        f"{_rate(b['upper'])} | {_rate(b['lower'])} | {t['counts'].get('VISIBLE_FAIL', 0)} | {t['visible_pass']} | "
        f"{t['plausible_incorrect']} | {wi} | {t['reset_only']} |"
    )


def repair_report(out: Path) -> Path:
    out = Path(out)
    rows = [
        json.loads(f.read_text(encoding="utf-8")) for f in sorted(out.glob("*/*/*.json")) if ".failed" not in f.name
    ]
    model = rows[0]["model"] if rows else "?"
    mx = sorted({r["max_tokens"] for r in rows})
    ver = sorted({r["result"]["repair_prompt_version"] for r in rows})
    L = [
        f"# Repair campaign: {model}",
        "",
        f"Repair prompt {', '.join(ver)}; reply budget {', '.join(map(str, mx))} tokens; up to 3 attempts per case; one run "
        f"per case, so n is the number of case-runs. Intervals are Wilson 95%.",
        "",
        "**Reading the solved rates.** A reply cut off by the reply budget (TRUNCATED) is infrastructure, not a model failure, "
        "but it is not random: it hits the cases where the model reasons most, so excluding those case-runs flatters the rate. "
        "A cut-off case-run's outcome is unknown, so each group has two rates: the **upper bound** (cut-off excluded) and the "
        "**lower bound** (every cut-off counted as a failure). The true rate lies between them. Provider errors and tool "
        "errors are excluded from both.",
        "",
    ]
    L += ["## Per judge and design", ""] + HEAD
    for jn in ("full", "weak_ablation"):
        for dn in sorted({r["design"] for r in rows}):
            rs = [r for r in rows if r["judge"] == jn and r["design"] == dn]
            if rs:
                L.append(row_line(f"{jn} / {dn}", rs))
        L.append(row_line(f"**{jn} / all designs**", [r for r in rows if r["judge"] == jn]))
    L += [
        "",
        "The weak-judge rate pooled across designs is the one to quote; the arbiter's weak-judge n is small (2 cases the "
        "weak judge can see) and is never quoted on its own.",
        "",
        "## Split by kind and size",
        "",
    ] + HEAD
    for jn in ("full", "weak_ablation"):
        for key, vals in (("kind", ("realistic", "mutant")), ("size", ("single-line", "multi-line"))):
            for v in vals:
                rs = [r for r in rows if r["judge"] == jn and r[key] == v]
                if rs:
                    L.append(row_line(f"{jn} / {v}", rs))
    L += ["", "## Infrastructure and truncation", ""]
    infra = [r for r in rows if r["result"]["final"] in INFRA_FINALS]
    L.append(
        f"{len(infra)} of {len(rows)} case-runs ended on infrastructure: "
        + (", ".join(f"{r['design']}/{r['case']} [{r['judge']}] {r['result']['final']}" for r in infra) or "none")
        + "."
    )
    calls = [
        json.loads(l)
        for f in sorted((out / "cassettes").glob("*.jsonl"))
        for l in f.read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    ok = [e for e in calls if e.get("ok") and str(e.get("purpose", "")).startswith("repair_")]
    cut = [e for e in ok if e.get("finish_reason") == "length"]
    outages = [e for e in calls if e.get("outage")]
    err = Counter(e.get("error_code") for e in calls if not e.get("ok") and not e.get("outage"))
    rt = lambda e: ((e.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0  # noqa: E731
    fin = sorted(rt(e) for e in ok if e.get("finish_reason") != "length")
    L += [
        f"Successful model replies: {len(ok)}; cut off by the reply budget: {len(cut)} ({100 * len(cut) / max(1, len(ok)):.0f}%). "
        f"Failed calls by code: {dict(err) or 'none'}.",
        f"Hidden-reasoning tokens: cut-off replies {sorted(rt(e) for e in cut)}; finished replies median "
        f"{fin[len(fin) // 2] if fin else '-'}, max {fin[-1] if fin else '-'}.",
    ]
    if outages:  # network outages the client waited out (campus login portal, dropped Wi-Fi): not model time
        L.append(
            f"Network outages waited out by the client: {len(outages)} ({sum(o.get('duration_s', 0) for o in outages):.0f} s "
            f"in total; not recovered: {sum(1 for o in outages if not o.get('recovered'))}): "
            + "; ".join(
                f"{o.get('start', '?')} to {o.get('end', '?')} ({o.get('duration_s', 0):.0f} s)" for o in outages[:10]
            )
            + "."
        )
    L += [
        "",
        "## Case-runs that did not solve",
        "",
        "| Judge | Design | Case | Kind | Size | Outcome | Attempts |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        if r["result"]["final"] not in SOLVED:
            L.append(
                f"| {r['judge']} | {r['design']} | {r['case']} | {r['kind']} | {r['size']} | {r['result']['final']} | "
                f"{', '.join(a['outcome'] for a in r['result']['attempts'])} |"
            )
    path = out / "report.md"
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path


def combined_report(folders: list[Path], out: Path) -> Path:
    """One table for several repair run folders (one model each): the same bounds, side by side."""
    runs = []
    for f in folders:
        rows = [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(Path(f).glob("*/*/*.json"))
            if ".failed" not in p.name
        ]
        budget = "/".join(f"{x:,}" for x in sorted({r["max_tokens"] for r in rows})) or "?"
        ver = "/".join(sorted({r["result"]["repair_prompt_version"] for r in rows})) or "?"
        runs.append(
            (rows[0]["model"] if rows else Path(f).name, rows, f"`{Path(f).name}`, reply budget {budget}, prompt {ver}")
        )
    L = [
        "# Repair campaign: both models",
        "",
        "Same frozen plans and cases in every folder; the repair prompt and the reply budget are those of each folder (shown in its row, "
        "read from its results, and they can differ between rows: compare rows with different budgets only as labelled); "
        "one run per case, so n is the number of case-runs; "
        "Wilson 95% intervals. The models differ in provider (and so in tokenizer, queueing and hidden reasoning) as well as "
        "in weights: a difference between them is NOT attributable to the model alone. Cut-off replies are infrastructure; "
        "each solved rate is shown as an upper bound (cut-off excluded) and a lower bound (cut-off counted as failures).",
        "",
        "| Judge | Model (run folder) | Scored | Solved: upper | Solved: lower | Passed the visible judge | "
        "Not equivalent, of the visible passes | Cut off | Provider/tool errors |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for jn in ("full", "weak_ablation"):
        for model, rows, folder in runs:
            t = tally([r for r in rows if r["judge"] == jn])
            b = bounds(t)
            wi = fmt_rate(t["plausible_incorrect"], t["visible_pass"]) if t["visible_pass"] else "-"
            L.append(
                f"| {jn} | {model} ({folder}) | {t['scored']} | {_rate(b['upper'])} | {_rate(b['lower'])} | "
                f"{t['visible_pass']} | {wi} | {t['truncated']} | {t['infra'] - t['truncated']} |"
            )
    L += [
        "",
        "## uart_tx under the weak judge",
        "",
        "| Model | Case-runs | Solved | Not equivalent (plausible but wrong) | Cut off / errors |",
        "|---|---|---|---|---|",
    ]
    for model, rows, _ in runs:
        t = tally([r for r in rows if r["judge"] == "weak_ablation" and r["design"] == "uart_tx"])
        L.append(
            f"| {model} | {t['cases']} | {fmt_rate(t['solved'], t['scored']) if t['scored'] else '-'} | "
            f"{t['plausible_incorrect']} of {t['visible_pass']} | {t['truncated']} / {t['infra'] - t['truncated']} |"
        )
    path = Path(out)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path
