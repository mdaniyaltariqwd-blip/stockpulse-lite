# Cleaning rules

StockPulse Lite cleans Kaggle/UCI **Online Retail II** with Pandas and NumPy before any chart, API, or model uses the data.

## Rules

1. Exact duplicate rows are removed.
2. Invoice dates are parsed. Rows with an unreadable date, quantity, or price are dropped.
3. Invoice, stock code, description, and country text are stripped and standardised.
4. **Cancelled invoices** (`Invoice` starts with `C`) are not sales.
5. **Negative quantities** are treated as returns, even when the invoice is not marked `C`.
6. Adjustment invoices (`Invoice` starts with `A`) and `TEST` stock codes are excluded.
7. A sales row must have `quantity > 0` and `price > 0`.
8. **Revenue = quantity × unit price** on those valid sales rows.
9. Returns and cancellations are stored in `returns_audit`. Gross sales revenue is **not** reduced by returns. **Net merchandise revenue = gross sales revenue − absolute return value**.
10. Missing product descriptions become `Unknown product`. Missing customer IDs remain in sales and country totals, and are excluded only from customer repeat-purchase metrics.
11. Postage, bank charges, and similar fee codes are flagged and left out of product rankings.
12. High line-revenue values above the IQR fence are flagged as outliers and kept, because wholesale orders are real transactions.

## What the dataset cannot support

Online Retail II has no unit cost, stock-on-hand, or profit column. StockPulse Lite reports **gross revenue**, units, orders, and audit counts. It does not calculate profit.
