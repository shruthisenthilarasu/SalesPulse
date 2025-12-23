"""
Analytics module for SalesPulse.
Handles data analysis and insights generation.
"""

from salespulse.analytics.metrics import (
    TimeGrain,
    Metric,
    TOTAL_REVENUE,
    AVERAGE_ORDER_VALUE,
    ORDER_COUNT,
    TOTAL_QUANTITY,
    REVENUE_BY_CHANNEL,
    UNIQUE_CUSTOMERS,
    UNIQUE_PRODUCTS,
    CUSTOMER_ORDER_RATE,
    CONVERSION_RATE,
)

from salespulse.analytics.aggregations import (
    ComparisonType,
    AggregatedMetric,
    PeriodComparison,
    TimeAggregator,
)

from salespulse.analytics.forecasting import (
    ForecastPoint,
    ForecastResult,
    RevenueForecaster,
)

__all__ = [
    # Metrics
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
    # Aggregations
    "ComparisonType",
    "AggregatedMetric",
    "PeriodComparison",
    "TimeAggregator",
    # Forecasting
    "ForecastPoint",
    "ForecastResult",
    "RevenueForecaster",
]

