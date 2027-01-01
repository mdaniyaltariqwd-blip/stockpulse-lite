# Retail KPI guide

All StockPulse Lite KPIs are calculated from cleaned Online Retail II sales. They are not profit measures.

## Gross revenue

Gross revenue is the sum of `quantity * unit price` on valid sales lines. Cancelled invoices and returns are reported separately and are not subtracted unless the screen explicitly says net merchandise revenue.

## Orders

An order is a unique invoice number in the selected date range.

## Units sold

Units sold are the sum of positive quantities on valid sales lines.

## Average order value

Average order value (AOV) is gross revenue divided by the number of unique orders. A rising AOV means baskets are larger or more expensive, not necessarily that more customers arrived.

## Active customers

Active customers are distinct customer IDs with at least one valid sale in the selected range. Rows without a customer ID are excluded from this count.

## Repeat-customer rate

Among identified customers, the repeat-customer rate is the share who placed two or more orders. One-time customers placed exactly one order.

## Product performance

Top products are ranked by gross revenue or by units. A product can lead in quantity and still trail in revenue if its unit price is low.

## Low-performing watchlist

The watchlist keeps products with at least five orders and ranks them by the lowest gross revenue. It is a review list for range, pricing, or availability checks. It is not a profit ranking.

## Country comparison

Country revenue is the sum of gross sales for invoices attributed to that country. In this dataset the United Kingdom dominates revenue, so international shares should be read against that concentration.

## Guardrail

Questions about actual totals, rankings, or forecasts must be answered from the analytics API. The knowledge base explains definitions. It does not store live figures.
