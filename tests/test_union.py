"""Pooled-sample (union) scoring (V2_SPEC step A): the union's kill set is the OR of the samples' kill sets."""

import json
from fractions import Fraction

import pytest

from veriloop.union import union_report

A, B = "groq:a", "nvidia:b"
MUTANTS = ["M1", "M2", "M3", "M4"]


def _fake(tmp_path, matrix_killed=None):
    """Model A: s0 kills {M1}, s1 kills {M2}, s2 is TRUNCATED; model B: s0 kills {M1, M3}. M4 is killed by nobody.
    Route-B (+feedback) detectors kill everything and must be ignored."""
    kills = {
        f"llm::{A}::s0": {"M1"},
        f"llm::{A}::s1": {"M2"},
        f"llm::{A}::s2": {"M1", "M2", "M3", "M4"},
        f"llm::{B}::s0": {"M1", "M3"},
    }
    kills.update({f"llm::{A}::s0+fb": set(MUTANTS), f"llm::{B}::s0+fb": set(MUTANTS)})
    if matrix_killed:
        kills.update(matrix_killed)
    rows = [
        {
            "id": m,
            "description": f"mutant {m}",
            "detectors": {
                "ref_props": {"outcome": "SURVIVED"},
                **{k: {"outcome": "KILLED" if m in s else "SURVIVED"} for k, s in kills.items()},
            },
        }
        for m in MUTANTS
    ]
    kmdir = tmp_path / "km"
    kmdir.mkdir()
    (kmdir / "kill_matrix.json").write_text(json.dumps({"split": "heldout", "rows": rows}))

    def sample(model, k, status, killed, route="plain"):
        e = {
            "model": model,
            "sample": str(k) if route == "plain" else f"{k}+feedback",
            "route": route,
            "gen": {"status": status},
        }
        if status == "OK":
            e["heldout"] = {"killed": killed, "valid": 4}
        return e

    samples = [
        sample(A, 0, "OK", 1),
        sample(A, "0", "OK", 4, route="feedback"),
        sample(A, 1, "OK", 1),
        sample(A, 2, "TRUNCATED", 0),
        sample(B, 0, "OK", 2),
        sample(B, "0", "OK", 4, route="feedback"),
    ]
    src = tmp_path / "src"
    src.mkdir()
    (src / "results.json").write_text(
        json.dumps(
            {"models": [A, B], "sva": {"d": {"kill_matrix": str(kmdir), "reference": {"valid": 4}, "samples": samples}}}
        )
    )
    return src


def test_single_pair_and_union_scores_on_a_tiny_matrix(tmp_path):
    rep = union_report(_fake(tmp_path), tmp_path / "out")["designs"]["d"]
    assert rep["valid"] == 4 and rep["n_samples_ok"] == 3
    assert rep["excluded"] == [{"model": A, "sample": 2, "status": "TRUNCATED"}]  # excluded and listed
    a, b, both = rep["models"][A], rep["models"][B], rep["both"]
    assert a["samples"] == 2 and [k for k, _ in a["single"]["each"]] == [1, 1]
    assert a["single"]["mean"] == pytest.approx(Fraction(1, 4)) and a["pairs"]["mean"] == pytest.approx(Fraction(2, 4))
    assert a["all"]["killed"] == 2 and a["all"]["valid"] == 4  # {M1} | {M2}
    assert b["samples"] == 1 and b["single"]["mean"] == pytest.approx(Fraction(2, 4)) and b["pairs"] is None
    assert both["samples"] == 3 and both["single"]["mean"] == pytest.approx(
        (Fraction(1, 4) + Fraction(1, 4) + Fraction(2, 4)) / 3
    )
    # pairs: (A0,A1) {M1,M2}=2, (A0,B0) {M1,M3}=2, (A1,B0) {M2,M1,M3}=3
    assert both["pairs"]["count"] == 3 and both["pairs"]["mean"] == pytest.approx(Fraction(2 + 2 + 3, 3 * 4))
    assert (
        both["all"]["killed"] == 3
        and both["all"]["valid"] == 4
        and 0 < both["all"]["ci95"][0] < both["all"]["ci95"][1] < 1
    )
    assert both["cross_model_pairs"]["count"] == 2 and both["cross_model_pairs"]["mean"] == pytest.approx(
        Fraction(2 + 3, 2 * 4)
    )
    assert [x["id"] for x in rep["never_killed"]] == ["M4"]  # route-B kills of M4 are ignored
    assert rep["killed_by_n_samples"]["M4"] == 0 and rep["killed_by_n_samples"]["M1"] == 2


def test_report_files_are_written_and_carry_the_caveat(tmp_path):
    union_report(_fake(tmp_path), tmp_path / "out")
    md = (tmp_path / "out" / "report.md").read_text()
    assert "narrower than the real uncertainty" in md and "TRUNCATED" in md and "`M4`" in md
    assert json.loads((tmp_path / "out" / "results.json").read_text())["designs"]["d"]["both"]["all"]["killed"] == 3


def test_a_matrix_that_disagrees_with_results_json_stops_the_run(tmp_path):
    src = _fake(tmp_path, matrix_killed={f"llm::{A}::s0": {"M1", "M2"}})  # results.json says A s0 kills 1
    with pytest.raises(ValueError, match="matrix gives 2/4"):
        union_report(src, tmp_path / "out")
