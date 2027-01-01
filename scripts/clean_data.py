"""Clean Online Retail II and write processed tables.

Cleaning rules (also written to reports/cleaning_rules.md):
1. Drop exact duplicate rows.
2. Parse invoice dates; drop rows whose date cannot be parsed.
3. Coerce quantity and price to numbers; drop rows that cannot be coerced.
4. Standardise invoice, stock code, description, and country text.
5. Cancelled invoices (Invoice starts with C) are excluded from sales.
6. Negative quantities that are not already cancellations are treated as returns.
7. Adjustment invoices (Invoice starts with A) and TEST stock codes are excluded.
8. Sales require quantity > 0 and price > 0.
9. Revenue = quantity * unit price on valid sales rows only.
10. Returns are stored separately. Gross sales revenue is not reduced by returns.
    Net merchandise revenue = gross sales revenue - absolute return value.
11. Missing descriptions become "Unknown product". Missing customer IDs stay in
    sales totals but are excluded from customer repeat-purchase analysis.
12. Postage, bank charges, and similar fee codes stay in an audit flag and are
    excluded from product rankings.
13. IQR revenue outliers are flagged, not deleted, because wholesale orders are real.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROCESSED = DATA / "processed"
REPORTS = ROOT / "reports"

FEE_CODES = {
    "POST",
    "DOT",
    "BANK CHARGES",
    "M",
    "CRUK",
    "AMAZONFEE",
    "B",
    "ADJUST",
    "ADJUST2",
    "S",
    "D",
    "PADS",
    "C2",
}


def load_raw() -> pd.DataFrame:
    csv_path = DATA / "online_retail_II.csv"
    xlsx_path = DATA / "raw" / "online_retail_II.xlsx"
    if csv_path.exists():
        return pd.read_csv(csv_path)
    if xlsx_path.exists():
        sheets = pd.read_excel(xlsx_path, sheet_name=None, engine="openpyxl")
        return pd.concat(sheets.values(), ignore_index=True)
    raise FileNotFoundError(
        "Online Retail II not found. Run python scripts/download_data.py first."
    )


def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    renamed = df.copy()
    renamed.columns = (
        renamed.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
    )
    aliases = {
        "invoiceno": "invoice",
        "unitprice": "price",
        "customerid": "customer_id",
    }
    return renamed.rename(columns=aliases)


def clean(df: pd.DataFrame) -> dict[str, pd.DataFrame | dict]:
    raw_rows = int(len(df))
    work = _normalise_columns(df)
    work = work.drop_duplicates()
    after_dedup = int(len(work))

    work["invoice"] = work["invoice"].astype(str).str.strip().str.upper()
    work["stockcode"] = work["stockcode"].astype(str).str.strip().str.upper()
    work["description"] = (
        work["description"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    )
    work["country"] = work["country"].fillna("Unknown").astype(str).str.strip()
    work["invoicedate"] = pd.to_datetime(work["invoicedate"], errors="coerce")
    work["quantity"] = pd.to_numeric(work["quantity"], errors="coerce")
    work["price"] = pd.to_numeric(work["price"], errors="coerce")

    invalid_parse = work["invoicedate"].isna() | work["quantity"].isna() | work["price"].isna()
    parsed = work.loc[~invalid_parse].copy()

    is_cancelled = parsed["invoice"].str.startswith("C")
    is_adjustment = parsed["invoice"].str.startswith("A")
    is_test = parsed["stockcode"].str.startswith("TEST") | parsed["description"].str.upper().str.contains(
        r"\bTEST\b", regex=True, na=False
    )
    is_return_qty = parsed["quantity"] < 0

    returns = parsed.loc[is_cancelled | is_return_qty].copy()
    returns["abs_quantity"] = returns["quantity"].abs()
    returns["abs_value"] = returns["abs_quantity"] * returns["price"].abs()
    returns["year_month"] = returns["invoicedate"].dt.to_period("M").astype(str)

    sales = parsed.loc[
        (~is_cancelled)
        & (~is_adjustment)
        & (~is_test)
        & (parsed["quantity"] > 0)
        & (parsed["price"] > 0)
    ].copy()

    sales["is_fee_or_adj"] = sales["stockcode"].isin(FEE_CODES)
    sales["revenue"] = sales["quantity"] * sales["price"]
    q1 = sales["revenue"].quantile(0.25)
    q3 = sales["revenue"].quantile(0.75)
    sales["is_revenue_outlier_iqr"] = sales["revenue"] > (q3 + 1.5 * (q3 - q1))
    sales["has_missing_description"] = sales["description"].eq("") | sales["description"].str.lower().eq("nan")
    sales.loc[sales["has_missing_description"], "description"] = "Unknown product"
    sales["has_missing_customer"] = sales["customer_id"].isna()
    sales["year_month"] = sales["invoicedate"].dt.to_period("M").astype(str)
    sales["order_date"] = sales["invoicedate"].dt.date.astype(str)
    sales["weekday"] = sales["invoicedate"].dt.day_name()

    products = sales.loc[~sales["is_fee_or_adj"]].copy()
    customers = products.loc[~products["has_missing_customer"]].copy()
    customers["customer_id"] = customers["customer_id"].astype(np.int64).astype(str)

    summary = {
        "raw_rows": raw_rows,
        "after_exact_dedup": after_dedup,
        "unparseable_rows_dropped": int(invalid_parse.sum()),
        "returns_or_cancelled_rows": int(len(returns)),
        "adjustment_or_test_excluded": int((is_adjustment | is_test).sum()),
        "fee_or_adj_rows_flagged": int(sales["is_fee_or_adj"].sum()),
        "sales_rows_including_fees": int(len(sales)),
        "product_sales_rows": int(len(products)),
        "missing_description_filled": int(products["has_missing_description"].sum()),
        "missing_customer_in_product_sales": int(products["has_missing_customer"].sum()),
        "customer_identified_rows": int(len(customers)),
        "revenue_outliers_iqr_count": int(products["is_revenue_outlier_iqr"].sum()),
        "max_single_line_revenue": round(float(products["revenue"].max()), 2),
        "gross_product_revenue": round(float(products["revenue"].sum()), 2),
        "returns_abs_value": round(float(returns["abs_value"].sum()), 2),
        "net_merchandise_revenue": round(
            float(products["revenue"].sum() - returns["abs_value"].sum()), 2
        ),
        "date_min": str(products["invoicedate"].min()),
        "date_max": str(products["invoicedate"].max()),
        "unique_invoices": int(products["invoice"].nunique()),
        "unique_products": int(products["stockcode"].nunique()),
        "unique_customers": int(customers["customer_id"].nunique()),
        "metric_basis": "gross_revenue_no_cogs",
        "revenue_definition": "quantity * unit price on valid positive sales rows",
        "returns_treatment": (
            "Cancelled invoices and negative quantities are excluded from gross sales "
            "and stored in returns_audit. Net merchandise revenue subtracts absolute return value."
        ),
    }
    return {
        "sales": sales,
        "products": products,
        "customers": customers,
        "returns": returns,
        "summary": summary,
    }


def write_outputs(result: dict) -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    result["products"].to_parquet(PROCESSED / "product_sales.parquet", index=False)
    result["customers"].to_parquet(PROCESSED / "customer_sales.parquet", index=False)
    result["returns"].to_parquet(PROCESSED / "returns_audit.parquet", index=False)
    result["sales"].to_parquet(PROCESSED / "all_sales.parquet", index=False)
    (PROCESSED / "cleaning_summary.json").write_text(
        json.dumps(result["summary"], indent=2), encoding="utf-8"
    )
    print(json.dumps(result["summary"], indent=2))


def main() -> None:
    write_outputs(clean(load_raw()))


if __name__ == "__main__":
    main()
