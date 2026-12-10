import sqlite3
import subprocess
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "walmart.db"
CLEAN_CSV = APP_DIR / "walmart_for_powerbi.csv"

st.set_page_config(page_title="Walmart Retail Analytics", layout="wide")


def _tables_exist() -> bool:
    if not DB_PATH.exists():
        return False
    with sqlite3.connect(DB_PATH) as conn:
        count = conn.execute(
            """
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type='table' AND name IN ('walmart_sales', 'store_summary')
            """
        ).fetchone()[0]
    return count == 2


def _build_db_from_clean_csv() -> None:
    """Fallback: rebuild walmart.db from the cleaned CSV that ships with the repo."""
    df = pd.read_csv(CLEAN_CSV)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values(["Store", "Date"]).reset_index(drop=True)

    store_summary = (
        df.groupby("Store", as_index=False)
        .agg(
            Total_Sales=("Weekly_Sales", "sum"),
            Avg_Weekly_Sales=("Weekly_Sales", "mean"),
            Avg_Fuel_Price=("Fuel_Price", "mean"),
            Weeks_Count=("Weekly_Sales", "count"),
        )
        .sort_values("Total_Sales", ascending=False)
    )

    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("walmart_sales", conn, if_exists="replace", index=False)
        store_summary.to_sql("store_summary", conn, if_exists="replace", index=False)


@st.cache_resource(show_spinner=False)
def ensure_db() -> str | None:
    """Make sure the SQLite tables exist before the dashboard reads them.

    Cached with ``cache_resource`` so the existence check (and the possible
    ETL rebuild) runs only once per server process instead of on every
    Streamlit rerun. Returns an error message on failure, else ``None``.
    """
    if _tables_exist():
        return None

    try:
        subprocess.run(
            [sys.executable, str(APP_DIR / "etl.py")],
            cwd=APP_DIR,
            check=True,
            capture_output=True,
            text=True,
        )
    except (subprocess.CalledProcessError, OSError) as exc:
        if CLEAN_CSV.exists():
            _build_db_from_clean_csv()
        else:
            detail = getattr(exc, "stderr", None) or str(exc)
            return (
                "Could not build the SQLite database (walmart.db).\n\n"
                f"Details: {detail}"
            )

    if not _tables_exist():
        return "The database was created but the expected tables are missing."
    return None


_db_error = ensure_db()
if _db_error:
    st.error(_db_error)
    st.stop()


@st.cache_data
def load_from_db(db_path: str):
    with sqlite3.connect(db_path) as conn:
        sales_df = pd.read_sql("SELECT * FROM walmart_sales", conn)
        store_df = pd.read_sql("SELECT * FROM store_summary", conn)
    sales_df["Date"] = pd.to_datetime(sales_df["Date"])
    return sales_df, store_df


df, store_summary = load_from_db(str(DB_PATH))

st.title("Walmart Store Sales Dashboard (45 Stores)")
st.caption("Powered by Python ETL + SQLite (walmart.db)")

# Sidebar filters
st.sidebar.header("Dashboard Filters")
years = sorted(df["Year"].unique())
selected_years = st.sidebar.multiselect("Year(s)", years, default=years)

stores = sorted(df["Store"].unique())
selected_stores = st.sidebar.multiselect("Store(s)", stores, default=stores)

holiday_choice = st.sidebar.radio("Week Type", ["All", "Holiday", "Normal"])

base = df[
    (df["Year"].isin(selected_years)) &
    (df["Store"].isin(selected_stores))
]

filtered = base.copy()
if holiday_choice != "All":
    filtered = filtered[filtered["Holiday_Label"] == holiday_choice]

if filtered.empty:
    st.warning("No records match your current filters. Select at least one Year and Store.")
    st.stop()

# Top KPI Cards
total_sales = filtered["Weekly_Sales"].sum()
avg_sales = filtered["Weekly_Sales"].mean()
all_avg = base["Weekly_Sales"].mean()
hol_avg = base[base["Holiday_Flag"] == 1]["Weekly_Sales"].mean()
norm_avg = base[base["Holiday_Flag"] == 0]["Weekly_Sales"].mean()
lift_pct = (
    ((hol_avg - norm_avg) / norm_avg * 100)
    if pd.notna(hol_avg) and pd.notna(norm_avg) and norm_avg > 0
    else 0
)

if holiday_choice == "Holiday":
    week_metric_label = "Holiday Avg Sales"
    week_metric_val = hol_avg
    week_metric_delta = (
        f"{lift_pct:+.1f}% vs Normal"
        if pd.notna(hol_avg) and pd.notna(norm_avg) and norm_avg > 0
        else None
    )
