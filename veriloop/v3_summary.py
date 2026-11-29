"""R3: the v3 SVA summary (V3_SPEC R3).  Offline: reads finished folders only, no API, no new judging.

Inputs: the two ``route-d`` folders (one per model; they pool the E2 and E2more samples under one numbering and hold
route A, route D and route D + split in one held-out kill matrix per design) and the ``rescore --split-terms`` folders of
the same source campaigns (they hold route A + split).  Route A is the headline; the others are reported next to it.

Per (design, model) it reports, over the n samples: each sample's held-out kills, the mean per sample, the POOLED
count (sum over samples), and the UNION OF k (a mutant counts if any sample's properties kill it; sound because every kept
property is proven on the reference), for route A, A + split, D, D + split.  Then the dev-split behaviour indicators with
Wilson intervals, requirement coverage, golden failures and gate drops per sample (route A and route D), infrastructure
and spend.  Pooled and union intervals are too narrow: the samples share the same mutants.
"""

from __future__ import annotations

import json
from pathlib import Path

from .audit import _results_dir
from .evidence import write_json
from .indicators import INDICATORS, folder_indicators
from .stats import fmt_rate
from .union import _summary

VARIANTS = [
    ("route_a", "Route A"),
    ("route_a_split", "Route A + split"),
    ("examples", "Route D"),
    ("examples_split", "Route D + split"),
]


def _load(p) -> dict:
    return json.loads((Path(p) / "results.json").read_text(encoding="utf-8"))


def _matrix(path) -> list[dict]:
    return json.loads((Path(path) / "kill_matrix.json").read_text(encoding="utf-8"))["rows"]


def build(routed: list[Path], splits: list[Path]) -> dict:
    split_by = {}  # (source folder, design, model, source sample) -> killed mutant ids of route A + split
    for sp in map(Path, splits):
        r = _load(sp)
        for s in r["samples"]:
            if s.get("mutants"):
                split_by[(r["source"], s["design"], s["model"], int(s["sample"]))] = {
                    i for i, v in s["mutants"]["split"].items() if v["outcome"] == "KILLED"
                }
    rep = {
        "routed": [Path(p).name for p in routed],
        "splits": [Path(p).name for p in splits],
        "designs": {},
        "spend": {},
        "indicators": [],
    }
    src_cache = {}
    for rd in map(Path, routed):
        r = _load(rd)
        rep["spend"][rd.name] = {"before": r.get("spend_usd_before"), "after": r.get("spend_usd")}
        rep["indicators"] += folder_indicators(rd)
        for dn, entry in r["designs"].items():
            rows = [
                x for x in _matrix(entry["kill_matrix_heldout"]) if x["detectors"]["ref_props"]["outcome"] != "INVALID"
            ]
            n = len(rows)
            alias = entry.get("aliases", {})
            for s in (x for x in r["samples"] if x["design"] == dn):
                m, k = s["model"], int(s["sample"])
                src = s["source"]
                if src not in src_cache:
                    src_cache[src] = _load(Path(rd).parent / src)
                gen = next(
                    (
                        e["gen"]
                        for e in src_cache[src]["sva"][dn]["samples"]
                        if e["model"] == m
                        and int(e["sample"]) == int(s["source_sample"])
                        and e.get("route", "plain") == "plain"
                    ),
                    {},
                )
                kills = {}
                for v, suffix in (("route_a", ""), ("examples", "+examples"), ("examples_split", "+examples_split")):
                    key = f"{m}::s{k}{suffix}"
                    key = alias.get(key, key)
                    kills[v] = {x["id"] for x in rows if x["detectors"][key]["outcome"] == "KILLED"}
                    got = s[f"heldout_{v}"]
                    if got["killed"] != len(kills[v]) or got["valid"] != n:
                        raise ValueError(
                            f"{dn} {m} s{k} {v}: matrix {len(kills[v])}/{n} vs record {got['killed']}/{got['valid']}"
                        )
                sk = split_by.get((src.replace("results/", ""), dn, m, int(s["source_sample"])))
                if sk is None:
                    raise ValueError(f"no split result for {src} {dn} {m} s{s['source_sample']}")
                kills["route_a_split"] = {x["id"] for x in rows if x["id"] in sk}
                rdd = s["route_d"]
                d = rep["designs"].setdefault(dn, {"valid": n, "models": {}})
                mm = d["models"].setdefault(m, {"samples": []})
                mm["samples"].append(
                    {
                        "sample": k,
                        "source": src,
                        "source_sample": int(s["source_sample"]),
                        "kills": {v: sorted(kills[v]) for v in kills},
                        "route_a": {
                            "proposed": gen.get("proposed"),
                            "gate_rejected_first": gen.get("gate_rejected_first"),
                            "gate_dropped": len(gen.get("gate_dropped") or []),
                            "golden_failed": len(gen.get("golden_failed") or []),
                            "kept_asserts": len(gen.get("kept_asserts") or []),
                            "uncovered": gen.get("uncovered_requirements", []),
                        },
                        "route_d": {
                            "golden_failed": len(rdd.get("golden_failed") or []),
                            "kept_asserts": len(rdd.get("kept_asserts") or []),
                            "uncovered": rdd.get("uncovered_requirements", []),
                            "infra_errors": len(rdd.get("infra_errors") or []),
                            "failed_an_example": len((rdd.get("rounds") or [{}])[0].get("failing", []))
                            if rdd.get("rounds")
                            else 0,
                        },
                    }
                )
    for dn, d in rep["designs"].items():
        for m, mm in d["models"].items():
            mm["samples"].sort(key=lambda x: x["sample"])
            mm["summary"] = {v: _summary([set(s["kills"][v]) for s in mm["samples"]], d["valid"]) for v, _ in VARIANTS}
    return rep


