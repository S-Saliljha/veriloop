"""LLM-generated assertions, judged without trusting the LLM.

Pipeline for one sample (one model, one temperature draw):

  1. prompt with spec + ports + parameters (never RTL, testbench or mutants)
  2. extract the `sva` code block; split into properties
  3. GATE: parse and validate each property in the subset; up to ``fix_rounds``
     rounds where only the gate's error messages go back to the model
  4. GOLDEN: formally check the accepted set on the reference design.
     FAILED      -> the property contradicts the reference.  Either the property is
                    wrong or the reference has a bug.  It is removed and listed for
                    human review; it is NOT sent back to the model (the old project's
                    "golden RTL is the oracle" feedback loop is deliberately absent).
     vacuous     -> antecedent unreachable: removed (it would pass on any design).
     ERROR       -> removed and counted as a tool problem.
  5. the surviving set is written out (final.props), ready for scoring.

Route B (``feedback_rounds > 0``), a separate, labelled experiment:
  starting from the SAME first answer, each property that failed or was
  vacuous goes back to the model with a counterexample (port values per clock
  edge on the reference design; never the RTL) and the model may correct it,
  up to N rounds.  Corrected properties pass the same gate and golden checks.
  Result: final_feedback.props, scored separately.  Route A stays the headline
  number because route B lets the reference design's behaviour leak into the
  properties (through the counterexamples).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .design import Design, elaborate_ports
from .evidence import new_run_dir, short_model, write_json
from .formal import BOUNDED, ERROR, FAILED, NOT_REACHED, PROVEN, REACHED, run_formal
from .llm import ProviderError
from .prompts import (
    PROMPT_VERSION,
    PROMPT_VERSIONS,
    SUBSET_RULES,
    SUBSET_RULES_V5,
    SVA_CEX,
    SVA_CONTEXT,
    SVA_FIX,
    SVA_MUTANT,
    SVA_SYSTEM,
    SVA_USER,
)
from .sva_subset import (
    MAX_HELPERS,
    property_text,
    split_consequent,
    PortInfo,
    SvaSubsetError,
    _is_helper_item,
    history_window,
    parse_helper,
    parse_property,
    split_items,
    used_helpers,
    validate,
    validate_helper,
)
from .vcd import port_table

MODES = ("whole", "per_requirement")
SPEC_VERSIONS = {"spec.md": "v1", "spec_v2.md": "v2"}
_BLOCK = re.compile(r"```[ \t]*(?:sva|systemverilog|verilog|sv)?[ \t]*\n(.*?)```", re.S | re.I)


def extract_block(text: str) -> str:
    """Contents of the first fenced code block, or the whole text if there is none."""
    blocks = _BLOCK.findall(text)
    if blocks:
        return max(blocks, key=len)
    return text


@dataclass
class GenResult:
    model: str
    sample: int
    run_dir: str
    grammar: str = "v4"  # subset grammar the gate used (GRAMMAR_VERSION in the v2 reports)
    spec_file: str = "spec.md"
    max_tokens: int = 6000  # reply budget of the generation request(s); labelled in results when not 6000
    mode: str = "whole"  # "whole" = one request for the whole spec; "per_requirement" = one request per R<k>
    spec_version: str = "v1"  # "v1" = spec.md, "v2" = spec_v2.md (examples added), else the file name
    prompt_version: str = PROMPT_VERSION
    status: str = "OK"  # OK | PROVIDER_ERROR | TRUNCATED | NO_PROPERTIES
    error: str = ""
    proposed: int = 0
    gate_rejected_first: int = 0
    gate_fixed: int = 0
    gate_dropped: list[dict] = field(default_factory=list)
    golden_failed: list[str] = field(default_factory=list)
    vacuous: list[str] = field(default_factory=list)
    tool_errors: list[str] = field(default_factory=list)
    kept_asserts: list[str] = field(default_factory=list)
    kept_covers: list[str] = field(default_factory=list)
    bounded_only: list[str] = field(default_factory=list)
    props_file: str = ""
    usage: list[dict] = field(default_factory=list)
    requirements: dict = field(default_factory=dict)  # "R5": {"proposed": n, "kept": n}
    uncovered_requirements: list[str] = field(default_factory=list)
    untraced_asserts: list[str] = field(default_factory=list)
    feedback: dict = field(default_factory=dict)  # route B, see _feedback_route
    near_limit_checks: list[dict] = field(default_factory=list)  # golden checks that used > 1/2 their time limit
    split: dict = field(default_factory=dict)  # term splitting (V3_SPEC S4): split_from, parts tried / kept


_REQ_SPEC = re.compile(r"\*\*R(\d+)\b")
_REQ_LABEL = re.compile(r"^a_r(\d+)(?:_|$)", re.I)


def split_requirements(spec_text: str) -> list[tuple[int, str]]:
    """The ``**R<k> ...**`` bullets of a spec as (k, full bullet text with its sub-bullets).

    A requirement runs from its bullet line to the next requirement bullet or the next heading; blank lines inside
    are kept out, indented continuation and sub-bullet lines are kept.
    """
    out, cur = [], None
    for line in spec_text.splitlines():
        m = re.match(r"^[*-]\s+\*\*R(\d+)(?!\d)", line)
        if m:
            if cur:
                out.append(cur)
            cur = [int(m.group(1)), [line.strip()]]
        elif cur is not None:
            if line.startswith("#") or (line.strip() and not line[0].isspace()):
                out.append(cur)
                cur = None
            elif line.strip():
                cur[1].append(line.strip())
    if cur:
        out.append(cur)
    return [(k, " ".join(parts)) for k, parts in out]


def requirement_coverage(spec_text: str, proposed: list[str], kept: list[str]):
    """Which spec requirements end up with at least one proven, non-vacuous assertion.

    Traceability relies on the label convention the prompt asks for (a_r5_...).
    Assertions without a requirement number are reported as untraced.
    """
    reqs = sorted({f"R{n}" for n in _REQ_SPEC.findall(spec_text)}, key=lambda r: int(r[1:]))
    table = {r: {"proposed": 0, "kept": 0} for r in reqs}
    untraced = []
    for names, key in ((proposed, "proposed"), (kept, "kept")):
        for n in names:
            # a label may name several requirements: a_r7_r8_fwft -> R7 and R8
            hits = (
                [f"R{int(x)}" for x in re.findall(r"(?:^a|_)r(\d+)(?=_|$)", n, re.I) if f"R{int(x)}" in table]
                if _REQ_LABEL.match(n)
                else []
            )
            for r in dict.fromkeys(hits):
                table[r][key] += 1
            if not hits and key == "kept":
                untraced.append(n)
    uncovered = [r for r, v in table.items() if v["kept"] == 0]
    return table, uncovered, untraced


def _port_table(ports) -> str:
    return "\n".join(f"  {p.name:12} {p.direction:5} {p.width} bit{'s' if p.width > 1 else ''}" for p in ports.values())


def _gate(items: list[str], ports, params, grammar: str = "v4", helpers: list | None = None):
    """Parse and validate each item.  Grammar v5 also accepts ``helper`` items: accepted helpers are appended to the
    caller's ``helpers`` list as (Helper, text) pairs (it persists across fix rounds) and properties may read them."""
    ok, bad = [], []
    ext = ports
    if grammar == "v5":
        helpers = helpers if helpers is not None else []
        for it in items:
            if not _is_helper_item(it):
                continue
            try:
                h = parse_helper(it)
                prev = next((x for x, _ in helpers if x.name == h.name), None)
                if prev is not None and prev.source == h.source:
                    continue  # the same helper sent again: not an error
                if len(helpers) >= MAX_HELPERS:
                    raise SvaSubsetError(f"too many helper registers; at most {MAX_HELPERS}")
                validate_helper(h, ports, params, taken=[x.name for x, _ in helpers])
                helpers.append((h, it))
            except SvaSubsetError as exc:
                bad.append((it, str(exc)))
        ext = {**ports, **{h.name: PortInfo(h.name, "aux", h.width) for h, _ in helpers}}
    for it in items:
        if grammar == "v5" and _is_helper_item(it):
            continue
        try:
            p = parse_property(it, grammar=grammar)
            validate(p, ext, params)
            ok.append((p, it))
        except SvaSubsetError as exc:
            bad.append((it, str(exc)))
    return ok, bad


