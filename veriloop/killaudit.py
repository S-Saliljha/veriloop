"""Audit of old kill matrices (reviewer ruling 2026-11-17 13:40, item 3).

A kill check whose PDR timed out falls back to bounded checking; a mutant that SURVIVES after such a
fall-back may be a real kill the old 120 s limit hid.  This lists every committed kill matrix with such
survivors and re-runs the affected detectors offline (no API) at the current kill-mode limit (600 s)
into NEW folders, then compares per mutant.  Nothing old is edited.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .design import load_design
from .evidence import sha256_text, write_json
from .qualify import run_kill_matrix

ROOT = Path(__file__).resolve().parent.parent


def find_survivor_matrices(root: Path = ROOT) -> list[dict]:
    out = []
    for p in sorted((root / "runs").glob("*/*/kill_matrix.json")):
        k = json.loads(p.read_text(encoding="utf-8"))
        surv = {
            d: t["survived_after_fallback"] for d, t in k.get("timing", {}).items() if t.get("survived_after_fallback")
        }
        if surv:
            out.append(
                {
                    "matrix": str(p.parent.relative_to(root)),
                    "design": k["design"],
                    "split": k["split"],
                    "survivors": surv,
                    "inputs": k["detector_inputs"],
                }
            )
    return out


def _texts_by_hash(design: str, root: Path = ROOT) -> dict[str, str]:
    found = {}
    files = list((root / "designs" / design).rglob("*.props")) + list((root / "runs" / design).rglob("*.props"))
    for f in files:
        try:
            t = f.read_text(encoding="utf-8")
        except OSError:
            continue
        found.setdefault(sha256_text(t), t)
    return found


def run_audit(root: Path = ROOT) -> Path:
    from .campaign import _results_dir

    out = _results_dir("killaudit")
    rep = {"limit_s": None, "matrices": []}
    from .formal import KILL_PDR_TIMEOUT

    rep["limit_s"] = KILL_PDR_TIMEOUT
    cache: dict[str, dict[str, str]] = {}
    for m in find_survivors_cached(root):
        d = load_design(root / "designs" / m["design"])
        texts = cache.setdefault(m["design"], _texts_by_hash(m["design"], root))
        det, missing = {}, []
        for name in m["survivors"]:
            h = m["inputs"].get(name)
            if name == "ref_props":
                det[name] = d.props_file.read_text(encoding="utf-8")
            elif h in texts:
                det[name] = texts[h]
            else:
                missing.append(name)
        rec = {
            "matrix": m["matrix"],
            "design": m["design"],
            "split": m["split"],
            "survivors_before": m["survivors"],
            "props_not_found": missing,
            "changes": [],
            "new_matrix": None,
        }
        if det:
            km = run_kill_matrix(d, det, split=m["split"], label="killaudit600", full_attribution=False)
            rec["new_matrix"] = km["run_dir"]
            old = json.loads((root / m["matrix"] / "kill_matrix.json").read_text(encoding="utf-8"))
            old_out = {(r["id"], n): r["detectors"][n]["outcome"] for r in old["rows"] for n in det}
            for r in km["rows"]:
                for n in det:
                    a, b = old_out.get((r["id"], n)), r["detectors"][n]["outcome"]
                    if a != b:
                        rec["changes"].append({"mutant": r["id"], "detector": n, "old": a, "new": b})
            rec["fell_back_now"] = {n: t["pdr_fell_back"] for n, t in km["timing"].items()}
        rep["matrices"].append(rec)
        write_json(out / "audit.json", rep)
    write_json(out / "audit.json", rep)
    L = [
        "# Audit of old kill matrices (survivors after a PDR fall-back)",
        "",
        f"Re-run offline at a kill-mode PDR limit of {rep['limit_s']} s, into new folders; old folders untouched.",
        "",
        "| Old matrix | Split | Detectors with survivors | Changed outcomes at 600 s | New matrix |",
        "|---|---|---|---|---|",
    ]
    for r in rep["matrices"]:
        ch = "; ".join(f"{c['mutant']} ({c['detector']}): {c['old']} -> {c['new']}" for c in r["changes"]) or "none"
        L.append(
            f"| {r['matrix']} | {r['split']} | {', '.join(r['survivors_before'])}"
            + (f" (props not found: {', '.join(r['props_not_found'])})" if r["props_not_found"] else "")
            + f" | {ch} | {r['new_matrix'] or '-'} |"
        )
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def find_survivors_cached(root: Path):
    return find_survivor_matrices(root)


if __name__ == "__main__":
    o = run_audit()
    print((o / "report.md").read_text(encoding="utf-8"))
    print("results:", o)
