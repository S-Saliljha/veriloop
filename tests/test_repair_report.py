"""Bounds for cut-off replies in the repair report (reviewer ruling 2026-11-15 20:15)."""
import json

from veriloop.repair_report import bounds, repair_report, tally


def _rows(**counts):
    rows = []
    for final, n in counts.items():
        rows += [{"result": {"final": final}} for _ in range(n)]
    return rows


def test_bounds_match_the_reviewers_full_judge_example():
    t = tally(_rows(CORRECT=30, TRUNCATED=6, VISIBLE_FAIL=1))          # the gpt-oss full judge: 37 case-runs
    assert bounds(t) == {"upper": (30, 31), "lower": (30, 37)}          # 97% upper, 81% lower


def test_provider_and_tool_errors_are_excluded_from_both_bounds_but_truncations_are_not():
    t = tally(_rows(CORRECT=17, TRUNCATED=1, PROVIDER_ERROR=2))        # the gpt-oss weak judge
    assert bounds(t) == {"upper": (17, 17), "lower": (17, 18)}
    t = tally(_rows(CORRECT=5, VISIBLE_FAIL=2, TOOL_ERROR=3))
    assert bounds(t) == {"upper": (5, 7), "lower": (5, 7)}


def test_no_truncation_means_the_bounds_coincide():
    t = tally(_rows(CORRECT=9, PLAUSIBLE_INCORRECT=1, VISIBLE_FAIL=2))
    b = bounds(t)
    assert b["upper"] == b["lower"] == (9, 12)


def test_report_shows_both_bounds_and_explains_them(tmp_path):
    def row(case, final, judge="full"):
        d = tmp_path / "uart_tx" / judge
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{case}.json").write_text(json.dumps({
            "design": "uart_tx", "case": case, "kind": "realistic", "size": "single-line", "category": "c",
            "judge": judge, "model": "m", "max_tokens": 4800,
            "result": {"final": final, "repair_prompt_version": "r2", "attempts": [{"outcome": final}]}}))
    for i in range(3):
        row(f"S{i}", "CORRECT")
    row("T", "TRUNCATED"); row("P", "PROVIDER_ERROR")
    (tmp_path / "cassettes").mkdir()
    (tmp_path / "cassettes" / "x.jsonl").write_text("")
    md = repair_report(tmp_path).read_text()
    line = next(l for l in md.splitlines() if l.startswith("| **full / all designs**"))
    assert "3/3 = 100%" in line and "3/4 = 75%" in line                # upper: 3/3, lower: 3/(3+1)
    assert "The true rate lies between them" in md and "upper bound" in md and "lower bound" in md
