"""
Data storage module for SalesPulse.
Handles data persistence and retrieval.
"""

from salespulse.storage.base import StorageBackend, StorageError
from salespulse.storage.duckdb_backend import DuckDBBackend
from salespulse.storage.queries import SalesQueries
from salespulse.storage.sql_interface import (
    QueryError,
    QueryResult,
    SQLQueryInterface,
)

__all__ = [
    "StorageBackend",
    "StorageError",
    "DuckDBBackend",
    "SalesQueries",
    "QueryError",
    "QueryResult",
    "SQLQueryInterface",
]
