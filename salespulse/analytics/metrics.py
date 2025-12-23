"""
Metric definitions for SalesPulse analytics.

Provides a declarative BI-style abstraction for defining sales KPIs.
Each metric includes a name, SQL expression, dimensions, and time grain.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class TimeGrain(str, Enum):
    """Enumeration for time grain options."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"
    NONE = "none"  # For non-time-series metrics


@dataclass
class Metric:
    """
    Metric definition for sales KPIs.
    
    A declarative abstraction that defines how to compute a metric,
    what dimensions it can be sliced by, and its time granularity.
    
    Attributes:
        name: Unique identifier for the metric
        expression: SQL expression to compute the metric (e.g., "SUM(revenue)")
        dimensions: List of dimension names that can be used to slice the metric
                   (e.g., ["channel_id", "channel_type", "product_id"])
        grain: Time grain for time-series aggregation (daily, weekly, monthly, etc.)
        description: Optional description of what the metric represents
        table: Base table to query from (default: "orders")
        filters: Optional dictionary of default filters to apply
    
    Example:
        >>> from salespulse.analytics import Metric, TimeGrain
        >>> metric = Metric(
        ...     name="total_revenue",
        ...     expression="SUM(revenue)",
        ...     dimensions=["channel_id", "channel_type"],
        ...     grain=TimeGrain.DAILY
        ... )
        >>> sql = metric.to_sql(dimensions=["channel_id"], start_date="2024-01-01")
        >>> # Use with StorageBackend.execute_query(sql)
    """
    name: str
    expression: str
    dimensions: List[str] = field(default_factory=list)
    grain: TimeGrain = TimeGrain.DAILY
    description: Optional[str] = None
    table: str = "orders"
    filters: Optional[Dict[str, Any]] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate metric definition."""
        if not self.name:
            raise ValueError("metric name is required")
        if not self.expression:
            raise ValueError("metric expression is required")
        if not isinstance(self.grain, TimeGrain):
            raise ValueError(f"grain must be a TimeGrain enum value, got {type(self.grain)}")
        
        # Validate dimensions are strings
        if not all(isinstance(dim, str) for dim in self.dimensions):
            raise ValueError("all dimensions must be strings")
        
        # Validate table name
        if not self.table or not isinstance(self.table, str):
            raise ValueError("table must be a non-empty string")
    
    def to_sql(
        self,
        dimensions: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        additional_filters: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate SQL query for this metric.
        
        Args:
            dimensions: List of dimensions to group by (subset of self.dimensions)
            start_date: Start date filter (ISO format string or date)
            end_date: End date filter (ISO format string or date)
            additional_filters: Additional WHERE clause filters
            
        Returns:
            SQL query string
        """
        # Select clause
        select_parts = [f"{self.expression} as {self.name}"]
        
        # Add time grain if specified
        group_by_parts = []
        if self.grain != TimeGrain.NONE:
            time_expr = self._get_time_expression()
            select_parts.insert(0, f"{time_expr} as date")
            group_by_parts.append(time_expr)
        
        # Add dimensions
        selected_dims = dimensions or []
        # Validate dimensions are allowed
        invalid_dims = [d for d in selected_dims if d not in self.dimensions]
        if invalid_dims:
            raise ValueError(f"Invalid dimensions: {invalid_dims}. Allowed: {self.dimensions}")
        
        for dim in selected_dims:
            select_parts.append(dim)
            group_by_parts.append(dim)
        
        # Build WHERE clause
        where_conditions = []
        
        # Time filters
        if start_date:
            where_conditions.append(f"timestamp >= '{start_date}'")
        if end_date:
            where_conditions.append(f"timestamp <= '{end_date}'")
        
        # Merge filters
        all_filters = {**(self.filters or {}), **(additional_filters or {})}
        for key, value in all_filters.items():
            if isinstance(value, str):
                where_conditions.append(f"{key} = '{value}'")
            else:
                where_conditions.append(f"{key} = {value}")
        
        where_clause = f"WHERE {' AND '.join(where_conditions)}" if where_conditions else ""
        
        # Build GROUP BY clause
        group_by_clause = f"GROUP BY {', '.join(group_by_parts)}" if group_by_parts else ""
        
        # Build ORDER BY clause
        order_by_parts = []
        if self.grain != TimeGrain.NONE:
            order_by_parts.append("date")
        order_by_parts.extend(selected_dims)
        order_by_clause = f"ORDER BY {', '.join(order_by_parts)}" if order_by_parts else ""
        
        # Construct full query with clean formatting
        query_parts = [
            f"SELECT {', '.join(select_parts)}",
            f"FROM {self.table}"
        ]
        
        if where_clause:
            query_parts.append(where_clause)
        if group_by_clause:
            query_parts.append(group_by_clause)
        if order_by_clause:
            query_parts.append(order_by_clause)
        
        return "\n".join(query_parts)
    
    def _get_time_expression(self) -> str:
        """Get SQL expression for time grain."""
        grain_map = {
            TimeGrain.HOURLY: "DATE_TRUNC('hour', timestamp)",
            TimeGrain.DAILY: "DATE(timestamp)",
            TimeGrain.WEEKLY: "DATE_TRUNC('week', timestamp)",
            TimeGrain.MONTHLY: "DATE_TRUNC('month', timestamp)",
            TimeGrain.QUARTERLY: "DATE_TRUNC('quarter', timestamp)",
            TimeGrain.YEARLY: "DATE_TRUNC('year', timestamp)",
        }
        return grain_map.get(self.grain, "DATE(timestamp)")
    
    def __repr__(self) -> str:
        """String representation of metric."""
        dims_str = ", ".join(self.dimensions) if self.dimensions else "none"
        desc_str = f" - {self.description}" if self.description else ""
        return f"Metric(name='{self.name}', expression='{self.expression}', dimensions=[{dims_str}], grain='{self.grain.value}'{desc_str})"


