"""Run a properties file through the same gate the model's replies go through (grammar v5).

Usage (from the repository root, as a module, so that ``veriloop`` can be imported):
    python -m examples.gate_check <design folder> <props file>
Prints each item as ACCEPTED or REJECTED with the gate's reason. Offline: no API, no simulator, no formal tool.
"""

import sys
from pathlib import Path

from veriloop.design import elaborate_ports, load_design
from veriloop.gen_sva import _gate, _safe_split


def main(design_dir: str, props_file: str) -> int:
    design = load_design(design_dir)
    ports, params = elaborate_ports(design)
    helpers: list = []  # accepted helper registers are collected here, as in a real generation
    accepted, rejected = _gate(_safe_split(Path(props_file).read_text(encoding="utf-8")), ports, params, "v5", helpers)
    for h, _ in helpers:
        print(f"ACCEPTED helper {h.name}")
    for p, _ in accepted:
        print(f"ACCEPTED {p.name}")
    for text, reason in rejected:
        print(f"REJECTED {text.split(':')[0].strip()}: {reason}")
    print(f"{len(accepted)} accepted, {len(helpers)} helper(s), {len(rejected)} rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
