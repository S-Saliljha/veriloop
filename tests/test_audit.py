"""The post-hoc full-judge audit must show that its formal half really ran (reviewer, 2026-11-16 11:20)."""

import json
import shutil
from pathlib import Path

import pytest

from veriloop.audit import posthoc_full_judge

ROOT = Path(__file__).resolve().parent.parent
FIFO = ROOT / "designs" / "fifo"
needs_tools = pytest.mark.skipif(
    not (shutil.which("iverilog") and shutil.which("sby")), reason="needs Icarus and SymbiYosys"
)


@needs_tools
def test_posthoc_rejects_a_known_wrong_candidate_and_records_that_formal_ran(tmp_path):
    run = tmp_path / "run" / "attempt_1"
    run.mkdir(parents=True)
    shutil.copy2(FIFO / "mutants" / "m5_data_inverted.sv", run / "fifo.sv")  # a wrong 'fix'
    ck = tmp_path / "camp" / "fifo" / "weak_ablation"
    ck.mkdir(parents=True)
    (ck / "C1.json").write_text(
        json.dumps(
            {
                "design": "fifo",
                "case": "C1",
                "model": "m",
                "judge": "weak_ablation",
                "result": {
                    "final": "PLAUSIBLE_INCORRECT",
                    "equivalence": "DIFFERENT",
                    "equivalence_reset_held": "DIFFERENT",
                    "run_dir": str(tmp_path / "run"),
                    "attempts": [{"n": 1, "outcome": "PLAUSIBLE_INCORRECT"}],
                },
            }
        )
    )
    out = posthoc_full_judge(tmp_path / "camp", out_root=tmp_path / "res")
    data = json.loads((out / "posthoc.json").read_text())
    row = data["candidates"][0]
    assert row["full_judge_rejects"] and not row["full_judge_accepts"]
    assert row["formal_ran"] and row["properties_checked"] > 0 and row["formal_error"] == ""  # formal DID run
    assert "a_write_empty_visible" in row["properties_failed"] or row["testbench"] != "PASS"
    assert data["rejected_by_full_judge"] == 1 and (out / "candidates" / "fifo__C1.sv").exists()
