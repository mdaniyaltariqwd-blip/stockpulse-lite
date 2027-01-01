# Pricing and revenue documentation

## Unit price

`Price` is the selling price per unit in pounds sterling. Line revenue is quantity multiplied by that unit price. Discounts are not stored as a separate field; any discount is already reflected in the recorded price if it was applied on the invoice.

## Gross revenue versus profit

Gross revenue is sales value before cost. Profit needs cost of goods sold, and sometimes freight, fees, and returns handling. Because Online Retail II has no cost column, a high-revenue product is not automatically a high-profit product.

## Fees

Postage (`POST`), carriage (`DOT`), manual entries (`M`), and similar codes can appear with prices. StockPulse Lite flags those codes and excludes them from product rankings so postage does not look like a best-selling gift.

## Price and quantity together

Quantity rankings and revenue rankings answer different questions. A cheap item can sell many units and still contribute less revenue than a higher-priced item with fewer units. Review both lists before changing a price or a range.

## Returns value

Return value is estimated as absolute quantity times absolute unit price on cancelled or negative-quantity rows. Net merchandise revenue subtracts that return value from gross sales. Neither figure is profit.

## Using estimates carefully

A linear revenue estimate uses recent product sales and a month index. It can help a planning conversation. It should not be used as a promised sales target, and it should not be converted into a profit target.
