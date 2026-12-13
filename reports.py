from engine import audit, load, analyze
import io, logging, sys, textwrap
from pathlib import Path
import pandas as pd
from reportlab.pdfgen.canvas import Canvas
from openpyxl.styles import PatternFill, Font
from workbook import enhance


def summary(d, a, log, held):
    t = a["Delivery"]
    m = a["Monthly"]
    lines = [
        f"Order register  /  {len(d):,} selected orders  /  {len(d.customer.dropna().unique()):,} known customers",
        f"Full import: {len(held):,} held; {int(log.loc[log.Check=='Invalid revenue','Rows'].sum()):,} invalid amounts set to unknown.",
        "Cleaning: text standardized, invalid dates masked and conflicting IDs held for review.",
        (
            f"Delivered merchandise: R$ {d.sales.sum(min_count=1):,.2f} across {d.sales.count():,} priced deliveries. Freight excluded."
            if d.sales.count()
            else "No priced deliveries in this selection."
        ),
        f"{d.status.eq('canceled').sum():,} cancellations. {d.high_value.sum():,} upper IQR flags retained.",
    ]
    if m.sales.count():
        peak = m.loc[m.sales.idxmax()]
        lines.append(f"Highest observed sales: {peak.month} (R$ {peak.sales:,.2f}).")
    for row in t.itertuples():
        lines.append(
            f"{row.timing}: {row.orders:,} deliveries, {row.rated:,} rated"
            + (f", average {row.rating:.2f} / 5." if row.rated else ".")
        )
    flags = m[m.flag != ""]
    lines += [
        "Review periods: "
        + (", ".join(flags.month) or "none")
        + " (absolute z >= 2 or change >= 50%).",
        "Compare late rates by region before changing delivery promises. Check volume and incomplete months before interpreting spikes.",
        "Associations cannot establish cause. Timing requires both dates. Category and payment reflect the largest share of each order.",
    ]
    return lines


def safe(df):
    out = df.copy()
    for k in out.select_dtypes(include=["object", "string"]):
        out[k] = out[k].map(
            lambda x: (
                "'" + x
                if isinstance(x, str) and x.lstrip().startswith(("=", "+", "-", "@"))
                else x
            )
        )
    return out


def export(d, a, log, held):
    lines = summary(d, a, log, held)
    pdf = io.BytesIO()
    c = Canvas(pdf, pagesize=(595, 842))
    c.setFillColorRGB(0.05, 0.18, 0.28)
    c.rect(0, 720, 595, 122, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(42, 800, "DATAPULSE    /    COMMERCE")
    c.setFont("Helvetica-Bold", 24)
    c.drawString(42, 752, "Delivery and sales review")
    y = 680
    for i, line in enumerate(lines):
        (
            c.setFillColorRGB(0.04, 0.36, 0.36)
            if i in [0, 3]
            else c.setFillColorRGB(0.1, 0.18, 0.27)
        )
        c.setFont("Helvetica-Bold" if i in [0, 3] else "Helvetica", 11)
        for part in textwrap.wrap(line, 85):
            if y < 50:
                c.showPage()
                y = 790
                c.setFont("Helvetica", 11)
            c.drawString(42, y, part)
            y -= 17
        y -= 12
    c.save()
    book = io.BytesIO()
    with pd.ExcelWriter(book, engine="openpyxl") as w:
        for title, df in {
            "Brief": pd.DataFrame({"Decision notes": lines}),
            **a,
            "Import audit": log,
        }.items():
            safe(df).to_excel(w, sheet_name=title, index=False)
            sheet = w.sheets[title]
            sheet.freeze_panes = "B2"
            sheet.auto_filter.ref = sheet.dimensions
            for col in sheet.columns:
                head = col[0]
                head.fill = PatternFill("solid", fgColor="113450")
                head.font = Font(color="FFFFFF", bold=True)
                sheet.column_dimensions[head.column_letter].width = max(
                    16, max(len(str(x.value)) for x in col) + 3
                )
                for cell in col[1:]:
                    if head.value in ("late_rate", "change"):
                        cell.number_format = "0.0%"
                    elif isinstance(cell.value, float):
                        cell.number_format = "#,##0.00"
        enhance(w.book, d, safe)
    return {
        "Brief.pdf": pdf.getvalue(),
        "Commerce.xlsx": book.getvalue(),
        **{
            name + ".csv": safe(x).to_csv(index=False).encode("utf-8-sig")
            for name, x in {
                "Cleaned": d,
                "Audit": log,
                "Held": held,
                "Monthly": a["Monthly"],
            }.items()
        },
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    source, target = map(Path, sys.argv[1:])
    target.mkdir(exist_ok=True, parents=True)
    d, l, h = audit(load(source))
    for name, data in export(d, analyze(d), l, h).items():
        (target / name).write_bytes(data)
