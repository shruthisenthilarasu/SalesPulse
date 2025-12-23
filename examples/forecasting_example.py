"""
Example usage of SalesPulse forecasting module.

Demonstrates simple forecasting methods for revenue trends:
- Simple Moving Average (SMA)
- Exponential Moving Average (EMA)
- Linear Regression

Shows how to generate short-term forecasts with confidence intervals.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.analytics import (
    RevenueForecaster,
    TimeAggregator,
    TOTAL_REVENUE,
    TimeGrain,
)
from salespulse.storage import DuckDBBackend
from salespulse.models import Order, Customer, Product, Channel, ChannelType


def create_sample_data(storage: DuckDBBackend):
    """Create sample time series data with trends."""
    # Create reference data
    customer = Customer("CUST-001", "Acme Corp", "sales@acme.com", ChannelType.B2B)
    product = Product("PROD-001", "Widget", "WID-001", 99.99)
    channel = Channel("CH-001", "Online Store", ChannelType.D2C)
    
    storage.insert_customer(customer)
    storage.insert_product(product)
    storage.insert_channel(channel)
    
    # Create orders with a clear trend (increasing revenue over time)
    base_date = datetime(2024, 1, 1, 12, 0, 0)
    orders = []
    
    # Generate 60 days of data with a positive trend
    # Start at $100/day, gradually increase to $200/day with some noise
    for day in range(60):
        date = base_date + timedelta(days=day)
        # Linear trend: base + trend*day + noise
        base_revenue = 100.0
        trend = 1.5  # $1.50 increase per day
        noise = (day % 7 - 3) * 10  # Weekly pattern with some variation
        
        revenue = base_revenue + (trend * day) + noise
        
        # Add some daily variation (weekends lower)
        if date.weekday() >= 5:  # Saturday, Sunday
            revenue *= 0.8
        
        orders.append(Order(
            order_id=f"ORD-2024-{day+1:03d}",
            customer_id=customer.customer_id,
            product_id=product.product_id,
            channel_id=channel.channel_id,
            timestamp=date,
            revenue=max(50.0, revenue),  # Ensure minimum
            quantity=1,
            channel_type=ChannelType.D2C
        ))
    
    storage.insert_orders(orders)
    print(f"✓ Created {len(orders)} sample orders with trend")
    return base_date, base_date + timedelta(days=59)


def main():
    """Demonstrate forecasting capabilities."""
    
    print("=" * 60)
    print("SalesPulse Forecasting Example")
    print("=" * 60)
    
    # Initialize storage
    print("\n1. Setting up database...")
    print("-" * 60)
    storage = DuckDBBackend(in_memory=True)
    storage.initialize()
    start_date, end_date = create_sample_data(storage)
    
    # Initialize aggregator and forecaster
    aggregator = TimeAggregator(storage)
    forecaster = RevenueForecaster(aggregator)
    
    # Example 1: Simple Moving Average Forecast
    print("\n2. Simple Moving Average Forecast (7-day window)")
    print("-" * 60)
    sma_forecast = forecaster.forecast_simple_moving_average(
        metric=TOTAL_REVENUE,
        periods_ahead=7,  # Forecast 7 days ahead
        window_size=7,  # Use 7-day moving average
        confidence_level=0.8,  # 80% confidence interval
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"\nMethod: {sma_forecast.method}")
    print(f"Parameters: {sma_forecast.parameters}")
    if sma_forecast.rmse:
        print(f"RMSE (historical): ${sma_forecast.rmse:.2f}")
    
    print(f"\nForecast for next {len(sma_forecast.forecast_points)} days:")
    print(f"{'Date':<12} {'Forecast':<12} {'Lower Bound':<12} {'Upper Bound':<12}")
    print("-" * 50)
    for point in sma_forecast.forecast_points:
        print(f"{point.date.strftime('%Y-%m-%d'):<12} "
              f"${point.forecast_value:<11,.2f} "
              f"${point.lower_bound:<11,.2f} "
              f"${point.upper_bound:<11,.2f}")
    
    # Example 2: Exponential Moving Average Forecast
    print("\n3. Exponential Moving Average Forecast (alpha=0.3)")
    print("-" * 60)
    ema_forecast = forecaster.forecast_exponential_moving_average(
        metric=TOTAL_REVENUE,
        periods_ahead=7,
        alpha=0.3,  # Lower alpha = more smoothing
        confidence_level=0.8,
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"\nMethod: {ema_forecast.method}")
    print(f"Parameters: {ema_forecast.parameters}")
    
    print(f"\nForecast for next {len(ema_forecast.forecast_points)} days:")
    print(f"{'Date':<12} {'Forecast':<12} {'Lower Bound':<12} {'Upper Bound':<12}")
    print("-" * 50)
    for point in ema_forecast.forecast_points[:5]:  # Show first 5
        print(f"{point.date.strftime('%Y-%m-%d'):<12} "
              f"${point.forecast_value:<11,.2f} "
              f"${point.lower_bound:<11,.2f} "
              f"${point.upper_bound:<11,.2f}")
    if len(ema_forecast.forecast_points) > 5:
        print(f"... and {len(ema_forecast.forecast_points) - 5} more periods")
    
    # Example 3: Linear Regression Forecast
    print("\n4. Linear Regression Forecast (captures trend)")
    print("-" * 60)
    lr_forecast = forecaster.forecast_linear_regression(
        metric=TOTAL_REVENUE,
        periods_ahead=7,
        confidence_level=0.8,
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"\nMethod: {lr_forecast.method}")
    print(f"Parameters: slope={lr_forecast.parameters.get('slope', 0):.2f}, "
          f"intercept={lr_forecast.parameters.get('intercept', 0):.2f}")
    if lr_forecast.rmse:
        print(f"RMSE: ${lr_forecast.rmse:.2f}")
    
    print(f"\nForecast for next {len(lr_forecast.forecast_points)} days:")
    print(f"{'Date':<12} {'Forecast':<12} {'Lower Bound':<12} {'Upper Bound':<12}")
    print("-" * 50)
    for point in lr_forecast.forecast_points:
        print(f"{point.date.strftime('%Y-%m-%d'):<12} "
              f"${point.forecast_value:<11,.2f} "
              f"${point.lower_bound:<11,.2f} "
              f"${point.upper_bound:<11,.2f}")
    
    # Example 4: Compare methods
    print("\n5. Comparing Forecast Methods")
    print("-" * 60)
    print(f"\nHistorical data: {len(sma_forecast.historical_data)} periods")
    print(f"Last historical value: ${sma_forecast.historical_data[-1].metric_value:.2f}")
    
    print(f"\n7-day ahead forecasts:")
    print(f"{'Method':<25} {'Forecast':<12} {'Confidence Interval':<20}")
    print("-" * 60)
    
    methods = [
        ("SMA (7-day window)", sma_forecast),
        ("EMA (alpha=0.3)", ema_forecast),
        ("Linear Regression", lr_forecast)
    ]
    
    for method_name, forecast in methods:
        point = forecast.forecast_points[-1]  # Last forecast point
        ci_width = point.upper_bound - point.lower_bound
        print(f"{method_name:<25} "
              f"${point.forecast_value:<11,.2f} "
              f"±${ci_width/2:.2f} ({point.confidence_level*100:.0f}% CI)")
    
    # Example 5: Different confidence levels
    print("\n6. Impact of Confidence Level (Linear Regression)")
    print("-" * 60)
    for conf_level in [0.68, 0.80, 0.95]:
        forecast = forecaster.forecast_linear_regression(
            metric=TOTAL_REVENUE,
            periods_ahead=7,
            confidence_level=conf_level,
            start_date=start_date,
            end_date=end_date
        )
        point = forecast.forecast_points[0]  # First forecast point
        ci_width = point.upper_bound - point.lower_bound
        print(f"{conf_level*100:.0f}% CI: "
              f"${point.forecast_value:.2f} "
              f"[${point.lower_bound:.2f}, ${point.upper_bound:.2f}], "
              f"width=${ci_width:.2f}")
    
    # Example 6: Weekly aggregation forecast
    print("\n7. Weekly Revenue Forecast")
    print("-" * 60)
    weekly_forecast = forecaster.forecast_simple_moving_average(
        metric=TOTAL_REVENUE,
        periods_ahead=4,  # Forecast 4 weeks ahead
        window_size=4,  # Use 4-week moving average
        confidence_level=0.8,
        start_date=start_date,
        end_date=end_date
    )
    
    # Note: This will use daily data but the window_size suggests weekly thinking
    # For true weekly forecasts, you'd aggregate to weekly first
    print(f"\nForecasting {len(weekly_forecast.forecast_points)} periods ahead:")
    for point in weekly_forecast.forecast_points:
        print(f"  {point.date.strftime('%Y-%m-%d')}: "
              f"${point.forecast_value:.2f} "
              f"[${point.lower_bound:.2f}, ${point.upper_bound:.2f}]")
    
    print("\n" + "=" * 60)
    print("Forecasting Example Complete!")
    print("=" * 60)
    print("\nKey Takeaways:")
    print("  ✓ Simple methods (SMA, EMA, Linear Regression) for interpretability")
    print("  ✓ Confidence intervals show forecast uncertainty")
    print("  ✓ Different methods suit different scenarios:")
    print("    - SMA: Stable, non-trending data")
    print("    - EMA: Recent data more relevant")
    print("    - Linear Regression: Clear trends")
    print("  ✓ Short-term forecasts (1-4 weeks) are most reliable")
    print("  ✓ Assumptions and limitations are clearly documented")
    
    storage.close()


if __name__ == "__main__":
    main()

