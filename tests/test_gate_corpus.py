"""Sweep: everything the gate accepts must compile.

The corpus under tests/data/gate_corpus/ holds every distinct property the gate
accepted in runs/ up to 2026-11-14 (gated.props and feedback replies, all models).
Each one either is rejected by the current gate (with a message the model can act
on), or compiles to a monitor that Yosys reads with ``read -formal``.  A property
that passes the gate but fails in Yosys is our bug: it used to surface as a
"formal-tool error" and the property was silently set aside.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

from veriloop.design import elaborate_ports, load_design
from veriloop.sva_subset import SvaSubsetError, compile_monitor, parse_property, split_items, validate

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "tests" / "data" / "gate_corpus"


def _yosys_reads(props, ports, params, work: Path) -> bool:
    work.mkdir(parents=True, exist_ok=True)
    (work / "mon.sv").write_text(compile_monitor(props, ports, params), encoding="utf-8")
    r = subprocess.run(["yosys", "-q", "-p", "read -formal mon.sv"], cwd=work, capture_output=True, text=True)
    return r.returncode == 0


def _uncompilable(props, ports, params, work: Path) -> list:
    """Properties whose monitor Yosys cannot read (bisects a failing batch)."""
    if not props or _yosys_reads(props, ports, params, work):
        return []
    if len(props) == 1:
        return props
    mid = len(props) // 2
    return (_uncompilable(props[:mid], ports, params, work / "l")
            + _uncompilable(props[mid:], ports, params, work / "r"))


def gate_corpus(dn: str):
    """(accepted Property list, rejected (text, message) list) for one design's corpus."""
    ports, params = elaborate_ports(load_design(ROOT / "designs" / dn))
    accepted, rejected = [], []
    for k, it in enumerate(split_items((CORPUS / f"{dn}.props").read_text(encoding="utf-8"))):
        try:
            p = parse_property(it)
            validate(p, ports, params)
        except SvaSubsetError as exc:
            rejected.append((it, str(exc)))
            continue
        p.name = f"c{k}_{p.name}"          # labels repeat across samples; make them unique
        accepted.append(p)
    return accepted, rejected, ports, params


@pytest.mark.skipif(not shutil.which("yosys"), reason="needs Yosys")
@pytest.mark.parametrize("dn", ["fifo", "rr_arbiter", "uart_tx"])
def test_everything_the_gate_accepts_compiles(dn, tmp_path):
    accepted, _rejected, ports, params = gate_corpus(dn)
    assert accepted, "corpus should not be empty"
    bad = _uncompilable(accepted, ports, params, tmp_path / dn)
    assert not bad, "accepted by the gate but Yosys cannot read the monitor:\n" + "\n".join(p.source for p in bad)
