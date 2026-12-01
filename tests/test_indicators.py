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


def test_route_d_aliases_count_for_every_sample_they_stand_for(tmp_path):
    """Identical property sets are judged once (driver aliases); every aliased sample/variant must still be counted."""
    import json

    from veriloop.indicators import INDICATORS, folder_indicators

    ids = INDICATORS["rr_arbiter"][1]
    mk = tmp_path / "dev_matrix"
    mk.mkdir()
    det = lambda o: {"outcome": o}
    rows = [
        {
            "id": ids[0],
            "detectors": {
                "ref_props": det("SURVIVED"),
                "m::s0": det("SURVIVED"),
                "m::s0+examples": det("KILLED"),
                "m::s1": det("SURVIVED"),
            },
        }
    ]
    (mk / "kill_matrix.json").write_text(json.dumps({"rows": rows}), encoding="utf-8")
    res = {
        "designs": {
            "rr_arbiter": {
                "kill_matrix_dev": str(mk),
                "aliases": {
                    "m::s0+examples_split": "m::s0+examples",
                    "m::s1+examples": "m::s1",
                    "m::s1+examples_split": "m::s1",
                },
            }
        }
    }
    (tmp_path / "results.json").write_text(json.dumps(res), encoding="utf-8")
    got = {(x["variant"], x["sample"]): x["captured"] for x in folder_indicators(tmp_path)}
    assert got == {
        ("route A", 0): False,
        ("route A", 1): False,
        ("examples", 0): True,
        ("examples", 1): False,
        ("examples_split", 0): True,
        ("examples_split", 1): False,
    }


def test_every_indicator_mutant_is_a_valid_dev_mutant_of_its_design():
    """The lists were fixed from dev mutants only (never held-out): each id must exist in the sealed manifest as a VALID dev mutant."""
    import json
    from pathlib import Path

    from veriloop.indicators import INDICATORS

    root = Path(__file__).resolve().parent.parent / "designs"
    for dn, (_, ids) in INDICATORS.items():
        m = json.loads((root / dn / "mutation" / "manifest.json").read_text(encoding="utf-8"))
        by = {e["id"]: e for e in m["mutants"]}
        for i in ids:
            assert by[i]["status"] == "VALID" and by[i]["split"] == "dev", (dn, i)


def test_recorded_run_paths_resolve_on_another_machine(tmp_path):
    """Results files record run folders as absolute paths of the machine that made them; on another machine (or OS)
    the folder is found by <design>/<folder> under runs/, and a folder found nowhere keeps its recorded path."""
    from veriloop.evidence import resolve_recorded

    runs = tmp_path / "runs"
    (runs / "rr_arbiter" / "1118-101626_campaign_dev").mkdir(parents=True)
    win = r"C:\Users\someone\veriloop\runs\rr_arbiter\1118-101626_campaign_dev"
    posix = "/home/someone/veriloop/runs/rr_arbiter/1118-101626_campaign_dev"
    for recorded in (win, posix):
        assert resolve_recorded(recorded, runs_root=runs) == runs / "rr_arbiter" / "1118-101626_campaign_dev"
    missing = r"C:\Users\someone\veriloop\runs\uart_tx\0000-000000_nowhere"
    assert resolve_recorded(missing, runs_root=runs) == Path(missing)
    assert resolve_recorded(runs, runs_root=runs) == runs  # an existing path is used as it is
