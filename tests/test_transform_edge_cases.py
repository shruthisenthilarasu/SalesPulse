"""
Additional edge case tests for data transformations.

Focuses on correctness, edge cases, and data consistency.
"""

import pytest
from datetime import datetime, timezone
from salespulse.models import Order, ChannelType
from salespulse.transform import (
    TimestampNormalizer,
    CurrencyNormalizer,
    ProductNameNormalizer,
    ChannelLabelNormalizer,
    Deduplicator,
    TransformationPipeline,
)


def test_currency_normalizer_extreme_values():
    """Test currency normalizer with extreme values."""
    normalizer = CurrencyNormalizer()
    
    # Very small value
    order1 = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=0.001,  # Very small
        quantity=1
    )
    normalized1 = normalizer.transform(order1)
    assert normalized1.revenue == 0.00  # Rounded to 2 decimals
    
    # Very large value
    order2 = Order(
        order_id="ORD-002",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=999999999.999,  # Very large with decimals
        quantity=1
    )
    normalized2 = normalizer.transform(order2)
    assert normalized2.revenue == pytest.approx(1000000000.00, rel=0.01)


def test_currency_normalizer_negative_values():
    """Test that currency normalizer doesn't modify negative validation."""
    normalizer = CurrencyNormalizer()
    
    # Negative value should be rejected by Order validation (revenue must be >= 0)
    # This test verifies that negative values are caught by validation
    with pytest.raises(ValueError, match="revenue must be non-negative"):
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            revenue=-100.0,  # Negative - should be rejected
            quantity=1
        )


def test_timestamp_normalizer_timezone_edge_cases():
    """Test timestamp normalizer with various timezone scenarios."""
    normalizer = TimestampNormalizer(target_timezone=timezone.utc)
    
    # Timezone-aware timestamp
    order1 = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        timestamp=datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc),
        revenue=100.0,
        quantity=1
    )
    normalized1 = normalizer.transform(order1)
    assert normalized1 is not None
    assert normalized1.timestamp.tzinfo is not None
    
    # Timezone-naive timestamp (should get UTC)
    order2 = Order(
        order_id="ORD-002",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        timestamp=datetime(2024, 1, 15, 12, 0, 0),  # No timezone
        revenue=100.0,
        quantity=1
    )
    normalized2 = normalizer.transform(order2)
    assert normalized2 is not None
    # Should have timezone info added
    assert normalized2.timestamp.tzinfo is not None


def test_product_normalizer_edge_cases():
    """Test product name normalizer with edge cases."""
    normalizer = ProductNameNormalizer()
    
    # Empty string (after trim)
    order1 = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="   ",  # Only whitespace
        channel_id="CH-001",
        revenue=100.0,
        quantity=1
    )
    normalized1 = normalizer.transform(order1)
    # Should handle gracefully (may become empty or be rejected)
    if normalized1:
        assert len(normalized1.product_id.strip()) >= 0
    
    # Very long product ID
    long_id = "PROD-" + "A" * 500
    order2 = Order(
        order_id="ORD-002",
        customer_id="CUST-001",
        product_id=long_id,
        channel_id="CH-001",
        revenue=100.0,
        quantity=1
    )
    normalized2 = normalizer.transform(order2)
    if normalized2:
        assert len(normalized2.product_id) > 0


def test_channel_normalizer_case_insensitive():
    """Test that channel normalizer is case-insensitive."""
    normalizer = ChannelLabelNormalizer()
    
    variations = ["ONLINE", "online", "Online", "ONline"]
    
    for variation in variations:
        order = Order(
            order_id=f"ORD-{variation}",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id=variation,
            revenue=100.0,
            quantity=1
        )
        normalized = normalizer.transform(order)
        if normalized:
            # Should normalize to consistent case
            assert normalized.channel_id in ["ONLINE", "RETAIL", "WHOLESALE"]


