from __future__ import annotations

import json
from functools import lru_cache

import pandas as pd
from fastapi import HTTPException

from backend.app.config import ARTIFACTS_DIR, PROCESSED_DIR


def _require(path):
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail=(
                f"Processed data is missing ({path.name}). "
                "Run python scripts/download_data.py and python scripts/prepare_all.py."
            ),
        )
    return path


@lru_cache(maxsize=1)
def load_products() -> pd.DataFrame:
    frame = pd.read_parquet(_require(PROCESSED_DIR / "product_sales.parquet"))
    frame["invoicedate"] = pd.to_datetime(frame["invoicedate"])
    frame["order_date"] = pd.to_datetime(frame["order_date"])
    return frame


@lru_cache(maxsize=1)
def load_customers() -> pd.DataFrame:
    frame = pd.read_parquet(_require(PROCESSED_DIR / "customer_sales.parquet"))
    frame["invoicedate"] = pd.to_datetime(frame["invoicedate"])
    frame["order_date"] = pd.to_datetime(frame["order_date"])
    return frame


@lru_cache(maxsize=1)
def load_returns() -> pd.DataFrame:
    frame = pd.read_parquet(_require(PROCESSED_DIR / "returns_audit.parquet"))
    frame["invoicedate"] = pd.to_datetime(frame["invoicedate"])
    return frame


@lru_cache(maxsize=1)
def cleaning_summary() -> dict:
    path = _require(PROCESSED_DIR / "cleaning_summary.json")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def model_metrics() -> dict:
    path = _require(ARTIFACTS_DIR / "metrics.json")
    return json.loads(path.read_text(encoding="utf-8"))


def filter_dates(frame: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
    out = frame
    if start:
        out = out.loc[out["invoicedate"] >= pd.to_datetime(start)]
    if end:
        # Inclusive end date.
        out = out.loc[out["invoicedate"] < (pd.to_datetime(end) + pd.Timedelta(days=1))]
    return out
