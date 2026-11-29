"""Small-sample statistics for detection rates."""

from __future__ import annotations

import math


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for k successes out of n trials.

    With small n (tens of mutants), the plain "k/n plus or minus" interval is
    badly wrong near 0% and 100%.  Wilson's interval stays inside [0, 1] and
    is honest about uncertainty: 8/8 gives roughly 68%-100%, not "100%".
    """
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def fmt_rate(k: int, n: int) -> str:
    if n == 0:
        return "n/a (0 mutants)"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}% [95% CI {100 * lo:.0f}-{100 * hi:.0f}%]"
