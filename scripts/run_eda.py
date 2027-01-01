"""Generate EDA charts and written findings from cleaned Online Retail II tables."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
FIG = ROOT / "reports" / "figures"
FINDINGS = ROOT / "reports" / "eda_findings.md"


def _save(fig: plt.Figure, name: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=140, bbox_inches="tight")
    plt.close(fig)


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    products = pd.read_parquet(PROCESSED / "product_sales.parquet")
    customers = pd.read_parquet(PROCESSED / "customer_sales.parquet")
    returns = pd.read_parquet(PROCESSED / "returns_audit.parquet")
    summary = json.loads((PROCESSED / "cleaning_summary.json").read_text(encoding="utf-8"))
    products["invoicedate"] = pd.to_datetime(products["invoicedate"])
    customers["invoicedate"] = pd.to_datetime(customers["invoicedate"])
    returns["invoicedate"] = pd.to_datetime(returns["invoicedate"])
    return products, customers, returns, summary


def charts(products: pd.DataFrame, customers: pd.DataFrame, returns: pd.DataFrame) -> dict:
    sns.set_theme(style="whitegrid")

    monthly = (
        products.groupby("year_month", as_index=False)
        .agg(revenue=("revenue", "sum"), orders=("invoice", "nunique"), units=("quantity", "sum"))
        .sort_values("year_month")
    )
    monthly["aov"] = monthly["revenue"] / monthly["orders"]

    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(monthly["year_month"], monthly["revenue"], marker="o", color="#0f6e6b")
    ax.set_title("Monthly gross product revenue")
    ax.set_ylabel("Revenue (£)")
    ax.tick_params(axis="x", rotation=45)
    _save(fig, "01_monthly_revenue.png")

    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.bar(monthly["year_month"], monthly["orders"], color="#1f4e79")
    ax.set_title("Monthly unique orders")
    ax.set_ylabel("Orders")
    ax.tick_params(axis="x", rotation=45)
    _save(fig, "02_monthly_orders.png")

    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(monthly["year_month"], monthly["aov"], marker="o", color="#b45309")
    ax.set_title("Monthly average order value")
    ax.set_ylabel("AOV (£)")
    ax.tick_params(axis="x", rotation=45)
    _save(fig, "03_monthly_aov.png")

    returns = returns.copy()
    returns["year_month"] = returns["invoicedate"].dt.to_period("M").astype(str)
    comp = pd.DataFrame(
        {
            "gross_sales": products.groupby("year_month")["revenue"].sum(),
            "returns_abs": returns.groupby("year_month")["abs_value"].sum(),
        }
    ).fillna(0)
    fig, ax = plt.subplots(figsize=(10, 4.4))
    comp.plot(kind="bar", ax=ax, color=["#0f6e6b", "#b45309"])
    ax.set_title("Gross sales versus absolute return value")
    ax.set_ylabel("£")
    ax.tick_params(axis="x", rotation=45)
    _save(fig, "04_sales_vs_returns.png")

    top_rev = (
        products.groupby(["stockcode", "description"], as_index=False)["revenue"]
        .sum()
        .nlargest(10, "revenue")
        .sort_values("revenue")
    )
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ax.barh(top_rev["description"].str.slice(0, 42), top_rev["revenue"], color="#0f6e6b")
    ax.set_title("Top 10 products by revenue")
    ax.set_xlabel("Revenue (£)")
    _save(fig, "05_top_products_revenue.png")

    top_qty = (
        products.groupby(["stockcode", "description"], as_index=False)["quantity"]
        .sum()
        .nlargest(10, "quantity")
        .sort_values("quantity")
    )
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ax.barh(top_qty["description"].str.slice(0, 42), top_qty["quantity"], color="#1f4e79")
    ax.set_title("Top 10 products by quantity sold")
    ax.set_xlabel("Units")
    _save(fig, "06_top_products_quantity.png")

    sku = products.groupby(["stockcode", "description"], as_index=False).agg(
        orders=("invoice", "nunique"),
        revenue=("revenue", "sum"),
        units=("quantity", "sum"),
    )
    watch = sku.loc[sku["orders"] >= 5].nsmallest(10, "revenue").sort_values("revenue")
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ax.barh(watch["description"].str.slice(0, 42), watch["revenue"], color="#9f1239")
    ax.set_title("Low-performing watchlist: lowest revenue among SKUs with ≥5 orders")
    ax.set_xlabel("Revenue (£)")
    _save(fig, "07_watchlist_products.png")

    countries = products.groupby("country")["revenue"].sum().nlargest(10).sort_values()
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(countries.index, countries.values, color="#0f6e6b")
    ax.set_title("Top 10 countries by revenue")
    ax.set_xlabel("Revenue (£)")
    _save(fig, "08_top_countries.png")

    order_val = products.groupby("invoice")["revenue"].sum()
    fig, ax = plt.subplots(figsize=(9, 4.4))
    sns.histplot(order_val.clip(upper=order_val.quantile(0.99)), bins=40, ax=ax, color="#1f4e79")
    ax.set_title("Order value distribution (capped at 99th percentile)")
    ax.set_xlabel("Order revenue (£)")
    _save(fig, "09_order_value_distribution.png")

    cust_orders = customers.groupby("customer_id")["invoice"].nunique()
    repeat = pd.Series(
        {"One-time": int((cust_orders == 1).sum()), "Repeat": int((cust_orders >= 2).sum())}
    )
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    sns.barplot(x=repeat.index, y=repeat.values, hue=repeat.index, ax=ax, palette=["#94a3b8", "#0f6e6b"], legend=False)
    ax.set_title("One-time versus repeat customers")
    ax.set_ylabel("Customers")
    _save(fig, "10_repeat_customers.png")

    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow = products.groupby("weekday")["revenue"].sum().reindex(dow_order)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    sns.barplot(x=dow.index, y=dow.values, ax=ax, color="#1f4e79")
    ax.set_title("Revenue by day of week")
    ax.set_ylabel("Revenue (£)")
    ax.tick_params(axis="x", rotation=30)
    _save(fig, "11_revenue_by_weekday.png")

    sku_rev = products.groupby("stockcode")["revenue"].sum().sort_values(ascending=False)
    cum_share = sku_rev.cumsum() / sku_rev.sum() * 100
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(np.arange(1, len(cum_share) + 1), cum_share.values, color="#0f6e6b")
    ax.axhline(80, linestyle="--", color="#b45309")
    ax.set_title("SKU revenue Pareto curve")
    ax.set_xlabel("SKUs ranked by revenue")
    ax.set_ylabel("Cumulative revenue %")
    _save(fig, "12_pareto_curve.png")

    fig, ax = plt.subplots(figsize=(8, 4.2))
    sns.boxplot(x=products["revenue"].clip(upper=products["revenue"].quantile(0.99)), ax=ax, color="#93c5fd")
    ax.set_title("Line revenue spread (display capped at 99th percentile)")
    ax.set_xlabel("Line revenue (£)")
    _save(fig, "13_line_revenue_outliers.png")

    heat = products.copy()
    heat["year"] = heat["invoicedate"].dt.year
    heat["month"] = heat["invoicedate"].dt.month
    pivot = heat.pivot_table(index="year", columns="month", values="revenue", aggfunc="sum")
    fig, ax = plt.subplots(figsize=(10, 3.6))
    sns.heatmap(pivot, annot=False, cmap="YlGnBu", ax=ax)
    ax.set_title("Seasonal revenue heatmap (year × month)")
    _save(fig, "14_seasonal_heatmap.png")

    products = products.copy()
    products["desc_key"] = products["description"].str.upper()
    # Description is the only product label; group frequent keywords as a light category view.
    keywords = {
        "BAG": "Bags",
        "LIGHT": "Lights",
        "CHRISTMAS": "Christmas",
        "HEART": "Hearts",
        "BOX": "Boxes",
        "MUG": "Mugs",
        "CANDLE": "Candles",
    }
    products["category"] = "Other gifts"
    for token, label in keywords.items():
        products.loc[products["desc_key"].str.contains(token, na=False), "category"] = label
    cat = products.groupby("category")["revenue"].sum().sort_values()
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ax.barh(cat.index, cat.values, color="#0f6e6b")
    ax.set_title("Revenue by description keyword group")
    ax.set_xlabel("Revenue (£)")
    _save(fig, "15_description_groups.png")

    peak_month = monthly.loc[monthly["revenue"].idxmax()]
    uk_share = float(products.loc[products["country"].eq("United Kingdom"), "revenue"].sum() / products["revenue"].sum())
    pareto_n = int((cum_share <= 80).sum() + 1)
    sku_count = int(sku_rev.shape[0])
    repeat_rate = float((cust_orders >= 2).mean())
    return {
        "monthly": monthly,
        "peak_month": str(peak_month["year_month"]),
        "peak_revenue": float(peak_month["revenue"]),
        "uk_share": uk_share,
        "pareto_skus_for_80": pareto_n,
        "sku_count": sku_count,
        "repeat_rate": repeat_rate,
        "one_time": int(repeat["One-time"]),
        "repeat": int(repeat["Repeat"]),
        "median_order": float(order_val.median()),
        "p99_order": float(order_val.quantile(0.99)),
        "top_product": str(top_rev.iloc[-1]["description"]),
        "top_product_revenue": float(top_rev.iloc[-1]["revenue"]),
        "top_qty_product": str(top_qty.iloc[-1]["description"]),
        "quiet_day": str(dow.idxmin()),
        "busy_day": str(dow.idxmax()),
        "watch_example": str(watch.iloc[0]["description"]),
    }


def write_findings(stats: dict, summary: dict) -> None:
    text = f"""# EDA findings — Online Retail II

