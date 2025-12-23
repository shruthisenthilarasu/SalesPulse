"""
Configuration management for SalesPulse.

Supports YAML-based configuration for metrics, time grains, and dashboard settings.
Configurations are loaded at runtime, allowing behavior changes without code modifications.
"""

from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)

# Try to import yaml, but make it optional with clear error message
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
    logger.warning("PyYAML not installed. YAML config support disabled. Install with: pip install pyyaml")


class ConfigError(Exception):
    """Exception raised for configuration errors."""
    pass


@dataclass
class MetricConfig:
    """Configuration for a metric definition."""
    name: str
    expression: str
    description: Optional[str] = None
    dimensions: List[str] = field(default_factory=list)
    grain: str = "daily"
    table: str = "orders"
    filters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DashboardConfig:
    """Configuration for dashboard settings."""
    title: str = "SalesPulse Dashboard"
    page_icon: str = "📊"
    layout: str = "wide"
    default_db_path: Optional[str] = None
    default_time_grain: str = "daily"
    default_date_range_days: int = 30
    auto_refresh_enabled: bool = False
    auto_refresh_interval_seconds: int = 60
    max_display_rows: int = 20
    chart_height: int = 400


@dataclass
class SalesPulseConfig:
    """Main configuration container."""
    metrics: Dict[str, MetricConfig] = field(default_factory=dict)
    dashboard: DashboardConfig = field(default_factory=DashboardConfig)
    time_grains: List[str] = field(default_factory=lambda: ["hourly", "daily", "weekly", "monthly", "quarterly", "yearly"])
    
    @classmethod
    def from_yaml(cls, config_path: Path) -> 'SalesPulseConfig':
        """
        Load configuration from YAML file.
        
        Args:
            config_path: Path to YAML configuration file
            
        Returns:
            SalesPulseConfig instance
            
        Raises:
            ConfigError: If configuration is invalid or file cannot be read
        """
        if not YAML_AVAILABLE:
            raise ConfigError("PyYAML not installed. Install with: pip install pyyaml")
        
        if not config_path.exists():
            raise ConfigError(f"Configuration file not found: {config_path}")
        
        try:
            with open(config_path, 'r') as f:
                config_data = yaml.safe_load(f)
        except Exception as e:
            raise ConfigError(f"Error reading configuration file: {str(e)}") from e
        
        if not config_data:
            raise ConfigError("Configuration file is empty")
        
        # Parse metrics
        metrics = {}
        if 'metrics' in config_data:
            for metric_name, metric_data in config_data['metrics'].items():
                try:
                    metrics[metric_name] = MetricConfig(**metric_data)
                except TypeError as e:
                    raise ConfigError(f"Invalid metric configuration for '{metric_name}': {str(e)}") from e
        
        # Parse dashboard config
        dashboard_config = DashboardConfig()
        if 'dashboard' in config_data:
            dashboard_data = config_data['dashboard']
            dashboard_config = DashboardConfig(**dashboard_data)
        
        # Parse time grains (optional)
        time_grains = ["hourly", "daily", "weekly", "monthly", "quarterly", "yearly"]
        if 'time_grains' in config_data:
            time_grains = config_data['time_grains']
        
        return cls(
            metrics=metrics,
            dashboard=dashboard_config,
            time_grains=time_grains
        )
    
    @classmethod
    def default(cls) -> 'SalesPulseConfig':
        """Create default configuration with built-in metrics."""
        return cls(
            metrics={},
            dashboard=DashboardConfig(),
            time_grains=["hourly", "daily", "weekly", "monthly", "quarterly", "yearly"]
        )
    
    def get_metric_config(self, metric_name: str) -> Optional[MetricConfig]:
        """Get metric configuration by name."""
        return self.metrics.get(metric_name)
    
    def validate(self) -> List[str]:
        """
        Validate configuration and return list of warnings/errors.
        
        Returns:
            List of validation messages (empty if valid)
        """
        warnings = []
        
        # Validate metrics
        for metric_name, metric_config in self.metrics.items():
            if not metric_config.name:
                warnings.append(f"Metric '{metric_name}' has no name")
            if not metric_config.expression:
                warnings.append(f"Metric '{metric_name}' has no expression")
            if metric_config.grain not in self.time_grains and metric_config.grain != "none":
                warnings.append(f"Metric '{metric_name}' has invalid time grain: {metric_config.grain}")
        
        # Validate dashboard config
        if self.dashboard.default_time_grain not in self.time_grains:
            warnings.append(f"Dashboard default_time_grain '{self.dashboard.default_time_grain}' is not in available time grains")
        
        return warnings


class ConfigLoader:
    """
    Configuration loader with support for multiple config sources.
    
    Supports loading from:
    - YAML files
    - Default configuration
    - Environment variables (future enhancement)
    """
    
    DEFAULT_CONFIG_PATH = Path("config/salespulse.yaml")
    
    @staticmethod
    def load(config_path: Optional[Path] = None) -> SalesPulseConfig:
        """
        Load configuration from file or use defaults.
        
        Args:
            config_path: Optional path to config file. If None, tries default location,
                        then falls back to default config.
        
        Returns:
            SalesPulseConfig instance
        """
        # Try provided path
        if config_path and config_path.exists():
            logger.info(f"Loading configuration from {config_path}")
            return SalesPulseConfig.from_yaml(config_path)
        
        # Try default path
        default_path = ConfigLoader.DEFAULT_CONFIG_PATH
        if default_path.exists():
            logger.info(f"Loading configuration from default path: {default_path}")
            return SalesPulseConfig.from_yaml(default_path)
        
        # Fall back to default configuration
        logger.info("No configuration file found, using defaults")
        return SalesPulseConfig.default()
    
    @staticmethod
    def find_config_file(search_paths: Optional[List[Path]] = None) -> Optional[Path]:
        """
        Search for configuration file in common locations.
        
        Args:
            search_paths: Optional list of paths to search. If None, uses default locations.
        
        Returns:
            Path to config file if found, None otherwise
        """
        if search_paths is None:
            search_paths = [
                Path("config/salespulse.yaml"),
                Path("salespulse.yaml"),
                Path(".salespulse.yaml"),
                Path.home() / ".salespulse" / "config.yaml",
            ]
        
        for path in search_paths:
            if path.exists():
                return path
        
        return None


# Global configuration instance (lazy-loaded)
_global_config: Optional[SalesPulseConfig] = None


def get_config(config_path: Optional[Path] = None, reload: bool = False) -> SalesPulseConfig:
    """
    Get global configuration instance (singleton pattern).
    
    Args:
        config_path: Optional path to config file (only used on first load)
        reload: If True, reload configuration even if already loaded
    
    Returns:
        SalesPulseConfig instance
    """
    global _global_config
    
    if _global_config is None or reload:
        _global_config = ConfigLoader.load(config_path)
    
    return _global_config


__all__ = [
    "ConfigError",
    "MetricConfig",
    "DashboardConfig",
    "SalesPulseConfig",
    "ConfigLoader",
    "get_config",
]

