"""How many tumour cells must be counted? Measured on real cell maps from IGNITE.

For each region with enough tumour cells, count n of them many times, once at random and once in
compact patches, and compare with the TPS of the whole region. Writes results/counting.json.

The cell labels of the large training regions were made by drawing outlines round groups of alike
cells, which can make neighbours look more alike than they are. The test regions were labelled one
cell at a time, so the same measurement there (at a small n) is a check on that.
"""

import numpy as np
import tifffile
from _common import IGNITE, PANM, r, save
from scipy.spatial import cKDTree

from pdl1score import Counts, cps_interval
from pdl1score.cells import IMMUNE, TUMOUR
from pdl1score.ignite import POS, load_reader_regions, load_regions
from pdl1score.intervals import cells_needed, wilson
from pdl1score.panm import cell_types, gold_calls, load_table
from pdl1score.sampling import design_effect, patch_counts, random_counts

DRAWS = 4000
rng = np.random.default_rng(20261229)
wl = {n: np.array([wilson(k, n) for k in range(n + 1)]) * 100 for n in (20, 50, 100, 200, 400)}


def region_stats(xy, pos, n, plans=(1, 5)):
    """Error, interval coverage and wrong-side rate for each way of counting n cells."""
    p = float(pos.mean())
    out = {}
    for plan in ("random", *plans):
        k = random_counts(pos, n, DRAWS, rng) if plan == "random" else patch_counts(xy, pos, n, DRAWS, rng, plan)
        ci = wl[n][k]
        got = 100 * k / n
        out[str(plan)] = {
            "deff": design_effect(k, n, p),
            "coverage": float(np.mean((ci[:, 0] <= 100 * p) & (100 * p <= ci[:, 1]))),
            "abs_error": float(np.mean(np.abs(got - 100 * p))),
            "wrong_1": float(np.mean((got >= 1) != (100 * p >= 1))),
            "wrong_50": float(np.mean((got >= 50) != (100 * p >= 50))),
            "sure_but_wrong_50": float(np.mean(((ci[:, 0] >= 50) & (100 * p < 50)) | ((ci[:, 1] < 50) & (100 * p >= 50)))),
            "sure_but_wrong_1": float(np.mean(((ci[:, 0] >= 1) & (100 * p < 1)) | ((ci[:, 1] < 1) & (100 * p >= 1)))),
        }
    return out


def centres(f):
    """Cell centres in pixels, from the published mask."""
    base = PANM / "gold_standard_labelled" / f.dataset / "masks"
    m = tifffile.imread(next(q for q in base.iterdir() if q.name.startswith(f.key.split("-")[1]))).astype(np.int64)
    n = np.maximum(np.bincount(m.ravel()), 1)
    yy, xx = np.indices(m.shape)
    return np.stack([np.bincount(m.ravel(), v.ravel()) / n for v in (xx, yy)], 1)[f.cell_id]


def mean(v):
    return r(v.mean()) if len(v) else None


big = [g for g in load_regions(IGNITE) if g.split != "test"]
result = {"draws_per_region": DRAWS, "by_n": {}}
largest = {g.name for g in big if g.n_tumour >= 2000 and 5 <= 100 * g.n_pos / g.n_tumour <= 95}
matched = {}      # the same few large regions at every n
for n in (50, 100, 200, 400):
    # A patch of n cells must be a small part of the region, or there is nothing left to miss.
    use = [g for g in big if g.n_tumour >= 5 * n and 0 < g.n_pos < g.n_tumour]
    per = [region_stats(g.xy_um[g.tumour], g.cls[g.tumour] == POS, n) for g in use]
    tps = np.array([100 * g.n_pos / g.n_tumour for g in use])
    entry = {"regions": len(use), "patients": len({g.patient for g in use}), "plans": {}}
    for plan in per[0]:
        g = lambda key, m=slice(None): np.array([x[plan][key] for x in per])[m]
        mid, near50 = (tps >= 5) & (tps <= 95), (tps >= 30) & (tps < 70)
        near1 = (tps >= 0.2) & (tps < 5)
        entry["plans"][plan] = {
            "median_deff": r(np.median(g("deff")), 2), "iqr_deff": [r(v, 2) for v in np.percentile(g("deff"), [25, 75])],
            "mean_coverage": r(g("coverage").mean()),
            "mean_coverage_patients_equal": r(np.mean([g("coverage")[[u.patient == q for u in use]].mean()
                                                       for q in {u.patient for u in use}])),
            "tps5to95": {"regions": int(mid.sum()), "patients": len({u.patient for u, q in zip(use, mid) if q}), "median_deff": r(np.median(g("deff", mid)), 2),
                         "mean_coverage": r(g("coverage", mid).mean()), "mean_abs_error": r(g("abs_error", mid).mean(), 2)},
            "tps30to70": {"regions": int(near50.sum()), "wrong_side_of_50": mean(g("wrong_50", near50)),
                          "interval_clears_50_on_wrong_side": mean(g("sure_but_wrong_50", near50))},
            "tps0.2to5": {"regions": int(near1.sum()), "wrong_side_of_1": r(g("wrong_1", near1).mean()),
                          "interval_clears_1_on_wrong_side": r(g("sure_but_wrong_1", near1).mean())},
        }
    result["by_n"][n] = entry
    same = [x for g, x in zip(use, per) if g.name in largest]
    matched[n] = {plan: r(np.mean([x[plan]["coverage"] for x in same])) for plan in per[0]}
    print(n, entry["regions"], entry["patients"])
    for plan, v in entry["plans"].items():
        print("  ", plan, v)

