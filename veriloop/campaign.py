"""Campaigns: baseline qualification and LLM experiments, with one results report.

    python -m veriloop baseline                       # no API needed
    python -m veriloop campaign --models groq:openai/gpt-oss-120b gemini:gemma-3-27b-it

Results go to ``results/<kind>_<timestamp>/`` (small, meant to be committed):
``report.md`` and ``results.json``.  Raw evidence stays under ``runs/``.

Scoring rules:
  * LLM-generated properties are scored on the HELD-OUT mutants only.
  * Repair cases are drawn from DEV mutants, deterministically (by hash).  Held-out
    mutants never appear in a prompt or a cassette (2026-11-14, P4b a).
  * Provider failures are reported as infrastructure, not as model failures.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
import shutil
from dataclasses import asdict
from pathlib import Path

from .design import load_design
from .evidence import safe_name, write_json
from .gen_sva import POOLABLE_ROUTE_B, GenResult, feedback_summary, generate_sva
from .formal import KILL_PDR_TIMEOUT
from .llm import ChatClient, Completion, ProviderError, ReplayClient, finish_reason_of, truncation_message
from .mutate import Mutant
from . import spend
from .prompts import PROMPT_VERSIONS
from .qualify import DEV, HELDOUT, load_manifest, run_kill_matrix
from .repair import repair_case
from .stats import fmt_rate, wilson

ROOT = Path(__file__).resolve().parent.parent
DESIGNS = ["fifo", "rr_arbiter", "uart_tx"]
ABLATIONS = {"fifo": "control_only", "rr_arbiter": "safety_only", "uart_tx": "no_data", "apb_timer": "no_counting"}


def _results_dir(kind: str) -> Path:
    stamp = _dt.datetime.now().strftime("%m%d-%H%M%S")
    d = ROOT / "results" / f"{stamp}_{kind}"
    n = 1
    while d.exists():  # two runs started in the same second must not collide (found 2026-11-16)
        n += 1
        d = ROOT / "results" / f"{stamp}_{kind}_{n}"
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
        data[dn] = {
            "manifest_counts": m["counts"],
            "split_counts": m["split_counts"],
            "heldout_seal": m["heldout_seal"],
            "summary": km["summary"],
            "run_dir": km["run_dir"],
        }
    write_json(out / "results.json", data)
    lines = [
        "# Baseline qualification",
        "",
        "Kill rates of the hand-written verification environment on every valid mutant "
        "(dev + held-out). 95% Wilson confidence intervals.",
        "",
        "| Design | Valid mutants | Equivalent (excluded) | Stillborn | Testbench | Reference properties (formal) | Ablated properties |",
        "|---|---|---|---|---|---|---|",
    ]
    for dn, v in data.items():
        s = v["summary"]["all"]
        abl = next((k for k in s if k.startswith("ablation_")), None)
        c = v["manifest_counts"]
        lines.append(
            f"| {dn} | {c['VALID']} | {c['EQUIVALENT'] + c['LIKELY_EQUIVALENT']} | {c['STILLBORN']} | "
            f"{_rate(s['tb'])} | {_rate(s['ref_props'])} | "
            f"{abl.replace('ablation_', '') + ': ' + _rate(s[abl]) if abl else '-'} |"
        )
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def _client(spec: str, cassette: Path, timeout_s: int | None = None) -> ChatClient:
    provider, _, model = spec.partition(":")
    return ChatClient(provider, model or None, cassette=cassette, timeout_s=timeout_s)


def repair_cases(design, n: int) -> list[dict]:
    """Repair cases: n DEV mutants, in a fixed hash order.

    Never held-out: a repair prompt shows the buggy RTL, so a held-out mutant used here
    would be in a prompt and a cassette, and no longer sealed.  The repair score does
    not need unseen mutants; it is graded by equivalence, which the model never sees."""
    m = load_manifest(design)
    dev = [e for e in m["mutants"] if e.get("split") == DEV and e.get("status") == "VALID"]
    dev.sort(key=lambda e: hashlib.sha256(("repair" + e["sha256"]).encode()).hexdigest())
    return dev[:n]


# Generation statuses caused by infrastructure, not the model.  TRUNCATED = the reply hit our reply
# budget; retrying with the SAME budget would likely truncate again, so a re-run needs a new budget
# and is a new, labelled run (reviewer, 2026-11-15).
RETRYABLE = ("PROVIDER_ERROR", "INFRA_ERROR", "TRUNCATED")


def _record_infra(report: dict, dn: str, spec: str, s: int, g: GenResult) -> None:
    """Add a failed generation to infra_errors once (append-only; never removed)."""
    entry = {"design": dn, "model": spec, "sample": s, "error": f"{g.status}: {g.error or ''}"[:400]}
    if entry not in report["infra_errors"]:
        report["infra_errors"].append(entry)


def _detectors(d, gens) -> dict:
    detectors = {"tb": None, "ref_props": d.props_file.read_text(encoding="utf-8")}
    for spec, s, g in gens:
        if g.status == "OK" and g.props_file:
            detectors[f"llm::{spec}::s{s}"] = Path(g.props_file).read_text(encoding="utf-8")
        if g.feedback and g.feedback.get("props_file"):  # empty if route B crashed
            detectors[f"llm::{spec}::s{s}+fb"] = Path(g.feedback["props_file"]).read_text(encoding="utf-8")
    return detectors


def _arms(gens) -> list[tuple]:
    """One scored row per sample and route: (spec, key, gen dict, sample label, route)."""
    arms = []
    for spec, s, g in gens:
        arms.append((spec, f"llm::{spec}::s{s}", asdict(g), str(s), "plain"))
        if g.feedback:
            gd = asdict(g)
            fbs = feedback_summary(g.feedback)  # recomputed from the round log: older checkpoints lack it
            by = fbs["by_outcome"]
            gd["kept_asserts"] = g.feedback["kept_asserts"]
            gd["golden_failed"] = by["still_failing"]
            gd["dropped"] = by["dropped"]
            gd["vacuous"] = []
            why = fbs["set_aside_reasons"]
            gd["infra"] = by["infra"]
            gd["bounded_only"] = [n for n in by["set_aside"] if why.get(n) == "bounded"]
            gd["tool_errors"] = [n for n in by["set_aside"] if why.get(n) != "bounded"]
            gd["gate_fixed"] = len(by["recovered"])
            gd["route_b_status"] = fbs["route_b_status"]
            gd["uncovered_requirements"] = g.feedback["uncovered_requirements"]
            arms.append((spec, f"llm::{spec}::s{s}+fb", gd, f"{s}+feedback", "feedback"))
    return arms


def _section(manifest, km, gens, km_dev=None) -> dict:
    rows = km["rows"]
    per = []
    for spec, key, gd, sample_label, route in _arms(gens):
        entry = {"model": spec, "sample": sample_label, "route": route, "gen": gd}
        if key in km["summary"].get(HELDOUT, {}):
            entry["heldout"] = km["summary"][HELDOUT][key]
            if km_dev is not None and key in km_dev["summary"].get(DEV, {}):
                entry["dev"] = km_dev["summary"][DEV][key]
            valid = [
                r
                for r in rows
                if r["detectors"][key]["outcome"] != "INVALID" and r["detectors"]["tb"]["outcome"] != "INVALID"
            ]
            k = sum(1 for r in valid if "KILLED" in (r["detectors"][key]["outcome"], r["detectors"]["tb"]["outcome"]))
            entry["heldout_with_tb"] = {"killed": k, "valid": len(valid)}
            entry["sva_only_vs_tb"] = sum(
                1
                for r in valid
                if r["detectors"][key]["outcome"] == "KILLED" and r["detectors"]["tb"]["outcome"] != "KILLED"
            )
        per.append(entry)
    return {
        "heldout_seal": manifest["heldout_seal"],
        "kill_matrix": km["run_dir"],
        "reference": km["summary"][HELDOUT]["ref_props"],
        "tb": km["summary"][HELDOUT]["tb"],
        "samples": per,
        "kill_timing": km.get("timing", {}),
        **({"dev_kill_matrix": km_dev["run_dir"]} if km_dev else {}),
    }


def scan_truncation(cassette_dir: Path) -> dict:
    """Every successful recorded reply whose finish_reason is 'length' (cut off by the reply budget)."""
    n, hits = 0, []
    for f in sorted(Path(cassette_dir).glob("*.jsonl")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            e = json.loads(line)
            if not e.get("ok"):
                continue
            n += 1
            if finish_reason_of(e) == "length":
                hits.append(
                    {
                        "file": f.name,
                        "line": i,
                        "purpose": e.get("purpose"),
                        "message": truncation_message((e.get("request") or {}).get("max_tokens"), e.get("usage", {})),
                    }
                )
    return {"replies": n, "truncated": hits}


def generation_truncated(cassette: Path, run_dir: Path) -> str:
    """Why a sample's first answer was cut off by the reply budget, or '' if it was not.

    The recorded answer is found by matching the sample's response_0.txt (a cassette interleaves
    samples and retries)."""
    r0 = Path(run_dir) / "response_0.txt"
    if not (Path(cassette).exists() and r0.exists()):
        return ""
    want = _norm(r0.read_text(encoding="utf-8"))
    for line in Path(cassette).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        if e.get("ok") and e.get("purpose") == "sva_generate" and _norm(e.get("text", "")) == want:
            if finish_reason_of(e) == "length":
                return truncation_message((e.get("request") or {}).get("max_tokens"), e.get("usage", {}))
            return ""
    return ""


def rescore_campaign(src: Path, replays=(), *, temperature: float = 0.3) -> Path:
    """Re-score a finished campaign with the current accounting, into a NEW results folder.

    Makes no API calls.  Checkpoints are copied from ``src/gens``; each
    ``(design, model, sample, start, end)`` in ``replays`` is regenerated by
    replaying lines start..end (0-based, inclusive) of that model's cassette, so a
    sample lost to a bug in our own code is recovered with the model's own
    recorded answers, never re-drawn.  A design with a replayed sample gets its
    held-out kill matrix re-run; the others keep their kill-rate numbers and only
    have their counts recomputed.
    """
    src = Path(src)
    old = json.loads((src / "results.json").read_text(encoding="utf-8"))
    out = _results_dir("rescore")
    gens_out = out / "gens"
    gens_out.mkdir()
    for f in sorted((src / "gens").glob("*.json")):
        shutil.copy2(f, gens_out / f.name)
    report = {
        k: old[k]
        for k in (
            "models",
            "designs",
            "samples",
            "repair_cases_per_design",
            "feedback_rounds",
            "spec_file",
            "mode",
            "max_tokens",
        )
        if k in old
    }
    report.update(
        rescored_from=src.name,
        replayed=[],
        sva={},
        repair=old.get("repair", {}),
        infra_errors=list(old.get("infra_errors", [])),
        truncated_samples=[],
    )
    # the campaign's cassettes: in src itself, or in the campaign that src was rescored from
    cdir = (
        src / "cassettes"
        if (src / "cassettes").exists()
        else ROOT / "results" / old.get("rescored_from", "") / "cassettes"
    )
    report["cassette_scan"] = scan_truncation(cdir) if cdir.exists() else None
    for dn, sec in old.get("sva", {}).items():
        d = load_design(ROOT / "designs" / dn)
        manifest = load_manifest(d)
        gens, changed = [], False
        for spec in report["models"]:
            for s in range(report["samples"]):
                ckpt = gens_out / f"{dn}__{safe_name(spec)}__s{s}.json"
                g = GenResult(**json.loads(ckpt.read_text(encoding="utf-8")))
                why = (
                    generation_truncated(cdir / f"{dn}__{safe_name(spec)}.jsonl", Path(g.run_dir))
                    if g.status == "OK" and g.run_dir and cdir.exists()
                    else ""
                )
                if why:  # the first answer was cut off by our reply budget: infrastructure, not a result
                    ckpt.replace(ckpt.with_name(f"{ckpt.stem}.was_ok.json"))
                    g = GenResult(
                        model=g.model,
                        sample=g.sample,
                        run_dir=g.run_dir,
                        status="TRUNCATED",
                        error=why,
                        proposed=g.proposed,
                    )
                    write_json(ckpt, asdict(g))
                    _record_infra(report, dn, spec, s, g)
                    report["truncated_samples"].append({"design": dn, "model": spec, "sample": s, "why": why})
                rp = next((r for r in replays if tuple(r[:3]) == (dn, spec, s)), None)
                if rp:
                    lines = (
                        (src / "cassettes" / f"{dn}__{safe_name(spec)}.jsonl")
                        .read_text(encoding="utf-8")
                        .splitlines()[rp[3] : rp[4] + 1]
                    )
                    sub = out / "replay" / f"{dn}__{safe_name(spec)}__s{s}.jsonl"
                    sub.parent.mkdir(exist_ok=True)
                    sub.write_text("\n".join(lines) + "\n", encoding="utf-8")
                    try:
                        new = generate_sva(
                            d,
                            ReplayClient(sub),
                            sample=s,
                            temperature=temperature,
                            feedback_rounds=report.get("feedback_rounds", 0),
                            spec_file=report.get("spec_file", "spec.md"),
                            mode=report.get("mode", "whole"),
                            max_tokens=report.get("max_tokens", 6000),
                        )
                    except Exception as exc:  # noqa: BLE001
                        new = GenResult(
                            model=f"replay:{spec}",
                            sample=s,
                            run_dir="",
                            status="INFRA_ERROR",
                            error=f"{type(exc).__name__}: {str(exc)[:300]}",
                        )
                    rec = {
                        "design": dn,
                        "model": spec,
                        "sample": s,
                        "cassette_lines": f"{rp[3]}-{rp[4]}",
                        "was": f"{g.status}: {g.error or ''}"[:200],
                        "now": new.status,
                        "error": (new.error or "")[:200],
                        "run_dir": new.run_dir,
                    }
                    report["replayed"].append(rec)
                    if new.status not in RETRYABLE:  # replay worked: keep the old checkpoint, use the new one
                        ckpt.replace(ckpt.with_name(f"{ckpt.stem}.before_replay.json"))
                        write_json(ckpt, asdict(new))
                        g, changed = new, True
                gens.append((spec, s, g))
        if changed:
            km = run_kill_matrix(d, _detectors(d, gens), split=HELDOUT, label="rescore", full_attribution=False)
            report["sva"][dn] = _section(manifest, km, gens)
        else:
            olds = {(e["model"], e["sample"]): e for e in sec["samples"]}
            per = []
            for spec, key, gd, label, route in _arms(gens):
                e = {"model": spec, "sample": label, "route": route, "gen": gd}
                for k in ("heldout", "heldout_with_tb", "sva_only_vs_tb"):
                    if gd["status"] == "TRUNCATED":  # excluded: its old scores came from a cut-off answer
                        break
                    if k in olds.get((spec, label), {}):
                        e[k] = olds[(spec, label)][k]
                per.append(e)
            report["sva"][dn] = dict(sec, samples=per)
        write_json(out / "results.json", report)
    write_json(out / "results.json", report)
    (out / "report.md").write_text(render_campaign(report), encoding="utf-8")
    return out


def rejected_labels(fix_request: str) -> list[str]:
    """Labels of the properties listed in a gate-fix request (``Property:`` ... ``Error:`` blocks).

    An item without a label is keyed by its whitespace-normalised text."""
    out = []
    for item in re.findall(r"Property:\n(.*?)\nError: ", fix_request, re.S):
        body = re.sub(r"//[^\n]*|/\*.*?\*/", " ", item, flags=re.S)
        m = re.match(r"\s*(\w+)\s*:\s*(?:assert|assume|cover)\b", body)
        out.append(m.group(1) if m else " ".join(body.split()))
    return out


class _RouteAReplay(ReplayClient):
    """Replays one sample's recorded route-A answers (rule of the 2026-11-14 11:35 review).

    A gate-fix request contains the gate's messages, so it can differ from the
    recording after a gate change.  Per fix round:

    * ``exact``: the request is identical; the recorded answer is used.
    * ``same_set``: the set of rejected labels is identical (only the message text
      changed); the recorded answer is reused and re-judged with the new code.
    * ``set_differs`` / ``no_recording``: no recorded answer is used for that round.
      The properties only the new gate rejects are listed in ``new_only``; they count
      as gate-rejected with no fix round.

    Every round's case is logged in ``rounds``.
    """

    def __init__(self, cassette: Path, live=None):
        super().__init__(cassette)
        self.rounds: list[dict] = []
        self.live = live  # when set, a round with no usable recording is asked of the live model (re-ask)

    def complete(self, messages, *, temperature=0.2, max_tokens=4000, purpose=""):
        if not purpose.startswith("sva_fix_"):
            return super().complete(messages, temperature=temperature, max_tokens=max_tokens, purpose=purpose)
        now = rejected_labels(messages[-1]["content"])
        try:
            c = super().complete(messages, temperature=temperature, max_tokens=max_tokens, purpose=purpose)
            self.rounds.append({"round": purpose, "case": "exact", "rejected": now})
            return c
        except ProviderError:
            pass
        hit, owner = None, None
        for lst in self.by_key.values():
            hit = next((e for e in lst if e.get("purpose") == purpose), None)
            if hit:
                owner = lst
                break
        if hit is None:
            if self.live is not None:
                return self._reask(messages, temperature, max_tokens, purpose, now, "no_recording")
            self.rounds.append({"round": purpose, "case": "no_recording", "rejected": now, "new_only": now})
            raise ProviderError("REPLAY_MISS", f"no recorded answer for {purpose}")
        before = rejected_labels((hit.get("request") or {}).get("messages", [{}])[-1].get("content", ""))
        if sorted(before) == sorted(now):
            owner.remove(hit)
            self.rounds.append({"round": purpose, "case": "same_set", "rejected": now})
            return Completion(hit["text"], hit["model"], hit.get("usage", {}), hit.get("latency_s", 0.0))
        if self.live is not None:
            return self._reask(messages, temperature, max_tokens, purpose, now, "set_differs", before)
        self.rounds.append(
            {
                "round": purpose,
                "case": "set_differs",
                "rejected": now,
                "recorded": before,
                "new_only": sorted(set(now) - set(before)),
            }
        )
        raise ProviderError("REPLAY_MISS", f"{purpose}: the rejected set differs from the recording")


def _reask_method(self, messages, temperature, max_tokens, purpose, now, case, before=None):
    """Ask the live model this one gate-fix round (new answer, forced by a gate change; the first answer is kept)."""
    rec = {"round": purpose, "case": f"reasked ({case})", "rejected": now}
    if before is not None:
        rec["recorded"] = before
    self.rounds.append(rec)
    return self.live.complete(messages, temperature=temperature, max_tokens=max_tokens, purpose=purpose)


_RouteAReplay._reask = _reask_method


def _norm(text: str) -> str:
    return text.replace("\r\n", "\n").strip()


def _route_a_answers(cassette: Path, run_dir: Path) -> list[str] | None:
    """Cassette lines holding this sample's route-A answers, found by matching the
    response files in its run folder (cassettes interleave samples and retries)."""
    lines = cassette.read_text(encoding="utf-8").splitlines()
    entries = [(i, json.loads(l)) for i, l in enumerate(lines) if l.strip()]
    picked = []
    for f in sorted(run_dir.glob("response_*.txt")):
        n = f.stem.split("_")[1]
        purpose = "sva_generate" if n == "0" else f"sva_fix_{n}"
        want = _norm(f.read_text(encoding="utf-8"))
        i = next(
            (i for i, e in entries if e.get("ok") and e.get("purpose") == purpose and _norm(e["text"]) == want), None
        )
        if i is None:
            return None
        picked.append(lines[i])
    return picked or None


def _prop_status(g: GenResult) -> dict[str, str]:
    """Route-A status of every named assertion of a sample."""
    st = {}
    for d in g.gate_dropped:
        m = re.match(r"\s*(?://[^\n]*\n\s*)*(\w+)\s*:", d.get("text", ""))
        if m:
            st[m.group(1)] = "gate_rejected"
    for key, lst in (
        ("tool_error", g.tool_errors),
        ("bounded", g.bounded_only),
        ("vacuous", g.vacuous),
        ("fails_reference", g.golden_failed),
        ("kept", g.kept_asserts),
    ):
        for n in lst:
            st[n] = key
    return st


def _pdr_over(run_dir: str, limit: float) -> set[str]:
    """Assertions whose golden PDR check ran longer than ``limit`` seconds in this run."""
    ev = Path(run_dir) / "golden_formal" / "evidence.json"
    if not ev.exists():
        return set()
    checks = json.loads(ev.read_text(encoding="utf-8")).get("report", {}).get("checks", [])
    return {c["name"] for c in checks if c.get("engine") == "abc pdr" and c.get("wall_s", 0) > limit}


def _pdr_timed_out(run_dir: str) -> set[str]:
    """Assertions whose golden PDR job in this run was cut off by its time limit (job folder, no sby.log)."""
    gf = Path(run_dir) / "golden_formal"
    if not run_dir or not gf.is_dir():
        return set()
    return {
        d.name[len("assert_") : -len("_pdr")] for d in gf.glob("assert_*_pdr") if not (d / "sby" / "sby.log").exists()
    }


def replay_route_a(src: Path, *, temperature: float = 0.3, reask_fix: bool = False) -> Path:
    """Re-score route A of every sample of a re-scored campaign, by cassette replay, with the
    current gate and judge.  No API calls.  Writes a NEW results folder.

    ``src`` is a rescore folder (its ``rescored_from`` names the campaign whose cassettes are
    used).  Route B is not re-run: its requests contain counterexample traces, which are not
    reproducible run to run, so they cannot be replayed.
    """
    src = Path(src)
    old = json.loads((src / "results.json").read_text(encoding="utf-8"))
    campaign = ROOT / "results" / old.get("rescored_from", src.name)
    out = _results_dir("rescore")
    (out / "gens").mkdir()
    report = {
        k: old[k]
        for k in (
            "models",
            "designs",
            "samples",
            "repair_cases_per_design",
            "spec_file",
            "mode",
            "max_tokens",
            "grammar",
            "prompt_version",
            "timeout_s",
        )
        if k in old
    }
    if old.get("arm"):
        report["arm"] = f"{old['arm']} (route A replay)" + (
            ", fix round re-asked after the gate fix" if reask_fix else ""
        )
    report.update(
        feedback_rounds=0,
        rescored_from=src.name,
        route_a_replay=True,
        replayed=[],
        changes=[],
        sva={},
        repair=old.get("repair", {}),
        infra_errors=list(old.get("infra_errors", [])),
    )
    for dn in old.get("sva", {}):
        d = load_design(ROOT / "designs" / dn)
        manifest = load_manifest(d)
        gens = []
        for spec in report["models"]:
            for s in range(report["samples"]):
                name = f"{dn}__{safe_name(spec)}__s{s}.json"
                prev = GenResult(**json.loads((src / "gens" / name).read_text(encoding="utf-8")))
                rec = {"design": dn, "model": spec, "sample": s, "was": prev.status}
                answers = (
                    _route_a_answers(campaign / "cassettes" / f"{dn}__{safe_name(spec)}.jsonl", Path(prev.run_dir))
                    if prev.run_dir
                    else None
                )
                if not answers:
                    rec.update(now="not replayed", error="recorded answers not found; previous result kept")
                    report["replayed"].append(rec)
                    write_json(out / "gens" / name, asdict(prev))
                    gens.append((spec, s, prev))
                    continue
                sub = out / "replay" / name.replace(".json", ".jsonl")
                sub.parent.mkdir(exist_ok=True)
                sub.write_text("\n".join(answers) + "\n", encoding="utf-8")
                live = None
                if (
                    reask_fix
                ):  # only rounds the replay cannot answer go to the model; the cassette of the new asks is separate
                    live = _client(
                        spec,
                        out / "replay" / name.replace(".json", ".reask.jsonl"),
                        *([report["timeout_s"]] if report.get("timeout_s") else []),
                    )
                client = _RouteAReplay(sub, live=live)
                try:
                    g = generate_sva(
                        d,
                        client,
                        sample=s,
                        temperature=temperature,
                        feedback_rounds=0,
                        spec_file=report.get("spec_file", "spec.md"),
                        mode=report.get("mode", "whole"),
                        max_tokens=report.get("max_tokens", 6000),
                        grammar=report.get("grammar", "v4"),
                    )
                except Exception as exc:  # noqa: BLE001
                    g = GenResult(
                        model=client.label,
                        sample=s,
                        run_dir="",
                        status="INFRA_ERROR",
                        error=f"{type(exc).__name__}: {str(exc)[:300]}",
                    )
                rec.update(
                    now=g.status,
                    error=(g.error or "")[:200],
                    run_dir=g.run_dir,
                    cassette_lines=len(answers),
                    fix_rounds=client.rounds,
                )
                report["replayed"].append(rec)
                write_json(out / "gens" / name, asdict(g))
                gens.append((spec, s, g))
                # why did each assertion's status change?
                before, after = _prop_status(prev), _prop_status(g)
                # time limit: PDR now needed longer than the old limit, or the previous run's PDR job was cut off
                slow = (_pdr_over(g.run_dir, KILL_PDR_TIMEOUT) if g.run_dir else set()) | _pdr_timed_out(prev.run_dir)
                for n in sorted(set(before) | set(after)):
                    a, b = before.get(n, "absent"), after.get(n, "absent")
                    if a == b:
                        continue
                    if b == "gate_rejected" or a == "tool_error":
                        why = "gate/compiler fix"
                    elif a in ("bounded", "tool_error") and n in slow:
                        why = "time limit (old 120 s PDR limit cut the check off)"
                    else:
                        why = "other (run-to-run difference)"
                    report["changes"].append(
                        {
                            "design": dn,
                            "model": spec,
                            "sample": s,
                            "property": n,
                            "before": a,
                            "after": b,
                            "reason": why,
                        }
                    )
                write_json(out / "results.json", report)
        km = run_kill_matrix(d, _detectors(d, gens), split=HELDOUT, label="rescore", full_attribution=False)
        km_dev = run_kill_matrix(d, _detectors(d, gens), split=DEV, label="rescore_dev", full_attribution=False)
        report["sva"][dn] = _section(manifest, km, gens, km_dev)
        write_json(out / "results.json", report)
    (out / "report.md").write_text(render_campaign(report), encoding="utf-8")
    return out


def run_campaign(
    models: list[str],
    designs: list[str] = DESIGNS,
    *,
    samples: int = 3,
    repair_n: int = 6,
    do_sva: bool = True,
    do_repair: bool = True,
    temperature: float = 0.3,
    feedback: int = 0,
    resume: Path | None = None,
    retry_failed: bool = False,
    spec_file: str = "spec.md",
    mode: str = "whole",
    max_tokens: int = 6000,
    timeout_s: int | None = None,
    grammar: str = "v4",
    arm: str = "",
) -> Path:
    """Run a campaign.  Progress is saved after every step; ``resume`` continues a
    crashed campaign in its own folder, skipping finished generations and designs.

    ``retry_failed`` (only with ``resume``) also regenerates samples whose
    checkpoint has an infrastructure status (PROVIDER_ERROR / INFRA_ERROR).  The
    failed checkpoint is kept as ``<name>.failed<N>.json`` and its error stays in
    ``infra_errors``; any design with a changed sample has its held-out kill
    matrix re-run and its section replaced.  Samples that finished (status OK,
    NO_PROPERTIES, TOOL_ERROR) are never regenerated.
    """
    if grammar == "v5" and feedback > 0:
        raise ValueError("route B (--feedback) is not supported with grammar v5")
    if retry_failed and not resume:
        raise ValueError("retry_failed needs resume: it retries samples of an existing campaign")
    out = Path(resume) if resume else _results_dir("campaign")
    cassettes = out / "cassettes"
    gens_dir = out / "gens"
    gens_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "models": models,
        "designs": designs,
        "samples": samples,
        "repair_cases_per_design": repair_n,
        "feedback_rounds": feedback,
        "spec_file": spec_file,
        "mode": mode,
        "max_tokens": max_tokens,
        "timeout_s": timeout_s,
        "grammar": grammar,
        "prompt_version": PROMPT_VERSIONS[grammar],
        "arm": arm,
        "sva": {},
        "repair": {},
        "infra_errors": [],
    }
    if resume and (out / "results.json").exists():
        old = json.loads((out / "results.json").read_text(encoding="utf-8"))
        # Resuming with different settings would mix two experiments in one report.
        for k in (
            "models",
            "samples",
            "feedback_rounds",
            "spec_file",
            "mode",
            "max_tokens",
            "timeout_s",
            "grammar",
            "arm",
        ):
            if k in old and old[k] != report[k]:
                raise ValueError(f"--resume settings differ from the campaign's: {k} was {old[k]!r}, now {report[k]!r}")
        report["sva"], report["repair"] = old.get("sva", {}), old.get("repair", {})
        report["infra_errors"] = old.get("infra_errors", [])

    def save():
        report["spend_usd"] = spend.summary()  # running dollar total per priced provider (own ledger, tokens x price)
        write_json(out / "results.json", report)
        (out / "report.md").write_text(render_campaign(report), encoding="utf-8")

    def ckpt_path(dn, spec, s):
        return gens_dir / f"{dn}__{safe_name(spec)}__s{s}.json"

    def needs_retry(ckpt: Path) -> bool:
        return (
            retry_failed and ckpt.exists() and json.loads(ckpt.read_text(encoding="utf-8")).get("status") in RETRYABLE
        )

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
                        if ckpt.exists():  # failed on infrastructure: keep the evidence, then retry
                            failed = GenResult(**json.loads(ckpt.read_text(encoding="utf-8")))
                            _record_infra(report, dn, spec, s, failed)
                            n = 1
                            while (keep := ckpt.with_name(f"{ckpt.stem}.failed{n}.json")).exists():
                                n += 1
                            ckpt.replace(keep)
                        cpath = cassettes / f"{dn}__{safe_name(spec)}.jsonl"
                        client = _client(spec, cpath) if timeout_s is None else _client(spec, cpath, timeout_s)
                        try:
                            g = generate_sva(
                                d,
                                client,
                                sample=s,
                                temperature=temperature,
                                feedback_rounds=feedback,
                                spec_file=spec_file,
                                mode=mode,
                                max_tokens=max_tokens,
                                grammar=grammar,
                            )
                        except Exception as exc:  # noqa: BLE001 - one model's failure must not end the campaign
                            g = GenResult(
                                model=client.label,
                                sample=s,
                                run_dir="",
                                status="INFRA_ERROR",
                                error=f"{type(exc).__name__}: {str(exc)[:300]}",
                            )
                        if g.status in RETRYABLE:
                            _record_infra(report, dn, spec, s, g)
                        write_json(ckpt, asdict(g))
                    gens.append((spec, s, g))
                    save()
            km = run_kill_matrix(d, _detectors(d, gens), split=HELDOUT, label="campaign", full_attribution=False)
            # E4: the same kept properties on the DEV mutants, a free consistency check (held-out stays the score)
            km_dev = run_kill_matrix(d, _detectors(d, gens), split=DEV, label="campaign_dev", full_attribution=False)
            report["sva"][dn] = _section(manifest, km, gens, km_dev)
            save()
        if do_repair and dn not in report["repair"]:
            cases = repair_cases(d, repair_n)
            src = d.rtl[0].read_bytes()
            reps = []
            for spec in models:
                for e in cases:
                    mut = Mutant(
                        **{
                            k: e[k]
                            for k in (
                                "id",
                                "family",
                                "line",
                                "original",
                                "replacement",
                                "start",
                                "end",
                                "sha256",
                                "description",
                            )
                        }
                    )
                    cdir = out / "repair" / dn / safe_name(spec) / e["id"]
                    cdir.mkdir(parents=True)
                    buggy = cdir / d.rtl[0].name
                    buggy.write_bytes(mut.apply(src))
                    client = _client(spec, cassettes / f"{dn}__repair__{safe_name(spec)}.jsonl")
                    try:
                        r = repair_case(d, buggy, client, cdir / "run", case_id=e["id"])
                    except Exception as exc:  # noqa: BLE001
                        report["infra_errors"].append(
                            {
                                "design": dn,
                                "model": spec,
                                "case": e["id"],
                                "error": f"{type(exc).__name__}: {str(exc)[:300]}",
                            }
                        )
                        reps.append(
                            {
                                "model": spec,
                                "case": e["id"],
                                "family": e["family"],
                                "final": "PROVIDER_ERROR",
                                "solved_at": None,
                                "attempts": 0,
                                "tb_alone_would_accept": None,
                            }
                        )
                        continue
                    reps.append(
                        {
                            "model": spec,
                            "case": e["id"],
                            "family": e["family"],
                            "final": r.final,
                            "solved_at": r.solved_at,
                            "attempts": len(r.attempts),
                            "tb_alone_would_accept": r.tb_alone_would_accept,
                        }
                    )
            report["repair"][dn] = reps
            save()
    save()
    return out


def render_campaign(rep: dict) -> str:
    L = [
        "# LLM campaign",
        "",
        f"Models: {', '.join(rep['models'])}  ",
        *(
            [
                f"Arm: **{rep['arm']}**; grammar {rep.get('grammar', 'v4')}, prompt {rep.get('prompt_version', 'v4')}, "
                f"spec file {rep.get('spec_file', 'spec.md')}, mode {rep.get('mode', 'whole')}, reply budget "
                f"{rep.get('max_tokens', 6000)} tokens.  "
            ]
            if rep.get("arm")
            else []
        ),
        f"Samples per model per design: {rep['samples']}  ",
        "All LLM-property scores are on the sealed held-out mutants.",
        f"Kill-mode PDR limit: {KILL_PDR_TIMEOUT} s per check.",
        "",
    ]
    if rep.get("rescored_from") and not rep.get("route_a_replay"):
        L += [
            f"Re-scored offline (no API calls) from `results/{rep['rescored_from']}` with the current "
            "accounting. Held-out kill rates are carried over unless a sample was replayed below.",
            "",
        ]
    if rep.get("cassette_scan"):
        sc = rep["cassette_scan"]
        L += [
            f"Reply-budget scan of the campaign's cassettes: {sc['replies']} successful replies, "
            f"{len(sc['truncated'])} cut off by the reply budget (finish_reason `length`)."
            + "".join(f"  \n- {t['file']} line {t['line']} ({t['purpose']}): {t['message']}" for t in sc["truncated"]),
            "",
        ]
    if rep.get("truncated_samples"):
        L += [
            "**Excluded: the first answer was cut off by our reply budget (infrastructure, rule 5; "
            "never a model result, never pooled):**",
            "",
        ]
        L += [f"- {t['design']} / {t['model']} / s{t['sample']}: {t['why']}" for t in rep["truncated_samples"]]
        L.append("")
    if rep.get("route_a_replay"):
        L += [
            "**Route A of every sample was regenerated by replaying the model's own recorded answers** "
            "with the current gate and judge (no API calls, nothing re-drawn). Route B is not re-run "
            "(its requests contain counterexample traces, which differ run to run); see the source folder "
            "for route B.",
            "",
            "Numbers differ from the original campaign for three reasons: (1) route-B accounting (route B "
            "only, see the source folder); (2) the gate/compiler fix (`->` now compiles; sequences mixed into "
            "`||`/`&&` are now rejected at the gate); (3) the golden PDR time limit, 120 s -> 600 s. "
            "Gate-fix rounds: a recorded answer is used only if the round's set of rejected labels is "
            "identical to the recording ('exact', or 'same_set' when only the message text changed; the answer "
            "is re-judged with the new code). If the set differs, or nothing was recorded, no answer is used "
            "for that round, and the properties only the new gate rejects count as gate-rejected with no fix "
            "round.",
            "",
        ]
        for r in rep.get("replayed", []):
            reuse = "".join(
                f"; {x['round']}: {x['case']}"
                + (f" (no fix round for {', '.join(x['new_only'])})" if x.get("new_only") else "")
                for x in r.get("fix_rounds") or []
            )
            if r.get("fix_answers_reused"):  # folders written before the label-set rule
                reuse += f"; recorded fix answer reused for {', '.join(r['fix_answers_reused'])}"
            err = f"; {r['error'][:120]}" if r.get("error") else ""
            L.append(f"- {r['design']} / {r['model']} / s{r['sample']}: {r['was']} -> {r['now']}{reuse}{err}")
        L.append("")
        ch = rep.get("changes", [])
        L += ["### What changed in route A, property by property", ""]
        if ch:
            reasons = sorted({c["reason"] for c in ch})
            L.append("By reason: " + "; ".join(f"{r}: {sum(1 for c in ch if c['reason'] == r)}" for r in reasons))
            L += [
                "",
                "| Design | Model | Sample | Property | Before | After | Reason |",
                "|---|---|---|---|---|---|---|",
            ]
            L += [
                f"| {c['design']} | {c['model']} | {c['sample']} | {c['property']} | {c['before']} | "
                f"{c['after']} | {c['reason']} |"
                for c in ch
            ]
        else:
            L.append("No assertion changed status.")
        L.append("")
    elif rep.get("replayed"):
        L += ["Samples regenerated by replaying the model's own recorded answers (cassette), not re-drawn:", ""]
        L += [
            f"- {r['design']} / {r['model']} / sample {r['sample']} (cassette lines {r['cassette_lines']}): "
            f"was {r['was'][:100]}; now {r['now']}{(': ' + r['error'][:100]) if r['error'] else ''}"
            for r in rep["replayed"]
        ]
        L.append("")

    def fb_of(e):
        """Route-B summary for a '+feedback' row, recomputed from the stored round log."""
        g = e["gen"]
        return feedback_summary(g["feedback"]) if e.get("route") == "feedback" and g.get("feedback") else None

    if rep["sva"]:
        L += [
            "## 1. Generated assertions",
            "",
            "'Fixed': on plain rows, properties repaired after a gate error; on '+feedback' rows, properties "
            "recovered from counterexamples. 'Contradict reference': on '+feedback' rows, only the properties "
            "the model answered for and the judge still rejects (still failing). 'Dropped': properties with "
            "no usable version (plain rows: still gate-rejected after the fix rounds; '+feedback' rows: the "
            "model left the correction out or broke its syntax). 'Infra / set aside' is never counted "
            "against the model: provider or formal-tool errors, and properties proven only to a bound.",
            "",
            "| Design | Model | Sample | Proposed | Gate-rejected (1st try) | Fixed | Contradict reference | Dropped | Vacuous | Infra / set aside | Kept asserts | Held-out kill rate (formal) | With testbench | Kills TB missed | Requirements left unchecked |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for dn, v in rep["sva"].items():
            L.append(
                f"| {dn} | *hand-written reference* | - | - | - | - | - | - | - | - | - | {_rate(v['reference'])} | - | - | - |"
            )
            L.append(f"| {dn} | *testbench only* | - | - | - | - | - | - | - | - | - | {_rate(v['tb'])} | - | - | - |")
            for e in v["samples"]:
                g = e["gen"]
                if g["status"] != "OK":
                    L.append(
                        f"| {dn} | {e['model']} | {e['sample']} | {g['proposed']} | - | - | - | - | - | - | 0 | "
                        f"{g['status']}: {(g['error'] or '')[:60]} | - | - | - |"
                    )
                    continue
                h = e.get("heldout")
                wt = e.get("heldout_with_tb")
                failed, dropped = len(g["golden_failed"]), len(g.get("gate_dropped", []))
                aside = len(g.get("tool_errors", [])) + len(g.get("bounded_only", []))
                fbs = fb_of(e)
                if fbs:  # results.json written before the fix had wrong counts
                    by = fbs["by_outcome"]
                    failed, dropped, aside = (
                        len(by["still_failing"]),
                        len(by["dropped"]),
                        len(by["infra"]) + len(by["set_aside"]),
                    )
                L.append(
                    f"| {dn} | {e['model']} | {e['sample']} | {g['proposed']} | {g['gate_rejected_first']} | "
                    f"{g['gate_fixed']} | {failed} | {dropped} | {len(g['vacuous'])} | {aside} | "
                    f"{len(g['kept_asserts'])} | "
                    f"{_rate(h) if h else '-'} | {fmt_rate(wt['killed'], wt['valid']) if wt else '-'} | "
                    f"{e.get('sva_only_vs_tb', '-')} | {', '.join(g.get('uncovered_requirements', [])) or 'none'} |"
                )
        L.append("")
        fb_rows = [(dn, e, fb_of(e)) for dn, v in rep["sva"].items() for e in v["samples"] if fb_of(e)]
        if fb_rows:
            L += [
                "### Route B (counterexample feedback): outcome of every property sent back",
                "",
                "Each property that failed on the reference (or was vacuous) in route A gets exactly one "
                "outcome. Only 'still failing' counts against the model. 'Set aside' gives the reason: bounded "
                "(proven only to a depth, rule 6) or tool error (our infrastructure, rule 5). Route B only adds "
                "properties to route A's set, so a sample that lost some feedback requests ('partial_infra') "
                "has a valid LOWER BOUND as its route-B rate; it is shown on its own row, never pooled. "
                "'all_infra' and 'crashed' samples are excluded.",
                "",
                "| Design | Model | Sample | Sent back | Recovered | Still failing | Dropped | Infra | Set aside | Route-B status |",
                "|---|---|---|---|---|---|---|---|---|---|",
            ]
            for dn, e, fbs in fb_rows:
                by = fbs["by_outcome"]
                err = e["gen"]["feedback"].get("error")
                why = list(fbs["set_aside_reasons"].values())
                aside = str(len(by["set_aside"]))
                if why:
                    aside += " (" + ", ".join(f"{why.count(r)} {r}" for r in sorted(set(why))) + ")"
                L.append(
                    f"| {dn} | {e['model']} | {e['sample']} | {len(fbs['outcomes'])} | {len(by['recovered'])} | "
                    f"{len(by['still_failing'])} | {len(by['dropped'])} | {len(by['infra'])} | "
                    f"{aside} | {fbs['route_b_status']}"
                    f"{(': ' + err[:80]) if err else ''} |"
                )
            L.append("")
        L += [
            "### Pooled held-out kill rate per model",
            "",
            "Route A is the headline. '+feedback' pools only samples whose route B is complete; partial-infra "
            "samples follow as lower bounds, one row each.",
            "",
            "| Design | Model | Pooled | Samples pooled | Excluded |",
            "|---|---|---|---|---|",
        ]
        for dn, v in rep["sva"].items():
            for model in rep["models"]:
                for route in ("plain", "feedback"):
                    es = [e for e in v["samples"] if e["model"] == model and e.get("route", "plain") == route]
                    if not es:
                        continue
                    status = {id(e): (fb_of(e)["route_b_status"] if fb_of(e) else "complete") for e in es}
                    full = [e for e in es if route == "plain" or status[id(e)] in POOLABLE_ROUTE_B]
                    lower = [e for e in es if route == "feedback" and status[id(e)] == "partial_infra"]
                    excl = [e for e in es if e not in full and e not in lower]
                    hs = [e["heldout"] for e in full if e.get("heldout")]
                    k, n = sum(h["killed"] for h in hs), sum(h["valid"] for h in hs)
                    name = f"{model}{' (+feedback)' if route == 'feedback' else ''}"
                    excluded = ", ".join(f"s{e['sample'].split('+')[0]} ({status[id(e)]})" for e in excl) or "-"
                    L.append(
                        f"| {dn} | {name} | {fmt_rate(k, n) if hs else 'none poolable'} | {len(hs)} | {excluded} |"
                    )
                    for e in lower:
                        h = e.get("heldout")
                        lost = fb_of(e)["requests_lost"]
                        L.append(
                            f"| {dn} | {name}, s{e['sample'].split('+')[0]} | "
                            f"{('lower bound ' + _rate(h)) if h else '-'} ({lost} feedback request(s) lost) | "
                            f"not pooled | - |"
                        )
        L.append("")
        near = []
        for dn, v in rep["sva"].items():
            rec = [e for e in v["samples"] if e.get("route", "plain") == "plain"]
            if rec and all("near_limit_checks" in e["gen"] for e in rec):
                cs = [
                    c
                    for e in rec
                    for c in e["gen"]["near_limit_checks"]
                    + (e["gen"].get("feedback") or {}).get("near_limit_checks", [])
                ]
                near.append(
                    f"{dn}: {len(cs)}" + (" (" + ", ".join(sorted({c["name"] for c in cs}))[:300] + ")" if cs else "")
                )
            else:
                near.append(f"{dn}: not recorded (samples generated before timing was recorded)")
        L += [
            "Golden checks finishing within 2x of their time limit (a verdict a busier machine could flip): "
            + "; ".join(near),
            "",
        ]
        kt = []
        for dn, v in rep["sva"].items():
            t = v.get("kill_timing")
            if t is None:
                kt.append(f"{dn}: not recorded")
                continue
            surv = sorted({m for x in t.values() for m in x["survived_after_fallback"]})
            kt.append(
                f"{dn}: {sum(x['near_limit_checks'] for x in t.values())} near limit, "
                f"{sum(x['pdr_fell_back'] for x in t.values())} PDR fall-backs"
                + (f", survived after fall-back: {', '.join(surv)}" if surv else "")
            )
        L += ["Mutant (kill) checks: " + "; ".join(kt), ""]
    if rep.get("infra_errors"):
        L += ["## Infrastructure errors (not counted against any model)", ""]
        L += [
            f"- {e['design']} / {e['model']} / {e.get('sample', e.get('case'))}: {e['error'][:160]}"
            for e in rep["infra_errors"]
        ]
        L.append("")
    if rep["repair"]:
        L += [
            "## 2. Repairs (graded by formal equivalence; the model never sees that grade)",
            "",
            "'Reset-only difference': visible PASS and not equivalent, but equivalent once reset is assumed "
            "to stay inactive after the start; neither correct nor incorrect, listed for a hand check.",
            "",
            "| Design | Model | Cases | Correct | Correct (bounded) | Plausible but INCORRECT | Reset-only difference | Visible fail | Guard/no code | Provider error | Truncated (our reply budget) | Solved on 1st try | Solved within 3 tries (with feedback) |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for dn, reps in rep["repair"].items():
            for model in rep["models"]:
                rs = [r for r in reps if r["model"] == model]
                cnt = lambda f: sum(1 for r in rs if r["final"] == f)  # noqa: E731
                infra = cnt("PROVIDER_ERROR")
                trunc = cnt("TRUNCATED")  # infrastructure too: never counted against the model
                scored = len(rs) - infra - trunc
                p1 = sum(1 for r in rs if r["solved_at"] == 1)
                p3 = sum(1 for r in rs if r["solved_at"])
                L.append(
                    f"| {dn} | {model} | {len(rs)} | {cnt('CORRECT')} | {cnt('CORRECT_BOUNDED')} | "
                    f"{cnt('PLAUSIBLE_INCORRECT')} | {cnt('RESET_ONLY_DIFFERENCE')} | {cnt('VISIBLE_FAIL')} | "
                    f"{cnt('GUARD_REJECTED') + cnt('NO_CODE')} | "
                    f"{infra} | {trunc} | {fmt_rate(p1, scored)} | {fmt_rate(p3, scored)} |"
                )
        tb_accept = sum(1 for reps in rep["repair"].values() for r in reps if r.get("tb_alone_would_accept"))
        L += [
            "",
            f"Candidates that passed the testbench but failed a formal property "
            f"(a testbench-only judge would have accepted them): **{tb_accept}**",
            "",
        ]
    return "\n".join(L) + "\n"
