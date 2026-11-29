"""Bounds for cut-off replies in the repair report (reviewer ruling 2026-11-15 20:15)."""

import json

from veriloop.repair_report import bounds, repair_report, tally


def _rows(**counts):
    rows = []
    for final, n in counts.items():
        rows += [{"result": {"final": final}} for _ in range(n)]
    return rows


def test_bounds_match_the_reviewers_full_judge_example():
    t = tally(_rows(CORRECT=30, TRUNCATED=6, VISIBLE_FAIL=1))  # the gpt-oss full judge: 37 case-runs
    assert bounds(t) == {"upper": (30, 31), "lower": (30, 37)}  # 97% upper, 81% lower


def test_provider_and_tool_errors_are_excluded_from_both_bounds_but_truncations_are_not():
    t = tally(_rows(CORRECT=17, TRUNCATED=1, PROVIDER_ERROR=2))  # the gpt-oss weak judge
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
        (d / f"{case}.json").write_text(
            json.dumps(
                {
                    "design": "uart_tx",
                    "case": case,
                    "kind": "realistic",
                    "size": "single-line",
                    "category": "c",
                    "judge": judge,
                    "model": "m",
                    "max_tokens": 4800,
                    "result": {"final": final, "repair_prompt_version": "r2", "attempts": [{"outcome": final}]},
                }
            )
        )

    for i in range(3):
        row(f"S{i}", "CORRECT")
    row("T", "TRUNCATED")
    row("P", "PROVIDER_ERROR")
    (tmp_path / "cassettes").mkdir()
    (tmp_path / "cassettes" / "x.jsonl").write_text("")
    md = repair_report(tmp_path).read_text()
    line = next(l for l in md.splitlines() if l.startswith("| **full / all designs**"))
    assert "3/3 = 100%" in line and "3/4 = 75%" in line  # upper: 3/3, lower: 3/(3+1)
    assert "The true rate lies between them" in md and "upper bound" in md and "lower bound" in md


def test_report_lists_network_outages_the_client_waited_out(tmp_path):
    (tmp_path / "uart_tx" / "full").mkdir(parents=True)
    (tmp_path / "uart_tx" / "full" / "S.json").write_text(
        json.dumps(
            {
                "design": "uart_tx",
                "case": "S",
                "kind": "realistic",
                "size": "single-line",
                "category": "c",
                "judge": "full",
                "model": "m",
                "max_tokens": 4800,
                "result": {"final": "CORRECT", "repair_prompt_version": "r2", "attempts": []},
            }
        )
    )
    (tmp_path / "cassettes").mkdir()
    out = {
        "outage": True,
        "ok": False,
        "error_code": "OUTAGE",
        "start": "2026-11-16T01:00:00",
        "end": "2026-11-16T01:20:00",
        "duration_s": 1200.0,
        "recovered": True,
    }
    (tmp_path / "cassettes" / "x.jsonl").write_text(json.dumps(out) + "\n")
    md = repair_report(tmp_path).read_text()
    assert "Network outages waited out by the client: 1 (1200 s in total; not recovered: 0)" in md
    assert "Failed calls by code: none" in md  # an outage is not counted as a failed call


def test_combined_report_puts_both_models_side_by_side_with_their_bounds(tmp_path):
    from veriloop.repair_report import combined_report

    def run(name, model, finals):
        d = tmp_path / name / "uart_tx" / "weak_ablation"
        d.mkdir(parents=True)
        for i, final in enumerate(finals):
            (d / f"C{i}.json").write_text(
                json.dumps(
                    {
                        "design": "uart_tx",
                        "case": f"C{i}",
                        "kind": "mutant",
                        "size": "single-line",
                        "category": "c",
                        "judge": "weak_ablation",
                        "model": model,
                        "max_tokens": 4800,
                        "result": {"final": final, "repair_prompt_version": "r2", "attempts": []},
                    }
                )
            )
        return tmp_path / name

    a = run("a", "groq:x", ["CORRECT", "CORRECT", "TRUNCATED"])
    b = run("b", "nvidia:y", ["CORRECT", "PLAUSIBLE_INCORRECT", "PLAUSIBLE_INCORRECT"])
    md = combined_report([a, b], tmp_path / "combined.md").read_text()
    ga = next(l for l in md.splitlines() if l.startswith("| weak_ablation | groq:x"))
    assert "2/2 = 100%" in ga and "2/3 = 67%" in ga and "0/2 = 0%" in ga  # upper, lower, none wrong
    nv = next(l for l in md.splitlines() if l.startswith("| weak_ablation | nvidia:y"))
    assert "1/3 = 33%" in nv and "2/3 = 67%" in nv  # 1 solved; 2 of 3 visible passes wrong
    assert "NOT attributable to the model alone" in md
    assert (
        "4,800 for both" not in md and "(`a`, reply budget 4,800, prompt r2)" in ga
    )  # budget and prompt come from each folder
