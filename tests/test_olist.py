"""Optional integration check against a separately downloaded Olist archive."""

import os
import zipfile
from pathlib import Path
import pandas as pd
import pytest
from engine import load, audit, analyze


@pytest.mark.skipif(
    "OLIST_ZIP" not in os.environ, reason="Set OLIST_ZIP to test real source"
)
def test_reconcile():
    path = Path(os.environ["OLIST_ZIP"])
    with zipfile.ZipFile(path) as archive:
        orders = pd.read_csv(archive.open("olist_orders_dataset.csv"))
        lines = pd.read_csv(archive.open("olist_order_items_dataset.csv"))
    delivered = orders.loc[orders.order_status == "delivered", "order_id"]
    expected = lines.loc[lines.order_id.isin(delivered), "price"].sum()
    d, _, h = audit(load(path))
    assert len(d) + len(h) == len(orders)
    assert d.order_id.is_unique
    assert analyze(d)["Monthly"].sales.sum() == pytest.approx(expected, abs=0.01)
