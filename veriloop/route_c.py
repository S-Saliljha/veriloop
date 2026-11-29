"""Route-C driver (V2_SPEC F5/F6): refine finished samples against DEV mutants, then score them on the sealed HELD-OUT mutants.

Built and tested; not used for any reported number (route C was dropped, see results/HISTORY.md).

Input: a finished campaign (or rescore) folder.  For every OK route-A sample of the chosen models and designs,
``gen_sva.refine_route_c`` shows the model tables of the dev mutants its properties miss (2 rounds, batches of 3, never any
RTL and never a held-out mutant); the enlarged property set (route A kept + route C kept) is scored on the held-out mutants
next to route A (and next to route B if the source campaign ran it), label ``<model>::s<k>+mutant_refine``.

Route C is reported SEPARATELY, like route B: its tables show the correct design's behaviour, which leaks information about
the reference.  Infrastructure (provider errors, truncated replies, the spend cap) is never a model failure: the requests that got
no answer are recorded per round and their mutants stay survivors.  One checkpoint per sample (``--resume`` skips finished ones).
"""

from __future__ import annotations

import json
from pathlib import Path

from . import spend
from .campaign import ROOT, _client, _results_dir
from .design import load_design
from .evidence import safe_name, write_json
from .gen_sva import refine_route_c
from .qualify import HELDOUT, load_manifest, run_kill_matrix
from .stats import fmt_rate


def _source_samples(src: Path, models, designs) -> list[dict]:
    """OK route-A samples of the source campaign: {design, model, sample, props_file, route_b_heldout}."""
    r = json.loads((src / "results.json").read_text(encoding="utf-8"))
    out = []
    for dn, sec in r["sva"].items():
        if designs and dn not in designs:
            continue
        by_label = {(e["model"], e["sample"]): e for e in sec["samples"]}
        for e in sec["samples"]:
            if e.get("route", "plain") != "plain" or e["gen"]["status"] != "OK" or not e["gen"].get("props_file"):
                continue
            if models and e["model"] not in models:
                continue
            fb = by_label.get((e["model"], f"{e['sample']}+feedback"))
            out.append(
                {
                    "design": dn,
                    "model": e["model"],
                    "sample": int(e["sample"]),
                    "props_file": e["gen"]["props_file"],
                    "route_a_heldout": e.get("heldout"),
                    "route_b_heldout": (fb or {}).get("heldout"),
                }
            )
    return sorted(out, key=lambda x: (x["design"], x["model"], x["sample"]))


