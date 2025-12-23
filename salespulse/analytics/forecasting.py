"""
Forecasting module for SalesPulse analytics.

Provides simple, interpretable forecasting methods for revenue trends.
Uses statistical methods (moving averages, linear regression) rather than
complex ML models, prioritizing interpretability and simplicity.

Key Assumptions:
- Short-term forecasts (typically 1-4 weeks ahead)
- Assumes historical patterns continue with some noise
- Linear trends and seasonal patterns can be captured by moving averages
- Confidence intervals reflect forecast uncertainty based on historical volatility
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from datetime import datetime, timedelta
import math

from salespulse.analytics.aggregations import AggregatedMetric, TimeAggregator
from salespulse.analytics.metrics import Metric, TimeGrain


@dataclass
class ForecastPoint:
    """
    A single forecasted point with confidence bounds.
    
    Attributes:
        date: Date of the forecast
        forecast_value: Predicted value
        lower_bound: Lower confidence bound (e.g., 80% confidence interval)
        upper_bound: Upper confidence bound (e.g., 80% confidence interval)
        confidence_level: Confidence level (default: 0.8 for 80% CI)
    """
    date: datetime
    forecast_value: float
    lower_bound: float
    upper_bound: float
    confidence_level: float = 0.8


@dataclass
class ForecastResult:
    """
    Result of a forecasting operation.
    
    Attributes:
        historical_data: Original historical data points
        forecast_points: List of forecasted points
        method: Forecasting method used
        parameters: Parameters used for the forecast
        rmse: Root Mean Squared Error on historical data (if available)
    """
    historical_data: List[AggregatedMetric]
    forecast_points: List[ForecastPoint]
    method: str
    parameters: dict
    rmse: Optional[float] = None
    
    def __repr__(self) -> str:
        return f"ForecastResult(method={self.method}, points={len(self.forecast_points)})"


class RevenueForecaster:
    """
    Simple forecasting engine for revenue trends.
    
    Provides multiple forecasting methods suitable for short-term projections:
    - Simple Moving Average (SMA): Good for stable trends
    - Exponential Moving Average (EMA): Better for recent data weighting
    - Linear Regression: Captures linear trends with confidence intervals
    
    Design Principles:
    - Keep it simple: Avoid overfitting with complex models
    - Show uncertainty: Always provide confidence intervals
    - Be transparent: Document assumptions and limitations
    - Focus on short-term: These methods work best for 1-4 week forecasts
    """
    
    def __init__(self, aggregator: TimeAggregator):
        """
        Initialize the forecaster.
        
        Args:
            aggregator: TimeAggregator instance for accessing historical data
        """
        self.aggregator = aggregator
    
    def forecast_simple_moving_average(
        self,
        metric: Metric,
        periods_ahead: int,
        window_size: int = 7,
        confidence_level: float = 0.8,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        dimensions: Optional[List[str]] = None
    ) -> ForecastResult:
        """
        Forecast using Simple Moving Average (SMA).
        
        Method:
            Forecast = Average of last N periods
            Confidence bounds = Forecast ± (Z-score * historical_std_dev)
        
        Assumptions:
        - Future values will be similar to recent average
        - Historical volatility (std dev) continues
        - No structural breaks or regime changes
        - Suitable for stable, non-trending time series
        
        Good for: Short-term forecasts when data is relatively stable
        
        Args:
            metric: Metric to forecast
            periods_ahead: Number of periods to forecast ahead
            window_size: Number of periods to average (default: 7 for weekly pattern)
            confidence_level: Confidence level for bounds (default: 0.8 = 80%)
            start_date: Start date for historical data
            end_date: End date for historical data (forecast starts after this)
            dimensions: Optional dimensions to group by
            
        Returns:
            ForecastResult with forecast points and confidence bounds
        """
        # Get historical data
        if end_date is None:
            end_date = datetime.now()
        if start_date is None:
            # Default to ~2 months of data (8 weeks)
            start_date = end_date - timedelta(days=60)
        
        historical = self.aggregator.aggregate_metric(
            metric=metric,
            start_date=start_date,
            end_date=end_date,
            dimensions=dimensions
        )
        
        if len(historical) < window_size:
            raise ValueError(
                f"Insufficient historical data: need at least {window_size} periods, "
                f"got {len(historical)}"
            )
        
        # Extract values and dates
        values = [h.metric_value for h in historical]
        dates = [h.period_start for h in historical]
        
        # Calculate moving average and standard deviation
        recent_values = values[-window_size:]
        sma_value = sum(recent_values) / len(recent_values)
        
        # Calculate historical volatility (standard deviation of recent values)
        variance = sum((x - sma_value) ** 2 for x in recent_values) / len(recent_values)
        std_dev = math.sqrt(variance)
        
        # Z-score for confidence interval (assuming normal distribution)
        # For 80% CI: Z ≈ 1.28, for 95% CI: Z ≈ 1.96
        z_score = self._get_z_score(confidence_level)
        margin = z_score * std_dev
        
        # Generate forecast points
        forecast_points = []
        last_date = dates[-1]
        
        # Determine period length from historical data
        if len(dates) > 1:
            period_length = dates[-1] - dates[-2]
        else:
            # Default to daily if we can't determine
            period_length = timedelta(days=1)
        
        for i in range(1, periods_ahead + 1):
            forecast_date = last_date + (period_length * i)
            forecast_points.append(ForecastPoint(
                date=forecast_date,
                forecast_value=sma_value,
                lower_bound=max(0, sma_value - margin),  # Revenue can't be negative
                upper_bound=sma_value + margin,
                confidence_level=confidence_level
            ))
        
        # Calculate RMSE on historical data (out-of-sample would be better, but we don't have it)
        # Simple approximation: compare SMA predictions to actuals
        rmse = self._calculate_simple_rmse(values, window_size)
        
        return ForecastResult(
            historical_data=historical,
            forecast_points=forecast_points,
            method="Simple Moving Average",
            parameters={
                "window_size": window_size,
                "confidence_level": confidence_level
            },
            rmse=rmse
        )
    
    def forecast_exponential_moving_average(
        self,
        metric: Metric,
        periods_ahead: int,
        alpha: float = 0.3,
        confidence_level: float = 0.8,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        dimensions: Optional[List[str]] = None
    ) -> ForecastResult:
        """
        Forecast using Exponential Moving Average (EMA).
        
        Method:
            EMA = alpha * current_value + (1 - alpha) * previous_EMA
            Forecast = last EMA value
            Confidence bounds = Forecast ± (Z-score * historical_std_dev)
        
        Assumptions:
        - Recent observations are more relevant than older ones
        - Smoothing factor (alpha) controls weight on recent vs historical data
        - Lower alpha (0.1-0.3) = smoother, more stable forecast
        - Higher alpha (0.5-0.7) = more responsive to recent changes
        
        Good for: Data with trends where recent data is more predictive
        
        Args:
            metric: Metric to forecast
            periods_ahead: Number of periods to forecast ahead
            alpha: Smoothing factor (0 < alpha < 1), default 0.3
            confidence_level: Confidence level for bounds (default: 0.8)
            start_date: Start date for historical data
            end_date: End date for historical data
            dimensions: Optional dimensions to group by
            
        Returns:
            ForecastResult with forecast points and confidence bounds
        """
        if not 0 < alpha < 1:
            raise ValueError("Alpha must be between 0 and 1")
        
        # Get historical data
        if end_date is None:
            end_date = datetime.now()
        if start_date is None:
            start_date = end_date - timedelta(days=60)
        
        historical = self.aggregator.aggregate_metric(
            metric=metric,
            start_date=start_date,
            end_date=end_date,
            dimensions=dimensions
        )
        
        if len(historical) < 2:
            raise ValueError("Need at least 2 historical periods for EMA")
        
        # Extract values and dates
        values = [h.metric_value for h in historical]
        dates = [h.period_start for h in historical]
        
        # Calculate EMA
        ema_values = []
        ema = values[0]  # Initialize with first value
        
        for value in values:
            ema = alpha * value + (1 - alpha) * ema
            ema_values.append(ema)
        
        forecast_value = ema_values[-1]
        
        # Calculate volatility (standard deviation of differences)
        # Use differences between actual and EMA to estimate forecast error
        errors = [abs(v - e) for v, e in zip(values, ema_values)]
        std_dev = math.sqrt(sum(e ** 2 for e in errors) / len(errors)) if errors else 0
        
        # Z-score for confidence interval
        z_score = self._get_z_score(confidence_level)
        margin = z_score * std_dev
        
        # Generate forecast points
        forecast_points = []
        last_date = dates[-1]
        
        if len(dates) > 1:
            period_length = dates[-1] - dates[-2]
        else:
            period_length = timedelta(days=1)
        
        for i in range(1, periods_ahead + 1):
            forecast_date = last_date + (period_length * i)
            forecast_points.append(ForecastPoint(
                date=forecast_date,
                forecast_value=forecast_value,
                lower_bound=max(0, forecast_value - margin),
                upper_bound=forecast_value + margin,
                confidence_level=confidence_level
            ))
        
        return ForecastResult(
            historical_data=historical,
            forecast_points=forecast_points,
            method="Exponential Moving Average",
            parameters={
                "alpha": alpha,
                "confidence_level": confidence_level
            },
            rmse=None  # EMA RMSE calculation would require more sophisticated approach
        )
    
    def forecast_linear_regression(
        self,
        metric: Metric,
        periods_ahead: int,
        confidence_level: float = 0.8,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        dimensions: Optional[List[str]] = None
    ) -> ForecastResult:
        """
        Forecast using Linear Regression.
        
        Method:
            Fit: y = a + b*t where t is time index
            Forecast = a + b*(future_time_index)
            Confidence bounds use standard error of regression
        
        Assumptions:
        - Linear trend continues into the future
        - Residuals are normally distributed
        - Homoscedasticity (constant variance)
        - No structural breaks
        
        Good for: Data with clear linear trends (growth or decline)
        
        Limitations:
        - Assumes linearity (may not capture saturation or acceleration)
        - Confidence intervals widen as forecast horizon increases
        - Can be overly optimistic/pessimistic if trend changes
        
        Args:
            metric: Metric to forecast
            periods_ahead: Number of periods to forecast ahead
            confidence_level: Confidence level for bounds (default: 0.8)
            start_date: Start date for historical data
            end_date: End date for historical data
            dimensions: Optional dimensions to group by
            
        Returns:
            ForecastResult with forecast points and confidence bounds
        """
        # Get historical data
        if end_date is None:
            end_date = datetime.now()
        if start_date is None:
            start_date = end_date - timedelta(days=60)
        
        historical = self.aggregator.aggregate_metric(
            metric=metric,
            start_date=start_date,
            end_date=end_date,
            dimensions=dimensions
        )
        
        if len(historical) < 3:
            raise ValueError("Need at least 3 historical periods for linear regression")
        
        # Extract values and dates
        values = [h.metric_value for h in historical]
        dates = [h.period_start for h in historical]
        
        # Simple linear regression: y = a + b*x
        # Where x is time index (0, 1, 2, ...) and y is the value
        n = len(values)
        x = list(range(n))
        y = values
        
        # Calculate regression coefficients using least squares
        # b = Σ(xi - x̄)(yi - ȳ) / Σ(xi - x̄)²
        # a = ȳ - b*x̄
        x_mean = sum(x) / n
        y_mean = sum(y) / n
        
        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            # All x values are the same, use constant forecast
            b = 0
        else:
            b = numerator / denominator
        
        a = y_mean - b * x_mean
        
        # Calculate residuals and standard error
        predicted = [a + b * xi for xi in x]
        residuals = [y[i] - predicted[i] for i in range(n)]
        
        # Standard error of regression
        ss_residual = sum(r ** 2 for r in residuals)
        df = n - 2  # Degrees of freedom
        mse = ss_residual / df if df > 0 else ss_residual
        std_error = math.sqrt(mse)
        
        # Calculate RMSE
        rmse = math.sqrt(sum(r ** 2 for r in residuals) / n)
        
        # T-statistic for confidence interval (approximate with Z for simplicity)
        # For proper confidence intervals, we'd use t-distribution
        z_score = self._get_z_score(confidence_level)
        
        # Generate forecast points
        forecast_points = []
        last_date = dates[-1]
        
        if len(dates) > 1:
            period_length = dates[-1] - dates[-2]
        else:
            period_length = timedelta(days=1)
        
        for i in range(1, periods_ahead + 1):
            forecast_date = last_date + (period_length * i)
            # Future time index
            future_x = n + i - 1
            
            # Forecast value
            forecast_value = a + b * future_x
            
            # Confidence interval: wider for forecasts further ahead
            # Simple approximation: increase uncertainty with forecast horizon
            horizon_factor = 1 + (i * 0.1)  # 10% increase per period
            margin = z_score * std_error * horizon_factor
            
            forecast_points.append(ForecastPoint(
                date=forecast_date,
                forecast_value=max(0, forecast_value),  # Revenue can't be negative
                lower_bound=max(0, forecast_value - margin),
                upper_bound=forecast_value + margin,
                confidence_level=confidence_level
            ))
        
        return ForecastResult(
            historical_data=historical,
            forecast_points=forecast_points,
            method="Linear Regression",
            parameters={
                "slope": b,
                "intercept": a,
                "confidence_level": confidence_level
            },
            rmse=rmse
        )
    
    def _get_z_score(self, confidence_level: float) -> float:
        """
        Get Z-score for given confidence level.
        
        Uses common confidence levels:
        - 0.68 (68%) ≈ 1.0 (1 standard deviation)
        - 0.80 (80%) ≈ 1.28
        - 0.95 (95%) ≈ 1.96 (2 standard deviations)
        - 0.99 (99%) ≈ 2.58 (3 standard deviations)
        
        For values between these, use linear interpolation.
        """
        # Common Z-scores for confidence intervals
        z_table = {
            0.68: 1.0,
            0.80: 1.28,
            0.90: 1.645,
            0.95: 1.96,
            0.99: 2.58
        }
        
        if confidence_level in z_table:
            return z_table[confidence_level]
        
        # Interpolate between known values
        sorted_levels = sorted(z_table.keys())
        
        if confidence_level < sorted_levels[0]:
            return z_table[sorted_levels[0]]
        if confidence_level > sorted_levels[-1]:
            return z_table[sorted_levels[-1]]
        
        # Find bounding levels
        for i in range(len(sorted_levels) - 1):
            if sorted_levels[i] <= confidence_level <= sorted_levels[i + 1]:
                lower_level = sorted_levels[i]
                upper_level = sorted_levels[i + 1]
                lower_z = z_table[lower_level]
                upper_z = z_table[upper_level]
                
                # Linear interpolation
                ratio = (confidence_level - lower_level) / (upper_level - lower_level)
                return lower_z + ratio * (upper_z - lower_z)
        
        return 1.96  # Default to 95% CI
    
    def _calculate_simple_rmse(self, values: List[float], window_size: int) -> float:
        """
        Calculate a simple RMSE estimate for moving average method.
        
        This compares the moving average predictions to actual values
        on the historical data. Not a perfect out-of-sample test, but
        gives a sense of forecast accuracy.
        """
        if len(values) < window_size + 1:
            return 0.0
        
        errors = []
        for i in range(window_size, len(values)):
            # Calculate SMA up to point i-1
            window = values[i - window_size:i]
            sma = sum(window) / len(window)
            # Compare to actual value at i
            errors.append((values[i] - sma) ** 2)
        
        if not errors:
            return 0.0
        
        mse = sum(errors) / len(errors)
        return math.sqrt(mse)


__all__ = [
    "ForecastPoint",
    "ForecastResult",
    "RevenueForecaster",
]

