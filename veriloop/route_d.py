"""Route D: feedback from the SPEC's worked examples (V3_SPEC D3-D6).  Reported separately from routes A, B and C.

Starting point: the properties the model already wrote and the gate accepted (``gated.props`` of a route-A sample; the
model's answers are reused, only the feedback requests are new).  Before ANY golden check:

1. every assert is run on the spec's example traces (``example_oracle.check_on_examples``);
2. each assert that fails an example goes back to the model (up to ``batch`` per request, standalone requests) with the spec,
   its text, the example and edge where it fails and the example rows from the attempt's start edge to that edge;
3. requirements that have no proposed assertion get one line in the first request (the coverage nudge, D4);
4. corrections and new properties go through the gate (with the usual fix rounds), replace the originals of the same label
   (a property the model leaves out is dropped), and the examples are checked again; at most ``rounds`` rounds;
5. only then the normal golden check (and, if asked, term splitting), exactly as for route A.

LEAK-FREE BY CONSTRUCTION.  Route D never uses the golden result, a counterexample from the reference, a mutant or any RTL.
The only inputs of a request are: the spec, the port table and parameter values, the model's own property text, and rows of
the spec's own example tables.  ``tests/test_route_d.py`` checks a rendered request for miter names, mutant ids and RTL.
Failures that depend on a value the example does not specify are never sent (see ``example_oracle``).

Choices made (V3_SPEC "simplest option"): the base is ``gated.props`` (not the golden-checked set), so properties that
route A deleted for failing the golden check are still given a chance; "requirements with no proposed assertion" means no
assert with that requirement label among the gate-accepted ones; a property that still fails an example after the last
round stays in the set and is removed by the golden check (it cannot be proven: the example is a real trace of the
reference).
"""

from __future__ import annotations

from pathlib import Path

from .design import elaborate_ports
from .evidence import new_run_dir, short_model, write_json
from .example_oracle import Trace, Violation, check_on_examples, example_traces
from .gen_sva import (
    _classify,
    _gate,
    _port_table,
    _safe_split,
    _set_text,
    _write_props,
    extract_block,
    requirement_coverage,
    split_failed,
)
from .sva_subset import used_helpers
from .llm import ProviderError
from .prompts import (
    SUBSET_RULES,
    SUBSET_RULES_V5,
    SVA_CONTEXT,
    SVA_EXAMPLE,
    SVA_EXAMPLE_INTRO_FAIL,
    SVA_EXAMPLE_INTRO_NUDGE_ONLY,
    SVA_EXAMPLE_NUDGE,
    SVA_FIX,
    SVA_SYSTEM,
)

MAX_PER_REQUEST = 5


def example_rows_text(trace: Trace, start: int, fail: int) -> str:
    """The rows of the spec's own example table from the attempt's start edge to the failing edge, as markdown.  The last
    listed row before ``start`` is kept so that held inputs are visible; rows are never changed or invented."""
    ex = trace.example
    listed = [r for r in ex.rows if r is not None]
    before = [r for r in listed if r["edge"] < start]
    chosen = ([before[-1]] if before else []) + [r for r in listed if start <= r["edge"] <= fail]
    cols = ex.columns
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    prev = None
    for r in chosen:
        if prev is not None and r["edge"] != prev + 1:
            lines.append("| ... |")
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
        prev = r["edge"]
    if not any(r["edge"] == fail for r in chosen):
        lines.append(f"(edge {fail} is one of the edges hidden in the rows marked ...)")
    return "\n".join(lines)


def first_shown_edge(trace: Trace, start: int) -> int:
    """Edge of the first row example_rows_text shows (the last listed row before the attempt, else the start)."""
    before = [r["edge"] for r in trace.example.rows if r is not None and r["edge"] < start]
    return before[-1] if before else start


