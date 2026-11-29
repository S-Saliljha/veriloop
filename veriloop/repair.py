"""LLM repair loop, graded by formal equivalence.

For one bug case (a buggy copy of a benchmark design):

  1. LOCALISE: run the visible checks on the buggy design and collect evidence:
     which reference properties fail (formal, independent of stimulus), the
     first testbench errors, and a counterexample waveform for the first failing
     property, as a table of port values per cycle.
  2. PROPOSE: the model gets the spec, the buggy RTL and the evidence, and
     returns the whole corrected module (no snippet anchoring: we diff it ourselves).
  3. GUARD: one module with the same name; identical ports (names, directions,
     widths); passes the safety screen; compiles.
  4. VISIBLE JUDGE: testbench PASS and no reference property FAILED.  If not,
     the failure summary goes back to the model (up to ``attempts`` tries).
     The judge is configurable (``VisibleJudge``): the full judge uses the
     testbench and all reference properties; a weakened one uses a smaller
     property set and may leave the testbench out.  A weaker judge is what makes
     PLAUSIBLE_INCORRECT possible, and measuring how often it happens is the point.
  5. HIDDEN GRADE: the first candidate that passes the visible judge is checked
     for formal equivalence with the reference design.  The model never sees
     this result.

     CORRECT              visible PASS and equivalent for all time
     CORRECT_BOUNDED      visible PASS and no difference within N cycles
     PLAUSIBLE_INCORRECT  visible PASS but NOT equivalent: the dangerous case
     RESET_ONLY_DIFFERENCE  visible PASS, NOT equivalent, but equivalent once reset is
                          assumed to stay inactive after the start: the difference needs
                          reset, which some specs leave open.  Neither correct nor
                          incorrect; listed for a hand check (reviewer, 2026-11-14).
     VISIBLE_FAIL         no candidate passed the visible checks
     GUARD_REJECTED / NO_CODE / PROVIDER_ERROR   (provider errors are infrastructure)
     TRUNCATED            a reply was cut off by the reply budget: infrastructure, our constraint
"""

from __future__ import annotations

import difflib
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .design import Design, ElaborationError, elaborate_ports
from .equiv import BOUNDED_EQUIVALENT, DIFFERENT, EQUIVALENT, check_equivalence
from .evidence import write_json
from .formal import FAILED, run_formal
from .judge import FAIL, INTERNAL_ERROR, PASS, run_sim
from .llm import ProviderError
from .prompts import REPAIR_PROMPT_VERSION, REPAIR_SYSTEM, REPAIR_USER, REPAIR_USER_RETRY
from .safety import screen_text
from .sva_subset import READ_GRAMMAR, parse_items
from .vcd import port_table

_CODE = re.compile(r"```[ \t]*(?:systemverilog|verilog|sv)?[ \t]*\n(.*?)```", re.S | re.I)


def extract_module(text: str) -> str:
    blocks = [b for b in _CODE.findall(text) if re.search(r"\bmodule\b", b)]
    return max(blocks, key=len) if blocks else ""


@dataclass
class VisibleJudge:
    """What the model's candidate must pass before it is graded by equivalence."""

    name: str = "full"
    props_text: str | None = None  # None: the design's reference properties
    testbench: bool = True  # run the design's testbench too


FULL_JUDGE = VisibleJudge()


@dataclass
class Attempt:
    n: int
    outcome: str
    detail: str = ""
    lines_changed: int = 0
    tb_status: str = ""
    props_failed: list[str] = field(default_factory=list)


@dataclass
class RepairResult:
    case: str
    model: str
    final: str = "VISIBLE_FAIL"
    solved_at: int | None = None
    equivalence: str = ""
    attempts: list[Attempt] = field(default_factory=list)
    evidence_props_failed: list[str] = field(default_factory=list)
    tb_alone_would_accept: bool | None = None
    run_dir: str = ""
    repair_prompt_version: str = REPAIR_PROMPT_VERSION
    max_tokens: int = 0
    usage: list = field(default_factory=list)  # per model call: tokens, reasoning tokens, finish_reason
    judge: str = "full"
    equivalence_reset_held: str = ""  # second check, reset held inactive (only if DIFFERENT)


TB_NOT_RUN = "NOT_RUN"


