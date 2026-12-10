import pandas as pd

df = pd.read_csv("walmart_cleaned_for_powerbi.csv")
df["Date"] = pd.to_datetime(df["Date"])

total_sales = df["Weekly_Sales"].sum()
avg_weekly_sales = df["Weekly_Sales"].mean()

holiday_stats = df.groupby("Holiday_Label")["Weekly_Sales"].agg(["count", "mean", "sum"])
top_stores = df.groupby("Store")["Weekly_Sales"].sum().sort_values(ascending=False).head(5)
bottom_stores = df.groupby("Store")["Weekly_Sales"].sum().sort_values(ascending=True).head(5)

print(f"Total Sales: ${total_sales:,.2f}")
print(f"Average Weekly Sales (per store-week): ${avg_weekly_sales:,.2f}")
print("\nHoliday vs Normal Breakdown:\n", holiday_stats)
print("\nTop 5 Stores by Total Sales:\n", top_stores)
print("\nBottom 5 Stores by Total Sales:\n", bottom_stores)
