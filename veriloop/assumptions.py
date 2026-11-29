"""Sealed environment assumptions (V3 Phase 2, P1).

Some designs are only specified for LEGAL traffic (an APB slave: ``PENABLE`` only after ``PSEL``, the address held through the
access phase).  A formal tool that may drive any input finds "counterexamples" that no legal master can produce, and a
testbench that drives illegal traffic proves nothing.  An ``assume property`` says which inputs are legal.

Rules (they keep the judge honest):

* **Hand-written, frozen, hashed.**  The assumptions live in ONE file in the design folder, named in ``design.json``::

      "assumptions": {"file": "props/apb_timer.assume", "sha256": "<hex>"}

  The hash is checked every time they are used (a mismatch stops the run).  ``python -m veriloop assumptions-check designs/<d> --seal``
  writes the hash after the reviewer has read the file; any later edit breaks the seal, like the mutant manifest.
* **The model never writes assumptions.**  ``with_assumptions`` refuses a property text that contains an ``assume``; the generation
  pipeline drops model-written assumes before any formal run (``gen_sva._classify``).  The assumptions file holds ``assume`` items only,
  with labels ``env_*`` (so they cannot collide with a model's labels) and no helper registers.
* **Every assumption has a cover.**  ``check_assumptions`` builds, for each assumption, a cover of its whole sequence (antecedent and
  consequent together) and asks the formal tool to reach it on the reference design with ALL assumptions in force.  A NOT_REACHED
  means the assumptions are over-constraining (or contradictory): legal traffic is no longer possible.
* **The testbench obeys the same rules.**  In simulation each assumption is a monitor that prints ``[VL_ASSUME_FAIL]``; ``run_sim``
  then returns INCONCLUSIVE ("the testbench violated environment assumptions"), never PASS.  ``check_assumptions`` runs the reference
  design's testbench and reports it.

Formal, simulation AND equivalence checking add the assumptions: every property run (reference proofs, a model's golden check, the
ablation sets, the mutant kill checks), the equivalence checks that build the mutant manifest and grade repairs (``equiv.py``
puts the monitor on the miter's shared inputs, so a mutant or candidate that differs only when the master breaks the protocol is
EQUIVALENT), and the testbench run.  The mutant manifest records the assumptions' hash and refuses to load under other ones.
The file may also hold hand-written ``reach_*`` covers (a scenario the assumptions must leave possible, e.g. "reset falls right after
a setup edge"); they are run by ``check_assumptions`` only, never merged into property runs.
"""

from __future__ import annotations

import json
from pathlib import Path

from .evidence import sha256_file, write_json
from .sva_subset import READ_GRAMMAR, Property, SvaSubsetError, parse_items


class AssumptionError(RuntimeError):
    """The assumptions file is missing, altered (hash), malformed, or a property text tried to bring its own assumptions."""


LABEL_PREFIX = "env_"
COVER_PREFIX = "reach_"  # hand-written extra covers (a scenario the assumptions must leave possible); sealed with the file, run only by check_assumptions


def _text(design) -> str:
    f = design.assumptions_file
    if f is None:
        return ""
    if not f.exists():
        raise AssumptionError(f"assumptions file {f} does not exist")
    if not design.assumptions_sha256:
        raise AssumptionError(
            f"{f.name} is not sealed: run `python -m veriloop assumptions-check designs/{design.name} --seal` after review"
        )
    got = sha256_file(f)
    if got != design.assumptions_sha256:
        raise AssumptionError(
            f"{f.name} has changed since it was sealed (sha256 {got[:12]}... vs {design.assumptions_sha256[:12]}...)"
        )
    return f.read_text(encoding="utf-8")


def load_assumptions(design) -> list[Property]:
    """The design's sealed assumptions, parsed and validated ([] if it has none)."""
    text = _text(design)
    if not text.strip():
        return []
    try:
        helpers, props = parse_items(text, READ_GRAMMAR)
    except SvaSubsetError as exc:
        raise AssumptionError(f"assumptions file rejected by the subset gate: {exc}") from exc
    if helpers:
        raise AssumptionError("the assumptions file may not define helper registers")
    for p in props:
        if p.kind == "cover":
            if not p.name.startswith(COVER_PREFIX):
                raise AssumptionError(
                    f"{p.name}: hand-written covers in the assumptions file must be labelled {COVER_PREFIX!r}..."
                )
            continue
        if p.kind != "assume":
            raise AssumptionError(
                f"{p.name}: the assumptions file holds `assume property` items (and `reach_*` covers) only (found {p.kind})"
            )
        if not p.name.startswith(LABEL_PREFIX):
            raise AssumptionError(f"{p.name}: assumption labels must start with {LABEL_PREFIX!r}")
        if p.alternatives:
            raise AssumptionError(f"{p.name}: ranged delays are not supported in assumptions")
    return props


