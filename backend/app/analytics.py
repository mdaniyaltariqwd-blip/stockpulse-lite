from __future__ import annotations

from typing import Any

import pandas as pd

from backend.app.store import (
    cleaning_summary,
    filter_dates,
    load_customers,
    load_products,
    load_returns,
)


def _products(start: str | None, end: str | None) -> pd.DataFrame:
    return filter_dates(load_products(), start, end)


def _customers(start: str | None, end: str | None) -> pd.DataFrame:
    return filter_dates(load_customers(), start, end)


def summary(start: str | None = None, end: str | None = None) -> dict[str, Any]:
    products = _products(start, end)
    customers = _customers(start, end)
    returns = filter_dates(load_returns(), start, end)
    revenue = float(products["revenue"].sum()) if len(products) else 0.0
    orders = int(products["invoice"].nunique()) if len(products) else 0
    units = int(products["quantity"].sum()) if len(products) else 0
    active = int(customers["customer_id"].nunique()) if len(customers) else 0
    return {
        "metric_basis": "gross_revenue_no_cogs",
        "start": start,
        "end": end,
        "revenue": round(revenue, 2),
        "orders": orders,
        "units_sold": units,
        "average_order_value": round(revenue / orders, 2) if orders else 0.0,
        "active_customers": active,
        "products": int(products["stockcode"].nunique()) if len(products) else 0,
        "returns_value": round(float(returns["abs_value"].sum()), 2) if len(returns) else 0.0,
        "net_merchandise_revenue": round(revenue - (float(returns["abs_value"].sum()) if len(returns) else 0.0), 2),
        "note": "Revenue is gross sales. Profit is not calculated because the dataset has no cost field.",
    }


def trends(start: str | None = None, end: str | None = None) -> dict[str, Any]:
    products = _products(start, end)
    if products.empty:
        return {"metric_basis": "gross_revenue_no_cogs", "months": []}
    monthly = (
        products.groupby("year_month", as_index=False)
        .agg(revenue=("revenue", "sum"), orders=("invoice", "nunique"), units=("quantity", "sum"))
        .sort_values("year_month")
    )
    monthly["average_order_value"] = monthly["revenue"] / monthly["orders"]
    records = []
    for row in monthly.itertuples(index=False):
        records.append(
            {
                "year_month": row.year_month,
                "revenue": round(float(row.revenue), 2),
                "orders": int(row.orders),
                "units": int(row.units),
                "average_order_value": round(float(row.average_order_value), 2),
            }
        )
    return {"metric_basis": "gross_revenue_no_cogs", "months": records}


def product_rankings(
    start: str | None = None,
    end: str | None = None,
    limit: int = 10,
    by: str = "revenue",
    ascending: bool = False,
    search: str | None = None,
    min_orders: int = 0,
) -> dict[str, Any]:
    products = _products(start, end)
    if search:
        query = search.strip().lower()
        products = products.loc[
            products["stockcode"].str.lower().str.contains(query, na=False)
            | products["description"].str.lower().str.contains(query, na=False)
        ]
    if products.empty:
        return {"metric_basis": "gross_revenue_no_cogs", "items": []}
    grouped = products.groupby(["stockcode", "description"], as_index=False).agg(
        revenue=("revenue", "sum"),
        units=("quantity", "sum"),
        orders=("invoice", "nunique"),
    )
    if min_orders:
        grouped = grouped.loc[grouped["orders"] >= min_orders]
    sort_col = "units" if by == "quantity" else "revenue"
    grouped = grouped.sort_values(sort_col, ascending=ascending).head(limit)
    items = [
        {
            "stockcode": row.stockcode,
            "description": row.description,
            "revenue": round(float(row.revenue), 2),
            "units": int(row.units),
            "orders": int(row.orders),
        }
        for row in grouped.itertuples(index=False)
    ]
    return {"metric_basis": "gross_revenue_no_cogs", "rank_by": sort_col, "items": items}


def watchlist(
    start: str | None = None,
    end: str | None = None,
    limit: int = 15,
    search: str | None = None,
    min_orders: int = 5,
) -> dict[str, Any]:
    payload = product_rankings(
        start=start,
        end=end,
        limit=limit,
        by="revenue",
        ascending=True,
        search=search,
        min_orders=min_orders,
    )
    payload["rule"] = f"Products with at least {min_orders} orders, ranked by lowest gross revenue."
    payload["note"] = "Watchlist is a review list, not a profit ranking."
    return payload


