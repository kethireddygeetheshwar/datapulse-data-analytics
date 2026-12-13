from engine import *
from reports import export
import pytest
from streamlit.testing.v1 import AppTest


def sample():
    return load(Path("demo.csv"))


@pytest.mark.parametrize("ext", ["csv", "xlsx", "db"])
def test_inputs(tmp_path, ext):
    f = tmp_path / ("sample." + ext)
    r = sample()
    if ext == "db":
        with sqlite3.connect(f) as db:
            r.to_sql("orders", db, index=False)
    elif ext == "xlsx":
        r.to_excel(f, index=False)
    else:
        r.to_csv(f, index=False)
    assert len(load(f)) == 250


@pytest.mark.parametrize("data", [pd.DataFrame(), pd.DataFrame({"a": [1]})])
def test_schema(data):
    with pytest.raises(ValueError):
        audit(data)


def test_dirty():
    r = sample()
    r.loc[7, "customer"] = None
    r.loc[8, "review"] = "9"
    r.loc[9, "status"] = "nonsense"
    d, l, h = audit(r)
    assert set(h.index) == {0, 1, 3, 9}
    assert pd.isna(d.loc[4, "sales"]) and pd.isna(d.loc[8, "review"])
    assert l.set_index("Check").loc["Unlinked customer", "Rows"] == 1
    assert r.loc[4, "revenue"] == "error" and d.loc[2, "region"] == "ba"


def test_sql():
    d, _, _ = audit(sample())
    a = analyze(d)
    assert a["Monthly"].sales.sum() == d.loc[d.status == "delivered", "revenue"].sum()
    assert a["Delivery"].orders.sum() == d.late.count()
    assert a["Payment"].orders.sum() == len(d)


def test_spike():
    r = sample()
    r.loc[11, "revenue"] = "900000"
    d, _, _ = audit(r)
    m = analyze(d)["Monthly"]
    assert d.loc[11, "high_value"] and m.iloc[-1].z > 2 and m.iloc[-1].flag
    assert m.iloc[-1].prior_3 == pytest.approx(m.sales.iloc[-4:-1].mean())


def test_reports():
    d, l, h = audit(sample())
    out = export(d, analyze(d), l, h)
    assert out["Brief.pdf"].startswith(b"%PDF")
    assert pd.read_excel(
        io.BytesIO(out["Commerce.xlsx"]), sheet_name="Monthly"
    ).orders.sum() == len(d)
    assert len(pd.read_csv(io.BytesIO(out["Held.csv"]))) == 3


def test_large_csv(tmp_path):
    r = pd.concat([sample()] * 400, ignore_index=True)
    r["order_id"] = r.index
    path = tmp_path / "large.csv"
    r.to_csv(path, index=False)
    assert len(audit(load(path))[0]) == 99600


def test_dashboard(monkeypatch):
    monkeypatch.delenv("DATAPULSE_FILE", raising=False)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert app.metric[0].value == "247"
    app.multiselect[0].select("sp").run()
    assert int(app.metric[0].value) < 247
    for page in app.radio[0].options:
        app.radio[0].set_value(page).run()
        assert not app.exception and not app.error
