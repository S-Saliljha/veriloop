"""Formal equivalence between a reference design and a candidate.

Used twice:
  * to throw out *equivalent mutants* (a "fault" that changes nothing visible
    can never be detected, so counting it as missed would unfairly lower a score);
  * to grade LLM repairs (M4): a repair is *correct* only if it is equivalent
    to the reference, not merely if it passes the visible tests.

Method: put both designs side by side in one wrapper ("miter"), drive them
with the same free inputs, start both in reset, and assert that their outputs
match at every clock edge.  SymbiYosys then searches for an input sequence
that makes the outputs differ.

Environment assumptions: if the design has sealed assumptions (``assumptions.py``), the miter is constrained by them (the monitor
watches the shared inputs), so a mutant or candidate that differs only when the master breaks the protocol is EQUIVALENT.  Mutant
manifest, repair grading, realistic bugs and the distinguishing-trace tool all go through ``check_equivalence``.

Care conditions: a specification sometimes leaves an output undefined
(the FIFO's ``rd_data`` while ``empty``).  ``design.json`` may list
``"equiv": {"care": {"rd_data": "!empty"}}``, and that output is compared only
when its care condition holds (evaluated on the reference's outputs).

Verdicts:
  EQUIVALENT          proven for all time (k-induction closed)
  BOUNDED_EQUIVALENT  no difference within N cycles of reset (induction did not close)
  DIFFERENT           a distinguishing input sequence exists (trace.vcd)
  ERROR               compile or tool failure
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from .assumptions import AssumptionError, load_assumptions
from .design import Design, elaborate_ports
from .formal import _run_job, _find_trace, _error_line
from .sva_subset import compile_monitor, tokenize

EQUIVALENT, BOUNDED_EQUIVALENT, DIFFERENT, ERROR = "EQUIVALENT", "BOUNDED_EQUIVALENT", "DIFFERENT", "ERROR"


@dataclass
class EquivResult:
    status: str
    detail: str = ""
    trace: str = ""
    wall_s: float = 0.0


def _rename_module(text: str, old: str, new: str) -> str:
    out, n = re.subn(rf"\bmodule\s+{re.escape(old)}\b", f"module {new}", text)
    if n != 1:
        raise ValueError(f"expected exactly one 'module {old}' declaration, found {n}")
    return out


def _rewrite_ids(expr: str, ports, prefix: str) -> str:
    out = []
    for t in tokenize(expr):
        out.append(prefix + t.text if t.kind == "id" and t.text in ports else t.text)
    return " ".join(out)


def miter_text(design: Design, ports, cand_module: str, reset_held_inactive: bool = False, env: bool = False) -> str:
    ins = [p for p in ports.values() if p.direction == "in"]
    outs = [p for p in ports.values() if p.direction != "in"]
    care = (design.extra.get("equiv") or {}).get("care", {})

    def rng(p):
        return f"[{p.width - 1}:0] " if p.width > 1 else ""

    decls = ",\n".join(f"    input wire {rng(p)}{p.name}" for p in ins)
    wires = "\n".join(f"    wire {rng(p)}r_{p.name}, c_{p.name};" for p in outs)
    ov = ", ".join(f".{k}({v})" for k, v in design.params.items())
    ovs = f"#({ov}) " if ov else ""
    conn_r = ", ".join(f".{p.name}({p.name})" for p in ins) + ", " + ", ".join(f".{p.name}(r_{p.name})" for p in outs)
    conn_c = ", ".join(f".{p.name}({p.name})" for p in ins) + ", " + ", ".join(f".{p.name}(c_{p.name})" for p in outs)
    # reset_held_inactive: after the initial reset, reset never comes back.  Used to tell a
    # difference that needs reset (unspecified by some specs) from a real one.
    hold = f"    always @(*) if (!vl_init) assume (!({design.reset_active_expr}));\n" if reset_held_inactive else ""
    # Sealed environment assumptions (assumptions.py): the monitor watches the shared inputs (and the reference's outputs), so a
    # difference that needs a master that breaks the protocol is not a difference (the miter's inputs are constrained like the design's).
    envi = ""
    if env:
        conn_e = (
            ", ".join(f".{p.name}({p.name})" for p in ins) + ", " + ", ".join(f".{p.name}(r_{p.name})" for p in outs)
        )
        envi = f"    vl_env_props env_i ({conn_e});\n"
    checks = []
    for p in outs:
        cond = care.get(p.name)
        guard = f"!({_rewrite_ids(cond, ports, 'r_')}) || " if cond else ""
        checks.append(f"            eq_{p.name}: assert ({guard}(r_{p.name} == c_{p.name}));")
    return f"""module vl_formal_top (
{decls}
);
{wires}
    {design.top} {ovs}ref_i ({conn_r});
    {cand_module} {ovs}cand_i ({conn_c});
{envi}    reg vl_init = 1'b1;
    always @(posedge {design.clock}) vl_init <= 1'b0;
    always @(*) if (vl_init) assume ({design.reset_active_expr});
{hold}    always @(posedge {design.clock}) begin
        if (!vl_init) begin
{chr(10).join(checks)}
        end
    end
