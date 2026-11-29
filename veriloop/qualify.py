"""Mutation qualification: how good is a verification environment at catching bugs?

Protocol (each step exists because the old projects got it wrong once):

1. **Golden gate.** The reference design must pass simulation and every
   reference property must be PROVEN before any mutant runs.  Otherwise a
   "kill" might just be a broken environment.
2. **Generate** single-fault mutants from the syntax tree (``mutate.py``).
3. **Filter.** Mutants that do not elaborate are *stillborn*.  Mutants
   formally equivalent to the reference cannot be detected by any test, so
   they are excluded rather than counted as misses.  Mutants that are only
   *bounded*-equivalent are excluded too, and counted, so the report shows it.
4. **Split and seal.** Each surviving mutant goes to ``dev`` or ``heldout`` by
   a hash of its content (no human choice).  The manifest records every
   mutant's SHA-256 and a seal hash over the held-out set.  Prompts and
   properties may be tuned while looking at ``dev`` results only; ``heldout`` is
   scored once, at the end.  If the RTL or a mutant changes, loading the
   manifest fails instead of silently producing a different set.
5. **Kill matrix.** Each detector is run on each mutant, separately:
   ``tb`` (the testbench in simulation) and one entry per property set (formal,
   independent of stimulus).  Only an observed failure is a kill.  Compile
   errors, timeouts and tool errors are *invalid* and leave the denominator.
6. **Report** kill rates with 95% Wilson confidence intervals, per detector
   and combined, per split.
"""

from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from .design import Design, ElaborationError, elaborate_ports
from .equiv import BOUNDED_EQUIVALENT, DIFFERENT, EQUIVALENT, check_equivalence
from .evidence import new_run_dir, safe_name, sha256_file, sha256_text, write_json
from .formal import ERROR as F_ERROR
from .formal import FAILED, PROVEN, run_formal
from .judge import FAIL, PASS, run_sim
from .mutate import Mutant, find_mutants
from .stats import fmt_rate, wilson

DEV, HELDOUT = "dev", "heldout"


class ManifestError(RuntimeError):
    pass


def manifest_path(design: Design) -> Path:
    return design.root / "mutation" / "manifest.json"


def golden_gate(design: Design, run_dir: Path) -> dict:
    sim = run_sim(design, seed=1, run_dir=run_dir / "golden_sim")
    formal = run_formal(design, run_dir=run_dir / "golden_formal")
    asserts = [r for r in formal.results if r.kind == "assert"]
    ok = (
        sim.status == PASS
        and not formal.error
        and asserts
        and all(r.status == PROVEN for r in asserts)
        and all(r.status == "REACHED" for r in formal.results if r.kind in ("cover", "vacuity"))
    )
    return {
        "passed": bool(ok),
        "sim": sim.status,
        "sim_reasons": sim.reasons,
        "formal": {f"{r.kind}:{r.name}": r.status for r in formal.results},
        "formal_error": formal.error,
    }


def synth_check(design: Design, rtl: Path) -> str:
    """Return '' if Yosys can turn the RTL into logic, else its first error line."""
    import shutil
    import subprocess

    ov = " ".join(f"-set {k} {v}" for k, v in design.params.items())
    chparam = f"chparam {ov} {design.top}; " if ov else ""
    script = f"read_verilog -formal -sv {rtl}; {chparam}prep -top {design.top}"
    r = subprocess.run(
        [shutil.which("yosys") or "yosys", "-q", "-p", script], capture_output=True, text=True, timeout=120
    )
    if r.returncode == 0:
        return ""
    for line in (r.stdout + r.stderr).splitlines():
        if "ERROR" in line:
            return line.strip()[:200]
    return "yosys failed"


def _split_of(sha: str, salt: str) -> str:
    h = hashlib.sha256((salt + sha).encode()).hexdigest()
    return HELDOUT if int(h[:8], 16) % 2 == 0 else DEV


