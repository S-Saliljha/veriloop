"""Audits that close traceability gaps (reviewer, 2026-11-16 11:20).  No API calls.

* ``posthoc_full_judge``: would the FULL visible judge (testbench + every reference property, formal) have
  accepted the candidates a weak judge accepted as plausible-but-wrong?  A post-hoc check, not part of the campaign.
  Records that the formal half really ran (number of property checks, errors), so "no property failed" cannot be
  confused with "formal did not run".
* ``golden_reference``: run the current judge's golden formal (k-induction, lemma reuse, PDR; golden PDR limit 600 s)
  on each design's reference properties and record each property's status, so a claim like "all 35 reference
  assertions proven (unbounded)" can be made, or not, from a committed file.

    python -m veriloop posthoc-judge results/p5_nvidia --judge weak_ablation
    python -m veriloop golden-reference
"""

from __future__ import annotations

import datetime as _dt
import json
import shutil
import time
from pathlib import Path

from .design import load_design
from .evidence import write_json
from .formal import BOUNDED, ERROR, FAILED, PROVEN, run_formal
from .judge import PASS, run_sim

ROOT = Path(__file__).resolve().parent.parent


def _results_dir(kind: str, root: Path | None = None) -> Path:
    d = (Path(root) if root else ROOT / "results") / f"{_dt.datetime.now().strftime('%m%d-%H%M%S')}_{kind}"
    d.mkdir(parents=True, exist_ok=False)
    return d