def failing_item_text(trace: Trace, p, text: str, v: Violation) -> str:
    start = max(0, v.edge - p.length)
    return (
        f"Property:\n{text.strip()}\n"
        f"Your property fails on Example {trace.name} at edge {v.edge}, so it contradicts the specification there. "
        f"Correct it (same label) or drop it.\n"
        f"Rows of Example {trace.name}, edges {first_shown_edge(trace, start)} to {v.edge} (the property's window, "
        f"including the edges it looks back at; rows marked ... are not specified):\n"
        f"{example_rows_text(trace, start, v.edge)}"
    )


def nudge_text(uncovered: list[str]) -> str:
    labels = ", ".join(f"a_r{r[1:]}_..." for r in uncovered)
    return SVA_EXAMPLE_NUDGE.format(reqs=", ".join(uncovered), labels=labels)


def _request(context: str, spec: str, items: list[str], uncovered: list[str]) -> str:
    parts = list(items)
    if uncovered:
        parts.append(nudge_text(uncovered))
    intro = SVA_EXAMPLE_INTRO_FAIL if items else SVA_EXAMPLE_INTRO_NUDGE_ONLY
    return SVA_EXAMPLE.format(context=context, spec=spec, intro=intro, items="\n\n".join(parts))


def refine_route_d(
    design,
    client,
    props_file: str | Path,
    *,
    rounds: int = 2,
    batch: int = MAX_PER_REQUEST,
    grammar: str = "v5",
    spec_file: str = "spec_v2.md",
    temperature: float = 0.3,
    max_tokens: int = 6000,
    followup_max_tokens: int | None = None,
    fix_rounds: int = 2,
    run_dir: Path | None = None,
    sample: int = 0,
    render_only: bool = False,
    split_terms: bool = False,
    nudge: bool = True,
) -> dict:
    """Route D for one sample.  ``props_file`` = the sample's ``gated.props`` (gate-accepted, NOT golden-checked).

    With ``render_only`` nothing is sent to a model: the first round's requests are returned as text (for review)."""
    if followup_max_tokens is None:
        followup_max_tokens = 4000 if max_tokens <= 6000 else max_tokens
    batch = max(1, min(batch, MAX_PER_REQUEST))
    rd = Path(run_dir) if run_dir else new_run_dir(f"routed_{short_model(client.label)}_s{sample}", design.name)
    rd.mkdir(parents=True, exist_ok=True)
    ports, params = elaborate_ports(design)
    spec = (design.root / spec_file).read_text(encoding="utf-8")
    rules = SUBSET_RULES_V5 if grammar == "v5" else SUBSET_RULES
    context = SVA_CONTEXT.format(
        rules=rules,
        top=design.top,
        clock=design.clock,
        reset_port=design.reset_port,
        reset_level="low" if design.reset_active_low else "high",
        reset_active=design.reset_active_expr,
        ports=_port_table(ports),
        params=", ".join(f"{k} = {v}" for k, v in params.items()) or "none",
    )
    traces = example_traces(design, spec_file)
    by_trace = {t.name: t for t in traces}
    hl: list = []
    items, bad = _gate(_safe_split(Path(props_file).read_text(encoding="utf-8")), ports, params, grammar, hl)
    proposed_asserts = [p.name for p, _ in items if p.kind == "assert"]
    uncovered0 = requirement_coverage(spec, proposed_asserts, proposed_asserts)[1] if nudge else []
    out = {
        "rounds_max": rounds,
        "batch": batch,
        "grammar": grammar,
        "spec_file": spec_file,
        "start_props": len(items),
        "start_props_rejected_by_gate": [e for _, e in bad],
        "nudged_requirements": list(uncovered0),
        "rounds": [],
        "infra_errors": [],
        "usage": [],
        "props_file": "",
        "examples": [t.name for t in traces],
    }

    def ask(msgs, purpose, budget):
        c = client.complete(msgs, temperature=temperature, max_tokens=budget, purpose=purpose)
        out["usage"].append(dict(c.usage or {}, purpose=purpose, latency_s=round(c.latency_s, 2)))
        return c.text

    rendered = []
    uncovered = list(uncovered0)
    for rnd in range(1, rounds + 1):
        skipped: list[Violation] = []
        unchecked: list[str] = []
        viol = check_on_examples(
            design, _set_text(items, hl), traces, work=rd / f"examples_{rnd}", skipped=skipped, unchecked=unchecked
        )
        failing = [(p, it) for p, it in items if p.kind == "assert" and p.name in viol]
        rec = {
            "round": rnd,
            "failing": [p.name for p, _ in failing],
            "skipped_unspecified": len(skipped),
            "unchecked_icarus": unchecked,
            "first_violation": {n: [vs[0].example, vs[0].edge] for n, vs in viol.items()},
            "requests": [],
            "replaced": [],
            "dropped": [],
            "added": [],
            "gate_rejected": [],
            "infra": 0,
        }
        if not failing and not uncovered:
            out["rounds"].append(rec)
            break
        chunks = [failing[b : b + batch] for b in range(0, len(failing), batch)] or [[]]
        for ci, chunk in enumerate(chunks, 1):
            texts = [failing_item_text(by_trace[viol[p.name][0].example], p, it, viol[p.name][0]) for p, it in chunk]
            used = {h.name for h in used_helpers([p for p, _ in chunk], [h for h, _ in hl])}
            if used:  # the model's own helper registers that these properties read, unchanged
                texts.insert(
                    0,
                    "Your helper registers that these properties read (unchanged, still available):\n"
                    + "\n".join(it.strip() for h, it in hl if h.name in used),
                )
            user = _request(context, spec, texts, uncovered if ci == 1 else [])
            msgs = [{"role": "system", "content": SVA_SYSTEM}, {"role": "user", "content": user}]
            entry = {"request": ci, "sent": [p.name for p, _ in chunk], "nudged": list(uncovered) if ci == 1 else []}
            if render_only:
                rendered.append(
                    {"round": rnd, "request_no": ci, "request": SVA_SYSTEM + "\n\n" + user, "sent": entry["sent"]}
                )
                rec["requests"].append(entry)
                continue
            tag = f"{rnd}_{ci}"
            try:
                reply = ask(msgs, f"sva_example_{tag}", followup_max_tokens)
            except ProviderError as exc:  # infrastructure: the properties stay as they are
                entry["infra"] = f"{exc.code}: {str(exc)[:200]}"
                rec["infra"] += 1
                out["infra_errors"].append({"round": rnd, "request": ci, "error": entry["infra"]})
                rec["requests"].append(entry)
                continue
            (rd / f"example_{tag}_response_0.txt").write_text(reply, encoding="utf-8")
            ok, rejected = _gate(_safe_split(extract_block(reply)), ports, params, grammar, hl)
            for fr in range(1, fix_rounds + 1):
                if not rejected:
                    break
                errs = "\n\n".join(f"Property:\n{it.strip()}\nError: {err}" for it, err in rejected)
                try:
                    fix = ask(
                        [
                            {"role": "system", "content": SVA_SYSTEM},
                            {"role": "user", "content": SVA_FIX.format(context=context, errors=errs)},
                        ],
                        f"sva_example_{tag}_fix{fr}",
                        followup_max_tokens,
                    )
                except ProviderError as exc:
                    entry["infra_fix"] = f"{exc.code}: {str(exc)[:200]}"
                    break
                ok2, rejected = _gate(_safe_split(extract_block(fix)), ports, params, grammar, hl)
                ok += ok2
            entry["gate_rejected"] = [e for _, e in rejected]
            rec["gate_rejected"] += entry["gate_rejected"]
            sent = {p.name for p, _ in chunk}
            current = {p.name for p, _ in items}
            new, seen = [], set()
            for p, it in ok:
                if p.kind != "assert" or p.name in seen:
                    continue
                if p.name in sent or p.name not in current:  # a correction, or a new label (coverage nudge)
                    seen.add(p.name)
                    new.append((p, it))
            returned = {p.name for p, _ in new}
            rec["replaced"] += sorted(returned & sent)
            rec["added"] += sorted(returned - sent)
            rec["dropped"] += sorted(sent - returned)  # left out by the model, or rejected by the gate: dropped
            items = [(p, it) for p, it in items if p.name not in sent] + new
            rec["requests"].append(entry)
        if render_only:
            out["rounds"].append(rec)
            out["rendered"] = rendered
            return out
        uncovered = []  # the nudge is sent once, in the first request of round 1
        out["rounds"].append(rec)
    if render_only:
        out["rendered"] = rendered
        return out
    skipped = []
    viol = check_on_examples(design, _set_text(items, hl), traces, work=rd / "examples_final", skipped=skipped)
    out["examples_failing_end"] = sorted(viol)
    names = [p.name for p, _ in items if p.kind == "assert"]
    out["end_props"] = len(items)
    v = _classify(design, items, rd / "golden_formal", helpers=hl)
    if "error" in v:
        out["error"] = v["error"]
        write_json(rd / "route_d.json", out)
        return out
    keep = v["keep"]
    kept_asserts = [p.name for p, _ in keep if p.kind == "assert"]
    out.update(
        golden_failed=[p.name for p, _ in v["failed"]],
        vacuous=[p.name for p, _ in v["vacuous"]],
        bounded_only=[p.name for p, _ in v["bounded"]],
        tool_errors=[p.name for p, _ in v["errors"]],
        kept_asserts=kept_asserts,
        near_limit_checks=[dict(c, where="route D") for c in v["near_limit"]],
    )
    out["requirements"], out["uncovered_requirements"], _ = requirement_coverage(spec, names, kept_asserts)
    path = rd / "final_examples.props"
    _write_props(path, keep, f"route D (spec-example feedback, {rounds} round(s) max)", hl)
    out["props_file"] = str(path)
    if split_terms and v["failed"]:
        sp = split_failed(design, v["failed"], rd / "golden_split", helpers=hl)
        out["split"] = {k: x for k, x in sp.items() if k != "kept"}
        out["split"]["kept_names"] = [q.name for q, _ in sp["kept"]]
        if sp["kept"]:
            sfile = rd / "final_examples_split.props"
            _write_props(sfile, list(keep) + sp["kept"], "route D + term splitting", hl)
            out["split"]["props_file"] = str(sfile)
    write_json(rd / "route_d.json", out)
    return out


