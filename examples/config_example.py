"""
Example usage of SalesPulse configuration system.

Demonstrates how to load and use YAML-based configuration for metrics
and dashboard settings.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.config import get_config, ConfigLoader
from salespulse.analytics.config_loader import load_metrics_from_config


def main():
    """Demonstrate configuration loading and usage."""
    
    print("=" * 60)
    print("SalesPulse Configuration Example")
    print("=" * 60)
    
    # Example 1: Load default configuration
    print("\n1. Loading Configuration")
    print("-" * 60)
    
    config_path = Path("config/salespulse.yaml")
    if config_path.exists():
        config = get_config(config_path)
        print(f"✓ Loaded configuration from {config_path}")
        print(f"  Metrics defined: {len(config.metrics)}")
        print(f"  Time grains available: {', '.join(config.time_grains)}")
    else:
        config = get_config()  # Use defaults
        print("✓ Using default configuration (no config file found)")
    
    # Example 2: Display metric configurations
    print("\n2. Metric Configurations")
    print("-" * 60)
    
    for metric_name, metric_config in config.metrics.items():
        print(f"\n  Metric: {metric_name}")
        print(f"    Name: {metric_config.name}")
        print(f"    Expression: {metric_config.expression}")
        print(f"    Description: {metric_config.description}")
        print(f"    Grain: {metric_config.grain}")
        print(f"    Dimensions: {', '.join(metric_config.dimensions) or 'none'}")
        print(f"    Table: {metric_config.table}")
    
    # Example 3: Display dashboard configuration
    print("\n3. Dashboard Configuration")
    print("-" * 60)
    
    dashboard = config.dashboard
    print(f"  Title: {dashboard.title}")
    print(f"  Page Icon: {dashboard.page_icon}")
    print(f"  Layout: {dashboard.layout}")
    print(f"  Default DB Path: {dashboard.default_db_path or 'Not set'}")
    print(f"  Default Time Grain: {dashboard.default_time_grain}")
    print(f"  Default Date Range: {dashboard.default_date_range_days} days")
    print(f"  Auto Refresh: {'Enabled' if dashboard.auto_refresh_enabled else 'Disabled'}")
    if dashboard.auto_refresh_enabled:
        print(f"  Refresh Interval: {dashboard.auto_refresh_interval_seconds} seconds")
    print(f"  Max Display Rows: {dashboard.max_display_rows}")
    print(f"  Chart Height: {dashboard.chart_height}px")
    
    # Example 4: Load metrics as Metric objects
    print("\n4. Loading Metrics as Metric Objects")
    print("-" * 60)
    
    try:
        metrics = load_metrics_from_config(config_path)
        print(f"✓ Loaded {len(metrics)} metrics")
        
        for metric_name, metric in metrics.items():
            print(f"\n  {metric_name}:")
            print(f"    Type: {type(metric).__name__}")
            print(f"    Expression: {metric.expression}")
            print(f"    Grain: {metric.grain.value}")
            print(f"    Dimensions: {len(metric.dimensions)}")
            
            # Example: Generate SQL
            try:
                sql = metric.to_sql(dimensions=[], start_date="2024-01-01")
                print(f"    Sample SQL (first 100 chars): {sql[:100]}...")
            except Exception as e:
                print(f"    SQL generation error: {str(e)}")
    
    except Exception as e:
        print(f"❌ Error loading metrics: {str(e)}")
    
    # Example 5: Configuration validation
    print("\n5. Configuration Validation")
    print("-" * 60)
    
    warnings = config.validate()
    if warnings:
        print(f"⚠ Found {len(warnings)} warning(s):")
        for warning in warnings:
            print(f"  - {warning}")
    else:
        print("✓ Configuration is valid")
    
    # Example 6: Search for config files
    print("\n6. Searching for Configuration Files")
    print("-" * 60)
    
    found_config = ConfigLoader.find_config_file()
    if found_config:
        print(f"✓ Found configuration file: {found_config}")
    else:
        print("  No configuration file found in standard locations")
        print("  Using default configuration")
    
    print("\n" + "=" * 60)
    print("Configuration Example Complete!")
    print("=" * 60)
    print("\nKey Features:")
    print("  ✓ Load metrics from YAML configuration")
    print("  ✓ Configure dashboard settings without code changes")
    print("  ✓ Runtime configuration loading")
    print("  ✓ Configuration validation")
    print("  ✓ Default configuration fallback")


if __name__ == "__main__":
    main()

