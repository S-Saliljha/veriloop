"""The frozen repair plans (P4b c) must still match the files they were computed from."""
import hashlib
import json
from pathlib import Path

import pytest

from veriloop.bugs import lf_sha256, load_bugs
from veriloop.design import load_design
from veriloop.qualify import load_manifest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("dn", ["fifo", "rr_arbiter", "uart_tx"])
def test_frozen_repair_plan_matches_its_inputs(dn):
    d = load_design(ROOT / "designs" / dn)
    plan = json.loads((d.root / "repair_plan.json").read_text(encoding="utf-8"))
    for j in plan["judges"].values():
        for rel, h in j["sha256_lf"].items():
            assert lf_sha256(d.root / rel) == h, f"{dn}: {rel} changed since the plan was frozen"
    assert plan["realistic_bugs_seal"] == load_bugs(d)["seal"]
    assert plan["mutant_heldout_seal"] == load_manifest(d)["heldout_seal"]
    seal = hashlib.sha256(json.dumps({k: plan[k] for k in ("judges", "case_lists", "realistic_bugs_seal",
                                                           "mutant_heldout_seal")}, sort_keys=True).encode()).hexdigest()
    assert seal == plan["seal"]
    assert plan["judges"]["weak_ablation"]["testbench"] is False
    # every case is eligible under the full judge (each was checked to be caught by it)
    assert sorted(plan["case_lists"]["full"]) == sorted(c["id"] for c in plan["cases"])
