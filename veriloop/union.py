"""Pooled-sample ("union") scoring (V2_SPEC step A).

A set of properties kills a mutant if ANY property in it fails on that mutant.  Every kept property was proven on
the reference, so the union of several samples' kept properties is still sound, and its kill set is the OR of the
samples' kill sets.  Nothing is selected using held-out information: ALL scored samples (status OK) are included.
Route A only: route-B (+feedback) detectors are never read.

    python -m veriloop union-report results/1115-091512_rescore

Pooled samples share the same held-out mutants, so the trials are not independent and the Wilson intervals are
narrower than the real uncertainty (same caveat as RESUME.md section 3).
"""

from __future__ import annotations

import itertools
import json
import re
from pathlib import Path

from .stats import fmt_rate, wilson


def _summary(sets: list[set[str]], n: int) -> dict:
    """Single-sample, all-pairs and all-samples-union scores for kill sets over the same n valid mutants."""
    each = [len(s) for s in sets]
    out = {
        "samples": len(sets),
        "single": {"each": [(k, n) for k in each], "mean": (sum(each) / len(each) / n) if each else None},
    }
    pairs = [len(a | b) for a, b in itertools.combinations(sets, 2)]
    out["pairs"] = (
        {"count": len(pairs), "mean": sum(pairs) / len(pairs) / n, "min": min(pairs) / n, "max": max(pairs) / n}
        if pairs
        else None
    )
    u = set().union(*sets) if sets else set()
    lo, hi = wilson(len(u), n)
    out["all"] = {"killed": len(u), "valid": n, "rate": len(u) / n, "ci95": [lo, hi]}
    return out


def _load_matrix(path: Path) -> dict:
    km = json.loads((Path(path) / "kill_matrix.json").read_text(encoding="utf-8"))
    if km.get("split") != "heldout":
        raise ValueError(f"{path}: expected a held-out kill matrix, got split {km.get('split')!r}")
    return km


def design_union(sec: dict, models: list[str]) -> dict:
    """Union scores for one design section of a results.json (route A, status OK samples only)."""
    km = _load_matrix(Path(sec["kill_matrix"]))
    rows = [r for r in km["rows"] if r["detectors"]["ref_props"]["outcome"] != "INVALID"]
    n = len(rows)
    if n != sec["reference"]["valid"]:
        raise ValueError(f"valid mutants differ: matrix {n} vs results.json {sec['reference']['valid']}")
    desc = {r["id"]: r["description"] for r in rows}
    sets: dict[tuple[str, int], set[str]] = {}
    excluded, invalid = [], {}
    for e in sec["samples"]:
        if e.get("route", "plain") != "plain":  # route B (+feedback) is never read
            continue
        model, k = e["model"], int(e["sample"])
        if e["gen"]["status"] != "OK":
            excluded.append({"model": model, "sample": k, "status": e["gen"]["status"]})
            continue
        key = f"llm::{model}::s{k}"
        outcomes = [r["detectors"][key]["outcome"] for r in rows]
        killed = {r["id"] for r, o in zip(rows, outcomes) if o == "KILLED"}
        invalid[f"{model}::s{k}"] = sum(1 for o in outcomes if o == "INVALID")
        h = e["heldout"]
        if h["killed"] != len(killed) or h["valid"] != n:  # the matrix must be the one the section scored
            raise ValueError(
                f"{model} s{k}: matrix gives {len(killed)}/{n}, results.json gives {h['killed']}/{h['valid']}"
            )
        sets[(model, k)] = killed
    out = {"valid": n, "excluded": excluded, "invalid_rows": invalid, "models": {}}
    for m in models:
        ms = [(k, s) for (mm, k), s in sorted(sets.items()) if mm == m]
        out["models"][m] = {"sample_ids": [k for k, _ in ms], **_summary([s for _, s in ms], n)}
    allsets = [s for _, s in sorted(sets.items())]
    both = {"sample_ids": [f"{m}::s{k}" for (m, k) in sorted(sets)], **_summary(allsets, n)}
    if len(models) == 2:  # extra: one sample from each model
        a = [s for (mm, _), s in sorted(sets.items()) if mm == models[0]]
        b = [s for (mm, _), s in sorted(sets.items()) if mm == models[1]]
        cross = [len(x | y) for x in a for y in b]
        both["cross_model_pairs"] = {"count": len(cross), "mean": sum(cross) / len(cross) / n} if cross else None
    out["both"] = both
    count = {r["id"]: sum(1 for s in sets.values() if r["id"] in s) for r in rows}
    out["never_killed"] = [{"id": i, "description": desc[i]} for i, c in count.items() if c == 0]
    out["killed_by_n_samples"] = {i: c for i, c in count.items() if c < len(sets)}
    out["n_samples_ok"] = len(sets)
    return out


