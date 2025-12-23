"""
Tests for data transformation module.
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


def test_timestamp_normalizer():
    """Test timestamp normalization."""
    normalizer = TimestampNormalizer(target_timezone=timezone.utc)
    
    # Order with timezone-naive timestamp
    order = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        timestamp=datetime(2024, 1, 15, 10, 30, 0),  # No timezone
        revenue=100.0,
        quantity=1
    )
    
    normalized = normalizer.transform(order)
    assert normalized is not None
    assert normalized.timestamp.tzinfo is not None
    assert len(normalizer.quality_issues) > 0  # Should have warning about missing timezone


def test_currency_normalizer():
    """Test currency normalization."""
    normalizer = CurrencyNormalizer()
    
    order = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=123.456789,  # Too many decimal places
        quantity=1
    )
    
    normalized = normalizer.transform(order)
    assert normalized is not None
    assert normalized.revenue == 123.46  # Rounded to 2 decimals


def test_product_name_normalizer():
    """Test product ID normalization."""
    product_mapping = {
        "PROD-OLD": "PROD-NEW",
        "LEGACY-001": "PROD-001"
    }
    normalizer = ProductNameNormalizer(product_mapping=product_mapping)
    
    # Test with mapping
    order1 = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="prod-old",  # Will be mapped
        channel_id="CH-001",
        revenue=100.0,
        quantity=1
    )
    
    normalized1 = normalizer.transform(order1)
    assert normalized1 is not None
    assert normalized1.product_id == "PROD-NEW"
    
    # Test with whitespace and special chars
    order2 = Order(
        order_id="ORD-002",
        customer_id="CUST-001",
        product_id="  PROD-001!@#  ",
        channel_id="CH-001",
        revenue=100.0,
        quantity=1
    )
    
    normalized2 = normalizer.transform(order2)
    assert normalized2 is not None
    assert "!" not in normalized2.product_id
    assert normalized2.product_id.strip() == "PROD-001"


def test_channel_label_normalizer():
    """Test channel ID normalization."""
    normalizer = ChannelLabelNormalizer()
    
    # Test common variations
    order1 = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="online",  # Should normalize to ONLINE
        revenue=100.0,
        quantity=1
    )
    
    normalized1 = normalizer.transform(order1)
    assert normalized1 is not None
    assert normalized1.channel_id == "ONLINE"
    
    # Test another variation
    order2 = Order(
        order_id="ORD-002",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="ecommerce",
        revenue=100.0,
        quantity=1
    )
    
    normalized2 = normalizer.transform(order2)
    assert normalized2 is not None
    assert normalized2.channel_id == "ONLINE"


def test_deduplicator():
    """Test deduplication."""
    deduplicator = Deduplicator(dedupe_key="order_id", keep="first")
    
    order1 = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=100.0,
        quantity=1
    )
    
    order2 = Order(
        order_id="ORD-001",  # Duplicate
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=200.0,
        quantity=2
    )
    
    # First order should pass
    result1 = deduplicator.transform(order1)
    assert result1 is not None
    
    # Second order (duplicate) should be filtered
    result2 = deduplicator.transform(order2)
    assert result2 is None
    
    # Should have recorded duplicate
    assert deduplicator.duplicate_count == 1
    assert len(deduplicator.quality_issues) > 0


def test_deduplicator_highest_revenue():
    """Test deduplication keeping highest revenue."""
    deduplicator = Deduplicator(dedupe_key="order_id", keep="highest_revenue")
    
    order1 = Order(
        order_id="ORD-001",
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=100.0,
        quantity=1
    )
    
    order2 = Order(
        order_id="ORD-001",  # Duplicate with higher revenue
        customer_id="CUST-001",
        product_id="PROD-001",
        channel_id="CH-001",
        revenue=200.0,
        quantity=2
    )
    
    result1 = deduplicator.transform(order1)
    result2 = deduplicator.transform(order2)
    
    # Second order should replace first (higher revenue)
    assert result1 is None  # First is filtered
    assert result2 is not None  # Second is kept
    assert result2.revenue == 200.0


def test_transformation_pipeline():
    """Test full transformation pipeline."""
    pipeline = TransformationPipeline.create_default_pipeline()
    
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="  prod-001  ",
            channel_id="online",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            revenue=123.456,
            quantity=1
        ),
        Order(
            order_id="ORD-002",
            customer_id="CUST-002",
            product_id="PROD-002",
            channel_id="retail",
            timestamp=datetime(2024, 1, 15, 11, 30, 0),
            revenue=299.99,
            quantity=2
        ),
    ]
    
    transformed = pipeline.transform_batch(orders)
    
    assert len(transformed) == 2
    
    # Check normalization
    assert transformed[0].product_id == "PROD-001"  # Trimmed and uppercased
    assert transformed[0].channel_id == "ONLINE"  # Normalized
    assert transformed[0].revenue == 123.46  # Rounded
    
    # Check pipeline stats
    stats = pipeline.get_pipeline_stats()
    assert stats["total_input"] == 2
    assert stats["total_output"] == 2


def test_pipeline_with_duplicates():
    """Test pipeline with duplicate orders."""
    pipeline = TransformationPipeline.create_default_pipeline(dedupe=True)
    
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            revenue=100.0,
            quantity=1
        ),
        Order(
            order_id="ORD-001",  # Duplicate
            customer_id="CUST-001",
            product_id="PROD-001",
            channel_id="CH-001",
            revenue=100.0,
            quantity=1
        ),
        Order(
            order_id="ORD-002",
            customer_id="CUST-002",
            product_id="PROD-002",
            channel_id="CH-002",
            revenue=200.0,
            quantity=2
        ),
    ]
    
    transformed = pipeline.transform_batch(orders)
    
    # Should have filtered out duplicate
    assert len(transformed) == 2
    
    # Check stats
    stats = pipeline.get_pipeline_stats()
    assert stats["total_input"] == 3
    assert stats["total_output"] == 2
    assert stats["total_filtered"] == 1


def test_quality_report():
    """Test data quality reporting."""
    pipeline = TransformationPipeline.create_default_pipeline()
    
    orders = [
        Order(
            order_id="ORD-001",
            customer_id="CUST-001",
            product_id="  prod-001  ",
            channel_id="online",
            timestamp=datetime(2024, 1, 15, 10, 30, 0),
            revenue=123.456,
            quantity=1
        ),
    ]
    
    pipeline.transform_batch(orders)
    report = pipeline.get_quality_report()
    
    assert "total_issues" in report
    assert "by_severity" in report
    assert "by_type" in report
    assert report["total_issues"] > 0  # Should have some normalization issues logged


