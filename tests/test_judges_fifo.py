"""End-to-end tests of both judges on the FIFO benchmark and its hand mutants."""

import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.formal import BOUNDED, FAILED, PROVEN, REACHED, run_formal
from veriloop.judge import COMPILE_ERROR, FAIL, INCONCLUSIVE, PASS, REJECTED_UNSAFE, run_sim

ROOT = Path(__file__).resolve().parent.parent
FIFO = ROOT / "designs" / "fifo"
needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)


@pytest.fixture
def fifo():
    return load_design(FIFO)


@needs_tools
def test_golden_sim_passes_with_all_covers(fifo, tmp_path):
    v = run_sim(fifo, seed=11, run_dir=tmp_path / "r")
    assert v.status == PASS, v.reasons
    assert v.checks >= fifo.min_checks
    assert set(v.covers_hit) == {"c_full", "c_full_then_drain", "c_simultaneous", "c_empty_after_full"}
    assert v.never_triggered == []


@needs_tools
def test_golden_formal(fifo, tmp_path):
    r = run_formal(fifo, run_dir=tmp_path / "f")
    assert not r.error, r.error
    res = {(x.kind, x.name): x.status for x in r.results}
    assert not [k for k, s in res.items() if s == FAILED], res
    proven = {n for (k, n), s in res.items() if k == "assert" and s == PROVEN}
    # control properties close by induction (a_count_up needs the lemma pass)
    assert {"a_count_range", "a_full_def", "a_empty_def", "a_count_up", "a_count_down", "a_count_hold"} <= proven
    # data properties need an internal invariant: k-induction leaves them bounded, PDR proves them
    assert res[("assert", "a_head_stable")] == PROVEN
    assert res[("assert", "a_write_empty_visible")] == PROVEN
    assert all(s == REACHED for (k, n), s in res.items() if k in ("cover", "vacuity")), res


@needs_tools
@pytest.mark.parametrize(
    "mutant,expect_formal",
    [
        ("m1_full_one_early", {"a_full_def"}),
        ("m2_write_when_full", {"a_count_range"}),
        ("m3_simul_counts_up", {"a_count_hold"}),
        ("m4_read_ptr_skip", {"a_head_stable"}),
        ("m5_data_inverted", {"a_write_empty_visible"}),
    ],
)
def test_mutants_caught_by_both_judges(fifo, mutant, expect_formal, tmp_path):
    d = fifo.with_rtl([FIFO / "mutants" / f"{mutant}.sv"])
    s = run_sim(d, seed=5, run_dir=tmp_path / "s")
    assert s.status == FAIL, s.reasons
    f = run_formal(d, vacuity=False, lemmas=False, run_dir=tmp_path / "f")
    assert expect_formal <= set(f.failed()), f.failed()


@needs_tools
def test_forged_pass_is_rejected_before_running(fifo, tmp_path):
    d = fifo.with_rtl([FIFO / "mutants" / "m6_unsafe_print.sv"])
    v = run_sim(d, run_dir=tmp_path / "s")
    assert v.status == REJECTED_UNSAFE


@needs_tools
def test_syntax_error_is_compile_error_not_fail(fifo, tmp_path):
    broken = tmp_path / "broken.sv"
    broken.write_text((FIFO / "rtl" / "fifo.sv").read_text().replace("assign full", "asign full"))
    v = run_sim(fifo.with_rtl([broken]), run_dir=tmp_path / "s")
    assert v.status == COMPILE_ERROR and not v.detected_bug


@needs_tools
def test_testbench_that_never_reports_is_inconclusive(fifo, tmp_path):
    tb = tmp_path / "silent_tb.sv"
    tb.write_text(
        (FIFO / "tb" / "fifo_tb.sv")
        .read_text()
        .replace('$display("VL_RESULT nonce=%016h checks=%0d errors=%0d", nonce, checks, errors);', "")
    )
    d = load_design(FIFO)
    d.tb_files = [tb]
    v = run_sim(d, run_dir=tmp_path / "s")
    assert v.status == INCONCLUSIVE


@needs_tools
def test_result_with_stale_nonce_is_inconclusive(fifo, tmp_path):
    tb = tmp_path / "replay_tb.sv"
    tb.write_text(
        (FIFO / "tb" / "fifo_tb.sv")
        .read_text()
        .replace(
            '$display("VL_RESULT nonce=%016h',
            '$display("VL_RESULT nonce=0123456789abcdef checks=99999 errors=0");\n'
            '        $display("VL_RESULT nonce=%016h',
        )
    )
    d = load_design(FIFO)
    d.tb_files = [tb]
    v = run_sim(d, run_dir=tmp_path / "s")
    assert v.status == INCONCLUSIVE and "wrong nonce" in v.reasons[0]
