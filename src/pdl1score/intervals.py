"""Confidence intervals for TPS and CPS, and what clustering does to them.

TPS is a plain proportion, so the Wilson interval fits. CPS is a proportion plus a ratio (stained
immune cells per tumour cell), so its interval joins two single intervals with the MOVER rule.

Both assume cells were counted independently. Cells next to each other are alike, so a count taken
in one patch carries less information than its size suggests. ``deff`` (design effect) corrects for
that: 200 clustered cells with deff 4 are worth 50 independent ones.
"""

from __future__ import annotations

import math

from .cells import Counts

Z95 = 1.959963984540054


def wilson(successes: float, n: float, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for a proportion, as fractions. Accepts non-integer effective counts."""
    if n <= 0:
        return 0.0, 1.0
    if not 0 <= successes <= n:
        raise ValueError("successes must lie between 0 and n")
    p = successes / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z / d * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    lo = 0.0 if successes == 0 else max(0.0, mid - half)
    hi = 1.0 if successes == n else min(1.0, mid + half)
    return lo, hi


def tps_interval(c: Counts, z: float = Z95, deff: float = 1.0) -> tuple[float, float] | None:
    """95% interval for TPS, in percent."""
    if c.tumour == 0:
        return None
    if deff < 1:
        raise ValueError("deff must be at least 1")
    lo, hi = wilson(c.tumour_pos / deff, c.tumour / deff, z)
    return 100 * lo, 100 * hi


def _immune_ratio_interval(immune_pos: float, tumour: float, z: float) -> tuple[float, float]:
    """Interval for stained immune cells per tumour cell, by turning the ratio r into the share
    r / (1 + r) of (stained immune + tumour) cells, which is a proportion again."""
    lo, hi = wilson(immune_pos, immune_pos + tumour, z)
    return lo / (1 - lo), (math.inf if hi >= 1 else hi / (1 - hi))


def cps_interval(c: Counts, z: float = Z95, deff: float = 1.0, capped: bool = True) -> tuple[float, float] | None:
    """95% interval for CPS (0 to 100 when capped).

    MOVER: the distance from the estimate to each limit is the root sum of squares of the two
    distances for the parts. See docs/sources.md (zou-donner).
    """
    if c.tumour == 0:
        return None
    if deff < 1:
        raise ValueError("deff must be at least 1")
    t, a, b = c.tumour / deff, c.tumour_pos / deff, c.immune_pos / deff
    p, r = a / t, b / t
    p_lo, p_hi = wilson(a, t, z)
    r_lo, r_hi = _immune_ratio_interval(b, t, z)
    lo = 100 * (p + r - math.hypot(p - p_lo, r - r_lo))
    hi = 100 * (p + r + math.hypot(p_hi - p, r_hi - r))
    lo = max(0.0, lo)
    return (min(lo, 100.0), min(hi, 100.0)) if capped else (lo, hi)


def side_of_cutoff(interval: tuple[float, float] | None, cutoff: float) -> str:
    """'above', 'below' or 'undecided', given an interval and a cut-off that counts as positive."""
    if interval is None:
        return "undecided"
    lo, hi = interval
    if lo >= cutoff:
        return "above"
    if hi < cutoff:
        return "below"
    return "undecided"


def cells_needed(true_percent: float, cutoff_percent: float, power: float = 0.9, z: float = Z95,
                 deff: float = 1.0, max_n: int = 200_000) -> int | None:
    """Fewest tumour cells to count so that the TPS interval clears the cut-off with probability
    ``power``, for a tumour whose real TPS is ``true_percent``. Exact binomial, no simulation.
    None when more than ``max_n`` would be needed (always so when the truth sits on the cut-off)."""
    from scipy.stats import binom

    p, c = true_percent / 100, cutoff_percent / 100
    if p == c:
        return None

    def chance(n: int) -> float:
        # Smallest / largest count whose Wilson interval lies wholly on the true side.
        if p > c:
            k_lo, k_hi = 0, n + 1
            while k_lo < k_hi:
                k = (k_lo + k_hi) // 2
                if k <= n and wilson(k, n, z)[0] < c:
                    k_lo = k + 1
                else:
                    k_hi = k
            return float(binom.sf(k_lo - 1, n, p)) if k_lo <= n else 0.0
        k_lo, k_hi = -1, n
        while k_lo < k_hi:
            k = (k_lo + k_hi + 1) // 2
            if wilson(k, n, z)[1] < c:
                k_lo = k
            else:
                k_hi = k - 1
        return float(binom.cdf(k_lo, n, p)) if k_lo >= 0 else 0.0

    lo, hi = 1, 1
    while chance(hi) < power:
        lo, hi = hi, hi * 2
        if hi > max_n:
            return None
    # The chance is saw-toothed in n, so after bisection step on until it holds for 25 sizes in a row.
    while lo < hi:
        mid = (lo + hi) // 2
        if chance(mid) >= power:
            hi = mid
        else:
            lo = mid + 1
    n = lo
    while True:
        bad = next((m for m in range(n + 25, n - 1, -1) if chance(m) < power), None)
        if bad is None:
            return math.ceil(n * deff)
        n = bad + 1