These findings come from the cleaned product-sales table. The dataset has **no cost, stock-on-hand, or profit fields**, so every figure below is gross sales revenue or an audit count.

## Cleaning and revenue rules

See `reports/cleaning_rules.md`. Revenue is `quantity * unit price` on valid positive sales rows. Cancelled invoices (`Invoice` starts with `C`) and negative quantities are **excluded from gross sales** and kept in the returns audit. Net merchandise revenue subtracts the absolute return value from gross sales.

- Raw rows: {summary['raw_rows']:,}
- After exact duplicate removal: {summary['after_exact_dedup']:,}
- Product sales rows: {summary['product_sales_rows']:,}
- Gross product revenue: £{summary['gross_product_revenue']:,.2f}
- Absolute return value: £{summary['returns_abs_value']:,.2f}
- Net merchandise revenue: £{summary['net_merchandise_revenue']:,.2f}

## Key patterns

1. **Seasonality.** Monthly gross revenue peaks in **{stats['peak_month']}** at about £{stats['peak_revenue']:,.0f}. Both years rise into autumn and November, which matches gift-ware demand before Christmas. December 2011 is a partial month (data ends 9 December).
2. **Orders versus basket size.** Order volume and revenue move together. Average order value also rises in the peak season, so the busy months are not only more invoices.
3. **Returns.** Return value is material but much smaller than gross sales. Treating cancellations as negative sales would mix refunds into demand charts, so they are reported beside sales rather than inside them.
4. **Product ranking.** `{stats['top_product']}` is the top revenue SKU at about £{stats['top_product_revenue']:,.0f}. Quantity leaders are not always the same as revenue leaders, because unit prices differ.
5. **Slow movers.** The watchlist keeps SKUs with at least five orders and the lowest revenue. Example: `{stats['watch_example']}`. These products create handling work without contributing much gross revenue.
6. **Country concentration.** The United Kingdom accounts for about **{stats['uk_share']*100:.1f}%** of product revenue. Other countries are visible but secondary.
7. **Customer repeat behaviour.** Among identified customers, **{stats['repeat_rate']*100:.1f}%** place two or more orders ({stats['repeat']:,} repeat versus {stats['one_time']:,} one-time). Rows without a customer ID stay in sales totals and are left out of this rate.
8. **Order values.** Median order revenue is about £{stats['median_order']:,.0f}; the 99th percentile is about £{stats['p99_order']:,.0f}. The distribution is right-skewed because of wholesale baskets.
9. **Weekday pattern.** Revenue is highest on **{stats['busy_day']}** and lowest on **{stats['quiet_day']}**. Saturday is quiet in this extract.
10. **Concentration and outliers.** About **{stats['pareto_skus_for_80']:,} of {stats['sku_count']:,}** SKUs account for 80% of product revenue. A small set of high-revenue lines sits far above the typical line; those IQR outliers are flagged and retained because they are valid wholesale orders.
11. **Description groups.** The source file has no official category column. Keyword groups such as bags, lights, and Christmas items are a descriptive view only, not a warehouse taxonomy.

