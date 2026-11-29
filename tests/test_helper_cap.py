"""Helper-cap sensitivity: drop classification and the temporarily raised gate cap (no formal run)."""

from pathlib import Path

from veriloop import gen_sva
from veriloop.design import elaborate_ports, load_design
from veriloop.helper_cap import cap_drops, raised_cap

ROOT = Path(__file__).resolve().parents[1]


def _helpers(n):
    return [f"helper h{i} [7:0] = pwdata when (psel && penable && pwrite && paddr == 4'h{i % 10});" for i in range(n)]


def test_cap_drops_classifies_reasons():
    dropped = [
        {"text": "helper ctrl_reg [2:0] = pwdata[2:0] when (psel);", "error": "too many helper registers; at most 4"},
        {
            "text": "a_x: assert property (@(posedge clk) disable iff (!rst_n) ctrl_reg[0] |-> irq);",
            "error": "unknown name 'ctrl_reg' in a_x term 0: properties may use only design ports",
        },
        {
            "text": "a_y: assert property (@(posedge clk) timer_q == 0 |-> irq);",
            "error": "unknown name 'timer_q' in a_y term 0",
        },
        {"text": "a_z: ...", "error": "$past argument must be a single port name"},
    ]
    h, p, reasons = cap_drops(dropped)
    assert len(h) == 1 and len(p) == 1 and "ctrl_reg" in p[0]
    assert reasons == {
        "helper cap (the helper itself)": 1,
        "reads an over-cap helper": 1,
        "internal or undeclared name": 1,
        "$past of an expression": 1,
    }


def test_raised_cap_is_temporary_and_admits_more_helpers():
    d = load_design(ROOT / "designs" / "apb_timer")
    ports, params = elaborate_ports(d)
    hl: list = []
    _ok, bad = gen_sva._gate(_helpers(6), ports, params, "v5", hl)
    assert len(hl) == 4 and len(bad) == 2 and "too many helper" in bad[0][1]
    with raised_cap(8):
        _ok, bad2 = gen_sva._gate(_helpers(6)[4:], ports, params, "v5", hl)
    assert not bad2 and len(hl) == 6
    assert gen_sva.MAX_HELPERS == 4


def test_full_texts_restores_the_300_character_cut(tmp_path):
    from veriloop.helper_cap import STORED_CHARS, full_texts

    long_prop = "a_long : assert property (@(posedge clk) " + " && ".join(f"x{i}" for i in range(80)) + ");"
    assert len(long_prop) > STORED_CHARS
    (tmp_path / "response_0.txt").write_text("old reply, not this one", encoding="utf-8")
    (tmp_path / "response_1.txt").write_text("```systemverilog\n" + long_prop + "\n```\n", encoding="utf-8")
    dropped = [
        {"text": long_prop[:STORED_CHARS], "error": "e"},
        {"text": "short;", "error": "e"},
        {"text": "z" * STORED_CHARS, "error": "e"},
    ]
    full, missing = full_texts(dropped, tmp_path)
    assert full[0]["text"] == long_prop and full[1]["text"] == "short;" and missing == 1


def test_render_never_passes_a_missing_matrix_off_as_a_score():
    from veriloop.helper_cap import render

    rec = {"killed": 29, "valid": 43}
    base = {
        "design": "d",
        "model": "m",
        "gate_rejected_first": 0,
        "gate_dropped": 0,
        "reasons": {},
        "cap_helpers": 0,
        "cap_props": 0,
    }
    rep = {
        "cap": 8,
        "grammar_cap": 4,
        "sources": ["x"],
        "kill_limit_s": 600,
        "samples": [
            dict(base, sample=0, recorded_heldout={"killed": 10, "valid": 43}),  # nothing recovered
            dict(
                base, sample=6, recorded_heldout=rec, cap_file="f", recovered_kept=["a_p"], regated_ok=["a_p"]
            ),  # matrix cut off
        ],
    }
    out = render(rep)
    row6 = next(line for line in out.splitlines() if "| s6 |" in line)
    assert row6.count("not computed") == 2 and "29/43" not in row6
    pooled = next(line for line in out.splitlines() if line.startswith("- d m"))
    assert "1 of 2 samples" in pooled and "10/43" in pooled and "NOT COMPUTED" in pooled and "s6" in pooled
