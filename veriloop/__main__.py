"""Command line.  Run ``python -m veriloop <command> -h`` for options.

Judges
  check     <design> [--props F]                 SVA-subset gate only
  sim       <design> [--rtl F..] [--seed N]      simulation judge
  formal    <design> [--rtl F..] [--props F]     formal judge
  equiv     <design> --rtl F                     formal equivalence with the reference

Mutation qualification
  mutants   <design> --build | --show            generate/filter/split/seal, or list
  killmatrix <design> [--props F --label L] [--split dev|heldout|all]

LLM experiments (need an API key, see veriloop/llm.py)
  list-models --provider groq|gemini|nvidia|openrouter [--filter TEXT]
  gen-sva   <design> --model groq:openai/gpt-oss-120b [--samples N]
  repair    <design> --model ... --rtl BUGGY.sv
  xsim-check <design> [--mutants N]              compiled monitors (Icarus) vs native SVA (Vivado XSim)
  baseline                                        kill matrices for all designs (no API)
  campaign  --models groq:openai/gpt-oss-120b gemini:gemma-3-27b-it [--samples 3] [--repair-cases 6]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .design import elaborate_ports, load_design
from .sva_subset import READ_GRAMMAR, SvaSubsetError, helper_ports, parse_items, validate


def _design(a):
    d = load_design(a.design)
    if getattr(a, "rtl", None):
        d = d.with_rtl([Path(p) for p in a.rtl])
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="veriloop", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("check")
    s.add_argument("design")
    s.add_argument("--props")
    s = sub.add_parser("sim")
    s.add_argument("design")
    s.add_argument("--rtl", nargs="+")
    s.add_argument("--props")
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--no-props", action="store_true")
    s = sub.add_parser("formal")
    s.add_argument("design")
    s.add_argument("--rtl", nargs="+")
    s.add_argument("--props")
    s.add_argument("--depth", type=int)
    s.add_argument("--jobs", type=int, default=2)
    s.add_argument("--no-lemmas", action="store_true")
    s.add_argument("--no-pdr", action="store_true")
    s = sub.add_parser("equiv")
    s.add_argument("design")
    s.add_argument("--rtl", required=True)
    s = sub.add_parser("mutants")
    s.add_argument("design")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--build", action="store_true")
    g.add_argument("--show", action="store_true")
    s = sub.add_parser("killmatrix")
    s.add_argument("design")
    s.add_argument("--props")
    s.add_argument("--label", default="extra")
    s.add_argument("--split", default="all", choices=["dev", "heldout", "all"])
    s = sub.add_parser("gen-sva")
    s.add_argument("design")
    s.add_argument("--model", required=True)
    s.add_argument("--samples", type=int, default=1)
    s.add_argument("--temperature", type=float, default=0.3)
    s.add_argument("--score", action="store_true", help="score each sample on the held-out mutants right away")
    s.add_argument(
        "--feedback",
        type=int,
        default=0,
        metavar="N",
        help="route B: up to N rounds of counterexample feedback (scored separately)",
    )
    s.add_argument(
        "--spec", default="spec.md", help="spec file in the design folder (spec_v2.md = with worked examples)"
    )
    s.add_argument(
        "--mode",
        default="whole",
        choices=["whole", "per_requirement"],
        help="one request for the whole spec, or one per requirement",
    )
    s.add_argument(
        "--max-tokens",
        type=int,
        default=6000,
        help="reply budget per generation request (labelled in results when not 6000)",
    )
    s.add_argument(
        "--timeout", type=int, default=None, help="request timeout in seconds (default 600 on nvidia, 180 elsewhere)"
    )
    s.add_argument(
        "--grammar",
        default="v4",
        choices=["v4", "v5"],
        help="subset grammar and prompt rules (v5 = ranges + helper registers)",
    )
    s = sub.add_parser("repair")
    s.add_argument("design")
    s.add_argument("--model", required=True)
    s.add_argument("--rtl", required=True)
    s.add_argument("--attempts", type=int, default=3)
    s = sub.add_parser("list-models")
    s.add_argument("--provider", required=True)
    s.add_argument("--filter", default="", help="only show IDs containing this text")
    s = sub.add_parser("spec-examples", help="run the worked examples of a spec file against the reference RTL")
    s.add_argument("design")
    s.add_argument("--spec", default="spec_v2.md")
    s = sub.add_parser("xsim-check")
    s.add_argument("design")
    s.add_argument("--mutants", type=int, default=15)
    s.add_argument("--seed", type=int, default=1)
    s = sub.add_parser("baseline")
    s.add_argument("--designs", nargs="+")
    s = sub.add_parser("bugs-check", help="check the hand-written realistic bugs of a design (P4b b)")
    s.add_argument("design", help="design folder, or with --log-only a bugcheck.json report")
    s.add_argument(
        "--log-only", action="store_true", help="only append an existing report's escapes to docs/JUDGE_ESCAPES.md"
    )
    s = sub.add_parser(
        "bugs-freeze", help="check, then freeze (hash) a design's realistic bugs; refuses on any unfair case"
    )
    s.add_argument("design")
    s = sub.add_parser("campaign")
    s.add_argument("--models", nargs="+", required=True)
    s.add_argument("--designs", nargs="+")
    s.add_argument("--samples", type=int, default=3)
    s.add_argument("--repair-cases", type=int, default=6)
    s.add_argument("--feedback", type=int, default=0, metavar="N", help="also run route B with N feedback rounds")
    s.add_argument("--resume", help="continue a crashed campaign in this results folder")
    s.add_argument(
        "--max-tokens",
        type=int,
        default=6000,
        help="reply budget per generation request (labelled in results when not 6000)",
    )
    s.add_argument("--timeout", type=int, default=None, help="request timeout in seconds for generation requests")
    s.add_argument(
        "--grammar",
        default="v4",
        choices=["v4", "v5"],
        help="subset grammar and prompt rules (v5 = ranges + helper registers)",
    )
    s.add_argument("--arm", default="", help="label of the v2 arm (E0/E1/E2/E3), recorded in results.json")
    s.add_argument(
        "--spec", default="spec.md", help="spec file in each design folder (spec_v2.md = with worked examples)"
    )
    s.add_argument(
        "--mode",
        default="whole",
        choices=["whole", "per_requirement"],
        help="one request for the whole spec, or one per requirement",
    )
    s.add_argument(
        "--retry-failed",
        action="store_true",
        help="with --resume: regenerate samples that failed on infrastructure "
        "(PROVIDER_ERROR / INFRA_ERROR) and rescore their designs",
    )
    s.add_argument("--no-sva", action="store_true")
    s.add_argument("--no-repair", action="store_true")
    s = sub.add_parser(
        "route-c", help="route C: refine a finished campaign's samples against DEV mutants, score on held-out"
    )
    s.add_argument("source", help="results folder of the finished campaign (arm) whose route-A samples are refined")
    s.add_argument("--models", nargs="+")
    s.add_argument("--designs", nargs="+")
    s.add_argument("--rounds", type=int, default=2)
    s.add_argument("--batch", type=int, default=3)
    s.add_argument("--max-tokens", type=int, default=6000)
    s.add_argument("--followup-max-tokens", type=int, default=None)
    s.add_argument("--timeout", type=int, default=None)
    s.add_argument("--arm", default="")
    s.add_argument("--resume", help="continue a crashed route-C run in this results folder")
    s = sub.add_parser(
        "route-d",
        help="route D: spec-example feedback on finished route-A samples, score on held-out and dev (V3_SPEC R2)",
    )
    s.add_argument(
        "sources",
        nargs="+",
        help="finished campaign folders with the same grammar/spec (e.g. E2 and E2more); sample numbers continue across them",
    )
    s.add_argument("--models", nargs="+")
    s.add_argument("--designs", nargs="+")
    s.add_argument("--rounds", type=int, default=2)
    s.add_argument("--batch", type=int, default=5)
    s.add_argument("--max-tokens", type=int, default=20000)
    s.add_argument("--timeout", type=int, default=None)
    s.add_argument("--arm", default="")
    s.add_argument("--resume", help="continue a crashed route-D run in this results folder")
    s = sub.add_parser("rescore", help="re-score a finished campaign into a new folder (no API calls)")
    s.add_argument("campaign", help="results folder of the finished campaign")
    s.add_argument(
        "--replay",
        nargs=4,
        action="append",
        default=[],
        metavar=("DESIGN", "MODEL", "SAMPLE", "LINES"),
        help="regenerate one sample from its recorded answers: cassette lines START-END (0-based, "
        "inclusive) of cassettes/<design>__<model>.jsonl",
    )
    s.add_argument(
        "--route-a-all",
        action="store_true",
        help="replay route A of EVERY sample with the current gate and judge (CAMPAIGN must be a "
        "rescore folder; route B is not re-run)",
    )
    s.add_argument(
        "--split-terms",
        action="store_true",
        help="term splitting (V3_SPEC S5): split the asserts that failed the golden check into one property per "
        "consequent term, keep the proven parts, score route A and route A + split (no API)",
    )
    s.add_argument(
        "--reask-fix",
        action="store_true",
        help="with --route-a-all: a gate-fix round the recording cannot answer (the gate changed) is asked "
        "of the live model (API calls, only those rounds; needs the provider key)",
    )
    s = sub.add_parser(
        "repair-run", help="run frozen repair-plan cases with a model (API calls; checkpointed per case)"
    )
    s.add_argument("design")
    s.add_argument("--model", required=True)
    s.add_argument("--judge", choices=["full", "weak_ablation"], default="full")
    s.add_argument("--cases", nargs="*", help="case IDs (default: every eligible case under the judge)")
    s.add_argument("--max-tokens", type=int, required=True, help="reply budget, the same for every model")
    s.add_argument("--attempts", type=int, default=3)
    s.add_argument("--out", help="results folder (default: a new results/<time>_repair folder)")
    s.add_argument(
        "--pilot", action="store_true", help="engineering pilot: a results/<time>_pilot folder, never pooled"
    )
    s.add_argument("--retry-infra", action="store_true", help="re-run cases that ended on infrastructure")
    s = sub.add_parser("repair-compare", help="combined table of several repair-run folders (one model each)")
    s.add_argument("folders", nargs="+")
    s.add_argument("--out", required=True)
    s = sub.add_parser(
        "route-d-render", help="render the route-D requests for every OK sample of a folder; no API (V3_SPEC D8)"
    )
    s.add_argument("folder")
    s.add_argument("--designs", nargs="*", default=None)
    s = sub.add_parser(
        "oracle-audit", help="soundness and recall of the spec-example oracle on recorded samples; no API (V3_SPEC D2)"
    )
    s.add_argument("folders", nargs="+")
    s = sub.add_parser("indicators", help="behaviour indicators per sample from the dev matrices; no API (V3_SPEC M)")
    s.add_argument("folders", nargs="+")
    s = sub.add_parser(
        "assumptions-check", help="check (and with --seal, hash) a design's environment assumptions; no API (V3 P1)"
    )
    s.add_argument("design")
    s.add_argument(
        "--seal", action="store_true", help="write the sha256 of the assumptions file into design.json (after review)"
    )
    s.add_argument("--no-sim", action="store_true", help="skip the reference testbench run")
    s = sub.add_parser(
        "v3-summary", help="R3 summary of the v3 SVA arms from route-d and split folders; no API (V3_SPEC R3)"
    )
    s.add_argument("--routed", nargs="+", required=True)
    s.add_argument("--splits", nargs="+", required=True)
    s = sub.add_parser(
        "helper-cap",
        help="offline helper-cap sensitivity: re-gate cap-dropped helpers/properties with a larger cap; no API",
    )
    s.add_argument("folders", nargs="+")
    s.add_argument("--cap", type=int, default=8)
    s = sub.add_parser(
        "union-report", help="pooled-sample (union) scoring of a campaign/rescore folder; no API (V2_SPEC A)"
    )
    s.add_argument("folder")
    s.add_argument(
        "--sanity",
        nargs=2,
        action="append",
        default=[],
        metavar=("DESIGN", "MODEL"),
        help="also run the formal kill matrix on the concatenated kept properties of MODEL's OK samples "
        "of DESIGN and check it equals the OR (A2); repeatable",
    )
    s = sub.add_parser(
        "posthoc-judge", help="would the FULL judge have accepted the weak judge's plausible-but-wrong fixes? (no API)"
    )
    s.add_argument("folder")
    s.add_argument("--judge", default="weak_ablation")
    s = sub.add_parser(
        "golden-reference",
        help="golden formal on every design's reference properties; writes results/<time>_golden_reference",
    )
    s = sub.add_parser("repair-report", help="report of a repair-run folder: n and Wilson CIs, splits, infrastructure")
    s.add_argument("folder")
    s = sub.add_parser(
        "repair-plan",
        help="eligibility of repair cases under the full and weak judges (no API), "
        "then freeze designs/<d>/repair_plan.json",
    )
    s.add_argument("design")
    a = ap.parse_args(argv)
    if a.cmd == "campaign" and a.retry_failed and not a.resume:
        ap.error("--retry-failed needs --resume <campaign folder>")

    if a.cmd == "list-models":
        from .llm import ProviderError, list_models

        try:
            ids = [i for i in list_models(a.provider) if a.filter.lower() in i.lower()]
        except ProviderError as exc:
            print(f"PROVIDER_ERROR {exc}")
            return 2
        print("\n".join(ids))
        print(f"({len(ids)} models)")
        return 0

    if a.cmd == "repair-compare":
        from .repair_report import combined_report

        print(combined_report([Path(f) for f in a.folders], Path(a.out)).read_text(encoding="utf-8"))
        return 0

    if a.cmd == "route-d-render":
        from .route_d import render_samples

        out = render_samples(Path(a.folder), a.designs)
        print((out / "report.md").read_text(encoding="utf-8"))
        print(f"results: {out}")
        return 0
    if a.cmd == "oracle-audit":
        from .route_d import oracle_audit

        out = oracle_audit([Path(x) for x in a.folders])
        print((out / "report.md").read_text(encoding="utf-8"))
        print(f"results: {out}")
        return 0
    if a.cmd == "assumptions-check":
        from .assumptions import check_assumptions, seal
        from .audit import _results_dir

        if a.seal:
            print(f"sealed: {seal(Path(a.design))}")
        d = load_design(a.design)
        out = _results_dir(f"assumptions_{d.name}")
        rep = check_assumptions(d, out=out, simulate=not a.no_sim)
        print(f"design {rep['design']}: {len(rep['assumptions'])} assumption(s)")
        for n, r in rep.get("covers", {}).items():
            print(f"  {n}: {r['status']}")
        if "testbench" in rep:
            print(
                f"  testbench: {rep['testbench']['status']}, assumption failures {rep['testbench']['assume_failures'] or 'none'}"
            )
        print(f"ok: {rep['ok']}  ({rep.get('error', '')})")
        print(f"results: {out}")
        return 0 if rep["ok"] else 1
    if a.cmd == "helper-cap":
        from .helper_cap import helper_cap_rescore

        out = helper_cap_rescore([Path(x) for x in a.folders], cap=a.cap)
        print((out / "report.md").read_text(encoding="utf-8"))
        print(f"results: {out}")
        return 0
    if a.cmd == "v3-summary":
        from .v3_summary import run_summary

        out = run_summary([Path(x) for x in a.routed], [Path(x) for x in a.splits])
        print((out / "report.md").read_text(encoding="utf-8"))
        print(f"results: {out}")
        return 0
    if a.cmd == "indicators":
        from .indicators import run_indicators

        out = run_indicators([Path(x) for x in a.folders])
        print((out / "report.md").read_text(encoding="utf-8"))
        print(f"results: {out}")
        return 0
    if a.cmd == "union-report":
        from .audit import _results_dir
        from .union import run_union

        out = _results_dir("union")
        run_union(Path(a.folder), out, tuple(tuple(x) for x in a.sanity))
        print((out / "report.md").read_text(encoding="utf-8"))
        print(f"results: {out}")
        return 0

    if a.cmd == "posthoc-judge":
        from .audit import posthoc_full_judge

        print(f"results: {posthoc_full_judge(Path(a.folder), a.judge)}")
        return 0

    if a.cmd == "golden-reference":
        from .audit import golden_reference

        print(f"results: {golden_reference()}")
        return 0

    if a.cmd == "repair-report":
        from .repair_report import repair_report  # with bounds for cut-off replies (2026-11-15 20:15 ruling)

        path = repair_report(Path(a.folder))
        print(path.read_text(encoding="utf-8"))
        return 0

    if a.cmd == "repair-run":
        from .campaign import _client, _results_dir
        from .evidence import safe_name
        from .repair_plan import run_cases

        d = load_design(a.design)
        out = Path(a.out) if a.out else _results_dir("pilot" if a.pilot else "repair")
        client = _client(a.model, out / "cassettes" / f"{d.name}__{safe_name(a.model)}.jsonl")
        run_cases(
            d,
            client,
            a.judge,
            out,
            case_ids=a.cases,
            max_tokens=a.max_tokens,
            attempts=a.attempts,
            retry_infra=a.retry_infra,
            label="pilot" if a.pilot else "",
        )
        print(f"results: {out}")
        return 0

    if a.cmd == "repair-plan":
        from .repair_plan import build_plan

        print(f"plan: {build_plan(load_design(a.design))}")
        return 0

    if a.cmd == "bugs-freeze":
        from .bugs import freeze_bugs

        freeze_bugs(load_design(a.design))
        return 0

    if a.cmd == "bugs-check":
        from .bugs import ESCAPES, check_bugs, log_escapes

        if a.log_only:
            print(f"judge escapes logged to {ESCAPES.name}: {log_escapes(Path(a.design))}")
        else:
            check_bugs(load_design(a.design))
        return 0

    if a.cmd == "rescore":
        from .campaign import replay_route_a, rescore_campaign

        if a.split_terms:
            from .split_rescore import split_rescore

            out = split_rescore(Path(a.campaign))
            print((out / "report.md").read_text(encoding="utf-8"))
            print(f"results: {out}")
            return 0
        if a.route_a_all:
            if a.replay:
                ap.error("--route-a-all replays every sample; it does not take --replay")
            out = replay_route_a(Path(a.campaign), reask_fix=a.reask_fix)
            print((out / "report.md").read_text(encoding="utf-8"))
            print(f"results: {out}")
            return 0
        replays = []
        for dn, spec, smp, lines in a.replay:
            start, _, end = lines.partition("-")
            replays.append((dn, spec, int(smp), int(start), int(end or start)))
        out = rescore_campaign(Path(a.campaign), replays)
        print((out / "report.md").read_text(encoding="utf-8"))
        print(f"results: {out}")
        return 0

    if a.cmd == "route-d":
        from .route_d_driver import run_route_d

        out = run_route_d(
            [Path(x) for x in a.sources],
            models=a.models,
            designs=a.designs,
            rounds=a.rounds,
            batch=a.batch,
            max_tokens=a.max_tokens,
            timeout_s=a.timeout,
            arm=a.arm,
            resume=Path(a.resume) if a.resume else None,
        )
        print((out / "report.md").read_text())
        print(f"results: {out}")
        return 0
    if a.cmd == "route-c":
        from .route_c import run_route_c

        out = run_route_c(
            Path(a.source),
            models=a.models,
            designs=a.designs,
            rounds=a.rounds,
            batch=a.batch,
            max_tokens=a.max_tokens,
            followup_max_tokens=a.followup_max_tokens,
            timeout_s=a.timeout,
            arm=a.arm,
            resume=Path(a.resume) if a.resume else None,
        )
        print((out / "report.md").read_text())
        print(f"results: {out}")
        return 0

    if a.cmd in ("baseline", "campaign"):
        from .campaign import DESIGNS, run_baseline, run_campaign

        designs = a.designs or DESIGNS
        out = (
            run_baseline(designs)
            if a.cmd == "baseline"
            else run_campaign(
                a.models,
                designs,
                samples=a.samples,
                repair_n=a.repair_cases,
                do_sva=not a.no_sva,
                do_repair=not a.no_repair,
                feedback=a.feedback,
                spec_file=a.spec,
                mode=a.mode,
                max_tokens=a.max_tokens,
                timeout_s=a.timeout,
                grammar=a.grammar,
                arm=a.arm,
                resume=Path(a.resume) if a.resume else None,
                retry_failed=a.retry_failed,
            )
        )
        print((out / "report.md").read_text())
        print(f"results: {out}")
        return 0

    d = _design(a)
    props_text = Path(a.props).read_text(encoding="utf-8") if getattr(a, "props", None) else None

    if a.cmd == "spec-examples":
        from .spec_examples import run_spec_examples

        res = run_spec_examples(d, a.spec)
        for r in res:
            print(f"{r.name}: {'PASS' if r.passed else 'FAIL'}  ({r.title}) {'; '.join(r.errors[:3])}")
        return 0 if res and all(r.passed for r in res) else 1

    if a.cmd == "xsim-check":
        from .xsim_check import cross_check

        cross_check(d, n_mutants=a.mutants, seed=a.seed)
        return 0

    if a.cmd == "check":
        ports, params = elaborate_ports(d)
        try:
            helpers, props = parse_items(
                props_text if props_text is not None else d.props_file.read_text(), READ_GRAMMAR
            )
            ext = helper_ports(helpers, ports, params)
            for p in props:
                validate(p, ext, params)
        except SvaSubsetError as exc:
            print(f"REJECTED: {exc}")
            return 2
        print(f"ACCEPTED: {len(props)} properties")
        return 0

    if a.cmd == "sim":
        from .judge import run_sim

        v = run_sim(d, seed=a.seed, with_props=not a.no_props, props_text=props_text)
        print(f"{v.status}  ({'; '.join(v.reasons)})")
        print(f"  checks={v.checks} covers_hit={v.covers_hit} never_triggered={v.never_triggered}")
        print(f"  evidence: {v.run_dir}")
        return 0 if v.status == "PASS" else 1

    if a.cmd == "formal":
        from .formal import run_formal

        r = run_formal(d, props_text=props_text, depth=a.depth, jobs=a.jobs, lemmas=not a.no_lemmas, pdr=not a.no_pdr)
        if r.error:
            print("ERROR:", r.error)
            return 3
        for x in r.results:
            print(f"  {x.kind:8} {x.name:28} {x.status:12} {x.detail}")
        print(f"  summary: {r.summary()}")
        print(f"  evidence: {r.run_dir}")
        return 1 if r.failed() else 0

    if a.cmd == "equiv":
        from .equiv import check_equivalence
        from .evidence import new_run_dir

        base = load_design(a.design)
        r = check_equivalence(base, Path(a.rtl), new_run_dir("equiv", base.name) / "job")
        print(f"{r.status}: {r.detail} {r.trace}")
        return 0 if r.status in ("EQUIVALENT", "BOUNDED_EQUIVALENT") else 1

    if a.cmd == "mutants":
        from .qualify import build_manifest, load_manifest

        m = build_manifest(d) if a.build else load_manifest(d)
        print(json.dumps({k: m[k] for k in ("counts", "split_counts", "heldout_seal")}, indent=1))
        if a.show:
            for e in m["mutants"]:
                print(f"  {e['id']:18} {e['status']:18} {e.get('split', ''):8} L{e['line']}: {e['description']}")
        return 0

    if a.cmd == "killmatrix":
        from .qualify import run_kill_matrix

        det = {"tb": None, "ref_props": d.props_file.read_text(encoding="utf-8")}
        if props_text:
            det[a.label] = props_text
        r = run_kill_matrix(d, det, split=a.split)
        print((Path(r["run_dir"]) / "kill_matrix.md").read_text().split("## Per mutant")[0])
        return 0

    from .llm import ChatClient

    provider, _, model = a.model.partition(":")
    if a.cmd == "gen-sva":
        from .evidence import short_model
        from .gen_sva import generate_sva
        from .qualify import HELDOUT, run_kill_matrix
        from .stats import fmt_rate

        for s in range(a.samples):
            client = ChatClient(provider, model or None, timeout_s=a.timeout)
            g = generate_sva(
                d,
                client,
                sample=s,
                temperature=a.temperature,
                feedback_rounds=a.feedback,
                spec_file=a.spec,
                mode=a.mode,
                max_tokens=a.max_tokens,
                grammar=a.grammar,
            )
            print(
                f"sample {s}: {g.status} kept={g.kept_asserts} golden_failed={g.golden_failed} "
                f"vacuous={g.vacuous} bounded_set_aside={g.bounded_only} gate_dropped={len(g.gate_dropped)}"
            )
            if g.requirements:
                print(
                    "  requirements with no surviving assertion: "
                    + (", ".join(g.uncovered_requirements) or "none")
                    + (f"   (untraced: {len(g.untraced_asserts)})" if g.untraced_asserts else "")
                )
            if g.feedback:
                fb = g.feedback
                by = fb["by_outcome"]
                print(
                    f"  feedback route ({fb['route_b_status']}): recovered={by['recovered']} "
                    f"still_failing={by['still_failing']} dropped={by['dropped']} infra={by['infra']} "
                    f"set_aside={by['set_aside']} "
                    f"unchecked requirements: {', '.join(fb['uncovered_requirements']) or 'none'}"
                )
                if fb.get("error"):
                    print(f"  feedback route error (tool, not the model): {fb['error']}")
            print(f"  folder: {g.run_dir}")
            if g.error:
                print(f"  error: {g.error}")
            if a.score and g.status == "OK":
                label = f"{short_model(client.label)}_s{s}"
                det = {
                    "tb": None,
                    "ref_props": d.props_file.read_text(encoding="utf-8"),
                    label: Path(g.props_file).read_text(encoding="utf-8"),
                }
                if g.feedback:
                    det[label + "_feedback"] = Path(g.feedback["props_file"]).read_text(encoding="utf-8")
                km = run_kill_matrix(d, det, split=HELDOUT, label=f"score_{label}", full_attribution=False)
                sm = km["summary"][HELDOUT]
                for k in [*det, "combined"]:
                    print(f"  held-out {k:22} {fmt_rate(sm[k]['killed'], sm[k]['valid'])}")
        return 0
    if a.cmd == "repair":
        from .evidence import new_run_dir
        from .repair import repair_case

        base = load_design(a.design)
        r = repair_case(
            base,
            Path(a.rtl),
            ChatClient(provider, model or None),
            new_run_dir("repair", base.name) / "job",
            attempts=a.attempts,
        )
        print(f"{r.final} (solved at attempt {r.solved_at}); attempts: {[x.outcome for x in r.attempts]}")
        print(f"evidence: {r.run_dir}")
        return 0
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as exc:  # e.g. a provider that needs an explicit model
        print(f"ERROR: {exc}")
        sys.exit(2)
