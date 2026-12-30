"""Six expert-labelled multiplex fields: TPS, CPS and IC side by side, with every cut-off's verdict.

Writes results/real_fields.json.
"""

import numpy as np
from _common import PANM, r, save

from pdl1score import count_cells, cps_interval, evaluate_cutoffs, score_counts, tps_interval
from pdl1score.cells import IMMUNE, OTHER
from pdl1score.panm import cell_types, gold_calls, load_table


def tissue_area(f):
    """Area covered by cells, in pixels. The masks label cells only, so the ground between cells is
    not in it and the IC score below runs a little high against the assay's 'tumour area'."""
    return float(f.size_px.sum())


out = []
for f in load_table(PANM / "gt_pred_ie_consolidated.csv"):
    row = {"field": f.key, "cells": int(len(f.cell_id))}
    for name, ambiguous in (("ambiguous_negative", False), ("ambiguous_positive", True)):
        calls = gold_calls(f, ambiguous)
        # Cell type always uses the firm labels; only the PD-L1 call moves.
        t = cell_types(f, gold_calls(f))
        pos = calls["PD-L1"]
        c = count_cells(t, pos)
        ic_px = float(f.size_px[(t == IMMUNE) & pos].sum())
        s = score_counts(c, ic_px, tissue_area(f))
        broad = np.where((t == OTHER) & pos, IMMUNE, t)       # unmarked PD-L1+ cells taken as immune
        s_b = score_counts(count_cells(broad, pos))
        row[name] = {
            "counts": {k: int(v) for k, v in c.__dict__.items()},
            "tps": r(s.tps), "tps_ci": [r(v) for v in tps_interval(c)],
            "cps": r(s.cps), "cps_ci": [r(v) for v in cps_interval(c)],
            "cps_if_unmarked_cells_are_immune": r(s_b.cps),
            "ic_percent_of_cell_area": r(s.ic),
            "verdicts": evaluate_cutoffs(s),
        }
    out.append(row)
    a, b = row["ambiguous_negative"], row["ambiguous_positive"]
    print(f"{f.key:14s} tumour={a['counts']['tumour_pos'] + a['counts']['tumour_neg']:5d} "
          f"TPS {a['tps']:.2f} (amb+ {b['tps']:.2f})  CPS {a['cps']:.1f} (amb+ {b['cps']:.1f}, broad {a['cps_if_unmarked_cells_are_immune']:.1f}) "
          f"CI {a['cps_ci']} IC {a['ic_percent_of_cell_area']:.2f}")
save("real_fields.json", {"source": "Pan-M gold standard, vectra_colon and vectra_pancreas (6 fields)", "fields": out})
