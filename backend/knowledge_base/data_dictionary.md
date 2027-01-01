# Online Retail II data dictionary

Source: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository / Kaggle. UK non-store gift retailer, 1 December 2009 to 9 December 2011.

This dataset does **not** contain cost of goods sold, stock on hand, or net profit. StockPulse Lite reports gross revenue and audit counts only.

## Source columns

- **Invoice**: invoice identifier. Values starting with `C` are cancellations. Values starting with `A` are adjustments and are excluded from sales.
- **StockCode**: product or fee code. Codes such as `POST`, `DOT`, and `M` are postage or charges, not merchandise.
- **Description**: product name. The file has no official category column.
- **Quantity**: units on the line. Negative quantity is treated as a return.
- **InvoiceDate**: transaction timestamp.
- **Price**: unit price in pounds sterling.
- **Customer ID**: customer identifier. Some rows have no customer ID.
- **Country**: customer country.

## Derived fields

- **revenue**: `quantity * price` on valid positive sales rows.
- **gross product revenue**: sum of revenue after cleaning, excluding fee codes.
- **returns audit**: cancelled invoices and negative-quantity rows, stored separately from sales.
- **net merchandise revenue**: gross product revenue minus absolute return value.
- **year_month**: calendar month used for trends and the chronological model split.

## Cleaning result used by the app

After exact duplicate removal, valid sales require a readable date, quantity greater than zero, and price greater than zero. Missing descriptions are labelled `Unknown product`. Missing customer IDs stay in sales totals and are left out of repeat-customer rates.