def _assumes(design) -> list[Property]:
    return [p for p in load_assumptions(design) if p.kind == "assume"]


def with_assumptions(design, props_text: str) -> str:
    """``props_text`` plus the design's sealed assumptions (unchanged if the design has none).

    Raises ``AssumptionError`` if ``props_text`` itself holds an ``assume`` (only the sealed file may constrain the environment) or
    a label starting with ``env_``."""
    if design.assumptions_file is None:
        return props_text
    own = _assumes(design)
    if not own:
        return props_text
    try:
        _, props = parse_items(props_text, READ_GRAMMAR)
    except SvaSubsetError:
        return props_text  # not parseable: the caller's own parse reports it
    bad = [p.name for p in props if p.kind == "assume"]
    if bad:
        raise AssumptionError(
            f"environment assumptions come only from the sealed assumptions file; found assume in the properties: {bad}"
        )
    clash = [p.name for p in props if p.name.startswith(LABEL_PREFIX)]
    if clash:
        raise AssumptionError(f"labels starting with {LABEL_PREFIX!r} are reserved for the assumptions: {clash}")
    return props_text.rstrip() + "\n\n" + "\n".join(p.source.strip() for p in own) + "\n"


def reach_cover(p: Property) -> str:
    """Text of a cover (label ``reach_<assumption>``: not ``env_``, which is reserved) that holds when the assumption's whole sequence (antecedent and consequent) happens."""
    by: dict[int, list[str]] = {}
    for t in p.terms:
        by.setdefault(t.offset, []).append(f"({t.text})")
    offs = sorted(by)
    seq = " && ".join(by[offs[0]]) if len(by[offs[0]]) > 1 else by[offs[0]][0]
    if offs[0] > 0:
        seq = f"##{offs[0]} " + seq
    for a, b in zip(offs, offs[1:]):
        nxt = " && ".join(by[b]) if len(by[b]) > 1 else by[b][0]
        seq += f" ##{b - a} {nxt}"
    return f"reach_{p.name}: cover property (@(posedge {p.clock}) disable iff ({p.disable_text}) {seq});"


def seal(design_dir: Path) -> str:
    """Write the sha256 of the assumptions file into design.json (after review).  Returns the hash."""
    mp = Path(design_dir) / "design.json"
    m = json.loads(mp.read_text(encoding="utf-8"))
    a = m.get("assumptions")
    if not a or not a.get("file"):
        raise AssumptionError("design.json has no assumptions.file")
    f = Path(design_dir) / a["file"]
    a["sha256"] = sha256_file(f)
    mp.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    return a["sha256"]


def check_assumptions(design, *, out: Path | None = None, depth: int | None = None, simulate: bool = True) -> dict:
    """Checks (offline, no API): hash, subset gate, a reach cover for every assumption on the reference design with all assumptions in
    force (formal), and the reference testbench against the assumptions (simulation).  Returns a report dict; ``ok`` is True only if
    every cover is REACHED and the testbench broke no assumption."""
    from .formal import REACHED, run_formal
    from .judge import PASS, run_sim

    allp = load_assumptions(design)
    props = [p for p in allp if p.kind == "assume"]
    hand = [p for p in allp if p.kind == "cover"]
    rep = {
        "design": design.name,
        "file": str(design.assumptions_file),
        "sha256": sha256_file(design.assumptions_file),
        "assumptions": [{"name": p.name, "source": p.source} for p in props],
        "covers": {},
        "ok": False,
    }
    if not props:
        rep["error"] = "no assumptions"
        return rep
    covers = "\n".join([*(reach_cover(p) for p in props), *(p.source.strip() for p in hand)]) + "\n"
    rep["cover_text"] = covers
    f = run_formal(
        design,
        props_text=covers,
        vacuity=False,
        lemmas=False,
        pdr=False,
        depth=depth,
        run_dir=(out / "formal") if out else None,
    )
    if f.error:
        rep["error"] = f.error
        return rep
    rep["covers"] = {r.name: {"status": r.status, "detail": r.detail} for r in f.results if r.kind == "cover"}
    unreached = sorted(n for n, r in rep["covers"].items() if r["status"] != REACHED)
    rep["unreached"] = unreached
    rep["all_reached"] = len(rep["covers"]) == len(props) + len(hand) and not unreached
    if simulate:
        sv = run_sim(design, with_props=True, run_dir=(out / "sim") if out else None)
        rep["testbench"] = {
            "status": sv.status,
            "assume_failures": dict(sv.assume_failures),
            "reasons": list(sv.reasons),
        }
        rep["testbench_obeys"] = sv.status == PASS and not sv.assume_failures
    rep["ok"] = bool(rep["all_reached"] and (rep.get("testbench_obeys", True)))
    if out:
        write_json(Path(out) / "assumptions_check.json", rep)
    return rep
