"""Offline helper-cap sensitivity analysis (reviewer's request, 2026-11-26).  No API, no new model answer.

Grammar v5 allows at most ``MAX_HELPERS`` (4) helper registers per answer.  On a register-based design (the APB timer) the
models often declare more, and the gate drops the extra helpers and every property that reads one of them.  This asks:
"is the gap the grammar or the model?"

For every OK route-A sample of a finished campaign folder:
1. From the sample's recorded ``gate_dropped`` list, take the helpers dropped ONLY for the cap ("too many helper registers")
   and the properties dropped only because they read one of those helpers ("unknown name <over-cap helper>").
2. Re-gate them with the cap raised to ``cap`` (default 8), on top of the helpers the gate accepted (from ``gated.props``).
   A property may still be rejected for another reason: that is reported, not fixed.
3. Golden-check the newly accepted properties on the reference (same judge, same limits, sealed assumptions) and keep the
   PROVEN, non-vacuous asserts and REACHED covers.
4. Score, on the sealed HELD-OUT mutants, route A as recorded (``final.props``) next to route A + the kept recovered
   properties, in one kill matrix.  Samples with no cap drop are not re-scored: their recorded route-A score is used as is.

This is a SENSITIVITY analysis (a grammar the models were not given): labelled as such, never the headline, never used to
change the grammar.  Old folders are never edited; everything goes to a new ``results/<time>_helpercap`` folder.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from pathlib import Path

from . import gen_sva
from .campaign import ROOT, _results_dir
from .design import elaborate_ports, load_design
from .evidence import safe_name, write_json
from .formal import KILL_PDR_TIMEOUT
from .gen_sva import _classify, _gate, _safe_split, _write_props
from .qualify import HELDOUT, load_manifest, run_kill_matrix
from .stats import fmt_rate
from .sva_subset import _is_helper_item

CAP_ERROR = "too many helper registers"


@contextmanager
def raised_cap(cap: int):
    """The cap is enforced only by the gate (``gen_sva._gate``); formal and the monitor compiler take any number."""
    old = gen_sva.MAX_HELPERS
    gen_sva.MAX_HELPERS = cap
    try:
        yield
    finally:
        gen_sva.MAX_HELPERS = old


def cap_drops(gate_dropped: list[dict]) -> tuple[list[str], list[str], dict]:
    """Split a sample's gate drops into (over-cap helper texts, property texts dropped only for reading one, reason counts)."""
    helpers, names, props, reasons = [], [], [], {}
    for x in gate_dropped:
        if CAP_ERROR in x["error"]:
            helpers.append(x["text"])
            m = re.search(r"helper\s+(\w+)", x["text"])
            if m:
                names.append(m.group(1))
    for x in gate_dropped:
        e = x["error"]
        if CAP_ERROR in e:
            key = "helper cap (the helper itself)"
        else:
            m = re.search(r"unknown name '?(\w+)", e)
            if m and m.group(1) in names:
                key = "reads an over-cap helper"
                props.append(x["text"])
            elif m:
                key = "internal or undeclared name"
            elif "$past" in e:
                key = "$past of an expression"
            else:
                key = "other"
        reasons[key] = reasons.get(key, 0) + 1
    return helpers, props, reasons


STORED_CHARS = 300  # gen_sva stores each gate_dropped text cut to its first 300 characters


def full_texts(gate_dropped: list[dict], run_dir: Path) -> tuple[list[dict], int]:
    """Undo the 300-character cut in ``gate_dropped``: the dropped items come from the newest reply in the run folder
    (``response_<k>.txt``), so each cut text is matched, as a prefix, against that reply's items (then older replies).
    Returns (the list with full texts, number of cut texts that could not be found; those stay cut)."""
    replies = sorted(Path(run_dir).glob("response_[0-9]*.txt"), key=lambda p: int(p.stem.split("_")[1]), reverse=True)
    pools = [[it.strip() for it in _safe_split(gen_sva.extract_block(p.read_text(encoding="utf-8")))] for p in replies]
    out, missing = [], 0
    for x in gate_dropped:
        t = x["text"]
        if len(t) >= STORED_CHARS:
            hit = next((it for pool in pools for it in pool if it.startswith(t)), None)
            if hit is None:
                missing += 1
            else:
                t = hit
        out.append({**x, "text": t})
    return out, missing


