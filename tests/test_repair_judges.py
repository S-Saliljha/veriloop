"""P4b (c, d): the visible judge's strength decides whether PLAUSIBLE_INCORRECT can happen.

A scripted 'fix' that corrupts the read data passes a weakened visible judge
(the FIFO's control-only properties, no testbench) but is not equivalent to the
reference, so it must be graded PLAUSIBLE_INCORRECT.  The same candidate must be
rejected by the full visible judge.  The scripted answers are test fixtures, never results.
"""
import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.llm import ScriptedClient
from veriloop.repair import FULL_JUDGE, VisibleJudge, repair_case

ROOT = Path(__file__).resolve().parent.parent
FIFO = ROOT / "designs" / "fifo"
needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")),
                                 reason="needs Icarus and SymbiYosys")


def _code(text):
    return f"Fixed:\n```systemverilog\n{text}\n```"


def _cases(tmp_path):
    reference = (FIFO / "rtl" / "fifo.sv").read_text()
    # the bug to repair: the count never goes down (a control bug both judges see)
    buggy_text = reference.replace("2'b01:   cnt <= cnt - 1'b1;", "2'b01:   cnt <= cnt;")
    assert buggy_text != reference
    buggy = tmp_path / "buggy" / "fifo.sv"
    buggy.parent.mkdir()
    buggy.write_text(buggy_text)
    # the 'fix': the control bug is repaired, but rd_data now reads the write slot
    wrong_fix = reference.replace("assign rd_data = mem[rptr];", "assign rd_data = mem[wptr];")
    assert wrong_fix != reference
    return buggy, wrong_fix


@needs_tools
def test_weak_judge_accepts_a_wrong_fix_that_equivalence_rejects(tmp_path):
    design = load_design(FIFO)
    buggy, wrong_fix = _cases(tmp_path)
    weak = VisibleJudge("weak_control_only", (FIFO / "props" / "ablation_control_only.props").read_text(),
                        testbench=False)
    r = repair_case(design, buggy, ScriptedClient([_code(wrong_fix)]), tmp_path / "weak", attempts=1, judge=weak)
    assert r.judge == "weak_control_only"
    assert [a.outcome for a in r.attempts] == ["PLAUSIBLE_INCORRECT"], r.attempts
    assert r.final == "PLAUSIBLE_INCORRECT" and r.equivalence == "DIFFERENT"
    assert r.attempts[0].tb_status == "NOT_RUN"
    assert r.evidence_props_failed                  # the weak judge did see the original bug


@needs_tools
def test_full_judge_rejects_the_same_wrong_fix(tmp_path):
    design = load_design(FIFO)
    buggy, wrong_fix = _cases(tmp_path)
    r = repair_case(design, buggy, ScriptedClient([_code(wrong_fix)]), tmp_path / "full", attempts=1,
                    judge=FULL_JUDGE)
    assert [a.outcome for a in r.attempts] == ["VISIBLE_FAIL"], r.attempts
    assert r.final == "VISIBLE_FAIL" and r.equivalence == ""


def test_repair_cases_never_use_held_out_mutants():
    from veriloop.campaign import repair_cases
    for dn in ("fifo", "rr_arbiter", "uart_tx"):
        cases = repair_cases(load_design(ROOT / "designs" / dn), 50)
        assert cases and all(c["split"] == "dev" and c["status"] == "VALID" for c in cases), dn


UART = ROOT / "designs" / "uart_tx"


@needs_tools
def test_difference_only_through_reset_is_graded_reset_only(tmp_path):
    """uart_tx's spec never states busy during reset (spec_notes.md).  A fix that differs from
    the reference only there is neither correct nor incorrect: RESET_ONLY_DIFFERENCE."""
    design = load_design(UART)
    reference = (UART / "rtl" / "uart_tx.sv").read_text()
    buggy_text = reference.replace("                            state <= S_STOP;\n",
                                   "                            state <= S_IDLE;\n")     # stop bit skipped
    assert buggy_text != reference
    buggy = tmp_path / "buggy" / "uart_tx.sv"
    buggy.parent.mkdir()
    buggy.write_text(buggy_text)
    reset_only = reference.replace("assign busy = (state != S_IDLE);", "assign busy = (state != S_IDLE) || !rst_n;")
    assert reset_only != reference
    r = repair_case(design, buggy, ScriptedClient([_code(reset_only)]), tmp_path / "rep", attempts=1)
    assert [a.outcome for a in r.attempts] == ["RESET_ONLY_DIFFERENCE"], r.attempts
    assert r.equivalence == "DIFFERENT" and r.equivalence_reset_held in ("EQUIVALENT", "BOUNDED_EQUIVALENT")
    assert r.solved_at is None                          # not counted as solved
