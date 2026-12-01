"""Behaviour indicators per sample, from the DEV split only (V3_SPEC M1-M2).  No API, no held-out use.

The dev mutant lists were fixed BEFORE any sample was looked at (results/HISTORY.md, 2026-11-19 "V3 M1").  A sample "captures"
a behaviour when its kept properties kill at least one mutant of the list.  Reported per model, arm and variant with a
Wilson interval; the interval treats samples as independent draws of the model (they are), but a design with one
mutant in its list (rr_arbiter) gives a coarse indicator.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from .audit import _results_dir
from .evidence import resolve_recorded, write_json
from .stats import fmt_rate

INDICATORS = {
    "uart_tx": (
        "data path captured",
        ["SAH_002_L35", "CRP_009_L45", "SAH_008_L58", "SAH_009_L59", "CNI_005_L54", "ROR_004_L54"],
    ),
    "rr_arbiter": ("reset priority captured", ["SAH_001_L34"]),
    # apb_timer (V3 Q2): chosen 2026-11-23 from the DEV mutants' descriptions and RTL lines only, before any APB sample existed
    "apb_timer": (
        "counting and expiry captured",
        ["LOR_007_L26", "CRP_005_L26", "ROR_007_L59", "SAH_003_L60", "CRP_024_L60", "LND_004_L70"],
    ),
}
_DET = re.compile(r"^(?:llm::)?(?P<model>.+?)::s(?P<k>\d+)(?P<var>\+\w+)?$")


def _dev_matrix_paths(r: dict) -> dict[str, str]:
    out = {}
    for dn, sec in (r.get("sva") or {}).items():
        if sec.get("dev_kill_matrix"):
            out[dn] = sec["dev_kill_matrix"]
    d = r.get("designs")
    for dn, sec in d.items() if isinstance(d, dict) else []:
        if sec.get("kill_matrix_dev"):
            out[dn] = sec["kill_matrix_dev"]
    return out


def folder_indicators(folder: Path) -> list[dict]:
    """One record per (design, model, variant, sample): captured True/False and the list mutants it kills."""
    r = json.loads((Path(folder) / "results.json").read_text(encoding="utf-8"))
    rows = []
    for dn, mpath in _dev_matrix_paths(r).items():
        if dn not in INDICATORS:
            continue
        name, ids = INDICATORS[dn]
        km = json.loads((resolve_recorded(mpath) / "kill_matrix.json").read_text(encoding="utf-8"))
        by_id = {x["id"]: x for x in km["rows"]}
        missing = [i for i in ids if i not in by_id]
        if missing:
            raise ValueError(f"{dn}: indicator mutants {missing} are not in the dev matrix {mpath}")
        dd = r.get("designs")
        alias = ((dd.get(dn) if isinstance(dd, dict) else None) or {}).get(
            "aliases"
        ) or {}  # route-D driver: identical property sets are judged once
        dets = {d for x in km["rows"] for d in x["detectors"] if _DET.match(d)} | {a for a in alias if _DET.match(a)}
        for d in sorted(dets):
            m = _DET.match(d)
            if m["var"] == "+fb":  # route B (counterexample feedback): not quoted until its accounting is fixed
                continue
            src = alias.get(d, d)
            killed = [i for i in ids if by_id[i]["detectors"][src]["outcome"] == "KILLED"]
            rows.append(
                {
                    "folder": Path(folder).name,
                    "design": dn,
                    "indicator": name,
                    "model": m["model"],
                    "variant": (m["var"] or "").lstrip("+") or "route A",
                    "sample": int(m["k"]),
                    "captured": bool(killed),
                    "kills": killed,
                }
            )
    return rows


def run_indicators(folders: list[Path]) -> Path:
    out = _results_dir("indicators")
    allrows = [x for f in folders for x in folder_indicators(f)]
    groups = defaultdict(list)
    for x in allrows:
        groups[(x["design"], x["indicator"], x["folder"], x["model"], x["variant"])].append(x)
    L = [
        "# Behaviour indicators (dev split only; lists fixed before any sample was examined)",
        "",
        "Lists: " + "; ".join(f"{dn} / {n}: {', '.join(ids)}" for dn, (n, ids) in INDICATORS.items()),
        "",
        "| Design | Indicator | Folder | Model | Variant | Samples with indicator | Per sample (s0, s1, ...) |",
        "|---|---|---|---|---|---|---|",
    ]
    for (dn, ind, fo, mo, va), xs in sorted(groups.items()):
        xs = sorted(xs, key=lambda x: x["sample"])
        k = sum(x["captured"] for x in xs)
        L.append(
            f"| {dn} | {ind} | {fo} | {mo} | {va} | {fmt_rate(k, len(xs))} | "
            + ", ".join("yes" if x["captured"] else "no" for x in xs)
            + " |"
        )
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_json(
        out / "results.json",
        {"indicators": {dn: {"name": n, "mutants": ids} for dn, (n, ids) in INDICATORS.items()}, "rows": allrows},
    )
    return out