def helper_cap_rescore(srcs: list[Path], *, cap: int = 8, designs: list[str] | None = None) -> Path:
    out = _results_dir("helpercap")
    rep = {
        "sources": [Path(s).name for s in srcs],
        "cap": cap,
        "grammar_cap": gen_sva.MAX_HELPERS,
        "kill_limit_s": KILL_PDR_TIMEOUT,
        "samples": [],
        "designs": {},
    }

    def save():
        write_json(out / "results.json", rep)
        (out / "report.md").write_text(render(rep), encoding="utf-8")

    for src in map(Path, srcs):
        sr = json.loads((src / "results.json").read_text(encoding="utf-8"))
        grammar = sr.get("grammar", "v5")
        for dn, sec in sr["sva"].items():
            if designs and dn not in designs:
                continue
            d = load_design(ROOT / "designs" / dn)
            ports, params = elaborate_ports(d)
            for e in sec["samples"]:
                g = e["gen"]
                if e.get("route", "plain") != "plain" or g["status"] != "OK" or not g.get("props_file"):
                    continue
                rec = {
                    "design": dn,
                    "model": e["model"],
                    "sample": int(e["sample"]),
                    "source": src.name,
                    "props_file": g["props_file"],
                    "gate_rejected_first": g.get("gate_rejected_first"),
                    "gate_dropped": len(g.get("gate_dropped", [])),
                    "recorded_heldout": e.get("heldout"),
                }
                dropped, rec["texts_not_restored"] = (
                    full_texts(g.get("gate_dropped", []), g["run_dir"]) if g.get("gate_dropped") else ([], 0)
                )
                h_txt, p_txt, reasons = cap_drops(dropped)
                rec.update(reasons=reasons, cap_helpers=len(h_txt), cap_props=len(p_txt))
                if h_txt:
                    rd = Path(g["run_dir"])
                    hl: list = []
                    accepted, _ = _gate(
                        _safe_split((rd / "gated.props").read_text(encoding="utf-8")), ports, params, grammar, hl
                    )
                    with raised_cap(cap):
                        ok, bad = _gate(h_txt + p_txt, ports, params, grammar, hl)
                    # A dropped draft whose label the gate accepted later (the model re-sent it in a fix round without the
                    # over-cap helper) is superseded: the accepted version is already in route A.  Same label twice: keep the first.
                    taken, fresh = {q.name for q, _ in accepted}, []
                    rec["superseded"] = []
                    for q, it in ok:
                        if q.name in taken:
                            rec["superseded"].append(q.name)
                        else:
                            taken.add(q.name)
                            fresh.append((q, it))
                    ok = fresh
                    rec["helpers_total"] = len(hl)
                    rec["regated_ok"] = [p.name for p, _ in ok]
                    rec["regated_still_rejected"] = [{"text": t[:160], "error": err} for t, err in bad]
                    tag = f"{safe_name(e['model'])}_s{e['sample']}"
                    kept = []
                    if ok:
                        v = _classify(d, ok, out / "runs" / dn / tag, helpers=hl)
                        if "error" in v:
                            rec["error"] = v["error"]
                        else:
                            kept = [(p, it) for p, it in v["keep"]]
                            for k in ("failed", "vacuous", "bounded", "errors"):
                                rec[f"recovered_{k}"] = [p.name for p, _ in v[k]]
                    rec["recovered_kept"] = [p.name for p, _ in kept]
                    rec["recovered_kept_asserts"] = sum(1 for p, _ in kept if p.kind == "assert")
                    base = _gate(
                        _safe_split(Path(g["props_file"]).read_text(encoding="utf-8")), ports, params, grammar, []
                    )[0]
                    f = out / "props" / f"{dn}__{tag}_cap{cap}.props"
                    f.parent.mkdir(parents=True, exist_ok=True)
                    _write_props(
                        f,
                        list(base) + kept,
                        f"{e['model']} (sample {e['sample']}) + helper cap {cap} (sensitivity)",
                        hl,
                    )
                    rec["cap_file"] = str(f)
                rep["samples"].append(rec)
                save()
            rows = [
                r
                for r in rep["samples"]
                if r["design"] == dn and r["source"] == src.name and r.get("cap_file") and r.get("recovered_kept")
            ]
            if not rows:
                continue
            # Short detector names and run label: the kill matrix nests mutant/detector/property/sby/job/model folders, and long
            # model + property names exceed the Windows 260-character path limit (SymbiYosys then fails: a tool error, INVALID).
            det, col = {}, {}
            for i, r in enumerate(rows):
                a, c = f"r{i}", f"r{i}c"
                det[a] = Path(r["props_file"]).read_text(encoding="utf-8")
                det[c] = Path(r["cap_file"]).read_text(encoding="utf-8")
                col[id(r)] = (a, c)
            km = run_kill_matrix(d, det, split=HELDOUT, label="hcap", full_attribution=False)
            summ = km["summary"][HELDOUT]
            for r in rows:
                a, c = col[id(r)]
                r["heldout_route_a"], r["heldout_cap"], r["kill_columns"] = summ[a], summ[c], [a, c]
            rep["designs"].setdefault(dn, {})[src.name] = {
                "kill_matrix": km["run_dir"],
                "heldout_seal": load_manifest(d)["heldout_seal"],
            }
            save()
    save()
    return out


