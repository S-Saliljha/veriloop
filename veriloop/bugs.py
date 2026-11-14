"""Hand-written realistic bugs (P4b b): check that each one is a fair repair case.

Bugs live in ``designs/<d>/bugs/<ID>.sv`` (a full buggy copy of the reference RTL)
with ``designs/<d>/bugs/bugs.json``.  A bug is a fair repair case only if

  * it compiles with the reference's ports (the repair guard would accept it);
  * the FULL visible judge catches it (testbench fails or a reference property fails),
    otherwise the model gets no evidence to work from; and
  * it is NOT equivalent to the reference, otherwise there is nothing to repair.

    python -m veriloop bugs-check designs/<d>

Every bug that one half of the visible judge misses (the testbench, or the reference
properties, or both) is appended to ``docs/JUDGE_ESCAPES.md``, so the judge's blind
spots can be analysed over time.  Re-log an existing report with
``python -m veriloop bugs-check --log-only runs/<d>/<time>_bugcheck/bugcheck.json``.
"""
from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

from .design import Design, ElaborationError, elaborate_ports
from .equiv import DIFFERENT, check_equivalence
from .evidence import new_run_dir, write_json
from .judge import PASS
from .repair import FULL_JUDGE, collect_evidence


def load_bugs(design: Design) -> dict:
    return json.loads((design.root / "bugs" / "bugs.json").read_text(encoding="utf-8"))


def check_bug(design: Design, path: Path, work: Path) -> dict:
    row = {"compiles": True, "ports_same": True, "tb_status": "", "props_failed": [], "visible_caught": False,
           "equivalence": "", "fair_case": False, "problem": ""}
    ref_ports, _ = elaborate_ports(design)
    try:
        ports, _ = elaborate_ports(design.with_rtl([path]))
    except ElaborationError as exc:
        row.update(compiles=False, problem="does not compile: " + str(exc).splitlines()[0][:200])
        return row
    sig = lambda ps: [(p.name, p.direction, p.width) for p in ps.values()]  # noqa: E731
    if sig(ports) != sig(ref_ports):
        row.update(ports_same=False, problem="ports differ from the reference")
        return row
    _, failed, tb_status, _ = collect_evidence(design, path, work / "visible", FULL_JUDGE)
    row.update(tb_status=tb_status, props_failed=failed, tb_caught=(tb_status != PASS), props_caught=bool(failed),
               visible_caught=(tb_status != PASS or bool(failed)))
    eq = check_equivalence(design, path, work / "equiv")
    row["equivalence"] = eq.status
    row["fair_case"] = row["visible_caught"] and eq.status == DIFFERENT
    if not row["visible_caught"]:
        row["problem"] = "the full visible judge does not catch it"
    elif eq.status != DIFFERENT:
        row["problem"] = f"equivalence is {eq.status}, not DIFFERENT"
    return row


ESCAPES = Path(__file__).resolve().parent.parent / "docs" / "JUDGE_ESCAPES.md"
_HEADER = """# Judge escapes (bugs a visible detector misses)

Append-only; written by `python -m veriloop bugs-check`. One row per bug that the
testbench, the reference properties, or both, fail to catch. A row is a blind spot of
the judge, not of a model. Analyse here; do not tune held-out material from it.

| Logged | Design | Bug | Category | Missed by | Caught by | Equivalence | Evidence |
|---|---|---|---|---|---|---|---|
"""


def escapes(rows: list[dict]) -> list[dict]:
    """Rows where the testbench or the reference properties (or both) missed the bug."""
    out = []
    for r in rows:
        tb = r.get("tb_caught", r.get("tb_status") not in ("", PASS))
        props = r.get("props_caught", bool(r.get("props_failed")))
        if r.get("compiles", True) and r.get("ports_same", True) and not (tb and props):
            missed = [n for n, c in (("testbench", tb), ("reference properties", props)) if not c]
            caught = [n for n, c in (("testbench", tb), ("reference properties", props)) if c]
            out.append({**r, "missed_by": missed, "caught_by": caught})
    return out


def log_escapes(report: Path) -> int:
    """Append the escapes of one bugcheck.json to docs/JUDGE_ESCAPES.md; skip rows already logged."""
    data = json.loads(Path(report).read_text(encoding="utf-8"))
    ESCAPES.parent.mkdir(exist_ok=True)
    text = ESCAPES.read_text(encoding="utf-8") if ESCAPES.exists() else _HEADER
    stamp = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    run = Path(report).parent.name
    added = 0
    for e in escapes(data["rows"]):
        key = f"| {data['design']} | {e['id']} |"
        evidence = f"runs/{data['design']}/{run}"
        if key in text and evidence in text.split(key, 1)[1].split("\n", 1)[0]:
            continue                                   # this run's row is already there
        text += (f"| {stamp} | {data['design']} | {e['id']} | {e['category']} | {', '.join(e['missed_by'])} | "
                 f"{', '.join(e['caught_by']) or 'nothing'} | {e['equivalence']} | `{evidence}` |\n")
        added += 1
    ESCAPES.write_text(text, encoding="utf-8")
    return added


def check_bugs(design: Design) -> Path:
    rd = new_run_dir("bugcheck", design.name)
    manifest = load_bugs(design)
    rows = []
    for b in manifest["bugs"]:
        r = {"id": b["id"], "category": b["category"], **check_bug(design, design.root / b["file"], rd / b["id"])}
        rows.append(r)
        print(f"{b['id']:12} visible={'CAUGHT' if r['visible_caught'] else 'missed'} (tb {r['tb_status']}, "
              f"{len(r['props_failed'])} props) equiv={r['equivalence']} fair={r['fair_case']} {r['problem']}",
              flush=True)
    write_json(rd / "bugcheck.json", {"design": design.name, "status": manifest.get("status", ""), "rows": rows,
                                      "fair": sum(r["fair_case"] for r in rows), "total": len(rows)})
    print(f"fair cases: {sum(r['fair_case'] for r in rows)}/{len(rows)}   report: {rd / 'bugcheck.json'}")
    n = log_escapes(rd / "bugcheck.json")
    print(f"judge escapes logged to {ESCAPES.name}: {n}")
    return rd
