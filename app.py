import os
import sqlite3
import subprocess
import sys
import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Walmart Retail Analytics", layout="wide")


def ensure_db():
    needs_etl = not os.path.exists("walmart.db")
    if not needs_etl:
        with sqlite3.connect("walmart.db") as conn:
            cur = conn.execute(
                """
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type='table' AND name IN ('walmart_sales', 'store_summary')
                """
            )
            needs_etl = cur.fetchone()[0] < 2
    if needs_etl:
        subprocess.run([sys.executable, "etl.py"], check=True)


ensure_db()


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


ensure_db()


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
