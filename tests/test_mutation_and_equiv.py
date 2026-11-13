"""Mutation engine, statistics, equivalence and manifest sealing."""
import json
import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.equiv import DIFFERENT, EQUIVALENT, check_equivalence
from veriloop.mutate import find_mutants
from veriloop.qualify import ManifestError, load_manifest
from veriloop.stats import wilson

ROOT = Path(__file__).resolve().parent.parent
FIFO = ROOT / "designs" / "fifo"
needs_sby = pytest.mark.skipif(not shutil.which("sby"), reason="needs SymbiYosys")


def test_wilson_interval_is_honest_for_small_samples():
    lo, hi = wilson(8, 8)
    assert hi == 1.0 and 0.67 < lo < 0.68
    lo, hi = wilson(4, 8)
    assert 0.21 < lo < 0.22 and 0.78 < hi < 0.79
    assert wilson(0, 0) == (0.0, 1.0)


def test_mutants_are_deterministic_and_well_placed():
    a = find_mutants(FIFO / "rtl" / "fifo.sv")
    b = find_mutants(FIFO / "rtl" / "fifo.sv")
    assert [m.id for m in a] == [m.id for m in b] and len(a) == 35
    assert {m.family for m in a} >= {"ROR", "LOR", "AOR", "LND", "CNI", "CRP", "SAH", "SAC"}
    src = (FIFO / "rtl" / "fifo.sv").read_bytes()
    header_end = src.index(b");") + 2           # end of the ANSI port list
    for m in a:
        assert m.start > header_end, f"{m.id} mutates the module header"
        assert m.apply(src) != src
        assert "localparam" not in src[src.rfind(b"\n", 0, m.start):m.start].decode(), m.id


@needs_sby
def test_equivalence_reference_vs_itself_and_a_bug(tmp_path):
    d = load_design(FIFO)
    assert check_equivalence(d, FIFO / "rtl" / "fifo.sv", tmp_path / "self").status == EQUIVALENT
    assert check_equivalence(d, FIFO / "mutants" / "m5_data_inverted.sv", tmp_path / "bug").status == DIFFERENT


def test_equivalence_respects_care_conditions():
    from veriloop.design import elaborate_ports
    from veriloop.equiv import miter_text
    d = load_design(FIFO)
    ports, _ = elaborate_ports(d)
    text = miter_text(d, ports, "fifo__cand")
    assert "eq_rd_data: assert (!(! r_empty) || (r_rd_data == c_rd_data));" in text   # only when not empty
    assert "eq_full: assert ((r_full == c_full))" in text


def _copy_design(tmp_path, name):
    dst = tmp_path / name
    shutil.copytree(ROOT / "designs" / name, dst)
    return dst


def test_manifest_detects_tampering(tmp_path):
    for name in ("fifo", "rr_arbiter", "uart_tx"):
        load_manifest(load_design(ROOT / "designs" / name))          # sealed and intact
    dst = _copy_design(tmp_path, "fifo")
    mpath = dst / "mutation" / "manifest.json"
    m = json.loads(mpath.read_text())
    flip = next(e for e in m["mutants"] if e.get("split") == "heldout")
    flip["split"] = "dev"                                            # move a held-out mutant
    mpath.write_text(json.dumps(m))
    with pytest.raises(ManifestError, match="seal"):
        load_manifest(load_design(dst))


def test_manifest_rejects_changed_rtl(tmp_path):
    dst = _copy_design(tmp_path, "fifo")
    rtl = dst / "rtl" / "fifo.sv"
    rtl.write_text(rtl.read_text() + "\n// edited\n")
    with pytest.raises(ManifestError, match="changed"):
        load_manifest(load_design(dst))


def test_safe_name_is_legal_on_windows():
    from veriloop.evidence import safe_name
    for raw in ["llm::groq:openai/gpt-oss-120b::s0", "ollama:gemma3:27b", 'a<b>c"d|e?f*g\\h']:
        out = safe_name(raw)
        assert not set(out) & set('<>:"/\\|?* '), out
    assert safe_name("ref_props") == "ref_props"