def _safe_split(text: str) -> list[str]:
    try:
        return split_items(text)
    except SvaSubsetError:
        # fall back to splitting on ';' at line ends, so one bad item cannot sink the rest
        return [x.strip() + ";" for x in re.split(r";\s*\n", text) if x.strip().strip(";")]


def generate_sva(
    design: Design,
    client,
    *,
    sample: int = 0,
    temperature: float = 0.3,
    max_tokens: int = 6000,
    followup_max_tokens: int | None = None,
    fix_rounds: int = 2,
    feedback_rounds: int = 0,
    feedback_batch: int = 5,
    run_dir: Path | None = None,
    grammar: str = "v4",
    spec_file: str = "spec.md",
    mode: str = "whole",
    split_terms: bool = False,
) -> GenResult:
    if followup_max_tokens is None:  # fix/feedback replies: 4000, or the same larger budget when the caller raised it
        followup_max_tokens = 4000 if max_tokens <= 6000 else max_tokens
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}; use one of {MODES}")
    if grammar == "v5" and feedback_rounds > 0:
        raise ValueError("route B (counterexample feedback) is not supported with grammar v5")
    rules = SUBSET_RULES_V5 if grammar == "v5" else SUBSET_RULES
    hl: list = []  # accepted helper registers: (Helper, text)
    rd = run_dir or new_run_dir(f"gensva_{short_model(client.label)}_s{sample}", design.name)
    rd.mkdir(parents=True, exist_ok=True)
    res = GenResult(
        model=client.label,
        sample=sample,
        run_dir=str(rd),
        spec_file=spec_file,
        mode=mode,
        max_tokens=max_tokens,
        grammar=grammar,
        prompt_version=PROMPT_VERSIONS[grammar],
        spec_version=SPEC_VERSIONS.get(spec_file, spec_file),
    )
    ports, params = elaborate_ports(design)
    spec = (design.root / spec_file).read_text(encoding="utf-8")
    user = SVA_USER.format(
        rules=rules,
        top=design.top,
        clock=design.clock,
        reset_port=design.reset_port,
        reset_level="low" if design.reset_active_low else "high",
        reset_active=design.reset_active_expr,
        ports=_port_table(ports),
        params=", ".join(f"{k} = {v}" for k, v in params.items()) or "none",
        spec=spec,
    )
    messages = [{"role": "system", "content": SVA_SYSTEM}, {"role": "user", "content": user}]
    (rd / "prompt.txt").write_text(SVA_SYSTEM + "\n\n" + user, encoding="utf-8")
    # Follow-ups are standalone (no conversation history) so that every request
    # stays small: free tiers limit tokens per request, counting the reply budget.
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

    def ask(msgs, purpose, budget=None):
        c = client.complete(msgs, temperature=temperature, max_tokens=budget or max_tokens, purpose=purpose)
        res.usage.append(dict(c.usage or {}, purpose=purpose, latency_s=round(c.latency_s, 2)))
        return c.text

    try:
        if mode == "whole":
            text = ask(messages, "sva_generate")
        else:
            # one request per requirement: same system prompt, same rules/ports/params/FULL spec, plus a paragraph
            # that restricts the answer to one requirement; the answers' sva blocks are then merged and the pipeline
            # continues exactly as in whole mode (gate, fix rounds, golden check, coverage)
            reqs = split_requirements(spec)
            if not reqs:
                raise ValueError(f"no requirements (**R<k> ...** bullets) found in {spec_file}")
            blocks = []
            for k, rtext in reqs:
                focus = (
                    f"{user}\n\nWrite properties ONLY for requirement R{k}: {rtext}\n"
                    f"Every label must start with a_r{k}_ or c_r{k}_. Other requirements are handled separately."
                )
                ans = ask(
                    [{"role": "system", "content": SVA_SYSTEM}, {"role": "user", "content": focus}],
                    f"sva_generate_r{k}",
                )
                (rd / f"response_r{k}.txt").write_text(ans, encoding="utf-8")
                blocks.append(extract_block(ans))
            text = "\n".join(blocks)
    except ProviderError as exc:
        # TRUNCATED: the reply hit OUR token budget.  Infrastructure (rule 5), not a model failure.
        # In per_requirement mode any failed request makes the whole sample incomplete (retryable).
        res.status, res.error = ("TRUNCATED" if exc.code == "TRUNCATED" else "PROVIDER_ERROR"), str(exc)
        write_json(rd / "gen_result.json", asdict(res))
        return res
    (rd / "response_0.txt").write_text(text, encoding="utf-8")

    items = _safe_split(extract_block(text))
    res.proposed = len([x for x in items if not (grammar == "v5" and _is_helper_item(x))])
    accepted, rejected = _gate(items, ports, params, grammar, hl)
    res.gate_rejected_first = len(rejected)
    for rnd in range(1, fix_rounds + 1):
        if not rejected:
            break
        errs = "\n\n".join(f"Property:\n{it.strip()}\nError: {err}" for it, err in rejected)
        fix_msgs = [
            {"role": "system", "content": SVA_SYSTEM},
            {"role": "user", "content": SVA_FIX.format(context=context, errors=errs)},
        ]
        try:
            fix_text = ask(fix_msgs, f"sva_fix_{rnd}", followup_max_tokens)
        except ProviderError as exc:
            res.error = f"fix round {rnd}: {exc}"
            if exc.code == "TRUNCATED":
                # the fix answer was cut off by our budget: the properties it would have fixed would
                # count as the model's failures, so the sample is incomplete, not a result
                res.status = "TRUNCATED"
                write_json(rd / "gen_result.json", asdict(res))
                return res
            break
        (rd / f"response_{rnd}.txt").write_text(fix_text, encoding="utf-8")
        ok2, bad2 = _gate(_safe_split(extract_block(fix_text)), ports, params, grammar, hl)
        res.gate_fixed += len(ok2)
        accepted += ok2
        rejected = bad2
    res.gate_dropped = [{"text": it.strip()[:300], "error": err} for it, err in rejected]

    # de-duplicate labels (keep the first)
    seen, uniq = set(), []
    for p, it in accepted:
        if p.name in seen:
            continue
        seen.add(p.name)
        uniq.append((p, it))
    if not uniq:
        res.status = "NO_PROPERTIES"
        write_json(rd / "gen_result.json", asdict(res))
        return res

    gated_text = "\n\n".join([*(it.strip() for _, it in hl), *(it.strip() for _, it in uniq)]) + "\n"
    (rd / "gated.props").write_text(gated_text, encoding="utf-8")
    verdict = _classify(design, uniq, rd / "golden_formal", helpers=hl)
    if "error" in verdict:
        res.status, res.error = "TOOL_ERROR", verdict["error"]
        write_json(rd / "gen_result.json", asdict(res))
        return res
    keep = verdict["keep"]
    res.near_limit_checks = [dict(c, where="route A") for c in verdict["near_limit"]]
    res.kept_asserts = [p.name for p, _ in keep if p.kind == "assert"]
    res.kept_covers = [p.name for p, _ in keep if p.kind == "cover"]
    res.golden_failed = [p.name for p, _ in verdict["failed"]]
    res.vacuous = [p.name for p, _ in verdict["vacuous"]]
    res.bounded_only = [p.name for p, _ in verdict["bounded"]]
    res.tool_errors = [p.name for p, _ in verdict["errors"]]
    res.gate_dropped += [
        {"text": it.strip()[:300], "error": "assume properties are not accepted from the model"}
        for _, it in verdict["assumes"]
    ]
    proposed_asserts = [p.name for p, _ in uniq if p.kind == "assert"]
    res.requirements, res.uncovered_requirements, res.untraced_asserts = requirement_coverage(
        spec, proposed_asserts, res.kept_asserts
    )
    _write_props(rd / "final.props", keep, f"{client.label} (sample {sample}); kept after gate + golden formal", hl)
    res.props_file = str(rd / "final.props")
    if split_terms and verdict["failed"]:
        sp = split_failed(design, verdict["failed"], rd / "golden_split", helpers=hl)
        res.split = {k: v for k, v in sp.items() if k != "kept"}
        res.split["kept_names"] = [q.name for q, _ in sp["kept"]]
        if sp["kept"]:
            _write_props(
                rd / "final_split.props",
                list(keep) + sp["kept"],
                f"{client.label} (sample {sample}); kept after gate + golden formal + term splitting",
                hl,
            )
            res.split["props_file"] = str(rd / "final_split.props")
    if not res.kept_asserts:
        res.status = "NO_PROPERTIES"

    # ---- Route B: counterexample feedback (same first answer, then up to N repair rounds)
    if feedback_rounds > 0:
        try:
            fb = _feedback_route(
                design,
                client,
                lambda m, p: ask(m, p, followup_max_tokens),
                context,
                verdict,
                ports,
                params,
                rd,
                feedback_rounds,
                spec,
                proposed_asserts,
                sample,
                feedback_batch,
            )
        except Exception as exc:  # noqa: BLE001 - a route-B failure must never discard the finished route A
            entered = [p.name for p, _ in verdict["failed"]] + [
                p.name for p, _ in verdict["vacuous"] if p.kind == "assert"
            ]
            fb = {
                "rounds_max": feedback_rounds,
                "rounds": [],
                "entered": entered,
                "recovered": [],
                "still_failing": [],
                "kept_asserts": list(res.kept_asserts),
                "uncovered_requirements": list(res.uncovered_requirements),
                "props_file": "",
                "error": f"{type(exc).__name__}: {str(exc)[:300]}",
            }
            fb.update(feedback_summary(fb))
        res.feedback = fb
    write_json(rd / "gen_result.json", asdict(res))
    return res