def render(rep: dict) -> str:
    L = [
        "# V3 SVA summary (R3): route A, route A + split, route D, route D + split",
        "",
        f"Sources: route-D folders {', '.join('`' + p + '`' for p in rep['routed'])}; split folders {', '.join('`' + p + '`' for p in rep['splits'])}. "
        "E2 and E2more samples are pooled under one numbering (same settings: grammar v5, spec_v2, whole mode, 20,000-token reply budget). "
        "Scores are on the sealed HELD-OUT mutants unless a section says dev. **Route A is the headline**; the other variants are reported next to it. "
        "Route D and the split use no reference information. Samples share the same mutants, so pooled and union intervals are **narrower than the "
        "real uncertainty**; a single sample is not a result. Infrastructure failures (a truncated reply) are not model failures: the sample is absent "
        "or the property stayed as it was.",
        "",
    ]
    for dn, d in rep["designs"].items():
        n = d["valid"]
        L += [f"## {dn} ({n} valid held-out mutants)", ""]
        for m, mm in d["models"].items():
            ss = mm["samples"]
            L += [
                f"### {m} (n = {len(ss)} samples: {', '.join('s' + str(s['sample']) for s in ss)})",
                "",
                f"| Variant | Per sample (killed of {n}) | Mean per sample | Pooled (sum over samples) | **Union of k** |",
                "|---|---|---|---|---|",
            ]
            for v, name in VARIANTS:
                sm = mm["summary"][v]
                each = ", ".join(f"{a}" for a, _ in sm["single"]["each"])
                tot = sum(a for a, _ in sm["single"]["each"])
                L.append(
                    f"| {name} | {each} | {100 * sm['single']['mean']:.0f}% | {fmt_rate(tot, n * len(ss))} | {fmt_rate(sm['all']['killed'], n)} |"
                )
            L += [
                "",
                "Per sample, gate and golden check (route A, then route D): proposed; gate-rejected on the first try; dropped at the gate; "
                "golden-failed asserts; kept asserts; requirements with no kept assert.",
                "",
                "| Sample | Proposed | Gate-rejected | Gate-dropped | Golden-failed A | Golden-failed D | Kept A | Kept D | Unchecked req. A | Unchecked req. D | Failed an example | Route-D infra |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|",
            ]
            for s in ss:
                a, b = s["route_a"], s["route_d"]
                L.append(
                    f"| s{s['sample']} | {a['proposed']} | {a['gate_rejected_first']} | {a['gate_dropped']} | {a['golden_failed']} | {b['golden_failed']} | "
                    f"{a['kept_asserts']} | {b['kept_asserts']} | {', '.join(a['uncovered']) or '-'} | {', '.join(b['uncovered']) or '-'} | "
                    f"{b['failed_an_example']} | {b['infra_errors']} |"
                )
            L.append("")
    L += [
        "## Behaviour indicators (dev split only; lists fixed before any sample was examined)",
        "",
        "Lists: " + "; ".join(f"{dn} / {nm}: {', '.join(ids)}" for dn, (nm, ids) in INDICATORS.items()),
        "",
        "| Design | Indicator | Model | Variant | Samples with indicator | Per sample |",
        "|---|---|---|---|---|---|",
    ]
    groups = {}
    for x in rep["indicators"]:
        groups.setdefault((x["design"], x["indicator"], x["model"], x["variant"]), []).append(x)
    order = {"route A": 0, "examples": 1, "examples_split": 2}
    for (dn, ind, mo, va), xs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][2], order.get(kv[0][3], 9))):
        xs.sort(key=lambda x: x["sample"])
        L.append(
            f"| {dn} | {ind} | {mo} | {va} | {fmt_rate(sum(x['captured'] for x in xs), len(xs))} | "
            + ", ".join("yes" if x["captured"] else "no" for x in xs)
            + " |"
        )
    L += ["", "## Spend (Cerebras ledger, tokens x price; NVIDIA is free) and infrastructure", ""]
    for k, v in rep["spend"].items():
        L.append(f"- `{k}`: before {v['before']}, after {v['after']}")
    return "\n".join(L) + "\n"


def run_summary(routed: list[Path], splits: list[Path]) -> Path:
    rep = build(routed, splits)
    out = _results_dir("v3_summary")
    write_json(out / "results.json", rep)
    (out / "report.md").write_text(render(rep), encoding="utf-8")
    return out
