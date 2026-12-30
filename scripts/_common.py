"""Paths and small helpers shared by the experiment scripts."""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
RAW = Path(os.environ.get("PDL1_RAW", ROOT / "data" / "raw"))
WORK = Path(os.environ.get("PDL1_WORK", ROOT / "data" / "work"))
RESULTS = ROOT / "results"
IGNITE = RAW / "ignite"
PANM = RAW / "panm"


def save(name: str, obj) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(json.dumps(obj, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    print("wrote results/" + name)


def r(x, nd=3):
    return None if x is None or x != x else round(float(x), nd)
