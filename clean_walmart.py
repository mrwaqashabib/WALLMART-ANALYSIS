from pathlib import Path
import pandas as pd

# 1. Find the Walmart CSV file automatically in the current folder
csv_files = list(Path(".").glob("*.csv"))
raw_candidates = [f for f in csv_files if not f.name.startswith("walmart_cleaned")]

if not raw_candidates:
    raise FileNotFoundError("No raw CSV file found in current folder. Put your Walmart CSV here first.")

input_file = raw_candidates[0]
print(f"Reading file: {input_file.name}")

# 2. Load raw data and clean column names
df = pd.read_csv(input_file)
df.columns = [col.strip() for col in df.columns]

# 3. Parse Date properly (DD-MM-YYYY)
df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")

# 4. Remove duplicates & check missing values
before_rows = len(df)
df = df.drop_duplicates()
print(f"Removed {before_rows - len(df)} duplicate rows.")
print("Missing values:\n", df.isnull().sum())

# 5. Add clean time & holiday columns for Power BI
df["Year"] = df["Date"].dt.year
df["Month_Num"] = df["Date"].dt.month
df["Month_Name"] = df["Date"].dt.strftime("%b")
df["Year_Month"] = df["Date"].dt.to_period("M").astype(str)
df["Holiday_Label"] = df["Holiday_Flag"].map({0: "Normal", 1: "Holiday"})

# 6. Sort cleanly by Store and Date
df = df.sort_values(["Store", "Date"]).reset_index(drop=True)

# 7. Quick numerical dry run on Store 1 (Feb 5 vs Feb 12, 2010)
s1 = df[(df["Store"] == 1) & (df["Date"].isin(["2010-02-05", "2010-02-12"]))][
    ["Store", "Date", "Weekly_Sales", "Holiday_Label"]
]
print("\nStore 1 Feb 2010 dry run:\n", s1)

# 8. Export clean CSV for Power BI
output_file = "walmart_cleaned_for_powerbi.csv"
df.to_csv(output_file, index=False)
print(f"\nSaved {len(df)} rows and {len(df.columns)} columns to {output_file}")
