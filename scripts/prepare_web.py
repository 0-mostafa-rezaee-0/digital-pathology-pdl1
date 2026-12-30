"""Build everything under web/data/: demo cases, cut-offs, measured results and the golden file that
the Python and JavaScript tests share.

Multiplex cases go to web/data/panm/ (CC BY-SA 4.0), brown-stain cases to web/data/ignite/
(CC BY-NC-SA 4.0). The app also works when the ignite folder is deleted.
"""

import dataclasses
import json

import numpy as np
from _common import IGNITE, PANM, RESULTS, ROOT, r
from PIL import Image

from pdl1score import CUTOFFS, Counts, cps_interval, evaluate_cutoffs, score_counts, tps_interval
from pdl1score.cells import OTHER, TUMOUR
from pdl1score.ignite import NON, POS, UM_PER_PX, load_regions
from pdl1score.intervals import cells_needed, wilson
from pdl1score.panm import KERATIN, cell_types, gold_calls, load_table

WEB = ROOT / "web" / "data"
MULTIPLEX = {
    "colon-49e5": ("Bowel, field A", "Tumour nests are clean, the stroma between them is not."),
    "colon-9c68": ("Bowel, field B", "Almost no stained tumour cell in more than six thousand."),
    "pancreas-ce41": ("Pancreas, field C", "Few tumour cells, so each stained immune cell moves CPS a lot."),
    "pancreas-8f39": ("Pancreas, field D", "Many borderline cells: watch how the ambiguous ones decide."),
}
BROWN = {
    "patient120_pdl1_roi9": ("Lung, brown stain E", "Stained and unstained tumour nests lie side by side. Cells in the crowd at the lower left carry no label."),
    "patient81_pdl1_roi3": ("Lung, brown stain F", "Weak staining gathered in one corner."),
    "patient71_pdl1_roi3": ("Lung, brown stain G", "A dense crowd of immune cells next to the tumour."),
}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def multiplex(f, title, note):
    import glob

    import tifffile
    base = PANM / "gold_standard_labelled" / f.dataset
    prefix = f.key.split("-")[1]
    folder = glob.glob(str(base / "fovs" / (prefix + "*")))[0]
    mask = tifffile.imread(glob.glob(str(base / "masks" / (prefix + "*")))[0]).astype(np.int64)
    n = np.bincount(mask.ravel())
    yy, xx = np.indices(mask.shape)
    cy, cx = (np.bincount(mask.ravel(), v.ravel()) / np.maximum(n, 1) for v in (yy, xx))
    planes = []
    for marker in ("PD-L1", KERATIN[f.dataset], "DAPI"):     # red, green, blue plane of one picture
        a = tifffile.imread(f"{folder}/{marker}.ome.tif")
        planes.append(np.clip(a / np.percentile(a, 99.7), 0, 1) ** 0.6 * 255)
    img = Image.fromarray(np.stack(planes, -1).astype(np.uint8))
    img = img.resize((img.width // 2, img.height // 2), Image.LANCZOS)
    (WEB / "panm").mkdir(parents=True, exist_ok=True)
    img.save(WEB / "panm" / f"{f.key}.jpg", quality=76, subsampling=0)   # planes must not bleed
    gold = gold_calls(f)
    ids = f.cell_id
    write(WEB / "panm" / f"{f.key}.json", {
        "id": f.key, "kind": "multiplex", "title": title, "note": note, "image": f"{f.key}.jpg",
        "width": img.width, "height": img.height, "um_per_px": 1.0,
        "x": [r(v / 2, 1) for v in cx[ids]], "y": [r(v / 2, 1) for v in cy[ids]],
        "type": cell_types(f, gold).tolist(), "pos": gold["PD-L1"].astype(int).tolist(),
        "ambiguous": (f.gold["PD-L1"] == 2).astype(int).tolist(),
        "area": (f.size_px / 4).round(1).tolist()})
    return {"id": f.key, "folder": "panm", "title": title, "note": note, "kind": "multiplex", "cells": len(ids)}


def brown(g, title, note):
    (WEB / "ignite").mkdir(parents=True, exist_ok=True)
    img = Image.open(IGNITE / f"images/pdl1/pdl1/{g.name}.png").convert("RGB")
    img.save(WEB / "ignite" / f"{g.name}.jpg", quality=82)
    px = g.xy_um / UM_PER_PX
    write(WEB / "ignite" / f"{g.name}.json", {
        "id": g.name, "kind": "brown", "title": title, "note": note, "image": f"{g.name}.jpg",
        "width": img.width, "height": img.height, "um_per_px": UM_PER_PX,
        "x": [r(v, 1) for v in px[:, 0]], "y": [r(v, 1) for v in px[:, 1]],
        "type": np.where(g.cls == NON, OTHER, TUMOUR).tolist(), "pos": (g.cls == POS).astype(int).tolist()})
    return {"id": g.name, "folder": "ignite", "title": title, "note": note, "kind": "brown", "cells": len(px)}


def golden():
    """Inputs and answers that both languages must agree on."""
    cases = []
    for t in ((0, 100, 0), (1, 99, 0), (0, 381, 0), (45, 5527, 332), (28, 266, 30), (50, 50, 80), (100, 0, 0),
              (3, 0, 400), (0, 0, 5), (7, 1200, 3), (499, 501, 12)):
        c = Counts(*t)
        ic = (None, None) if t[2] == 0 else (float(t[2]), 1000.0)
        s = score_counts(c, *ic)
        row = {"counts": t, "ic_areas": ic, "scores": dataclasses.asdict(s), "verdicts": evaluate_cutoffs(s)}
        for d in (1, 6.5):
            row[f"tps_ci_{d}"] = tps_interval(c, deff=d)
            row[f"cps_ci_{d}"] = cps_interval(c, deff=d)
        cases.append(row)
    return {"cases": cases, "wilson": [[k, n, *wilson(k, n)] for k, n in ((0, 10), (3, 10), (10, 10), (50, 400))],
            "cells_needed": [[p, c, d, cells_needed(p, c, deff=d)] for p, c, d in
                             ((0, 1, 1), (2, 1, 1), (3, 1, 4), (40, 50, 1), (60, 50, 7), (50, 50, 1), (90, 50, 1))]}


if __name__ == "__main__":
    fields = {f.key: f for f in load_table(PANM / "gt_pred_ie_consolidated.csv")}
    regions = {g.name: g for g in load_regions(IGNITE)}
    index = [multiplex(fields[k], *v) for k, v in MULTIPLEX.items()] + [brown(regions[k], *v) for k, v in BROWN.items()]
    write(WEB / "cases.json", index)
    write(WEB / "cutoffs.json", [dataclasses.asdict(c) | {"label": c.label()} for c in CUTOFFS])
    write(ROOT / "tests" / "golden.json", golden())
    write(WEB / "results.json", {n: json.loads((RESULTS / f"{n}.json").read_text()) for n in
                                 ("real_fields", "counting", "readers", "marker_calls", "detector") if (RESULTS / f"{n}.json").exists()})
    for c in index:
        print(c)
