"""
Deduplication transformer for removing duplicate orders.
"""

import logging
from typing import Optional, Set, Dict
from collections import defaultdict
from salespulse.models import Order
from salespulse.transform.base import Transformer

logger = logging.getLogger(__name__)


class Deduplicator(Transformer):
    """Removes duplicate orders based on configurable criteria."""
    
    def __init__(
        self,
        dedupe_key: str = "order_id",
        keep: str = "first",
        fuzzy_match: bool = False
    ):
        """
        Initialize deduplicator.
        
        Args:
            dedupe_key: Field to use for deduplication ('order_id', 'composite', 'timestamp')
            keep: Which duplicate to keep ('first', 'last', 'highest_revenue')
            fuzzy_match: Whether to use fuzzy matching for timestamps (within tolerance)
        """
        super().__init__("deduplicator")
        self.dedupe_key = dedupe_key
        self.keep = keep
        self.fuzzy_match = fuzzy_match
        self.seen_orders: Dict[str, Order] = {}
        self.duplicate_count = 0
    
    def _get_dedupe_key(self, order: Order) -> str:
        """Generate deduplication key for an order."""
        if self.dedupe_key == "order_id":
            return order.order_id
        elif self.dedupe_key == "composite":
            # Composite key: order_id + customer_id + product_id + timestamp (day)
            date_str = order.timestamp.strftime("%Y-%m-%d")
            return f"{order.order_id}|{order.customer_id}|{order.product_id}|{date_str}"
        elif self.dedupe_key == "timestamp":
            # Use timestamp rounded to nearest hour
            hour_str = order.timestamp.strftime("%Y-%m-%d-%H")
            return f"{order.order_id}|{hour_str}"
        else:
            return order.order_id
    
    def _should_keep(self, existing: Order, new: Order) -> bool:
        """Determine if new order should replace existing one."""
        if self.keep == "first":
            return False  # Keep existing (first)
        elif self.keep == "last":
            return True  # Keep new (last)
        elif self.keep == "highest_revenue":
            return new.revenue > existing.revenue
        else:
            return False
    
    def transform(self, order: Order) -> Optional[Order]:
        """Deduplicate order."""
        self.stats["processed"] += 1
        
        try:
            dedupe_key = self._get_dedupe_key(order)
            
            if dedupe_key in self.seen_orders:
                # Duplicate found
                existing_order = self.seen_orders[dedupe_key]
                self.duplicate_count += 1
                
                self.record_issue(
                    "duplicate_order",
                    "warning",
                    f"Duplicate order found: {order.order_id} (key: {dedupe_key})",
                    order_id=order.order_id,
                    original_value=f"Existing: {existing_order.order_id}, New: {order.order_id}"
                )
                
                # Decide which to keep
                if self._should_keep(existing_order, order):
                    # Replace with new order
                    self.seen_orders[dedupe_key] = order
                    self.stats["transformed"] += 1
                    return order
                else:
                    # Keep existing order
                    self.stats["transformed"] += 1
                    return None  # Filter out duplicate
            else:
                # New unique order
                self.seen_orders[dedupe_key] = order
                self.stats["transformed"] += 1
                return order
                
        except Exception as e:
            self.record_issue(
                "deduplication_error",
                "error",
                f"Failed to deduplicate order {order.order_id}: {str(e)}",
                order_id=order.order_id
            )
            self.stats["errors"] += 1
            logger.exception(f"Error deduplicating order {order.order_id}")
            return None
    
    def get_stats(self) -> Dict:
        """Get deduplication statistics."""
        base_stats = super().get_stats()
        base_stats["duplicates_found"] = self.duplicate_count
        base_stats["unique_orders"] = len(self.seen_orders)
        return base_stats
    
    def reset(self):
        """Reset internal state (useful for batch processing)."""
        self.seen_orders.clear()
        self.duplicate_count = 0
        self.quality_issues.clear()
        self.stats = {
            "processed": 0,
            "transformed": 0,
            "errors": 0,
            "warnings": 0
        }


