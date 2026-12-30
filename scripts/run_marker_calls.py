"""If software decides which cells are stained, how far do TPS and CPS move?

On the six expert-labelled fields: (a) one intensity threshold per marker, chosen on the other two
fields of the same tissue, and (b) the published Nimbus scores at 0.5. Writes results/marker_calls.json.

Nimbus was developed on this dataset, so its row is an optimistic one. Ambiguous cells are left out
of the F1 and count as negative in the scores.
"""

import numpy as np
from _common import PANM, r, save

from pdl1score import count_cells, cps, tps
from pdl1score.agreement import f1
from pdl1score.panm import IMMUNE_MARKERS, KERATIN, cell_types, gold_calls, load_table


def best_threshold(values, truth):
    """Threshold with the highest F1 (cells at or above it are positive)."""
    order = np.argsort(-values)
    v, t = values[order], truth[order]
    tp = np.cumsum(t)
    score = 2 * tp / (np.arange(1, len(t) + 1) + t.sum())
    score[:-1][v[:-1] == v[1:]] = -1        # only cut between different values
    return float(v[int(np.argmax(score))])


def score(gold, call):
    k = gold < 2
    g, c = gold[k] == 1, call[k]
    return f1(int((g & c).sum()), int((~g & c).sum()), int((g & ~c).sum()))


fields = load_table(PANM / "gt_pred_ie_consolidated.csv")
rows = []
for f in fields:
    others = [g for g in fields if g.dataset == f.dataset and g.key != f.key]
    used = ["PD-L1", KERATIN[f.dataset], *IMMUNE_MARKERS[f.dataset]]
    thr = {}
    for m in used:
        k = [g.gold[m] < 2 for g in others]
        thr[m] = best_threshold(np.concatenate([g.mean[m][q] for g, q in zip(others, k)]),
                                np.concatenate([g.gold[m][q] == 1 for g, q in zip(others, k)]))
    calls = {"gold": gold_calls(f),
             "threshold": {m: f.mean[m] >= thr[m] for m in used},
             "nimbus": {m: f.model[m] >= 0.5 for m in used}}
    row = {"field": f.key, "stained_cells_in_gold": int((f.gold["PD-L1"] == 1).sum())}
    for name, c in calls.items():
        n = count_cells(cell_types(f, c), c["PD-L1"])
        row[name] = {"tps": r(tps(n), 2), "cps": r(cps(n), 2)}
        if name != "gold":
            row[name] |= {"f1_pdl1": r(score(f.gold["PD-L1"], c["PD-L1"])),
                          "f1_keratin": r(score(f.gold[KERATIN[f.dataset]], c[KERATIN[f.dataset]]))}
    rows.append(row)
    print(row)
out = {"fields": rows}
for name in ("threshold", "nimbus"):
    out[name] = {
        "mean_f1_pdl1": r(np.mean([q[name]["f1_pdl1"] for q in rows])),
        "mean_f1_keratin": r(np.mean([q[name]["f1_keratin"] for q in rows])),
        "mean_abs_cps_error": r(np.mean([abs(q[name]["cps"] - q["gold"]["cps"]) for q in rows]), 2),
        "cps1_verdict_flips": sum((q[name]["cps"] >= 1) != (q["gold"]["cps"] >= 1) for q in rows),
        "cps10_verdict_flips": sum((q[name]["cps"] >= 10) != (q["gold"]["cps"] >= 10) for q in rows),
        "tps1_verdict_flips": sum((q[name]["tps"] >= 1) != (q["gold"]["tps"] >= 1) for q in rows)}
    print(name, out[name])
save("marker_calls.json", out)
