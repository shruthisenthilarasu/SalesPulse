"""
SalesPulse - Main entry point for the sales analytics pipeline.
"""

import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from salespulse import __version__


def main():
    """Main entry point for SalesPulse."""
    print(f"SalesPulse v{__version__}")
    print("End-to-end sales analytics pipeline for B2B and D2C data")
    print("\nModules available:")
    print("  - ingestion: Data collection from various sources")
    print("  - transform: Data cleaning and transformation")
    print("  - storage: Data persistence and retrieval")
    print("  - analytics: Data analysis and insights")
    print("  - dashboards: Visualization and dashboards")
    print("  - cli: Command-line interface")
    print("  - utils: Shared utilities")


if __name__ == "__main__":
    main()


