# Verification record

13 December 2026 · Windows · Python 3.12 · pytest · OLIST_ZIP supplied

```text
............                                                             [100%]
17 passed in 22.62s
```

- CSV, Excel and SQLite imports, empty inputs, missing columns, invalid values, duplicate isolation and a 100,000-row CSV.
- SQL totals, IQR and trend checks, workbook readback, PDF signature and held CSV count.
- Streamlit AppTest visited all ten pages, changed a regional filter and recorded a review approval.
- Review tests cover changes, resubmission, invalid actors, blank notes, terminal decisions and an aggregate JSON round trip.
- Excel tests reconcile regional data with the source. Desktop Excel verified rj and sp at 8%, then sp at 1%. See the [review guide](review.md).
- Independent source check matched item prices for delivered IDs to the monthly SQL total of R$13,221,498.11.
- Headless Chrome rendered the full Olist dashboard. Overview, Sales and Data quality captures appear in the README.

The remaining 16 cases run without the archive. No external database server or cloud deployment was tested.
