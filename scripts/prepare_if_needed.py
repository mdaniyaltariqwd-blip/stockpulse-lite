"""Prepare processed data when the API container starts with an empty data volume."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PROCESSED = ROOT / "data" / "processed" / "product_sales.parquet"
MODEL = ROOT / "backend" / "artifacts" / "revenue_model.joblib"


def main() -> None:
    if PROCESSED.exists() and MODEL.exists():
        print("Processed data and model already present.")
        return
    from scripts.prepare_all import main as prepare

    prepare()


if __name__ == "__main__":
    main()