def collect_evidence(
    design: Design, buggy: Path, work: Path, judge: VisibleJudge = FULL_JUDGE
) -> tuple[str, list[str], str, list[str]]:
    """Visible-check evidence for a candidate: (text for the prompt, failed props, tb status, tb errors).

    The testbench status is ``NOT_RUN`` when the judge leaves the testbench out."""
    dm = design.with_rtl([buggy])
    props_text = judge.props_text if judge.props_text is not None else design.props_file.read_text(encoding="utf-8")
    tb_status, tb_errors, parts = TB_NOT_RUN, [], []
    if judge.testbench:
        sim = run_sim(dm, seed=1, with_props=False, run_dir=work / "sim")
        tb_status = sim.status
        log = Path(sim.run_dir) / "sim.log"
        if log.exists():
            tb_errors = [
                l.split(" ", 2)[-1] for l in log.read_text(errors="replace").splitlines() if l.startswith("VL_ERROR")
            ][:3]
        if sim.status != PASS:
            parts.append(f"Testbench result: {sim.status}. " + "; ".join(sim.reasons[:2]))
            if tb_errors:
                parts.append("First testbench errors:\n" + "\n".join("  " + e for e in tb_errors))
        else:
            parts.append("Testbench result: PASS.")
    formal = run_formal(dm, props_text=props_text, mode="kill", jobs=2, run_dir=work / "formal")
    failed = sorted(r.name for r in formal.results if r.status == FAILED)
    if failed:
        _helpers, _props = parse_items(props_text, READ_GRAMMAR)
        props = {p.name: p.source for p in _props}
        helper_lines = {h.name: h.source for h in _helpers}
        parts.append(
            "Specification properties that FAIL formally on this design:\n"
            + "\n".join(f"  {n}: {props.get(n, '')}" for n in failed[:6])
        )
        cex = run_formal(
            dm,
            props_text=chr(10).join([*helper_lines.values(), props[failed[0]]]),
            vacuity=False,
            lemmas=False,
            pdr=False,
            run_dir=work / "cex",
        )
        trace = next((r.trace for r in cex.results if r.status == FAILED and r.trace), "")
        if trace:
            ports, _ = elaborate_ports(design)
            parts.append(
                f"Counterexample for {failed[0]} (port values at each rising clock edge):\n"
                + port_table(trace, signals=list(ports), clock=design.clock)
            )
    elif formal.error:
        parts.append(f"Formal check could not run: {formal.error[:200]}")
    else:
        parts.append("All specification properties hold.")
    return "\n\n".join(parts), failed, tb_status, tb_errors


def _guard(design: Design, code: str, ref_ports, path: Path) -> str:
    if not code.strip():
        return "NO_CODE: no fenced code block containing a module"
    mods = re.findall(r"\bmodule\s+(\w+)", code)
    if mods != [design.top]:
        return f"GUARD: expected exactly one module named {design.top}, found {mods}"
    findings = screen_text(code, path.name)
    if findings:
        return "GUARD: unsafe constructs: " + "; ".join(f"line {f.line} {f.rule} {f.text}" for f in findings[:4])
    path.write_text(code, encoding="utf-8")
    try:
        ports, _ = elaborate_ports(design.with_rtl([path]))
    except ElaborationError as exc:
        return "COMPILE: " + str(exc).splitlines()[0][:300]
    sig = lambda ps: [(p.name, p.direction, p.width) for p in ps.values()]  # noqa: E731
    if sig(ports) != sig(ref_ports):
        return f"GUARD: ports changed from {sig(ref_ports)} to {sig(ports)}"
    return ""


def visible_pass(judge: VisibleJudge, tb_status: str, failed: list[str]) -> bool:
    return (not judge.testbench or tb_status == PASS) and not failed


def _retry_request(spec, params_text, filename, buggy, candidate_code, history, evidence) -> list[dict]:
    """A STANDALONE retry (prompt r2): system + one user message.  Earlier whole-module replies are not
    re-sent, so the size is about the same for every attempt."""
    cand = (
        f"```systemverilog\n{candidate_code}\n```"
        if candidate_code.strip()
        else "(your reply contained no module, so there is nothing to show)"
    )
    return [
        {"role": "system", "content": REPAIR_SYSTEM},
        {
            "role": "user",
            "content": REPAIR_USER_RETRY.format(
                spec=spec,
                params=params_text,
                filename=filename,
                rtl=buggy,
                candidate=cand,
                history=history,
                evidence=evidence,
            ),
        },
    ]


def attempt_history(attempts: list[Attempt]) -> str:
    """One short line per attempt so far, so a standalone retry does not repeat a fix that failed."""
    out = []
    for a in attempts:
        if a.outcome in ("GUARD", "NO_CODE", "COMPILE", "GUARD_REJECTED"):
            out.append(f"- attempt {a.n}: rejected before any check ({a.detail[:160]})")
        else:
            bits = [f"testbench {a.tb_status}"] if a.tb_status and a.tb_status != "NOT_RUN" else []
            if a.props_failed:
                bits.append("properties failed: " + ", ".join(a.props_failed[:6]))
            out.append(f"- attempt {a.n}: did not pass the visible checks ({'; '.join(bits) or 'see evidence'})")
    return "\n".join(out)


