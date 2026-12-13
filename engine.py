"""Order-grain audit and reporting. All transformations are non-destructive."""

import io, logging, sqlite3, zipfile
from pathlib import Path
import pandas as pd
import numpy as np

FIELDS = "order_id purchased customer region category revenue status payment delivered promised review".split()


def load(file):
    name = Path(file.name).name.lower()
    logging.info("Loading %s", name)
    if isinstance(file, Path) and name.endswith(".db"):
        with sqlite3.connect(file.resolve().as_uri() + "?mode=ro", uri=True) as db:
            return pd.read_sql("select * from orders", db)
    if name.endswith(".zip"):
        with zipfile.ZipFile(file) as z:

            def read(table, cols):
                key = f"olist_{table}_dataset.csv"
                if key not in z.namelist():
                    raise ValueError(f"Missing {key}")
                if z.getinfo(key).file_size > 150_000_000:
                    raise ValueError("Table too large")
                return pd.read_csv(z.open(key), usecols=cols.split())

            orders = read(
                "orders",
                "order_id customer_id order_status order_purchase_timestamp order_delivered_customer_date order_estimated_delivery_date",
            )
            cust = read("customers", "customer_id customer_unique_id customer_state")
            products = read("products", "product_id product_category_name")
            items = read("order_items", "order_id product_id price").merge(
                products, on="product_id", how="left", validate="m:1"
            )
            pay = read("order_payments", "order_id payment_type payment_value")
            reviews = read("order_reviews", "order_id review_score")

            for table, child, parent, key in [
                ("orders", orders, cust, "customer_id"),
                ("products", items, products, "product_id"),
                ("items", items, orders, "order_id"),
                ("payments", pay, orders, "order_id"),
                ("reviews", reviews, orders, "order_id"),
            ]:
                orphans = (~child[key].isin(parent[key].dropna())).sum()
                if orphans:
                    raise ValueError(f"{table}: {orphans} unresolved {key} references")
            for table, column in [
                (items, "price"),
                (pay, "payment_value"),
                (reviews, "review_score"),
            ]:
                values = pd.to_numeric(table[column], errors="coerce")
                if not np.isfinite(values).all() or (values < 0).any():
                    raise ValueError(f"Check invalid source values in {column}")
                table[column] = values
            if not reviews.review_score.between(1, 5).all():
                raise ValueError("Review scores must be 1 to 5")

            def primary(df, key, weight):
                sums = (
                    df.fillna({key: "unknown"})
                    .groupby(["order_id", key])[weight]
                    .sum()
                    .reset_index()
                )
                return (
                    sums.sort_values(weight, ascending=False, kind="stable")
                    .drop_duplicates("order_id")
                    .set_index("order_id")[key]
                )

            idx = orders.merge(
                cust, on="customer_id", how="left", validate="m:1"
            ).set_index("order_id")
            if not idx.index.is_unique:
                raise ValueError("Repeated order ID in source orders")
            idx["category"] = primary(items, "product_category_name", "price")
            idx["payment"] = primary(pay, "payment_type", "payment_value")
            idx["review"] = reviews.groupby("order_id").review_score.mean()
            idx["revenue"] = items.groupby("order_id").price.sum(min_count=1)
            return idx.reset_index().rename(
                columns=dict(
                    order_purchase_timestamp="purchased",
                    customer_unique_id="customer",
                    customer_state="region",
                    order_status="status",
                    order_delivered_customer_date="delivered",
                    order_estimated_delivery_date="promised",
                )
            )[FIELDS]
    if name.endswith(".csv"):
        return pd.read_csv(file, dtype=str)
    if name.endswith(".xlsx"):
        return pd.read_excel(file, dtype=str)
    raise ValueError("Choose a CSV, XLSX or Olist ZIP.")


