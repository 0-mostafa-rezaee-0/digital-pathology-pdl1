"""PD-L1 scoring from labelled cells: TPS, CPS and immune-cell area, with counting uncertainty.

Research and teaching code. Not a medical device and not for diagnosis.
"""

from .cells import IMMUNE, OTHER, TUMOUR, Counts, count_cells
from .cutoffs import CUTOFFS, Cutoff, evaluate_cutoffs
from .intervals import cps_interval, tps_interval, wilson
from .scoring import Scores, cps, ic_area, score_counts, tps

__all__ = [
    "TUMOUR", "IMMUNE", "OTHER", "Counts", "count_cells",
    "CUTOFFS", "Cutoff", "evaluate_cutoffs",
    "wilson", "tps_interval", "cps_interval",
    "Scores", "tps", "cps", "ic_area", "score_counts",
]
