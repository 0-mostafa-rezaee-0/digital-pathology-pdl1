# pdl1score

| File | Job |
|---|---|
| `cells.py` | Cell types and the four counts every score needs |
| `scoring.py` | TPS, CPS (capped at 100) and the immune-cell area |
| `cutoffs.py` | Published cut-offs with a source for each |
| `intervals.py` | 95% intervals for TPS and CPS, cells needed to clear a cut-off |
| `sampling.py` | Counting plans on real cell maps, and the design effect |
| `agreement.py` | Agreement between readers: categories, kappa, matched cells |
| `ignite.py`, `panm.py` | Readers for the two public datasets |
| `detector.py` | The small neural network. Needs torch; nothing else here does |
| `cli.py` | The `pdl1score` command |

The scoring files have a twin in `web/scoring.mjs` and `web/stats.mjs`. `tests/golden.json` holds them to the same answers.
