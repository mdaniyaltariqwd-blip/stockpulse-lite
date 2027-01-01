# EDA findings — Online Retail II

These findings come from the cleaned product-sales table. The dataset has **no cost, stock-on-hand, or profit fields**, so every figure below is gross sales revenue or an audit count.

## Cleaning and revenue rules

See `reports/cleaning_rules.md`. Revenue is `quantity * unit price` on valid positive sales rows. Cancelled invoices (`Invoice` starts with `C`) and negative quantities are **excluded from gross sales** and kept in the returns audit. Net merchandise revenue subtracts the absolute return value from gross sales.

- Raw rows: 1,067,371
- After exact duplicate removal: 1,033,036
- Product sales rows: 1,003,417
- Gross product revenue: £19,645,617.79
- Absolute return value: £1,462,797.75
- Net merchandise revenue: £18,182,820.04

## Key patterns

1. **Seasonality.** Monthly gross revenue peaks in **2011-11** at about £1,452,116. Both years rise into autumn and November, which matches gift-ware demand before Christmas. December 2011 is a partial month (data ends 9 December).
2. **Orders versus basket size.** Order volume and revenue move together. Average order value also rises in the peak season, so the busy months are not only more invoices.
3. **Returns.** Return value is material but much smaller than gross sales. Treating cancellations as negative sales would mix refunds into demand charts, so they are reported beside sales rather than inside them.
4. **Product ranking.** `REGENCY CAKESTAND 3 TIER` is the top revenue SKU at about £330,590. Quantity leaders are not always the same as revenue leaders, because unit prices differ.
5. **Slow movers.** The watchlist keeps SKUs with at least five orders and the lowest revenue. Example: `SET/6 BLACK GLITTER REINDEER CANDLE`. These products create handling work without contributing much gross revenue.
6. **Country concentration.** The United Kingdom accounts for about **85.5%** of product revenue. Other countries are visible but secondary.
7. **Customer repeat behaviour.** Among identified customers, **72.4%** place two or more orders (4,234 repeat versus 1,618 one-time). Rows without a customer ID stay in sales totals and are left out of this rate.
8. **Order values.** Median order revenue is about £301; the 99th percentile is about £4,104. The distribution is right-skewed because of wholesale baskets.
9. **Weekday pattern.** Revenue is highest on **Thursday** and lowest on **Saturday**. Saturday is quiet in this extract.
10. **Concentration and outliers.** About **1,030 of 4,731** SKUs account for 80% of product revenue. A small set of high-revenue lines sits far above the typical line; those IQR outliers are flagged and retained because they are valid wholesale orders.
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
