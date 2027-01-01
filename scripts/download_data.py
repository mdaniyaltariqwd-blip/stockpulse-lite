"""Download Online Retail II into data/.

The Kaggle file requires a Kaggle login. This script uses the public UCI
mirror of the same Chen (2012) Online Retail II transactions (CC BY 4.0).
"""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
CSV_PATH = DATA / "online_retail_II.csv"
XLSX_PATH = RAW / "online_retail_II.xlsx"
ZIP_PATH = RAW / "online_retail_ii.zip"
UCI_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
EXPECTED_SHA256 = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download() -> Path:
    DATA.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)

    if CSV_PATH.exists() and CSV_PATH.stat().st_size > 1_000_000:
        print(f"CSV already present: {CSV_PATH}")
        return CSV_PATH

    if not XLSX_PATH.exists():
        print(f"Downloading {UCI_URL}")
        urlretrieve(UCI_URL, ZIP_PATH)
        actual = _sha256(ZIP_PATH)
        if actual != EXPECTED_SHA256:
            print(f"Warning: zip sha256 {actual} did not match the recorded UCI digest.")
        with zipfile.ZipFile(ZIP_PATH) as archive:
            archive.extractall(RAW)
        extracted = next(RAW.glob("*.xlsx"))
        if extracted != XLSX_PATH:
            extracted.replace(XLSX_PATH)

    print("Converting Excel sheets to CSV (this can take a minute)...")
    import pandas as pd

    sheets = pd.read_excel(XLSX_PATH, sheet_name=None, engine="openpyxl")
    frame = pd.concat(sheets.values(), ignore_index=True)
    frame.to_csv(CSV_PATH, index=False)
    print(f"Wrote {CSV_PATH} with {len(frame):,} rows")
    return CSV_PATH


if __name__ == "__main__":
    download()
