import logging
from pathlib import Path
import sqlite3
import pandas as pd

# 1. Setup logging to both console and pipeline.log
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log", mode="w"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# 2. Locate raw CSV in current directory
csv_files = [
    f for f in Path(".").glob("*.csv")
    if not f.name.startswith(("walmart_cleaned", "walmart_for_powerbi", "summary_"))
]
if not csv_files:
    raise FileNotFoundError("No raw Walmart CSV file found in current folder.")

input_file = csv_files[0]
logger.info(f"Starting ETL using raw file: {input_file.name}")

# 3. Extract & standardize column names
df = pd.read_csv(input_file)
df.columns = [c.strip() for c in df.columns]
logger.info(f"Loaded {len(df)} rows and {len(df.columns)} columns.")

# 4. Data validation checks
required_cols = [
    "Store", "Date", "Weekly_Sales", "Holiday_Flag",
    "Temperature", "Fuel_Price", "CPI", "Unemployment"
]
missing_cols = [c for c in required_cols if c not in df.columns]
if missing_cols:
    raise ValueError(f"Missing required columns: {missing_cols}")

null_counts = df[required_cols].isnull().sum()
if null_counts.any():
    logger.warning(f"Null values found:\n{null_counts[null_counts > 0]}")

bad_sales = df[df["Weekly_Sales"] <= 0]
if len(bad_sales) > 0:
    logger.warning(f"Found {len(bad_sales)} rows with Weekly_Sales <= 0; removing them.")
    df = df[df["Weekly_Sales"] > 0]

# 5. Remove duplicate rows & parse Date cleanly (DD-MM-YYYY)
before_dedup = len(df)
df = df.drop_duplicates().copy()
logger.info(f"Removed {before_dedup - len(df)} exact duplicate rows.")

df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")
df = df.sort_values(["Store", "Date"]).reset_index(drop=True)

# 6. Enrich & arrange columns for analytics and Power BI
df["Year"] = df["Date"].dt.year
df["Month_Num"] = df["Date"].dt.month
df["Month_Name"] = df["Date"].dt.strftime("%b")
df["Year_Month"] = df["Date"].dt.to_period("M").astype(str)
df["Holiday_Label"] = df["Holiday_Flag"].map({0: "Normal", 1: "Holiday"})

# Quick numerical sanity check on Store 1 (first two weeks of Feb 2010)
s1_check = df[(df["Store"] == 1) & (df["Date"].isin(["2010-02-05", "2010-02-12"]))][
    ["Store", "Date", "Weekly_Sales", "Holiday_Label"]
]
logger.info(f"Store 1 Feb 2010 check:\n{s1_check.to_string(index=False)}")

# 7. Save cleaned CSV for Power BI
powerbi_csv = "walmart_for_powerbi.csv"
df.to_csv(powerbi_csv, index=False)
logger.info(f"Exported {len(df)} rows to {powerbi_csv}")

# 8. Save to SQLite database (walmart.db)
db_path = "walmart.db"
with sqlite3.connect(db_path) as conn:
    df.to_sql("walmart_sales", conn, if_exists="replace", index=False)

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
    store_summary.to_sql("store_summary", conn, if_exists="replace", index=False)

logger.info(f"Saved tables 'walmart_sales' and 'store_summary' to {db_path}")
logger.info("ETL pipeline completed successfully.")
