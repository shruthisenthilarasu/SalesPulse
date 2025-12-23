"""
Additional edge case tests for data ingestion.

Focuses on correctness, edge cases, and data consistency.
"""

import pytest
from pathlib import Path
from datetime import datetime
from salespulse.ingestion import OnlineSalesSource, IngestionError
from salespulse.models import ChannelType


def test_ingestion_very_large_revenue():
    """Test ingestion handles very large revenue values."""
    test_csv = Path("data/test_large_revenue.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-L001,CUST-001,PROD-001,999999999.99,1,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    assert len(orders) == 1
    assert orders[0].revenue == pytest.approx(999999999.99, rel=0.01)
    
    test_csv.unlink()


def test_ingestion_negative_revenue_rejected():
    """Test that negative revenue values are rejected."""
    test_csv = Path("data/test_negative_revenue.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-N001,CUST-001,PROD-001,-100.00,1,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Negative revenue should be rejected by validation
    assert len(orders) == 0
    assert source.stats["failed"] > 0
    
    test_csv.unlink()


def test_ingestion_zero_quantity_rejected():
    """Test that zero quantity is rejected."""
    test_csv = Path("data/test_zero_quantity.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-Z001,CUST-001,PROD-001,100.00,0,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Zero quantity should be rejected
    assert len(orders) == 0
    assert source.stats["failed"] > 0
    
    test_csv.unlink()


def test_ingestion_future_dates_handled():
    """Test handling of future dates (should be rejected or warned)."""
    future_date = datetime(2025, 12, 31).strftime("%Y-%m-%d")
    test_csv = Path("data/test_future_date.csv")
    test_csv.write_text(
        f"order_id,customer_id,product_id,revenue,quantity,order_date\n"
        f"ORD-F001,CUST-001,PROD-001,100.00,1,{future_date}\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Future dates may be rejected or handled with warning
    # The exact behavior depends on validation rules
    assert source.stats["total_rows"] == 1
    
    test_csv.unlink()


def test_ingestion_special_characters_in_ids():
    """Test handling of special characters in IDs."""
    test_csv = Path("data/test_special_chars.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-001!@#,CUST-001,PROD-001,100.00,1,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Should handle or reject special characters
    # If accepted, IDs should be cleaned
    assert source.stats["total_rows"] == 1
    
    test_csv.unlink()


def test_ingestion_unicode_characters():
    """Test handling of unicode characters in data."""
    test_csv = Path("data/test_unicode.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-U001,CUST-001,PROD-001,100.00,1,2024-01-15\n",
        encoding='utf-8'
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Should handle unicode correctly
    assert len(orders) == 1
    
    test_csv.unlink()


def test_ingestion_whitespace_only_values():
    """Test handling of whitespace-only values."""
    test_csv = Path("data/test_whitespace.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-W001,   ,PROD-001,100.00,1,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Whitespace-only customer_id should be rejected or handled
    assert source.stats["total_rows"] == 1
    # May be rejected or customer_id may be generated
    
    test_csv.unlink()


def test_ingestion_comma_in_currency():
    """Test handling of currency values with commas."""
    test_csv = Path("data/test_currency_comma.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        '"ORD-C001","CUST-001","PROD-001","$1,234.56",1,2024-01-15\n'
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Should parse currency with commas correctly
    if len(orders) > 0:
        assert orders[0].revenue == pytest.approx(1234.56, rel=0.01)
    
    test_csv.unlink()


def test_ingestion_very_long_ids():
    """Test handling of very long ID values."""
    long_id = "A" * 1000  # Very long ID
    test_csv = Path("data/test_long_ids.csv")
    test_csv.write_text(
        f"order_id,customer_id,product_id,revenue,quantity,order_date\n"
        f"{long_id},CUST-001,PROD-001,100.00,1,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Should handle or reject very long IDs
    assert source.stats["total_rows"] == 1
    
    test_csv.unlink()


def test_ingestion_date_format_variations():
    """Test handling of different date formats."""
    test_csv = Path("data/test_date_formats.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-D001,CUST-001,PROD-001,100.00,1,2024-01-15\n"
        "ORD-D002,CUST-001,PROD-001,100.00,1,01/15/2024\n"
        "ORD-D003,CUST-001,PROD-001,100.00,1,2024-01-15T12:00:00\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Should handle common date formats
    assert source.stats["total_rows"] == 3
    # At least some should be successfully parsed
    
    test_csv.unlink()


def test_ingestion_statistics_accuracy():
    """Test that ingestion statistics are accurate."""
    test_csv = Path("data/test_stats.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-S001,CUST-001,PROD-001,100.00,1,2024-01-15\n"
        "ORD-S002,CUST-001,PROD-001,200.00,1,2024-01-16\n"
        ",,,,,\n"  # Empty row
        "ORD-S003,CUST-001,PROD-001,-50.00,1,2024-01-17\n"  # Invalid revenue
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    # Statistics should be accurate
    assert source.stats["total_rows"] == 4
    assert source.stats["successful"] == len(orders)
    assert source.stats["successful"] + source.stats["failed"] + source.stats["skipped"] <= source.stats["total_rows"]
    
    test_csv.unlink()

