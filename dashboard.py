"""
SalesPulse Dashboard Launcher.

Run this script to launch the Streamlit dashboard:
    streamlit run dashboard.py
"""

import streamlit.web.cli as stcli
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import the dashboard app
from salespulse.dashboards.streamlit_app import main

if __name__ == "__main__":
    main()

