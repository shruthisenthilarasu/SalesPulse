"""
Tests for analytics aggregations and time-based operations.

Tests correctness, edge cases, and data consistency for aggregations.
"""

import pytest
from datetime import datetime, timedelta
from salespulse.analytics import (
    TimeAggregator,
    TOTAL_REVENUE,
    AVERAGE_ORDER_VALUE,
    ComparisonType,
    Metric,
    TimeGrain,
)
from salespulse.storage import DuckDBBackend
from salespulse.models import Order, Customer, Product, Channel, ChannelType


def create_test_data_with_history(db):
    """Create test data across multiple time periods."""
    customer = Customer("CUST-001", "Test Customer", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test Product", "SKU-001", 99.99)
    channel = Channel("CH-001", "Test Channel", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    # Create orders across multiple weeks
    base_date = datetime(2024, 1, 1, 12, 0, 0)
    orders = []
    
    # Week 1 orders
    for day in range(7):
        orders.append(Order(
            order_id=f"ORD-W1-{day:02d}",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=base_date + timedelta(days=day),
            revenue=100.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ))
    
    # Week 2 orders (higher revenue)
    for day in range(7):
        orders.append(Order(
            order_id=f"ORD-W2-{day:02d}",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=base_date + timedelta(days=7 + day),
            revenue=150.0,  # Higher revenue
            quantity=1,
            channel_type=ChannelType.B2B
        ))
    
    db.insert_orders(orders)
    return base_date


def test_aggregate_metric_daily():
    """Test daily aggregation of metrics."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    base_date = create_test_data_with_history(db)
    
    aggregator = TimeAggregator(db)
    
    results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=base_date,
        end_date=base_date + timedelta(days=13),
        grain=TimeGrain.DAILY
    )
    
    assert len(results) == 14  # 14 days
    assert all(r.metric_name == "total_revenue" for r in results)
    assert all(r.metric_value >= 0 for r in results)
    
    # Check first day
    assert results[0].period_start.date() == base_date.date()
    assert results[0].metric_value == 100.0
    
    db.close()


def test_aggregate_metric_weekly():
    """Test weekly aggregation of metrics."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    base_date = create_test_data_with_history(db)
    
    aggregator = TimeAggregator(db)
    
    results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=base_date,
        end_date=base_date + timedelta(days=13),
        grain=TimeGrain.WEEKLY
    )
    
    # Should have at least 2 weeks (may have more depending on week boundaries)
    assert len(results) >= 2
    
    # Week 2 should have higher revenue than week 1
    # Find results for week 1 and week 2
    week1_results = [r for r in results if "2024-01-01" in r.period_label or r.period_start <= base_date + timedelta(days=6)]
    week2_results = [r for r in results if r.period_start > base_date + timedelta(days=6)]
    
    if week1_results and week2_results:
        week1_revenue = sum(float(r.metric_value) for r in week1_results)
        week2_revenue = sum(float(r.metric_value) for r in week2_results)
        
        # Week 2 should be higher (7 * 150 vs 7 * 100)
        assert week2_revenue > week1_revenue
    
    db.close()


def test_week_over_week_comparison():
    """Test week-over-week comparison calculation."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    base_date = create_test_data_with_history(db)
    
    aggregator = TimeAggregator(db)
    
    # Reference date in week 2
    reference_date = base_date + timedelta(days=10)
    
    comparisons = aggregator.week_over_week(
        metric=TOTAL_REVENUE,
        reference_date=reference_date
    )
    
    assert len(comparisons) > 0
    
    for comp in comparisons:
        assert comp.current_period is not None
        assert comp.current_period.metric_value >= 0
        
        if comp.previous_period:
            # Week 2 should have higher revenue than week 1
            assert comp.absolute_change is not None
            assert comp.percentage_change is not None
            
            # Since week 2 has higher revenue (150 vs 100), change should be positive
            if comp.absolute_change:
                assert comp.absolute_change > 0
    
    db.close()


def test_month_over_month_comparison():
    """Test month-over-month comparison."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test", "SKU-001", 99.99)
    channel = Channel("CH-001", "Test", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    # January orders
    orders = [
        Order(
            order_id="ORD-JAN-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            revenue=1000.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ),
    ]
    
    # December orders (previous month)
    orders.append(Order(
        order_id="ORD-DEC-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        timestamp=datetime(2023, 12, 15, 12, 0, 0),
        revenue=800.0,
        quantity=1,
        channel_type=ChannelType.B2B
    ))
    
    db.insert_orders(orders)
    
    aggregator = TimeAggregator(db)
    
    comparisons = aggregator.month_over_month(
        metric=TOTAL_REVENUE,
        reference_date=datetime(2024, 1, 15, 12, 0, 0)
    )
    
    assert len(comparisons) > 0
    
    for comp in comparisons:
        if comp.previous_period and comp.current_period:
            # January should have higher revenue than December
            assert comp.absolute_change is not None
            if comp.absolute_change:
                assert comp.absolute_change > 0  # Growth
                assert comp.percentage_change is not None
    
    db.close()


def test_aggregate_metric_empty_data():
    """Test aggregation with no data in date range."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    aggregator = TimeAggregator(db)
    
    # Query future date range with no data
    future_start = datetime(2025, 1, 1)
    future_end = datetime(2025, 1, 31)
    
    results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=future_start,
        end_date=future_end,
        grain=TimeGrain.DAILY
    )
    
    # Should return empty list, not error
    assert isinstance(results, list)
    assert len(results) == 0
    
    db.close()


def test_aggregate_metric_invalid_grain():
    """Test that aggregation with NONE grain raises error."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    metric = Metric(
        name="no_grain",
        expression="SUM(revenue)",
        grain=TimeGrain.NONE
    )
    
    aggregator = TimeAggregator(db)
    
    with pytest.raises(ValueError, match="Cannot aggregate metric with TimeGrain.NONE"):
        aggregator.aggregate_metric(
            metric=metric,
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 31)
        )
    
    db.close()


