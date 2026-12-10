# Walmart Store Sales ETL & Interactive Dashboard

End-to-end data pipeline and browser dashboard analyzing weekly sales across 45 Walmart stores.

## Features
- **Automated ETL (`etl.py`):** Cleans raw CSV records, validates schema and values, logs execution (`pipeline.log`), exports `walmart_for_powerbi.csv`, and loads normalized and summary tables into SQLite (`walmart.db`).
- **Interactive Dashboard (`app.py`):** Built with Streamlit and Altair, connected directly to `walmart.db` with dynamic filters for Year, Store, and Holiday/Normal weeks.
- **Visualizations:** KPI summary cards, Monthly Sales Trend line chart, Top 10 Stores bar chart, Weekly Sales distribution histogram, Year share pie chart, and Holiday vs. Normal donut chart.

## Quickstart
1. Create and activate a virtual environment: `python3 -m venv .venv` and `source .venv/bin/activate`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the ETL pipeline: `python3 etl.py`
4. Launch the dashboard: `streamlit run app.py`

## Deploying to Streamlit Community Cloud
- Push the repo (including `Walmart.csv` and `walmart_for_powerbi.csv`) to GitHub.
- Create a new Streamlit app with `app.py` as the entry point.
- `walmart.db` is git-ignored, so on first load `app.py` builds it automatically: it runs `etl.py`, and if that is not possible it rebuilds the database from `walmart_for_powerbi.csv`. No manual setup is needed.
