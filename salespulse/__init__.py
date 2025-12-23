"""
SalesPulse - End-to-end sales analytics pipeline for B2B and D2C data.
"""

__version__ = "1.0.0"

from salespulse.config import (
    ConfigError,
    MetricConfig,
    DashboardConfig,
    SalesPulseConfig,
    ConfigLoader,
    get_config,
)

__all__ = [
    "__version__",
    "ConfigError",
    "MetricConfig",
    "DashboardConfig",
    "SalesPulseConfig",
    "ConfigLoader",
    "get_config",
]
