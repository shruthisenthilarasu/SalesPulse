"""
Example usage of SalesPulse SQL Query Interface.

Demonstrates how to use the SQL interface for direct querying,
including example queries for common analytical tasks.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.storage import DuckDBBackend, SQLQueryInterface, QueryError
from salespulse.models import Order, Customer, Product, Channel, ChannelType


def create_sample_data(storage: DuckDBBackend):
    """Create sample data for demonstration."""
    # Create reference data
    customers = [
        Customer("CUST-001", "Acme Corp", "sales@acme.com", ChannelType.B2B),
        Customer("CUST-002", "Retail Store", "info@retail.com", ChannelType.D2C),
        Customer("CUST-003", "Online Buyer", "buyer@example.com", ChannelType.D2C),
    ]
    
    products = [
        Product("PROD-001", "Premium Widget", "WID-PREM-001", 299.99),
        Product("PROD-002", "Standard Widget", "WID-STD-002", 149.50),
        Product("PROD-003", "Basic Widget", "WID-BASIC-003", 79.99),
    ]
    
    channels = [
        Channel("CH-B2B", "Enterprise Sales", ChannelType.B2B),
        Channel("CH-D2C-ONLINE", "Online Store", ChannelType.D2C),
        Channel("CH-D2C-RETAIL", "Retail Store", ChannelType.D2C),
    ]
    
    for customer in customers:
        storage.insert_customer(customer)
    for product in products:
        storage.insert_product(product)
    for channel in channels:
        storage.insert_channel(channel)
    
    # Create orders
    base_date = datetime(2024, 1, 1, 12, 0, 0)
    orders = []
    
    # B2B orders (larger, less frequent)
    for i in range(10):
        date = base_date + timedelta(days=i*3)
        orders.append(Order(
            order_id=f"B2B-ORD-{i+1:03d}",
            customer_id="CUST-001",
            product_id="PROD-001" if i % 2 == 0 else "PROD-002",
            channel_id="CH-B2B",
            timestamp=date,
            revenue=1000.0 + (i * 100),
            quantity=10 + i,
            channel_type=ChannelType.B2B
        ))
    
    # D2C orders (smaller, more frequent)
    for i in range(30):
        date = base_date + timedelta(days=i)
        channel_id = "CH-D2C-ONLINE" if i % 2 == 0 else "CH-D2C-RETAIL"
        customer_id = "CUST-002" if i % 3 == 0 else "CUST-003"
        orders.append(Order(
            order_id=f"D2C-ORD-{i+1:03d}",
            customer_id=customer_id,
            product_id=f"PROD-{(i % 3) + 1:03d}",
            channel_id=channel_id,
            timestamp=date,
            revenue=100.0 + (i * 10),
            quantity=1,
            channel_type=ChannelType.D2C
        ))
    
    storage.insert_orders(orders)
    print(f"✓ Created {len(orders)} sample orders")
    print(f"  - {len([o for o in orders if o.channel_type == ChannelType.B2B])} B2B orders")
    print(f"  - {len([o for o in orders if o.channel_type == ChannelType.D2C])} D2C orders")


def main():
    """Demonstrate SQL query interface."""
    
    print("=" * 60)
    print("SalesPulse SQL Query Interface Example")
    print("=" * 60)
    
    # Initialize storage and SQL interface
    print("\n1. Setting up database and SQL interface...")
    print("-" * 60)
    storage = DuckDBBackend(in_memory=True)
    storage.initialize()
    create_sample_data(storage)
    
    sql = SQLQueryInterface(storage)
    
    # Example 1: List tables
    print("\n2. Listing Available Tables")
    print("-" * 60)
    tables = sql.list_tables()
    print(f"Available tables ({tables.row_count}):")
    for row in tables.rows:
        print(f"  - {row['table_name']}")
    
    # Example 2: Custom SQL query
    print("\n3. Custom SQL Query - Simple SELECT")
    print("-" * 60)
    result = sql.execute("SELECT COUNT(*) as total_orders FROM orders")
    print(f"Total orders: {result.rows[0]['total_orders']}")
    
    # Example 3: B2B vs D2C Performance
    print("\n4. B2B vs D2C Performance Comparison")
    print("-" * 60)
    comparison = sql.b2b_vs_d2c_performance(
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 31)
    )
    
    print(f"\nColumns: {', '.join(comparison.columns)}")
    print("\nResults:")
    for row in comparison.rows:
        print(f"  {row['channel_type']}:")
        print(f"    Total Revenue: ${row['total_revenue']:,.2f}")
        print(f"    Orders: {row['order_count']}")
        print(f"    Avg Order Value: ${row['avg_order_value']:,.2f}")
        print(f"    Unique Customers: {row['unique_customers']}")
        print(f"    Unique Products: {row['unique_products']}")
    
    # Example 4: Top Products
    print("\n5. Top Products by Revenue")
    print("-" * 60)
    top_products = sql.top_products(limit=5)
    
    print(f"\nTop {top_products.row_count} products:")
    for i, row in enumerate(top_products.rows, 1):
        print(f"  {i}. {row['product_id']}:")
        print(f"     Revenue: ${row['total_revenue']:,.2f}")
        print(f"     Orders: {row['order_count']}")
        print(f"     Avg Price: ${row['avg_price']:,.2f}")
        print(f"     Revenue %: {row.get('revenue_percentage', 'N/A')}%")
    
    # Example 5: Revenue Trends Over Time
    print("\n6. Revenue Trends Over Time (Daily)")
    print("-" * 60)
    trends = sql.revenue_trends_over_time(
        grain='daily',
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 15)
    )
    
    print(f"\nDaily revenue trends ({trends.row_count} days):")
    print(f"{'Date':<12} {'Revenue':<12} {'Orders':<8} {'Cumulative':<12}")
    print("-" * 50)
    for row in trends.rows[:10]:  # Show first 10
        date_str = str(row['date'])[:10]
        print(f"{date_str:<12} ${row['total_revenue']:<11,.2f} {row['order_count']:<8} ${row['cumulative_revenue']:<11,.2f}")
    if trends.row_count > 10:
        print(f"... and {trends.row_count - 10} more days")
    
    # Example 6: Revenue Trends by Channel Type
    print("\n7. Revenue Trends by Channel Type (Monthly)")
    print("-" * 60)
    b2b_trends = sql.revenue_trends_over_time(
        grain='monthly',
        channel_type='B2B'
    )
    d2c_trends = sql.revenue_trends_over_time(
        grain='monthly',
        channel_type='D2C'
    )
    
    print("\nB2B Monthly Revenue:")
    for row in b2b_trends.rows:
        print(f"  {row['date']}: ${row['total_revenue']:,.2f} ({row['order_count']} orders)")
    
    print("\nD2C Monthly Revenue:")
    for row in d2c_trends.rows:
        print(f"  {row['date']}: ${row['total_revenue']:,.2f} ({row['order_count']} orders)")
    
    # Example 7: Customer Lifetime Value
    print("\n8. Customer Lifetime Value (Top Customers)")
    print("-" * 60)
    clv = sql.customer_lifetime_value(limit=5)
    
    print(f"\nTop {clv.row_count} customers by lifetime value:")
    for i, row in enumerate(clv.rows, 1):
        print(f"  {i}. {row['customer_id']}:")
        print(f"     Total Revenue: ${row['total_revenue']:,.2f}")
        print(f"     Orders: {row['order_count']}")
        print(f"     Avg Order Value: ${row['avg_order_value']:,.2f}")
        if row.get('days_active'):
            print(f"     Days Active: {int(row['days_active'])}")
    
    # Example 8: Channel Performance Detailed
    print("\n9. Detailed Channel Performance")
    print("-" * 60)
    channel_perf = sql.channel_performance_detailed()
    
    print(f"\nChannel Performance ({channel_perf.row_count} channels):")
    for row in channel_perf.rows:
        print(f"  {row['channel_id']} ({row['channel_type']}):")
        print(f"    Revenue: ${row['total_revenue']:,.2f}")
        print(f"    Orders: {row['order_count']}")
        print(f"    Revenue per Customer: ${row.get('revenue_per_customer', 0):,.2f}")
    
    # Example 9: Monthly Comparison with MoM Change
    print("\n10. Monthly Comparison (Month-over-Month)")
    print("-" * 60)
    monthly = sql.monthly_comparison(year=2024)
    
    print(f"\nMonthly Performance for 2024:")
    print(f"{'Month':<8} {'Revenue':<12} {'Orders':<8} {'MoM Change':<15} {'MoM %':<10}")
    print("-" * 60)
    for row in monthly.rows:
        month = int(row['month'])
        mom_change = row.get('mom_change') or 0
        mom_pct = row.get('mom_change_percentage')
        mom_pct_str = f"{mom_pct:+.2f}%" if mom_pct is not None else "N/A"
        print(f"{month:<8} ${row['total_revenue']:<11,.2f} {row['order_count']:<8} ${mom_change:<14,.2f} {mom_pct_str:<10}")
    
    # Example 10: Complex Custom Query
    print("\n11. Complex Custom Query - Revenue by Product and Channel")
    print("-" * 60)
    custom_query = """
        SELECT
            p.product_id,
            p.name as product_name,
            c.channel_id,
            c.name as channel_name,
            o.channel_type,
            SUM(o.revenue) as total_revenue,
            COUNT(*) as order_count,
            AVG(o.revenue) as avg_order_value
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        JOIN channels c ON o.channel_id = c.channel_id
        GROUP BY p.product_id, p.name, c.channel_id, c.name, o.channel_type
        ORDER BY total_revenue DESC
        LIMIT 10
    """
    
    result = sql.execute(custom_query)
    print(f"\nTop {result.row_count} product-channel combinations:")
    for i, row in enumerate(result.rows, 1):
        print(f"  {i}. {row['product_name']} via {row['channel_name']} ({row['channel_type']}):")
        print(f"     Revenue: ${row['total_revenue']:,.2f} ({row['order_count']} orders)")
    
    # Example 11: Query validation
    print("\n12. Query Validation (Preventing Dangerous Operations)")
    print("-" * 60)
    try:
        sql.execute("DROP TABLE orders")
    except QueryError as e:
        print(f"✓ Validation caught dangerous query: {e}")
    
    try:
        sql.execute("INSERT INTO orders VALUES (...)")
    except QueryError as e:
        print(f"✓ Validation caught write operation: {e}")
    
    print("\n" + "=" * 60)
    print("SQL Interface Example Complete!")
    print("=" * 60)
    print("\nKey Features Demonstrated:")
    print("  ✓ Direct SQL query execution")
    print("  ✓ B2B vs D2C performance comparison")
    print("  ✓ Top products analysis")
    print("  ✓ Revenue trends over time (daily, weekly, monthly)")
    print("  ✓ Customer lifetime value calculation")
    print("  ✓ Channel performance metrics")
    print("  ✓ Month-over-month comparisons")
    print("  ✓ Complex joins and aggregations")
    print("  ✓ Query validation and safety")
    
    storage.close()


if __name__ == "__main__":
    main()

