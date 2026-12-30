"""What happens when a reader counts some of the cells instead of all of them.

Three ways to count n tumour cells on a real cell map:
  random    any n tumour cells of the region (the textbook assumption)
  patch     the n tumour cells nearest to one spot (what a reader does in one field of view)
  patches   k spots with n/k tumour cells each (spread-out counting)
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree


def patch_counts(xy: np.ndarray, positive: np.ndarray, n: int, draws: int, rng: np.random.Generator,
                 patches: int = 1) -> np.ndarray:
    """Positive cells among n tumour cells taken from ``patches`` compact groups. One value per draw.

    With several patches a cell can be reached from two spots; it is then counted twice, which
    slightly overstates the variance of spread-out counting (the conservative direction).
    """
    if n % patches:
        raise ValueError("n must be divisible by patches")
    k = n // patches
    if n > len(xy):
        raise ValueError("cannot count more cells than the region holds")
    seeds = rng.integers(len(xy), size=(draws, patches))
    _, idx = cKDTree(xy).query(xy[seeds.ravel()], k=k)
    hits = positive[idx.reshape(draws, patches * k)]
    return hits.sum(axis=1)


def random_counts(positive: np.ndarray, n: int, draws: int, rng: np.random.Generator) -> np.ndarray:
    """Positive cells among n tumour cells drawn at random without replacement."""
    good = int(np.sum(positive))
    return rng.hypergeometric(good, len(positive) - good, n, size=draws)


def design_effect(counts: np.ndarray, n: int, true_fraction: float) -> float:
    """Mean squared error of the counted fraction around the region's true value, relative to
    independent sampling. 1 means the count is as good as a random one."""
    base = true_fraction * (1 - true_fraction) / n
    if base == 0:
        return float("nan")
    return float(np.mean((counts / n - true_fraction) ** 2) / base)
