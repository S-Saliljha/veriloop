"""Simulation judge: run a trusted self-checking testbench against candidate RTL.

A verdict of PASS needs *positive* evidence, all of it:
  1. the candidate passed the safety screen;
  2. it compiled and elaborated with the trusted testbench;
  3. the simulation finished before the timeout;
  4. exactly one ``VL_RESULT`` line appeared, carrying this run's fresh nonce;
  5. at least ``min_checks`` checks ran, with zero testbench errors;
  6. no property monitor reported a failure, and no environment assumption broke.

Anything short of that is FAIL (a real functional failure was observed) or one
of the non-functional statuses below.  Those are never counted as either a pass
or a bug detection.
"""

from __future__ import annotations

import re
import secrets
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .assumptions import AssumptionError, with_assumptions
from .design import Design, ElaborationError, elaborate_ports
from .evidence import new_run_dir, sha256_file, sha256_text, tool_versions, write_json
from .safety import screen_files
from .sva_subset import READ_GRAMMAR, SvaSubsetError, compile_monitor, instance_text, parse_items, used_helpers

PASS, FAIL = "PASS", "FAIL"
COMPILE_ERROR, TIMEOUT = "COMPILE_ERROR", "TIMEOUT"
INCONCLUSIVE, REJECTED_UNSAFE, INTERNAL_ERROR = "INCONCLUSIVE", "REJECTED_UNSAFE", "INTERNAL_ERROR"

_RESULT = re.compile(r"^VL_RESULT nonce=([0-9a-fA-F]+) checks=(\d+) errors=(\d+)\s*$", re.M)
_ERROR = re.compile(r"^VL_ERROR nonce=([0-9a-fA-F]+)", re.M)
_SVA_FAIL = re.compile(r"^\[VL_SVA_FAIL\] (\w+)", re.M)
_ASSUME_FAIL = re.compile(r"^\[VL_ASSUME_FAIL\] (\w+)", re.M)
_COVER = re.compile(r"^\[VL_COVER_HIT\] (\w+)", re.M)
_TRIG = re.compile(r"^\[VL_TRIGGERED\] (\w+)", re.M)


@dataclass
class SimVerdict:
    status: str
    reasons: list[str] = field(default_factory=list)
    run_dir: str = ""
    nonce: str = ""
    seed: int = 0
    checks: int = 0
    tb_errors: int = 0
    sva_failures: dict[str, int] = field(default_factory=dict)
    assume_failures: dict[str, int] = field(default_factory=dict)
    covers_hit: list[str] = field(default_factory=list)
    triggered: list[str] = field(default_factory=list)
    never_triggered: list[str] = field(default_factory=list)
    wall_s: float = 0.0

    @property
    def detected_bug(self) -> bool:
        """True only for an observed functional failure, never for tool trouble."""
        return self.status == FAIL


def _count(regex, text):
    out: dict[str, int] = {}
    for m in regex.finditer(text):
        out[m.group(1)] = out.get(m.group(1), 0) + 1
    return out


