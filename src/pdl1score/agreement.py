"""Agreement between readers, on categories and on cells."""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree


def tps_category(value: float) -> int:
    """0: below 1%. 1: 1 to 49%. 2: 50% and above."""
    return int(value >= 1) + int(value >= 50)


def cohen_kappa(a, b) -> float:
    """Unweighted Cohen kappa. NaN when both readers use one and the same category throughout."""
    a, b = np.asarray(a), np.asarray(b)
    if len(a) != len(b) or len(a) == 0:
        raise ValueError("need two equally long, non-empty lists")
    observed = np.mean(a == b)
    expected = sum(np.mean(a == k) * np.mean(b == k) for k in np.union1d(a, b))
    return float("nan") if expected == 1 else float((observed - expected) / (1 - expected))


def match_points(ref_xy, pred_xy, radius: float) -> list[tuple[int, int]]:
    """One-to-one matches between two point sets, closest pairs first, no pair farther than radius."""
    ref_xy, pred_xy = np.asarray(ref_xy, float).reshape(-1, 2), np.asarray(pred_xy, float).reshape(-1, 2)
    if len(ref_xy) == 0 or len(pred_xy) == 0:
        return []
    near = cKDTree(pred_xy).query_ball_point(ref_xy, radius)
    pairs = [(i, j) for i, js in enumerate(near) for j in js]
    pairs.sort(key=lambda ij: float(np.hypot(*(ref_xy[ij[0]] - pred_xy[ij[1]]))))
    used_r, used_p, out = set(), set(), []
    for i, j in pairs:
        if i not in used_r and j not in used_p:
            used_r.add(i)
            used_p.add(j)
            out.append((i, j))
    return out


def detection_counts(ref_xy, ref_cls, pred_xy, pred_cls, radius: float, n_classes: int) -> np.ndarray:
    """Per class [true positives, false positives, false negatives]. A hit needs the right class too."""
    ref_cls, pred_cls = np.asarray(ref_cls, int), np.asarray(pred_cls, int)
    out = np.zeros((n_classes, 3), dtype=int)
    tp = np.zeros(n_classes, dtype=int)
    for i, j in match_points(ref_xy, pred_xy, radius):
        if ref_cls[i] == pred_cls[j]:
            tp[ref_cls[i]] += 1
    out[:, 0] = tp
    out[:, 1] = np.bincount(pred_cls, minlength=n_classes)[:n_classes] - tp
    out[:, 2] = np.bincount(ref_cls, minlength=n_classes)[:n_classes] - tp
    return out


def f1(tp: float, fp: float, fn: float) -> float:
    d = 2 * tp + fp + fn
    return float("nan") if d == 0 else 2 * tp / d
