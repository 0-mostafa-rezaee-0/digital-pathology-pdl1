"""Fetch the public data into data/raw/ (about 4 GB). Nothing here is committed.

IGNITE comes from Zenodo, where only the PD-L1 images are taken out of the large archive. Pan-M comes
from Hugging Face. Read both licences first: see DATA_LICENSES.md.
"""

import hashlib
import json
import urllib.request
import zipfile
from pathlib import Path

from _common import IGNITE, PANM
from remotezip import RemoteZip

ZENODO = "https://zenodo.org/api/records/17735903"
HF = "https://huggingface.co/datasets/JLrumberger"


def fetch(url: str, to: Path, md5: str | None = None) -> Path:
    if not to.exists():
        to.parent.mkdir(parents=True, exist_ok=True)
        part = to.with_suffix(to.suffix + ".part")
        print("getting", to.name, flush=True)
        with urllib.request.urlopen(url) as r, open(part, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        if md5 and hashlib.md5(part.read_bytes()).hexdigest() != md5:
            part.unlink()
            raise SystemExit(f"{to.name}: checksum differs, download refused")
        part.rename(to)
    return to


with urllib.request.urlopen(ZENODO) as r:
    files = {f["key"]: f["checksum"].removeprefix("md5:") for f in json.load(r)["files"]}
fetch(f"{ZENODO}/files/data_overview.csv/content", IGNITE / "data_overview.csv", files["data_overview.csv"])
for name in ("annotations", "inference"):
    with zipfile.ZipFile(fetch(f"{ZENODO}/files/{name}.zip/content", IGNITE / f"{name}.zip", files[f"{name}.zip"])) as z:
        z.extractall(IGNITE, [n for n in z.namelist() if n.startswith(f"{name}/pdl1/")])
with RemoteZip(f"{ZENODO}/files/images.zip/content") as z:
    todo = [i for i in z.infolist() if i.filename.startswith("images/pdl1/") and i.filename.endswith(".png")]
    for i in todo:
        if not (IGNITE / i.filename).exists():
            z.extract(i, IGNITE)
print(len(todo), "PD-L1 images")

fetch(f"{HF}/Pan-Multiplex/resolve/main/gt_pred_ie_consolidated.csv", PANM / "gt_pred_ie_consolidated.csv")
with zipfile.ZipFile(fetch(f"{HF}/Pan-Multiplex-Gold-Standard/resolve/main/gold_standard_labelled.zip", PANM / "gold.zip")) as z:
    z.extractall(PANM, [n for n in z.namelist() if "/vectra_" in n])
print("done")
