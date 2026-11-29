"""Route-D driver (V3_SPEC D5, R2): run route D on finished route-A samples, then score on HELD-OUT and DEV mutants.

Input: one or more finished campaign folders with the SAME grammar and spec file (for example E2 and E2more: same settings, so
pooling is legitimate).  For every OK route-A sample of the chosen models and designs, ``route_d.refine_route_d`` starts from the
sample's gate-accepted properties (``gated.props``), asks the model only about properties that fail a spec example (and about
requirements with no assert), then golden-checks the result.  Scored in ONE kill matrix per design and split, at the 600 s limit:

  ``<model>::s<k>``                route A as recorded (the headline-comparable number)
  ``<model>::s<k>+examples``       route D
  ``<model>::s<k>+examples_split`` route D plus term splitting of the asserts that still fail the golden check

Sample numbers continue across sources (the second source's samples are numbered after the first's), so pooled samples have
distinct labels.  Route D uses no reference information (see ``route_d``); it is reported separately from route A.
Infrastructure (provider errors, truncation, the spend cap) is never a model failure: the request that got no answer is recorded
and the properties stay as they were.  One checkpoint per sample (``resume`` skips finished ones).
"""

from __future__ import annotations

import json
from pathlib import Path

from . import spend
from .campaign import ROOT, _client, _results_dir
from .design import load_design
from .evidence import safe_name, write_json
from .qualify import DEV, HELDOUT, load_manifest, run_kill_matrix
from .route_d import refine_route_d
from .stats import fmt_rate


def source_samples(sources: list[Path], models, designs) -> list[dict]:
    """OK route-A samples of the sources, renumbered so that sample labels are unique across sources."""
    out, base = [], {}
    for src in map(Path, sources):
        r = json.loads((src / "results.json").read_text(encoding="utf-8"))
        seen = {}
        for dn, sec in r["sva"].items():
            if designs and dn not in designs:
                continue
            for e in sec["samples"]:
                if models and e["model"] not in models:
                    continue
                key = (dn, e["model"])
                if e.get("route", "plain") == "plain":
                    seen[key] = max(seen.get(key, -1), int(e["sample"]))
                g = e["gen"]
                if e.get("route", "plain") != "plain" or g["status"] != "OK" or not g.get("props_file"):
                    continue
                out.append(
                    {
                        "design": dn,
                        "model": e["model"],
                        "sample": base.get(key, 0) + int(e["sample"]),
                        "source": src.name,
                        "source_sample": int(e["sample"]),
                        "props_file": g["props_file"],
                        "gated": str(Path(g["run_dir"]) / "gated.props"),
                        "gen_grammar": g.get("grammar", "v4"),
                        "spec_file": g.get("spec_file", "spec.md"),
                    }
                )
        for key, hi in seen.items():
            base[key] = base.get(key, 0) + hi + 1
    return sorted(out, key=lambda x: (x["design"], x["model"], x["sample"]))


def run_route_d(
    sources: list[Path],
    *,
    models: list[str] | None = None,
    designs: list[str] | None = None,
    rounds: int = 2,
    batch: int = 5,
    max_tokens: int = 20000,
    timeout_s: int | None = None,
    arm: str = "",
    resume: Path | None = None,
) -> Path:
    sources = [Path(s) for s in sources]
    srs = [json.loads((s / "results.json").read_text(encoding="utf-8")) for s in sources]
    grammar, spec_file = srs[0].get("grammar", "v4"), srs[0].get("spec_file", "spec.md")
    for s, r in zip(sources, srs):
        if (r.get("grammar", "v4"), r.get("spec_file", "spec.md")) != (grammar, spec_file):
            raise ValueError(f"{s.name}: grammar/spec differ from {sources[0].name}; pooling needs the same settings")
    if grammar != "v5" or spec_file != "spec_v2.md":
        raise ValueError("route D needs grammar v5 and spec_v2.md (the spec examples)")
    out = Path(resume) if resume else _results_dir("routed_run")
    (out / "samples").mkdir(exist_ok=True)
    (out / "cassettes").mkdir(exist_ok=True)
    report = {
        "sources": [s.name for s in sources],
        "source_arms": [r.get("arm", "") for r in srs],
        "arm": arm,
        "grammar": grammar,
        "spec_file": spec_file,
        "rounds": rounds,
        "batch": batch,
        "max_tokens": max_tokens,
        "spend_usd_before": spend.summary(),
        "samples": [],
        "designs": {},
    }

    def save():
        report["spend_usd"] = spend.summary()
        write_json(out / "results.json", report)
        (out / "report.md").write_text(render_route_d(report), encoding="utf-8")

    for item in source_samples(sources, models, designs):
        dn, model, s = item["design"], item["model"], item["sample"]
        ckpt = out / "samples" / f"{dn}__{safe_name(model)}__s{s}.json"
        if ckpt.exists():
            rec = json.loads(ckpt.read_text(encoding="utf-8"))
        else:
            d = load_design(ROOT / "designs" / dn)
            cas = out / "cassettes" / f"{dn}__{safe_name(model)}.jsonl"
            client = _client(model, cas) if timeout_s is None else _client(model, cas, timeout_s)
            try:
                rd = refine_route_d(
                    d,
                    client,
                    item["gated"],
                    rounds=rounds,
                    batch=batch,
                    grammar=grammar,
                    spec_file=spec_file,
                    max_tokens=max_tokens,
                    run_dir=out / "runs" / dn / f"{safe_name(model)}_s{s}",
                    sample=s,
                    split_terms=True,
                )
            except Exception as exc:  # noqa: BLE001 - one sample's failure must not end the run
                rd = {
                    "error": f"{type(exc).__name__}: {str(exc)[:300]}",
                    "props_file": "",
                    "infra_errors": [{"error": "driver"}],
                }
            rec = {**item, "route_d": rd}
            write_json(ckpt, rec)
        report["samples"].append(rec)
        save()
    for dn in sorted({r["design"] for r in report["samples"]}):
        d = load_design(ROOT / "designs" / dn)
        rows = [r for r in report["samples"] if r["design"] == dn and r["route_d"].get("props_file")]
        if not rows:
            continue
        det = {"tb": None, "ref_props": d.props_file.read_text(encoding="utf-8")}
        alias, seen = {}, {}  # identical property sets are judged once (the kill matrix is the slow part)

        def add(key, text):
            norm = "\n".join(
                ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("// Generated by")
            )
            if norm in seen:
                alias[key] = seen[norm]
            else:
                seen[norm] = key
                det[key] = text

        for r in rows:
            k = f"{r['model']}::s{r['sample']}"
            add(k, Path(r["props_file"]).read_text(encoding="utf-8"))
            add(k + "+examples", Path(r["route_d"]["props_file"]).read_text(encoding="utf-8"))
            sp = r["route_d"].get("split", {}).get("props_file")
            add(k + "+examples_split", Path(sp or r["route_d"]["props_file"]).read_text(encoding="utf-8"))
        entry = {"heldout_seal": load_manifest(d)["heldout_seal"], "aliases": alias}
        for split, tag in ((HELDOUT, "heldout"), (DEV, "dev")):
            km = run_kill_matrix(d, det, split=split, label=f"routed_{tag}", full_attribution=False)
            entry[f"kill_matrix_{tag}"] = km["run_dir"]
            summ = km["summary"][split]
            for r in rows:
                k = f"{r['model']}::s{r['sample']}"
                g = lambda key: summ[alias.get(key, key)]
                r[f"{tag}_route_a"], r[f"{tag}_examples"], r[f"{tag}_examples_split"] = (
                    g(k),
                    g(k + "+examples"),
                    g(k + "+examples_split"),
                )
        report["designs"][dn] = entry
        save()
    save()
    return out


