"""
Tests for data ingestion module.
"""

import pytest
from pathlib import Path
from datetime import datetime

from salespulse.ingestion import (
    OnlineSalesSource,
    RetailPartnerSource,
    WholesaleSource,
    IngestionError,
)
from salespulse.models import ChannelType


def test_online_sales_ingestion():
    """Test ingesting online sales data."""
    source = OnlineSalesSource()
    file_path = Path("data/online_sales_sample.csv")
    
    orders = list(source.ingest(file_path))
    
    assert len(orders) == 5
    assert source.stats["successful"] == 5
    assert source.stats["total_rows"] == 5
    
    # Check first order
    order = orders[0]
    assert order.order_id == "ORD-001"
    assert order.customer_id == "CUST-001"
    assert order.product_id == "PROD-101"
    assert order.revenue == 299.99
    assert order.quantity == 2
    assert order.channel_type == ChannelType.D2C


def test_retail_partner_ingestion():
    """Test ingesting retail partner data."""
    source = RetailPartnerSource()
    file_path = Path("data/retail_partner_sample.csv")
    
    orders = list(source.ingest(file_path))
    
    # Should handle missing customer_id by generating one
    assert len(orders) == 5
    assert source.stats["successful"] == 5
    
    # Check that missing customer_id was handled
    orders_with_generated_customer = [
        o for o in orders if o.customer_id.startswith("RETAIL_")
    ]
    assert len(orders_with_generated_customer) == 1


def test_wholesale_ingestion():
    """Test ingesting wholesale data."""
    source = WholesaleSource()
    file_path = Path("data/wholesale_sample.csv")
    
    orders = list(source.ingest(file_path))
    
    assert len(orders) == 5
    assert source.stats["successful"] == 5
    
    # Check B2B channel type
    assert all(o.channel_type == ChannelType.B2B for o in orders)
    
    # Check revenue parsing
    assert orders[0].revenue == 5000.00
    assert orders[1].revenue == 12000.00


def test_malformed_data_handling():
    """Test handling of malformed data."""
    source = OnlineSalesSource()
    file_path = Path("data/malformed_sample.csv")
    
    orders = list(source.ingest(file_path))
    
    # Should only process valid rows
    # ORD-M006 should be valid
    assert len(orders) == 1
    assert orders[0].order_id == "ORD-M006"
    
    # Should have recorded errors
    assert source.stats["failed"] > 0
    assert len(source.errors) > 0
    
    # Check error details
    error_messages = [e["error"] for e in source.errors]
    assert any("Missing" in msg for msg in error_messages) or \
           any("Validation error" in msg for msg in error_messages)


def test_missing_file():
    """Test handling of missing file."""
    source = OnlineSalesSource()
    file_path = Path("data/nonexistent.csv")
    
    with pytest.raises(IngestionError):
        list(source.ingest(file_path))


def test_column_name_variations():
    """Test that different column name variations are handled."""
    # Create a CSV with different column names
    test_csv = Path("data/test_variations.csv")
    test_csv.write_text(
        "Order Number,Customer,SKU,Total,Units,Date\n"
        "ORD-V001,CUST-V001,PROD-V001,$199.99,2,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    assert len(orders) == 1
    assert orders[0].order_id == "ORD-V001"
    assert orders[0].revenue == 199.99
    
    # Cleanup
    test_csv.unlink()


def test_currency_parsing():
    """Test parsing of currency values."""
    test_csv = Path("data/test_currency.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-C001,CUST-001,PROD-101,$1,234.56,2,2024-01-15\n"
        "ORD-C002,CUST-002,PROD-102,999.99,1,2024-01-15\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    assert len(orders) == 2
    assert orders[0].revenue == 1234.56
    assert orders[1].revenue == 999.99
    
    # Cleanup
    test_csv.unlink()


def test_empty_rows_handling():
    """Test handling of empty rows."""
    test_csv = Path("data/test_empty.csv")
    test_csv.write_text(
        "order_id,customer_id,product_id,revenue,quantity,order_date\n"
        "ORD-E001,CUST-001,PROD-101,199.99,1,2024-01-15\n"
        ",,,,,\n"
        "ORD-E002,CUST-002,PROD-102,299.99,2,2024-01-16\n"
    )
    
    source = OnlineSalesSource()
    orders = list(source.ingest(test_csv))
    
    assert len(orders) == 2
    assert source.stats["skipped"] == 1
    
    # Cleanup
    test_csv.unlink()


