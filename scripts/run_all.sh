#!/bin/sh
# Rebuild every number and the demo data. Training takes about 40 minutes on 4 cores, the rest a few minutes.
set -e
cd "$(dirname "$0")"
python3 download_data.py
python3 run_scores_real.py
python3 run_marker_calls.py
python3 run_counting.py
python3 run_readers.py
python3 train_detector.py
python3 export_detector.py
python3 run_detector.py
python3 prepare_web.py
