"""Campaigns: baseline qualification and LLM experiments, with one results report.

    python -m veriloop baseline                       # no API needed
    python -m veriloop campaign --models groq:openai/gpt-oss-120b gemini:gemma-3-27b-it

Results go to ``results/<kind>_<timestamp>/`` (small, meant to be committed):
``report.md`` and ``results.json``.  Raw evidence stays under ``runs/``.

Scoring rules:
  * LLM-generated properties are scored on the HELD-OUT mutants only.
  * Repair cases are drawn from held-out mutants, deterministically (by hash).
  * Provider failures are reported as infrastructure, not as model failures.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import json
from dataclasses import asdict
from pathlib import Path

from .design import load_design
from .evidence import safe_name, write_json
from .gen_sva import GenResult, generate_sva
from .llm import ChatClient
from .mutate import Mutant
from .qualify import HELDOUT, load_manifest, run_kill_matrix
from .repair import repair_case
from .stats import fmt_rate, wilson

ROOT = Path(__file__).resolve().parent.parent
DESIGNS = ["fifo", "rr_arbiter", "uart_tx"]
ABLATIONS = {"fifo": "control_only", "rr_arbiter": "safety_only", "uart_tx": "no_data"}


def _results_dir(kind: str) -> Path:
    stamp = _dt.datetime.now().strftime("%m%d-%H%M%S")
    d = ROOT / "results" / f"{stamp}_{kind}"
    d.mkdir(parents=True, exist_ok=False)
    return d


def _rate(s):
    return fmt_rate(s["killed"], s["valid"])


def run_baseline(designs: list[str] = DESIGNS) -> Path:
    out = _results_dir("baseline")
    data = {}
    for dn in designs:
        d = load_design(ROOT / "designs" / dn)
        m = load_manifest(d)
        det = {"tb": None, "ref_props": d.props_file.read_text(encoding="utf-8")}
        if dn in ABLATIONS:
            det[f"ablation_{ABLATIONS[dn]}"] = (d.root / "props" / f"ablation_{ABLATIONS[dn]}.props").read_text()
        km = run_kill_matrix(d, det, split="all", label="baseline", full_attribution=False)
        data[dn] = {"manifest_counts": m["counts"], "split_counts": m["split_counts"],
                    "heldout_seal": m["heldout_seal"], "summary": km["summary"], "run_dir": km["run_dir"]}
    write_json(out / "results.json", data)
    lines = ["# Baseline qualification", "",
             "Kill rates of the hand-written verification environment on every valid mutant "
             "(dev + held-out). 95% Wilson confidence intervals.", "",
             "| Design | Valid mutants | Equivalent (excluded) | Stillborn | Testbench | Reference properties (formal) | Ablated properties |",
             "|---|---|---|---|---|---|---|"]
    for dn, v in data.items():
        s = v["summary"]["all"]
        abl = next((k for k in s if k.startswith("ablation_")), None)
        c = v["manifest_counts"]
        lines.append(f"| {dn} | {c['VALID']} | {c['EQUIVALENT'] + c['LIKELY_EQUIVALENT']} | {c['STILLBORN']} | "
                     f"{_rate(s['tb'])} | {_rate(s['ref_props'])} | "
                     f"{abl.replace('ablation_', '') + ': ' + _rate(s[abl]) if abl else '-'} |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def _client(spec: str, cassette: Path) -> ChatClient:
    provider, _, model = spec.partition(":")
    return ChatClient(provider, model or None, cassette=cassette)


def repair_cases(design, n: int) -> list[dict]:
    m = load_manifest(design)
    held = [e for e in m["mutants"] if e.get("split") == HELDOUT]
    held.sort(key=lambda e: hashlib.sha256(("repair" + e["sha256"]).encode()).hexdigest())
    return held[:n]


RETRYABLE = ("PROVIDER_ERROR", "INFRA_ERROR")   # generation statuses caused by infrastructure, not the model


def _record_infra(report: dict, dn: str, spec: str, s: int, g: GenResult) -> None:
    """Add a failed generation to infra_errors once (append-only; never removed)."""
    entry = {"design": dn, "model": spec, "sample": s, "error": f"{g.status}: {g.error or ''}"[:400]}
    if entry not in report["infra_errors"]:
        report["infra_errors"].append(entry)


def run_campaign(models: list[str], designs: list[str] = DESIGNS, *, samples: int = 3, repair_n: int = 6,
                 do_sva: bool = True, do_repair: bool = True, temperature: float = 0.3,
                 feedback: int = 0, resume: Path | None = None, retry_failed: bool = False) -> Path:
    """Run a campaign.  Progress is saved after every step; ``resume`` continues a
    crashed campaign in its own folder, skipping finished generations and designs.

    ``retry_failed`` (only with ``resume``) also regenerates samples whose
    checkpoint has an infrastructure status (PROVIDER_ERROR / INFRA_ERROR).  The
    failed checkpoint is kept as ``<name>.failed<N>.json`` and its error stays in
    ``infra_errors``; any design with a changed sample has its held-out kill
    matrix re-run and its section replaced.  Samples that finished (status OK,
    NO_PROPERTIES, TOOL_ERROR) are never regenerated.
    """
    if retry_failed and not resume:
        raise ValueError("retry_failed needs resume: it retries samples of an existing campaign")
    out = Path(resume) if resume else _results_dir("campaign")
    cassettes = out / "cassettes"
    gens_dir = out / "gens"
    gens_dir.mkdir(parents=True, exist_ok=True)
    report = {"models": models, "designs": designs, "samples": samples, "repair_cases_per_design": repair_n,
              "feedback_rounds": feedback, "sva": {}, "repair": {}, "infra_errors": []}
    if resume and (out / "results.json").exists():
        old = json.loads((out / "results.json").read_text(encoding="utf-8"))
        # Resuming with different settings would mix two experiments in one report.
        for k in ("models", "samples", "feedback_rounds"):
            if k in old and old[k] != report[k]:
                raise ValueError(f"--resume settings differ from the campaign's: {k} was {old[k]!r}, "
                                 f"now {report[k]!r}")
        report["sva"], report["repair"] = old.get("sva", {}), old.get("repair", {})
        report["infra_errors"] = old.get("infra_errors", [])

    def save():
        write_json(out / "results.json", report)
        (out / "report.md").write_text(render_campaign(report), encoding="utf-8")

    def ckpt_path(dn, spec, s):
        return gens_dir / f"{dn}__{safe_name(spec)}__s{s}.json"

    def needs_retry(ckpt: Path) -> bool:
        return (retry_failed and ckpt.exists()
                and json.loads(ckpt.read_text(encoding="utf-8")).get("status") in RETRYABLE)

    for dn in designs:
        d = load_design(ROOT / "designs" / dn)
        manifest = load_manifest(d)
        retry_here = any(needs_retry(ckpt_path(dn, spec, s)) for spec in models for s in range(samples))
        if do_sva and (dn not in report["sva"] or retry_here):
            gens = []
            for spec in models:
                for s in range(samples):
                    ckpt = ckpt_path(dn, spec, s)
                    if ckpt.exists() and not needs_retry(ckpt):
                        g = GenResult(**json.loads(ckpt.read_text(encoding="utf-8")))
                    else:
                        if ckpt.exists():   # failed on infrastructure: keep the evidence, then retry
                            failed = GenResult(**json.loads(ckpt.read_text(encoding="utf-8")))
                            _record_infra(report, dn, spec, s, failed)
                            n = 1
                            while (keep := ckpt.with_name(f"{ckpt.stem}.failed{n}.json")).exists():
                                n += 1
                            ckpt.replace(keep)
                        client = _client(spec, cassettes / f"{dn}__{safe_name(spec)}.jsonl")
                        try:
                            g = generate_sva(d, client, sample=s, temperature=temperature, feedback_rounds=feedback)
                        except Exception as exc:  # noqa: BLE001 - one model's failure must not end the campaign
                            g = GenResult(model=client.label, sample=s, run_dir="", status="INFRA_ERROR",
                                          error=f"{type(exc).__name__}: {str(exc)[:300]}")
                        if g.status in RETRYABLE:
                            _record_infra(report, dn, spec, s, g)
                        write_json(ckpt, asdict(g))
                    gens.append((spec, s, g))
                    save()
            detectors = {"tb": None, "ref_props": d.props_file.read_text(encoding="utf-8")}
            for spec, s, g in gens:
                if g.status == "OK" and g.props_file:
                    detectors[f"llm::{spec}::s{s}"] = Path(g.props_file).read_text(encoding="utf-8")
                if g.feedback:
                    detectors[f"llm::{spec}::s{s}+fb"] = Path(g.feedback["props_file"]).read_text(encoding="utf-8")
            km = run_kill_matrix(d, detectors, split=HELDOUT, label="campaign", full_attribution=False)
            rows = km["rows"]
            per = []
            arms = []
            for spec, s, g in gens:
                arms.append((spec, s, g, f"llm::{spec}::s{s}", asdict(g), str(s)))
                if g.feedback:
                    gd = asdict(g)
                    gd["kept_asserts"] = g.feedback["kept_asserts"]
                    gd["golden_failed"] = g.feedback["still_failing"]
                    gd["vacuous"] = []
                    gd["gate_fixed"] = len(g.feedback["recovered"])
                    gd["uncovered_requirements"] = g.feedback["uncovered_requirements"]
                    arms.append((spec, s, g, f"llm::{spec}::s{s}+fb", gd, f"{s}+feedback"))
            for spec, s, g, key, gd, sample_label in arms:
                entry = {"model": spec, "sample": sample_label, "route": "feedback" if "+fb" in key else "plain",
                         "gen": gd}
                if key in km["summary"].get(HELDOUT, {}):
                    entry["heldout"] = km["summary"][HELDOUT][key]
                    valid = [r for r in rows if r["detectors"][key]["outcome"] != "INVALID"
                             and r["detectors"]["tb"]["outcome"] != "INVALID"]
                    k = sum(1 for r in valid if "KILLED" in (r["detectors"][key]["outcome"], r["detectors"]["tb"]["outcome"]))
                    entry["heldout_with_tb"] = {"killed": k, "valid": len(valid)}
                    entry["sva_only_vs_tb"] = sum(1 for r in valid if r["detectors"][key]["outcome"] == "KILLED"
                                                  and r["detectors"]["tb"]["outcome"] != "KILLED")
                per.append(entry)
            report["sva"][dn] = {"heldout_seal": manifest["heldout_seal"], "kill_matrix": km["run_dir"],
                                 "reference": km["summary"][HELDOUT]["ref_props"],
                                 "tb": km["summary"][HELDOUT]["tb"], "samples": per}
            save()
        if do_repair and dn not in report["repair"]:
            cases = repair_cases(d, repair_n)
            src = d.rtl[0].read_bytes()
            reps = []
            for spec in models:
                for e in cases:
                    mut = Mutant(**{k: e[k] for k in ("id", "family", "line", "original", "replacement", "start",
                                                      "end", "sha256", "description")})
                    cdir = out / "repair" / dn / safe_name(spec) / e["id"]
                    cdir.mkdir(parents=True)
                    buggy = cdir / d.rtl[0].name
                    buggy.write_bytes(mut.apply(src))
                    client = _client(spec, cassettes / f"{dn}__repair__{safe_name(spec)}.jsonl")
                    try:
                        r = repair_case(d, buggy, client, cdir / "run", case_id=e["id"])
                    except Exception as exc:  # noqa: BLE001
                        report["infra_errors"].append({"design": dn, "model": spec, "case": e["id"],
                                                       "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
                        reps.append({"model": spec, "case": e["id"], "family": e["family"], "final": "PROVIDER_ERROR",
                                     "solved_at": None, "attempts": 0, "tb_alone_would_accept": None})
                        continue
                    reps.append({"model": spec, "case": e["id"], "family": e["family"], "final": r.final,
                                 "solved_at": r.solved_at, "attempts": len(r.attempts),
                                 "tb_alone_would_accept": r.tb_alone_would_accept})
            report["repair"][dn] = reps
            save()
    save()
    return out


def render_campaign(rep: dict) -> str:
    L = ["# LLM campaign", "", f"Models: {', '.join(rep['models'])}  ",
         f"Samples per model per design: {rep['samples']}  ",
         "All LLM-property scores are on the sealed held-out mutants.", ""]
    if rep["sva"]:
        L += ["## 1. Generated assertions", "",
              "In '+feedback' rows, 'Fixed' counts properties repaired from counterexamples, and "
              "'Contradict reference' counts those still failing after the feedback rounds.", "",
              "| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Vacuous | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for dn, v in rep["sva"].items():
            L.append(f"| {dn} | *hand-written reference* | - | - | - | - | - | - | - | {_rate(v['reference'])} | - | - | - |")
            L.append(f"| {dn} | *testbench only* | - | - | - | - | - | - | - | {_rate(v['tb'])} | - | - | - |")
            for e in v["samples"]:
                g = e["gen"]
                if g["status"] != "OK":
                    L.append(f"| {dn} | {e['model']} | {e['sample']} | {g['proposed']} | - | - | - | - | 0 | "
                             f"{g['status']}: {g['error'][:60]} | - | - | - |")
                    continue
                h = e.get("heldout")
                wt = e.get("heldout_with_tb")
                L.append(f"| {dn} | {e['model']} | {e['sample']} | {g['proposed']} | {g['gate_rejected_first']} | "
                         f"{g['gate_fixed']} | {len(g['golden_failed'])} | {len(g['vacuous'])} | {len(g['kept_asserts'])} | "
                         f"{_rate(h) if h else '-'} | {fmt_rate(wt['killed'], wt['valid']) if wt else '-'} | "
                         f"{e.get('sva_only_vs_tb', '-')} | {', '.join(g.get('uncovered_requirements', [])) or 'none'} |")
        L.append("")
        L += ["### Pooled held-out kill rate per model", "", "| Design | Model | Pooled (all samples) |", "|---|---|---|"]
        for dn, v in rep["sva"].items():
            for model in rep["models"]:
                for route in ("plain", "feedback"):
                    hs = [e["heldout"] for e in v["samples"]
                          if e["model"] == model and e.get("heldout") and e.get("route", "plain") == route]
                    if not hs:
                        continue
                    k, n = sum(h["killed"] for h in hs), sum(h["valid"] for h in hs)
                    L.append(f"| {dn} | {model}{' (+feedback)' if route == 'feedback' else ''} | {fmt_rate(k, n)} |")
        L.append("")
    if rep.get("infra_errors"):
        L += ["## Infrastructure errors (not counted against any model)", ""]
        L += [f"- {e['design']} / {e['model']} / {e.get('sample', e.get('case'))}: {e['error'][:160]}"
              for e in rep["infra_errors"]]
        L.append("")
    if rep["repair"]:
        L += ["## 2. Repairs (graded by formal equivalence; the model never sees that grade)", "",
              "| Design | Model | Cases | Correct | Correct (bounded) | Plausible but INCORRECT | Visible fail | Guard/no code | Provider error | Solved on 1st try | Solved within 3 tries (with feedback) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for dn, reps in rep["repair"].items():
            for model in rep["models"]:
                rs = [r for r in reps if r["model"] == model]
                cnt = lambda f: sum(1 for r in rs if r["final"] == f)  # noqa: E731
                infra = cnt("PROVIDER_ERROR")
                scored = len(rs) - infra
                p1 = sum(1 for r in rs if r["solved_at"] == 1)
                p3 = sum(1 for r in rs if r["solved_at"])
                L.append(f"| {dn} | {model} | {len(rs)} | {cnt('CORRECT')} | {cnt('CORRECT_BOUNDED')} | "
                         f"{cnt('PLAUSIBLE_INCORRECT')} | {cnt('VISIBLE_FAIL')} | {cnt('GUARD_REJECTED') + cnt('NO_CODE')} | "
                         f"{infra} | {fmt_rate(p1, scored)} | {fmt_rate(p3, scored)} |")
        tb_accept = sum(1 for reps in rep["repair"].values() for r in reps if r.get("tb_alone_would_accept"))
        L += ["", f"Candidates that passed the testbench but failed a formal property "
                  f"(a testbench-only judge would have accepted them): **{tb_accept}**", ""]
    return "\n".join(L) + "\n"