def _fmt_mean(x: float | None, n: int) -> str:
    return "-" if x is None else f"{100 * x:.0f}% (about {x * n:.1f}/{n})"


def render(rep: dict) -> str:
    L = [
        "# Pooled-sample (union) scoring: route A, held-out mutants",
        "",
        f"Source: `{rep['source']}`. A set of properties kills a mutant if any property in it fails; every kept property was "
        "proven on the reference, so the union of the samples' kept properties is sound and its kill set is the OR of the "
        "samples' kill sets. All samples with status OK are included (nothing is selected using held-out information); "
        "route-B detectors are never read. Pooled samples share the same mutants, so the trials are not independent and "
        "the Wilson 95% intervals are **narrower than the real uncertainty**.",
        "",
    ]
    for dn, d in rep["designs"].items():
        n = d["valid"]
        L += [
            f"## {dn} ({n} valid held-out mutants)",
            "",
            "| Group | k (samples) | PER SAMPLE: each (mean) | Union of every 2 samples (mean) | PIPELINE = union of all k samples |",
            "|---|---|---|---|---|",
        ]
        for name, g in [*d["models"].items(), ("both models", d["both"])]:
            each = ", ".join(f"{k}/{n}" for k, n in g["single"]["each"])
            pr = g["pairs"]
            pairs_txt = (
                "-"
                if pr is None
                else f"{_fmt_mean(pr['mean'], n)} over {pr['count']} pair{'s' if pr['count'] != 1 else ''}"
            )
            L.append(
                f"| {name} | {g['samples']} | {each} ({_fmt_mean(g['single']['mean'], n)}) | "
                f"{pairs_txt} | {fmt_rate(g['all']['killed'], n)} |"
            )
        cm = d["both"].get("cross_model_pairs")
        if cm:
            L += [
                "",
                f"Extra: one sample from each model (cross-model pairs): {_fmt_mean(cm['mean'], n)} over {cm['count']} pairs.",
            ]
        L += [
            "",
            "Excluded samples (not status OK): "
            + (", ".join(f"{x['model']} s{x['sample']} ({x['status']})" for x in d["excluded"]) or "none")
            + ".",
        ]
        if any(d["invalid_rows"].values()):
            L.append(f"Rows with an invalid kill check (counted as not killed): {d['invalid_rows']}")
        nk = d["never_killed"]
        L += [
            "",
            f"Held-out mutants killed by NO sample of either model: **{len(nk)}**"
            + ("" if not nk else " (" + ", ".join(f"`{x['id']}` ({x['description']})" for x in nk) + ")")
            + ".",
            "",
        ]
        part = d["killed_by_n_samples"]
        if part:
            L += [
                f"Mutants not killed by every OK sample (out of {d['n_samples_ok']} samples), and how many kill each:",
                "",
                "| Mutant | Killed by n samples |",
                "|---|---|",
            ]
            L += [f"| `{i}` | {c} |" for i, c in sorted(part.items(), key=lambda kv: (kv[1], kv[0]))]
            L.append("")
    if rep.get("sanity"):
        L += ["## Sanity check: the union is really the OR (one real formal run)", ""]
        for s in rep["sanity"]:
            L.append(
                f"* {s['design']} / {s['model']}: properties concatenated (labels renamed `<label>__s<k>`, exact duplicate "
                f"bodies dropped): {s['properties']} kept of {s['properties_before_dedup']}; formal kill matrix killed "
                f"**{s['formal_killed']}/{s['valid']}**; OR of the samples' kill sets **{s['or_killed']}/{s['valid']}**; "
                f"{'EQUAL' if s['equal'] else 'DIFFERENT: ' + str(s['difference'])}."
            )
        L.append("")
    return "\n".join(L) + "\n"


