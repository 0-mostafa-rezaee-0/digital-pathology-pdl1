# scripts

Run from any folder. `run_all.sh` does everything in order.

| Script | Writes |
|---|---|
| `download_data.py` | `data/raw/` |
| `run_scores_real.py` | `results/real_fields.json`: six expert-labelled fields |
| `run_marker_calls.py` | `results/marker_calls.json`: scores when software decides what is stained |
| `run_counting.py` | `results/counting.json`: how many cells, and from where |
| `run_readers.py` | `results/readers.json`: three readers and the dataset authors' model |
| `train_detector.py` | `data/work/cellnet.pt`, `results/training_log.json` |
| `export_detector.py` | `web/model/`, `tests/web/detector_fixture.json` |
| `run_detector.py` | `results/detector.json`: the detector on 21 unseen patients |
| `prepare_web.py` | `web/data/`, `tests/golden.json` |

`_common.py` holds paths. Set `PDL1_RAW` or `PDL1_WORK` to keep the data somewhere else.
