# SalesPulse Dashboard

A lightweight, real-time dashboard built with Streamlit that visualizes sales data directly from the warehouse.

## Features

- **KPI Summary**: Total revenue, orders, average order value, unique customers, and more
- **Revenue Trends**: Interactive time-series charts with daily, weekly, or monthly granularity
- **Channel Breakdown**: Visual comparison of B2B vs D2C performance with pie and bar charts
- **Top Products**: Ranked product performance by revenue
- **Real-time Updates**: Reads directly from the warehouse and updates dynamically
- **Date Filtering**: Filter data by custom date ranges
- **Auto-refresh**: Optional automatic refresh at configurable intervals

## Installation

Install required dependencies:

```bash
pip install -r requirements.txt
```

Required packages:
- `streamlit>=1.28.0`
- `pandas>=2.0.0`
- `plotly>=5.17.0`

## Setup

### 1. Create Sample Data (Optional)

If you don't have data yet, create sample data:

```bash
python examples/dashboard_setup_example.py
```

This will create a database at `data/salespulse.duckdb` with sample sales data.

### 2. Launch Dashboard

Run the dashboard using one of these methods:

**Option 1: Using the launcher script**
```bash
streamlit run dashboard.py
```

**Option 2: Direct Streamlit command**
```bash
streamlit run salespulse/dashboards/streamlit_app.py
```

**Option 3: Using a custom database path**
```bash
streamlit run salespulse/dashboards/streamlit_app.py -- --db-path=/path/to/your/database.duckdb
```

The dashboard will open in your default web browser at `http://localhost:8501`.

## Usage

### Configuration

Use the sidebar to configure the dashboard:

- **Database Path**: Enter the path to your DuckDB database file, or leave empty for in-memory database
- **Date Range Filter**: Enable and select a date range to filter all metrics
- **Time Grain**: Choose daily, weekly, or monthly granularity for trend charts
- **Auto Refresh**: Enable automatic refresh at configurable intervals

### Dashboard Sections

1. **KPI Summary**: Key performance indicators displayed as metrics
2. **Revenue Trends**: Line chart showing revenue over time with cumulative revenue
3. **Channel Breakdown**: Visual comparison of B2B and D2C channels
4. **Top Products**: Bar chart and table of top-performing products

## Architecture

The dashboard:

- **Reads directly from the warehouse** using `SQLQueryInterface` and `StorageBackend`
- **No intermediate caching** - all data is queried fresh from the database
- **Lightweight and fast** - uses efficient SQL queries and Streamlit's native components
- **Clarity over polish** - clean, simple visualizations that focus on data insights

## Customization

### Using Your Own Database

1. Point the dashboard to your database file using the sidebar
2. Ensure your database has the standard SalesPulse schema:
   - `orders` table
   - `customers` table
   - `products` table
   - `channels` table

### Adding Custom Visualizations

Edit `salespulse/dashboards/streamlit_app.py` to add new charts or metrics. The dashboard uses:
- **Plotly Express** for quick chart generation
- **Streamlit components** for interactive widgets
- **SQL queries** via `SQLQueryInterface` for data access

## Troubleshooting

**"No data available" message**
- Ensure your database path is correct
- Check that your database contains data for the selected date range
- Verify the database schema matches the expected structure

**Database connection errors**
- Ensure the database file path is accessible
- Check file permissions
- For in-memory database, ensure data is loaded before viewing

**Missing visualizations**
- Verify that data exists for the selected time period
- Check that date filters are set correctly
- Ensure your database has sufficient data for the selected grain (e.g., weekly requires multiple weeks of data)

## Example Queries Used

The dashboard uses these SQL queries (via `SQLQueryInterface`):

- KPI Summary: Aggregated metrics from orders table
- Revenue Trends: `revenue_trends_over_time()` with time grain
- Channel Breakdown: `b2b_vs_d2c_performance()`
- Top Products: `top_products()` with limit

All queries support date filtering and read directly from the warehouse.

