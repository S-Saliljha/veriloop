"""Formal judge: prove, refute or cover properties with SymbiYosys.

Simulation checks the input sequences a testbench happens to produce.  Formal
checks *every* input sequence:

* ``prove`` mode runs bounded model checking (BMC) for the base case: no
  failure in the first N cycles after reset, for any inputs.  It then runs
  k-induction: if the property held for k consecutive cycles, can it fail on
  the next?  If not, it holds forever.
* ``cover`` mode searches for an input sequence that makes a condition true
  within N cycles.

Statuses per property:

  PROVEN       base case and induction both passed: holds for all time
  FAILED       a counterexample exists (trace.vcd shows the inputs)
  BOUNDED      no failure up to depth N, but induction did not close; weaker
  REACHED      cover condition reachable (trace shows how)
  NOT_REACHED  cover not reachable within N cycles (not a proof it never is)
  ERROR        the tool chain failed; never counted as a pass

Each property gets its own job, so one hard property cannot hide the status
of another.  Every implication also gets a *vacuity* job: a cover on its
antecedent.  If the trigger can never happen, the assertion passes vacuously
and proves nothing.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .design import Design, elaborate_ports, ElaborationError
from .evidence import new_run_dir, sha256_file, sha256_text, tool_versions, write_json
from .assumptions import AssumptionError, with_assumptions
from .safety import screen_files
from .sva_subset import READ_GRAMMAR, Property, compile_monitor, parse_items, used_helpers

PROVEN, FAILED, BOUNDED = "PROVEN", "FAILED", "BOUNDED"
REACHED, NOT_REACHED, ERROR = "REACHED", "NOT_REACHED", "ERROR"


@dataclass
class PropResult:
    name: str
    kind: str  # assert | cover | vacuity
    status: str
    detail: str = ""
    trace: str = ""
    wall_s: float = 0.0


@dataclass
class FormalReport:
    design: str
    run_dir: str
    results: list[PropResult] = field(default_factory=list)
    error: str = ""
    # every check that ran, in every pass (results keep only the final verdict per property):
    # {name, kind, job, engine, limit_s, wall_s, status}
    checks: list[dict] = field(default_factory=list)

    def near_limit(self, factor: float = 2.0) -> list[dict]:
        """Checks that used more than 1/factor of their time limit (or hit it).

        A verdict reached close to the limit could flip on a busier machine, so
        it is reported instead of passing silently.
        """
        return [c for c in self.checks if c["wall_s"] * factor >= c["limit_s"]]

    def by_name(self) -> dict[str, PropResult]:
        return {r.name: r for r in self.results}

    def failed(self) -> list[str]:
        return [r.name for r in self.results if r.kind == "assert" and r.status == FAILED]

    def summary(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in self.results:
            key = f"{r.kind}:{r.status}"
            out[key] = out.get(key, 0) + 1
        return out


def formal_top(design: Design, ports) -> str:
    """Wrapper whose free inputs are the DUT's inputs, with reset held at the start."""
    ins = [p for p in ports.values() if p.direction == "in"]
    outs = [p for p in ports.values() if p.direction != "in"]

    def rng(p):
        return f"[{p.width - 1}:0] " if p.width > 1 else ""

    decls = ",\n".join(f"    input wire {'signed ' if p.signed else ''}{rng(p)}{p.name}" for p in ins)
    wires = "\n".join(f"    wire {'signed ' if p.signed else ''}{rng(p)}{p.name};" for p in outs)
    ov = ", ".join(f".{k}({v})" for k, v in design.params.items())
    dut_conn = ", ".join(f".{p}({p})" for p in ports)
    reset_active = design.reset_active_expr
    return f"""module vl_formal_top (
{decls}
);
{wires}
    {design.top} {"#(" + ov + ") " if ov else ""}dut ({dut_conn});
    vl_props u_vl_props ({dut_conn});
    // Start every trace in reset, so the solver only explores reachable behaviour.
    reg vl_init = 1'b1;
    always @(posedge {design.clock}) vl_init <= 1'b0;
    always @(*) if (vl_init) assume ({reset_active});
endmodule
"""