def posthoc_full_judge(
    folder: Path, judge: str = "weak_ablation", final: str = "PLAUSIBLE_INCORRECT", out_root: Path | None = None
) -> Path:
    """Run the full judge on every candidate of ``folder`` whose case ended ``final`` under ``judge``."""
    folder = Path(folder)
    out = _results_dir("posthoc_full_judge", out_root)
    rows = []
    for f in sorted(folder.glob(f"*/{judge}/*.json")):
        if ".failed" in f.name:
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        res = r["result"]
        if res["final"] != final:
            continue
        att = next(a for a in res["attempts"] if a["outcome"] == final)
        d = load_design(ROOT / "designs" / r["design"])
        cand = Path(res["run_dir"]) / f"attempt_{att['n']}" / d.rtl[0].name
        keep = out / "candidates" / f"{r['design']}__{r['case']}.sv"
        keep.parent.mkdir(exist_ok=True)
        shutil.copy2(cand, keep)  # the exact file that was judged, kept with the result
        dm = d.with_rtl([keep.resolve()])
        t0 = time.perf_counter()
        sim = run_sim(dm, seed=1, with_props=False, run_dir=out / "work" / r["case"] / "sim")
        formal = run_formal(dm, mode="kill", jobs=2, run_dir=out / "work" / r["case"] / "formal")
        asserts = [x for x in formal.results if x.kind == "assert"]
        failed = sorted(x.name for x in asserts if x.status == FAILED)
        errors = sorted(x.name for x in asserts if x.status == ERROR)
        formal_ran = not formal.error and len(asserts) > 0 and not errors
        rows.append(
            {
                "design": r["design"],
                "case": r["case"],
                "model": r["model"],
                "equivalence": res.get("equivalence"),
                "equivalence_reset_held": res.get("equivalence_reset_held"),
                "testbench": sim.status,
                "testbench_reasons": sim.reasons[:3],
                "formal_error": formal.error,
                "properties_checked": len(asserts),
                "properties_failed": failed,
                "property_errors": errors,
                "formal_ran": formal_ran,
                "full_judge_accepts": bool(sim.status == PASS and formal_ran and not failed),
                "full_judge_rejects": bool(sim.status != PASS or failed),
                "wall_s": round(time.perf_counter() - t0, 1),
                "candidate": str(keep.relative_to(out)),
            }
        )
        print(
            f"{r['design']}/{r['case']}: testbench {sim.status}; formal {len(asserts)} assertions, failed {failed}, "
            f"ran={formal_ran}; full judge {'REJECTS' if rows[-1]['full_judge_rejects'] else 'ACCEPTS'}",
            flush=True,
        )
    write_json(
        out / "posthoc.json",
        {
            "source": folder.name,
            "judge_of_origin": judge,
            "candidates": rows,
            "rejected_by_full_judge": sum(1 for x in rows if x["full_judge_rejects"]),
            "total": len(rows),
        },
    )
    lines = [
        f"# Post-hoc full-judge check of the {final} candidates in `{folder.name}`",
        "",
        "A check after the campaign, not part of it. Full judge = the testbench (no properties) plus every reference "
        "property checked formally. `formal ran` is true only if no property check errored.",
        "",
        "| Design | Case | Equivalence | Testbench | Properties checked | Properties failed | Formal ran | Full judge |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for x in rows:
        lines.append(
            f"| {x['design']} | {x['case']} | {x['equivalence']} | {x['testbench']} | {x['properties_checked']} | "
            f"{', '.join(x['properties_failed']) or 'none'} | {x['formal_ran']} | "
            f"{'rejects' if x['full_judge_rejects'] else 'accepts'} |"
        )
    lines += [
        "",
        f"The full judge rejects {sum(1 for x in rows if x['full_judge_rejects'])} of {len(rows)} candidates.",
    ]
    (out / "posthoc.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def golden_reference(designs=("fifo", "rr_arbiter", "uart_tx")) -> Path:
    """Golden formal on each design's reference properties with the current judge."""
    out = _results_dir("golden_reference")
    data, lines = (
        {},
        [
            "# Golden formal on the reference properties (current judge)",
            "",
            "k-induction first, then lemma reuse, then PDR for what is still bounded (golden PDR limit 600 s). "
            "PROVEN = unbounded proof; BOUNDED = no failure found within the depth only.",
            "",
            "| Design | Assertions | PROVEN | BOUNDED | FAILED | ERROR | Covers reached | Checks within 2x of their limit |",
            "|---|---|---|---|---|---|---|---|",
        ],
    )
    for dn in designs:
        d = load_design(ROOT / "designs" / dn)
        t0 = time.perf_counter()
        rep = run_formal(d, run_dir=out / "work" / dn)
        asserts = [x for x in rep.results if x.kind == "assert"]
        covers = [x for x in rep.results if x.kind == "cover"]
        by = {s: sorted(x.name for x in asserts if x.status == s) for s in (PROVEN, BOUNDED, FAILED, ERROR)}
        data[dn] = {
            "error": rep.error,
            "assertions": len(asserts),
            "by_status": by,
            "covers": len(covers),
            "covers_reached": sum(1 for x in covers if x.status == "REACHED"),
            "near_limit": len(rep.near_limit()),
            "wall_s": round(time.perf_counter() - t0, 1),
            "properties": [
                {"name": x.name, "kind": x.kind, "status": x.status, "detail": x.detail, "wall_s": x.wall_s}
                for x in rep.results
            ],
        }
        lines.append(
            f"| {dn} | {len(asserts)} | {len(by[PROVEN])} | {len(by[BOUNDED])} | {len(by[FAILED])} | {len(by[ERROR])} | "
            f"{data[dn]['covers_reached']}/{len(covers)} | {data[dn]['near_limit']} |"
        )
        print(
            dn, {k: len(v) for k, v in by.items()}, "covers", data[dn]["covers_reached"], "/", len(covers), flush=True
        )
    total = sum(v["assertions"] for v in data.values())
    proven = sum(len(v["by_status"][PROVEN]) for v in data.values())
    data["_summary"] = {"assertions": total, "proven": proven, "all_proven_unbounded": proven == total and total > 0}
    lines += [
        "",
        f"**{proven} of {total} reference assertions are PROVEN (unbounded).**"
        + ("" if proven == total else " The rest are listed per design in golden.json."),
    ]
    write_json(out / "golden.json", data)
    (out / "golden.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