def build_manifest(
    design: Design, *, salt: str = "veriloop-v1", jobs: int = 2, timeout: int = 120, overwrite: bool = False
) -> dict:
    """Generate, filter, split and seal the mutant set for a design."""
    out = manifest_path(design)
    if out.exists() and not overwrite:
        raise ManifestError(f"{out} already exists; a sealed manifest is never regenerated silently")
    if len(design.rtl) != 1:
        raise ManifestError("mutation currently supports single-file designs")
    rd = new_run_dir("mutgen", design.name)
    gate = golden_gate(design, rd)
    write_json(rd / "golden_gate.json", gate)
    if not gate["passed"]:
        raise ManifestError(f"golden gate failed: {json.dumps(gate, indent=1)[:1500]}")
    rtl = design.rtl[0]
    src = rtl.read_bytes()
    ports, _ = elaborate_ports(design)
    mutants = find_mutants(rtl)

    def classify(m: Mutant) -> dict:
        mdir = rd / "mutants" / m.id
        mdir.mkdir(parents=True)
        mpath = mdir / rtl.name
        mpath.write_bytes(m.apply(src))
        entry = asdict(m)
        try:
            elaborate_ports(design.with_rtl([mpath]))
        except ElaborationError as exc:
            entry.update(status="STILLBORN", detail=str(exc).splitlines()[0][:200])
            return entry
        err = synth_check(design, mpath)
        if err:
            entry.update(status="STILLBORN", detail="does not synthesize: " + err)
            return entry
        eq = check_equivalence(design, mpath, mdir / "equiv", timeout=timeout, ports=ports)
        status = {EQUIVALENT: "EQUIVALENT", BOUNDED_EQUIVALENT: "LIKELY_EQUIVALENT", DIFFERENT: "VALID"}.get(
            eq.status, "EQUIV_ERROR"
        )
        entry.update(status=status, detail=eq.detail, equiv_s=round(eq.wall_s, 2))
        if status == "VALID":
            entry["split"] = _split_of(m.sha256, salt)
        return entry

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        entries = list(pool.map(classify, mutants))
    held = sorted(e["sha256"] for e in entries if e.get("split") == HELDOUT)
    manifest = {
        "design": design.name,
        "reference_rtl": rtl.name,
        "reference_sha256": sha256_file(rtl),
        "assumptions_sha256": design.assumptions_sha256,  # the environment the "valid" verdicts were decided under ("" = none)
        "salt": salt,
        "generated_in": str(rd),
        "counts": {
            s: sum(1 for e in entries if e["status"] == s)
            for s in ("VALID", "EQUIVALENT", "LIKELY_EQUIVALENT", "STILLBORN", "EQUIV_ERROR")
        },
        "split_counts": {DEV: sum(1 for e in entries if e.get("split") == DEV), HELDOUT: len(held)},
        "heldout_seal": hashlib.sha256("".join(held).encode()).hexdigest(),
        "mutants": entries,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, manifest)
    return manifest


def load_manifest(design: Design) -> dict:
    """Load and verify a sealed manifest against the current reference RTL."""
    p = manifest_path(design)
    if not p.exists():
        raise ManifestError(f"no manifest at {p}; run `python -m veriloop mutants {design.root} --build`")
    m = json.loads(p.read_text(encoding="utf-8"))
    rtl = next(r for r in design.rtl if r.name == m["reference_rtl"])
    if sha256_file(rtl) != m["reference_sha256"]:
        raise ManifestError("reference RTL changed since the manifest was sealed; mutants no longer apply")
    if m.get("assumptions_sha256", "") != design.assumptions_sha256:
        raise ManifestError(
            "the environment assumptions differ from those the manifest was built under; rebuild the manifest"
        )
    src = rtl.read_bytes()
    held = []
    for e in m["mutants"]:
        mut = Mutant(
            **{
                k: e[k]
                for k in ("id", "family", "line", "original", "replacement", "start", "end", "sha256", "description")
            }
        )
        if hashlib.sha256(mut.apply(src)).hexdigest() != e["sha256"]:
            raise ManifestError(f"mutant {e['id']} no longer reproduces its recorded hash")
        if e.get("split") == HELDOUT:
            held.append(e["sha256"])
    if hashlib.sha256("".join(sorted(held)).encode()).hexdigest() != m["heldout_seal"]:
        raise ManifestError("held-out seal does not match: the held-out set was altered")
    return m