def _write_props(path: Path, items, note: str, helpers=()) -> None:
    """Write the kept properties, preceded by the helper registers they read (and no others)."""
    keep_h = {h.name for h in used_helpers([p for p, _ in items], [h for h, _ in helpers])}
    lines = [it.strip() for h, it in helpers if h.name in keep_h] + [it.strip() for _, it in items]
    path.write_text(f"// Generated by {note}\n\n" + "\n\n".join(lines) + "\n", encoding="utf-8")


def split_failed(design: Design, failed, run_dir: Path, helpers=()) -> dict:
    """Term splitting (V3_SPEC S4): for every assert that FAILED the golden check and splits into >= 2 parts, golden-check
    the parts (same judge, same limits, vacuity probe per part) and keep the PROVEN, non-vacuous ones.

    ``failed`` is a list of (Property, text).  Passed, bounded and vacuous originals are not split (not passed here).
    Returns {"kept": [(Property, text)], "split_from": {original: [kept part names]}, "tried": n, "kept_n": n,
    "unsplittable": [names], "error": str|None}.  No model, no mutant and no held-out result is involved."""
    parts, origin, unsplittable = [], {}, []
    for p, _it in failed:
        ps = split_consequent(p)
        if len(ps) < 2:
            unsplittable.append(p.name)
            continue
        for q in ps:
            parts.append((q, property_text(q)))
            origin[q.name] = p.name
    out = {
        "kept": [],
        "split_from": {p.name: [] for p, _ in failed if p.name not in unsplittable},
        "tried": len(parts),
        "kept_n": 0,
        "unsplittable": unsplittable,
        "error": None,
    }
    if not parts:
        return out
    v = _classify(design, parts, run_dir, helpers=helpers)
    if "error" in v:
        out["error"] = v["error"]
        return out
    out["kept"] = list(v["keep"])
    for q, _ in v["keep"]:
        out["split_from"][origin[q.name]].append(q.name)
    out["kept_n"] = len(v["keep"])
    out["parts_failed"] = [q.name for q, _ in v["failed"]]
    out["parts_vacuous"] = [q.name for q, _ in v["vacuous"]]
    out["parts_bounded"] = [q.name for q, _ in v["bounded"]]
    out["parts_errors"] = [q.name for q, _ in v["errors"]]
    return out


