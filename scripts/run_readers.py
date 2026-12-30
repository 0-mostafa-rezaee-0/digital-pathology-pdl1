"""Do three trained readers, and the dataset authors' own model, agree on TPS?

21 test patients, 98 small regions, three readers per region. TPS is pooled per patient. Writes
results/readers.json.
"""

from collections import defaultdict
from itertools import combinations

import numpy as np
from _common import IGNITE, r, save

from pdl1score.agreement import cohen_kappa, detection_counts, f1, tps_category
from pdl1score.ignite import UM_PER_PX, Region, load_reader_regions, load_regions, pool_by_patient

RADIUS_UM = 10  # the dataset paper's matching distance for this task


def authors_model(regions: dict[str, Region]) -> dict[str, Region]:
    """Predictions published with the dataset, cut to the annotated box."""
    out = {}
    for name, g in regions.items():
        a = np.load(IGNITE / f"inference/pdl1/pdl1/{name}.npy", allow_pickle=False)
        x0, y0, x1, y1 = g.box_px
        if len(a):
            a = a[(a[:, 0] >= x0) & (a[:, 0] <= x1) & (a[:, 1] >= y0) & (a[:, 1] <= y1)]
        out[name] = Region(**{**g.__dict__, "xy_um": a[:, :2] * UM_PER_PX, "cls": a[:, 2].astype(int)})
    return out


def compare(a: dict[str, Region], b: dict[str, Region]) -> dict:
    """b against a on the regions both have: cell F1 per class and patient-level TPS."""
    names = sorted(set(a) & set(b))
    n = sum(detection_counts(a[k].xy_um, a[k].cls, b[k].xy_um, b[k].cls, RADIUS_UM, 3) for k in names)
    pa, pb = pool_by_patient(a[k] for k in names), pool_by_patient(b[k] for k in names)
    ids = [p for p in pa if pa[p][1] and pb[p][1]]
    ta, tb = (np.array([100 * q[p][0] / q[p][1] for p in ids]) for q in (pa, pb))
    ca, cb = [tps_category(v) for v in ta], [tps_category(v) for v in tb]
    return {"patients": len(ids), "f1_negative": r(f1(*n[0])), "f1_positive": r(f1(*n[1])), "f1_non_tumour": r(f1(*n[2])),
            "mean_f1": r(np.mean([f1(*x) for x in n])),
            "mean_abs_tps_difference": r(np.mean(np.abs(ta - tb)), 1), "max_abs_tps_difference": r(np.max(np.abs(ta - tb)), 1),
            "same_category": int(sum(x == y for x, y in zip(ca, cb))), "kappa": r(cohen_kappa(ca, cb), 2)}


if __name__ == "__main__":
    readers = load_reader_regions(IGNITE)
    canon = {g.name: g for g in load_regions(IGNITE) if g.split == "test"}
    model = authors_model(canon)
    out = {"radius_um": RADIUS_UM, "reader_pairs": {}, "authors_model_vs_reader": {}, "patients": []}
    for team in (("P1", "P2", "P3"), ("P4", "P5", "P6")):
        for x, y in combinations(team, 2):
            out["reader_pairs"][f"{x}-{y}"] = compare(readers[x], readers[y])
        for x in team:
            out["authors_model_vs_reader"][x] = compare(readers[x], model)
    by = defaultdict(dict)
    for who, regs in [*readers.items(), ("model", model)]:
        for p, (a, b) in pool_by_patient(regs.values()).items():
            by[p][who] = (a, b)
    split1 = split50 = split_any = 0
    for p in sorted(by):
        v = {w: r(100 * a / b, 1) if b else None for w, (a, b) in by[p].items()}
        human = [v[w] for w in v if w != "model" and v[w] is not None]
        cats = {tps_category(x) for x in human}
        split1 += len({x >= 1 for x in human}) > 1
        split50 += len({x >= 50 for x in human}) > 1
        split_any += len(cats) > 1
        out["patients"].append({"patient": p, "tps": v, "tumour_cells": {w: b for w, (a, b) in by[p].items()},
                                "readers_split": len(cats) > 1})
    out["summary"] = {"patients": len(by), "readers_split_at_1": split1, "readers_split_at_50": split50, "readers_split_any": split_any,
                      "median_reader_range": r(np.median([max(h) - min(h) for q in out["patients"]
                                                          if (h := [x for w, x in q["tps"].items() if w != "model" and x is not None])]), 1)}
    save("readers.json", out)
    print(out["summary"])
    for k in ("reader_pairs", "authors_model_vs_reader"):
        for q, v in out[k].items():
            print(q, v)
    for q in out["patients"]:
        print(q["patient"], q["tps"], q["tumour_cells"])
