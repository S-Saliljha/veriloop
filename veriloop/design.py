"""Design manifests and elaboration with pyslang.

A design directory holds ``design.json``::

    {
      "name": "fifo",
      "top": "fifo",
      "rtl": ["rtl/fifo.sv"],
      "params": {"DATA_W": 8, "DEPTH": 8},
      "clock": "clk",
      "reset": {"port": "rst_n", "active_low": true},
      "tb": {"files": ["tb/fifo_tb.sv"], "top": "fifo_tb", "min_checks": 1000, "timeout_s": 60},
      "props": "props/fifo.props",
      "formal": {"depth": 12},
      "assumptions": {"file": "props/fifo.assume", "sha256": "<hex>"}      (optional; see assumptions.py)
    }

Paths are relative to the design directory.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .sva_subset import PortInfo


@dataclass
class Design:
    root: Path
    name: str
    top: str
    rtl: list[Path]
    params: dict[str, int]
    clock: str
    reset_port: str
    reset_active_low: bool
    tb_files: list[Path]
    tb_top: str
    min_checks: int
    timeout_s: int
    props_file: Path | None
    formal_depth: int
    extra: dict = field(default_factory=dict)
    assumptions_file: Path | None = None  # sealed environment assumptions (assumptions.py); never written by a model
    assumptions_sha256: str = ""

    @property
    def reset_active_expr(self) -> str:
        return f"!{self.reset_port}" if self.reset_active_low else self.reset_port

    def with_rtl(self, rtl: list[Path]) -> "Design":
        """Same design and verification assets, different (candidate) RTL."""
        d = Design(**{**self.__dict__})
        d.rtl = [Path(p).resolve() for p in rtl]
        return d


def load_design(path: str | Path) -> Design:
    root = Path(path).resolve()
    m = json.loads((root / "design.json").read_text(encoding="utf-8"))
    tb = m.get("tb", {})
    formal = m.get("formal", {})
    return Design(
        root=root,
        name=m["name"],
        top=m["top"],
        rtl=[(root / p).resolve() for p in m["rtl"]],
        params={k: int(v) for k, v in m.get("params", {}).items()},
        clock=m["clock"],
        reset_port=m["reset"]["port"],
        reset_active_low=bool(m["reset"].get("active_low", True)),
        tb_files=[(root / p).resolve() for p in tb.get("files", [])],
        tb_top=tb.get("top", ""),
        min_checks=int(tb.get("min_checks", 1)),
        timeout_s=int(tb.get("timeout_s", 60)),
        props_file=(root / m["props"]).resolve() if m.get("props") else None,
        formal_depth=int(formal.get("depth", 10)),
        extra={
            k: v
            for k, v in m.items()
            if k not in {"name", "top", "rtl", "params", "clock", "reset", "tb", "props", "formal", "assumptions"}
        },
        assumptions_file=(root / m["assumptions"]["file"]).resolve() if m.get("assumptions") else None,
        assumptions_sha256=str((m.get("assumptions") or {}).get("sha256", "")),
    )


class ElaborationError(RuntimeError):
    pass


def elaborate_ports(design: Design) -> tuple[dict[str, PortInfo], dict[str, int]]:
    """Return the top module's ports (with elaborated widths) and parameter values.

    The top is elaborated inside a tiny wrapper so that the manifest's parameter
    overrides apply exactly as they will in simulation and formal runs.
    """
    from pyslang import ast, syntax  # imported lazily: pyslang is a heavy import

    comp = ast.Compilation()
    for f in design.rtl:
        comp.addSyntaxTree(syntax.SyntaxTree.fromFile(str(f)))
    overrides = ", ".join(f".{k}({v})" for k, v in design.params.items())
    wrapper = (
        f"module __vl_wrap; {design.top} #({overrides}) dut(); endmodule\n"
        if overrides
        else f"module __vl_wrap; {design.top} dut(); endmodule\n"
    )
    comp.addSyntaxTree(syntax.SyntaxTree.fromText(wrapper, "__vl_wrap.sv"))

    errors = [d for d in comp.getAllDiagnostics() if d.isError()]
    if errors:
        engine = _render(comp, errors)
        raise ElaborationError(engine)

    wrap = next((i for i in comp.getRoot().topInstances if i.name == "__vl_wrap"), None)
    if wrap is None:
        raise ElaborationError("wrapper did not elaborate")
    dut = None
    for member in wrap.body:
        if getattr(member, "name", "") == "dut":
            dut = member
            break
    if dut is None:
        raise ElaborationError(f"top module {design.top!r} not found")

    ports: dict[str, PortInfo] = {}
    for p in dut.body.portList:
        direction = {"In": "in", "Out": "out", "InOut": "inout"}.get(p.direction.name, p.direction.name)
        ports[p.name] = PortInfo(p.name, direction, int(p.type.bitWidth), bool(p.type.isSigned))

    params: dict[str, int] = {}
    for member in dut.body:
        kind = getattr(member, "kind", None)
        if kind is not None and kind.name == "Parameter" and not getattr(member, "isLocalParam", False):
            try:
                params[member.name] = int(str(member.value))
            except (ValueError, TypeError):
                pass
    return ports, params


def _render(comp, diags) -> str:
    from pyslang import DiagnosticEngine

    text = DiagnosticEngine.reportAll(comp.sourceManager, diags)
    return "\n".join(text.splitlines()[:30])