def run_route_c(
    src: Path,
    *,
    models: list[str] | None = None,
    designs: list[str] | None = None,
    rounds: int = 2,
    batch: int = 3,
    max_tokens: int = 6000,
    followup_max_tokens: int | None = None,
    timeout_s: int | None = None,
    arm: str = "",
    resume: Path | None = None,
) -> Path:
    src = Path(src)
    sr = json.loads((src / "results.json").read_text(encoding="utf-8"))
    grammar, spec_file = sr.get("grammar", "v4"), sr.get("spec_file", "spec.md")
    out = Path(resume) if resume else _results_dir("routec")
    (out / "samples").mkdir(exist_ok=True)
    (out / "cassettes").mkdir(exist_ok=True)
    report = {
        "source": src.name,
        "source_arm": sr.get("arm", ""),
        "arm": arm,
        "grammar": grammar,
        "spec_file": spec_file,
        "rounds": rounds,
        "batch": batch,
        "max_tokens": max_tokens,
        "followup_max_tokens": followup_max_tokens,
        "spend_usd_before": spend.summary(),
        "samples": [],
        "designs": {},
    }

    def save():
        report["spend_usd"] = spend.summary()
        write_json(out / "results.json", report)
        (out / "report.md").write_text(render_route_c(report), encoding="utf-8")

    todo = _source_samples(src, models, designs)
    for item in todo:
        dn, model, s = item["design"], item["model"], item["sample"]
        ckpt = out / "samples" / f"{dn}__{safe_name(model)}__s{s}.json"
        if ckpt.exists():
            rec = json.loads(ckpt.read_text(encoding="utf-8"))
        else:
            d = load_design(ROOT / "designs" / dn)
            client = (
                _client(model, out / "cassettes" / f"{dn}__{safe_name(model)}.jsonl")
                if timeout_s is None
                else _client(model, out / "cassettes" / f"{dn}__{safe_name(model)}.jsonl", timeout_s)
            )
            try:
                rc = refine_route_c(
                    d,
                    client,
                    item["props_file"],
                    rounds=rounds,
                    batch=batch,
                    grammar=grammar,
                    spec_file=spec_file,
                    max_tokens=max_tokens,
                    followup_max_tokens=followup_max_tokens,
                    run_dir=out / "runs" / dn / f"{safe_name(model)}_s{s}",
                    sample=s,
                )
            except Exception as exc:  # noqa: BLE001 - one sample's failure must not end the run
                rc = {
                    "error": f"{type(exc).__name__}: {str(exc)[:300]}",
                    "props_file": "",
                    "infra_errors": [{"error": "driver"}],
                }
            rec = {**item, "route_c": rc}
            write_json(ckpt, rec)
        report["samples"].append(rec)
        save()
    # held-out scoring, one kill matrix per design: route A kept and route C kept side by side
    for dn in sorted({r["design"] for r in report["samples"]}):
        d = load_design(ROOT / "designs" / dn)
        rows = [r for r in report["samples"] if r["design"] == dn and r["route_c"].get("props_file")]
        if not rows:
            continue
        det = {"tb": None, "ref_props": d.props_file.read_text(encoding="utf-8")}
        for r in rows:
            det[f"{r['model']}::s{r['sample']}"] = Path(r["props_file"]).read_text(encoding="utf-8")
            det[f"{r['model']}::s{r['sample']}+mutant_refine"] = Path(r["route_c"]["props_file"]).read_text(
                encoding="utf-8"
            )
        km = run_kill_matrix(d, det, split=HELDOUT, label="routec_heldout", full_attribution=False)
        summ = km["summary"][HELDOUT]
        report["designs"][dn] = {"kill_matrix": km["run_dir"], "heldout_seal": load_manifest(d)["heldout_seal"]}
        for r in rows:
            r["heldout_route_a"] = summ[f"{r['model']}::s{r['sample']}"]
            r["heldout_route_c"] = summ[f"{r['model']}::s{r['sample']}+mutant_refine"]
        save()
    save()
    return out


def render_route_c(rep: dict) -> str:
    L = [
        "# Route C: mutation-guided refinement against DEV mutants",
        "",
        f"Source: `results/{rep['source']}` (arm {rep.get('source_arm') or '-'}); grammar {rep['grammar']}, spec `{rep['spec_file']}`; "
        f"{rep['rounds']} rounds, batches of {rep['batch']}, reply budget {rep['max_tokens']}.  ",
        "**Reference-informed**: the tables show the correct design's behaviour, so route C is reported separately from route A (the headline). "
        "Dev mutants only are shown to the model; the scores below are on the sealed HELD-OUT mutants (generalisation). Dev kills are what it trained on.",
        "",
        "| Design | Model | Sample | Route A held-out | Route C held-out | Route B held-out (same first answer) | Dev kills A -> C | New props proven | Infra |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rep["samples"]:
        rc = r["route_c"]
        ha, hc, hb = r.get("heldout_route_a"), r.get("heldout_route_c"), r.get("route_b_heldout")
        fa = fmt_rate(ha["killed"], ha["valid"]) if ha else "-"
        fc = fmt_rate(hc["killed"], hc["valid"]) if hc else "-"
        fb = fmt_rate(hb["killed"], hb["valid"]) if hb else "-"
        dev = (
            f"{len(rc.get('dev_killed_start', []))} -> {len(rc.get('dev_killed_end', []))}"
            if "dev_killed_end" in rc
            else "-"
        )
        proven = sum(x.get("proven", 0) for x in rc.get("rounds", []))
        infra = len(rc.get("infra_errors", []))
        L.append(
            f"| {r['design']} | {r['model']} | s{r['sample']} | {fa} | {fc} | {fb} | {dev} | {proven} | {infra} |"
            + (f" error: {rc['error']}" if rc.get("error") else "")
        )
    L += [
        "",
        f"Spend (own ledger, tokens x price): before {rep.get('spend_usd_before')}, now {rep.get('spend_usd')}.",
        "",
        "Pooled over samples the intervals are too narrow (the samples share the same mutants); a single sample is not a result.",
    ]
    for r in rep["samples"]:
        rc = r["route_c"]
        if rc.get("no_table"):
            L.append(
                f"- {r['design']} {r['model']} s{r['sample']}: no table for {', '.join(f'{k} ({v})' for k, v in rc['no_table'].items())}"
            )
    return "\n".join(L) + "\n"
