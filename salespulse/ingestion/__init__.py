"""
Data ingestion module for SalesPulse.
Handles data collection from various sources.
"""

from salespulse.ingestion.base import DataSource, IngestionError
from salespulse.ingestion.csv_reader import CSVReader
from salespulse.ingestion.sources import (
    OnlineSalesSource,
    RetailPartnerSource,
    WholesaleSource,
)

__all__ = [
    "DataSource",
    "IngestionError",
    "CSVReader",
    "OnlineSalesSource",
    "RetailPartnerSource",
    "WholesaleSource",
]