result["same_large_regions"] = {"regions": len(largest), "patients": len({g.patient for g in big if g.name in largest}), "coverage": matched}
print(result["same_large_regions"])

# Check on cells labelled one by one: 20 cells in regions with at least 60 tumour cells.
readers = load_reader_regions(IGNITE)
check = {"n": 20, "min_tumour_cells": 60}
def small(regs, name):
    use = [g for g in regs if g.n_tumour >= 60 and 0.05 <= g.n_pos / g.n_tumour <= 0.95]
    d = [region_stats(g.xy_um[g.tumour], g.cls[g.tumour] == POS, 20, (1,))["1"] for g in use]
    check[name] = {"region_readings": len(use), "patients": len({g.patient for g in use}), "median_deff": r(np.median([x["deff"] for x in d]), 2),
                   "mean_coverage": r(np.mean([x["coverage"] for x in d]))}
small([g for q in readers.values() for g in q.values()], "test_regions_cell_by_cell_all_readers")

# The same measurement in windows of the large regions cut to the size of a test region (150 um).
cut = []
for g in big:
    if not 0 < g.n_pos < g.n_tumour:
        continue
    xy, pos = g.xy_um[g.tumour], g.cls[g.tumour] == POS
    for c in xy[rng.integers(len(xy), size=6)]:
        m = np.all(np.abs(xy - c) <= 75, axis=1)
        if m.sum() >= 60 and 0.05 <= pos[m].mean() <= 0.95:
            cut.append(region_stats(xy[m], pos[m], 20, (1,))["1"])
check["training_windows_outlined_groups"] = {
    "windows": len(cut), "median_deff": r(np.median([x["deff"] for x in cut]), 2),
    "mean_coverage": r(np.mean([x["coverage"] for x in cut]))}
result["label_style_check"] = check
print(check)

# The same question for CPS, on the six expert-labelled multiplex fields: take the n tumour cells
# nearest to a spot and every stained immune cell inside that circle.
cps_rows = []
for f in load_table(PANM / "gt_pred_ie_consolidated.csv"):
    calls = gold_calls(f)
    kind, stained = cell_types(f, calls), calls["PD-L1"]
    xy = centres(f)
    T, S = kind == TUMOUR, (kind == IMMUNE) & stained
    a, b, t = int((T & stained).sum()), int(S.sum()), int(T.sum())
    truth = 100 * (a + b) / t
    row = {"field": f.key, "tumour_cells": t, "cps": r(truth, 2), "n": {}}
    for n in (100, 200):
        if t < 5 * n:
            continue
        seeds = xy[T][rng.integers(t, size=1500)]
        dist, idx = cKDTree(xy[T]).query(seeds, k=n)
        near = {"one_spot": (stained[T][idx].sum(1), cKDTree(xy[S]).query_ball_point(seeds, dist[:, -1], return_length=True)),
                "scattered": (rng.hypergeometric(a, t - a, n, 1500), rng.binomial(b, n / t, 1500))}
        row["n"][n] = {}
        for plan, (x, y) in near.items():
            ci = np.array([cps_interval(Counts(int(u), int(n - u), int(v)), capped=False) for u, v in zip(x, y)])
            got = 100 * (x + y) / n
            row["n"][n][plan] = {"coverage": r(np.mean((ci[:, 0] <= truth) & (truth <= ci[:, 1]))),
                                 "median_count": r(np.median(got), 1), "p5_p95": [r(v, 1) for v in np.percentile(got, [5, 95])],
                                 "wrong_side_of_1": r(np.mean((got >= 1) != (truth >= 1)))}
    cps_rows.append(row)
    print(row)
result["cps_fields"] = cps_rows

# Independent cells needed to clear a cut-off with 90% probability (exact, no data).
result["cells_needed_independent"] = [
    {"true_tps": p, "cutoff": c, "cells": cells_needed(p, c)}
    for c, ps in ((1, (0, 0.2, 0.5, 2, 3, 5, 10)), (50, (30, 40, 45, 55, 60, 70, 80))) for p in ps]
result["zero_stained_cells_upper_limit"] = [{"cells": n, "upper_95": r(100 * wilson(0, n)[1], 2)} for n in (50, 100, 200, 381, 400, 1000)]
save("counting.json", result)
