"""
Example usage of SalesPulse storage module.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.models import Order, Customer, Product, Channel, ChannelType
from salespulse.ingestion import OnlineSalesSource, WholesaleSource
from salespulse.transform import TransformationPipeline
from salespulse.storage import DuckDBBackend, SalesQueries

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def main():
    """Demonstrate storage and analytics capabilities."""
    
    print("=" * 60)
    print("SalesPulse Storage Example")
    print("=" * 60)
    
    # Step 1: Create database
    print("\n1. Creating DuckDB database...")
    print("-" * 60)
    
    db_path = Path("data/salespulse.duckdb")
    db = DuckDBBackend(db_path=db_path)
    db.initialize()
    print(f"✓ Database created at: {db_path}")
    
    # Step 2: Ingest and transform data
    print("\n2. Ingesting and transforming data...")
    print("-" * 60)
    
    # Ingest online sales
    online_source = OnlineSalesSource()
    online_file = Path("data/online_sales_sample.csv")
    
    if online_file.exists():
        raw_orders = list(online_source.ingest(online_file))
        print(f"✓ Ingested {len(raw_orders)} online orders")
        
        # Transform
        pipeline = TransformationPipeline.create_default_pipeline()
        transformed_orders = pipeline.transform_batch(raw_orders)
        print(f"✓ Transformed {len(transformed_orders)} orders")
        
        # Insert into database
        db.insert_orders(transformed_orders)
        print(f"✓ Stored {len(transformed_orders)} orders in database")
    
    # Ingest wholesale data
    wholesale_source = WholesaleSource()
    wholesale_file = Path("data/wholesale_sample.csv")
    
    if wholesale_file.exists():
        raw_orders = list(wholesale_source.ingest(wholesale_file))
        print(f"✓ Ingested {len(raw_orders)} wholesale orders")
        
        # Transform
        transformed_orders = pipeline.transform_batch(raw_orders)
        print(f"✓ Transformed {len(transformed_orders)} orders")
        
        # Insert into database
        db.insert_orders(transformed_orders)
        print(f"✓ Stored {len(transformed_orders)} orders in database")
    
    # Step 3: Create reference data
    print("\n3. Creating reference data...")
    print("-" * 60)
    
    # Create sample customers
    customers = [
        Customer("CUST-001", "Acme Corp", "sales@acme.com", ChannelType.B2B),
        Customer("CUST-002", "Retail Store", "info@retail.com", ChannelType.D2C),
    ]
    
    for customer in customers:
        db.insert_customer(customer)
    print(f"✓ Created {len(customers)} customers")
    
    # Create sample products
    products = [
        Product("PROD-101", "Premium Widget", "WID-PREM-101", 299.99),
        Product("PROD-102", "Standard Widget", "WID-STD-102", 149.50),
        Product("PROD-301", "Enterprise Package", "ENT-PKG-301", 5000.00),
    ]
    
    for product in products:
        db.insert_product(product)
    print(f"✓ Created {len(products)} products")
    
    # Create channels
    channels = [
        Channel("ONLINE", "Online Store", ChannelType.D2C),
        Channel("WHOLESALE", "Wholesale Channel", ChannelType.B2B),
    ]
    
    for channel in channels:
        db.insert_channel(channel)
    print(f"✓ Created {len(channels)} channels")
    
    # Step 4: Run analytical queries
    print("\n4. Running Analytical Queries")
    print("-" * 60)
    
    queries = SalesQueries(db)
    
    # Overall summary
    print("\n4.1 Overall Metrics Summary")
    print("-" * 60)
    summary = queries.get_metrics_summary()
    if summary:
        print(f"Total Revenue: ${summary['total_revenue']:,.2f}")
        print(f"Total Orders: {summary['total_orders']}")
        print(f"Total Quantity: {summary['total_quantity']}")
        print(f"Average Order Value: ${summary['avg_order_value']:,.2f}")
        print(f"Unique Customers: {summary['unique_customers']}")
        print(f"Unique Products: {summary['unique_products']}")
        print(f"Unique Channels: {summary['unique_channels']}")
    
    # Revenue by channel
    print("\n4.2 Revenue by Channel")
    print("-" * 60)
    channel_revenue = queries.revenue_by_channel()
    for result in channel_revenue:
        print(f"  {result['channel_id']} ({result['channel_type']}):")
        print(f"    Revenue: ${result['total_revenue']:,.2f}")
        print(f"    Orders: {result['order_count']}")
        print(f"    Avg Order Value: ${result['avg_order_value']:,.2f}")
    
    # Channel comparison
    print("\n4.3 Channel Type Comparison")
    print("-" * 60)
    channel_comparison = queries.channel_comparison()
    for result in channel_comparison:
        print(f"  {result['channel_type']}:")
        print(f"    Total Revenue: ${result['total_revenue']:,.2f}")
        print(f"    Total Orders: {result['total_orders']}")
        print(f"    Unique Customers: {result['unique_customers']}")
        print(f"    Unique Products: {result['unique_products']}")
    
    # Top products
    print("\n4.4 Top Products by Revenue")
    print("-" * 60)
    top_products = queries.revenue_by_product(limit=5)
    for i, product in enumerate(top_products, 1):
        print(f"  {i}. {product['product_id']}:")
        print(f"     Revenue: ${product['total_revenue']:,.2f}")
        print(f"     Quantity: {product['total_quantity']}")
        print(f"     Orders: {product['order_count']}")
    
    # Daily trend
    print("\n4.5 Daily Revenue Trend")
    print("-" * 60)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    daily_trend = queries.daily_revenue_trend(start_date=start_date, end_date=end_date)
    
    if daily_trend:
        print(f"  Showing {len(daily_trend)} days of data")
        for day in daily_trend[:5]:  # Show first 5 days
            print(f"    {day['date']}: ${day['total_revenue']:,.2f} ({day['order_count']} orders)")
    else:
        print("  No data for the selected date range")
    
    # Step 5: Compute and query daily metrics
    print("\n5. Computing Daily Metrics")
    print("-" * 60)
    
    db.compute_daily_metrics()
    print("✓ Daily metrics computed")
    
    daily_metrics = queries.get_daily_metrics()
    if daily_metrics:
        print(f"✓ Retrieved {len(daily_metrics)} daily metric records")
        print("\n  Sample daily metrics:")
        for metric in daily_metrics[:3]:
            print(f"    Date: {metric['metric_date']}, Channel: {metric['channel_id']}")
            print(f"      Revenue: ${metric['total_revenue']:,.2f}")
            print(f"      Orders: {metric['total_orders']}")
    
    # Step 6: Custom query example
    print("\n6. Custom SQL Query Example")
    print("-" * 60)
    
    custom_query = """
        SELECT 
            channel_type,
            COUNT(*) as order_count,
            SUM(revenue) as total_revenue,
            AVG(revenue) as avg_revenue,
            MIN(revenue) as min_revenue,
            MAX(revenue) as max_revenue
        FROM orders
        GROUP BY channel_type
        ORDER BY total_revenue DESC
    """
    
    results = db.execute_query(custom_query)
    for result in results:
        print(f"  {result['channel_type']}:")
        print(f"    Orders: {result['order_count']}")
        print(f"    Revenue: ${result['total_revenue']:,.2f}")
        print(f"    Avg: ${result['avg_revenue']:,.2f}")
        print(f"    Range: ${result['min_revenue']:,.2f} - ${result['max_revenue']:,.2f}")
    
    # Cleanup
    db.close()
    
    print("\n" + "=" * 60)
    print("Storage demonstration complete!")
    print(f"Database saved at: {db_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()


