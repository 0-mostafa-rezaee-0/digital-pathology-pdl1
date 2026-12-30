"""Score the small detector on the 21 test patients (never used for training or for the threshold).

It is judged like a fourth reader: against each of the three people who read the same regions, next
to how those people do against each other and to the dataset authors' larger model. Nucleus finding
is judged apart, on the 32 test regions where every nucleus was marked. Run once, on the rounded
weights the browser uses. Writes results/detector.json.
"""

import json
from itertools import combinations

import numpy as np
import torch
from _common import IGNITE, WORK, r, save
from PIL import Image
from run_readers import RADIUS_UM, authors_model, compare


from pdl1score.agreement import detection_counts, f1, match_points, tps_category
from pdl1score.detector import CellNet, peaks, predict
from pdl1score.ignite import POS, UM_PER_PX, Region, load_reader_regions, load_regions, pool_by_patient

ck = torch.load(WORK / "cellnet_web.pt", weights_only=True)
net = CellNet().eval()
net.load_state_dict(ck["net"])


def cells(path, box, thr=ck["threshold"]):
    xy, c, _ = peaks(predict(net, np.asarray(Image.open(path).convert("RGB"))), thr)
    x0, y0, x1, y1 = (v * UM_PER_PX for v in box)
    m = (xy[:, 0] >= x0) & (xy[:, 0] <= x1) & (xy[:, 1] >= y0) & (xy[:, 1] <= y1)
    return xy[m], c[m]


canon = {g.name: g for g in load_regions(IGNITE) if g.split == "test"}
readers = load_reader_regions(IGNITE)
ours = {}
for name, g in canon.items():
    xy, c = cells(IGNITE / f"images/pdl1/pdl1/{name}.png", g.box_px)
    ours[name] = Region(**{**g.__dict__, "xy_um": xy, "cls": c})
theirs = authors_model(canon)

teams = (("P1", "P2", "P3"), ("P4", "P5", "P6"))
KEYS = ("f1_negative", "f1_positive", "f1_non_tumour", "mean_f1", "mean_abs_tps_difference")


def mean_of(rows):
    return {k: r(np.mean([q[k] for q in rows]), 1 if "tps" in k else 3) for k in KEYS} | {
        "same_category": f"{sum(q['same_category'] for q in rows)} of {sum(q['patients'] for q in rows)}"}


out = {"threshold": ck["threshold"], "training_step": ck["step"], "weights": sum(p.numel() for p in net.parameters()),
       "radius_um": RADIUS_UM,
       "reader_vs_reader": mean_of([compare(readers[a], readers[b]) for t in teams for a, b in combinations(t, 2)]),
       "small_model_vs_reader": mean_of([compare(readers[a], ours) for t in teams for a in t]),
       "authors_model_vs_reader": mean_of([compare(readers[a], theirs) for t in teams for a in t])}

# Spread over patients: resample the 21 patients, recompute mean F1 against readers.
rng = np.random.default_rng(5)
per = {}
for t in teams:
    for a in t:
        for name, g in readers[a].items():
            for who, p in (("small", ours), ("authors", theirs)):
                n = detection_counts(g.xy_um, g.cls, p[name].xy_um, p[name].cls, RADIUS_UM, 3)
                per.setdefault((who, g.patient), np.zeros((3, 3)))
                per[who, g.patient] += n
ids = sorted({p for _, p in per})
boot = {"small": [], "authors": []}
for _ in range(2000):
    pick = rng.choice(ids, len(ids))
    for who in boot:
        n = sum(per[who, p] for p in pick)
        boot[who].append(np.mean([f1(*v) for v in n]))
for who, key in (("small", "small_model_vs_reader"), ("authors", "authors_model_vs_reader")):
    out[key]["pooled_mean_f1"] = r(np.mean([f1(*v) for v in sum(per[who, p] for p in ids)]))
    out[key]["pooled_mean_f1_ci95_over_patients"] = [r(v) for v in np.percentile(boot[who], [2.5, 97.5])]

# Patient TPS next to the readers' middle value.
q, rows = pool_by_patient(ours.values()), []
hum = {a: pool_by_patient(readers[a].values()) for t in teams for a in t}
for p in ids:
    vals = [100 * v[p][0] / v[p][1] for v in hum.values() if p in v and v[p][1]]
    mine = 100 * q[p][0] / q[p][1] if q[p][1] else None
    rows.append({"patient": p, "readers": [r(v, 1) for v in sorted(vals)], "small_model": r(mine, 1), "tumour_cells_found": q[p][1],
                 "inside_reader_range": mine is not None and min(vals) <= mine <= max(vals),
                 "same_category_as_median_reader": mine is not None and tps_category(mine) == tps_category(np.median(vals))})
out["patients"] = rows
out["patient_summary"] = {
    "patients": len(rows), "same_category_as_median_reader": sum(x["same_category_as_median_reader"] for x in rows),
    "median_abs_difference_from_median_reader": r(np.median([abs(x["small_model"] - np.median(x["readers"])) for x in rows if x["small_model"] is not None]), 1)}

# Nucleus finding, whatever the class.
j = json.loads((IGNITE / "annotations/pdl1/nuclei/nuclei_test_set_all_readers.json").read_text())
who = {c["id"]: c["supercategory"].removeprefix("reader ") for c in j["categories"]}
marks = {}
for a in j["annotations"]:
    x, y, w, h = a["bbox"]
    marks.setdefault((a["image_id"], who[a["category_id"]]), []).append(((x + w / 2) * UM_PER_PX, (y + h / 2) * UM_PER_PX))
hits = {k: np.zeros(3) for k in ("reader", "model")}
for im in j["images"]:
    xy, _ = cells(IGNITE / f"images/pdl1/nuclei/{im['file_name']}", im["annotated_xyxy"])
    names = [n for n in ("R1", "R2", "R3", "R4") if (im["id"], n) in marks]
    for a, b in combinations(names, 2):
        A, B = marks[im["id"], a], marks[im["id"], b]
        k = len(match_points(A, B, 4))
        hits["reader"] += (k, len(B) - k, len(A) - k)
    for a in names:
        k = len(match_points(marks[im["id"], a], xy, 4))
        hits["model"] += (k, len(xy) - k, len(marks[im["id"], a]) - k)
out["nuclei"] = {"regions": len(j["images"]), "radius_um": 4, "reader_vs_reader_f1": r(f1(*hits["reader"])),
                 "small_model_vs_reader_f1": r(f1(*hits["model"]))}
save("detector.json", out)
for k in ("reader_vs_reader", "small_model_vs_reader", "authors_model_vs_reader", "patient_summary", "nuclei"):
    print(k, out[k])
for x in rows:
    print(x)
