"""Write an evidence-backed product performance report from cleaned sales."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "product_performance.md"


def main() -> None:
    products = pd.read_parquet(PROCESSED / "product_sales.parquet")
    summary = json.loads((PROCESSED / "cleaning_summary.json").read_text(encoding="utf-8"))
    sku = (
        products.groupby(["stockcode", "description"], as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            units=("quantity", "sum"),
            orders=("invoice", "nunique"),
            countries=("country", "nunique"),
        )
        .sort_values("revenue", ascending=False)
    )
    top = sku.head(10)
    watch = sku.loc[sku["orders"] >= 5].nsmallest(10, "revenue")
    total = float(sku["revenue"].sum())
    top_share = float(top["revenue"].sum() / total)

    def rows(frame: pd.DataFrame) -> str:
        lines = ["| Stock code | Description | Revenue (£) | Units | Orders |", "| --- | --- | ---: | ---: | ---: |"]
        for rec in frame.itertuples(index=False):
            lines.append(
                f"| {rec.stockcode} | {rec.description} | {rec.revenue:,.2f} | {int(rec.units):,} | {int(rec.orders):,} |"
            )
        return "\n".join(lines)

    text = f"""# Product performance report

Period: {summary['date_min'][:10]} to {summary['date_max'][:10]}.
Metric basis: gross sales revenue (`quantity × unit price`). Profit is not calculated because Online Retail II has no cost field.

## Headline evidence

- Gross product revenue: £{summary['gross_product_revenue']:,.2f}
- Product sales rows: {summary['product_sales_rows']:,}
- Unique products: {summary['unique_products']:,}
- Top 10 products contribute {top_share*100:.1f}% of product revenue.

## Strong products

{rows(top)}

These SKUs are the first place to protect availability. High revenue here is a sales result, not a margin result.

## Low-performing watchlist

Watchlist rule: at least five orders, then the lowest gross revenue. This avoids one-off novelty codes and still surfaces products that keep appearing on invoices without contributing much revenue.

{rows(watch)}

## Recommended reading of the watchlist

A low-revenue SKU with repeated orders may be a low-price accessory, a clearance line, or a product that needs a pricing or range review. Without cost and stock data, the watchlist is a **review list**, not a profit ranking and not an automatic delist instruction.
"""
    OUT.write_text(text, encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
