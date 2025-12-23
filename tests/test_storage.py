"""
Tests for data storage module.
"""

import pytest
from pathlib import Path
from datetime import datetime
from salespulse.models import Order, Customer, Product, Channel, ChannelType
from salespulse.storage import DuckDBBackend, SalesQueries, StorageError


def test_duckdb_initialization():
    """Test DuckDB backend initialization."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    # Check that tables exist
    tables = db.execute_query("SHOW TABLES")
    table_names = [t['name'] for t in tables]
    
    assert 'orders' in table_names
    assert 'customers' in table_names
    assert 'products' in table_names
    assert 'channels' in table_names
    assert 'daily_metrics' in table_names
    
    db.close()


def test_insert_customer():
    """Test inserting a customer."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    customer = Customer(
        customer_id="CUST-001",
        name="Test Customer",
        email="test@example.com",
        customer_type=ChannelType.B2B
    )
    
    db.insert_customer(customer)
    
    # Verify insertion
    results = db.execute_query("SELECT * FROM customers WHERE customer_id = ?", {"customer_id": "CUST-001"})
    # DuckDB doesn't support named parameters in the same way, let's use positional
    results = db.execute_query("SELECT * FROM customers WHERE customer_id = 'CUST-001'")
    
    assert len(results) == 1
    assert results[0]['customer_id'] == "CUST-001"
    assert results[0]['name'] == "Test Customer"
    
    db.close()


def test_insert_order():
    """Test inserting an order."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    # First insert required references
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test Product", "SKU-001", 99.99)
    channel = Channel("CH-001", "Test Channel", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    # Now insert order
    order = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=199.98,
        quantity=2,
        channel_type=ChannelType.B2B
    )
    
    db.insert_order(order)
    
    # Verify insertion
    results = db.execute_query("SELECT * FROM orders WHERE order_id = 'ORD-001'")
    
    assert len(results) == 1
    assert results[0]['order_id'] == "ORD-001"
    assert float(results[0]['revenue']) == 199.98
    assert results[0]['quantity'] == 2
    
    db.close()


def test_batch_insert_orders():
    """Test batch inserting orders."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    # Setup references
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test Product", "SKU-001", 99.99)
    channel = Channel("CH-001", "Test Channel", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    # Create multiple orders
    orders = [
        Order(
            order_id=f"ORD-{i:03d}",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            revenue=100.0 * i,
            quantity=i,
            channel_type=ChannelType.B2B
        )
        for i in range(1, 6)
    ]
    
    db.insert_orders(orders)
    
    # Verify all inserted
    results = db.execute_query("SELECT COUNT(*) as count FROM orders")
    assert results[0]['count'] == 5
    
    db.close()


def test_sales_queries_revenue_by_channel():
    """Test revenue by channel query."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    # Setup data
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test", "SKU-001", 100.0)
    channel1 = Channel("CH-001", "Channel 1", ChannelType.B2B)
    channel2 = Channel("CH-002", "Channel 2", ChannelType.D2C)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel1)
    db.insert_channel(channel2)
    
    orders = [
        Order("ORD-001", "CUST-001", "PROD-001", "CH-001", datetime.now(), 100.0, 1, ChannelType.B2B),
        Order("ORD-002", "CUST-001", "PROD-001", "CH-001", datetime.now(), 200.0, 2, ChannelType.B2B),
        Order("ORD-003", "CUST-001", "PROD-001", "CH-002", datetime.now(), 150.0, 1, ChannelType.D2C),
    ]
    
    db.insert_orders(orders)
    
    # Test query
    queries = SalesQueries(db)
    results = queries.revenue_by_channel()
    
    assert len(results) == 2
    # CH-001 should have 300.0 total
    ch1_result = next((r for r in results if r['channel_id'] == 'CH-001'), None)
    assert ch1_result is not None
    assert float(ch1_result['total_revenue']) == 300.0
    
    db.close()


def test_daily_metrics_computation():
    """Test daily metrics computation."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    # Setup data
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test", "SKU-001", 100.0)
    channel = Channel("CH-001", "Test Channel", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    # Create orders for different dates
    base_date = datetime(2024, 1, 15, 10, 0, 0)
    orders = [
        Order("ORD-001", "CUST-001", "PROD-001", "CH-001", base_date, 100.0, 1, ChannelType.B2B),
        Order("ORD-002", "CUST-001", "PROD-001", "CH-001", base_date, 200.0, 2, ChannelType.B2B),
        Order("ORD-003", "CUST-001", "PROD-001", "CH-001", base_date.replace(day=16), 150.0, 1, ChannelType.B2B),
    ]
    
    db.insert_orders(orders)
    
    # Compute metrics
    db.compute_daily_metrics()
    
    # Verify metrics
    queries = SalesQueries(db)
    metrics = queries.get_daily_metrics()
    
    assert len(metrics) >= 1
    # Check that we have metrics for the dates
    dates = [m['metric_date'] for m in metrics]
    assert '2024-01-15' in str(dates) or any('2024-01-15' in str(d) for d in dates)
    
    db.close()


def test_metrics_summary():
    """Test metrics summary query."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    # Setup data
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test", "SKU-001", 100.0)
    channel = Channel("CH-001", "Test Channel", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    orders = [
        Order("ORD-001", "CUST-001", "PROD-001", "CH-001", datetime.now(), 100.0, 1, ChannelType.B2B),
        Order("ORD-002", "CUST-001", "PROD-001", "CH-001", datetime.now(), 200.0, 2, ChannelType.B2B),
    ]
    
    db.insert_orders(orders)
    
    queries = SalesQueries(db)
    summary = queries.get_metrics_summary()
    
    assert summary is not None
    assert float(summary['total_revenue']) == 300.0
    assert summary['total_orders'] == 2
    assert summary['unique_customers'] == 1
    
    db.close()


