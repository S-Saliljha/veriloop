"""Per-requirement generation mode (V2_SPEC D): one request per requirement, merged, then the usual pipeline."""
import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.gen_sva import generate_sva, split_requirements
from veriloop.llm import ProviderError, ScriptedClient

ROOT = Path(__file__).resolve().parent.parent
ARB = ROOT / "designs" / "rr_arbiter"
needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")),
                                 reason="needs Icarus and SymbiYosys")


def test_requirements_are_split_with_their_full_text():
    reqs = dict(split_requirements((ARB / "spec.md").read_text(encoding="utf-8")))
    assert sorted(reqs) == [1, 2, 3, 4, 5, 6]
    assert reqs[2].startswith("* **R2 Mutual exclusion.**") and "R3" not in reqs[2]
    v2 = dict(split_requirements((ARB / "spec_v2.md").read_text(encoding="utf-8")))
    assert v2 == reqs                     # the Examples section is not part of requirement R6
    uart = dict(split_requirements((ROOT / "designs" / "uart_tx" / "spec.md").read_text(encoding="utf-8")))
    assert "stop bit" in uart[5] and "R6" not in uart[5]      # sub-bullets are kept with their requirement


def _answers():
    return [f"```sva\nc_r{k}_any: cover property (@(posedge clk) disable iff (!rst_n) grant != 4'd0);\n```"
            for k in range(1, 7)]


@needs_tools
def test_six_requirements_make_six_requests_that_are_merged(tmp_path):
    d = load_design(ARB)
    client = ScriptedClient(_answers())
    r = generate_sva(d, client, run_dir=tmp_path / "g", mode="per_requirement")
    assert len(client.calls) == 6 and r.mode == "per_requirement"
    spec = (ARB / "spec.md").read_text(encoding="utf-8")
    reqs = dict(split_requirements(spec))
    for call, k in zip(client.calls, range(1, 7)):
        prompt = call[-1]["content"]
        assert spec in prompt                                   # the FULL spec in every request
        assert f"Write properties ONLY for requirement R{k}: {reqs[k]}" in prompt
        assert f"a_r{k}_ or c_r{k}_" in prompt
    assert [u["purpose"] for u in r.usage if u["purpose"].startswith("sva_generate")] == \
        [f"sva_generate_r{k}" for k in range(1, 7)]
    assert r.proposed == 6 and r.status in ("OK", "NO_PROPERTIES")
    assert sorted(r.kept_covers) == [f"c_r{k}_any" for k in range(1, 7)]


def test_one_truncated_request_makes_the_sample_truncated(tmp_path):
    d = load_design(ARB)
    answers = _answers()
    script = answers[:3] + [ProviderError("TRUNCATED", "cut off by the budget")] + answers[4:]
    r = generate_sva(d, ScriptedClient(script), run_dir=tmp_path / "g", mode="per_requirement")
    assert r.status == "TRUNCATED" and r.mode == "per_requirement"


def test_a_provider_error_makes_the_sample_incomplete_not_a_model_failure(tmp_path):
    r = generate_sva(load_design(ARB), ScriptedClient([ProviderError("HTTP", "boom")]), run_dir=tmp_path / "g",
                     mode="per_requirement")
    assert r.status == "PROVIDER_ERROR"


def test_unknown_mode_is_refused(tmp_path):
    with pytest.raises(ValueError, match="unknown mode"):
        generate_sva(load_design(ARB), ScriptedClient([]), run_dir=tmp_path / "g", mode="bogus")


def test_reply_budget_is_recorded_in_the_result(tmp_path):
    from veriloop.llm import ProviderError as PE
    r = generate_sva(load_design(ARB), ScriptedClient([PE("TRUNCATED", "cut")]), run_dir=tmp_path / "g", max_tokens=20000)
    assert r.max_tokens == 20000
    r2 = generate_sva(load_design(ARB), ScriptedClient([PE("TRUNCATED", "cut")]), run_dir=tmp_path / "g2")
    assert r2.max_tokens == 6000
