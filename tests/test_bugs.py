"""Judge-escape logging for the hand-written bugs (owner's request, 2026-11-14)."""
import json

import veriloop.bugs as bugs


def _row(i, tb, props, **kw):
    return {"id": i, "category": "c", "compiles": True, "ports_same": True, "tb_caught": tb, "props_caught": props,
            "equivalence": "DIFFERENT", **kw}


def test_escapes_are_single_detector_or_total_misses():
    rows = [_row("both", True, True), _row("tb_only", True, False), _row("props_only", False, True),
            _row("none", False, False), _row("broken", False, False, compiles=False)]
    e = {r["id"]: (r["missed_by"], r["caught_by"]) for r in bugs.escapes(rows)}
    assert e == {"tb_only": (["reference properties"], ["testbench"]),
                 "props_only": (["testbench"], ["reference properties"]),
                 "none": (["testbench", "reference properties"], [])}


def test_log_escapes_appends_once_per_run(tmp_path, monkeypatch):
    monkeypatch.setattr(bugs, "ESCAPES", tmp_path / "JUDGE_ESCAPES.md")
    rep = tmp_path / "1114-000000_bugcheck" / "bugcheck.json"
    rep.parent.mkdir()
    rep.write_text(json.dumps({"design": "d", "rows": [_row("B1", True, False), _row("B2", True, True)]}))
    assert bugs.log_escapes(rep) == 1
    assert bugs.log_escapes(rep) == 0                  # same run: not logged twice
    text = (tmp_path / "JUDGE_ESCAPES.md").read_text()
    assert "| d | B1 | c | reference properties | testbench | DIFFERENT |" in text and "B2" not in text