def _sby_text(mode: str, depth: int, files: list[Path], engine: str) -> str:
    reads = "\n".join(f"read_verilog -formal -sv {f.name}" for f in files)
    names = "\n".join(str(f) for f in files)
    return f"""[options]
mode {mode}
depth {depth}
multiclock off

[engines]
{engine if " " in engine else "smtbmc " + engine}

[script]
{reads}
prep -top vl_formal_top
async2sync

[files]
{names}
"""


_DONE = re.compile(r"DONE \((\w+), rc=(\d+)\)")

# PDR time limits.  Golden (prove-mode) checks decide whether a model's property
# is kept, so a limit that a busy machine can overrun makes the verdict depend on
# CPU load: on 2026-11-14 a PDR proof finished in 120.3 s against a 120 s limit and
# the property was set aside.  A PDR proof is sound however long it takes, so the
# golden limit is generous.  The kill-mode limit is part of the mutant-equivalence
# budget of the sealed manifest and is left unchanged.
GOLDEN_PDR_TIMEOUT = 600
KILL_PDR_TIMEOUT = 600  # 2026-11-17 (reviewer): 120 s cut off long uart_tx checks (bounded fall-back can hide a kill)


def _run_job(job_dir: Path, mode: str, depth: int, files: list[Path], timeout: int, engine: str):
    job_dir.mkdir(parents=True, exist_ok=False)
    sby_file = job_dir / "job.sby"
    sby_file.write_text(_sby_text(mode, depth, files, engine), encoding="utf-8")
    t0 = time.perf_counter()
    try:
        r = subprocess.run(
            [shutil.which("sby") or "sby", "-f", str(sby_file)],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=job_dir,
        )
        log = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "", time.perf_counter() - t0
    (job_dir / "sby.log").write_text(log, encoding="utf-8")
    m = _DONE.findall(log)
    status = m[-1][0] if m else "ERROR"
    if status == "ERROR":
        # Older SymbiYosys can fail while *replaying* an ABC counterexample to write
        # a waveform (it trips on assumptions).  The engine's own verdict is still
        # valid, so use it; there is simply no trace file in that case.
        eng = re.findall(r"returned (PASS|FAIL)\b", log)
        if eng:
            status = eng[-1]
    return status, log, time.perf_counter() - t0


def _find_trace(job_dir: Path) -> str:
    traces = sorted(job_dir.rglob("*.vcd"))
    return str(traces[0]) if traces else ""


def _error_line(log: str) -> str:
    for line in log.splitlines():
        if "ERROR" in line or "error" in line:
            return line.strip()[:300]
    return "no DONE line in sby output"


