"""
Data normalization transformers for cleaning and standardizing data.
"""

import re
import logging
from typing import Optional
from datetime import datetime, timezone
from salespulse.models import Order, ChannelType
from salespulse.transform.base import Transformer, DataQualityIssue

logger = logging.getLogger(__name__)


class TimestampNormalizer(Transformer):
    """Normalizes timestamps to UTC and standard format."""
    
    def __init__(self, target_timezone: timezone = timezone.utc):
        """
        Initialize timestamp normalizer.
        
        Args:
            target_timezone: Target timezone for normalization (default: UTC)
        """
        super().__init__("timestamp_normalizer")
        self.target_timezone = target_timezone
    
    def transform(self, order: Order) -> Optional[Order]:
        """Normalize order timestamp."""
        self.stats["processed"] += 1
        
        try:
            # Ensure timestamp is timezone-aware
            original_timestamp = order.timestamp
            if order.timestamp.tzinfo is None:
                # For timezone-naive timestamps, assume they're already in target timezone
                # This avoids issues where naive timestamps get incorrectly converted
                normalized_timestamp = order.timestamp.replace(tzinfo=self.target_timezone)
                self.record_issue(
                    "missing_timezone",
                    "warning",
                    f"Order {order.order_id} timestamp missing timezone, assumed {self.target_timezone}",
                    order_id=order.order_id,
                    field_name="timestamp",
                    original_value=str(original_timestamp),
                    corrected_value=str(normalized_timestamp)
                )
            else:
                # Convert to target timezone
                normalized_timestamp = order.timestamp.astimezone(self.target_timezone)
            
            # Check for future dates (data quality issue)
            # Allow small tolerance for clock skew (1 hour)
            from datetime import timedelta
            now = datetime.now(self.target_timezone)
            tolerance = timedelta(hours=1)
            if normalized_timestamp > (now + tolerance):
                self.record_issue(
                    "future_timestamp",
                    "warning",
                    f"Order {order.order_id} has future timestamp",
                    order_id=order.order_id,
                    field_name="timestamp",
                    original_value=str(normalized_timestamp)
                )
                # Don't fail, just warn - might be legitimate future orders
            
            # Create new order with normalized timestamp
            normalized_order = Order(
                order_id=order.order_id,
                customer_id=order.customer_id,
                product_id=order.product_id,
                channel_id=order.channel_id,
                timestamp=normalized_timestamp,
                revenue=order.revenue,
                quantity=order.quantity,
                channel_type=order.channel_type,
                created_at=order.created_at,
                updated_at=datetime.now()
            )
            
            self.stats["transformed"] += 1
            return normalized_order
            
        except Exception as e:
            self.record_issue(
                "timestamp_error",
                "error",
                f"Failed to normalize timestamp for order {order.order_id}: {str(e)}",
                order_id=order.order_id,
                field_name="timestamp"
            )
            self.stats["errors"] += 1
            logger.exception(f"Error normalizing timestamp for order {order.order_id}")
            return None


class CurrencyNormalizer(Transformer):
    """Normalizes currency values to a standard base currency."""
    
    def __init__(self, base_currency: str = "USD", exchange_rates: dict = None):
        """
        Initialize currency normalizer.
        
        Args:
            base_currency: Target currency code (default: USD)
            exchange_rates: Dictionary of exchange rates {currency: rate_to_base}
        """
        super().__init__("currency_normalizer")
        self.base_currency = base_currency
        self.exchange_rates = exchange_rates or {}
    
    def transform(self, order: Order) -> Optional[Order]:
        """Normalize order revenue to base currency."""
        self.stats["processed"] += 1
        
        try:
            # Revenue is already in base currency (assumed from ingestion)
            # This transformer can be extended for multi-currency support
            normalized_revenue = order.revenue
            
            # Round to 2 decimal places for currency precision
            normalized_revenue = round(normalized_revenue, 2)
            
            # Check for suspiciously large or small values
            if normalized_revenue > 1000000:
                self.record_issue(
                    "unusually_large_revenue",
                    "warning",
                    f"Order {order.order_id} has unusually large revenue: ${normalized_revenue:,.2f}",
                    order_id=order.order_id,
                    field_name="revenue",
                    original_value=order.revenue,
                    corrected_value=normalized_revenue
                )
            
            if normalized_revenue == 0 and order.quantity > 0:
                self.record_issue(
                    "zero_revenue",
                    "warning",
                    f"Order {order.order_id} has zero revenue with quantity {order.quantity}",
                    order_id=order.order_id,
                    field_name="revenue",
                    original_value=order.revenue
                )
            
            # Create normalized order
            normalized_order = Order(
                order_id=order.order_id,
                customer_id=order.customer_id,
                product_id=order.product_id,
                channel_id=order.channel_id,
                timestamp=order.timestamp,
                revenue=normalized_revenue,
                quantity=order.quantity,
                channel_type=order.channel_type,
                created_at=order.created_at,
                updated_at=datetime.now()
            )
            
            self.stats["transformed"] += 1
            return normalized_order
            
        except Exception as e:
            self.record_issue(
                "currency_error",
                "error",
                f"Failed to normalize currency for order {order.order_id}: {str(e)}",
                order_id=order.order_id,
                field_name="revenue"
            )
            self.stats["errors"] += 1
            logger.exception(f"Error normalizing currency for order {order.order_id}")
            return None


