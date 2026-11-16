"""Spec v2 worked examples (V2_SPEC G): every example is true on the reference RTL; a wrong one fails."""
import shutil
from pathlib import Path

import pytest

from veriloop.design import load_design
from veriloop.gen_sva import generate_sva
from veriloop.llm import ScriptedClient
from veriloop.spec_examples import ExampleError, build_testbench, parse_examples, run_example, run_spec_examples

ROOT = Path(__file__).resolve().parent.parent
needs_iverilog = pytest.mark.skipif(not shutil.which("iverilog"), reason="needs Icarus Verilog")
DESIGNS = ["rr_arbiter", "uart_tx"]


@needs_iverilog
@pytest.mark.parametrize("dn", DESIGNS)
def test_every_example_passes_on_the_reference(dn, tmp_path):
    res = run_spec_examples(load_design(ROOT / "designs" / dn), "spec_v2.md", tmp_path)
    assert len(res) == (4 if dn == "rr_arbiter" else 3)
    assert all(r.passed and r.checks > 5 for r in res), [(r.name, r.errors) for r in res]


@pytest.mark.parametrize("dn", DESIGNS)
def test_spec_v2_is_spec_v1_plus_an_examples_section(dn):
    v1 = (ROOT / "designs" / dn / "spec.md").read_text(encoding="utf-8").rstrip("\n")
    v2 = (ROOT / "designs" / dn / "spec_v2.md").read_text(encoding="utf-8")
    assert v2.startswith(v1)
    assert v2[len(v1):].lstrip().startswith("## Examples")


@needs_iverilog
def test_a_deliberately_wrong_example_fails(tmp_path):
    d = load_design(ROOT / "designs" / "rr_arbiter")
    text = (ROOT / "designs" / "rr_arbiter" / "spec_v2.md").read_text(encoding="utf-8")
    assert "| 3 | 1 | 4'b1111 | 4'b0001 |" in text
    wrong = text.replace("| 3 | 1 | 4'b1111 | 4'b0001 |", "| 3 | 1 | 4'b1111 | 4'b0011 |")   # flipped output bit
    ex = parse_examples(wrong)[0]
    r = run_example(d, ex, tmp_path)
    assert not r.passed and any("edge 3" in e and "grant" in e for e in r.errors), r


@needs_iverilog
def test_a_wrong_uart_example_fails_and_dotted_rows_are_not_checked(tmp_path):
    d = load_design(ROOT / "designs" / "uart_tx")
    text = (ROOT / "designs" / "uart_tx" / "spec_v2.md").read_text(encoding="utf-8")
    ex_ok = parse_examples(text)[0]
    assert run_example(d, ex_ok, tmp_path / "a").passed
    wrong = text.replace("| 7 | 1 | 0 | 8'hFF | 1 | 1 |", "| 7 | 1 | 0 | 8'hFF | 0 | 1 |")      # bit 0 of A5 is 1, not 0
    assert not run_example(d, parse_examples(wrong)[0], tmp_path / "b").passed


def _mini(rows, header="| edge | rst_n | req | grant |"):
    return "### Example E9: t  (requirements: R1)\ntext\n\n" + header + "\n|---|---|---|---|\n" + "\n".join(rows) + "\n"


def test_malformed_examples_are_reported():
    d = load_design(ROOT / "designs" / "rr_arbiter")
    no_reset = _mini(["| 0 | 1 | 4'b0000 | 4'b0000 |", "| 1 | 1 | 4'b0000 | 4'b0000 |"])
    with pytest.raises(ExampleError, match="2 edges of reset"):
        build_testbench(d, parse_examples(no_reset)[0])
    bad_width = _mini(["| 0 | 0 | 4'b0000 | 4'b0000 |", "| 1 | 0 | 3'b000 | 4'b0000 |"])
    with pytest.raises(ExampleError, match="3 bits"):
        build_testbench(d, parse_examples(bad_width)[0])
    missing_col = _mini(["| 0 | 0 | 4'b0000 |", "| 1 | 0 | 4'b0000 |"], "| edge | rst_n | req |")
    with pytest.raises(ExampleError, match="missing"):
        build_testbench(d, parse_examples(missing_col)[0])


needs_tools = pytest.mark.skipif(not (shutil.which("iverilog") and shutil.which("sby")),
                                 reason="needs Icarus and SymbiYosys")


@needs_tools
def test_generate_sva_uses_the_chosen_spec_file_and_records_its_version(tmp_path):
    d = load_design(ROOT / "designs" / "rr_arbiter")
    answer = "```sva\nc_any: cover property (@(posedge clk) disable iff (!rst_n) grant != 4'd0);\n```"
    c2 = ScriptedClient([answer])
    r2 = generate_sva(d, c2, run_dir=tmp_path / "v2", spec_file="spec_v2.md")
    assert r2.spec_version == "v2" and "## Examples" in c2.calls[0][-1]["content"]
    c1 = ScriptedClient([answer])
    r1 = generate_sva(d, c1, run_dir=tmp_path / "v1")
    assert r1.spec_version == "v1" and "## Examples" not in c1.calls[0][-1]["content"]
