"""Offline term-splitting rescore (V3_SPEC S5/S6).  No API, no new model answer.

For every OK route-A sample of a finished campaign/rescore folder: take the gate-accepted properties the model wrote
(``gated.props`` of the sample's run folder), find the asserts the golden check FAILED (as recorded in the sample's result),
split them into one property per consequent term, golden-check only the parts (same judge, same limits) and keep the proven,
non-vacuous ones.  Then score, on the sealed HELD-OUT mutants and on the DEV mutants, route A as recorded
(``final.props``) next to route A + kept parts (label ``<model>::s<k>+split``), in the same kill matrix.

Choice made: the base route-A verdict is NOT re-run (its recorded kept set is used as is), so the only difference between
the two columns is the kept parts.  Old folders are never edited; everything goes to a new ``results/<time>_split`` folder.
"""

from __future__ import annotations

import json
from pathlib import Path

from .campaign import ROOT, _results_dir
from .design import elaborate_ports, load_design
from .evidence import safe_name, write_json
from .formal import KILL_PDR_TIMEOUT
from .gen_sva import _gate, _safe_split, _write_props, split_failed
from .qualify import DEV, HELDOUT, load_manifest, run_kill_matrix
from .stats import fmt_rate

DATA_BIT_MUTANTS = ["SAH_005_L46", "CRP_010_L46", "AOR_003_L59", "CRP_017_L59"]  # uart_tx held-out (reviewer's list)


def _read_items(path: Path):
    return _safe_split(path.read_text(encoding="utf-8"))


def split_rescore(src: Path, *, designs: list[str] | None = None) -> Path:
    src = Path(src)
    sr = json.loads((src / "results.json").read_text(encoding="utf-8"))
    grammar = sr.get("grammar", "v4")
    out = _results_dir("split")
    arm = sr.get("arm") or src.name
    rep = {
        "source": src.name,
        "arm": f"{arm} + split",
        "source_arm": arm,
        "grammar": grammar,
        "kill_limit_s": KILL_PDR_TIMEOUT,
        "samples": [],
        "designs": {},
    }

    def save():
        write_json(out / "results.json", rep)
        (out / "report.md").write_text(render_split(rep), encoding="utf-8")

    for dn, sec in sr["sva"].items():
        if designs and dn not in designs:
            continue
        d = load_design(ROOT / "designs" / dn)
        ports, params = elaborate_ports(d)
        rows = []
        for e in sec["samples"]:
            g = e["gen"]
            if e.get("route", "plain") != "plain" or g["status"] != "OK" or not g.get("props_file"):
                continue
            rd = Path(g["run_dir"])
            hl: list = []
            ok, _bad = _gate(_read_items(rd / "gated.props"), ports, params, grammar, hl)
            by_name = {p.name: (p, it) for p, it in ok}
            failed = [by_name[n] for n in g.get("golden_failed", []) if n in by_name]
            tag = f"{safe_name(e['model'])}_s{e['sample']}"
            if failed:
                sp = split_failed(d, failed, out / "runs" / dn / tag, helpers=hl)
            else:
                sp = {"kept": [], "split_from": {}, "tried": 0, "kept_n": 0, "unsplittable": []}
            base_items = _gate(_read_items(Path(g["props_file"])), ports, params, grammar, [])[0]
            split_file = out / "props" / f"{dn}__{tag}_split.props"
            split_file.parent.mkdir(parents=True, exist_ok=True)
            _write_props(
                split_file,
                list(base_items) + list(sp["kept"]),
                f"{e['model']} (sample {e['sample']}) + term splitting",
                hl,
            )
            rec = {
                "design": dn,
                "model": e["model"],
                "sample": int(e["sample"]),
                "props_file": g["props_file"],
                "split_file": str(split_file),
                "golden_failed": len(g.get("golden_failed", [])),
                "split": {k: v for k, v in sp.items() if k != "kept"},
                "kept_parts": [q.name for q, _ in sp["kept"]],
            }
            rows.append(rec)
            rep["samples"].append(rec)
            save()
        if not rows:
            continue
        det = {}
        for r in rows:
            det[f"{r['model']}::s{r['sample']}"] = Path(r["props_file"]).read_text(encoding="utf-8")
            det[f"{r['model']}::s{r['sample']}+split"] = Path(r["split_file"]).read_text(encoding="utf-8")
        entry = {"heldout_seal": load_manifest(d)["heldout_seal"]}
        for sp_name, tagname in ((HELDOUT, "heldout"), (DEV, "dev")):
            km = run_kill_matrix(d, det, split=sp_name, label=f"split_{tagname}", full_attribution=False)
            entry[f"kill_matrix_{tagname}"] = km["run_dir"]
            summ = km["summary"][sp_name]
            for r in rows:
                for col, key in (
                    (f"{r['model']}::s{r['sample']}", "route_a"),
                    (f"{r['model']}::s{r['sample']}+split", "split"),
                ):
                    r[f"{tagname}_{key}"] = summ[col]
                    if tagname == "heldout":  # per-mutant attribution, for the mutants the reviewer named
                        named = {}
                        for row in km["rows"]:
                            c = row["detectors"][col]
                            named[row["id"]] = {"outcome": c["outcome"], "killed_by": c.get("killed_by", [])}
                        r.setdefault("mutants", {})[key] = named
        rep["designs"][dn] = entry
        save()
    save()
    return out


