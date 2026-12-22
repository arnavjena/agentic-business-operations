# Where the order figures come from

[Download 17,280 orders as a zipped CSV](https://github.com/arnavjena/agentic-business-operations/raw/refs/heads/main/data/orders.zip) · [Browse 64 quarterly totals](quarterly.csv) · [See the Python generator](../app/db.py)

This is a simulated Indian appliance distributor. There are 30 orders for each of three products in each of four regions every month from January 2022 to December 2025. The [generator](../app/db.py) uses a fixed seed of 47 so the same orders can be reproduced. During the final quarter it increases express shipping in the West, kettle discounts across regions and returns in the South.

## Check the shipping story in a spreadsheet

Open the [quarterly table](quarterly.csv) and filter to West in 2025. Compare quarters 3 and 4.

| Measure | Jul–Sep | Oct–Dec |
| --- | ---: | ---: |
| Orders | 270 | 270 |
| Express orders | 24 | 241 |
| Units sold | 4,133 | 4,271 |
| Freight | ₹3,93,676 | ₹14,90,782 |
| Freight per unit | ₹95.25 | ₹349.05 |

Divide freight by units for each quarter. At the old rate, shipping 4,271 units would cost about ₹4,06,821. Subtract that estimate from the actual simulated expense to measure the change in cost per unit at the new volume. The data cannot tell us how many customers would accept slower delivery.

## Read the columns

- Each row of the unzipped orders.csv is one simulated order. The month number runs from 1 for January 2022 to 48 for December 2025. The express field is 1 for express delivery and 0 otherwise.
- Units are quantities. Gross sales, discounts, returns, freight, goods and overhead are whole rupees. Returns record the value refunded.
- The quarterly file sums those fields by year, quarter and region. Express is a count of orders. Revenue equals gross sales less discounts and returns. Profit equals revenue less goods, freight and overhead. Margin is profit as a percentage of revenue. When combining regions, divide total profit by total revenue.

Run `python -m scripts.export_orders` from the project root to recreate both files. The export uses the example generator directly. It never reads the active database, decision records or reviewer details. [Tests](../tests/test_export.py) compare the CSV contents with the generator and check the two profit figures in the main report.
