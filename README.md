# Operations Desk

**Sales rose 4.7%. Why did profit fall 15%?**

The first place to look is the West region. It had 270 orders in each quarter, but express shipments jumped from 24 to 241. Were all those upgrades necessary?

Operations Desk checks the order ledger, works out what changed and drafts a ticket for a logistics review. A person decides whether to create the ticket. The example uses a simulated Indian appliance distributor.

[Browse the quarterly numbers](data/quarterly.csv) · [Download all 17,280 simulated orders (ZIP)](https://github.com/arnavjena/agentic-business-operations/raw/refs/heads/main/data/orders.zip) · [Check the shipping calculation](data/README.md)

[Download the interactive demo](https://github.com/arnavjena/agentic-business-operations/raw/refs/heads/main/docs/index.html) · [How it works](ENGINEERING.md) · [Test results](reports/rules.csv)

Save the HTML file and open it in a browser. Choose a region, select a question and click **Investigate**. Try approving one ticket and rejecting another. The demo replays 20 saved investigations. Decisions disappear on refresh. The Python app runs fresh queries and saves decisions.

![Quarterly review with the profit breakdown and proposed shipment audit](reports/desk.webp)

## What the investigation found

The ledger covers 2022 to 2025. The simulation changes delivery choices, promotions and returns in the last quarter to see whether the investigation can separate their effects.

| Company-wide | Jul–Sep 2025 | Oct–Dec 2025 | Change |
|---|---:|---:|---:|
| Net sales | ₹3,22,54,285 | ₹3,37,74,404 | +4.7% |
| Operating profit | ₹77,87,008 | ₹66,18,874 | −15.0% |
| Profit margin | 24.14% | 19.60% | −4.54 percentage points |

Product costs rose by ₹14.40 lakh, but the company still paid 58% of gross sales for its products. Shipping told a different story. In the West, express orders jumped from 24 to 241 out of 270 orders each quarter. Shipping per unit rose from ₹95 to ₹349.

**What should we do?** Ask logistics to check which orders actually needed express delivery. Test standard shipping on non-urgent orders and track late arrivals. At the old shipping rate, the West would have spent about ₹10.84 lakh less for the same number of units. That is the size of the gap. We don't know how much can be saved without hurting service.

The next-quarter estimate is ₹72.07 lakh in profit. The forecasting method missed by ₹6.95 lakh on average across four historical checks. A lasting shift to express shipping could make this projection too optimistic.

## What the agent does

1. It chooses a question type. A sales question calls for a different investigation from a forecast.
2. It reads the selected region's orders through predefined SQL queries. It checks that the changes add up to the exact difference in profit.
3. It compares costs at the same sales volume and looks for the region or product with the largest pressure on profit.
4. It proposes an investigation. Approving creates one internal database ticket. Rejecting leaves a decision record without creating a ticket. Neither decision contacts a supplier or changes the order ledger.

## A result that changed the design

I compared two ways of understanding the question on a small, hand-written set. The local language model sometimes confused revenue with profit. It also tried to answer a weather question. For this narrow menu, the simpler approach won.

| Measure | Keyword rules, default | Qwen 2.5 0.5B, local |
|---|---:|---:|
| Tasks completed correctly | 29/30 | 24/30 |
| SQL totals matching independent checks | 2,304/2,304 | 2,304/2,304 |
| Execution errors | 0 | 0 |
| Median response time | 9 ms | 495 ms |
| 95th percentile response time | 21 ms | 1,928 ms |
| Requests routed to human review | 17/30 | 20/30 |
| External model fees per request | $0 | $0 |

These are local measurements for the analysis step. Hardware, electricity and staff time are excluded. Both modes use the same SQL. Review counts measure proposed actions requiring approval. No real staff participated. [See the model's mistakes](reports/gguf.csv) and [evaluation design](ENGINEERING.md#evaluation).

## Run the full app

Use Python 3.12. On Windows open PowerShell in the project folder and run the following commands. The key is generated locally and printed once for your review session. Keep it private.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:REVIEWER_KEY = [guid]::NewGuid().ToString("N")
Write-Output $env:REVIEWER_KEY
.\.venv\Scripts\python.exe -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

Open [the desk](http://127.0.0.1:8000/) or [API documentation](http://127.0.0.1:8000/docs). Ask about Q4 2025 profit, sales, expenses or the next-quarter forecast. Select the region from the menu. Paste the reviewer key only when making a decision. The local database is created on first start.

For macOS, Linux, PostgreSQL, Docker, the optional language model and the MCP interface, see [engineering notes](ENGINEERING.md).

## Scope

This is a portfolio prototype for a single analyst and a reviewer. It uses a fixed reporting period, synthetic orders and a limited action menu. It does not infer customer motives or guarantee savings. It is designed for local use. Only the static example in the docs folder is meant for public hosting.
