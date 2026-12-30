"""The cell table every score is computed from.

A cell has a type and a yes/no PD-L1 call. That is all TPS and CPS need. Positions and areas are
optional: positions drive the counting experiments, areas drive the immune-cell score.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

TUMOUR = 0  # viable tumour cell
IMMUNE = 1  # lymphocyte or macrophage in tumour nests or adjacent stroma
OTHER = 2   # everything that no score counts: stroma, vessels, plasma cells, neutrophils, debris

TYPE_NAMES = {TUMOUR: "tumour", IMMUNE: "immune", OTHER: "other"}
TYPE_CODES = {name: code for code, name in TYPE_NAMES.items()} | {"tumor": TUMOUR}


@dataclass(frozen=True)
class Counts:
    """The four numbers that decide TPS and CPS (plus the denominator-free 'other' cells)."""

    tumour_pos: int
    tumour_neg: int
    immune_pos: int
    immune_neg: int = 0
    other: int = 0

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            if value < 0 or int(value) != value:
                raise ValueError(f"{name} must be a non-negative whole number, got {value!r}")

    @property
    def tumour(self) -> int:
        return self.tumour_pos + self.tumour_neg


def count_cells(cell_type, positive) -> Counts:
    """Tally a cell table. ``cell_type`` holds TUMOUR/IMMUNE/OTHER, ``positive`` holds booleans."""
    t = np.asarray(cell_type)
    p = np.asarray(positive, dtype=bool)
    if t.shape != p.shape:
        raise ValueError("cell_type and positive must have the same length")
    if t.size and not np.isin(t, (TUMOUR, IMMUNE, OTHER)).all():
        raise ValueError("unknown cell type code")
    return Counts(
        tumour_pos=int(np.sum((t == TUMOUR) & p)),
        tumour_neg=int(np.sum((t == TUMOUR) & ~p)),
        immune_pos=int(np.sum((t == IMMUNE) & p)),
        immune_neg=int(np.sum((t == IMMUNE) & ~p)),
        other=int(np.sum(t == OTHER)),
    )
