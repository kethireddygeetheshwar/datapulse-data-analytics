# DataPulse

**[Open the live dashboard ↗](https://kethireddygeetheshwar.github.io/datapulse-data-analytics/)** · [Excel report](docs/DataPulse_Excel.xlsx) · [Test results](docs/tests.md)

Explore 99,441 online orders from Brazil. Choose a region and year, compare sales and delivery times, then download the filtered results as a CSV. No sign-in or installation is needed.

[![Live dashboard showing monthly sales, late deliveries and customer ratings for Brazil](docs/live-overview.png)](https://kethireddygeetheshwar.github.io/datapulse-data-analytics/)

### Did customers give lower ratings when orders arrived late?

I checked 99,441 orders from Olist. Of the 96,470 deliveries with both a promised date and an actual delivery date, **6,534 arrived late**.

Customers rated 95,824 of those deliveries. Late deliveries averaged **2.27 out of 5**, compared with **4.29** for on-time deliveries.

I would look at Rio de Janeiro first. There, 12.1% of deliveries were late, compared with 4.5% in São Paulo. To understand the difference, I would compare similar orders placed in the same month.

### Rio de Janeiro delivery results

Select **RJ** and **Late %** to see when delays were most common. Of 12,350 deliveries with dates, 1,495 arrived late.

![Rio de Janeiro monthly late rates and customer ratings](docs/live-delivery.png)

## What runs online

The GitHub Pages dashboard reads monthly totals by region. The Excel link downloads the full workbook. The CSV follows the selected filters. No individual customer or order IDs are in the public dashboard data.

The Python and Streamlit app below also supports custom uploads, data cleaning, PDF exports and team reviews. To refresh the public totals, run `python publish_summary.py data/olist.zip` from the repository root and publish the updated `docs/orders.json`. Built with AI coding assistance.

## Run locally

Use Python 3.12 in a fresh virtual environment. Run from the repository root.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS or Linux instead: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app starts with 250 made-up orders so you can try it without downloading anything. Open Cleaning and choose row 4. The app leaves the price blank because the file contains text instead of a number. It sets aside rows 0 and 1 because they share an order ID, and row 3 because the date is invalid.

For the case study, download the original [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and upload its ZIP via **Replace dataset**. Credit to Olist, CC BY-NC-SA 4.0. Screenshots and findings are derived from the dataset. No source archive is committed.

## Two-minute walkthrough

**[Excel dashboard and remote review guide](docs/review.md)** · Choose a limit for late deliveries, compare regions and share the results. Use Team review to request changes or approve a report. The sample workbook is available [here](docs/DataPulse_Excel.xlsx).

1. Verify 99,441 source orders and 625 cancellations. Open Data quality to see why 775 missing amounts were kept unknown.
2. Select region `rj`, note the percentage of late deliveries, then compare `sp` alone. Clear filters before using national totals.
3. In Sales, compare November 2017 with the previous three months with data. Check whether more people placed orders that month. Products shows which categories sold the most. Customers shows how often people ordered.
4. Export the Excel workbook. Change B4 to rj and D4 to 8%. Compare the flagged months with sp. In Team review, write down which filters you used and what you want someone to check.

![Quality audit](docs/quality.png)
![Sales trend](docs/sales.png)

## Repeatable reporting

```sh
python reports.py demo.csv reports/demo
python reports.py data/olist.zip reports/weekly
python -m pytest -q
```

Use a fresh output path per run. The batch command also accepts XLSX or a local SQLite .db with an orders table. Set OLIST_ZIP to the archive path for the optional integration test. See [field definitions, SQL and limitations](docs/method.md) and [test evidence](docs/tests.md).

```mermaid
flowchart LR
  A[Olist ZIP] --> B[Verify references and aggregate by order]
  B --> D[Audit]
  C[CSV / Excel / SQLite] --> D
  D --> E[Hold exceptions]
  D --> F[Eligible orders]
  F --> G[SQLite summaries]
  G --> H[Pandas trend checks]
  H --> I[Streamlit and Plotly]
  H --> J[Excel / PDF / CSV]
```

To check the numbers above, use the original Olist ZIP without any filters.