def _classify(design: Design, items, run_dir: Path, helpers=()) -> dict:
    """Formally check items on the reference and sort them (see module docstring, step 4)."""
    # A model's own `assume` never reaches the formal run: it would constrain every other property's check (the environment is
    # fixed by the design's sealed assumptions file, assumptions.py).  Such items are only reported, in out["assumes"].
    model_assumes = [(p, it) for p, it in items if p.kind == "assume"]
    items = [(p, it) for p, it in items if p.kind != "assume"]
    text = "\n\n".join([*(it.strip() for _, it in helpers), *(it.strip() for _, it in items)]) + "\n"
    formal = run_formal(design, props_text=text, run_dir=run_dir)
    if formal.error:
        return {"error": formal.error}
    status = {(r.kind, r.name): r for r in formal.results}
    out = {k: [] for k in ("keep", "failed", "vacuous", "bounded", "errors", "assumes")}
    out["assumes"] += model_assumes
    out["near_limit"] = formal.near_limit()
    for p, it in items:
        if p.kind == "assert":
            st = status.get(("assert", p.name))
            vac = status.get(("vacuity", p.name))
            if st is None or st.status == ERROR or (vac and vac.status == ERROR):
                out["errors"].append((p, it))
            elif st.status == FAILED:
                out["failed"].append((p, it))
            elif vac is not None and vac.status == NOT_REACHED:
                out["vacuous"].append((p, it))
            elif st.status == BOUNDED:
                # Not proven on the reference: it might be false beyond the checked
                # depth.  Scoring it could count bogus kills, so it is set aside.
                out["bounded"].append((p, it))
            else:
                out["keep"].append((p, it))
        elif p.kind == "cover":
            st = status.get(("cover", p.name))
            (out["keep"] if st and st.status == REACHED else out["vacuous"]).append((p, it))
        else:  # assume: environment constraints from the model are not trusted
            out["assumes"].append((p, it))
    return out