endmodule
"""


def check_equivalence(
    design: Design,
    candidate_rtl: Path,
    work_dir: Path,
    *,
    depth: int | None = None,
    timeout: int = 300,
    engine: str = "z3",
    ports=None,
    reset_held_inactive: bool = False,
) -> EquivResult:
    """Is ``candidate_rtl`` (same top module name) equivalent to the design's reference RTL?"""
    if not shutil.which("sby"):
        return EquivResult(ERROR, "sby not found")
    depth = depth or int((design.extra.get("equiv") or {}).get("depth", 2 * design.formal_depth))
    work_dir = Path(work_dir).resolve()  # absolute: the tools run from inside it
    work_dir.mkdir(parents=True, exist_ok=False)
    if ports is None:
        ports, _ = elaborate_ports(design)
    cand_name = f"{design.top}__cand"
    try:
        cand_text = _rename_module(Path(candidate_rtl).read_text(encoding="utf-8"), design.top, cand_name)
    except ValueError as exc:
        return EquivResult(ERROR, str(exc))
    cand_path = work_dir / "candidate.sv"
    cand_path.write_text(cand_text, encoding="utf-8")
    top_path = work_dir / "vl_miter.sv"
    env_files = []
    try:
        env_props = load_assumptions(design)
    except AssumptionError as exc:
        return EquivResult(ERROR, "ASSUMPTIONS: " + str(exc))
    if env_props:
        env_path = work_dir / "vl_env_props.sv"
        env_path.write_text(
            compile_monitor(env_props, ports, design.params, module_name="vl_env_props"), encoding="utf-8"
        )
        env_files = [env_path]
    top_path.write_text(
        miter_text(design, ports, cand_name, reset_held_inactive, env=bool(env_props)), encoding="utf-8"
    )
    files = [*design.rtl, cand_path, *env_files, top_path]
    # 1. PDR/IC3: complete in both directions (a proof or a distinguishing trace),
    #    and far faster than unrolling two copies of a memory for many cycles.
    status, log, wall = _run_job(work_dir / "pdr", "prove", 60, files, timeout, "abc pdr")
    if status == "PASS":
        return EquivResult(EQUIVALENT, "proven equivalent for all time (PDR)", wall_s=wall)
    if status == "FAIL":
        return EquivResult(DIFFERENT, "distinguishing input sequence exists (PDR)", _find_trace(work_dir / "pdr"), wall)
    # 2. PDR gave up: bounded check from reset instead.
    status2, log2, wall2 = _run_job(work_dir / "bmc", "bmc", depth, files, timeout, engine)
    wall += wall2
    if status2 == "FAIL":
        return EquivResult(DIFFERENT, "distinguishing input sequence found (BMC)", _find_trace(work_dir / "bmc"), wall)
    if status2 == "PASS":
        return EquivResult(
            BOUNDED_EQUIVALENT, f"no difference within {depth} cycles of reset (PDR inconclusive)", wall_s=wall
        )
    return EquivResult(ERROR, f"PDR: {_error_line(log)}; BMC: {status2} {_error_line(log2)}", wall_s=wall)
