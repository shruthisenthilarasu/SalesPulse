"""
Core data models for SalesPulse.
Defines dataclasses for Order, Customer, Product, and Channel entities.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum


class ChannelType(str, Enum):
    """Enumeration for channel types."""
    B2B = "B2B"
    D2C = "D2C"


@dataclass
class Customer:
    """Customer entity representing a buyer (B2B or D2C)."""
    customer_id: str
    name: str
    email: str
    customer_type: ChannelType
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None
    
    def __post_init__(self):
        """Validate required fields."""
        if not self.customer_id:
            raise ValueError("customer_id is required")
        if not self.name:
            raise ValueError("name is required")
        if not self.email:
            raise ValueError("email is required")
        if not isinstance(self.customer_type, ChannelType):
            raise ValueError(f"customer_type must be ChannelType.B2B or ChannelType.D2C, got {type(self.customer_type)}")
        
        # Basic email validation
        if "@" not in self.email:
            raise ValueError("email must be a valid email address")


@dataclass
class Product:
    """Product entity representing a sellable item."""
    product_id: str
    name: str
    sku: str
    price: float
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None
    
    def __post_init__(self):
        """Validate required fields."""
        if not self.product_id:
            raise ValueError("product_id is required")
        if not self.name:
            raise ValueError("name is required")
        if not self.sku:
            raise ValueError("sku is required")
        if self.price < 0:
            raise ValueError("price must be non-negative")


@dataclass
class Channel:
    """Channel entity representing a sales channel (B2B or D2C)."""
    channel_id: str
    name: str
    channel_type: ChannelType
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None
    
    def __post_init__(self):
        """Validate required fields."""
        if not self.channel_id:
            raise ValueError("channel_id is required")
        if not self.name:
            raise ValueError("name is required")
        if not isinstance(self.channel_type, ChannelType):
            raise ValueError(f"channel_type must be ChannelType.B2B or ChannelType.D2C, got {type(self.channel_type)}")


@dataclass
class Order:
    """Order entity representing a sales transaction."""
    order_id: str
    customer_id: str
    product_id: str
    channel_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    revenue: float = 0.0
    quantity: int = 1
    channel_type: Optional[ChannelType] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None
    
    def __post_init__(self):
        """Validate required fields."""
        if not self.order_id:
            raise ValueError("order_id is required")
        if not self.customer_id:
            raise ValueError("customer_id is required")
        if not self.product_id:
            raise ValueError("product_id is required")
        if not self.channel_id:
            raise ValueError("channel_id is required")
        if self.revenue < 0:
            raise ValueError("revenue must be non-negative")
        if self.quantity < 1:
            raise ValueError("quantity must be at least 1")
        
        # Validate timestamp is not in the future
        # Handle both timezone-aware and timezone-naive timestamps
        # Allow 1 hour tolerance for clock skew and timezone conversion
        from datetime import timedelta
        if self.timestamp.tzinfo:
            now = datetime.now(self.timestamp.tzinfo)
        else:
            now = datetime.now()
        tolerance = timedelta(hours=1)
        if self.timestamp > (now + tolerance):
            raise ValueError("timestamp cannot be in the future")


# Export all models for easy importing
__all__ = [
    "ChannelType",
    "Customer",
    "Product",
    "Channel",
    "Order",
]

