from __future__ import annotations

from functools import lru_cache
from typing import Any

import joblib
import pandas as pd
from fastapi import HTTPException

from backend.app.config import ARTIFACTS_DIR
from backend.app.store import model_metrics


@lru_cache(maxsize=1)
def load_bundle() -> dict[str, Any]:
    path = ARTIFACTS_DIR / "revenue_model.joblib"
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail="Trained model is missing. Run python scripts/train_model.py.",
        )
    return joblib.load(path)


def prediction_payload(limit: int = 15) -> dict[str, Any]:
    metrics = model_metrics()
    bundle = load_bundle()
    estimates_path = ARTIFACTS_DIR / "next_month_product_estimates.csv"
    if not estimates_path.exists():
        raise HTTPException(status_code=503, detail="Product estimates are missing. Retrain the model.")
    estimates = pd.read_csv(estimates_path).head(limit)
    return {
        "metric_basis": "gross_revenue_no_cogs",
        "model": metrics["model"],
        "target": metrics["target"],
        "split": metrics["split"],
        "train_months": metrics["train_months"],
        "test_months": metrics["test_months"],
        "features": metrics["features"],
        "linear_regression": metrics["linear_regression"],
        "naive_baseline": metrics["naive_baseline"],
        "monthly_holdout": [
            {
                "year_month": row["year_month"],
                "actual": round(float(row["actual"]), 2),
                "linear_prediction": round(float(row["linear_prediction"]), 2),
                "naive_prediction": round(float(row["naive_prediction"]), 2),
            }
            for row in metrics["monthly_holdout"]
        ],
        "uncertainty": metrics["uncertainty"],
        "coefficients": {
            name: round(float(coef), 6)
            for name, coef in zip(bundle["feature_cols"], bundle["model"].coef_)
        },
        "intercept": round(float(bundle["model"].intercept_), 4),
        "next_month_products": [
            {
                "stockcode": row.stockcode,
                "description": row.description,
                "last_month_revenue": round(float(row.last_month_revenue), 2),
                "predicted_revenue": round(float(row.predicted_revenue), 2),
            }
            for row in estimates.itertuples(index=False)
        ],
        "note": "Estimates are product gross revenue, not profit.",
    }
