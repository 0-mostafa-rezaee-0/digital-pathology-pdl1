"""Published cut-offs, kept as data so that every verdict in the app can name its source.

This is a teaching subset, not a treatment guide. Labels change: check the current one.
``source`` keys are explained in docs/sources.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from .scoring import Scores


@dataclass(frozen=True)
class Cutoff:
    key: str
    disease: str
    assay: str
    score: str          # "tps", "cps", "ic", or "tps_or_ic"
    threshold: float
    threshold_ic: float | None = None
    status: str = "current"     # or "dropped": no US drug label asks for it any more
    source: str = ""

    def label(self) -> str:
        name = self.score.upper()
        if self.score == "tps_or_ic":
            return f"TC >= {self.threshold:g}% or IC >= {self.threshold_ic:g}%"
        unit = "" if self.score == "cps" else "%"
        return f"{name} >= {self.threshold:g}{unit}"


CUTOFFS: tuple[Cutoff, ...] = (
    Cutoff("nsclc_tps1", "Non-small cell lung cancer", "22C3", "tps", 1, source="agilent-ifu"),
    Cutoff("nsclc_tps50", "Non-small cell lung cancer", "22C3", "tps", 50, source="agilent-ifu"),
    Cutoff("hnscc_cps1", "Head and neck squamous cell carcinoma", "22C3", "cps", 1, source="agilent-ifu"),
    Cutoff("cervical_cps1", "Cervical cancer", "22C3", "cps", 1, source="agilent-ifu"),
    Cutoff("gastric_cps1", "Gastric or gastro-oesophageal junction adenocarcinoma", "22C3", "cps", 1, source="agilent-gastric"),
    Cutoff("tnbc_cps10", "Triple-negative breast cancer", "22C3", "cps", 10, source="agilent-ifu"),
    Cutoff("uc_cps10", "Urothelial carcinoma", "22C3", "cps", 10, status="dropped", source="merck-2021"),
    Cutoff("nsclc_sp142", "Non-small cell lung cancer", "SP142", "tps_or_ic", 50, 10, source="roche-sp142"),
    Cutoff("uc_ic5", "Urothelial carcinoma", "SP142", "ic", 5, status="dropped", source="genentech-2022"),
    Cutoff("tnbc_ic1", "Triple-negative breast cancer", "SP142", "ic", 1, status="dropped", source="genentech-2021"),
)


def is_positive(cutoff: Cutoff, s: Scores) -> bool | None:
    """True/False, or None when the score this cut-off needs is missing.

    Compares the exact value. A reader reports whole numbers, so 0.6 may be read as 1 in practice.
    """
    if cutoff.score == "tps":
        return None if s.tps is None else s.tps >= cutoff.threshold
    if cutoff.score == "cps":
        return None if s.cps is None else s.cps >= cutoff.threshold
    if cutoff.score == "ic":
        return None if s.ic is None else s.ic >= cutoff.threshold
    tc = None if s.tps is None else s.tps >= cutoff.threshold
    ic = None if s.ic is None else s.ic >= cutoff.threshold_ic
    if tc or ic:
        return True
    return None if tc is None or ic is None else False


def evaluate_cutoffs(s: Scores) -> dict[str, bool | None]:
    return {c.key: is_positive(c, s) for c in CUTOFFS}
