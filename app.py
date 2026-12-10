import sqlite3
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Walmart Retail Analytics", layout="wide")

@st.cache_data
def load_from_db():
    with sqlite3.connect("walmart.db") as conn:
        sales_df = pd.read_sql("SELECT * FROM walmart_sales", conn)
        store_df = pd.read_sql("SELECT * FROM store_summary", conn)
    sales_df["Date"] = pd.to_datetime(sales_df["Date"])
    return sales_df, store_df

df, store_summary = load_from_db()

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
hol_avg = base[base["Holiday_Label"] == "Holiday"]["Weekly_Sales"].mean()
norm_avg = base[base["Holiday_Label"] == "Normal"]["Weekly_Sales"].mean()
lift_pct = ((hol_avg - norm_avg) / norm_avg * 100) if pd.notna(hol_avg) and pd.notna(norm_avg) and norm_avg > 0 else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Sales", f"${total_sales:,.0f}")
c2.metric("Avg Weekly Sales", f"${avg_sales:,.0f}")
c3.metric("Holiday Avg Sales", f"${hol_avg:,.0f}" if pd.notna(hol_avg) else "N/A", f"{lift_pct:+.1f}% vs Normal" if pd.notna(hol_avg) else None)
c4.metric("Active Stores", f"{filtered['Store'].nunique()} / 45")

st.divider()

# Row 1: Line Chart + Horizontal Bar Chart
r1_left, r1_right = st.columns([1.4, 1])

with r1_left:
    st.subheader("Monthly Sales Trend (Line Chart)")
    monthly = (
        filtered.groupby("Year_Month", as_index=False)["Weekly_Sales"]
        .sum()
        .sort_values("Year_Month")
    )
    line = (
        alt.Chart(monthly)
        .mark_line(point=True)
        .encode(
            x=alt.X("Year_Month:N", title="Month"),
            y=alt.Y("Weekly_Sales:Q", title="Total Sales ($)", scale=alt.Scale(zero=False)),
            tooltip=["Year_Month", alt.Tooltip("Weekly_Sales:Q", format="$,.0f")],
        )
        .properties(height=300)
    )
    st.altair_chart(line, use_container_width=True)

with r1_right:
    st.subheader("Top 10 Stores (Bar Chart)")
    year_df = df[df["Year"].isin(selected_years)]
    top10 = (
        year_df.groupby("Store", as_index=False)["Weekly_Sales"]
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
    st.altair_chart(bar, use_container_width=True)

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
    st.altair_chart(hist, use_container_width=True)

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
    st.altair_chart(pie, use_container_width=True)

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
    st.altair_chart(donut, use_container_width=True)

with st.expander("Store Summary Table (from SQLite)"):
    st.dataframe(store_summary, use_container_width=True)