def countries(start: str | None = None, end: str | None = None, limit: int = 15) -> dict[str, Any]:
    products = _products(start, end)
    if products.empty:
        return {"metric_basis": "gross_revenue_no_cogs", "items": []}
    grouped = (
        products.groupby("country", as_index=False)
        .agg(revenue=("revenue", "sum"), orders=("invoice", "nunique"), units=("quantity", "sum"))
        .sort_values("revenue", ascending=False)
        .head(limit)
    )
    total = float(products["revenue"].sum())
    items = [
        {
            "country": row.country,
            "revenue": round(float(row.revenue), 2),
            "orders": int(row.orders),
            "units": int(row.units),
            "share": round(float(row.revenue) / total, 4) if total else 0.0,
        }
        for row in grouped.itertuples(index=False)
    ]
    return {"metric_basis": "gross_revenue_no_cogs", "items": items}


def customers(start: str | None = None, end: str | None = None) -> dict[str, Any]:
    frame = _customers(start, end)
    if frame.empty:
        return {
            "metric_basis": "gross_revenue_no_cogs",
            "identified_customers": 0,
            "repeat_customers": 0,
            "one_time_customers": 0,
            "repeat_rate": 0.0,
            "order_value_bins": [],
        }
    orders = frame.groupby("customer_id")["invoice"].nunique()
    order_values = frame.groupby("invoice")["revenue"].sum()
    bins = [0, 100, 250, 500, 1000, 2500, float("inf")]
    labels = ["0-100", "100-250", "250-500", "500-1000", "1000-2500", "2500+"]
    cut = pd.cut(order_values, bins=bins, labels=labels, right=False)
    counts = cut.value_counts().reindex(labels).fillna(0).astype(int)
    repeat = int((orders >= 2).sum())
    one_time = int((orders == 1).sum())
    identified = int(orders.shape[0])
    return {
        "metric_basis": "gross_revenue_no_cogs",
        "identified_customers": identified,
        "repeat_customers": repeat,
        "one_time_customers": one_time,
        "repeat_rate": round(repeat / identified, 4) if identified else 0.0,
        "median_order_value": round(float(order_values.median()), 2),
        "order_value_bins": [{"bin": label, "orders": int(counts[label])} for label in labels],
        "note": "Customer metrics use rows with a customer ID only.",
    }


def product_table(
    start: str | None = None,
    end: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    products = _products(start, end)
    if search:
        query = search.strip().lower()
        products = products.loc[
            products["stockcode"].str.lower().str.contains(query, na=False)
            | products["description"].str.lower().str.contains(query, na=False)
        ]
    grouped = (
        products.groupby(["stockcode", "description"], as_index=False)
        .agg(revenue=("revenue", "sum"), units=("quantity", "sum"), orders=("invoice", "nunique"))
        .sort_values("revenue", ascending=False)
    )
    total = int(len(grouped))
    start_idx = max(page - 1, 0) * page_size
    page_df = grouped.iloc[start_idx : start_idx + page_size]
    items = [
        {
            "stockcode": row.stockcode,
            "description": row.description,
            "revenue": round(float(row.revenue), 2),
            "units": int(row.units),
            "orders": int(row.orders),
        }
        for row in page_df.itertuples(index=False)
    ]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


def transactions(
    start: str | None = None,
    end: str | None = None,
    search: str | None = None,
    country: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> dict[str, Any]:
    products = _products(start, end)
    if country:
        products = products.loc[products["country"].str.lower() == country.strip().lower()]
    if search:
        query = search.strip().lower()
        products = products.loc[
            products["invoice"].str.lower().str.contains(query, na=False)
            | products["stockcode"].str.lower().str.contains(query, na=False)
            | products["description"].str.lower().str.contains(query, na=False)
        ]
    products = products.sort_values("invoicedate", ascending=False)
    total = int(len(products))
    start_idx = max(page - 1, 0) * page_size
    page_df = products.iloc[start_idx : start_idx + page_size]
    items = [
        {
            "invoice": row.invoice,
            "stockcode": row.stockcode,
            "description": row.description,
            "quantity": int(row.quantity),
            "price": round(float(row.price), 2),
            "revenue": round(float(row.revenue), 2),
            "country": row.country,
            "customer_id": None if pd.isna(row.customer_id) else str(int(row.customer_id)),
            "invoicedate": row.invoicedate.isoformat(),
        }
        for row in page_df.itertuples(index=False)
    ]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


def date_bounds() -> dict[str, str]:
    summary_json = cleaning_summary()
    return {"min": summary_json["date_min"][:10], "max": summary_json["date_max"][:10]}
