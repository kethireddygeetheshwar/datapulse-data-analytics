# DataPulse
### Where should the delivery team investigate first?

Of 96,470 Olist deliveries with usable dates, **6,534 arrived late**. Rated late deliveries averaged **2.27/5**, compared with **4.29/5** for on-time deliveries. Start with Rio de Janeiro. Its 12.1% late rate across 12,350 timed deliveries warrants a closer look at routes and promised lead times. São Paulo recorded 4.5% across 40,494. Compare similar baskets and purchase months before drawing conclusions about service quality.

![Executive dashboard with Olist data](docs/overview.png)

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

The default **synthetic** dataset contains 250 rows, including deliberate errors. In Cleaning, inspect row 4 to see an invalid amount masked. Rows 0 and 1 share an ID and row 3 has an invalid purchase date. All three remain available for correction.

For the case study, download the original [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and upload its ZIP via **Replace dataset**. Credit to Olist, CC BY-NC-SA 4.0. Screenshots and findings are derived from the dataset. No source archive is committed.

## Two-minute walkthrough

**[Excel dashboard and remote review guide](docs/review.md)** · Compare regions with a live threshold, then pass an aggregate report to a reviewer. Use Team review to request changes, resubmit and approve. The sample workbook is available [here](docs/DataPulse_Excel.xlsx).

1. Verify 99,441 source orders and 625 cancellations. Open Data quality to see why 775 missing amounts were kept unknown.
2. Select region `rj`, note the late share, then compare `sp` alone. Clear filters before using national totals.
3. In Sales, compare November 2017 with the prior three observed months. Check order volume before calling the jump an anomaly. Products ranks dominant categories and Customers counts repeat purchases.
4. Export the Excel workbook. Change B4 to rj and D4 to 8%. Compare the flagged months with sp. Create a Team review handoff with your decision question and filter scope.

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

Developed with AI coding assistance. The figures above can be reproduced from the public archive.