def run_formal(
    design: Design,
    *,
    props_text: str | None = None,
    depth: int | None = None,
    cover_depth: int | None = None,
    jobs: int = 4,
    timeout: int = 300,
    engine: str = "z3",
    vacuity: bool = True,
    lemmas: bool = True,
    pdr: bool = True,
    pdr_timeout: int | None = None,
    mode: str = "prove",
    first_kill: bool = False,
    run_dir: Path | None = None,
    label: str = "formal",
) -> FormalReport:
    """Run the formal judge.

    mode="prove": the full judge (k-induction, lemma reuse, then PDR for anything
    still bounded; covers and vacuity probes).
    mode="kill": used on mutants.  For each assertion only ask "does it fail?",
    first with PDR (complete: either a failure or a proof), falling back to
    bounded model checking if PDR times out.  No covers, no vacuity.
    """
    if pdr_timeout is None:
        pdr_timeout = KILL_PDR_TIMEOUT if mode == "kill" else GOLDEN_PDR_TIMEOUT
    rd = Path(run_dir or new_run_dir(label, design.name)).resolve()  # absolute: tools run from inside it
    rd.mkdir(parents=True, exist_ok=True)
    report = FormalReport(design=design.name, run_dir=str(rd))
    record = {"kind": "formal", "design": design.name, "tools": tool_versions(), "inputs": {}}
    for p in design.rtl:
        record["inputs"][str(p)] = sha256_file(p)

    def done(err=""):
        report.error = err
        record["report"] = asdict(report)
        write_json(rd / "evidence.json", record)
        return report

    if not shutil.which("sby"):
        return done("sby (SymbiYosys) not found on PATH")
    findings = screen_files(design.rtl)
    if findings:
        return done("REJECTED_UNSAFE: " + "; ".join(f"{f.file}:{f.line} {f.rule} {f.text}" for f in findings[:5]))
    try:
        ports, params = elaborate_ports(design)
    except ElaborationError as exc:
        return done("COMPILE_ERROR: " + str(exc).splitlines()[0])

    text = props_text if props_text is not None else design.props_file.read_text(encoding="utf-8")
    try:
        text = with_assumptions(design, text)  # the design's sealed environment assumptions, if it has any
    except AssumptionError as exc:
        return done("ASSUMPTIONS: " + str(exc))
    record["inputs"]["props"] = sha256_text(text)
    helpers, props = parse_items(text, READ_GRAMMAR)
    assumes = [p for p in props if p.kind == "assume"]
    depth = depth or design.formal_depth
    cover_depth = cover_depth or int(design.extra.get("formal_cover_depth", 0)) or max(depth, 2 * depth)

    top_path = rd / "vl_formal_top.sv"
    top_path.write_text(formal_top(design, ports), encoding="utf-8")

    plan: list[tuple] = []  # (name, kind, props, sby mode, depth, tag, engine)
    if mode == "kill":
        for p in props:
            if p.kind == "assert":
                plan.append((p.name, "assert", [p, *assumes], "prove", 60, "_pdr", "abc pdr"))
        props_for_plan = []
    else:
        props_for_plan = props
    for p in props_for_plan:
        if p.kind == "assert":
            plan.append((p.name, "assert", [p, *assumes], "prove", depth))
            if vacuity and p.implication:
                trig = Property(
                    f"{p.name}__trigger",
                    "cover",
                    p.clock,
                    p.disable,
                    p.antecedent,
                    None,
                    source=f"vacuity probe for {p.name}",
                )
                plan.append((p.name, "vacuity", [trig, *assumes], "cover", cover_depth))
        elif p.kind == "cover":
            plan.append((p.name, "cover", [p, *assumes], "cover", cover_depth))

    def execute(item):
        name, kind, subset, smode, d = item[:5]
        tag = item[5] if len(item) > 5 else ""
        eng = item[6] if len(item) > 6 else engine
        job = rd / f"{kind}_{name}{tag}"
        try:
            monitor = compile_monitor(subset, ports, params, helpers=used_helpers(subset, helpers))
        except Exception as exc:  # noqa: BLE001 - reported, never swallowed
            return PropResult(name, kind, ERROR, f"monitor generation failed: {exc}")
        job.mkdir(parents=True, exist_ok=False)
        mon_path = job / "vl_props.sv"
        mon_path.write_text(monitor, encoding="utf-8")
        files = [*design.rtl, top_path, mon_path]
        to = pdr_timeout if eng == "abc pdr" else timeout
        status, log, wall = _run_job(job / "sby", smode, d, files, to, eng)
        report.checks.append(
            {
                "name": name,
                "kind": kind,
                "job": job.name,
                "engine": eng,
                "limit_s": to,
                "wall_s": round(wall, 2),
                "status": status,
            }
        )
        trace = _find_trace(job / "sby")
        if status == "TIMEOUT":
            return PropResult(name, kind, ERROR, f"timeout after {to}s", wall_s=wall)
        if eng == "abc pdr":
            if status == "PASS":
                return PropResult(
                    name, kind, PROVEN, "proven by PDR/IC3 (inductive invariant found automatically)", wall_s=wall
                )
            if status == "FAIL":
                return PropResult(name, kind, FAILED, "counterexample found by PDR", trace, wall)
            return PropResult(name, kind, ERROR, _error_line(log), wall_s=wall)
        if smode == "bmc":
            if status == "PASS":
                return PropResult(name, kind, BOUNDED, f"no failure within {d} cycles (BMC)", wall_s=wall)
            if status == "FAIL":
                return PropResult(name, kind, FAILED, "counterexample found", trace, wall)
        if smode == "prove":
            if status == "PASS":
                return PropResult(name, kind, PROVEN, f"k-induction closed (depth {d})", wall_s=wall)
            if status == "FAIL":
                return PropResult(name, kind, FAILED, "counterexample found", trace, wall)
            if status == "UNKNOWN":
                return PropResult(
                    name, kind, BOUNDED, f"no failure within {d} cycles; induction did not close", trace, wall
                )
        else:
            if status == "PASS":
                return PropResult(name, kind, REACHED, f"reached within {d} cycles", trace, wall)
            if status == "FAIL":
                return PropResult(name, kind, NOT_REACHED, f"not reachable within {d} cycles", "", wall)
        return PropResult(name, kind, ERROR, _error_line(log), wall_s=wall)

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        if mode == "kill" and first_kill:
            # Only "is this mutant killed?" matters: check properties a batch at a
            # time and stop at the first failure.  Unchecked properties are not
            # reported, so killed_by is then a witness, not the full list.
            report.results = []
            for i in range(0, len(plan), max(1, jobs)):
                batch = list(pool.map(execute, plan[i : i + max(1, jobs)]))
                report.results.extend(batch)
                if any(r.status == FAILED for r in batch):
                    break
        else:
            report.results = list(pool.map(execute, plan))

        if mode == "kill":
            # PDR gave up (timeout/error) on some properties: fall back to BMC.
            redo = [i for i, r in enumerate(report.results) if r.status == ERROR]
            if redo:
                items = [
                    (
                        report.results[i].name,
                        "assert",
                        [next(p for p in props if p.name == report.results[i].name), *assumes],
                        "bmc",
                        depth,
                        "_bmc",
                        engine,
                    )
                    for i in redo
                ]
                for i, res in zip(redo, pool.map(execute, items)):
                    report.results[i] = res
            return done()

        # Pass 2 - lemma reuse.  Induction can fail because it starts from states
        # the design never reaches.  Properties already PROVEN in pass 1 hold in
        # every reachable state, so assuming them removes some unreachable
        # starting states.  This is sound because pass 1 proved each lemma
        # using only the environment assumptions, with no circular dependency.
        if lemmas:
            proven = [
                p
                for p in props
                if p.kind == "assert"
                and any(r.name == p.name and r.kind == "assert" and r.status == PROVEN for r in report.results)
            ]
            retry = [
                p
                for p in props
                if p.kind == "assert"
                and any(r.name == p.name and r.kind == "assert" and r.status == BOUNDED for r in report.results)
            ]
            if proven and retry:
                lemma_props = [
                    Property(
                        f"lemma_{q.name}",
                        "assume",
                        q.clock,
                        q.disable,
                        q.antecedent,
                        q.implication,
                        q.consequent,
                        source=q.source,
                        alternatives=q.alternatives,
                        grammar=q.grammar,
                    )
                    for q in proven
                ]
                plan2 = [(p.name, "assert", [p, *assumes, *lemma_props], "prove", depth, "_lemmas") for p in retry]
                for p, res in zip(retry, pool.map(execute, plan2)):
                    if res.status == PROVEN:
                        idx = next(i for i, r in enumerate(report.results) if r.name == p.name and r.kind == "assert")
                        res.detail = "k-induction closed using proven lemmas: " + ", ".join(q.name for q in proven)
                        report.results[idx] = res

        # Pass 3 - PDR (also called IC3).  Instead of a fixed induction depth it
        # builds an inductive invariant step by step, so it can prove properties
        # whose proof needs facts about internal state that no port-level
        # property states (the FIFO's "count equals write minus read pointer").
        if pdr:
            still = [i for i, r in enumerate(report.results) if r.kind == "assert" and r.status == BOUNDED]
            if still:
                items = [
                    (
                        report.results[i].name,
                        "assert",
                        [next(p for p in props if p.name == report.results[i].name), *assumes],
                        "prove",
                        60,
                        "_pdr",
                        "abc pdr",
                    )
                    for i in still
                ]
                for i, res in zip(still, pool.map(execute, items)):
                    if res.status in (PROVEN, FAILED):
                        report.results[i] = res
    return done()