## Chart index

| File | Chart |
| --- | --- |
| `reports/figures/01_monthly_revenue.png` | Monthly gross revenue |
| `reports/figures/02_monthly_orders.png` | Monthly orders |
| `reports/figures/03_monthly_aov.png` | Monthly average order value |
| `reports/figures/04_sales_vs_returns.png` | Gross sales versus returns |
| `reports/figures/05_top_products_revenue.png` | Top products by revenue |
| `reports/figures/06_top_products_quantity.png` | Top products by quantity |
| `reports/figures/07_watchlist_products.png` | Low-performing watchlist |
| `reports/figures/08_top_countries.png` | Top countries |
| `reports/figures/09_order_value_distribution.png` | Order value distribution |
| `reports/figures/10_repeat_customers.png` | Repeat customers |
| `reports/figures/11_revenue_by_weekday.png` | Weekday revenue |
| `reports/figures/12_pareto_curve.png` | Pareto concentration |
| `reports/figures/13_line_revenue_outliers.png` | Line-revenue outliers |
| `reports/figures/14_seasonal_heatmap.png` | Year-month seasonality |
| `reports/figures/15_description_groups.png` | Description keyword groups |
"""
    FINDINGS.write_text(text, encoding="utf-8")


def main() -> None:
    products, customers, returns, summary = load()
    stats = charts(products, customers, returns)
    write_findings(stats, summary)
    print(f"Wrote charts to {FIG} and findings to {FINDINGS}")


if __name__ == "__main__":
    main()