def split_union(r: dict) -> dict:
    """Union scores of a term-splitting folder (``rescore --split-terms``): route A and route A + split, per model."""
    rep = {"source": r["source"], "variant": "split", "kill_limit_s": r.get("kill_limit_s"), "designs": {}}
    for dn, entry in r["designs"].items():
        km = _load_matrix(Path(entry["kill_matrix_heldout"]))
        rows = km["rows"]
        n = len(rows)
        d = {"valid": n, "models": {}}
        for model in sorted({x["model"] for x in r["samples"] if x["design"] == dn}):
            ks = sorted(x["sample"] for x in r["samples"] if x["design"] == dn and x["model"] == model)
            d["models"][model] = {"k": len(ks)}
            for tag, suffix in (("route_a", ""), ("split", "+split")):
                sets = [
                    {x["id"] for x in rows if x["detectors"][f"{model}::s{k}{suffix}"]["outcome"] == "KILLED"}
                    for k in ks
                ]
                d["models"][model][tag] = _summary(sets, n)
        rep["designs"][dn] = d
    return rep


def render_split_union(rep: dict) -> str:
    L = [
        "# Per sample vs pipeline (union of k samples): route A and route A + term splitting, held-out",
        "",
        f"Source `{rep['source']}`. **Per sample** = the mean over single samples; **pipeline = union of k** = the properties of all k "
        "OK samples together (a mutant is killed if any property fails; all kept properties are proven on the reference, so the union "
        "is sound). No sample is selected by held-out results. Samples share the same mutants: intervals are too narrow.",
        "",
    ]
    for dn, d in rep["designs"].items():
        n = d["valid"]
        L += [
            f"## {dn} ({n} valid held-out mutants)",
            "",
            "| Model | k | Per sample, route A | Per sample, + split | Pipeline (union of k), route A | Pipeline (union of k), + split |",
            "|---|---|---|---|---|---|",
        ]
        for m, g in d["models"].items():
            ra, sp = g["route_a"], g["split"]
            each = lambda x: (
                ", ".join(f"{a}/{n}" for a, n in x["single"]["each"]) + f" ({100 * x['single']['mean']:.0f}%)"
            )
            L.append(
                f"| {m} | {g['k']} | {each(ra)} | {each(sp)} | {fmt_rate(ra['all']['killed'], n)} | {fmt_rate(sp['all']['killed'], n)} |"
            )
        L.append("")
    return "\n".join(L) + "\n"


