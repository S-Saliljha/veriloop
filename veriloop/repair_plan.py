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
        p.parent.mkdir(parents=True, exist_ok=True)       # idempotent: a resumed run rebuilds the same files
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


# ---------------------------------------------------------------- running a plan
INFRA_FINALS = ("PROVIDER_ERROR", "TRUNCATED", "TOOL_ERROR")


def verify_plan(design: Design) -> dict:
    """Load the frozen plan and check that every input still matches its hash and seal."""
    plan = json.loads((design.root / PLAN).read_text(encoding="utf-8"))
    for name, j in plan["judges"].items():
        for rel, h in j["sha256_lf"].items():
            if lf_sha256(design.root / rel) != h:
                raise ValueError(f"{design.name}: {rel} changed since the plan was frozen")
    if plan["realistic_bugs_seal"] != load_bugs(design)["seal"]:
        raise ValueError(f"{design.name}: the realistic bugs changed since the plan was frozen")
    if plan["mutant_heldout_seal"] != load_manifest(design)["heldout_seal"]:
        raise ValueError(f"{design.name}: the mutant manifest changed since the plan was frozen")
    return plan


def run_cases(design: Design, client, judge_name: str, out: Path, *, case_ids=None, max_tokens: int,
              attempts: int = 3, retry_infra: bool = False, label: str = "") -> list[dict]:
    """Run the frozen plan's eligible cases under one judge with one model.

    One checkpoint per case (``out/<design>/<judge>/<case>.json``); a finished case is never re-run, and a
    case that ended on infrastructure (provider error, TRUNCATED) is re-run only with ``retry_infra``
    (the old checkpoint is kept as ``.failedN.json``).  Infrastructure never counts against a model.
    """
    from .repair import repair_case
    out = Path(out).resolve()          # absolute: the judges run their tools from inside their folders
    plan = verify_plan(design)
    eligible = plan["case_lists"][judge_name]
    wanted = [c for c in eligible if not case_ids or c in case_ids]
    unknown = [c for c in (case_ids or []) if c not in eligible]
    if unknown:
        raise ValueError(f"{design.name}: not eligible under {judge_name} (fails the judge at the start): {unknown}")
    judge = judges(design)[judge_name]
    ck = out / design.name / judge_name
    ck.mkdir(parents=True, exist_ok=True)
    by_id = {c["id"]: c for c in cases(design, out / "_cases" / design.name)}
    rows = []
    for cid in wanted:
        path = ck / f"{cid}.json"
        if path.exists():
            old = json.loads(path.read_text(encoding="utf-8"))
            if old["result"]["final"] not in INFRA_FINALS or not retry_infra:
                rows.append(old)
                continue
            n = 1
            while (ck / f"{cid}.failed{n}.json").exists():
                n += 1
            path.replace(ck / f"{cid}.failed{n}.json")
        c = by_id[cid]
        stale = ck / "work" / cid
        if stale.exists():          # left by an infrastructure failure or a crashed run: keep it as evidence
            n = 1
            while (ck / "work" / f"{cid}.failed{n}").exists():
                n += 1
            stale.rename(ck / "work" / f"{cid}.failed{n}")
        r = repair_case(design, c["path"], client, ck / "work" / cid, case_id=cid, attempts=attempts,
                        max_tokens=max_tokens, judge=judge)
        from dataclasses import asdict
        row = {"design": design.name, "case": cid, "kind": c["kind"], "size": c["size"],
               "category": c["category"], "judge": judge_name, "model": client.label, "label": label,
               "max_tokens": max_tokens, "result": asdict(r)}
        path.write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")
        rows.append(row)
        calls = "; ".join(f"{u['purpose']}: prompt {u.get('prompt_tokens')} reasoning "
                          f"{(u.get('completion_tokens_details') or {}).get('reasoning_tokens')} completion "
                          f"{u.get('completion_tokens')} finish {u.get('finish_reason')}" for u in r.usage)
        print(f"{design.name}/{cid} [{judge_name}] -> {r.final} (attempts {len(r.attempts)})  {calls}", flush=True)
    return rows


# ---------------------------------------------------------------- reporting
SOLVED = ("CORRECT", "CORRECT_BOUNDED")
VISIBLE_PASS = SOLVED + ("PLAUSIBLE_INCORRECT", "RESET_ONLY_DIFFERENCE")


def _tally(rows: list[dict]) -> dict:
    from collections import Counter
    c = Counter(r["result"]["final"] for r in rows)
    infra = sum(c[k] for k in INFRA_FINALS)
    visible = sum(c[k] for k in VISIBLE_PASS)
    return {"cases": len(rows), "counts": dict(c), "infra": infra, "scored": len(rows) - infra,
            "solved": sum(c[k] for k in SOLVED), "visible_pass": visible, "plausible_incorrect": c["PLAUSIBLE_INCORRECT"],
            "reset_only": c["RESET_ONLY_DIFFERENCE"]}