def render_samples(src: Path, designs: list[str] | None = None) -> Path:
    """REVIEW GATE D helper (no API): for every OK route-A sample of a finished folder, run the example oracle on its
    gate-accepted properties and render the route-D requests that WOULD be sent.  Writes a new ``results/<time>_routed``
    folder: ``requests/<design>__<sample>__r<k>.txt`` and ``report.md`` (counts per sample)."""
    import json

    from .campaign import ROOT, _results_dir
    from .design import load_design
    from .evidence import safe_name

    src = Path(src)
    sr = json.loads((src / "results.json").read_text(encoding="utf-8"))
    out = _results_dir("routed")
    (out / "requests").mkdir()
    rows = []
    for dn, sec in sr["sva"].items():
        if designs and dn not in designs:
            continue
        d = load_design(ROOT / "designs" / dn)
        for e in sec["samples"]:
            g = e["gen"]
            if e.get("route", "plain") != "plain" or g["status"] != "OK":
                continue
            tag = f"{safe_name(e['model'])}_s{e['sample']}"

            class _C:
                label = e["model"]

            r = refine_route_d(
                d,
                _C(),
                Path(g["run_dir"]) / "gated.props",
                grammar=g.get("grammar", "v5"),
                spec_file=g.get("spec_file", "spec_v2.md"),
                run_dir=out / "runs" / dn / tag,
                render_only=True,
            )
            for q in r.get("rendered", []):
                (out / "requests" / f"{dn}__{tag}__r{q['request_no']}.txt").write_text(q["request"], encoding="utf-8")
            rec = r["rounds"][0] if r["rounds"] else {}
            rows.append(
                (
                    dn,
                    e["model"],
                    e["sample"],
                    r["start_props"],
                    len(rec.get("failing", [])),
                    len(r["nudged_requirements"]),
                    len(r.get("rendered", [])),
                    rec.get("skipped_unspecified", 0),
                )
            )
    L = [
        f"# Route D: requests that would be sent (no API), source `{src.name}`",
        "",
        "| Design | Model | Sample | Gate-accepted props | Fail an example | Requirements nudged | Requests | Unspecified-value failures skipped |",
        "|---|---|---|---|---|---|---|---|",
    ]
    L += [f"| {a} | {b} | s{c} | {d_} | {e_} | {f} | {g_} | {h} |" for a, b, c, d_, e_, f, g_, h in rows]
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def oracle_audit(sources: list[Path]) -> Path:
    """Soundness and recall of the example oracle on recorded samples (no API).  For every OK route-A sample: the
    gate-accepted properties are split by the golden result recorded in the sample (kept = proven on the reference,
    failed, other) and run on the examples.  SOUND means no property that was PROVEN on the reference fails an example (an
    example is a real trace of the reference, so a proven property cannot fail it).  Recall = share of golden-failed asserts
    that an example catches."""
    import json

    from .campaign import ROOT, _results_dir
    from .design import load_design

    out = _results_dir("oracle_audit")
    rows, wrong = [], []
    for src in map(Path, sources):
        sr = json.loads((src / "results.json").read_text(encoding="utf-8"))
        for dn, sec in sr["sva"].items():
            d = load_design(ROOT / "designs" / dn)
            ports, params = elaborate_ports(d)
            traces = example_traces(d, "spec_v2.md")
            for e in sec["samples"]:
                g = e["gen"]
                if e.get("route", "plain") != "plain" or g["status"] != "OK" or not g.get("props_file"):
                    continue
                hl: list = []
                items, _ = _gate(
                    _safe_split((Path(g["run_dir"]) / "gated.props").read_text(encoding="utf-8")),
                    ports,
                    params,
                    g.get("grammar", "v5"),
                    hl,
                )
                viol = check_on_examples(
                    d, _set_text(items, hl), traces, work=out / "runs" / dn / f"{src.name}_{e['sample']}"
                )
                kept = set(g.get("kept_asserts", []))
                failed = set(g.get("golden_failed", []))
                bad = sorted(kept & set(viol))
                wrong += [(src.name, dn, e["model"], e["sample"], n) for n in bad]
                rows.append(
                    (
                        src.name,
                        dn,
                        e["model"],
                        e["sample"],
                        len(kept),
                        len(bad),
                        len(failed),
                        len(failed & set(viol)),
                        len(set(viol) - kept - failed),
                    )
                )
    L = [
        "# Example oracle audit (no API)",
        "",
        "Sources: " + ", ".join(f"`{Path(s).name}`" for s in sources),
        "",
        "SOUND = column 'proven props that fail an example' is 0 everywhere. Recall = golden-failed props that an example catches.",
        "",
        "| Source | Design | Model | Sample | Proven props | Proven props that fail an example | Golden-failed | ... caught by an example | Other (vacuous/bounded) failing an example |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    L += [f"| {a} | {b} | {c} | s{d_} | {e_} | {f} | {g_} | {h} | {i} |" for a, b, c, d_, e_, f, g_, h, i in rows]
    L += [
        "",
        f"Total proven properties checked: {sum(r[4] for r in rows)}; proven properties failing an example: {sum(r[5] for r in rows)}.",
        f"Golden-failed: {sum(r[6] for r in rows)}; caught by an example: {sum(r[7] for r in rows)}.",
    ]
    if wrong:
        L += ["", "UNSOUND CASES: " + "; ".join(map(str, wrong))]
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_json(out / "results.json", {"rows": rows, "unsound": wrong})
    return out