def test_aggregate_metric_insufficient_data():
    """Test aggregation with insufficient historical data."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    base_date = create_test_data_with_history(db)
    
    aggregator = TimeAggregator(db)
    
    # Try to aggregate with window_size larger than available data
    # This tests the SMA forecasting, but for aggregation it should work
    
    results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=base_date,
        end_date=base_date + timedelta(days=5),  # Only 6 days
        grain=TimeGrain.DAILY
    )
    
    # Should work with available data
    assert len(results) == 6
    
    db.close()


def test_comparison_missing_previous_period():
    """Test comparison when previous period has no data."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test", "SKU-001", 99.99)
    channel = Channel("CH-001", "Test", ChannelType.B2B)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel)
    
    # Only January data, no December
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            revenue=1000.0,
            quantity=1,
            channel_type=ChannelType.B2B
        ),
    ]
    db.insert_orders(orders)
    
    aggregator = TimeAggregator(db)
    
    comparisons = aggregator.month_over_month(
        metric=TOTAL_REVENUE,
        reference_date=datetime(2024, 1, 15, 12, 0, 0)
    )
    
    # Should handle missing previous period gracefully
    for comp in comparisons:
        assert comp.current_period is not None
        # previous_period may be None, which is acceptable
        if comp.previous_period is None:
            assert comp.absolute_change is None
            assert comp.percentage_change is None
    
    db.close()


def test_aggregate_with_dimensions():
    """Test aggregation with dimension slicing."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    
    customer = Customer("CUST-001", "Test", "test@test.com", ChannelType.B2B)
    product = Product("PROD-001", "Test", "SKU-001", 99.99)
    channel1 = Channel("CH-001", "Channel 1", ChannelType.B2B)
    channel2 = Channel("CH-002", "Channel 2", ChannelType.D2C)
    
    db.insert_customer(customer)
    db.insert_product(product)
    db.insert_channel(channel1)
    db.insert_channel(channel2)
    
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
            channel_type=ChannelType.D2C
        ),
    ]
    db.insert_orders(orders)
    
    aggregator = TimeAggregator(db)
    
    metric = Metric(
        name="revenue_by_channel",
        expression="SUM(revenue)",
        dimensions=["channel_id"],
        grain=TimeGrain.DAILY
    )
    
    # Use a date range that includes the orders (both orders are on 2024-01-01)
    results = aggregator.aggregate_metric(
        metric=metric,
        start_date=datetime(2024, 1, 1, 0, 0, 0),
        end_date=datetime(2024, 1, 1, 23, 59, 59),
        dimensions=["channel_id"]
    )
    
    # Should have results for each channel (at least one)
    assert len(results) >= 1  # Should have data for this date range
    
    channel_ids = [r.dimensions.get('channel_id') for r in results if r.dimensions]
    # Should have channel_id dimension for each result
    assert len(channel_ids) >= 1
    
    db.close()


def test_average_order_value_aggregation():
    """Test aggregation of average order value metric."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    base_date = create_test_data_with_history(db)
    
    aggregator = TimeAggregator(db)
    
    results = aggregator.aggregate_metric(
        metric=AVERAGE_ORDER_VALUE,
        start_date=base_date,
        end_date=base_date + timedelta(days=6),
        grain=TimeGrain.DAILY
    )
    
    assert len(results) == 7
    
    # AOV should be reasonable (not negative, not extremely large)
    for result in results:
        assert result.metric_value >= 0
        assert result.metric_value < 1000000  # Sanity check
    
    db.close()


def test_aggregation_date_boundary():
    """Test aggregation handles date boundaries correctly."""
    db = DuckDBBackend(in_memory=True)
    db.initialize()
    base_date = create_test_data_with_history(db)
    
    aggregator = TimeAggregator(db)
    
    # Test with exact boundary dates
    results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=base_date,
        end_date=base_date,  # Same day
        grain=TimeGrain.DAILY
    )
    
    assert len(results) == 1
    assert results[0].period_start.date() == base_date.date()
    
    db.close()

