"""The frozen plan for the repair campaign (P4b c; reviewer ruling 2026-11-15 00:05).

Two visible-judge strengths, the same rule for every design:

  * ``full``           testbench + all reference properties;
  * ``weak_ablation``  the design's ablation property set (committed 2026-11-13, before any
                       realistic bug existed), formal only, no testbench.

Cases: the frozen realistic bugs (``designs/<d>/bugs``) and the dev-split mutant cases chosen
by ``campaign.repair_cases``.  A case is run under a judge only if the buggy design FAILS that
judge at the start (otherwise the model has no failure to work from).  Cases that pass a judge
from the start are reported as blind to it; for the weak judge that count is a result.

    python -m veriloop repair-plan designs/<d>      # eligibility (no API) + freeze

writes ``designs/<d>/repair_plan.json`` with every file hashed on LF-normalised text and a seal.
"""
from __future__ import annotations

import datetime as _dt
import difflib
import hashlib
import json
from pathlib import Path

from .bugs import lf_sha256, load_bugs, verify_frozen
from .design import Design
from .evidence import new_run_dir, write_json
from .mutate import Mutant
from .qualify import load_manifest
from .repair import FULL_JUDGE, VisibleJudge, collect_evidence, visible_pass

ABLATIONS = {"fifo": "control_only", "rr_arbiter": "safety_only", "uart_tx": "no_data"}
MUTANT_CASES = 6
PLAN = "repair_plan.json"


def judges(design: Design) -> dict[str, VisibleJudge]:
    abl = design.root / "props" / f"ablation_{ABLATIONS[design.name]}.props"
    return {"full": FULL_JUDGE,
            "weak_ablation": VisibleJudge("weak_ablation", abl.read_text(encoding="utf-8"), testbench=False)}


def judge_files(design: Design) -> dict[str, dict]:
    """What each judge reads, for the frozen plan."""
    abl = design.root / "props" / f"ablation_{ABLATIONS[design.name]}.props"
    tb = list(design.tb_files)
    return {"full": {"props": design.props_file.relative_to(design.root).as_posix(), "testbench": True,
                     "sha256_lf": {p.relative_to(design.root).as_posix(): lf_sha256(p) for p in [design.props_file, *tb]}},
            "weak_ablation": {"props": abl.relative_to(design.root).as_posix(), "testbench": False,
                              "sha256_lf": {abl.relative_to(design.root).as_posix(): lf_sha256(abl)}}}


def _changed_lines(a: str, b: str) -> int:
    d = [l for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
         if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    return max(sum(l[0] == "-" for l in d), sum(l[0] == "+" for l in d))


def cases(design: Design, work: Path) -> list[dict]:
    """All candidate repair cases: frozen realistic bugs + hash-ordered dev mutants (RTL written to work)."""
    from .campaign import repair_cases          # local import: campaign imports repair, not this module
    bad = verify_frozen(design)
    if bad:
        raise ValueError(f"{design.name}: realistic bugs do not match their frozen hashes: {bad}")
    bm = load_bugs(design)
    if not bm.get("seal"):
        raise ValueError(f"{design.name}: realistic bugs are not frozen yet (python -m veriloop bugs-freeze)")
    out = [{"id": b["id"], "kind": "realistic", "category": b["category"], "lines_changed": b["lines_changed"],
            "size": b["size"], "path": design.root / b["file"], "sha256_lf": b["sha256"]} for b in bm["bugs"]]
    m = load_manifest(design)
    rtl = next(r for r in design.rtl if r.name == m["reference_rtl"])
    src = rtl.read_bytes()
    for e in repair_cases(design, MUTANT_CASES):
        mut = Mutant(**{k: e[k] for k in ("id", "family", "line", "original", "replacement", "start", "end",
                                          "sha256", "description")})
        p = work / "mutants" / e["id"] / rtl.name
        p.parent.mkdir(parents=True)
        p.write_bytes(mut.apply(src))
        n = _changed_lines(src.decode("utf-8").replace("\r\n", "\n"), mut.apply(src).decode("utf-8").replace("\r\n", "\n"))
        out.append({"id": e["id"], "kind": "mutant", "category": e["family"], "lines_changed": n,
                    "size": "single-line" if n == 1 else "multi-line", "path": p, "sha256": e["sha256"]})
    return out


def build_plan(design: Design) -> Path:
    """Eligibility of every case under every judge (no API), then a frozen plan file."""
    target = design.root / PLAN
    if target.exists():
        raise ValueError(f"{target} exists: the plan is frozen; write a new one under a new name if needed")
    rd = new_run_dir("repairplan", design.name)
    js = judges(design)
    rows = []
    for c in cases(design, rd):
        row = {k: v for k, v in c.items() if k != "path"}
        for name, j in js.items():
            _, failed, tb_status, _ = collect_evidence(design, c["path"], rd / c["id"] / name, j)
            fails = not visible_pass(j, tb_status, failed)
            row[name] = {"fails_at_start": fails, "tb_status": tb_status, "props_failed": failed}
        rows.append(row)
        print(f"{c['id']:14} {c['kind']:9} {c['size']:11} full={'FAIL' if row['full']['fails_at_start'] else 'pass'} "
              f"weak={'FAIL' if row['weak_ablation']['fails_at_start'] else 'pass (blind)'}", flush=True)
    plan = {"design": design.name,
            "rule": "a case is run under a judge only if the buggy design fails that judge at the start",
            "judges": judge_files(design),
            "realistic_bugs_seal": load_bugs(design)["seal"],
            "mutant_heldout_seal": load_manifest(design)["heldout_seal"],
            "cases": rows,
            "case_lists": {n: [r["id"] for r in rows if r[n]["fails_at_start"]] for n in js},
            "blind": {n: [r["id"] for r in rows if not r[n]["fails_at_start"]] for n in js},
            "eligibility_run": f"runs/{design.name}/{rd.name}",
            "frozen_at": _dt.datetime.now().strftime("%Y-%m-%d %H:%M")}
    plan["seal"] = hashlib.sha256(json.dumps({k: plan[k] for k in ("judges", "case_lists", "realistic_bugs_seal",
                                                                   "mutant_heldout_seal")},
                                             sort_keys=True).encode()).hexdigest()
    write_json(rd / "eligibility.json", plan)
    target.write_bytes((json.dumps(plan, indent=1) + "\n").encode("utf-8"))
    print(f"{design.name}: full {len(plan['case_lists']['full'])} cases, weak_ablation "
          f"{len(plan['case_lists']['weak_ablation'])} cases, weak-blind {len(plan['blind']['weak_ablation'])}; "
          f"seal {plan['seal'][:16]}...")
    return target