# Predefined common metrics
TOTAL_REVENUE = Metric(
    name="total_revenue",
    expression="SUM(revenue)",
    dimensions=["channel_id", "channel_type", "product_id", "customer_id"],
    grain=TimeGrain.DAILY,
    description="Total revenue across all orders"
)

AVERAGE_ORDER_VALUE = Metric(
    name="avg_order_value",
    expression="AVG(revenue)",
    dimensions=["channel_id", "channel_type", "product_id"],
    grain=TimeGrain.DAILY,
    description="Average value per order"
)

ORDER_COUNT = Metric(
    name="order_count",
    expression="COUNT(*)",
    dimensions=["channel_id", "channel_type", "product_id", "customer_id"],
    grain=TimeGrain.DAILY,
    description="Total number of orders"
)

TOTAL_QUANTITY = Metric(
    name="total_quantity",
    expression="SUM(quantity)",
    dimensions=["channel_id", "channel_type", "product_id"],
    grain=TimeGrain.DAILY,
    description="Total quantity of items sold"
)

REVENUE_BY_CHANNEL = Metric(
    name="revenue_by_channel",
    expression="SUM(revenue)",
    dimensions=["channel_id", "channel_type"],
    grain=TimeGrain.DAILY,
    description="Revenue broken down by sales channel"
)

UNIQUE_CUSTOMERS = Metric(
    name="unique_customers",
    expression="COUNT(DISTINCT customer_id)",
    dimensions=["channel_id", "channel_type"],
    grain=TimeGrain.DAILY,
    description="Number of unique customers"
)

UNIQUE_PRODUCTS = Metric(
    name="unique_products",
    expression="COUNT(DISTINCT product_id)",
    dimensions=["channel_id", "channel_type"],
    grain=TimeGrain.DAILY,
    description="Number of unique products sold"
)

# Note: Conversion rate typically requires traffic/visits data as denominator
# This metric represents orders per unique customer as a proxy
# For true conversion rate, join with traffic/visits table
CUSTOMER_ORDER_RATE = Metric(
    name="customer_order_rate",
    expression="COUNT(*) * 1.0 / NULLIF(COUNT(DISTINCT customer_id), 0)",
    dimensions=["channel_id", "channel_type"],
    grain=TimeGrain.DAILY,
    description="Average orders per customer (proxy for conversion rate)"
)

# Conversion rate placeholder - requires traffic data for proper calculation
CONVERSION_RATE = Metric(
    name="conversion_rate",
    expression="COUNT(*) * 100.0 / NULLIF(COUNT(*), 0)",  # Placeholder expression
    dimensions=["channel_id", "channel_type"],
    grain=TimeGrain.DAILY,
    description="Order conversion rate (requires traffic/visits data as denominator - customize expression based on your schema)",
    table="orders"
)

# Export all metrics
__all__ = [
    "TimeGrain",
    "Metric",
    "TOTAL_REVENUE",
    "AVERAGE_ORDER_VALUE",
    "ORDER_COUNT",
    "TOTAL_QUANTITY",
    "REVENUE_BY_CHANNEL",
    "UNIQUE_CUSTOMERS",
    "UNIQUE_PRODUCTS",
    "CUSTOMER_ORDER_RATE",
    "CONVERSION_RATE",
]

