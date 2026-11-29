"""Judge-escape logging for the hand-written bugs (owner's request, 2026-11-14)."""

import json

import veriloop.bugs as bugs


def _row(i, tb, props, **kw):
    return {
        "id": i,
        "category": "c",
        "compiles": True,
        "ports_same": True,
        "tb_caught": tb,
        "props_caught": props,
        "equivalence": "DIFFERENT",
        **kw,
    }


def test_escapes_are_single_detector_or_total_misses():
    rows = [
        _row("both", True, True),
        _row("tb_only", True, False),
        _row("props_only", False, True),
        _row("none", False, False),
        _row("broken", False, False, compiles=False),
    ]
    e = {r["id"]: (r["missed_by"], r["caught_by"]) for r in bugs.escapes(rows)}
    assert e == {
        "tb_only": (["reference properties"], ["testbench"]),
        "props_only": (["testbench"], ["reference properties"]),
        "none": (["testbench", "reference properties"], []),
    }


def test_log_escapes_appends_once_per_run(tmp_path, monkeypatch):
    monkeypatch.setattr(bugs, "ESCAPES", tmp_path / "JUDGE_ESCAPES.md")
    rep = tmp_path / "1114-000000_bugcheck" / "bugcheck.json"
    rep.parent.mkdir()
    rep.write_text(json.dumps({"design": "d", "rows": [_row("B1", True, False), _row("B2", True, True)]}))
    assert bugs.log_escapes(rep) == 1
    assert bugs.log_escapes(rep) == 0  # same run: not logged twice
    text = (tmp_path / "JUDGE_ESCAPES.md").read_text()
    assert "| d | B1 | c | reference properties | testbench | DIFFERENT |" in text and "B2" not in text


def test_a_bug_identical_to_a_manifest_mutant_is_rejected(tmp_path):
    """The first RB_ARB_3 (loop bound <= -> <) duplicated dev mutant ROR_001_L22 (reviewer, 22:45)."""
    from pathlib import Path

    from veriloop.design import load_design

    root = Path(__file__).resolve().parent.parent / "designs" / "rr_arbiter"
    src = (root / "rtl" / "rr_arbiter.sv").read_text()
    dup = tmp_path / "dup.sv"
    dup.write_bytes(
        src.replace("for (int k = 1; k <= N; k++)", "for (int  k = 1; k < N; k++)").replace("\n", "\r\n").encode()
    )  # extra space and CRLF: still a duplicate
    assert bugs.duplicate_of_mutant(load_design(root), dup) == "ROR_001_L22"


def test_freeze_hashes_ignore_line_endings(tmp_path):
    a, b = tmp_path / "a.sv", tmp_path / "b.sv"
    a.write_bytes(b"module m;\nendmodule\n")
    b.write_bytes(b"module m;\r\nendmodule\r\n")
    assert bugs.lf_sha256(a) == bugs.lf_sha256(b)
