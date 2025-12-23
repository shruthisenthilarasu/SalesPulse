"""
Time-based aggregations and period-over-period comparisons for SalesPulse analytics.

Provides functionality to compute metrics across time windows (daily, weekly, monthly, quarterly)
and compare metrics between periods (week-over-week, month-over-month, etc.).
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Literal, Tuple
from datetime import datetime, timedelta
from enum import Enum

from salespulse.analytics.metrics import Metric, TimeGrain
from salespulse.storage.base import StorageBackend


class ComparisonType(str, Enum):
    """Types of period-over-period comparisons."""
    WEEK_OVER_WEEK = "wow"  # Week over Week
    MONTH_OVER_MONTH = "mom"  # Month over Month
    QUARTER_OVER_QUARTER = "qoq"  # Quarter over Quarter
    YEAR_OVER_YEAR = "yoy"  # Year over Year
    DAY_OVER_DAY = "dod"  # Day over Day
    PERIOD_OVER_PERIOD = "pop"  # Generic period over previous period


@dataclass
class AggregatedMetric:
    """
    Result of a time-based metric aggregation.
    
    Attributes:
        period_start: Start of the aggregation period
        period_end: End of the aggregation period
        period_label: Human-readable label for the period
        metric_name: Name of the metric
        metric_value: Computed metric value
        dimensions: Dimension values for this aggregation
    """
    period_start: datetime
    period_end: datetime
    period_label: str
    metric_name: str
    metric_value: float
    dimensions: Dict[str, Any]


@dataclass
class PeriodComparison:
    """
    Result of a period-over-period comparison.
    
    Attributes:
        current_period: AggregatedMetric for the current period
        previous_period: AggregatedMetric for the previous period (may be None)
        absolute_change: Absolute change (current - previous)
        percentage_change: Percentage change ((current - previous) / previous * 100)
        comparison_type: Type of comparison performed
    """
    current_period: AggregatedMetric
    previous_period: Optional[AggregatedMetric]
    absolute_change: Optional[float]
    percentage_change: Optional[float]
    comparison_type: ComparisonType
    
    def __str__(self) -> str:
        """String representation of the comparison."""
        current_label = self.current_period.period_label
        current_value = self.current_period.metric_value
        
        if self.previous_period:
            prev_label = self.previous_period.period_label
            prev_value = self.previous_period.metric_value
            
            change_str = ""
            if self.absolute_change is not None:
                change_str += f"Absolute: {self.absolute_change:,.2f}"
            if self.percentage_change is not None and self.percentage_change != float('inf'):
                if change_str:
                    change_str += ", "
                change_str += f"Percentage: {self.percentage_change:+.2f}%"
            
            return (
                f"{self.comparison_type.value.upper()}: "
                f"Current ({current_label})={current_value:,.2f}, "
                f"Previous ({prev_label})={prev_value:,.2f}, "
                f"Change: {change_str}"
            )
        else:
            return (
                f"{self.comparison_type.value.upper()}: "
                f"Current ({current_label})={current_value:,.2f}, "
                f"No previous period data"
            )


class TimeAggregator:
    """
    Aggregates metrics across time windows and computes period-over-period comparisons.
    
    This class provides methods to:
    - Aggregate metrics by time periods (daily, weekly, monthly, quarterly)
    - Compute period-over-period comparisons (WoW, MoM, QoQ, YoY)
    - Calculate absolute and percentage changes
    """
    
    def __init__(self, storage: StorageBackend):
        """
        Initialize the time aggregator.
        
        Args:
            storage: Storage backend instance for executing queries
        """
        self.storage = storage
    
    def aggregate_metric(
        self,
        metric: Metric,
        start_date: datetime,
        end_date: datetime,
        dimensions: Optional[List[str]] = None,
        grain: Optional[TimeGrain] = None,
        additional_filters: Optional[Dict[str, Any]] = None
    ) -> List[AggregatedMetric]:
        """
        Aggregate a metric over time periods.
        
        Args:
            metric: Metric to aggregate
            start_date: Start date for aggregation
            end_date: End date for aggregation
            dimensions: Dimensions to group by (subset of metric.dimensions)
            grain: Time grain for aggregation (overrides metric.grain if provided)
            additional_filters: Additional WHERE clause filters
            
        Returns:
            List of AggregatedMetric objects, one per time period
        """
        # Use provided grain or metric's default grain
        aggregation_grain = grain or metric.grain
        
        if aggregation_grain == TimeGrain.NONE:
            raise ValueError("Cannot aggregate metric with TimeGrain.NONE - specify a time grain")
        
        # If grain override is needed, create a temporary metric with the desired grain
        # This ensures proper SQL generation
        metric_to_use = metric
        if grain and grain != metric.grain:
            metric_to_use = Metric(
                name=metric.name,
                expression=metric.expression,
                dimensions=metric.dimensions,
                grain=grain,
                description=metric.description,
                table=metric.table,
                filters=metric.filters
            )
        
        # Generate SQL query
        sql = metric_to_use.to_sql(
            dimensions=dimensions or [],
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
            additional_filters=additional_filters
        )
        
        # Execute query
        results = self.storage.execute_query(sql)
        
        # Convert to AggregatedMetric objects
        aggregated = []
        for row in results:
            # Parse date from result
            # DuckDB may return dates as date objects, datetime objects, or strings
            from datetime import date
            date_value = row.get('date')
            
            if isinstance(date_value, datetime):
                period_start = date_value
            elif isinstance(date_value, date):
                # Convert date to datetime at start of day
                period_start = datetime.combine(date_value, datetime.min.time())
            elif isinstance(date_value, str):
                try:
                    # Try ISO format first (handles timezone-aware strings)
                    period_start = datetime.fromisoformat(date_value.replace('Z', '+00:00'))
                except ValueError:
                    # Try parsing common date formats
                    for fmt in ['%Y-%m-%d', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S']:
                        try:
                            period_start = datetime.strptime(date_value, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        raise ValueError(f"Unable to parse date string: {date_value}")
            else:
                raise ValueError(f"Unexpected date type: {type(date_value)}, value: {date_value}")
            
            # Calculate period end based on grain
            period_end = self._get_period_end(period_start, aggregation_grain)
            period_label = self._format_period_label(period_start, aggregation_grain)
            
            # Extract dimension values
            dim_values = {}
            if dimensions:
                for dim in dimensions:
                    if dim in row:
                        dim_values[dim] = row[dim]
            
            # Get metric value
            metric_value = float(row.get(metric.name, 0.0))
            
            aggregated.append(AggregatedMetric(
                period_start=period_start,
                period_end=period_end,
                period_label=period_label,
                metric_name=metric.name,
                metric_value=metric_value,
                dimensions=dim_values
            ))
        
        return aggregated
    
    def compare_periods(
        self,
        metric: Metric,
        comparison_type: ComparisonType,
        reference_date: datetime,
        dimensions: Optional[List[str]] = None,
        additional_filters: Optional[Dict[str, Any]] = None
    ) -> List[PeriodComparison]:
        """
        Compute period-over-period comparison for a metric.
        
        Args:
            metric: Metric to compare
            comparison_type: Type of comparison (WoW, MoM, QoQ, YoY, etc.)
            reference_date: Reference date for the current period
            dimensions: Dimensions to group by
            additional_filters: Additional WHERE clause filters
            
        Returns:
            List of PeriodComparison objects
        """
        # Determine time grain and date ranges based on comparison type
        grain, current_start, current_end, previous_start, previous_end = self._get_comparison_periods(
            reference_date, comparison_type
        )
        
        # Aggregate current period
        current_results = self.aggregate_metric(
            metric=metric,
            start_date=current_start,
            end_date=current_end,
            dimensions=dimensions,
            grain=grain,
            additional_filters=additional_filters
        )
        
        # Aggregate previous period
        previous_results = self.aggregate_metric(
            metric=metric,
            start_date=previous_start,
            end_date=previous_end,
            dimensions=dimensions,
            grain=grain,
            additional_filters=additional_filters
        )
        
        # Create a lookup for previous period results
        # Key: tuple of dimension values
        previous_lookup = {}
        for prev in previous_results:
            key = tuple(sorted(prev.dimensions.items()))
            previous_lookup[key] = prev
        
        # Build comparisons
        comparisons = []
        for current in current_results:
            key = tuple(sorted(current.dimensions.items()))
            previous = previous_lookup.get(key)
            
            # Calculate changes
            absolute_change = None
            percentage_change = None
            
            if previous and previous.metric_value != 0:
                absolute_change = current.metric_value - previous.metric_value
                percentage_change = (absolute_change / previous.metric_value) * 100.0
            elif previous:
                absolute_change = current.metric_value - previous.metric_value
                percentage_change = float('inf') if current.metric_value > 0 else 0.0
            
            comparisons.append(PeriodComparison(
                current_period=current,
                previous_period=previous,
                absolute_change=absolute_change,
                percentage_change=percentage_change,
                comparison_type=comparison_type
            ))
        
        return comparisons
    
    def week_over_week(
        self,
        metric: Metric,
        reference_date: datetime,
        dimensions: Optional[List[str]] = None,
        additional_filters: Optional[Dict[str, Any]] = None
    ) -> List[PeriodComparison]:
        """Compute week-over-week comparison."""
        return self.compare_periods(
            metric=metric,
            comparison_type=ComparisonType.WEEK_OVER_WEEK,
            reference_date=reference_date,
            dimensions=dimensions,
            additional_filters=additional_filters
        )
    
    def month_over_month(
        self,
        metric: Metric,
        reference_date: datetime,
        dimensions: Optional[List[str]] = None,
        additional_filters: Optional[Dict[str, Any]] = None
    ) -> List[PeriodComparison]:
        """Compute month-over-month comparison."""
        return self.compare_periods(
            metric=metric,
            comparison_type=ComparisonType.MONTH_OVER_MONTH,
            reference_date=reference_date,
            dimensions=dimensions,
            additional_filters=additional_filters
        )
    
    def quarter_over_quarter(
        self,
        metric: Metric,
        reference_date: datetime,
        dimensions: Optional[List[str]] = None,
        additional_filters: Optional[Dict[str, Any]] = None
    ) -> List[PeriodComparison]:
        """Compute quarter-over-quarter comparison."""
        return self.compare_periods(
            metric=metric,
            comparison_type=ComparisonType.QUARTER_OVER_QUARTER,
            reference_date=reference_date,
            dimensions=dimensions,
            additional_filters=additional_filters
        )
    
    def year_over_year(
        self,
        metric: Metric,
        reference_date: datetime,
        dimensions: Optional[List[str]] = None,
        additional_filters: Optional[Dict[str, Any]] = None
    ) -> List[PeriodComparison]:
        """Compute year-over-year comparison."""
        return self.compare_periods(
            metric=metric,
            comparison_type=ComparisonType.YEAR_OVER_YEAR,
            reference_date=reference_date,
            dimensions=dimensions,
            additional_filters=additional_filters
        )
    
    def _get_comparison_periods(
        self,
        reference_date: datetime,
        comparison_type: ComparisonType
    ) -> Tuple[TimeGrain, datetime, datetime, datetime, datetime]:
        """
        Calculate date ranges for current and previous periods.
        
        Returns:
            Tuple of (grain, current_start, current_end, previous_start, previous_end)
        """
        if comparison_type == ComparisonType.WEEK_OVER_WEEK:
            # Current week (Monday to Sunday)
            days_since_monday = reference_date.weekday()
            week_start = reference_date - timedelta(days=days_since_monday)
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
            week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
            
            # Previous week
            prev_week_start = week_start - timedelta(days=7)
            prev_week_end = prev_week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
            
            return TimeGrain.WEEKLY, week_start, week_end, prev_week_start, prev_week_end
        
        elif comparison_type == ComparisonType.MONTH_OVER_MONTH:
            # Current month
            month_start = reference_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Next month's first day minus 1 second
            if month_start.month == 12:
                next_month = month_start.replace(year=month_start.year + 1, month=1)
            else:
                next_month = month_start.replace(month=month_start.month + 1)
            month_end = next_month - timedelta(seconds=1)
            
            # Previous month
            if month_start.month == 1:
                prev_month_start = month_start.replace(year=month_start.year - 1, month=12)
            else:
                prev_month_start = month_start.replace(month=month_start.month - 1)
            prev_month_end = month_start - timedelta(seconds=1)
            
            return TimeGrain.MONTHLY, month_start, month_end, prev_month_start, prev_month_end
        
        elif comparison_type == ComparisonType.QUARTER_OVER_QUARTER:
            # Current quarter
            quarter = (reference_date.month - 1) // 3 + 1
            quarter_start_month = (quarter - 1) * 3 + 1
            quarter_start = reference_date.replace(month=quarter_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
            
            if quarter == 4:
                quarter_end = reference_date.replace(year=reference_date.year + 1, month=1, day=1) - timedelta(seconds=1)
            else:
                quarter_end = reference_date.replace(month=quarter_start_month + 3, day=1) - timedelta(seconds=1)
            
            # Previous quarter
            if quarter == 1:
                prev_quarter_start = reference_date.replace(year=reference_date.year - 1, month=10, day=1, hour=0, minute=0, second=0, microsecond=0)
                prev_quarter_end = quarter_start - timedelta(seconds=1)
            else:
                prev_quarter_start_month = (quarter - 2) * 3 + 1
                prev_quarter_start = reference_date.replace(month=prev_quarter_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
                prev_quarter_end = quarter_start - timedelta(seconds=1)
            
            return TimeGrain.QUARTERLY, quarter_start, quarter_end, prev_quarter_start, prev_quarter_end
        
        elif comparison_type == ComparisonType.YEAR_OVER_YEAR:
            # Current year
            year_start = reference_date.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            year_end = reference_date.replace(year=reference_date.year + 1, month=1, day=1) - timedelta(seconds=1)
            
            # Previous year
            prev_year_start = reference_date.replace(year=reference_date.year - 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            prev_year_end = year_start - timedelta(seconds=1)
            
            return TimeGrain.YEARLY, year_start, year_end, prev_year_start, prev_year_end
        
        elif comparison_type == ComparisonType.DAY_OVER_DAY:
            # Current day
            day_start = reference_date.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1) - timedelta(seconds=1)
            
            # Previous day
            prev_day_start = day_start - timedelta(days=1)
            prev_day_end = day_start - timedelta(seconds=1)
            
            return TimeGrain.DAILY, day_start, day_end, prev_day_start, prev_day_end
        
        else:  # PERIOD_OVER_PERIOD - default to daily
            day_start = reference_date.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1) - timedelta(seconds=1)
            prev_day_start = day_start - timedelta(days=1)
            prev_day_end = day_start - timedelta(seconds=1)
            
            return TimeGrain.DAILY, day_start, day_end, prev_day_start, prev_day_end
    
    def _get_time_expression(self, grain: TimeGrain) -> str:
        """Get SQL expression for time grain."""
        grain_map = {
            TimeGrain.HOURLY: "DATE_TRUNC('hour', timestamp)",
            TimeGrain.DAILY: "DATE(timestamp)",
            TimeGrain.WEEKLY: "DATE_TRUNC('week', timestamp)",
            TimeGrain.MONTHLY: "DATE_TRUNC('month', timestamp)",
            TimeGrain.QUARTERLY: "DATE_TRUNC('quarter', timestamp)",
            TimeGrain.YEARLY: "DATE_TRUNC('year', timestamp)",
        }
        return grain_map.get(grain, "DATE(timestamp)")
    
    def _get_period_end(self, period_start: datetime, grain: TimeGrain) -> datetime:
        """Calculate the end of a time period."""
        if grain == TimeGrain.DAILY:
            return period_start + timedelta(days=1) - timedelta(seconds=1)
        elif grain == TimeGrain.WEEKLY:
            return period_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
        elif grain == TimeGrain.MONTHLY:
            if period_start.month == 12:
                next_month = period_start.replace(year=period_start.year + 1, month=1)
            else:
                next_month = period_start.replace(month=period_start.month + 1)
            return next_month - timedelta(seconds=1)
        elif grain == TimeGrain.QUARTERLY:
            quarter = (period_start.month - 1) // 3 + 1
            if quarter == 4:
                next_quarter = period_start.replace(year=period_start.year + 1, month=1, day=1)
            else:
                next_quarter = period_start.replace(month=(quarter * 3 + 1), day=1)
            return next_quarter - timedelta(seconds=1)
        elif grain == TimeGrain.YEARLY:
            return period_start.replace(year=period_start.year + 1) - timedelta(seconds=1)
        else:
            return period_start + timedelta(days=1) - timedelta(seconds=1)
    
    def _format_period_label(self, period_start: datetime, grain: TimeGrain) -> str:
        """Format a human-readable label for a time period."""
        if grain == TimeGrain.DAILY:
            return period_start.strftime("%Y-%m-%d")
        elif grain == TimeGrain.WEEKLY:
            week_end = period_start + timedelta(days=6)
            return f"{period_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}"
        elif grain == TimeGrain.MONTHLY:
            return period_start.strftime("%Y-%m")
        elif grain == TimeGrain.QUARTERLY:
            quarter = (period_start.month - 1) // 3 + 1
            return f"{period_start.year} Q{quarter}"
        elif grain == TimeGrain.YEARLY:
            return str(period_start.year)
        else:
            return period_start.strftime("%Y-%m-%d")


__all__ = [
    "ComparisonType",
    "AggregatedMetric",
    "PeriodComparison",
    "TimeAggregator",
]