def render_split(rep: dict) -> str:
    L = [
        f"# Term splitting: {rep['arm']}",
        "",
        f"Source `results/{rep['source']}` (grammar {rep['grammar']}). Offline: the model's answers are unchanged; only the asserts that "
        f"FAILED the golden check were split into one property per consequent term and the proven, non-vacuous parts kept. "
        f"Kill-mode PDR limit {rep['kill_limit_s']} s. Scores are on the sealed HELD-OUT mutants (dev next to them).",
        "",
        "| Design | Model | Sample | Route A held-out | + split held-out | Route A dev | + split dev | Failed props | Failed props with >= 1 kept part | Parts tried / kept |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]

    def f(x):
        return fmt_rate(x["killed"], x["valid"]) if x else "-"

    for r in rep["samples"]:
        sf = r["split"].get("split_from", {})
        L.append(
            f"| {r['design']} | {r['model']} | s{r['sample']} | {f(r.get('heldout_route_a'))} | {f(r.get('heldout_split'))} | "
            f"{f(r.get('dev_route_a'))} | {f(r.get('dev_split'))} | {r['golden_failed']} | "
            f"{sum(1 for v in sf.values() if v)} | {r['split'].get('tried', 0)} / {r['split'].get('kept_n', 0)} |"
        )
    L += [
        "",
        "Samples share the same mutants, so pooled intervals are too narrow. Each part is implied by its original property.",
        "",
    ]
    for dn in sorted({r["design"] for r in rep["samples"]}):
        pool = {}
        for key in ("route_a", "split"):
            xs = [r.get(f"heldout_{key}") for r in rep["samples"] if r["design"] == dn and r.get(f"heldout_{key}")]
            pool[key] = (sum(x["killed"] for x in xs), sum(x["valid"] for x in xs))
        L.append(f"- {dn} pooled held-out: route A {fmt_rate(*pool['route_a'])}; + split {fmt_rate(*pool['split'])}")
    L += [
        "",
        "### Named held-out mutants (uart_tx data-bit mutants; arbiter line-34 mutants): route A / with split (killing parts)",
        "",
    ]
    for r in rep["samples"]:
        m = r.get("mutants")
        if not m:
            continue
        ids = DATA_BIT_MUTANTS if r["design"] == "uart_tx" else [i for i in m["route_a"] if i.endswith("_L34")]
        cells = []
        for i in ids:
            a, s = m["route_a"].get(i, {}), m["split"].get(i, {})
            by = [b for b in s.get("killed_by", []) if "__t" in b]
            cells.append(
                f"{i}: {'K' if a.get('outcome') == 'KILLED' else '-'}/{'K' if s.get('outcome') == 'KILLED' else '-'}"
                + (f" ({', '.join(by)})" if by and a.get("outcome") != "KILLED" else "")
            )
        L.append(f"- {r['design']} {r['model']} s{r['sample']}: " + "; ".join(cells))
    return "\n".join(L) + "\n"
