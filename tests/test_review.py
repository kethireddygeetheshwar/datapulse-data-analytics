import io, json
from datetime import date
from pathlib import Path
import pytest
from openpyxl import load_workbook
from engine import audit, analyze, load
from reports import export
from review import packet, decide, brief


def data():
    return audit(load(Path("demo.csv")))


def case():
    return packet(
        data()[0], "Analyst", "Checker", date.today().isoformat(), "Confirm timing?"
    )


def test_round_trip():
    p = case()
    pending = decide(p, "Checker", "Request changes", "Explain missing dates")
    updated = decide(
        json.loads(json.dumps(pending)), "Analyst", "Resubmit", "Excluded unknowns"
    )
    approved = decide(updated, "Checker", "Approve", "Checked count")
    assert approved["status"] == "Approved" and len(approved["history"]) == 3
    assert "Excluded unknowns" in brief(approved)
    assert p["history"] == []
    with pytest.raises(ValueError):
        decide(approved, "Checker", "Approve", "again")


def test_roles():
    with pytest.raises(ValueError):
        decide(case(), "Analyst", "Approve", "ok")
    with pytest.raises(ValueError):
        decide(case(), "Checker", "Approve", " ")
    with pytest.raises(ValueError):
        packet(data()[0], "A", "a", date.today().isoformat(), "check")


def test_snapshot():
    d = data()[0]
    new = packet(d.head(4), "A", "B", date.today().isoformat(), "check")
    assert new["snapshot"] != case()["snapshot"]
    assert "order_id" not in json.dumps(new) and "customer" not in json.dumps(new)
    assert new["orders"] == 4
    d["late"] = float("nan")
    assert "N/A" in brief(packet(d, "A", "B", date.today().isoformat(), "check"))


def test_excel():
    d, l, h = data()
    wb = load_workbook(io.BytesIO(export(d, analyze(d), l, h)["Commerce.xlsx"]))
    ws = wb["Dashboard"]
    assert len(ws.data_validations.dataValidation) == 2
    assert len(ws._charts) == 1 and "SUMIFS" in ws["C7"].value
    rows = list(wb["Breakdown"].values)[1:]
    assert sum(r[2] for r in rows) == len(d)
    assert sum(r[4] for r in rows) == d.late.sum()
    assert sum(r[5] for r in rows) == pytest.approx(d.sales.sum())


def test_review_screen(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.delenv("DATAPULSE_FILE", raising=False)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.radio[0].set_value("Team review").run()
    app.text_input[0].input("Analyst")
    app.text_input[1].input("Reviewer")
    app.text_area[0].input("Check timing")
    app.button[0].click().run()
    assert app.session_state["case"]["status"] == "Pending review"
    app.text_input[2].input("Reviewer")
    app.text_area[1].input("Totals verified")
    app.button[1].click().run()
    assert app.session_state["case"]["status"] == "Approved"
    assert not app.error and not app.exception
