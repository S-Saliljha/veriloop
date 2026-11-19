from pathlib import Path

from veriloop.indicators import INDICATORS, folder_indicators

ROOT = Path(__file__).resolve().parent.parent


def test_indicators_on_recorded_e2_folder_skip_route_b_and_use_listed_mutants():
    rows = folder_indicators(ROOT / "results" / "1118-101140_campaign")
    assert {r["design"] for r in rows} == {"uart_tx", "rr_arbiter"}
    assert all(r["variant"] == "route A" for r in rows)
    uart = sorted((r["sample"], r["captured"]) for r in rows if r["design"] == "uart_tx")
    assert uart == [(0, True), (1, True), (2, True)]
    assert all(set(r["kills"]) <= set(INDICATORS[r["design"]][1]) for r in rows)
