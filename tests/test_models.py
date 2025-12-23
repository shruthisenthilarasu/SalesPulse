"""
Tests for core data models.
"""

import pytest
from datetime import datetime
from salespulse.models import (
    ChannelType,
    Customer,
    Product,
    Channel,
    Order,
)


def test_customer_creation():
    """Test creating a valid customer."""
    customer = Customer(
        customer_id="C001",
        name="Acme Corp",
        email="contact@acme.com",
        customer_type=ChannelType.B2B
    )
    assert customer.customer_id == "C001"
    assert customer.name == "Acme Corp"
    assert customer.email == "contact@acme.com"
    assert customer.customer_type == ChannelType.B2B


def test_customer_validation():
    """Test customer validation."""
    # Missing customer_id
    with pytest.raises(ValueError, match="customer_id is required"):
        Customer(
            customer_id="",
            name="Test",
            email="test@test.com",
            customer_type=ChannelType.B2B
        )
    
    # Missing name
    with pytest.raises(ValueError, match="name is required"):
        Customer(
            customer_id="C001",
            name="",
            email="test@test.com",
            customer_type=ChannelType.B2B
        )
    
    # Invalid email
    with pytest.raises(ValueError, match="email must be a valid email address"):
        Customer(
            customer_id="C001",
            name="Test",
            email="invalid-email",
            customer_type=ChannelType.B2B
        )


def test_product_creation():
    """Test creating a valid product."""
    product = Product(
        product_id="P001",
        name="Widget A",
        sku="WID-A-001",
        price=99.99
    )
    assert product.product_id == "P001"
    assert product.name == "Widget A"
    assert product.sku == "WID-A-001"
    assert product.price == 99.99


def test_product_validation():
    """Test product validation."""
    # Negative price
    with pytest.raises(ValueError, match="price must be non-negative"):
        Product(
            product_id="P001",
            name="Test",
            sku="TEST-001",
            price=-10.0
        )


def test_channel_creation():
    """Test creating a valid channel."""
    channel = Channel(
        channel_id="CH001",
        name="Online Store",
        channel_type=ChannelType.D2C
    )
    assert channel.channel_id == "CH001"
    assert channel.name == "Online Store"
    assert channel.channel_type == ChannelType.D2C


def test_order_creation():
    """Test creating a valid order."""
    order = Order(
        order_id="O001",
        customer_id="C001",
        product_id="P001",
        channel_id="CH001",
        revenue=199.98,
        quantity=2,
        channel_type=ChannelType.B2B
    )
    assert order.order_id == "O001"
    assert order.revenue == 199.98
    assert order.quantity == 2
    assert order.channel_type == ChannelType.B2B


def test_order_validation():
    """Test order validation."""
    # Negative revenue
    with pytest.raises(ValueError, match="revenue must be non-negative"):
        Order(
            order_id="O001",
            customer_id="C001",
            product_id="P001",
            channel_id="CH001",
            revenue=-100.0
        )
    
    # Invalid quantity
    with pytest.raises(ValueError, match="quantity must be at least 1"):
        Order(
            order_id="O001",
            customer_id="C001",
            product_id="P001",
            channel_id="CH001",
            quantity=0
        )
    
    # Future timestamp
    future_time = datetime(2099, 12, 31)
    with pytest.raises(ValueError, match="timestamp cannot be in the future"):
        Order(
            order_id="O001",
            customer_id="C001",
            product_id="P001",
            channel_id="CH001",
            timestamp=future_time
        )


