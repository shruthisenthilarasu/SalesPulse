# SalesPulse Configuration

SalesPulse supports YAML-based configuration for runtime customization without code changes.

## Configuration File Location

SalesPulse searches for configuration files in this order:

1. Path specified via `--config` option (CLI commands)
2. `config/salespulse.yaml` (project root)
3. `salespulse.yaml` (project root)
4. `.salespulse.yaml` (project root)
5. `~/.salespulse/config.yaml` (user home directory)
6. Default configuration (built-in)

## Configuration Structure

```yaml
# Metrics definitions
metrics:
  metric_name:
    name: metric_name
    expression: SUM(revenue)  # SQL expression
    description: Description of the metric
    dimensions:
      - channel_id
      - channel_type
    grain: daily  # Time grain: hourly, daily, weekly, monthly, quarterly, yearly, none
    table: orders  # Base table name
    filters: {}  # Optional default filters

# Dashboard settings
dashboard:
  title: SalesPulse Dashboard
  page_icon: "📊"
  layout: wide
  default_db_path: data/salespulse.duckdb
  default_time_grain: daily
  default_date_range_days: 30
  auto_refresh_enabled: false
  auto_refresh_interval_seconds: 60
  max_display_rows: 20
  chart_height: 400

# Available time grains
time_grains:
  - hourly
  - daily
  - weekly
  - monthly
  - quarterly
  - yearly
```

## Metric Configuration

### Required Fields

- `name`: Unique identifier for the metric
- `expression`: SQL expression to compute the metric (e.g., `SUM(revenue)`, `COUNT(*)`)

### Optional Fields

- `description`: Human-readable description
- `dimensions`: List of dimension columns for slicing the metric
- `grain`: Time grain for aggregation (`hourly`, `daily`, `weekly`, `monthly`, `quarterly`, `yearly`, or `none`)
- `table`: Base table name (default: `orders`)
- `filters`: Dictionary of default WHERE clause filters

### Example Metrics

```yaml
metrics:
  total_revenue:
    name: total_revenue
    expression: SUM(revenue)
    description: Total revenue across all orders
    dimensions:
      - channel_id
      - channel_type
    grain: daily
    table: orders

  avg_order_value:
    name: avg_order_value
    expression: AVG(revenue)
    description: Average value per order
    dimensions:
      - channel_type
    grain: daily
```

## Dashboard Configuration

### Available Settings

- `title`: Dashboard page title
- `page_icon`: Emoji or icon for the page
- `layout`: Layout mode (`wide` or `centered`)
- `default_db_path`: Default database file path
- `default_time_grain`: Default time grain for trend charts
- `default_date_range_days`: Default number of days for date range filter
- `auto_refresh_enabled`: Enable automatic dashboard refresh
- `auto_refresh_interval_seconds`: Refresh interval in seconds
- `max_display_rows`: Maximum rows to display in tables
- `chart_height`: Height of charts in pixels

## Usage Examples

### CLI with Custom Config

```bash
# Use custom configuration file
salespulse metrics list --config config/custom.yaml

# Dashboard will automatically load config if present
salespulse dashboard
```

### Python API

```python
from salespulse.config import get_config
from salespulse.analytics.config_loader import load_metrics_from_config
from pathlib import Path

# Load configuration
config = get_config(Path("config/salespulse.yaml"))

# Access dashboard settings
dashboard_title = config.dashboard.title
default_time_grain = config.dashboard.default_time_grain

# Load metrics as Metric objects
metrics = load_metrics_from_config(Path("config/salespulse.yaml"))
revenue_metric = metrics['total_revenue']
```

## Customizing Metrics

To add a new metric:

1. Edit `config/salespulse.yaml`
2. Add metric definition under `metrics:`
3. Restart application or reload configuration

Example:

```yaml
metrics:
  revenue_per_customer:
    name: revenue_per_customer
    expression: SUM(revenue) / COUNT(DISTINCT customer_id)
    description: Average revenue per customer
    dimensions:
      - channel_type
    grain: daily
    table: orders
```

## Validation

Configuration files are validated on load. Common issues:

- **Invalid time grain**: Must be one of the values in `time_grains` list
- **Missing required fields**: `name` and `expression` are required
- **Invalid YAML syntax**: Check for proper indentation and syntax

Use the config example to validate:

```bash
python examples/config_example.py
```

## Best Practices

1. **Version control**: Keep configuration files in version control
2. **Environment-specific configs**: Use different configs for dev/staging/prod
3. **Document custom metrics**: Add clear descriptions for team understanding
4. **Test changes**: Validate configuration before deploying
5. **Default fallback**: Keep default configuration for development

## Configuration Priority

When metrics are loaded:

1. Metrics from config file (if provided)
2. Built-in default metrics (if config not provided or metric not in config)

This ensures backward compatibility while allowing customization.