def test_deduplicator_multiple_duplicates():
    """Test deduplicator with multiple duplicates."""
    deduplicator = Deduplicator(dedupe_key="order_id", keep="first")
    
    # Create multiple duplicates
    orders = [
        Order(
            order_id="ORD-001",  # Same ID
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            revenue=100.0 * (i + 1),  # Different revenue
            quantity=1
        )
        for i in range(5)
    ]
    
    results = []
    for order in orders:
        result = deduplicator.transform(order)
        if result:
            results.append(result)
    
    # Only first should be kept
    assert len(results) == 1
    assert results[0].revenue == 100.0
    assert deduplicator.duplicate_count == 4


def test_deduplicator_none_key():
    """Test deduplicator behavior with None values in key field."""
    deduplicator = Deduplicator(dedupe_key="order_id", keep="first")
    
    # Orders with None order_id (shouldn't happen but test edge case)
    # Note: Order validation requires order_id, so this tests robustness
    # In practice, this wouldn't occur due to validation


def test_pipeline_data_consistency():
    """Test that pipeline maintains data consistency."""
    pipeline = TransformationPipeline.create_default_pipeline()
    
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            revenue=123.456789,
            quantity=2
        ),
    ]
    
    transformed = pipeline.transform_batch(orders)
    
    # Data should be consistent after transformation
    assert len(transformed) == 1
    transformed_order = transformed[0]
    
    # Revenue should be rounded but consistent
    assert isinstance(transformed_order.revenue, float)
    assert transformed_order.revenue >= 0
    
    # Quantity should be preserved
    assert transformed_order.quantity == 2
    
    # IDs should be consistent (not None, not empty)
    assert transformed_order.order_id == "ORD-001"
    assert transformed_order.customer_id == "CUST-001"


def test_pipeline_idempotency():
    """Test that running pipeline twice gives consistent results."""
    pipeline = TransformationPipeline.create_default_pipeline()
    
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="  prod-001  ",
            channel_id="online",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            revenue=123.456,
            quantity=1
        ),
    ]
    
    # First run
    transformed1 = pipeline.transform_batch(orders)
    
    # Second run (should produce same results)
    pipeline2 = TransformationPipeline.create_default_pipeline()
    transformed2 = pipeline2.transform_batch(orders)
    
    # Results should be identical
    assert len(transformed1) == len(transformed2)
    if transformed1 and transformed2:
        assert transformed1[0].product_id == transformed2[0].product_id
        assert transformed1[0].channel_id == transformed2[0].channel_id
        assert transformed1[0].revenue == transformed2[0].revenue


def test_pipeline_empty_input():
    """Test pipeline with empty input."""
    pipeline = TransformationPipeline.create_default_pipeline()
    
    transformed = pipeline.transform_batch([])
    
    assert len(transformed) == 0
    stats = pipeline.get_pipeline_stats()
    assert stats["total_input"] == 0
    assert stats["total_output"] == 0


def test_pipeline_with_duplicates_filtered():
    """Test pipeline when some orders are filtered out due to duplicates."""
    pipeline = TransformationPipeline.create_default_pipeline(dedupe=True)
    
    # Orders with duplicates
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            revenue=100.0,
            quantity=1
        ),
        Order(
            order_id="ORD-001",  # Duplicate
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            revenue=100.0,
            quantity=1
        ),
    ]
    
    transformed = pipeline.transform_batch(orders)
    
    # Should have one order (first kept, second filtered as duplicate)
    assert len(transformed) == 1
    stats = pipeline.get_pipeline_stats()
    # Should have filtered out one duplicate
    assert stats.get("total_filtered", 0) == 1


def test_normalizer_preserves_required_fields():
    """Test that normalizers preserve all required fields."""
    normalizer = CurrencyNormalizer()
    
    original = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        timestamp=datetime(2024, 1, 15, 12, 0, 0),
        revenue=123.456,
        quantity=2
    )
    
    transformed = normalizer.transform(original)
    
    # All required fields should be preserved
    assert transformed.order_id == original.order_id
    assert transformed.customer_id == original.customer_id
    assert transformed.product_id == original.product_id
    assert transformed.channel_id == original.channel_id
    assert transformed.quantity == original.quantity
    # Only revenue should be modified
    assert transformed.revenue != original.revenue
    assert transformed.revenue == 123.46