def run_kill_matrix(
    design: Design,
    detectors: dict[str, str | None],
    *,
    split: str = "all",
    jobs: int = 2,
    label: str = "killmatrix",
    run_dir: Path | None = None,
    sim_seed: int = 1,
    full_attribution: bool = True,
) -> dict:
    """Run each detector on each valid mutant of the chosen split.

    ``detectors`` maps a detector name to ``None`` (the design's testbench, in
    simulation, without properties) or to a properties text (formal kill mode).
    """
    manifest = load_manifest(design)
    rd = run_dir or new_run_dir(label, design.name)
    rtl = next(r for r in design.rtl if r.name == manifest["reference_rtl"])
    src = rtl.read_bytes()
    chosen = [e for e in manifest["mutants"] if e["status"] == "VALID" and (split == "all" or e["split"] == split)]

    def one(e: dict) -> dict:
        mdir = rd / "mutants" / e["id"]
        mdir.mkdir(parents=True)
        mut = Mutant(
            **{
                k: e[k]
                for k in ("id", "family", "line", "original", "replacement", "start", "end", "sha256", "description")
            }
        )
        mpath = mdir / rtl.name
        mpath.write_bytes(mut.apply(src))
        dm = design.with_rtl([mpath])
        row = {
            "id": e["id"],
            "family": e["family"],
            "split": e["split"],
            "description": e["description"],
            "line": e["line"],
            "detectors": {},
        }
        for name, props_text in detectors.items():
            if props_text is None:
                v = run_sim(dm, seed=sim_seed, with_props=False, run_dir=mdir / f"sim_{safe_name(name)}")
                outcome = "KILLED" if v.status == FAIL else ("SURVIVED" if v.status == PASS else "INVALID")
                row["detectors"][name] = {"outcome": outcome, "status": v.status, "reasons": v.reasons[:3]}
            else:
                r = run_formal(
                    dm,
                    props_text=props_text,
                    mode="kill",
                    jobs=2,
                    first_kill=not full_attribution,
                    run_dir=mdir / f"formal_{safe_name(name)}",
                )
                if r.error:
                    row["detectors"][name] = {"outcome": "INVALID", "status": "ERROR", "reasons": [r.error[:200]]}
                    continue
                failed = sorted(x.name for x in r.results if x.status == FAILED)
                errors = [x.name for x in r.results if x.status == F_ERROR]
                if failed:
                    outcome = "KILLED"
                elif errors:
                    outcome = "INVALID"  # an unanswered property might have caught it
                else:
                    outcome = "SURVIVED"
                # Timing: kill mode falls back from PDR to bounded checking when PDR hits its limit,
                # so a busy machine could turn a kill into a miss.  Record it, per check.
                pdr_cut = sorted({c["name"] for c in r.checks if c["engine"] == "abc pdr" and c["status"] == "TIMEOUT"})
                row["detectors"][name] = {
                    "outcome": outcome,
                    "killed_by": failed,
                    "errors": errors,
                    "timing": {
                        "checks": len(r.checks),
                        "max_wall_s": max((c["wall_s"] for c in r.checks), default=0.0),
                        "near_limit": sorted({c["name"] for c in r.near_limit()}),
                        "pdr_fell_back": pdr_cut,
                    },
                }
        return row

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(one, chosen))

    summary = summarise(rows, list(detectors))
    result = {
        "design": design.name,
        "split": split,
        "heldout_seal": manifest["heldout_seal"],
        "manifest_counts": manifest["counts"],
        "detectors": list(detectors),
        "detector_inputs": {k: (sha256_text(v) if v else "testbench") for k, v in detectors.items()},
        "summary": summary,
        "timing": timing_summary(rows, list(detectors)),
        "rows": rows,
        "run_dir": str(rd),
    }
    write_json(rd / "kill_matrix.json", result)
    (rd / "kill_matrix.md").write_text(render_markdown(result), encoding="utf-8")
    return result