def union_report(src: Path, out: Path) -> dict:
    """Write ``out/results.json`` and ``out/report.md`` for the route-A union scores of results folder ``src``.

    Works on campaign and rescore folders of any arm (v1 and v2) and on a ``+ split`` folder (term splitting, V3_SPEC U1)."""
    src, out = Path(src), Path(out)
    r = json.loads((src / "results.json").read_text(encoding="utf-8"))
    if r.get("source_arm") is not None and "kill_limit_s" in r:  # a term-splitting folder
        rep = split_union(r)
        out.mkdir(parents=True, exist_ok=True)
        (out / "results.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
        (out / "report.md").write_text(render_split_union(rep), encoding="utf-8")
        return rep
    rep = {
        "source": src.name,
        "models": r["models"],
        "designs": {dn: design_union(sec, r["models"]) for dn, sec in r["sva"].items()},
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    (out / "report.md").write_text(render(rep), encoding="utf-8")
    return rep


def _norm_body(source: str, name: str) -> str:
    body = source[len(name) + 1 :] if source.startswith(name + ":") else source
    return re.sub(r"\s+", " ", body).strip()


def union_sanity(src: Path, design_name: str, model: str, out: Path) -> dict:
    """A2: really run the formal kill matrix on the concatenated kept properties of one model's OK samples.

    Its killed count must equal the OR of the per-sample kill sets (properties do not interact).
    """
    from .design import load_design
    from .qualify import HELDOUT, run_kill_matrix
    from .sva_subset import READ_GRAMMAR, parse_items

    root = Path(__file__).resolve().parent.parent
    src = Path(src)
    r = json.loads((src / "results.json").read_text(encoding="utf-8"))
    sec = r["sva"][design_name]
    d = load_design(root / "designs" / design_name)
    ok = [
        e
        for e in sec["samples"]
        if e.get("route", "plain") == "plain" and e["model"] == model and e["gen"]["status"] == "OK"
    ]
    items, seen, before = [], set(), 0
    for e in sorted(ok, key=lambda x: int(x["sample"])):
        k = int(e["sample"])
        helpers, sample_props = parse_items(Path(e["gen"]["props_file"]).read_text(encoding="utf-8"), READ_GRAMMAR)
        if helpers:
            raise ValueError(
                "union sanity does not support helper registers (grammar v5 samples): "
                "pooling properties that share a helper name would need renaming"
            )
        for p in sample_props:
            before += 1
            body = _norm_body(p.source, p.name)
            if body in seen:  # exact duplicate body: drop
                continue
            seen.add(body)
            items.append(
                f"{p.name}__s{k}:{p.source[len(p.name) + 1 :]}"
                if p.source.startswith(p.name + ":")
                else f"{p.name}__s{k}: {p.source}"
            )
    text = "\n".join(items) + "\n"
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tag = re.sub(r"[^A-Za-z0-9]+", "_", model)
    (out / f"sanity_{design_name}__{tag}.props").write_text(text, encoding="utf-8")  # one file per design AND model
    km = run_kill_matrix(d, {"union": text}, split=HELDOUT, label="union_sanity", full_attribution=False)
    rows = [x for x in km["rows"] if x["detectors"]["union"]["outcome"] != "INVALID"]
    formal = {x["id"] for x in rows if x["detectors"]["union"]["outcome"] == "KILLED"}
    base = design_union(sec, r["models"])
    sets = _sets_for(sec, model)
    or_set = set().union(*sets) if sets else set()
    rep = {
        "design": design_name,
        "model": model,
        "valid": len(rows),
        "properties_before_dedup": before,
        "properties": len(items),
        "formal_killed": len(formal),
        "or_killed": len(or_set),
        "equal": formal == or_set,
        "difference": sorted(formal ^ or_set),
        "formal_kill_matrix": km["run_dir"],
        "base_valid": base["valid"],
    }
    (out / f"sanity_{design_name}__{tag}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return rep


def _sets_for(sec: dict, model: str) -> list[set[str]]:
    km = _load_matrix(Path(sec["kill_matrix"]))
    rows = [x for x in km["rows"] if x["detectors"]["ref_props"]["outcome"] != "INVALID"]
    sets = []
    for e in sec["samples"]:
        if e.get("route", "plain") == "plain" and e["model"] == model and e["gen"]["status"] == "OK":
            key = f"llm::{model}::s{int(e['sample'])}"
            sets.append({x["id"] for x in rows if x["detectors"][key]["outcome"] == "KILLED"})
    return sets


def run_union(src: Path, out: Path, sanity: tuple[tuple[str, str], ...] = ()) -> dict:
    """``union_report`` plus the A2 sanity runs (design, model); the report and results.json include them."""
    rep = union_report(src, out)
    if sanity and rep.get("variant") != "split":
        rep["sanity"] = [union_sanity(src, d, m, out) for d, m in sanity]
        Path(out, "results.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
        Path(out, "report.md").write_text(render(rep), encoding="utf-8")
    return rep