def counterexample_text(design: Design, prop_text: str, ports, params, work: Path) -> str:
    """Port values per clock edge for a short trace on which the property fails (reference design)."""
    p = parse_property(prop_text)
    depth = max(design.formal_depth, history_window(p, ports, params) + 4)
    rep = run_formal(design, props_text=prop_text, vacuity=False, lemmas=False, pdr=False, depth=depth, run_dir=work)
    trace = next((r.trace for r in rep.results if r.status == FAILED and r.trace), "")
    if not trace:
        return "(a proof engine showed it can fail, but no short trace was found within the search depth)"
    used = {t.text for term in p.terms for t in term.tokens if t.kind == "id" and t.text in ports}
    used |= {t.text for t in (p.disable or []) if t.kind == "id" and t.text in ports}
    used.add(design.reset_port)
    used.add(design.clock)  # needed to pick rising edges; dropped from the table
    return port_table(trace, signals=sorted(used), max_rows=min(64, depth + 2), clock=design.clock)


def _feedback_route(design, client, ask, context, verdict, ports, params, rd, rounds, spec, proposed, sample, batch=5):
    """Route B: give the model the counterexamples for its failing properties; repeat.

    Each request is standalone (spec + context + at most ``batch`` failing
    properties with their counterexamples), so no request grows with the
    conversation.
    """
    keep = list(verdict["keep"])
    todo = [(p, it, "fails") for p, it in verdict["failed"]] + [
        (p, it, "vacuous") for p, it in verdict["vacuous"] if p.kind == "assert"
    ]
    log, near = [], []
    entered = [p.name for p, _, _ in todo]
    recovered, still = [], list(entered)
    for rnd in range(1, rounds + 1):
        if not todo:
            break
        next_todo = []
        for b in range(0, len(todo), max(1, batch)):
            chunk = todo[b : b + batch]
            parts = []
            for p, it, why in chunk:
                if why == "fails":
                    cex = counterexample_text(design, it, ports, params, rd / f"feedback_{rnd}" / f"cex_{p.name}")
                    parts.append(
                        f"Property:\n{it.strip()}\nIt FAILS on a design that meets the specification. "
                        f"Counterexample (values sampled at each rising clock edge, from reset):\n{cex}"
                    )
                else:
                    parts.append(
                        f"Property:\n{it.strip()}\nIt is VACUOUS: its trigger (the part before |-> "
                        f"or |=>) can never happen, so it checks nothing."
                    )
            msgs = [
                {"role": "system", "content": SVA_SYSTEM},
                {"role": "user", "content": SVA_CEX.format(context=context, spec=spec, items="\n\n".join(parts))},
            ]
            tag = f"{rnd}" if len(todo) <= batch else f"{rnd}_{b // batch + 1}"
            entry = {"round": rnd, "batch": b // batch + 1, "sent": [p.name for p, _, _ in chunk]}
            try:
                reply = ask(msgs, f"sva_feedback_{tag}")
            except ProviderError as exc:
                entry["error"] = str(exc)
                log.append(entry)
                next_todo += chunk  # not attempted: still failing
                continue
            (rd / f"feedback_{tag}_response.txt").write_text(reply, encoding="utf-8")
            ok, bad = _gate(_safe_split(extract_block(reply)), ports, params)
            wanted = {p.name for p, _, _ in chunk}
            ok = [(p, it) for p, it in ok if p.name in wanted and p.kind == "assert"]
            # a reply may repeat a label: keep the first, as route A does (two items with one
            # label would make the property compiler refuse the whole batch)
            seen, uniq = set(), []
            for p, it in ok:
                if p.name not in seen:
                    seen.add(p.name)
                    uniq.append((p, it))
            if len(uniq) < len(ok):
                entry["duplicates_ignored"] = len(ok) - len(uniq)
            ok = uniq
            entry.update(returned=[p.name for p, _ in ok], gate_rejected=[err for _, err in bad])
            if not ok:
                log.append(entry)
                continue  # dropped or unparseable: given up on
            v = _classify(design, ok, rd / f"feedback_{tag}" / "golden_formal")
            if "error" in v:
                entry["error"] = v["error"]
                log.append(entry)
                continue
            keep += v["keep"]
            fixed = [p.name for p, _ in v["keep"]]
            recovered += fixed
            entry["fixed"] = fixed
            # proven only to a bound (rule 6), or the formal tool failed on it (rule 5): not scored,
            # not retried; the reason is kept because the two mean different things
            entry["set_aside"] = [p.name for p, _ in v["bounded"] + v["errors"]]
            entry["set_aside_reason"] = {
                **{p.name: "bounded" for p, _ in v["bounded"]},
                **{p.name: "tool_error" for p, _ in v["errors"]},
            }
            near += [dict(c, where=f"route B {tag}") for c in v["near_limit"]]
            log.append(entry)
            next_todo += [(p, it, "fails") for p, it in v["failed"]] + [(p, it, "vacuous") for p, it in v["vacuous"]]
        todo = next_todo
        still = [p.name for p, _, _ in todo]
    kept_asserts = [p.name for p, _ in keep if p.kind == "assert"]
    req, uncovered, _ = requirement_coverage(spec, proposed, kept_asserts)
    path = rd / "final_feedback.props"
    _write_props(path, keep, f"{client.label} (sample {sample}); + counterexample feedback, {rounds} round(s) max")
    fb = {
        "rounds_max": rounds,
        "rounds": log,
        "entered": entered,
        "near_limit_checks": near,
        "recovered": recovered,
        "still_failing": still,
        "kept_asserts": kept_asserts,
        "uncovered_requirements": uncovered,
        "props_file": str(path),
    }
    fb.update(feedback_summary(fb))
    return fb


FEEDBACK_OUTCOMES = ("recovered", "still_failing", "dropped", "infra", "set_aside")


def feedback_outcomes(fb: dict) -> dict[str, str]:
    """The final outcome of every property sent back to the model in route B.

    Read from the round log, so it also works on checkpoints written before
    this function existed.  The last round a property was sent in decides:

    * ``recovered``: the correction was proven on the reference.
    * ``still_failing``: the model answered and the judge still rejects the
      correction (fails or vacuous) after the last round.  The only outcome
      counted against the model.
    * ``dropped``: the model answered but returned no usable correction for it
      (left out, or rejected by the syntax gate).  Shown on its own.
    * ``infra``: no answer arrived (provider error after retries: 401, 413,
      timeout ...), or route B itself crashed.  Never counted against the model.
    * ``set_aside``: the correction was only proven to a bound, or the formal
      tool failed on it.  Not scored either way (rules 5 and 6).
    """
    still = set(fb.get("still_failing") or [])
    out: dict[str, str] = {}
    for e in fb.get("rounds", []):
        returned = e.get("returned")
        for n in e.get("sent", []):
            if returned is None:  # the provider refused the request
                out[n] = "infra"
            elif n in e.get("fixed", []):
                out[n] = "recovered"
            elif n not in returned:
                out[n] = "dropped"
            elif "error" in e:  # the formal tool failed on the corrections
                out[n] = "set_aside"
            elif "set_aside" in e:  # new logs say so explicitly
                out[n] = "set_aside" if n in e["set_aside"] else "still_failing"
            else:  # old logs: failed ones were re-sent or left in `still`
                out[n] = "still_failing" if n in still else "set_aside"
    for n in fb.get("entered", []):  # route B crashed before sending it
        out.setdefault(n, "infra")
    return out


def feedback_summary(fb: dict) -> dict:
    """Route-B counts that keep model failures apart from infrastructure.

    ``route_b_status`` says whether this sample's route-B score can be pooled:
    ``complete`` (or ``nothing_sent``) can; ``partial_infra``, ``all_infra``
    and ``crashed`` cannot, because some properties never got their answer.
    """
    oc = feedback_outcomes(fb)
    by = {k: [n for n, v in oc.items() if v == k] for k in FEEDBACK_OUTCOMES}
    if fb.get("error"):
        status = "crashed"
    elif not oc:
        status = "nothing_sent"
    elif len(by["infra"]) == len(oc):
        status = "all_infra"
    elif by["infra"]:
        status = "partial_infra"
    else:
        status = "complete"
    # why each set-aside property was set aside: 'bounded' (rule 6) or 'tool_error' (rule 5).
    # Logs written before 2026-11-14 did not say, except when the whole batch hit a tool error.
    reasons = {}
    for e in fb.get("rounds", []):
        for n in e.get("sent", []):
            if oc.get(n) != "set_aside" or e.get("returned") is None or n not in e.get("returned", []):
                continue
            if "set_aside_reason" in e:
                reasons[n] = e["set_aside_reason"].get(n, reasons.get(n, "unknown"))
            elif "error" in e:
                reasons[n] = "tool_error"
            else:
                reasons[n] = "unrecorded (older log)"
    lost = sum(1 for e in fb.get("rounds", []) if e.get("returned") is None)
    return {
        "outcomes": oc,
        "by_outcome": by,
        "route_b_status": status,
        "set_aside_reasons": reasons,
        "requests_lost": lost,
    }


POOLABLE_ROUTE_B = ("complete", "nothing_sent")


# --------------------------------------------------------------------------------------------------------------
# Route C: mutation-guided refinement against DEV mutants (V2_SPEC F4).  Reported separately from routes A and B.
# --------------------------------------------------------------------------------------------------------------
def _set_text(items, helpers) -> str:
    """Properties text (used helpers first) for the formal tools."""
    keep_h = {h.name for h in used_helpers([p for p, _ in items], [h for h, _ in helpers])}
    lines = [it.strip() for h, it in helpers if h.name in keep_h] + [it.strip() for _, it in items]
    return "\n\n".join(lines) + "\n"


def refine_route_c(
    design: Design,
    client,
    props_file: str | Path,
    *,
    rounds: int = 2,
    batch: int = 3,
    grammar: str = "v4",
    spec_file: str = "spec.md",
    temperature: float = 0.3,
    max_tokens: int = 6000,
    followup_max_tokens: int | None = None,
    fix_rounds: int = 2,
    run_dir: Path | None = None,
    sample: int = 0,
    render_only: bool = False,
    jobs: int = 2,
) -> dict:
    """Show the model tables of DEV mutants its properties miss and collect new properties that kill them.

    ``props_file`` is the sample's route-A kept set (proven on the reference).  Each round: the surviving dev mutants
    (sorted by id) go to the model, ``batch`` tables per request (never any RTL, never a held-out mutant); new properties
    pass the gate (with the same fix rounds), label de-duplication and the golden check; kept ones join the set; the dev
    kill matrix is recomputed and the survivors continue.  A request with no answer (provider error, truncated reply) is
    infrastructure for its mutants, never a model failure.  Held-out mutants are never used here: scoring them is the
    caller's job, on the returned ``props_file``.  With ``render_only`` nothing is sent: the first round's requests are
    returned as text (for review).
    """
    from .distinguish import distinguishing_result
    from .qualify import DEV, load_manifest, run_kill_matrix

    if followup_max_tokens is None:
        followup_max_tokens = 4000 if max_tokens <= 6000 else max_tokens
    rd = Path(run_dir) if run_dir else new_run_dir(f"routec_{short_model(client.label)}_s{sample}", design.name)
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
    hl: list = []
    keep, bad = _gate(_safe_split(Path(props_file).read_text(encoding="utf-8")), ports, params, grammar, hl)
    out = {
        "rounds_max": rounds,
        "batch": batch,
        "grammar": grammar,
        "spec_file": spec_file,
        "start_props": len(keep),
        "start_props_rejected_by_gate": [e for _, e in bad],
        "rounds": [],
        "infra_errors": [],
        "dev_killed_start": [],
        "dev_killed_end": [],
        "dev_survivors_end": [],
        "no_table": {},
        "props_file": "",
    }
    manifest = load_manifest(design)
    rtl_name = next(r for r in design.rtl if r.name == manifest["reference_rtl"]).name
    n_matrix = [0]

    def dev_matrix():
        n_matrix[0] += 1
        km = run_kill_matrix(
            design,
            {"set": _set_text(keep, hl)},
            split=DEV,
            jobs=jobs,
            label="routec_dev",
            run_dir=rd / f"devkill_{n_matrix[0]}",
            full_attribution=False,
        )
        killed = sorted(r["id"] for r in km["rows"] if r["detectors"]["set"]["outcome"] == "KILLED")
        surv = sorted(r["id"] for r in km["rows"] if r["detectors"]["set"]["outcome"] == "SURVIVED")
        return killed, surv, Path(km["run_dir"]) / "mutants"

    killed, survivors, mut_dir = dev_matrix()
    out["dev_killed_start"] = killed
    tables: dict[str, str | None] = {}

    def table_for(mid: str) -> str | None:
        if mid not in tables:
            tables[mid], why = distinguishing_result(
                design, mut_dir / mid / rtl_name, rd / "tables" / f"m{n_matrix[0]}_{mid}"
            )
            if tables[mid] is None:
                out["no_table"][mid] = why  # logged; a table is never truncated and never sent half
        return tables[mid]

    def ask(msgs, purpose, budget):
        c = client.complete(msgs, temperature=temperature, max_tokens=budget, purpose=purpose)
        out.setdefault("usage", []).append(dict(c.usage or {}, purpose=purpose, latency_s=round(c.latency_s, 2)))
        return c.text

    rendered = []
    for rnd in range(1, rounds + 1):
        todo = [m for m in survivors if table_for(m) is not None]
        if not todo:
            break
        rec = {
            "round": rnd,
            "survivors_in": list(survivors),
            "batches": [],
            "proposed": 0,
            "gated": 0,
            "proven": 0,
            "golden_failed": 0,
            "vacuous": 0,
            "bounded": 0,
            "tool_errors": 0,
            "infra": 0,
        }
        names = {p.name for p, _ in keep}
        for b in range(0, len(todo), max(1, batch)):
            chunk = todo[b : b + batch]
            blocks = "\n\n".join(f"Table {i}:\n{table_for(m)}" for i, m in enumerate(chunk, 1))
            # the model's own comments stay; the tool's "Generated by <model> ..." header line does not
            kept_text = "\n".join(
                ln for ln in _set_text(keep, hl).splitlines() if not re.match(r"\s*//\s*Generated by ", ln)
            ).strip()
            user = SVA_MUTANT.format(context=context, spec=spec, kept_properties=kept_text, tables=blocks)
            msgs = [{"role": "system", "content": SVA_SYSTEM}, {"role": "user", "content": user}]
            tag = f"{rnd}_{b // batch + 1}"
            entry = {"batch": b // batch + 1, "mutants_shown": list(chunk)}
            if render_only:
                rendered.append(
                    {
                        "round": rnd,
                        "batch": b // batch + 1,
                        "request": SVA_SYSTEM + "\n\n" + user,
                        "mutants_shown": list(chunk),
                    }
                )
                rec["batches"].append(entry)
                continue
            try:
                reply = ask(msgs, f"sva_mutant_{tag}", max_tokens)
            except ProviderError as exc:
                entry["infra"] = f"{exc.code}: {str(exc)[:200]}"
                rec["infra"] += len(chunk)
                out["infra_errors"].append({"round": rnd, "batch": entry["batch"], "error": entry["infra"]})
                rec["batches"].append(entry)
                continue
            (rd / f"mutant_{tag}_response_0.txt").write_text(reply, encoding="utf-8")
            items = _safe_split(extract_block(reply))
            ok, rejected = _gate(items, ports, params, grammar, hl)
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
                        f"sva_mutant_{tag}_fix{fr}",
                        followup_max_tokens,
                    )
                except ProviderError as exc:
                    entry["infra_fix"] = f"{exc.code}: {str(exc)[:200]}"
                    break
                ok2, rejected = _gate(_safe_split(extract_block(fix)), ports, params, grammar, hl)
                ok += ok2
            entry["gate_rejected"] = [e for _, e in rejected]
            ok = [(p, it) for p, it in ok if p.kind == "assert"]
            uniq, seen = [], set(names)
            for p, it in ok:  # new labels only: never replace a current property
                if p.name in seen:
                    continue
                seen.add(p.name)
                uniq.append((p, it))
            entry["proposed"] = len(items)
            entry["gated"] = len(uniq)
            rec["proposed"] += len(items)
            rec["gated"] += len(uniq)
            if uniq:
                v = _classify(design, uniq, rd / f"golden_{tag}", helpers=hl)
                if "error" in v:
                    entry["tool_error"] = v["error"]
                    rec["tool_errors"] += len(uniq)
                else:
                    keep += v["keep"]
                    names |= {p.name for p, _ in v["keep"]}
                    entry["proven"] = [p.name for p, _ in v["keep"]]
                    entry["golden_failed"] = [p.name for p, _ in v["failed"]]
                    rec["proven"] += len(v["keep"])
                    rec["golden_failed"] += len(v["failed"])
                    rec["vacuous"] += len(v["vacuous"])
                    rec["bounded"] += len(v["bounded"])
                    rec["tool_errors"] += len(v["errors"])
            rec["batches"].append(entry)
        if render_only:
            out["rendered"] = rendered
            return out
        killed, survivors, mut_dir = dev_matrix()
        tables = {}  # mutant files of the previous matrix are not reused
        rec["dev_killed_after"] = killed
        rec["dev_survivors_after"] = list(survivors)
        out["rounds"].append(rec)
    if render_only:
        out["rendered"] = rendered
        return out
    out["dev_killed_end"], out["dev_survivors_end"] = killed, survivors
    path = rd / "final_mutant_refine.props"
    _write_props(path, keep, f"route C (mutation-guided refinement, {rounds} round(s) max, dev mutants only)", hl)
    out["props_file"] = str(path)
    out["end_props"] = len(keep)
    write_json(rd / "route_c.json", out)
    return out
