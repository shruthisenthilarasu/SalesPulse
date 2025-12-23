"""
Streamlit Dashboard for SalesPulse.

A lightweight, clear dashboard that reads directly from the warehouse
and displays revenue trends, channel breakdowns, and KPI summaries.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from salespulse.storage import DuckDBBackend, SQLQueryInterface
from salespulse.analytics import TimeAggregator, TOTAL_REVENUE, AVERAGE_ORDER_VALUE, ORDER_COUNT


def get_storage_connection(db_path: str = None, in_memory: bool = False):
    """Get or create storage connection."""
    # Use a simple key - Streamlit will handle session state per user
    storage_key = 'storage_connection'
    
    if storage_key not in st.session_state:
        try:
            if db_path and db_path.strip():
                st.session_state[storage_key] = DuckDBBackend(db_path=Path(db_path.strip()))
                st.session_state[storage_key].initialize()
            else:
                st.session_state[storage_key] = DuckDBBackend(in_memory=in_memory)
                # Initialize in-memory database
                st.session_state[storage_key].initialize()
        except Exception as e:
            st.error(f"Failed to connect to database: {str(e)}")
            raise
    
    return st.session_state[storage_key]


def get_sql_interface(storage):
    """Get SQL query interface."""
    sql_key = 'sql_interface'
    if sql_key not in st.session_state:
        st.session_state[sql_key] = SQLQueryInterface(storage)
    return st.session_state[sql_key]


def get_time_aggregator(storage):
    """Get time aggregator."""
    agg_key = 'time_aggregator'
    if agg_key not in st.session_state:
        st.session_state[agg_key] = TimeAggregator(storage)
    return st.session_state[agg_key]


def load_kpi_summary(sql, start_date=None, end_date=None):
    """Load KPI summary data."""
    query = """
        SELECT
            SUM(revenue) as total_revenue,
            COUNT(*) as total_orders,
            AVG(revenue) as avg_order_value,
            COUNT(DISTINCT customer_id) as unique_customers,
            COUNT(DISTINCT product_id) as unique_products,
            COUNT(DISTINCT channel_id) as unique_channels,
            SUM(quantity) as total_quantity
        FROM orders
    """
    
    if start_date or end_date:
        conditions = []
        if start_date:
            conditions.append(f"timestamp >= '{start_date.isoformat()}'")
        if end_date:
            conditions.append(f"timestamp <= '{end_date.isoformat()}'")
        query += f" WHERE {' AND '.join(conditions)}"
    
    result = sql.execute(query)
    return result.rows[0] if result.rows else {}


def load_revenue_trends(sql, grain='daily', start_date=None, end_date=None):
    """Load revenue trends data."""
    result = sql.revenue_trends_over_time(
        grain=grain,
        start_date=start_date,
        end_date=end_date
    )
    return pd.DataFrame(result.rows)


def load_channel_breakdown(sql, start_date=None, end_date=None):
    """Load channel breakdown data."""
    result = sql.b2b_vs_d2c_performance(
        start_date=start_date,
        end_date=end_date
    )
    return pd.DataFrame(result.rows)


def load_top_products(sql, limit=10, start_date=None, end_date=None):
    """Load top products data."""
    result = sql.top_products(
        limit=limit,
        start_date=start_date,
        end_date=end_date
    )
    return pd.DataFrame(result.rows)


def main():
    """Main Streamlit dashboard application."""
    st.set_page_config(
        page_title="SalesPulse Dashboard",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📊 SalesPulse Dashboard")
    st.markdown("Real-time sales analytics from your data warehouse")
    
    # Sidebar configuration
    st.sidebar.header("Configuration")
    
    # Database path (optional)
    db_path = st.sidebar.text_input(
        "Database Path (leave empty for in-memory)",
        value="",
        help="Path to DuckDB database file, or leave empty for in-memory database"
    )
    
    # Date range filter
    st.sidebar.subheader("Date Range")
    use_date_filter = st.sidebar.checkbox("Filter by date range", value=False)
    
    if use_date_filter:
        date_range = st.sidebar.date_input(
            "Select date range",
            value=(datetime.now().date() - timedelta(days=30), datetime.now().date()),
            min_value=datetime(2020, 1, 1).date(),
            max_value=datetime.now().date()
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date = datetime.combine(date_range[0], datetime.min.time())
            end_date = datetime.combine(date_range[1], datetime.max.time())
        elif isinstance(date_range, tuple) and len(date_range) == 1:
            # Single date selected
            start_date = datetime.combine(date_range[0], datetime.min.time())
            end_date = datetime.combine(date_range[0], datetime.max.time())
        else:
            start_date = None
            end_date = None
    else:
        start_date = None
        end_date = None
    
    # Time grain selection
    time_grain = st.sidebar.selectbox(
        "Time Grain for Trends",
        options=['daily', 'weekly', 'monthly'],
        index=0
    )
    
    # Initialize connections
    try:
        use_db_path = db_path.strip() if db_path and db_path.strip() else None
        if use_db_path:
            storage = get_storage_connection(db_path=use_db_path, in_memory=False)
        else:
            storage = get_storage_connection(in_memory=True)
            st.sidebar.warning("⚠️ Using in-memory database. Data will be lost on refresh.")
        
        sql = get_sql_interface(storage)
        
        # Main content
        st.header("KPI Summary")
        
        # Load and display KPIs
        kpi_data = load_kpi_summary(sql, start_date, end_date)
        
        if kpi_data:
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "Total Revenue",
                    f"${kpi_data.get('total_revenue', 0):,.2f}"
                )
            
            with col2:
                st.metric(
                    "Total Orders",
                    f"{kpi_data.get('total_orders', 0):,}"
                )
            
            with col3:
                st.metric(
                    "Avg Order Value",
                    f"${kpi_data.get('avg_order_value', 0):,.2f}"
                )
            
            with col4:
                st.metric(
                    "Unique Customers",
                    f"{kpi_data.get('unique_customers', 0):,}"
                )
            
            # Additional metrics row
            col5, col6, col7 = st.columns(3)
            
            with col5:
                st.metric(
                    "Unique Products",
                    f"{kpi_data.get('unique_products', 0):,}"
                )
            
            with col6:
                st.metric(
                    "Total Quantity",
                    f"{kpi_data.get('total_quantity', 0):,}"
                )
            
            with col7:
                st.metric(
                    "Unique Channels",
                    f"{kpi_data.get('unique_channels', 0):,}"
                )
        else:
            st.warning("No data available for the selected date range.")
            return
        
        # Revenue Trends Chart
        st.header("Revenue Trends")
        
        trends_df = load_revenue_trends(sql, grain=time_grain, start_date=start_date, end_date=end_date)
        
        if not trends_df.empty:
            # Convert date column to datetime if it's a string
            if 'date' in trends_df.columns:
                trends_df['date'] = pd.to_datetime(trends_df['date'])
                trends_df = trends_df.sort_values('date')
            
            fig = px.line(
                trends_df,
                x='date',
                y='total_revenue',
                title=f'Revenue Trend ({time_grain.capitalize()})',
                labels={'total_revenue': 'Revenue ($)', 'date': 'Date'}
            )
            fig.update_layout(
                hovermode='x unified',
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Show cumulative revenue
            if 'cumulative_revenue' in trends_df.columns:
                fig_cum = px.line(
                    trends_df,
                    x='date',
                    y='cumulative_revenue',
                    title='Cumulative Revenue',
                    labels={'cumulative_revenue': 'Cumulative Revenue ($)', 'date': 'Date'}
                )
                fig_cum.update_layout(hovermode='x unified', height=400)
                st.plotly_chart(fig_cum, use_container_width=True)
        else:
            st.info("No trend data available for the selected date range.")
        
        # Channel Breakdown
        st.header("Channel Breakdown")
        
        channel_df = load_channel_breakdown(sql, start_date=start_date, end_date=end_date)
        
        if not channel_df.empty:
            col1, col2 = st.columns(2)
            
            with col1:
                # Pie chart for revenue by channel
                fig_pie = px.pie(
                    channel_df,
                    values='total_revenue',
                    names='channel_type',
                    title='Revenue by Channel Type'
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                # Bar chart for channel comparison
                fig_bar = px.bar(
                    channel_df,
                    x='channel_type',
                    y='total_revenue',
                    title='Revenue by Channel Type',
                    labels={'total_revenue': 'Revenue ($)', 'channel_type': 'Channel Type'},
                    color='channel_type'
                )
                fig_bar.update_layout(showlegend=False, height=400)
                st.plotly_chart(fig_bar, use_container_width=True)
            
            # Channel metrics table
            st.subheader("Channel Metrics")
            display_columns = ['channel_type', 'total_revenue', 'order_count', 
                             'avg_order_value', 'unique_customers', 'unique_products']
            available_columns = [col for col in display_columns if col in channel_df.columns]
            st.dataframe(
                channel_df[available_columns].style.format({
                    'total_revenue': '${:,.2f}',
                    'avg_order_value': '${:,.2f}'
                }),
                use_container_width=True
            )
        else:
            st.info("No channel data available.")
        
        # Top Products
        st.header("Top Products")
        
        top_n = st.slider("Number of top products to show", 5, 20, 10)
        products_df = load_top_products(sql, limit=top_n, start_date=start_date, end_date=end_date)
        
        if not products_df.empty:
            # Bar chart for top products
            fig_products = px.bar(
                products_df,
                x='product_id',
                y='total_revenue',
                title=f'Top {top_n} Products by Revenue',
                labels={'total_revenue': 'Revenue ($)', 'product_id': 'Product ID'},
                color='total_revenue',
                color_continuous_scale='Blues'
            )
            fig_products.update_layout(height=400, xaxis={'categoryorder': 'total descending'})
            st.plotly_chart(fig_products, use_container_width=True)
            
            # Products table
            display_cols = ['product_id', 'total_revenue', 'order_count', 
                          'avg_price', 'total_quantity']
            if 'revenue_percentage' in products_df.columns:
                display_cols.append('revenue_percentage')
            available_cols = [col for col in display_cols if col in products_df.columns]
            
            st.dataframe(
                products_df[available_cols].style.format({
                    'total_revenue': '${:,.2f}',
                    'avg_price': '${:,.2f}',
                    'revenue_percentage': '{:.2f}%'
                }),
                use_container_width=True
            )
        else:
            st.info("No product data available.")
        
        # Auto-refresh option
        st.sidebar.subheader("Auto Refresh")
        auto_refresh = st.sidebar.checkbox("Enable auto-refresh", value=False)
        refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 30, 300, 60)
        
        if auto_refresh:
            st.sidebar.info(f"Dashboard will refresh every {refresh_interval} seconds")
            import time
            time.sleep(refresh_interval)
            st.rerun()
        
    except Exception as e:
        st.error(f"Error connecting to database: {str(e)}")
        st.info("""
        **Setup Instructions:**
        1. Make sure you have data in your database
        2. If using a file database, provide the correct path in the sidebar
        3. If using in-memory database, load data first using the ingestion pipeline
        """)


if __name__ == "__main__":
    main()

