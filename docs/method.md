# Measurement guide

Use one order per row, with a header row on the first Excel sheet. Use BRL, ISO dates and text identifiers. The first seven fields are required columns.

|Field|Meaning and treatment|
|---|---|
|order_id|Unique order key. Blank or repeated keys are held in flat files.|
|purchased|Purchase timestamp. Invalid dates are held. Offset-aware values convert to UTC.|
|customer|Stable customer identifier across orders. Missing identifiers are excluded from repeat counts.|
|region|Customer state, trimmed and lowercased.|
|category|Highest merchandise value category per basket. Ties resolve alphabetically.|
|revenue|Sum of item prices before freight. Negative, nonfinite or malformed flat values become unknown.|
|status|delivered, shipped, canceled, unavailable, invoiced, processing, created or approved. Hold other codes.|
|payment|Method accounting for the largest payment amount.|
|delivered / promised|Actual and estimated arrival. Late means after the promised calendar day. Ignore impossible pre-purchase arrivals.|
|review|Mean order review from 1 to 5. Ignore missing or invalid scores.|

## How the totals reconcile

The ZIP adapter reads orders, customers, items, products, reviews and payments. It rejects broken references, invalid source amounts and nonunique dimension keys. Aggregating child tables first prevents a two-item order with two payments from appearing as four sales. A missing category label is allowed. A missing product reference stops the ZIP import. Keep the original for correction.

The dashboard filters eligible purchases before loading a temporary SQLite table. The batch command uses all eligible orders. SQL groups the table by month, category, region and dominant payment method. For example:

```sql
SELECT region, COUNT(*) AS orders, SUM(sales) AS sales,
       COUNT(late) AS timed, AVG(late) AS late_rate
FROM orders GROUP BY region ORDER BY sales DESC;
```

Sales is NULL unless delivered and priced. Timing is 1 for late, 0 for on time and NULL if ineligible. The delivery comparison counts rated orders separately. Category totals describe whole baskets, not SKU revenue. Repeat counts use delivered orders within the selection.

The audit counts overlap. An order above Q3 + 1.5 times the interquartile range of eligible numeric values in the original import stays visible. Monthly z-scores use population standard deviation across selected sales observations. Absolute z of at least 2 or an absolute change of at least 50% triggers review. Change uses the previous observed month. Missing sales and zero denominators yield no rate. Deviation subtracts the mean of the previous three observations. Gaps, small samples, promotions and partial periods can distort comparisons.

## Handoff

For each refresh save the source date, scope, audit, exception count and current decision in a dated folder. Ask operations whether estimates changed, compare like-for-like regions and record who will check shipping routes. Reconcile the corrected export before distributing an updated brief.

This is a local, memory-resident application for trusted files. No shared account system, background scheduler or permanent server-side history. Export the audit per run. The dashboard limits order-level flag previews to 500. The cleaned CSV includes all eligible flags. Eight delivered Olist orders lack usable timing. Review response bias and geographic differences limit inference.
