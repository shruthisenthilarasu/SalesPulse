"""
Example usage of SalesPulse metrics module.

Demonstrates declarative metric definitions for BI-style analytics.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.analytics import (
    Metric,
    TimeGrain,
    TOTAL_REVENUE,
    AVERAGE_ORDER_VALUE,
    ORDER_COUNT,
    REVENUE_BY_CHANNEL,
    UNIQUE_CUSTOMERS,
)


def main():
    """Demonstrate metric definitions and SQL generation."""
    
    print("=" * 60)
    print("SalesPulse Metrics Example")
    print("=" * 60)
    
    # Example 1: Using predefined metrics
    print("\n1. Predefined Metrics")
    print("-" * 60)
    
    print(f"\n{TOTAL_REVENUE}")
    print(f"\n{AVERAGE_ORDER_VALUE}")
    print(f"\n{ORDER_COUNT}")
    
    # Example 2: Creating custom metrics
    print("\n2. Creating Custom Metrics")
    print("-" * 60)
    
    # Custom metric: Revenue per product
    revenue_per_product = Metric(
        name="revenue_per_product",
        expression="SUM(revenue)",
        dimensions=["product_id", "channel_type"],
        grain=TimeGrain.MONTHLY,
        description="Monthly revenue per product"
    )
    print(f"\n✓ Created custom metric: {revenue_per_product.name}")
    print(f"  Expression: {revenue_per_product.expression}")
    print(f"  Dimensions: {revenue_per_product.dimensions}")
    print(f"  Grain: {revenue_per_product.grain.value}")
    
    # Custom metric: Top customers (no time grain)
    top_customer_revenue = Metric(
        name="customer_total_revenue",
        expression="SUM(revenue)",
        dimensions=["customer_id"],
        grain=TimeGrain.NONE,
        description="Total revenue per customer (all-time)"
    )
    print(f"\n✓ Created custom metric: {top_customer_revenue.name}")
    print(f"  Grain: {top_customer_revenue.grain.value} (no time series)")
    
    # Example 3: Generating SQL queries from metrics
    print("\n3. Generating SQL Queries")
    print("-" * 60)
    
    # Generate SQL for total revenue by channel
    print("\n3.1 Total Revenue by Channel (Daily)")
    print("-" * 60)
    sql1 = TOTAL_REVENUE.to_sql(
        dimensions=["channel_id", "channel_type"],
        start_date="2024-01-01",
        end_date="2024-12-31"
    )
    print(sql1)
    
    # Generate SQL for average order value by product
    print("\n3.2 Average Order Value by Product (Daily)")
    print("-" * 60)
    sql2 = AVERAGE_ORDER_VALUE.to_sql(
        dimensions=["product_id"],
        start_date="2024-01-01"
    )
    print(sql2)
    
    # Generate SQL for monthly revenue per product
    print("\n3.3 Monthly Revenue per Product")
    print("-" * 60)
    sql3 = revenue_per_product.to_sql(
        dimensions=["product_id", "channel_type"]
    )
    print(sql3)
    
    # Generate SQL for all-time customer revenue (no time grain)
    print("\n3.4 All-Time Customer Revenue (No Time Grain)")
    print("-" * 60)
    sql4 = top_customer_revenue.to_sql(
        dimensions=["customer_id"],
        additional_filters={"channel_type": "B2B"}
    )
    print(sql4)
    
    # Example 4: Different time grains
    print("\n4. Different Time Grains")
    print("-" * 60)
    
    weekly_revenue = Metric(
        name="weekly_revenue",
        expression="SUM(revenue)",
        dimensions=["channel_type"],
        grain=TimeGrain.WEEKLY,
        description="Weekly revenue by channel type"
    )
    
    monthly_revenue = Metric(
        name="monthly_revenue",
        expression="SUM(revenue)",
        dimensions=["channel_type"],
        grain=TimeGrain.MONTHLY,
        description="Monthly revenue by channel type"
    )
    
    print("\n4.1 Weekly Revenue SQL")
    print("-" * 60)
    print(weekly_revenue.to_sql(dimensions=["channel_type"]))
    
    print("\n4.2 Monthly Revenue SQL")
    print("-" * 60)
    print(monthly_revenue.to_sql(dimensions=["channel_type"]))
    
    # Example 5: Metric validation
    print("\n5. Metric Validation")
    print("-" * 60)
    
    try:
        invalid_metric = Metric(
            name="",  # Empty name should fail
            expression="SUM(revenue)",
            dimensions=["channel_id"],
            grain=TimeGrain.DAILY
        )
    except ValueError as e:
        print(f"✓ Validation caught error: {e}")
    
    try:
        invalid_dimension = TOTAL_REVENUE.to_sql(
            dimensions=["invalid_dimension"]  # Not in allowed dimensions
        )
    except ValueError as e:
        print(f"✓ Validation caught invalid dimension: {e}")
    
    # Example 6: Example metric combinations
    print("\n6. Common Metric Combinations")
    print("-" * 60)
    
    print("\n6.1 Revenue by Channel (Daily)")
    print("-" * 60)
    print(REVENUE_BY_CHANNEL.to_sql(dimensions=["channel_id", "channel_type"]))
    
    print("\n6.2 Order Count with Unique Customers (Daily)")
    print("-" * 60)
    # You could combine metrics, but for simplicity, here's a single metric query
    combined_metric = Metric(
        name="orders_and_customers",
        expression="COUNT(*), COUNT(DISTINCT customer_id)",
        dimensions=["channel_type"],
        grain=TimeGrain.DAILY,
        description="Order count and unique customers"
    )
    print(combined_metric.to_sql(dimensions=["channel_type"]))
    
    print("\n" + "=" * 60)
    print("Metrics Example Complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("  - Use these metrics with StorageBackend.execute_query()")
    print("  - Build dashboards using metric definitions")
    print("  - Create metric catalogs for your BI tools")


if __name__ == "__main__":
    main()

