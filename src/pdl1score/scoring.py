"""TPS, CPS and the immune-cell (IC) score.

Definitions follow the assay manuals; docs/sources.md lists the page for each rule.

    TPS = PD-L1+ tumour cells / viable tumour cells x 100
    CPS = PD-L1+ (tumour cells + lymphocytes + macrophages) / viable tumour cells x 100, capped at 100
    IC  = area covered by PD-L1+ immune cells / tumour area x 100

CPS is not a percentage: immune cells are in the numerator but not in the denominator, which is why
the manuals cap it at 100.
"""

from __future__ import annotations

from dataclasses import dataclass

from .cells import Counts

MIN_TUMOUR_CELLS = 100  # 22C3 manuals: fewer viable tumour cells means the slide is not adequate


def tps(c: Counts) -> float | None:
    """Tumour proportion score in percent, or None when there is no tumour cell to divide by."""
    return None if c.tumour == 0 else 100.0 * c.tumour_pos / c.tumour


def cps(c: Counts, capped: bool = True) -> float | None:
    """Combined positive score, or None when there is no tumour cell to divide by."""
    if c.tumour == 0:
        return None
    raw = 100.0 * (c.tumour_pos + c.immune_pos) / c.tumour
    return min(raw, 100.0) if capped else raw


def ic_area(immune_pos_area: float, tumour_area: float) -> float | None:
    """Immune-cell score: percent of the tumour area covered by PD-L1+ immune cells.

    Tumour area means tumour cells plus the stroma within and next to them, not the whole slide.
    Pass both areas in the same unit.
    """
    if immune_pos_area < 0 or tumour_area < 0:
        raise ValueError("areas cannot be negative")
    if tumour_area == 0:
        return None
    if immune_pos_area > tumour_area:
        raise ValueError("stained immune-cell area cannot exceed the tumour area")
    return 100.0 * immune_pos_area / tumour_area


@dataclass(frozen=True)
class Scores:
    tps: float | None
    cps: float | None
    cps_uncapped: float | None
    ic: float | None
    tumour_cells: int
    adequate: bool


def score_counts(c: Counts, immune_pos_area: float | None = None, tumour_area: float | None = None) -> Scores:
    """All three scores side by side. IC needs areas, so it is None when they are not given."""
    ic = None
    if immune_pos_area is not None and tumour_area is not None:
        ic = ic_area(immune_pos_area, tumour_area)
    return Scores(tps(c), cps(c), cps(c, capped=False), ic, c.tumour, c.tumour >= MIN_TUMOUR_CELLS)