def timing_summary(rows: list[dict], detectors: list[str]) -> dict:
    """Per formal detector: checks near their time limit, PDR fall-backs, and the mutants
    that SURVIVED after a fall-back (a kill a quieter machine might have found)."""
    out = {}
    for d in detectors:
        ts = [(r["id"], r["detectors"][d]) for r in rows if "timing" in r["detectors"][d]]
        if not ts:
            continue
        out[d] = {
            "near_limit_checks": sum(len(x["timing"]["near_limit"]) for _, x in ts),
            "pdr_fell_back": sum(len(x["timing"]["pdr_fell_back"]) for _, x in ts),
            "survived_after_fallback": [
                m for m, x in ts if x["timing"]["pdr_fell_back"] and x["outcome"] == "SURVIVED"
            ],
            "max_wall_s": max(x["timing"]["max_wall_s"] for _, x in ts),
        }
    return out


def summarise(rows: list[dict], detectors: list[str]) -> dict:
    out = {}
    for split in (DEV, HELDOUT, "all"):
        rs = [r for r in rows if split == "all" or r["split"] == split]
        if not rs:
            continue
        s = {}
        for d in detectors:
            valid = [r for r in rs if r["detectors"][d]["outcome"] != "INVALID"]
            k = sum(1 for r in valid if r["detectors"][d]["outcome"] == "KILLED")
            lo, hi = wilson(k, len(valid))
            s[d] = {
                "killed": k,
                "valid": len(valid),
                "invalid": len(rs) - len(valid),
                "rate": k / len(valid) if valid else None,
                "ci95": [lo, hi],
            }
        valid_all = [r for r in rs if all(r["detectors"][d]["outcome"] != "INVALID" for d in detectors)]
        k = sum(1 for r in valid_all if any(r["detectors"][d]["outcome"] == "KILLED" for d in detectors))
        lo, hi = wilson(k, len(valid_all))
        s["combined"] = {
            "killed": k,
            "valid": len(valid_all),
            "rate": k / len(valid_all) if valid_all else None,
            "ci95": [lo, hi],
        }
        out[split] = s
    return out


def render_markdown(result: dict) -> str:
    lines = [
        f"# Kill matrix: {result['design']} ({result['split']})",
        "",
        f"Mutant set: {result['manifest_counts']}  ",
        f"Held-out seal: `{result['heldout_seal'][:16]}...`",
        "",
    ]
    for split, s in result["summary"].items():
        lines.append(f"## Split: {split}")
        lines.append("")
        lines.append("| Detector | Kill rate (95% CI) | Invalid runs |")
        lines.append("|---|---|---|")
        for d, v in s.items():
            lines.append(f"| {d} | {fmt_rate(v['killed'], v['valid'])} | {v.get('invalid', '-')} |")
        lines.append("")
    if result.get("timing"):
        lines += [
            "## Timing (formal kill checks)",
            "",
            "Kill mode falls back from PDR to bounded checking when PDR hits its time limit; a mutant "
            "that survives after a fall-back might be a kill on a quieter machine.",
            "",
            "| Detector | Checks within 2x of their limit | PDR fell back to bounded | Survived after fall-back | Slowest check (s) |",
            "|---|---|---|---|---|",
        ]
        for d, t in result["timing"].items():
            lines.append(
                f"| {d} | {t['near_limit_checks']} | {t['pdr_fell_back']} | "
                f"{', '.join(t['survived_after_fallback']) or 'none'} | {t['max_wall_s']:.1f} |"
            )
        lines.append("")
    lines.append("## Per mutant")
    lines.append("")
    lines.append("| Mutant | Split | Change | " + " | ".join(result["detectors"]) + " |")
    lines.append("|---|---|---|" + "---|" * len(result["detectors"]))
    for r in result["rows"]:
        cells = []
        for d in result["detectors"]:
            x = r["detectors"][d]
            cell = x["outcome"]
            if x.get("killed_by"):
                cell += " (" + ", ".join(x["killed_by"][:2]) + (", ..." if len(x["killed_by"]) > 2 else "") + ")"
            cells.append(cell)
        lines.append(f"| {r['id']} | {r['split']} | L{r['line']}: {r['description']} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"