def repair_case(
    design: Design,
    buggy_rtl: Path,
    client,
    work: Path,
    *,
    case_id: str = "",
    attempts: int = 3,
    temperature: float = 0.2,
    max_tokens: int = 8000,
    judge: VisibleJudge = FULL_JUDGE,
) -> RepairResult:
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=False)
    res = RepairResult(
        case=case_id or buggy_rtl.stem, model=client.label, run_dir=str(work), judge=judge.name, max_tokens=max_tokens
    )
    ref_ports, params = elaborate_ports(design)
    spec = (design.root / "spec.md").read_text(encoding="utf-8")
    buggy = buggy_rtl.read_text(encoding="utf-8")
    evidence, failed, tb0, _ = collect_evidence(design, buggy_rtl, work / "evidence", judge)
    if judge.testbench and tb0 not in (PASS, FAIL):
        # the judge could not give a verdict on the ORIGINAL design: a harness problem, found before any API call
        raise RuntimeError(
            f"{case_id or buggy_rtl.stem}: the testbench could not run on the original buggy design "
            f"(status {tb0}); see {work / 'evidence'}"
        )
    res.evidence_props_failed = failed
    (work / "evidence.txt").write_text(evidence, encoding="utf-8")
    params_text = ", ".join(f"{k} = {v}" for k, v in params.items())
    messages = [
        {"role": "system", "content": REPAIR_SYSTEM},
        {
            "role": "user",
            "content": REPAIR_USER.format(
                spec=spec, params=params_text, filename=design.rtl[0].name, rtl=buggy, evidence=evidence
            ),
        },
    ]
    for n in range(1, attempts + 1):
        adir = work / f"attempt_{n}"
        adir.mkdir()
        try:
            c = client.complete(messages, temperature=temperature, max_tokens=max_tokens, purpose=f"repair_{n}")
            res.usage.append(
                dict(
                    c.usage or {},
                    purpose=f"repair_{n}",
                    finish_reason=c.finish_reason,
                    max_tokens=max_tokens,
                    latency_s=round(c.latency_s, 2),
                )
            )
        except ProviderError as exc:
            # TRUNCATED: the reply hit our reply budget: infrastructure, never a model failure
            kind = "TRUNCATED" if exc.code == "TRUNCATED" else "PROVIDER_ERROR"
            res.attempts.append(Attempt(n, kind, str(exc)[:300]))
            res.final = kind
            break
        (adir / "response.txt").write_text(c.text, encoding="utf-8")
        code = extract_module(c.text)
        cand = adir / design.rtl[0].name
        g = _guard(design, code, ref_ports, cand)
        changed = sum(
            1
            for l in difflib.unified_diff(buggy.splitlines(), code.splitlines(), lineterm="", n=0)
            if l[:1] in "+-" and not l.startswith(("+++", "---"))
        )
        if g:
            res.attempts.append(Attempt(n, g.split(":")[0], g, changed))
            res.final = "GUARD_REJECTED" if not g.startswith("NO_CODE") else "NO_CODE"
            messages = _retry_request(
                spec, params_text, design.rtl[0].name, buggy, code, attempt_history(res.attempts), g
            )
            continue
        ev, failed_now, tb_status, _ = collect_evidence(design, cand, adir / "check", judge)
        att = Attempt(n, "", "", changed, tb_status, failed_now)
        if visible_pass(judge, tb_status, failed_now):
            eq = check_equivalence(design, cand, adir / "equiv")
            res.equivalence = eq.status
            att.outcome = {
                EQUIVALENT: "CORRECT",
                BOUNDED_EQUIVALENT: "CORRECT_BOUNDED",
                DIFFERENT: "PLAUSIBLE_INCORRECT",
            }.get(eq.status, "EQUIV_ERROR")
            att.detail = eq.detail
            if eq.status == DIFFERENT:
                # does the difference need reset?  (spec gaps around reset, see spec_notes.md)
                eq2 = check_equivalence(design, cand, adir / "equiv_no_reset", reset_held_inactive=True)
                res.equivalence_reset_held = eq2.status
                if eq2.status in (EQUIVALENT, BOUNDED_EQUIVALENT):
                    att.outcome = "RESET_ONLY_DIFFERENCE"
                    att.detail = f"differs only through reset; {eq2.detail}"
            res.attempts.append(att)
            res.final = att.outcome
            res.solved_at = n if att.outcome.startswith("CORRECT") else None
            break
        if tb_status == INTERNAL_ERROR:
            # the simulator wrapper itself failed: our infrastructure, never the model's failure (rule 5)
            att.outcome = "TOOL_ERROR"
            att.detail = ev[:400]
            res.attempts.append(att)
            res.final = "TOOL_ERROR"
            break
        att.outcome = "VISIBLE_FAIL"
        att.detail = ev[:400]
        res.attempts.append(att)
        res.final = "VISIBLE_FAIL"
        if tb_status == PASS and failed_now:
            # Would a testbench-only judge have accepted this wrong candidate?
            res.tb_alone_would_accept = True
        messages = _retry_request(spec, params_text, design.rtl[0].name, buggy, code, attempt_history(res.attempts), ev)
    write_json(work / "repair_result.json", asdict(res))
    return res