def repair_report(out: Path) -> Path:
    """Report of one repair run folder (one model): n and Wilson 95% intervals for every rate.

    Infrastructure outcomes (provider error, TRUNCATED, TOOL_ERROR) are never counted against the model:
    rates are over scored case-runs only, and the infrastructure count is shown beside them.
    """
    from .stats import fmt_rate
    out = Path(out)
    rows = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(out.glob("*/*/*.json"))
            if ".failed" not in f.name]
    model = rows[0]["model"] if rows else "?"
    mx = sorted({r["max_tokens"] for r in rows})
    ver = sorted({r["result"]["repair_prompt_version"] for r in rows})
    L = [f"# Repair campaign: {model}", "",
         f"Repair prompt {', '.join(ver)}; reply budget {', '.join(map(str, mx))} tokens; up to 3 attempts per case; "
         f"one run per case, so n is the number of case-runs. Intervals are Wilson 95%. Infrastructure outcomes "
         f"(provider error, TRUNCATED = cut off by the reply budget, tool error) are never counted against the model; "
         f"rates are over scored case-runs (cases minus infrastructure), with the infrastructure count beside them.", ""]

    def line(name, rs):
        t = _tally(rs)
        wi = fmt_rate(t["plausible_incorrect"], t["visible_pass"]) if t["visible_pass"] else "-"
        return (f"| {name} | {t['cases']} | {t['infra']} | {t['scored']} | {fmt_rate(t['solved'], t['scored']) if t['scored'] else '-'} | "
                f"{t['counts'].get('VISIBLE_FAIL', 0)} | {t['visible_pass']} | {t['plausible_incorrect']} | {wi} | {t['reset_only']} |")

    head = ["| Group | Case-runs | Infra | Scored | Solved (CORRECT) of scored | Visible fail | Passed the visible judge | "
            "PLAUSIBLE_INCORRECT | Not equivalent, of the visible passes | Reset-only |", "|---|---|---|---|---|---|---|---|---|---|"]
    L += ["## Per judge and design", ""] + head
    for jn in ("full", "weak_ablation"):
        for dn in sorted({r["design"] for r in rows}):
            rs = [r for r in rows if r["judge"] == jn and r["design"] == dn]
            if rs:
                L.append(line(f"{jn} / {dn}", rs))
        L.append(line(f"**{jn} / all designs**", [r for r in rows if r["judge"] == jn]))
    L += ["", "The weak-judge rate pooled across designs is the one to quote; the arbiter's weak-judge n is small "
              "(2 cases the weak judge can see) and is never quoted on its own.", "",
          "## Split by kind and size", ""] + head
    for jn in ("full", "weak_ablation"):
        for key, vals in (("kind", ("realistic", "mutant")), ("size", ("single-line", "multi-line"))):
            for v in vals:
                rs = [r for r in rows if r["judge"] == jn and r[key] == v]
                if rs:
                    L.append(line(f"{jn} / {v}", rs))
    from collections import Counter
    L += ["", "## Infrastructure and truncation", ""]
    infra = [r for r in rows if r["result"]["final"] in INFRA_FINALS]
    L.append(f"{len(infra)} of {len(rows)} case-runs ended on infrastructure: "
             + (", ".join(f"{r['design']}/{r['case']} [{r['judge']}] {r['result']['final']}" for r in infra) or "none") + ".")
    calls = [json.loads(l) for f in sorted((out / "cassettes").glob("*.jsonl")) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    ok = [e for e in calls if e.get("ok") and str(e.get("purpose", "")).startswith("repair_")]
    cut = [e for e in ok if e.get("finish_reason") == "length"]
    err = Counter(e.get("error_code") for e in calls if not e.get("ok"))
    rt = lambda e: ((e.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0  # noqa: E731
    fin = sorted(rt(e) for e in ok if e.get("finish_reason") != "length")
    L += [f"Successful model replies: {len(ok)}; cut off by the reply budget: {len(cut)} ({100 * len(cut) / max(1, len(ok)):.0f}%). "
          f"Failed calls by code: {dict(err) or 'none'}.",
          f"Hidden-reasoning tokens: cut-off replies {sorted(rt(e) for e in cut)}; finished replies median "
          f"{fin[len(fin) // 2] if fin else '-'}, max {fin[-1] if fin else '-'}.",
          "Truncation hits the cases where the model reasons most, so excluding those case-runs as infrastructure "
          "flatters the solved rate; read the solved rates with that in mind.", "",
          "## Case-runs that did not solve", "", "| Judge | Design | Case | Kind | Size | Outcome | Attempts |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["result"]["final"] not in SOLVED:
            L.append(f"| {r['judge']} | {r['design']} | {r['case']} | {r['kind']} | {r['size']} | {r['result']['final']} | "
                     f"{', '.join(a['outcome'] for a in r['result']['attempts'])} |")
    path = out / "report.md"
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path