def render_route_d(rep: dict) -> str:
    def f(x):
        return fmt_rate(x["killed"], x["valid"]) if x else "-"

    L = [
        "# Route D: feedback from the spec's worked examples",
        "",
        f"Sources: {', '.join('`results/' + s + '`' for s in rep['sources'])} (arms {', '.join(a or '-' for a in rep['source_arms'])}); "
        f"grammar {rep['grammar']}, spec `{rep['spec_file']}`; {rep['rounds']} rounds, up to {rep['batch']} properties per request, reply budget "
        f"{rep['max_tokens']}.  ",
        "**Leak-free**: a request holds the spec, the model's own properties and rows of the spec's own example tables; no counterexample, "
        "golden result, mutant or RTL. Reported separately from route A (which stays the headline). Scores are on the sealed HELD-OUT mutants; dev next to them.",
        "",
        "| Design | Model | Sample | Route A held-out | Route D held-out | Route D + split held-out | Route A dev | Route D dev | Failed an example | Replaced / dropped / added | Requests | Infra |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rep["samples"]:
        rd = r["route_d"]
        rounds = rd.get("rounds", [])
        n = lambda key: sum(len(x.get(key, [])) for x in rounds)
        req = sum(len(x.get("requests", [])) for x in rounds)
        L.append(
            f"| {r['design']} | {r['model']} | s{r['sample']} | {f(r.get('heldout_route_a'))} | {f(r.get('heldout_examples'))} | "
            f"{f(r.get('heldout_examples_split'))} | {f(r.get('dev_route_a'))} | {f(r.get('dev_examples'))} | "
            f"{len(rounds[0].get('failing', [])) if rounds else 0} | {n('replaced')} / {n('dropped')} / {n('added')} | {req} | "
            f"{len(rd.get('infra_errors', []))} |" + (f" error: {rd['error']}" if rd.get("error") else "")
        )
    L += [
        "",
        f"Spend (own ledger, tokens x price): before {rep.get('spend_usd_before')}, now {rep.get('spend_usd')}.",
        "",
        "Pooled samples share the same mutants, so pooled intervals are too narrow; a single sample is not a result.",
    ]
    for dn in sorted({r["design"] for r in rep["samples"]}):
        for m in sorted({r["model"] for r in rep["samples"] if r["design"] == dn}):
            rs = [r for r in rep["samples"] if r["design"] == dn and r["model"] == m and r.get("heldout_route_a")]
            if rs:
                pool = {
                    key: (sum(r[f"heldout_{key}"]["killed"] for r in rs), sum(r[f"heldout_{key}"]["valid"] for r in rs))
                    for key in ("route_a", "examples", "examples_split")
                }
                L.append(
                    f"- {dn} {m} pooled held-out over {len(rs)} samples: route A {fmt_rate(*pool['route_a'])}; "
                    f"route D {fmt_rate(*pool['examples'])}; route D + split {fmt_rate(*pool['examples_split'])}"
                )
    return "\n".join(L) + "\n"