class ProductNameNormalizer(Transformer):
    """Normalizes product IDs and names to standard format."""
    
    def __init__(self, product_mapping: dict = None, case_sensitive: bool = False):
        """
        Initialize product name normalizer.
        
        Args:
            product_mapping: Dictionary mapping old product IDs to standardized IDs
            case_sensitive: Whether product ID matching is case-sensitive
        """
        super().__init__("product_normalizer")
        self.product_mapping = product_mapping or {}
        self.case_sensitive = case_sensitive
    
    def _normalize_product_id(self, product_id: str) -> str:
        """Normalize a product ID."""
        if not product_id:
            return product_id
        
        # Trim whitespace
        normalized = product_id.strip()
        
        # Apply mapping if available
        lookup_key = normalized if self.case_sensitive else normalized.upper()
        if lookup_key in self.product_mapping:
            normalized = self.product_mapping[lookup_key]
        
        # Standardize format: remove extra spaces, convert to uppercase
        if not self.case_sensitive:
            normalized = normalized.upper()
        
        # Remove special characters except hyphens and underscores
        normalized = re.sub(r'[^\w\-]', '', normalized)
        
        return normalized
    
    def transform(self, order: Order) -> Optional[Order]:
        """Normalize product ID."""
        self.stats["processed"] += 1
        
        try:
            original_product_id = order.product_id
            normalized_product_id = self._normalize_product_id(order.product_id)
            
            if normalized_product_id != original_product_id:
                self.record_issue(
                    "product_id_normalized",
                    "info",
                    f"Product ID normalized: '{original_product_id}' -> '{normalized_product_id}'",
                    order_id=order.order_id,
                    field_name="product_id",
                    original_value=original_product_id,
                    corrected_value=normalized_product_id
                )
            
            if not normalized_product_id:
                self.record_issue(
                    "empty_product_id",
                    "error",
                    f"Order {order.order_id} has empty product ID after normalization",
                    order_id=order.order_id,
                    field_name="product_id"
                )
                self.stats["errors"] += 1
                return None
            
            # Create normalized order
            normalized_order = Order(
                order_id=order.order_id,
                customer_id=order.customer_id,
                product_id=normalized_product_id,
                channel_id=order.channel_id,
                timestamp=order.timestamp,
                revenue=order.revenue,
                quantity=order.quantity,
                channel_type=order.channel_type,
                created_at=order.created_at,
                updated_at=datetime.now()
            )
            
            self.stats["transformed"] += 1
            return normalized_order
            
        except Exception as e:
            self.record_issue(
                "product_normalization_error",
                "error",
                f"Failed to normalize product ID for order {order.order_id}: {str(e)}",
                order_id=order.order_id,
                field_name="product_id"
            )
            self.stats["errors"] += 1
            logger.exception(f"Error normalizing product ID for order {order.order_id}")
            return None


class ChannelLabelNormalizer(Transformer):
    """Normalizes channel IDs and labels to standard format."""
    
    def __init__(self, channel_mapping: dict = None):
        """
        Initialize channel label normalizer.
        
        Args:
            channel_mapping: Dictionary mapping channel variations to standardized IDs
        """
        super().__init__("channel_normalizer")
        self.channel_mapping = channel_mapping or {
            # Common variations
            "online": "ONLINE",
            "web": "ONLINE",
            "website": "ONLINE",
            "ecommerce": "ONLINE",
            "retail": "RETAIL",
            "store": "RETAIL",
            "brick-mortar": "RETAIL",
            "wholesale": "WHOLESALE",
            "b2b": "WHOLESALE",
            "enterprise": "WHOLESALE",
        }
    
    def _normalize_channel_id(self, channel_id: str) -> str:
        """Normalize a channel ID."""
        if not channel_id:
            return channel_id
        
        # Trim and convert to uppercase
        normalized = channel_id.strip().upper()
        
        # Apply mapping
        lookup_key = normalized.lower()
        if lookup_key in self.channel_mapping:
            normalized = self.channel_mapping[lookup_key]
        
        # Remove special characters except hyphens and underscores
        normalized = re.sub(r'[^\w\-]', '', normalized)
        
        return normalized
    
    def transform(self, order: Order) -> Optional[Order]:
        """Normalize channel ID."""
        self.stats["processed"] += 1
        
        try:
            original_channel_id = order.channel_id
            normalized_channel_id = self._normalize_channel_id(order.channel_id)
            
            if normalized_channel_id != original_channel_id:
                self.record_issue(
                    "channel_id_normalized",
                    "info",
                    f"Channel ID normalized: '{original_channel_id}' -> '{normalized_channel_id}'",
                    order_id=order.order_id,
                    field_name="channel_id",
                    original_value=original_channel_id,
                    corrected_value=normalized_channel_id
                )
            
            if not normalized_channel_id:
                self.record_issue(
                    "empty_channel_id",
                    "error",
                    f"Order {order.order_id} has empty channel ID after normalization",
                    order_id=order.order_id,
                    field_name="channel_id"
                )
                self.stats["errors"] += 1
                return None
            
            # Create normalized order
            normalized_order = Order(
                order_id=order.order_id,
                customer_id=order.customer_id,
                product_id=order.product_id,
                channel_id=normalized_channel_id,
                timestamp=order.timestamp,
                revenue=order.revenue,
                quantity=order.quantity,
                channel_type=order.channel_type,
                created_at=order.created_at,
                updated_at=datetime.now()
            )
            
            self.stats["transformed"] += 1
            return normalized_order
            
        except Exception as e:
            self.record_issue(
                "channel_normalization_error",
                "error",
                f"Failed to normalize channel ID for order {order.order_id}: {str(e)}",
                order_id=order.order_id,
                field_name="channel_id"
            )
            self.stats["errors"] += 1
            logger.exception(f"Error normalizing channel ID for order {order.order_id}")
            return None

