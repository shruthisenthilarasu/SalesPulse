"""
Configuration loader for analytics metrics.

Loads metric definitions from YAML configuration files and converts them
to Metric objects for use in the analytics system.
"""

from pathlib import Path
from typing import Dict, Optional

from salespulse.analytics.metrics import Metric, TimeGrain
from salespulse.config import get_config, MetricConfig, ConfigError


def load_metrics_from_config(config_path: Optional[Path] = None) -> Dict[str, Metric]:
    """
    Load metrics from configuration file.
    
    Args:
        config_path: Optional path to configuration file
        
    Returns:
        Dictionary mapping metric names to Metric objects
        
    Raises:
        ConfigError: If configuration is invalid
    """
    config = get_config(config_path)
    
    metrics = {}
    
    # Convert MetricConfig to Metric objects
    for metric_name, metric_config in config.metrics.items():
        try:
            # Convert grain string to TimeGrain enum
            grain_str = metric_config.grain.lower()
            if grain_str == "none":
                grain = TimeGrain.NONE
            else:
                try:
                    grain = TimeGrain[grain_str.upper()]
                except KeyError:
                    raise ConfigError(f"Invalid time grain '{grain_str}' for metric '{metric_name}'")
            
            # Create Metric object
            metric = Metric(
                name=metric_config.name,
                expression=metric_config.expression,
                dimensions=metric_config.dimensions,
                grain=grain,
                description=metric_config.description,
                table=metric_config.table,
                filters=metric_config.filters
            )
            
            metrics[metric_name] = metric
        
        except Exception as e:
            raise ConfigError(f"Error creating metric '{metric_name}': {str(e)}") from e
    
    return metrics


def get_metric_from_config(metric_name: str, config_path: Optional[Path] = None) -> Optional[Metric]:
    """
    Get a single metric from configuration.
    
    Args:
        metric_name: Name of the metric
        config_path: Optional path to configuration file
        
    Returns:
        Metric object if found, None otherwise
    """
    metrics = load_metrics_from_config(config_path)
    return metrics.get(metric_name)


__all__ = [
    "load_metrics_from_config",
    "get_metric_from_config",
]

