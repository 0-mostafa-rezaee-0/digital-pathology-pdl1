"""Reader for the PD-L1 part of the IGNITE data toolkit (CC BY-NC-SA 4.0, not shipped here).

Coordinates are returned in micrometres; the images are 0.5 um per pixel. The dataset labels tumour
cells as PD-L1 negative or positive and calls everything else "non-tumour", with no PD-L1 call. So
it can give TPS but not CPS.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

UM_PER_PX = 0.5
NEG, POS, NON = 0, 1, 2  # class codes used throughout


@dataclass
class Region:
    name: str
    patient: int
    split: str
    source: str
    specimen: str
    stain: str
    size_px: tuple[int, int]            # width, height
    box_px: tuple[int, int, int, int]   # annotated part of the image: x0, y0, x1, y1
    xy_um: np.ndarray
    cls: np.ndarray

    @property
    def tumour(self) -> np.ndarray:
        return self.cls != NON

    @property
    def n_tumour(self) -> int:
        return int(self.tumour.sum())

    @property
    def n_pos(self) -> int:
        return int((self.cls == POS).sum())


def _overview(root: Path) -> dict[str, dict]:
    with open(root / "data_overview.csv", newline="", encoding="utf-8") as f:
        return {row["name"]: row for row in csv.DictReader(f)}


def _group(annotations: list[dict]) -> dict[int, tuple[np.ndarray, np.ndarray]]:
    img = np.array([a["image_id"] for a in annotations])
    cat = np.array([a["category_id"] for a in annotations])
    box = np.array([a["bbox"] for a in annotations], dtype=float)
    xy = box[:, :2] + box[:, 2:] / 2
    order = np.argsort(img, kind="stable")
    ids, start = np.unique(img[order], return_index=True)
    return {int(i): (xy[o], cat[o]) for i, o in zip(ids, np.split(order, start[1:]))}


def load_regions(root: str | Path) -> list[Region]:
    """All 344 PD-L1 regions with the canonical labels."""
    root = Path(root)
    with open(root / "annotations/pdl1/pdl1/pdl1_annotations.json", encoding="utf-8") as f:
        j = json.load(f)
    info, cells, out = _overview(root), _group(j["annotations"]), []
    for im in j["images"]:
        name = im["file_name"].removesuffix(".png")
        row = info[name]
        xy, cat = cells.get(im["id"], (np.zeros((0, 2)), np.zeros(0, int)))
        out.append(Region(name, int(row["patient_id"]), row["split"], row["source"], row["specimen_type"],
                          row["stain"], (im["width"], im["height"]), tuple(im["annotated_xyxy"]),
                          xy * UM_PER_PX, cat - 1))
    return out


def load_reader_regions(root: str | Path) -> dict[str, dict[str, Region]]:
    """Test regions as each reader saw them: {reader: {region name: Region}}. Readers P1 to P3 read
    the Nijmegen cases and P4 to P6 the Verona cases, so every region has three readers."""
    root = Path(root)
    with open(root / "annotations/pdl1/pdl1/pdl1_test_set_all_readers.json", encoding="utf-8") as f:
        j = json.load(f)
    info, cells = _overview(root), _group(j["annotations"])
    cat_info = {c["id"]: (c["supercategory"].removeprefix("reader "), (c["id"] - 1) % 3) for c in j["categories"]}
    group = {"rumc": ("P1", "P2", "P3"), "scdc": ("P4", "P5", "P6")}
    out: dict[str, dict[str, Region]] = {}
    for im in j["images"]:
        name = im["file_name"].removesuffix(".png")
        row = info[name]
        xy, cat = cells.get(im["id"], (np.zeros((0, 2)), np.zeros(0, int)))
        who = np.array([cat_info[c][0] for c in cat], dtype=object)
        cls = np.array([cat_info[c][1] for c in cat], dtype=int)
        for reader in group[row["source"]]:
            m = who == reader
            out.setdefault(reader, {})[name] = Region(
                name, int(row["patient_id"]), row["split"], row["source"], row["specimen_type"], row["stain"],
                (im["width"], im["height"]), tuple(im["annotated_xyxy"]), xy[m] * UM_PER_PX, cls[m])
    return out


def pool_by_patient(regions) -> dict[int, tuple[int, int]]:
    """{patient: (PD-L1+ tumour cells, tumour cells)} summed over that patient's regions."""
    out: dict[int, tuple[int, int]] = {}
    for r in regions:
        a, b = out.get(r.patient, (0, 0))
        out[r.patient] = (a + r.n_pos, b + r.n_tumour)
    return out