def scores(r: dict) -> tuple[dict | None, dict | None]:
    """(route A, with the raised cap) held-out scores of one sample; None = not computed.
    A sample with no recovered property keeps its recorded score in both columns (nothing was added, nothing to re-run).
    A sample WITH recovered properties needs its kill matrix: if that is missing (e.g. an interrupted run), both are None,
    never the recorded value, so an unfinished matrix cannot pass for a result."""
    if r.get("recovered_kept"):
        return r.get("heldout_route_a"), r.get("heldout_cap")
    rec = r.get("recorded_heldout")
    return rec, rec


def render(rep: dict) -> str:
    cap = rep["cap"]
    L = [
        f"# Helper-cap sensitivity (cap {cap}; the grammar used has cap {rep['grammar_cap']}): SENSITIVITY, not the headline",
        "",
        f"Sources: {', '.join('`results/' + s + '`' for s in rep['sources'])}. Offline: the model's answers are unchanged. Only the helpers the gate "
        f"dropped for the cap and the properties dropped only because they read one were re-gated with a cap of {cap}, golden-checked on the reference "
        f"(sealed assumptions, same limits) and the proven, non-vacuous ones added to route A. Kill-mode PDR limit {rep['kill_limit_s']} s; held-out mutants.",
        "",
        "| Design | Model | Sample | First-try gate rejections | Dropped after fixes | Drop reasons | Over-cap helpers / props reading them | Re-gated OK / still rejected | Recovered: kept / failed / vacuous / bounded / errors | Route A held-out | With cap "
        + str(cap)
        + " held-out |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]

    def f(x):
        return fmt_rate(x["killed"], x["valid"]) if x else "not computed"

    for r in rep["samples"]:
        rs = "; ".join(f"{k} {v}" for k, v in r["reasons"].items()) or "-"
        rec = (
            (
                f"{len(r.get('recovered_kept', []))} ({r.get('recovered_kept_asserts', 0)} asserts) / {len(r.get('recovered_failed', []))} / "
                f"{len(r.get('recovered_vacuous', []))} / {len(r.get('recovered_bounded', []))} / {len(r.get('recovered_errors', []))}"
            )
            if r.get("cap_file")
            else "-"
        )
        rg = (
            f"{len(r.get('regated_ok', []))} / {len(r.get('regated_still_rejected', []))} / {len(r.get('superseded', []))}"
            if r.get("cap_file")
            else "-"
        )
        ra, rc = scores(r)
        L.append(
            f"| {r['design']} | {r['model']} | s{r['sample']} | {r['gate_rejected_first']} | {r['gate_dropped']} | {rs} | "
            f"{r['cap_helpers']} / {r['cap_props']} | {rg} | {rec} | {f(ra)} | {f(rc)} |"
        )
    L += [
        "",
        "Route A for a sample without recovered properties is its recorded campaign score (no re-run). Pooled intervals share the same mutants, so they are too narrow.",
        "",
    ]
    for dn in sorted({r["design"] for r in rep["samples"]}):
        for m in sorted({r["model"] for r in rep["samples"] if r["design"] == dn}):
            rs = [r for r in rep["samples"] if r["design"] == dn and r["model"] == m]
            # Pool only samples with BOTH scores computed, so the two pooled rates cover the same samples.
            both = [scores(r) for r in rs]
            missing = [f"s{r['sample']}" for r, (a, c) in zip(rs, both) if not (a and c)]
            both = [(a, c) for a, c in both if a and c]
            ka, na = sum(a["killed"] for a, _ in both), sum(a["valid"] for a, _ in both)
            kc, nc = sum(c["killed"] for _, c in both), sum(c["valid"] for _, c in both)
            tried = sum(len(r.get("regated_ok", [])) for r in rs)
            kept = sum(len(r.get("recovered_kept", [])) for r in rs)
            pool = (
                f"route A {fmt_rate(ka, na)}; with a helper cap of {cap} (sensitivity; not the grammar used) {fmt_rate(kc, nc)}"
                if both
                else "no sample computed"
            )
            miss = f"; NOT COMPUTED (left out of both pooled rates): {', '.join(missing)}" if missing else ""
            L.append(
                f"- {dn} {m} ({len(both)} of {len(rs)} samples): {pool}; recovered properties re-gated OK {tried}, "
                f"proven and kept {kept}{miss}"
            )
    return "\n".join(L) + "\n"