elif holiday_choice == "Normal":
    week_metric_label = "Normal Avg Sales"
    week_metric_val = norm_avg
    week_metric_delta = (
        f"{-lift_pct:+.1f}% vs Holiday"
        if pd.notna(norm_avg) and pd.notna(hol_avg) and hol_avg > 0
        else None
    )
else:
    week_metric_label = "All Weeks Avg Sales"
    week_metric_val = all_avg
    week_metric_delta = (
        f"Holiday {lift_pct:+.1f}% vs Normal"
        if pd.notna(hol_avg) and pd.notna(norm_avg) and norm_avg > 0
        else None
    )

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Sales", f"${total_sales:,.0f}")
c2.metric("Avg Weekly Sales", f"${avg_sales:,.0f}")
c3.metric(
    week_metric_label,
    f"${week_metric_val:,.0f}" if pd.notna(week_metric_val) else "N/A",
    week_metric_delta,
)
c4.metric("Active Stores", f"{filtered['Store'].nunique()} / 45")

st.divider()

# Row 1: Line Chart + Horizontal Bar Chart
r1_left, r1_right = st.columns([1.4, 1])

with r1_left:
    st.subheader("Monthly Sales Trend (Line Chart)")
    monthly = (
        filtered.groupby(["Year", "Month_Num", "Year_Month"], as_index=False)["Weekly_Sales"]
        .sum()
        .sort_values(["Year", "Month_Num"])
    )
    line = (
        alt.Chart(monthly)
        .mark_line(point=True)
        .encode(
            x=alt.X("Year_Month:N", title="Month", sort=monthly["Year_Month"].tolist()),
            y=alt.Y("Weekly_Sales:Q", title="Total Sales ($)", scale=alt.Scale(zero=False)),
            tooltip=["Year_Month", alt.Tooltip("Weekly_Sales:Q", format="$,.0f")],
        )
        .properties(height=300)
    )
    st.altair_chart(line, width="stretch")

with r1_right:
    st.subheader("Top 10 Stores (Bar Chart)")
    top10 = (
        filtered.groupby("Store", as_index=False)["Weekly_Sales"]
        .sum()
        .sort_values("Weekly_Sales", ascending=False)
        .head(10)
    )
    top10["Store"] = top10["Store"].astype(str)
    bar = (
        alt.Chart(top10)
        .mark_bar()
        .encode(
            x=alt.X("Weekly_Sales:Q", title="Total Sales ($)"),
            y=alt.Y("Store:N", sort="-x", title="Store ID"),
            tooltip=["Store", alt.Tooltip("Weekly_Sales:Q", format="$,.0f")],
        )
        .properties(height=300)
    )
    st.altair_chart(bar, width="stretch")

st.divider()

# Row 2: Histogram + Pie Chart + Donut Chart
r2_col1, r2_col2, r2_col3 = st.columns([1.2, 1, 1])

with r2_col1:
    st.subheader("Weekly Sales Distribution (Histogram)")
    hist = (
        alt.Chart(filtered)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("Weekly_Sales:Q", bin=alt.Bin(maxbins=20), title="Weekly Sales Range ($)"),
            y=alt.Y("count():Q", title="Number of Weeks"),
            tooltip=[
                alt.Tooltip("Weekly_Sales:Q", bin=alt.Bin(maxbins=20), title="Sales Bucket ($)"),
                alt.Tooltip("count():Q", title="Weeks Count"),
            ],
        )
        .properties(height=300)
    )
    st.altair_chart(hist, width="stretch")

with r2_col2:
    st.subheader("Sales Share by Year (Pie Chart)")
    year_share = filtered.groupby("Year", as_index=False)["Weekly_Sales"].sum()
    year_share["Year"] = year_share["Year"].astype(str)
    pie = (
        alt.Chart(year_share)
        .mark_arc(outerRadius=110)
        .encode(
            theta=alt.Theta("Weekly_Sales:Q"),
            color=alt.Color("Year:N", title="Year"),
            tooltip=["Year", alt.Tooltip("Weekly_Sales:Q", format="$,.0f")],
        )
        .properties(height=300)
    )
    st.altair_chart(pie, width="stretch")

with r2_col3:
    st.subheader("Holiday vs. Normal Share (Donut Chart)")
    hol_share = base.groupby("Holiday_Label", as_index=False)["Weekly_Sales"].sum()
    donut = (
        alt.Chart(hol_share)
        .mark_arc(innerRadius=60, outerRadius=110)
        .encode(
            theta=alt.Theta("Weekly_Sales:Q"),
            color=alt.Color("Holiday_Label:N", title="Week Type"),
            tooltip=["Holiday_Label", alt.Tooltip("Weekly_Sales:Q", format="$,.0f")],
        )
        .properties(height=300)
    )
    st.altair_chart(donut, width="stretch")

with st.expander("Store Summary Table (from SQLite)"):
    st.dataframe(store_summary, width="stretch")
