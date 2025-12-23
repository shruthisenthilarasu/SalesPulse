"""
Example script to set up sample data for the dashboard.

Run this before launching the dashboard to populate the database with sample data.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.storage import DuckDBBackend
from salespulse.models import Order, Customer, Product, Channel, ChannelType


def create_sample_data(db_path: str = "data/salespulse.duckdb"):
    """Create sample data for dashboard demonstration."""
    print("Setting up sample data for dashboard...")
    
    # Create database
    db = DuckDBBackend(db_path=Path(db_path))
    db.initialize()
    
    # Create customers
    customers = [
        Customer("CUST-001", "Acme Corporation", "sales@acme.com", ChannelType.B2B),
        Customer("CUST-002", "Retail Store Inc", "info@retail.com", ChannelType.D2C),
        Customer("CUST-003", "Online Buyer", "buyer@example.com", ChannelType.D2C),
        Customer("CUST-004", "Enterprise Solutions", "contact@enterprise.com", ChannelType.B2B),
    ]
    
    for customer in customers:
        db.insert_customer(customer)
    print(f"✓ Created {len(customers)} customers")
    
    # Create products
    products = [
        Product("PROD-001", "Premium Widget", "WID-PREM-001", 299.99),
        Product("PROD-002", "Standard Widget", "WID-STD-002", 149.50),
        Product("PROD-003", "Basic Widget", "WID-BASIC-003", 79.99),
        Product("PROD-004", "Enterprise Package", "ENT-PKG-004", 999.99),
    ]
    
    for product in products:
        db.insert_product(product)
    print(f"✓ Created {len(products)} products")
    
    # Create channels
    channels = [
        Channel("CH-B2B", "Enterprise Sales", ChannelType.B2B),
        Channel("CH-D2C-ONLINE", "Online Store", ChannelType.D2C),
        Channel("CH-D2C-RETAIL", "Retail Store", ChannelType.D2C),
    ]
    
    for channel in channels:
        db.insert_channel(channel)
    print(f"✓ Created {len(channels)} channels")
    
    # Create orders over time
    base_date = datetime(2024, 1, 1, 12, 0, 0)
    orders = []
    
    # Generate B2B orders (larger, less frequent)
    for i in range(50):
        date = base_date + timedelta(days=i*2)
        orders.append(Order(
            order_id=f"B2B-ORD-{i+1:04d}",
            customer_id="CUST-001" if i % 2 == 0 else "CUST-004",
            product_id="PROD-001" if i % 3 == 0 else "PROD-004",
            channel_id="CH-B2B",
            timestamp=date,
            revenue=1000.0 + (i * 50),
            quantity=10 + (i % 20),
            channel_type=ChannelType.B2B
        ))
    
    # Generate D2C orders (smaller, more frequent)
    for i in range(150):
        date = base_date + timedelta(days=i)
        channel_id = "CH-D2C-ONLINE" if i % 2 == 0 else "CH-D2C-RETAIL"
        customer_id = "CUST-002" if i % 3 == 0 else "CUST-003"
        product_idx = (i % 3) + 1
        orders.append(Order(
            order_id=f"D2C-ORD-{i+1:04d}",
            customer_id=customer_id,
            product_id=f"PROD-00{product_idx}",
            channel_id=channel_id,
            timestamp=date,
            revenue=100.0 + (i * 5),
            quantity=1 + (i % 3),
            channel_type=ChannelType.D2C
        ))
    
    db.insert_orders(orders)
    print(f"✓ Created {len(orders)} orders")
    print(f"  - {len([o for o in orders if o.channel_type == ChannelType.B2B])} B2B orders")
    print(f"  - {len([o for o in orders if o.channel_type == ChannelType.D2C])} D2C orders")
    
    db.close()
    print(f"\n✓ Sample data created successfully in {db_path}")
    print("\nTo launch the dashboard, run:")
    print(f"  streamlit run dashboard.py")
    print("\nOr if using a custom database path:")
    print(f"  streamlit run salespulse/dashboards/streamlit_app.py")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Set up sample data for SalesPulse dashboard")
    parser.add_argument(
        "--db-path",
        type=str,
        default="data/salespulse.duckdb",
        help="Path to DuckDB database file (default: data/salespulse.duckdb)"
    )
    
    args = parser.parse_args()
    create_sample_data(args.db_path)

