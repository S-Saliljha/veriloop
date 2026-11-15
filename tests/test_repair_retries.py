"""Repair retries are standalone requests (prompt r2), so their size does not grow with the attempt number.

Why: Groq's free tier allows 8,000 tokens per request including the reply budget.  With every earlier
whole-module reply re-sent, uart_tx's third request alone was about 7,500 tokens (HISTORY 2026-11-15).
"""
import json
import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.llm import ScriptedClient
from veriloop.prompts import REPAIR_PROMPT_VERSION
from veriloop.repair import Attempt, attempt_history, repair_case

ROOT = Path(__file__).resolve().parent.parent
FIFO = ROOT / "designs" / "fifo"
needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")),
                                 reason="needs Icarus and SymbiYosys")


def _code(text):
    return f"```systemverilog\n{text}\n```"


def test_attempt_history_is_one_short_line_per_attempt():
    h = attempt_history([Attempt(1, "GUARD", "GUARD: ports changed from [...] to [...]"),
                         Attempt(2, "VISIBLE_FAIL", "", 3, "FAIL", ["a_x", "a_y"]),
                         Attempt(3, "VISIBLE_FAIL", "", 1, "NOT_RUN", ["a_z"])])
    lines = h.splitlines()
    assert len(lines) == 3 and lines[0].startswith("- attempt 1: rejected before any check (GUARD: ports changed")
    assert "testbench FAIL; properties failed: a_x, a_y" in lines[1]
    assert "testbench" not in lines[2] and "properties failed: a_z" in lines[2]       # NOT_RUN is not shown


def test_the_repair_prompt_version_names_the_standalone_retries():
    assert REPAIR_PROMPT_VERSION == "r2"


@needs_tools
def test_retry_requests_are_standalone_and_do_not_grow(tmp_path):
    design = load_design(FIFO)
    buggy = FIFO / "mutants" / "m5_data_inverted.sv"
    text = buggy.read_text()
    port_changed = text.replace("input  logic                     rd_en,",
                                "input  logic                     rd_en, input logic extra, // MARK_A")
    assert port_changed != text
    client = ScriptedClient([_code(port_changed), _code(text + "\n// MARK_B"), _code(text + "\n// MARK_C")])
    r = repair_case(design, buggy, client, tmp_path / "rep", attempts=3)
    assert [a.outcome for a in r.attempts] == ["GUARD", "VISIBLE_FAIL", "VISIBLE_FAIL"], r.attempts
    r1, r2, r3 = ("\n".join(m["content"] for m in call) for call in client.calls)
    assert all(len(call) == 2 and [m["role"] for m in call] == ["system", "user"] for call in client.calls)
    assert "MARK_A" in r2 and "MARK_A" not in r3                    # only the LATEST candidate is shown
    assert "MARK_B" in r3 and "MARK_B" not in r2
    assert "attempt 1: rejected before any check" in r3 and "attempt 2: did not pass" in r3   # short history
    assert text in r2 and text in r3                                # the ORIGINAL buggy RTL stays in every retry
    assert len(r3) - len(r1) < len(text) + 2500                     # one candidate, not one per earlier attempt
    assert r.repair_prompt_version == "r2" and r.max_tokens == 8000
    assert [u["purpose"] for u in r.usage] == ["repair_1", "repair_2", "repair_3"]


@needs_tools
def test_run_cases_checkpoints_resumes_and_refuses_cases_the_judge_does_not_fail(tmp_path):
    from veriloop.repair_plan import run_cases
    design = load_design(FIFO)
    reference = (FIFO / "rtl" / "fifo.sv").read_text()
    client = ScriptedClient([_code(reference)])
    rows = run_cases(design, client, "full", tmp_path / "out", case_ids=["RB_FIFO_2"], max_tokens=4000)
    assert rows[0]["result"]["final"] == "CORRECT" and rows[0]["max_tokens"] == 4000
    assert (tmp_path / "out" / "fifo" / "full" / "RB_FIFO_2.json").exists()
    again = run_cases(design, client, "full", tmp_path / "out", case_ids=["RB_FIFO_2"], max_tokens=4000)
    assert again[0]["result"]["final"] == "CORRECT" and len(client.calls) == 1      # resumed: no new call
    with pytest.raises(ValueError, match="not eligible"):                           # RB_FIFO_1 passes the weak judge
        run_cases(design, client, "weak_ablation", tmp_path / "out2", case_ids=["RB_FIFO_1"], max_tokens=4000)
    plan = json.loads((FIFO / "repair_plan.json").read_text())
    assert "RB_FIFO_1" in plan["blind"]["weak_ablation"]


@needs_tools
def test_a_relative_output_folder_still_gets_real_testbench_verdicts(tmp_path, monkeypatch):
    """Pilot bug (2026-11-15): with `--out results/...` (relative) the simulator, which runs from inside its
    own folder, could not find its compiled file, so every verdict was INCONCLUSIVE and every attempt was
    scored VISIBLE_FAIL.  The scripted tests used absolute temp paths and missed it."""
    monkeypatch.chdir(tmp_path)
    design = load_design(FIFO)
    reference = (FIFO / "rtl" / "fifo.sv").read_text()
    r = repair_case(design, FIFO / "mutants" / "m5_data_inverted.sv", ScriptedClient([_code(reference)]),
                    Path("rel_out") / "rep", attempts=1)
    assert r.final == "CORRECT", r.attempts
    assert r.attempts[0].tb_status == "PASS"


