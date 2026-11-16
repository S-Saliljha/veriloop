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

from dataclasses import dataclass, field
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
    # grammar v5 ranged delay: one term list per choice of delays; the consequent holds if ANY branch holds.
    # When non-empty, `consequent` is empty.
    alternatives: list = field(default_factory=list)

    @property
    def all_terms(self) -> list[RefTerm]:
        return self.antecedent + self.consequent + [t for br in self.alternatives for t in br]

    @property
    def length(self) -> int:
        return max(t.offset for t in self.all_terms)

    @property
    def window(self) -> int:
        L = self.length
        return max((L - t.offset) + t.lookback for t in self.all_terms)


def with_helpers(trace: list[dict], helpers: list[tuple]) -> list[dict]:
    """Add helper-register values to a copy of the trace (grammar v5, step C).

    ``helpers`` is a list of ``(name, expr_fn, cond_fn, width)`` where the callables take one trace entry.
    Definition: vals[0] = 0 and vals[e] = expr(trace[e-1]) if cond(trace[e-1]) else vals[e-1], truncated to
    ``width`` bits.  So a property reading NAME at edge e sees the value captured at the most recent EARLIER
    edge where COND held (the register ignores reset and disable).
    """
    out = [dict(row) for row in trace]
    for name, expr_fn, cond_fn, width in helpers:
        mask = (1 << width) - 1
        val = 0
        for e in range(len(trace)):
            out[e][name] = val
            if cond_fn(trace[e]):
                val = expr_fn(trace[e]) & mask
    return out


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
        if prop.implication and prop.alternatives:
            ok = (not ant) or any(all(t.fn(trace, T - (L - t.offset)) for t in br) for br in prop.alternatives)
        elif prop.implication:
            ok = (not ant) or all(t.fn(trace, T - (L - t.offset)) for t in prop.consequent)
        else:
            ok = ant
        if not ok:
            out.append(T)
    return out
