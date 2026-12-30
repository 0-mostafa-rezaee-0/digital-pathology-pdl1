"""Score a cell table from the command line: pdl1score cells.csv [--deff 10]"""

from __future__ import annotations

import argparse
import csv
import sys

from . import CUTOFFS, count_cells, cps_interval, evaluate_cutoffs, score_counts, tps_interval
from .cells import IMMUNE, TYPE_CODES

YES, NO = {"1", "true", "yes", "positive"}, {"0", "false", "no", "negative", ""}


def read_cells(path: str):
    """Columns: type (tumour, immune, other), pdl1 (1 or 0), and optionally area."""
    types, positive, area = [], [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {"type", "pdl1"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing column: {', '.join(sorted(missing))}")
        for n, row in enumerate(reader, 2):
            kind, flag = (row["type"] or "").strip().lower(), (row["pdl1"] or "").strip().lower()
            if kind not in TYPE_CODES:
                raise ValueError(f"row {n}: type must be tumour, immune or other, got {kind!r}")
            if flag not in YES | NO:
                raise ValueError(f"row {n}: pdl1 must be 1 or 0, got {flag!r}")
            types.append(TYPE_CODES[kind])
            positive.append(flag in YES)
            if "area" in row:
                area.append(float(row["area"]))
    return types, positive, area


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pdl1score", description="TPS, CPS and immune-cell area from a cell table. Research use only.")
    ap.add_argument("table", help="CSV with columns type, pdl1 and optionally area")
    ap.add_argument("--deff", type=float, default=1.0, help="design effect: above 1 when cells were counted in patches")
    a = ap.parse_args(argv)
    try:
        types, positive, area = read_cells(a.table)
        c = count_cells(types, positive)
        stained = sum(q for q, t, p in zip(area, types, positive) if t == IMMUNE and p) if area else None
        s = score_counts(c, stained, sum(area) if area else None)
        t_ci, c_ci = tps_interval(c, deff=a.deff), cps_interval(c, deff=a.deff)
    except (OSError, ValueError) as e:
        print(f"pdl1score: {e}", file=sys.stderr)
        return 2
    if s.tps is None:
        print("No tumour cells: no TPS or CPS.")
        return 0
    print(f"Tumour cells  {c.tumour}" + ("" if s.adequate else "  (fewer than 100: not adequate)"))
    print(f"TPS           {s.tps:.2f}%  (95% interval {t_ci[0]:.2f} to {t_ci[1]:.2f})")
    print(f"CPS           {s.cps:.2f}   (95% interval {c_ci[0]:.2f} to {c_ci[1]:.2f})")
    if s.ic is not None:
        print(f"IC area       {s.ic:.2f}%  of the area of all listed cells")
    for k, v in evaluate_cutoffs(s).items():
        cut = next(q for q in CUTOFFS if q.key == k)
        print(f"  {cut.label():24s} {'positive' if v else 'not known' if v is None else 'negative':10s} {cut.disease}, {cut.assay}"
              + ("" if cut.status == "current" else " (no longer used in the US)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
