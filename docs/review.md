# Delivery review · analyst and reviewer guide

## Excel comparison

Open Reports & exports and choose Commerce.xlsx. The Dashboard sheet starts on the region with the largest delivered sales. In B4 pick a region. D4 holds an editable example threshold of 8%. It is a planning assumption, not a measured service commitment. Enter a percentage from 0% to 100%. A rate equal to the threshold is within the limit.

SUMIFS aggregates orders, timed deliveries, late deliveries and sales from the RegionMonth Excel table on Breakdown. Dividing total late by total timed weights the result by volume. COUNTIFS counts flagged months. INDEX and MATCH retrieve the regional mean of all rated orders, including those without usable timing. The chart compares monthly timed and late counts. N/A means no denominator or no priced deliveries. The PDF and source sheets remain fixed to the dashboard export scope when the Excel selection changes.

|Full Olist sample|Timed deliveries|Late deliveries|Late share|Months above 8%|
|---|---:|---:|---:|---:|
|rj|12,350|1,495|12.11%|5|
|sp|40,494|1,820|4.49%|3|

The table gives a reproducible check. Review small months before interpreting a spike. The workbook uses Excel formulas, so open it in a calculating spreadsheet application.

## Remote review

1. **Analyst.** Filter the app, export the workbook, open Team review and enter distinct names, a due date and a decision question. Create a handoff. Download review.json for the next person and review.md for a readable summary. Record exact filters in the question.
2. **Reviewer.** In a separate session upload review.json in Team review and click Load handoff. Confirm the snapshot ID and compare the summary with the exported workbook. Use the assigned name to approve or request changes with a note. Download the updated file.
3. **Analyst.** Load the returned JSON. Resolve questions in a note and resubmit. If any data or filter changes, start a fresh snapshot and reference the old ID. A resubmission does not replace the figures.
4. **Reviewer.** Record the final decision and next action. Archive the approved notes. Approved snapshots accept no further decisions.

Use the GitHub Analytics review issue template for public, sanitized examples only. Keep private data in an access-controlled workspace. Attachments and comments are shared manually. This app does not send notifications or synchronize files. Transfer one current JSON copy at a time. Names and local history are editable and unauthenticated. Use authenticated issue comments for attribution. The snapshot ID fingerprints the selected rows and is not a signature.

**Practice question** — Should operations investigate Rio de Janeiro before changing delivery promises? Compare similar categories and months, then ask whether shipping windows changed. The comparison alone cannot show causation.
