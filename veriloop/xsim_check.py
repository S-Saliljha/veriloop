"""Cross-check the monitor compiler against a real SVA simulator (Vivado XSim).

The compiled monitors were validated against refsem.py, but both were written
from the same reading of the SVA standard.  A shared misunderstanding would
pass that test.  Here an independent implementation is the referee: XSim runs
the ORIGINAL concurrent assertions (native SVA), Icarus runs the compiled
monitors, both with the same testbench, seed and RTL (golden plus mutants).
For each run we compare the set of properties that failed at least once.

Expected, documented difference: the monitor skips attempts whose history
window reaches into reset, so it may miss a failure that only occurs in the
first few cycles after reset.  Such cases are listed as "XSim only".  A
property that fails in Icarus but not in XSim would be a false alarm and is a
compiler bug.

Needs: python + pyslang, iverilog/vvp, and Vivado's xvlog/xelab/xsim on PATH.
No formal tools needed.

    python -m veriloop xsim-check designs/fifo --mutants 15
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from .design import Design, elaborate_ports
from .evidence import new_run_dir, write_json
from .judge import run_sim
from .mutate import Mutant
from .qualify import load_manifest
from .sva_subset import READ_GRAMMAR, helper_ports, instance_text, parse_items, used_helpers

_FAIL = re.compile(r"\[VL_SVA_FAIL\] (\w+)")


def native_checker(design: Design, props_text: str) -> str:
    """A `vl_props` module with the same ports as the compiled monitor, but native SVA inside."""
    ports, params = elaborate_ports(design)
    decl = ",\n".join(
        f"    input wire {'signed ' if p.signed else ''}{f'[{p.width - 1}:0] ' if p.width > 1 else ''}{p.name}"
        for p in ports.values()
    )
    lines = [f"module vl_props (\n{decl}\n);"]
    lines += [f"    localparam integer {k} = {v};" for k, v in params.items()]
    helpers, props = parse_items(props_text, READ_GRAMMAR)
    helper_ports(helpers, ports, params)  # validates and sets widths
    for h in used_helpers(props, helpers):  # helper registers: the same plain Verilog as the monitor
        rng = f"[{h.width - 1}:0] " if h.width > 1 else ""
        lines.append(f"    reg {rng}{h.name} = 0;")
        lines.append(
            f"    always @(posedge {props[0].clock}) if ({' '.join(t.text for t in h.cond)}) "
            f"{h.name} <= {' '.join(t.text for t in h.expr)};"
        )
    for p in props:
        body = p.source.split(":", 1)[1].strip() if re.match(r"^\w+\s*:", p.source) else p.source
        body = body.rstrip(";").rstrip()
        if p.kind == "cover":
            lines.append(f'    {p.name}: {body} $display("[VL_COVER_HIT] {p.name} t=%0t", $time);')
        else:
            tag = "VL_SVA_FAIL" if p.kind == "assert" else "VL_ASSUME_FAIL"
            lines.append(f'    {p.name}: {body} else $display("[{tag}] {p.name} t=%0t", $time);')
    lines.append("endmodule")
    return "\n".join(lines) + "\n"


def _tool(name: str) -> str | None:
    return shutil.which(name) or shutil.which(name + ".bat")


def _bat_safe(cmd: list[str]) -> list[str]:
    """On Windows, Vivado's tools are .bat wrappers, and cmd.exe splits arguments at '='.
    `-testplusarg SEED=1` then reaches xsim as `SEED` and `1`, and xsim stops with
    "Expected a switch but found 1".  Quoting the argument keeps it whole."""
    if not cmd[0].lower().endswith(".bat"):
        return cmd
    return [cmd[0]] + [f'"{a}"' if "=" in a and not a.startswith('"') else a for a in cmd[1:]]


def run_xsim(design: Design, rtl: list[Path], work: Path, props_text: str, seed: int = 1, timeout: int = 300) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    (work / "vl_props.sv").write_text(native_checker(design, props_text), encoding="utf-8")
    ports, _ = elaborate_ports(design)
    (work / "vl_props_inst.svh").write_text(instance_text(ports), encoding="utf-8")
    xvlog, xelab, xsim = _tool("xvlog"), _tool("xelab"), _tool("xsim")
    if not (xvlog and xelab and xsim):
        return {"status": "NO_XSIM", "fails": []}
    files = [str(p) for p in [*rtl, *design.tb_files]] + [str(work / "vl_props.sv")]
    steps = [
        [xvlog, "-sv", "-d", "VL_PROPS", "-i", str(work), *files],
        [xelab, "-debug", "off", design.tb_top, "-s", "vl_snap"],
        [xsim, "vl_snap", "-R", "-testplusarg", "NONCE=0123456789abcdef", "-testplusarg", f"SEED={seed}"],
    ]
    log = ""
    for i, cmd in enumerate(steps):
        try:
            r = subprocess.run(_bat_safe(cmd), capture_output=True, text=True, timeout=timeout, cwd=work)
        except subprocess.TimeoutExpired:
            return {"status": "TIMEOUT", "fails": []}
        log += r.stdout + r.stderr
        if r.returncode != 0:
            (work / "xsim.log").write_text(log, encoding="utf-8")
            return {"status": ["XVLOG_ERROR", "XELAB_ERROR", "XSIM_ERROR"][i], "fails": []}
    (work / "xsim.log").write_text(log, encoding="utf-8")
    return {"status": "RAN", "fails": sorted(set(_FAIL.findall(log)))}


def cross_check(design: Design, *, n_mutants: int = 15, seed: int = 1) -> Path:
    rd = new_run_dir("xsimcheck", design.name)
    props_text = design.props_file.read_text(encoding="utf-8")
    probe = design.props_file.parent / "probe_v5.props"  # grammar v5 probes: ranges and helper registers
    if probe.exists():
        props_text += "\n" + probe.read_text(encoding="utf-8")
    m = load_manifest(design)
    rtl = design.rtl[0]
    src = rtl.read_bytes()
    cases = [("golden", [rtl])]
    for e in [e for e in m["mutants"] if e["status"] == "VALID"][:n_mutants]:
        mut = Mutant(
            **{
                k: e[k]
                for k in ("id", "family", "line", "original", "replacement", "start", "end", "sha256", "description")
            }
        )
        p = rd / "mutants" / e["id"] / rtl.name
        p.parent.mkdir(parents=True)
        p.write_bytes(mut.apply(src))
        cases.append((e["id"], [p]))
    rows = []
    for cid, files in cases:
        ic = run_sim(design.with_rtl(files), seed=seed, props_text=props_text, run_dir=rd / cid / "icarus")
        log = Path(ic.run_dir) / "sim.log"
        ic_fails = sorted(set(_FAIL.findall(log.read_text(errors="replace")))) if log.exists() else []
        xs = run_xsim(design, files, rd / cid / "xsim", props_text, seed=seed)
        row = {
            "case": cid,
            "icarus_status": ic.status,
            "xsim_status": xs["status"],
            "icarus_fails": ic_fails,
            "xsim_fails": xs["fails"],
        }
        if xs["status"] == "RAN":
            row["false_alarms"] = sorted(set(ic_fails) - set(xs["fails"]))  # monitor fails, real SVA does not
            row["xsim_only"] = sorted(set(xs["fails"]) - set(ic_fails))  # expected only near reset
        rows.append(row)
        print(f"{cid:18} icarus={ic_fails} xsim={xs['fails'] if xs['status'] == 'RAN' else xs['status']}", flush=True)
    ran = [r for r in rows if r["xsim_status"] == "RAN"]
    summary = {
        "cases": len(rows),
        "xsim_ran": len(ran),
        "identical": sum(1 for r in ran if not r["false_alarms"] and not r["xsim_only"]),
        "with_false_alarms": [r["case"] for r in ran if r["false_alarms"]],
        "with_xsim_only": [r["case"] for r in ran if r["xsim_only"]],
    }
    write_json(rd / "xsim_check.json", {"design": design.name, "seed": seed, "summary": summary, "rows": rows})
    print(json.dumps(summary, indent=1))
    print(f"report: {rd / 'xsim_check.json'}")
    return rd
