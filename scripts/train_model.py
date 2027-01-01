"""Train a chronological Linear Regression model for product-month revenue."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
ARTIFACTS = ROOT / "backend" / "artifacts"

FEATURE_COLS = [
    "rev_lag_1",
    "rev_lag_2",
    "rev_lag_3",
    "rev_lag_12",
    "units_lag_1",
    "orders_lag_1",
    "rev_roll_3",
    "month",
]


def product_month_panel(products: pd.DataFrame) -> pd.DataFrame:
    monthly = (
        products.groupby(["stockcode", "description", "year_month"], as_index=False)
        .agg(revenue=("revenue", "sum"), units=("quantity", "sum"), orders=("invoice", "nunique"))
        .sort_values(["stockcode", "year_month"])
    )
    months = sorted(products["year_month"].unique())
    skeleton = pd.MultiIndex.from_product(
        [monthly["stockcode"].unique(), months], names=["stockcode", "year_month"]
    ).to_frame(index=False)
    desc = monthly.groupby("stockcode")["description"].agg(lambda s: s.mode().iloc[0] if len(s.mode()) else s.iloc[0])
    panel = skeleton.merge(monthly.drop(columns=["description"]), on=["stockcode", "year_month"], how="left")
    panel["description"] = panel["stockcode"].map(desc)
    panel[["revenue", "units", "orders"]] = panel[["revenue", "units", "orders"]].fillna(0.0)
    panel = panel.sort_values(["stockcode", "year_month"]).reset_index(drop=True)
    grouped = panel.groupby("stockcode", group_keys=False)
    panel["rev_lag_1"] = grouped["revenue"].shift(1)
    panel["rev_lag_2"] = grouped["revenue"].shift(2)
    panel["rev_lag_3"] = grouped["revenue"].shift(3)
    panel["rev_lag_12"] = grouped["revenue"].shift(12).fillna(0.0)
    panel["units_lag_1"] = grouped["units"].shift(1)
    panel["orders_lag_1"] = grouped["orders"].shift(1)
    panel["rev_roll_3"] = grouped["revenue"].transform(lambda s: s.shift(1).rolling(3, min_periods=3).mean())
    panel["month"] = panel["year_month"].str.slice(5, 7).astype(int)
    panel = panel.dropna(subset=["rev_lag_1", "rev_lag_2", "rev_lag_3", "units_lag_1", "orders_lag_1", "rev_roll_3"])
    # Score products that were active in the lag window, not structural zero months.
    active = (panel["rev_lag_1"] + panel["rev_lag_2"] + panel["rev_lag_3"]) > 0
    return panel.loc[active].reset_index(drop=True)


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 4),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
    }


def main() -> None:
    products = pd.read_parquet(PROCESSED / "product_sales.parquet")
    # December 2011 ends on 9 December, so it is not a complete month.
    products = products.loc[products["year_month"] < "2011-12"].copy()
    panel = product_month_panel(products)
    months = sorted(panel["year_month"].unique())
    test_months = months[-3:]
    train = panel.loc[~panel["year_month"].isin(test_months)].copy()
    test = panel.loc[panel["year_month"].isin(test_months)].copy()

    model = LinearRegression()
    model.fit(train[FEATURE_COLS], train["revenue"])
    pred = model.predict(test[FEATURE_COLS])
    naive = test["rev_lag_1"].to_numpy()
    y = test["revenue"].to_numpy()

    holdout = test[["stockcode", "description", "year_month", "revenue", "rev_lag_1"]].copy()
    holdout["linear_prediction"] = pred
    holdout["naive_prediction"] = naive

    month_holdout = (
        holdout.groupby("year_month", as_index=False)
        .agg(
            actual=("revenue", "sum"),
            linear_prediction=("linear_prediction", "sum"),
            naive_prediction=("naive_prediction", "sum"),
        )
        .sort_values("year_month")
    )

    last_month = months[-1]
    latest = panel.loc[panel["year_month"].eq(last_month)].copy()
    # Features on the last observed month already include lags; shift one step for a next-month estimate.
    nxt = latest.copy()
    nxt["rev_lag_3"] = nxt["rev_lag_2"]
    nxt["rev_lag_2"] = nxt["rev_lag_1"]
    nxt["rev_lag_1"] = nxt["revenue"]
    # Next month's lag-12 is the revenue from 11 months before the last observed month.
    lag_month = months[-11] if len(months) >= 11 else months[0]
    lag12 = panel.loc[panel["year_month"].eq(lag_month), ["stockcode", "revenue"]]
    nxt = nxt.drop(columns=["rev_lag_12"]).merge(
        lag12.rename(columns={"revenue": "rev_lag_12"}), on="stockcode", how="left"
    )
    nxt["rev_lag_12"] = nxt["rev_lag_12"].fillna(0.0)
    nxt["units_lag_1"] = nxt["units"]
    nxt["orders_lag_1"] = nxt["orders"]
    nxt["rev_roll_3"] = (nxt["revenue"] + latest["rev_lag_1"] + latest["rev_lag_2"]) / 3
    next_month_num = 1 if int(last_month[5:7]) == 12 else int(last_month[5:7]) + 1
    nxt["month"] = next_month_num
    nxt[FEATURE_COLS] = nxt[FEATURE_COLS].fillna(0.0)
    nxt["predicted_revenue"] = model.predict(nxt[FEATURE_COLS])
    nxt["predicted_revenue"] = nxt["predicted_revenue"].clip(lower=0)
    next_estimates = (
        nxt.sort_values("predicted_revenue", ascending=False)[
            ["stockcode", "description", "predicted_revenue", "revenue"]
        ]
        .rename(columns={"revenue": "last_month_revenue"})
        .head(25)
    )

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model,
            "feature_cols": FEATURE_COLS,
            "metric_basis": "gross_revenue_no_cogs",
            "target": "product_month_revenue",
        },
        ARTIFACTS / "revenue_model.joblib",
    )
    panel.to_parquet(ARTIFACTS / "product_month.parquet", index=False)
    holdout.to_parquet(ARTIFACTS / "holdout_predictions.parquet", index=False)
    next_estimates.to_csv(ARTIFACTS / "next_month_product_estimates.csv", index=False)

    payload = {
        "model": "LinearRegression",
        "target": "future product-month gross revenue",
        "split": "chronological",
        "train_months": months[:-3],
        "test_months": test_months,
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "features": FEATURE_COLS,
        "naive_baseline": {
            "rule": "previous month product revenue",
            **metrics(y, naive),
        },
        "linear_regression": metrics(y, pred),
        "monthly_holdout": month_holdout.to_dict(orient="records"),
        "uncertainty": (
            "This is a linear estimate of next-month product gross revenue from recent sales, a year-ago lag, and a month index. "
            "December 2011 is excluded from training and testing because the extract ends on 9 December. "
            "The model does not observe stock-outs, promotions, or cost. Errors are larger for intermittent SKUs. "
            "Holdout MAE, RMSE, and R² describe those three later months only and are not a guarantee for later periods. "
            "If the naive previous-month baseline is close, product revenue is persistent and the linear model adds limited extra signal. "
            "The dataset has no profit field, so these numbers are not profit forecasts."
        ),
        "metric_basis": "gross_revenue_no_cogs",
    }
    (ARTIFACTS / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ["train_rows", "test_rows", "naive_baseline", "linear_regression"]}, indent=2))


if __name__ == "__main__":
    main()