def test_a_judge_that_cannot_run_on_the_original_design_stops_before_any_model_call(tmp_path, monkeypatch):
    import veriloop.repair as rp
    monkeypatch.setattr(rp, "collect_evidence", lambda *a, **k: ("evidence", [], "INCONCLUSIVE", []))
    client = ScriptedClient([_code("module x; endmodule")])
    with pytest.raises(RuntimeError, match="could not run on the original"):
        repair_case(load_design(FIFO), FIFO / "mutants" / "m5_data_inverted.sv", client, tmp_path / "rep")
    assert client.calls == []                                   # no API call was spent


def test_a_simulator_wrapper_error_on_a_candidate_is_infrastructure(tmp_path, monkeypatch):
    import veriloop.repair as rp
    seen = {"n": 0}

    def fake(design, path, work, judge=rp.FULL_JUDGE):
        seen["n"] += 1
        return ("evidence", ["a_x"], "FAIL" if seen["n"] == 1 else "INTERNAL_ERROR", [])
    monkeypatch.setattr(rp, "collect_evidence", fake)
    reference = (FIFO / "rtl" / "fifo.sv").read_text()
    r = repair_case(load_design(FIFO), FIFO / "mutants" / "m5_data_inverted.sv", ScriptedClient([_code(reference)]),
                    tmp_path / "rep")
    assert r.final == "TOOL_ERROR" and [a.outcome for a in r.attempts] == ["TOOL_ERROR"]
    assert r.solved_at is None


@needs_tools
def test_a_case_that_ended_on_infrastructure_can_be_retried_without_losing_the_old_evidence(tmp_path):
    """Found while retrying pilot cases that hit a TLS error: the old work folder blocked the re-run."""
    from veriloop.llm import ProviderError
    from veriloop.repair_plan import run_cases
    design = load_design(FIFO)
    out = tmp_path / "out"
    bad = ScriptedClient([ProviderError("NETWORK", "[SSL: CERTIFICATE_VERIFY_FAILED] hostname mismatch")])
    first = run_cases(design, bad, "full", out, case_ids=["RB_FIFO_2"], max_tokens=4000)
    assert first[0]["result"]["final"] == "PROVIDER_ERROR"
    reference = (FIFO / "rtl" / "fifo.sv").read_text()
    nothing = run_cases(design, ScriptedClient([_code(reference)]), "full", out, case_ids=["RB_FIFO_2"],
                        max_tokens=4000)                                       # no retry_infra: not re-run
    assert nothing[0]["result"]["final"] == "PROVIDER_ERROR"
    again = run_cases(design, ScriptedClient([_code(reference)]), "full", out, case_ids=["RB_FIFO_2"],
                      max_tokens=4000, retry_infra=True)
    assert again[0]["result"]["final"] == "CORRECT"
    ck = out / "fifo" / "full"
    assert (ck / "RB_FIFO_2.failed1.json").exists() and (ck / "work" / "RB_FIFO_2.failed1").is_dir()


def test_repair_report_keeps_infrastructure_out_of_the_rates(tmp_path):
    from veriloop.repair_plan import repair_report

    def row(case, final, kind="realistic", size="single-line", judge="full"):
        d = tmp_path / "fifo" / judge
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{case}.json").write_text(json.dumps({
            "design": "fifo", "case": case, "kind": kind, "size": size, "category": "c", "judge": judge,
            "model": "m", "max_tokens": 4800,
            "result": {"final": final, "repair_prompt_version": "r2", "attempts": [{"outcome": final}]}}))
    row("A", "CORRECT"); row("B", "CORRECT"); row("C", "VISIBLE_FAIL"); row("D", "TRUNCATED")
    row("E", "PLAUSIBLE_INCORRECT", judge="weak_ablation")
    (tmp_path / "cassettes").mkdir()
    ok = {"ok": True, "purpose": "repair_1", "finish_reason": "stop", "usage": {"completion_tokens_details": {"reasoning_tokens": 5}}}
    cut = {"ok": True, "purpose": "repair_1", "finish_reason": "length", "usage": {"completion_tokens_details": {"reasoning_tokens": 4800}}}
    (tmp_path / "cassettes" / "fifo__m.jsonl").write_text("\n".join(json.dumps(e) for e in (ok, cut)) + "\n")
    md = repair_report(tmp_path).read_text()
    full = next(l for l in md.splitlines() if l.startswith("| **full / all designs**"))
    assert "| 4 | 1 | 3 | 2/3 = 67%" in full                        # TRUNCATED is infra: scored = 3, not 4
    weak = next(l for l in md.splitlines() if l.startswith("| **weak_ablation / all designs**"))
    assert "1/1 = 100%" in weak and "| 1 | 1 | 1/1" in weak.replace("| PLAUSIBLE", "| PLAUSIBLE")  # the wrong fix is counted
    assert "cut off by the reply budget: 1 (50%)" in md and "flatters the solved rate" in md
