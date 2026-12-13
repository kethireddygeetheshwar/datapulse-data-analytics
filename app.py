import streamlit as st
import plotly.express as px
from engine import load, audit, analyze, FIELDS
from reports import export, summary
import pandas as pd
from pathlib import Path
import os, logging

logging.basicConfig(level=logging.INFO)
st.set_page_config(page_title="DataPulse | Commerce", layout="wide")
st.markdown(
    """<style>.block-container{padding-top:3.8rem} [data-testid=stMetric]{border-top:3px solid #128678;background:#f0f6f6;padding:14px;border-radius:5px}h1,h2,h3{color:#14324b} [data-testid=stSidebar]{background:#eef3f6}</style>""",
    unsafe_allow_html=True,
)
pages = [
    "Executive overview",
    "Upload data",
    "Data quality",
    "Cleaning",
    "Sales",
    "Customers",
    "Products",
    "Unusual sales",
    "Reports & exports",
    "Team review",
]
st.sidebar.title("DataPulse")
page = st.sidebar.radio("Choose a page", pages)
up = st.sidebar.file_uploader("Replace dataset", type=["zip", "csv", "xlsx"])


@st.cache_data(ttl=900, max_entries=3)
def run(src):
    raw = load(src)
    return raw, *audit(raw)


try:
    local = os.getenv("DATAPULSE_FILE")
    src = up if up is not None else Path(local or "demo.csv")
    with st.spinner("Checking orders..."):
        raw, d, l, h = run(src)
    st.caption(
        "DATAPULSE    /    "
        + (
            "SIMULATED DEMO"
            if not local and up is None
            else Path(src.name).name.upper()
        )
        + f"    /    {len(raw):,} SOURCE ORDERS"
    )
    st.title(page)
    if page == pages[1]:
        st.write(
            "Upload the original Olist ZIP or one row per order in CSV or XLSX. Required fields: "
            + ", ".join(FIELDS[:7])
        )
        st.dataframe(
            pd.DataFrame(
                {"Imported type": raw.dtypes.astype(str), "Missing": raw.isna().sum()}
            )
        )
        st.dataframe(raw.head(100))
        st.stop()
    if page in pages[2:4]:
        st.write(
            f"{len(raw):,} imported  /  {len(d):,} eligible  /  {len(h):,} held. Originals preserved."
        )
        if page == pages[2]:
            st.dataframe(l, hide_index=True, height=560)
        else:
            st.write("See what changed after cleaning the data.")
            idx = st.number_input("Row number (starts at 0)", 0, len(raw) - 1)
            st.dataframe(
                pd.DataFrame(
                    {
                        "Original": raw.loc[idx].astype(str),
                        "Clean": d.loc[idx].astype(str) if idx in d.index else "Held",
                    }
                )
            )
            st.write("Held for correction")
            st.dataframe(h.head(100))
        st.stop()
    if d.empty:
        st.error("All orders held. See Data quality.")
        st.stop()
    dates = st.sidebar.date_input(
        "Purchased", (d.purchased.min().date(), d.purchased.max().date())
    )
    if len(dates) != 2:
        st.stop()
    d = d[
        d.purchased.between(
            pd.Timestamp(dates[0]),
            pd.Timestamp(dates[1]) + pd.Timedelta(days=1),
            inclusive="left",
        )
    ]
    for k in ["region", "category"]:
        selected = st.sidebar.multiselect(k.title(), sorted(d[k].unique()))
        if selected:
            d = d[d[k].isin(selected)]
    a = analyze(d)
except Exception as e:
    st.error(f"Cannot analyze this selection. {e}")
    st.stop()


def chart(table, x, y, title, line=False):
    fig = (px.line if line else px.bar)(
        table,
        x=x,
        y=y,
        title=title,
        color_discrete_sequence=["#087e78"],
        **({"markers": True} if line else {}),
    )
    fig.update_layout(
        height=320,
        margin=dict(t=55, b=15, l=10, r=10),
        plot_bgcolor="white",
        font_color="#16334a",
        xaxis_title=None,
        yaxis_title=None,
    )
    fig.update_yaxes(gridcolor="#e3ebee")
    st.plotly_chart(fig, width="stretch")


m = a["Monthly"]
if page == pages[0]:
    cols = st.columns(4)
    for box, key, val in zip(
        cols,
        ["Orders", "Delivered sales", "Late deliveries", "Canceled"],
        [
            f"{len(d):,}",
            f"R$ {d.sales.sum():,.0f}" if d.sales.count() else "N/A",
            f"{d.late.mean():.1%}" if d.late.count() else "N/A",
            f"{d.status.eq('canceled').sum():,}",
        ],
    ):
        box.metric(key, val)
    t = a["Delivery"].set_index("timing")
    if len(t) == 2 and t.rating.count() == 2:
        st.info(
            f"Rated deliveries  •  On time {t.loc['On time','rating']:.2f} / 5     •     Late {t.loc['Late','rating']:.2f} / 5     •     Compare regions to see where delays were more common."
        )
    left, right = st.columns([3, 2])
    with left:
        chart(m, "month", "sales", "Delivered sales by purchase month · R$", True)
    with right:
        chart(a["Region"].head(8), "region", "sales", "Leading regions · R$")
    st.caption(
        "The late rate only includes orders with both delivery dates. Sales exclude shipping. The first and last months may be incomplete."
    )
    st.dataframe(a["Delivery"], hide_index=True)
elif page == pages[4]:
    chart(
        m,
        "month",
        ["sales", "prior_3"],
        "Sales vs the average of the last three months with data · R$",
        True,
    )
    for key in ["Monthly", "Region", "Payment"]:
        st.subheader(key)
        st.dataframe(a[key], hide_index=True)
elif page == pages[5]:
    chart(
        a["Customers"],
        "purchases",
        "customers",
        "Delivered purchases per known customer",
    )
    st.dataframe(a["Customers"])
    st.dataframe(a["Delivery"])
elif page == pages[6]:
    st.caption("Each order counts toward the category the customer spent the most on.")
    chart(a["Category"].head(10), "category", "sales", "Top categories · R$")
    st.dataframe(a["Category"])
elif page == pages[7]:
    st.write(
        "A sale or a month with missing data can explain a big change. For expensive orders, check how many items the customer bought."
    )
    st.dataframe(m[m.flag != ""], hide_index=True)
    st.write("Orders with unusually high prices compared with the full file")
    st.dataframe(d[d.high_value].head(500))
elif page == pages[9]:
    from review import panel

    panel(st, d)
else:
    for line in summary(d, a, l, h):
        st.write(line)
    st.caption(
        "The data checks and rows set aside cover the full file. Other downloads use your filters."
    )
    for name, data in export(d, a, l, h).items():
        st.download_button(name, data, name)
