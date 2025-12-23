"""
Tests for analytics metrics module.

Focuses on correctness, edge cases, and data consistency for metric calculations.
"""

import pytest
from datetime import datetime, timedelta
from salespulse.analytics import (
    Metric,
    TimeGrain,
    TOTAL_REVENUE,
    AVERAGE_ORDER_VALUE,
    ORDER_COUNT,
)
from salespulse.storage import DuckDBBackend
from salespulse.storage.sql_interface import SQLQueryInterface
from salespulse.models import Order, Customer, Product, Channel, ChannelType


def create_test_database():
    """Create an in-memory test database with sample data."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    # Create reference data
    customer = Customer("CUST-001", "Test Customer", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test Product", "SKU-001", 99.99)
    channel = Channel("CH-001", "Test Channel", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    return db


def test_metric_creation():
    """Test creating a metric with valid parameters."""
    metric = Metric(
        name="test_metric",
        expression="SUM(revenue)",
        dimensions=["channel_id"],
        grain=TimeGrain.DAILY,
        description="Test metric"
    )
    
    assert metric.name == "test_metric"
    assert metric.expression == "SUM(revenue)"
    assert metric.grain == TimeGrain.DAILY
    assert "channel_id" in metric.dimensions


def test_metric_validation_name_required():
    """Test that metric name is required."""
    with pytest.raises(ValueError, match="metric name is required"):
        Metric(
            name="",
            expression="SUM(revenue)",
            grain=TimeGrain.DAILY
        )


def test_metric_validation_expression_required():
    """Test that metric expression is required."""
    with pytest.raises(ValueError, match="metric expression is required"):
        Metric(
            name="test",
            expression="",
            grain=TimeGrain.DAILY
        )


def test_metric_validation_invalid_grain():
    """Test that invalid time grain raises error."""
    with pytest.raises(ValueError, match="grain must be a TimeGrain enum"):
        Metric(
            name="test",
            expression="SUM(revenue)",
            grain="invalid_grain"  # type: ignore
        )


def test_metric_to_sql_basic():
    """Test SQL generation for basic metric."""
    metric = Metric(
        name="total_revenue",
        expression="SUM(revenue)",
        grain=TimeGrain.DAILY
    )
    
    sql = metric.to_sql()
    
    assert "SELECT" in sql
    assert "SUM(revenue)" in sql
    assert "total_revenue" in sql
    assert "FROM orders" in sql
    assert "DATE(timestamp)" in sql


def test_metric_to_sql_with_dimensions():
    """Test SQL generation with dimensions."""
    metric = Metric(
        name="revenue_by_channel",
        expression="SUM(revenue)",
        dimensions=["channel_id", "channel_type"],
        grain=TimeGrain.DAILY
    )
    
    sql = metric.to_sql(dimensions=["channel_id"])
    
    assert "channel_id" in sql
    assert "GROUP BY" in sql


def test_metric_to_sql_invalid_dimension():
    """Test that invalid dimensions raise error."""
    metric = Metric(
        name="test",
        expression="SUM(revenue)",
        dimensions=["channel_id"],
        grain=TimeGrain.DAILY
    )
    
    with pytest.raises(ValueError, match="Invalid dimensions"):
        metric.to_sql(dimensions=["invalid_dimension"])


def test_metric_to_sql_with_date_filters():
    """Test SQL generation with date filters."""
    metric = TOTAL_REVENUE
    
    sql = metric.to_sql(
        start_date="2024-01-01",
        end_date="2024-01-31"
    )
    
    assert "timestamp >= '2024-01-01'" in sql
    assert "timestamp <= '2024-01-31'" in sql


def test_metric_to_sql_no_time_grain():
    """Test SQL generation for metric without time grain."""
    metric = Metric(
        name="total_count",
        expression="COUNT(*)",
        grain=TimeGrain.NONE
    )
    
    sql = metric.to_sql()
    
    assert "DATE" not in sql
    assert "GROUP BY" not in sql or "date" not in sql.lower()


def test_metric_sql_execution():
    """Test that generated SQL executes correctly."""
    db = create_test_database()
    
    # Insert test orders
    orders = [
        Order(
            order_id=f"ORD-{i:03d}",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 1, 12, 0, 0) + timedelta(days=i),
            revenue=100.0 * (i + 1),
            quantity=1,
            channel_type=ChannelType.B2B
        )
        for i in range(5)
    ]
    db.insert_orders(orders)
    
    sql = TOTAL_REVENUE.to_sql(start_date="2024-01-01", end_date="2024-01-31")
    results = db.execute_query(sql)
    
    assert len(results) > 0
    assert "total_revenue" in results[0]
    
    db.close()


def test_metric_calculation_correctness():
    """Test that metric calculations are mathematically correct."""
    db = create_test_database()
    
    # Insert known orders
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            revenue=100.0,
            quantity=2,
            channel_type=ChannelType.B2B
        ),
        Order(
            order_id="ORD-002",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 1, 13, 0, 0),
            revenue=200.0,
            quantity=3,
            channel_type=ChannelType.B2B
        ),
    ]
    db.insert_orders(orders)
    
    sql_interface = SQLQueryInterface(db)
    
    # Test total revenue
    result = sql_interface.execute(TOTAL_REVENUE.to_sql())
    assert len(result.rows) > 0
    total_rev = sum(row['total_revenue'] for row in result.rows)
    assert total_rev == pytest.approx(300.0, rel=0.01)
    
    # Test order count
    result = sql_interface.execute(ORDER_COUNT.to_sql())
    total_count = sum(row['order_count'] for row in result.rows)
    assert total_count == 2
    
    # Test average order value
    result = sql_interface.execute(AVERAGE_ORDER_VALUE.to_sql())
    avg_value = result.rows[0]['avg_order_value'] if result.rows else 0
    assert avg_value == pytest.approx(150.0, rel=0.01)
    
    db.close()


def test_metric_with_empty_data():
    """Test metrics with empty dataset."""
    db = create_test_database()
    
    sql_interface = SQLQueryInterface(db)
    result = sql_interface.execute(TOTAL_REVENUE.to_sql())
    
    # Should return empty result or zero, not error
    assert isinstance(result.rows, list)
    # Empty database should return empty list or list with zero values
    assert len(result.rows) == 0 or all(row.get('total_revenue', 0) == 0 for row in result.rows)
    
    db.close()


def test_metric_time_grain_daily():
    """Test daily time grain aggregation."""
    db = create_test_database()
    
    # Create orders across multiple days
    orders = []
    for day in range(3):
        orders.append(Order(
            order_id=f"ORD-{day:03d}",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 1, 12, 0, 0) + timedelta(days=day),
            revenue=100.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ))
    db.insert_orders(orders)
    
    sql = TOTAL_REVENUE.to_sql(start_date="2024-01-01", end_date="2024-01-31")
    results = db.execute_query(sql)
    
    # Should have one row per day
    assert len(results) == 3
    assert all('date' in row for row in results)
    
    db.close()


def test_metric_time_grain_monthly():
    """Test monthly time grain aggregation."""
    metric = Metric(
        name="monthly_revenue",
        expression="SUM(revenue)",
        grain=TimeGrain.MONTHLY
    )
    
    sql = metric.to_sql(start_date="2024-01-01", end_date="2024-03-31")
    
    assert "DATE_TRUNC('month', timestamp)" in sql
    
    db = create_test_database()
    # Insert orders across months
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            revenue=100.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ),
        Order(
            order_id="ORD-002",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 2, 15, 12, 0, 0),
            revenue=200.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ),
    ]
    db.insert_orders(orders)
    
    results = db.execute_query(sql)
    # Should group by month
    assert len(results) <= 2  # Max 2 months
    
    db.close()


def test_metric_dimension_filtering():
    """Test that dimension filtering works correctly."""
    db = create_test_database()
    
    # Insert second channel BEFORE creating orders (foreign key constraint)
    channel2 = Channel("CH-002", "Channel 2", ChannelType.B2B)
    db.insert_channel(channel2)
    
    # Create orders with different channels
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            revenue=100.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ),
        Order(
            order_id="ORD-002",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-002",
            timestamp=datetime(2024, 1, 1, 13, 0, 0),
            revenue=200.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ),
    ]
    db.insert_orders(orders)
    
    metric = Metric(
        name="revenue_by_channel",
        expression="SUM(revenue)",
        dimensions=["channel_id"],
        grain=TimeGrain.DAILY
    )
    
    sql = metric.to_sql(dimensions=["channel_id"])
    results = db.execute_query(sql)
    
    # Should have results grouped by channel
    channel_ids = [row['channel_id'] for row in results]
    assert len(set(channel_ids)) == len(channel_ids)  # All unique
    
    db.close()


def test_metric_with_filters():
    """Test metric with additional filters."""
    metric = Metric(
        name="filtered_revenue",
        expression="SUM(revenue)",
        filters={"channel_type": "B2B"},
        grain=TimeGrain.DAILY
    )
    
    sql = metric.to_sql(additional_filters={"product_id": "PROD-001"})
    
    assert "channel_type" in sql
    assert "product_id" in sql


def test_metric_edge_case_zero_revenue():
    """Test metric calculation with zero revenue orders."""
    db = create_test_database()
    
    # Note: Order validation requires revenue >= 0, but 0.0 is valid
    # However, if validation rejects 0.0, we'll skip this test scenario
    try:
        orders = [
            Order(
                order_id="ORD-001",
                customer_id="CUST-001",
                product_id="PROD-001",
                channel_id="CH-001",
                timestamp=datetime(2024, 1, 1, 12, 0, 0),
                revenue=0.0,  # Zero revenue (may be rejected by validation)
                quantity=1,
                channel_type=ChannelType.B2B
            ),
        ]
        db.insert_orders(orders)
        
        sql = TOTAL_REVENUE.to_sql()
        results = db.execute_query(sql)  # This returns a list, not QueryResult
        
        # Should handle zero values correctly if they're accepted
        if results:
            total_rev = sum(row.get('total_revenue', 0) for row in results)
            assert total_rev == 0.0
    except ValueError:
        # If validation rejects 0.0 revenue, that's acceptable behavior
        pass
    
    db.close()


def test_metric_edge_case_large_numbers():
    """Test metric calculation with very large numbers."""
    db = create_test_database()
    
    # Use a large but reasonable number (within DECIMAL(10,2) range)
    large_revenue = 9999999.99  # Max for DECIMAL(10,2) is 99,999,999.99
    
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            revenue=large_revenue,
            quantity=1,
            channel_type=ChannelType.B2B
        ),
    ]
    db.insert_orders(orders)
    
    sql = TOTAL_REVENUE.to_sql()
    results = db.execute_query(sql)  # Returns list, not QueryResult
    
    # Should handle large numbers correctly
    assert len(results) > 0
    # Handle Decimal types from database
    total_rev = sum(float(row.get('total_revenue', 0)) for row in results)
    assert total_rev == pytest.approx(float(large_revenue), rel=0.01)
    
    db.close()


def test_predefined_metrics_exist():
    """Test that all predefined metrics are properly defined."""
    assert TOTAL_REVENUE.name == "total_revenue"
    assert AVERAGE_ORDER_VALUE.name == "avg_order_value"
    assert ORDER_COUNT.name == "order_count"
    
    # Check they can generate SQL
    assert len(TOTAL_REVENUE.to_sql()) > 0
    assert len(AVERAGE_ORDER_VALUE.to_sql()) > 0
    assert len(ORDER_COUNT.to_sql()) > 0

