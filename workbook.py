"""Interactive, macro-free Excel report for a single filtered export."""

from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import FormulaRule
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter as col

NAVY = "14334A"
TEAL = "006E68"


def fill(color):
    return PatternFill("solid", fgColor=color)


def band(ws, row, labels, color=NAVY):
    for j, label in enumerate(labels, 1):
        c = ws.cell(row, j, label)
        c.font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
        c.fill = fill(color)
        c.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 24


def validate(ws, ref, kind, first, second=None):
    v = DataValidation(
        type=kind,
        formula1=first,
        formula2=second,
        allow_blank=False,
        showErrorMessage=True,
    )
    v.error = "Choose a listed value or a percentage between 0 and 100%."
    ws.add_data_validation(v)
    v.add(ref)


def enhance(book, d, safe):
    facts = d.groupby(["region", "month"], as_index=False).agg(
        orders=("order_id", "size"),
        timed=("late", "count"),
        late=("late", "sum"),
        sales=("sales", "sum"),
        priced=("sales", "count"),
    )
    raw = book.create_sheet("Breakdown")
    band(raw, 1, list(facts.columns))
    for row in safe(facts).itertuples(index=False, name=None):
        raw.append(row)
    for j in range(1, 8):
        raw.column_dimensions[col(j)].width = 19
    for c in raw["F"][1:]:
        c.number_format = "#,##0.00"
    table = Table(displayName="RegionMonth", ref=raw.dimensions)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    raw.add_table(table)
    raw.freeze_panes = "C2"
    ws = book.create_sheet("Dashboard", 0)
    book.active = 0
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 85
    for j, width in enumerate([19, 16, 16, 16, 18, 23, 19], 1):
        ws.column_dimensions[col(j)].width = width

    def banner(row, text, color):
        ws.merge_cells(start_row=row, end_row=row, start_column=1, end_column=7)
        c = ws.cell(row, 1, text)
        c.font = Font(
            name="Calibri", size=16 if row == 1 else 11, color="FFFFFF", bold=row == 1
        )
        c.fill = fill(color)
        c.alignment = Alignment(vertical="center", indent=1)
        ws.row_dimensions[row].height = 34 if row == 1 else 24

    banner(1, "DataPulse    /    Regional delivery review", NAVY)
    banner(
        2,
        "Choose a region and a late-rate threshold in blue. Sales exclude freight. Months follow the purchase date.",
        TEAL,
    )
    ws["A4"] = "Region"
    ws["B4"] = book["Region"]["A2"].value
    ws["C4"] = "Late limit"
    ws["D4"] = 0.08
    ws["D4"].number_format = "0.0%"
    ws["E4"] = "Review months"
    ws["G4"] = "Flagged months"
    for addr in ["B4", "D4"]:
        ws[addr].font = Font(color="1454AC", bold=True)
        ws[addr].fill = fill("DDEEFF")
    validate(
        ws,
        "B4",
        "list",
        'INDIRECT("Region!$A$2:$A$' + str(book["Region"].max_row) + '")',
    )
    validate(ws, "D4", "decimal", "0", "1")
    end = 10 + len(book["Monthly"]["A"]) - 1
    ws["F4"] = f'=COUNTIFS(G11:G{end},"Review",C11:C{end},">0")'
    band(
        ws,
        6,
        [
            "Orders",
            "Timed",
            "Late",
            "Late rate",
            "Avg rating",
            "Delivered sales (R$)",
            "Decision",
        ],
    )
    band(
        ws,
        10,
        [
            "Month",
            "Orders",
            "Timed",
            "Late",
            "Late rate",
            "Delivered sales (R$)",
            "Action",
        ],
        TEAL,
    )
    # Escape wildcard characters in user-supplied region codes.
    sel = 'SUBSTITUTE(SUBSTITUTE(SUBSTITUTE($B$4,"~","~~"),"*","~*"),"?","~?")'
    criteria = '"="&' + sel
    for j, key in enumerate(["orders", "timed", "late"], 1):
        ws.cell(7, j, f"=SUMIFS(RegionMonth[{key}],RegionMonth[region],{criteria})")
    ws["D7"] = '=IF(B7=0,"N/A",C7/B7)'
    n = book["Region"].max_row
    lookup = f"INDEX(Region!H2:H{n},MATCH({sel},Region!A2:A{n},0))"
    ws["E7"] = f'=IFERROR(IF(ISBLANK({lookup}),"N/A",{lookup}),"N/A")'
    ws["F7"] = (
        f'=IF(SUMIFS(RegionMonth[priced],RegionMonth[region],{criteria})=0,"N/A",SUMIFS(RegionMonth[sales],RegionMonth[region],{criteria}))'
    )
    ws["G7"] = '=IF(B7=0,"No timing",IF(D7>$D$4,"Review","Within limit"))'
    banner(
        9,
        "Monthly detail    /    Review flags are prompts for investigation. Check volume and partial months first.",
        NAVY,
    )
    for i in range(11, end + 1):
        ws[f"A{i}"] = f"=Monthly!A{i-9}"
        match = f"RegionMonth[region],{criteria},RegionMonth[month],A{i}"
        for j, key in enumerate(["orders", "timed", "late"], 2):
            ws.cell(i, j, f"=SUMIFS(RegionMonth[{key}],{match})")
        ws[f"E{i}"] = f'=IF(C{i}=0,"N/A",D{i}/C{i})'
        ws[f"F{i}"] = (
            f'=IF(SUMIFS(RegionMonth[priced],{match})=0,"N/A",SUMIFS(RegionMonth[sales],{match}))'
        )
        ws[f"G{i}"] = f'=IF(C{i}=0,"No timing",IF(E{i}>$D$4,"Review","Within limit"))'
    for i in [7, *range(11, end + 1)]:
        for cell in ws[i]:
            cell.fill = fill("D9EFEB" if i == 7 else "EDF4F8" if i % 2 else "FFFFFF")
            cell.font = Font(name="Calibri", size=11, bold=i == 7, color=NAVY)
            cell.number_format = "#,##0"
        ws.row_dimensions[i].height = 22 if i == 7 else 18
        ws[f"F{i}"].number_format = "#,##0.00"
        ws[("D" if i == 7 else "E") + str(i)].number_format = "0.0%"
    ws["E7"].number_format = "0.00"
    ws.conditional_formatting.add(
        f"G7:G{end}", FormulaRule(formula=['G7="Review"'], fill=fill("FFD4AE"))
    )
    chart = LineChart()
    chart.title = "Monthly delivery volume"
    chart.add_data(
        Reference(ws, min_col=3, max_col=4, min_row=10, max_row=end),
        titles_from_data=True,
    )
    chart.set_categories(Reference(ws, min_col=1, min_row=11, max_row=end))
    chart.width = 19
    chart.height = 10
    chart.legend.position = "b"
    for series, color in zip(chart.series, [TEAL, "D57C36"]):
        series.graphicalProperties.line.solidFill = color
    ws.add_chart(chart, "I6")
    ws.freeze_panes = "B11"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_area = f"A1:G{end}"