def audit(raw):
    missing = set(FIELDS[:7]) - set(raw)
    if missing or raw.empty:
        raise ValueError(
            "No rows" if raw.empty else "Missing columns: " + ", ".join(sorted(missing))
        )
    d = raw.reindex(columns=FIELDS).copy()
    log = []
    reject = pd.Series(False, index=d.index)

    def record(rule, mask, action, block=False):
        if block:
            reject.loc[mask.fillna(False)] = True
        log.append([rule, int(mask.sum()), action])

    for k in FIELDS:
        s = d[k].astype("string").str.strip().replace("", pd.NA)
        record(
            "Missing " + k,
            s.isna(),
            (
                "Hold for source check"
                if k in ["order_id", "purchased", "status"]
                else "Retain as unknown"
            ),
            k in ["order_id", "purchased", "status"],
        )
        if k in ["purchased", "promised", "delivered"]:
            d[k] = pd.to_datetime(
                s, errors="coerce", format="mixed", utc=True
            ).dt.tz_localize(None)
            record(
                "Invalid " + k,
                s.notna() & d[k].isna(),
                "Hold" if k == "purchased" else "Exclude from timing",
                k == "purchased",
            )
        elif k in ["revenue", "review"]:
            v = pd.to_numeric(s, errors="coerce").astype(float)
            bad = ~np.isfinite(v) | (v < 0 if k == "revenue" else ~v.between(1, 5))
            record("Invalid " + k, bad & s.notna(), "Set unknown; verify source")
            d[k] = v.mask(bad)
        elif k in ["category", "status", "region", "payment"]:
            d[k] = s.str.lower().fillna("unknown")
            record(
                "Normalize " + k,
                (d[k] != raw[k].astype("string")) if k in raw else s.notna(),
                "Trim and lowercase",
            )
        else:
            d[k] = s
    record(
        "Unsupported status",
        ~d.status.isin(
            "delivered shipped canceled unavailable invoiced processing created approved".split()
        ),
        "Check status code",
        True,
    )
    record(
        "Repeated order ID", d.order_id.duplicated(False), "Hold all collisions", True
    )
    record("Unlinked customer", d.customer.isna(), "Exclude from repeat analysis")
    record("Delivery before sale", d.delivered < d.purchased, "Remove timing only")
    d.loc[d.delivered < d.purchased, "delivered"] = pd.NaT
    q1, q3 = d.revenue.quantile([0.25, 0.75])
    d["high_value"] = d.revenue > q3 + 1.5 * (q3 - q1)
    record("Upper IQR flag", d.high_value, "Retain; check basket size")
    d["late"] = (
        (d.delivered.dt.normalize() > d.promised.dt.normalize())
        .astype(float)
        .where(d.delivered.notna() & d.promised.notna() & d.status.eq("delivered"))
    )
    d["sales"] = d.revenue.where(d.status.eq("delivered"))
    d["month"] = d.purchased.dt.strftime("%Y-%m")
    logging.info("Read %s; held %s", len(d), reject.sum())
    return (
        d[~reject].copy(),
        pd.DataFrame(log, columns=["Check", "Rows", "Treatment"]),
        raw[reject],
    )


def analyze(d):
    if d.empty:
        raise ValueError("No eligible orders. Check filters or audit.")
    with sqlite3.connect(":memory:") as db:
        d[
            [
                "month",
                "sales",
                "status",
                "late",
                "review",
                "region",
                "payment",
                "category",
                "customer",
            ]
        ].to_sql("orders", db, index=False)

        def group(key):
            return pd.read_sql(
                f"""SELECT {key}, count(*) orders, count(sales) priced_deliveries,
   round(sum(sales),2) sales, sum(status='canceled') canceled, count(late) timed,
   avg(late) late_rate, avg(review) rating FROM orders GROUP BY {key}
   ORDER BY {key if key=='month' else 'sales DESC'}""",
                db,
            )

        m = group("month")
        a = {
            "Monthly": m,
            **{k.title(): group(k) for k in ["region", "category", "payment"]},
        }
        a["Customers"] = pd.read_sql(
            """select purchases,count(*) customers from
  (select customer,count(*) purchases from orders where customer is not null and status='delivered' group by customer)
  group by purchases order by purchases""",
            db,
        )
        a["Delivery"] = pd.read_sql(
            """select case late when 1 then 'Late' else 'On time' end timing,
  count(*) orders,count(review) rated,avg(review) rating from orders where late is not null group by late""",
            db,
        )
    s = m.sales.astype(float)
    m["prior_3"] = s.shift().rolling(3).mean()
    m["change"] = s.pct_change(fill_method=None).replace([np.inf, -np.inf], np.nan)
    m["deviation"] = s - m.prior_3
    m["z"] = (s - s.mean()) / (s.std(ddof=0) or np.nan)
    m["flag"] = np.select(
        [m.z.abs() >= 2, m.change.abs() >= 0.5],
        ["|z| >= 2", "Change >= 50%"],
        default="",
    )
    return a