def run_sim(
    design: Design,
    *,
    seed: int = 1,
    with_props: bool = True,
    props_text: str | None = None,
    run_dir: Path | None = None,
    label: str = "sim",
) -> SimVerdict:
    t0 = time.perf_counter()
    # Absolute: the simulator runs from inside rd, so a relative run_dir made it look for its own
    # compiled file in the wrong place ("Unable to open input file", every verdict INCONCLUSIVE).
    rd = Path(run_dir or new_run_dir(label, design.name)).resolve()
    rd.mkdir(parents=True, exist_ok=True)
    nonce = secrets.token_hex(8)
    verdict = SimVerdict(status=INTERNAL_ERROR, run_dir=str(rd), nonce=nonce, seed=seed)
    record: dict = {
        "kind": "simulation",
        "design": design.name,
        "nonce": nonce,
        "seed": seed,
        "tools": tool_versions(),
        "inputs": {},
    }

    def finish(status, *reasons):
        verdict.status = status
        verdict.reasons.extend(reasons)
        verdict.wall_s = round(time.perf_counter() - t0, 3)
        record["verdict"] = asdict(verdict)
        write_json(rd / "evidence.json", record)
        return verdict

    for p in [*design.rtl, *design.tb_files]:
        record["inputs"][str(p)] = sha256_file(p)

    # 1. safety screen on the candidate RTL only (the testbench is trusted)
    findings = screen_files(design.rtl)
    if findings:
        record["safety_findings"] = [asdict(f) for f in findings]
        return finish(REJECTED_UNSAFE, *[f"{f.file}:{f.line} {f.rule} {f.text}" for f in findings[:10]])

    # 2. elaborate with pyslang (catches errors with good messages) and build the monitor
    try:
        ports, params = elaborate_ports(design)
    except ElaborationError as exc:
        (rd / "elaborate.log").write_text(str(exc), encoding="utf-8")
        return finish(COMPILE_ERROR, "pyslang elaboration failed: " + str(exc).splitlines()[0])

    props = []
    extra_src = []
    if with_props:
        text = (
            props_text
            if props_text is not None
            else (design.props_file.read_text(encoding="utf-8") if design.props_file else "")
        )
        try:
            text = with_assumptions(
                design, text
            )  # sealed environment assumptions: a testbench that breaks them is INCONCLUSIVE
            helpers, props = parse_items(text, READ_GRAMMAR)
            monitor = compile_monitor(props, ports, params, helpers=used_helpers(props, helpers))
        except (SvaSubsetError, AssumptionError) as exc:
            return finish(INTERNAL_ERROR, f"property file rejected by the subset gate: {exc}")
        (rd / "props.sva").write_text(text, encoding="utf-8")
        (rd / "vl_props.sv").write_text(monitor, encoding="utf-8")
        (rd / "vl_props_inst.svh").write_text(instance_text(ports), encoding="utf-8")
        record["inputs"]["props"] = sha256_text(text)
        record["inputs"]["monitor"] = sha256_text(monitor)
        extra_src = [rd / "vl_props.sv"]

    iverilog = shutil.which("iverilog")
    vvp = shutil.which("vvp")
    if not iverilog or not vvp:
        return finish(INTERNAL_ERROR, "iverilog/vvp not found on PATH")

    exe = rd / "sim.vvp"
    cmd = [iverilog, "-g2012", "-o", str(exe), "-s", design.tb_top, "-I", str(rd)]
    if with_props:
        cmd += ["-DVL_PROPS"]
    cmd += [str(p) for p in [*design.rtl, *design.tb_files, *extra_src]]
    record["compile_cmd"] = cmd
    try:
        c = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return finish(COMPILE_ERROR, "iverilog compile timed out")
    (rd / "compile.log").write_text(c.stdout + c.stderr, encoding="utf-8")
    if c.returncode != 0 or not exe.exists():
        first = (c.stderr or c.stdout).strip().splitlines()[:3]
        return finish(COMPILE_ERROR, *first)

    run_cmd = [vvp, "-n", str(exe), f"+NONCE={nonce}", f"+SEED={seed}"]
    record["run_cmd"] = run_cmd
    try:
        r = subprocess.run(run_cmd, capture_output=True, text=True, timeout=design.timeout_s, cwd=rd)
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or b""
        (rd / "sim.log").write_bytes(out if isinstance(out, bytes) else out.encode())
        return finish(TIMEOUT, f"simulation exceeded {design.timeout_s}s")
    log = r.stdout + r.stderr
    (rd / "sim.log").write_text(log, encoding="utf-8")

    verdict.sva_failures = _count(_SVA_FAIL, log)
    verdict.assume_failures = _count(_ASSUME_FAIL, log)
    verdict.covers_hit = sorted(_count(_COVER, log))
    verdict.triggered = sorted(_count(_TRIG, log))
    verdict.never_triggered = sorted(
        p.name for p in props if p.kind == "assert" and p.implication and p.name not in verdict.triggered
    )

    results = _RESULT.findall(log)
    good = [x for x in results if x[0].lower() == nonce.lower()]
    forged = [x for x in results if x[0].lower() != nonce.lower()]
    tb_errs = [e for e in _ERROR.findall(log) if e.lower() == nonce.lower()]
    if forged:
        return finish(INCONCLUSIVE, f"{len(forged)} VL_RESULT line(s) carried the wrong nonce")
    if len(good) != 1:
        return finish(INCONCLUSIVE, f"expected exactly one VL_RESULT with this run's nonce, found {len(good)}")
    verdict.checks, verdict.tb_errors = int(good[0][1]), int(good[0][2])
    if verdict.tb_errors != len(tb_errs):
        return finish(
            INCONCLUSIVE, f"VL_RESULT reports {verdict.tb_errors} errors but {len(tb_errs)} VL_ERROR lines were printed"
        )
    if verdict.assume_failures:
        return finish(
            INCONCLUSIVE,
            "the testbench violated environment assumptions: " + ", ".join(sorted(verdict.assume_failures)),
        )
    if verdict.tb_errors or verdict.sva_failures:
        reasons = []
        if verdict.tb_errors:
            reasons.append(f"{verdict.tb_errors} testbench check(s) failed")
        if verdict.sva_failures:
            reasons.append(
                "property failures: " + ", ".join(f"{k}x{v}" for k, v in sorted(verdict.sva_failures.items()))
            )
        return finish(FAIL, *reasons)
    if verdict.checks < design.min_checks:
        return finish(INCONCLUSIVE, f"only {verdict.checks} checks ran; at least {design.min_checks} required")
    return finish(PASS, f"{verdict.checks} checks, 0 errors, 0 property failures")
