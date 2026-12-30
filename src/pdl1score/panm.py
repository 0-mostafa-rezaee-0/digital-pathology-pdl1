"""Reader for the six Vectra fields of the Pan-Multiplex (Pan-M) gold standard.

Each field is a multiplex immunofluorescence image (2008 x 2684 pixels or so) with a cell mask and
expert-checked yes/no labels per marker. That gives what a brown stain cannot: a separate stain for
tumour lineage (cytokeratin), for immune cells and for PD-L1, on the same cells.

How cells become score types:
  tumour  cytokeratin positive. The data does not tell cancer from normal epithelium, so this is an
          upper bound on "viable tumour cells".
  immune  cytokeratin negative and positive for at least one immune marker of the panel.
  other   the rest. A PD-L1+ cell in this group may be a macrophage: neither panel has CD68.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .cells import IMMUNE, OTHER, TUMOUR

KERATIN = {"vectra_colon": "panCK+CK7+CAM5.2", "vectra_pancreas": "panCK"}
IMMUNE_MARKERS = {"vectra_colon": ("CD3", "CD8", "Foxp3", "ICOS"),
                  "vectra_pancreas": ("CD8", "CD40", "CD40-L", "PD-1")}
UM_PER_PX = 0.5  # Vectra 20x; the files carry no pixel size, so this is an assumption


@dataclass
class Field_:
    key: str                # for example "colon-9c68"
    dataset: str
    fov: str
    cell_id: np.ndarray
    gold: dict[str, np.ndarray]    # marker -> 0 negative, 1 positive, 2 ambiguous
    model: dict[str, np.ndarray]   # marker -> published Nimbus score, 0 to 1
    mean: dict[str, np.ndarray]    # marker -> mean intensity in the cell
    size_px: np.ndarray            # cell area in pixels
    extra: dict = field(default_factory=dict)


def load_table(csv_path: str | Path) -> list[Field_]:
    """Read the published per-cell table (gt_pred_ie_consolidated.csv), Vectra rows only."""
    rows: dict[tuple[str, str], dict[str, dict[int, tuple]]] = defaultdict(lambda: defaultdict(dict))
    with open(csv_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["dataset"].startswith("vectra"):
                rows[r["dataset"], r["fov"]][r["channel"]][int(r["labels"])] = (
                    float(r["gt_proofread"]), float(r["nimbus"]), float(r["ie"]), float(r["cell_size"]))
    out = []
    for (ds, fov), channels in sorted(rows.items()):
        ids = np.array(sorted(channels["PD-L1"]))
        table = {m: np.array([v[i] for i in ids]) for m, v in channels.items()}
        out.append(Field_(
            key=f"{ds.removeprefix('vectra_')}-{fov[:4]}", dataset=ds, fov=fov, cell_id=ids,
            gold={m: np.minimum(a[:, 0], 2).astype(int) for m, a in table.items()},
            model={m: a[:, 1] for m, a in table.items()},
            mean={m: a[:, 2] for m, a in table.items()},
            size_px=table["PD-L1"][:, 3]))
    return out


def cell_types(f: Field_, calls: dict[str, np.ndarray]) -> np.ndarray:
    """TUMOUR / IMMUNE / OTHER from yes/no marker calls."""
    keratin = np.asarray(calls[KERATIN[f.dataset]], bool)
    immune = np.any([np.asarray(calls[m], bool) for m in IMMUNE_MARKERS[f.dataset]], axis=0)
    return np.where(keratin, TUMOUR, np.where(immune, IMMUNE, OTHER))


def gold_calls(f: Field_, ambiguous_as: bool = False) -> dict[str, np.ndarray]:
    """Expert labels as booleans. Ambiguous cells count as negative unless told otherwise."""
    return {m: (g == 1) | ((g == 2) & ambiguous_as) for m, g in f.gold.items()}
