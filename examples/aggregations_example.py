"""
Example usage of SalesPulse time-based aggregations and period-over-period comparisons.

Demonstrates how to:
- Aggregate metrics across time windows (daily, weekly, monthly, quarterly)
- Compute period-over-period comparisons (WoW, MoM, QoQ, YoY)
- Calculate absolute and percentage changes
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
    ComparisonType,
    TimeAggregator,
)
from salespulse.storage import DuckDBBackend
from salespulse.models import Order, Customer, Product, Channel, ChannelType


def create_sample_data(storage: DuckDBBackend):
    """Create sample data for demonstration."""
    # Create reference data
    customer = Customer("CUST-001", "Acme Corp", "sales@acme.com", ChannelType.B2B)
    product = Product("PROD-001", "Widget", "WID-001", 99.99)
    channel = Channel("CH-001", "Online Store", ChannelType.D2C)
    
    storage.insert_customer(customer)
    storage.insert_product(product)
    storage.insert_channel(channel)
    
    # Create orders spread across different time periods
    base_date = datetime(2024, 1, 1, 12, 0, 0)
    orders = []
    
    # Generate orders for current month (January 2024)
    for day in range(1, 32):
        date = base_date.replace(day=day)
        if date.month == 1:  # Only January dates
            orders.append(Order(
                order_id=f"ORD-2024-01-{day:02d}",
                customer_id=customer.customer_id,
                product_id=product.product_id,
                channel_id=channel.channel_id,
                timestamp=date,
                revenue=100.0 + (day * 10),  # Increasing revenue
                quantity=1,
                channel_type=ChannelType.D2C
            ))
    
    # Generate orders for previous month (December 2023)
    prev_month_base = datetime(2023, 12, 1, 12, 0, 0)
    for day in range(1, 32):
        date = prev_month_base.replace(day=day)
        if date.month == 12:  # Only December dates
            orders.append(Order(
                order_id=f"ORD-2023-12-{day:02d}",
                customer_id=customer.customer_id,
                product_id=product.product_id,
                channel_id=channel.channel_id,
                timestamp=date,
                revenue=80.0 + (day * 5),  # Lower revenue than current month
                quantity=1,
                channel_type=ChannelType.D2C
            ))
    
    # Generate orders for current week and previous week
    # Current week (let's say week starting Jan 15, 2024)
    week_start = datetime(2024, 1, 15, 12, 0, 0)
    for day_offset in range(7):
        date = week_start + timedelta(days=day_offset)
        orders.append(Order(
            order_id=f"ORD-WEEK-{date.strftime('%Y%m%d')}",
            customer_id=customer.customer_id,
            product_id=product.product_id,
            channel_id=channel.channel_id,
            timestamp=date,
            revenue=150.0,
            quantity=1,
            channel_type=ChannelType.D2C
        ))
    
    # Previous week
    prev_week_start = week_start - timedelta(days=7)
    for day_offset in range(7):
        date = prev_week_start + timedelta(days=day_offset)
        orders.append(Order(
            order_id=f"ORD-PREV-WEEK-{date.strftime('%Y%m%d')}",
            customer_id=customer.customer_id,
            product_id=product.product_id,
            channel_id=channel.channel_id,
            timestamp=date,
            revenue=120.0,  # Lower than current week
            quantity=1,
            channel_type=ChannelType.D2C
        ))
    
    storage.insert_orders(orders)
    print(f"✓ Created {len(orders)} sample orders")


def main():
    """Demonstrate time-based aggregations and comparisons."""
    
    print("=" * 60)
    print("SalesPulse Time-Based Aggregations Example")
    print("=" * 60)
    
    # Initialize storage
    print("\n1. Setting up database...")
    print("-" * 60)
    storage = DuckDBBackend(in_memory=True)
    storage.initialize()
    create_sample_data(storage)
    
    # Initialize aggregator
    aggregator = TimeAggregator(storage)
    
    # Example 1: Daily aggregation
    print("\n2. Daily Revenue Aggregation")
    print("-" * 60)
    daily_results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 31),
        grain=TimeGrain.DAILY
    )
    
    print(f"\nFound {len(daily_results)} daily periods:")
    for result in daily_results[:5]:  # Show first 5
        print(f"  {result.period_label}: ${result.metric_value:,.2f}")
    if len(daily_results) > 5:
        print(f"  ... and {len(daily_results) - 5} more periods")
    
    # Example 2: Weekly aggregation
    print("\n3. Weekly Revenue Aggregation")
    print("-" * 60)
    weekly_results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 31),
        grain=TimeGrain.WEEKLY
    )
    
    print(f"\nFound {len(weekly_results)} weekly periods:")
    for result in weekly_results:
        print(f"  {result.period_label}: ${result.metric_value:,.2f}")
    
    # Example 3: Monthly aggregation
    print("\n4. Monthly Revenue Aggregation")
    print("-" * 60)
    monthly_results = aggregator.aggregate_metric(
        metric=TOTAL_REVENUE,
        start_date=datetime(2023, 12, 1),
        end_date=datetime(2024, 1, 31),
        grain=TimeGrain.MONTHLY
    )
    
    print(f"\nFound {len(monthly_results)} monthly periods:")
    for result in monthly_results:
        print(f"  {result.period_label}: ${result.metric_value:,.2f}")
    
    # Example 4: Week-over-Week Comparison
    print("\n5. Week-over-Week (WoW) Comparison")
    print("-" * 60)
    reference_date = datetime(2024, 1, 20, 12, 0, 0)  # A date in the current week
    wow_comparisons = aggregator.week_over_week(
        metric=TOTAL_REVENUE,
        reference_date=reference_date
    )
    
    for comparison in wow_comparisons:
        print(f"\n  Current Week ({comparison.current_period.period_label}):")
        print(f"    Revenue: ${comparison.current_period.metric_value:,.2f}")
        
        if comparison.previous_period:
            print(f"  Previous Week ({comparison.previous_period.period_label}):")
            print(f"    Revenue: ${comparison.previous_period.metric_value:,.2f}")
            print(f"  Change:")
            print(f"    Absolute: ${comparison.absolute_change:,.2f}")
            print(f"    Percentage: {comparison.percentage_change:+.2f}%")
        else:
            print(f"  No previous period data available")
    
    # Example 5: Month-over-Month Comparison
    print("\n6. Month-over-Month (MoM) Comparison")
    print("-" * 60)
    reference_date = datetime(2024, 1, 15, 12, 0, 0)  # A date in January 2024
    mom_comparisons = aggregator.month_over_month(
        metric=TOTAL_REVENUE,
        reference_date=reference_date
    )
    
    for comparison in mom_comparisons:
        print(f"\n  Current Month ({comparison.current_period.period_label}):")
        print(f"    Revenue: ${comparison.current_period.metric_value:,.2f}")
        
        if comparison.previous_period:
            print(f"  Previous Month ({comparison.previous_period.period_label}):")
            print(f"    Revenue: ${comparison.previous_period.metric_value:,.2f}")
            print(f"  Change:")
            print(f"    Absolute: ${comparison.absolute_change:,.2f}")
            print(f"    Percentage: {comparison.percentage_change:+.2f}%")
        else:
            print(f"  No previous period data available")
    
    # Example 6: Aggregation with dimensions
    print("\n7. Aggregation with Dimensions")
    print("-" * 60)
    revenue_by_channel = Metric(
        name="revenue_by_channel",
        expression="SUM(revenue)",
        dimensions=["channel_id", "channel_type"],
        grain=TimeGrain.MONTHLY,
        description="Monthly revenue by channel"
    )
    
    dimensioned_results = aggregator.aggregate_metric(
        metric=revenue_by_channel,
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 31),
        dimensions=["channel_id"]
    )
    
    print(f"\nFound {len(dimensioned_results)} results with dimensions:")
    for result in dimensioned_results[:3]:
        dims_str = ", ".join(f"{k}={v}" for k, v in result.dimensions.items())
        print(f"  {result.period_label} ({dims_str}): ${result.metric_value:,.2f}")
    
    # Example 7: Quarter-over-Quarter (using compare_periods)
    print("\n8. Quarter-over-Quarter Comparison")
    print("-" * 60)
    reference_date = datetime(2024, 2, 15, 12, 0, 0)  # Q1 2024
    qoq_comparisons = aggregator.quarter_over_quarter(
        metric=TOTAL_REVENUE,
        reference_date=reference_date
    )
    
    for comparison in qoq_comparisons:
        print(f"\n  Current Quarter ({comparison.current_period.period_label}):")
        print(f"    Revenue: ${comparison.current_period.metric_value:,.2f}")
        
        if comparison.previous_period:
            print(f"  Previous Quarter ({comparison.previous_period.period_label}):")
            print(f"    Revenue: ${comparison.previous_period.metric_value:,.2f}")
            if comparison.absolute_change is not None:
                print(f"  Change:")
                print(f"    Absolute: ${comparison.absolute_change:,.2f}")
                if comparison.percentage_change is not None and comparison.percentage_change != float('inf'):
                    print(f"    Percentage: {comparison.percentage_change:+.2f}%")
    
    # Example 8: Different metrics
    print("\n9. Average Order Value - Month-over-Month")
    print("-" * 60)
    aov_comparisons = aggregator.month_over_month(
        metric=AVERAGE_ORDER_VALUE,
        reference_date=datetime(2024, 1, 15, 12, 0, 0)
    )
    
    for comparison in aov_comparisons:
        print(f"\n  Current Month: ${comparison.current_period.metric_value:,.2f}")
        if comparison.previous_period:
            print(f"  Previous Month: ${comparison.previous_period.metric_value:,.2f}")
            if comparison.absolute_change is not None:
                print(f"  Change: ${comparison.absolute_change:,.2f} ({comparison.percentage_change:+.2f}%)")
    
    print("\n" + "=" * 60)
    print("Aggregations Example Complete!")
    print("=" * 60)
    print("\nKey Features Demonstrated:")
    print("  ✓ Time-based aggregations (daily, weekly, monthly, quarterly)")
    print("  ✓ Period-over-period comparisons (WoW, MoM, QoQ)")
    print("  ✓ Absolute and percentage change calculations")
    print("  ✓ Dimension-based aggregations")
    print("  ✓ Support for different metrics")
    
    storage.close()


if __name__ == "__main__":
    main()

