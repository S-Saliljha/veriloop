"""Reference semantics for the SVA subset, written directly in Python.

This is the *independent oracle* for the monitor compiler.  It does not share
code with ``compile_monitor``: it reads the definition of the subset (see the
docstring of ``sva_subset``) and evaluates a property over a recorded trace.

The differential test drives the same random trace into the compiled monitor
(in Icarus) and into this evaluator, and requires identical failure cycles.
If the compiler mistranslates a delay, an implication or a sampled function,
the two disagree.

Leaves are supplied as Python callables ``f(trace, edge) -> bool`` because this
module does not parse SystemVerilog expressions; the test builds each leaf
twice, once as SV text and once as a callable.  That includes boolean logical
implication ``(a -> b)`` = ``not a or b`` and equivalence ``(a <-> b)`` =
``bool(a) == bool(b)``, whose translation the compiler does itself.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

Leaf = Callable[[list[dict], int], bool]


@dataclass
class RefTerm:
    fn: Leaf
    offset: int
    lookback: int          # deepest $past/$rose/... inside this leaf


@dataclass
class RefProperty:
    antecedent: list[RefTerm]
    consequent: list[RefTerm]       # empty for a plain sequence
    implication: bool
    disable: Callable[[dict], bool]

    @property
    def length(self) -> int:
        return max(t.offset for t in self.antecedent + self.consequent)

    @property
    def window(self) -> int:
        L = self.length
        return max((L - t.offset) + t.lookback for t in self.antecedent + self.consequent)


def failing_edges(prop: RefProperty, trace: list[dict]) -> list[int]:
    """Edges at which an attempt is judged and fails.

    An attempt judged at edge T started at T-L.  It is judged only if the
    disable condition is false at every edge from T-window to T.
    """
    L, H = prop.length, prop.window
    out = []
    for T in range(len(trace)):
        if T - H < 0:
            continue
        if any(prop.disable(trace[e]) for e in range(T - H, T + 1)):
            continue
        ant = all(t.fn(trace, T - (L - t.offset)) for t in prop.antecedent)
        if prop.implication:
            ok = (not ant) or all(t.fn(trace, T - (L - t.offset)) for t in prop.consequent)
        else:
            ok = ant
        if not ok:
            out.append(T)
    return out
