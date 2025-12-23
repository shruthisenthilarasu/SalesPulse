"""
Base classes for data ingestion.
"""

from abc import ABC, abstractmethod
from typing import List, Iterator, Optional
from pathlib import Path
from salespulse.models import Order


class IngestionError(Exception):
    """Base exception for ingestion errors."""
    pass


class DataSource(ABC):
    """Abstract base class for data sources."""
    
    def __init__(self, source_name: str):
        """
        Initialize a data source.
        
        Args:
            source_name: Name identifier for this data source
        """
        self.source_name = source_name
        self.errors: List[dict] = []
        self.stats = {
            "total_rows": 0,
            "successful": 0,
            "failed": 0,
            "skipped": 0
        }
    
    @abstractmethod
    def ingest(self, file_path: Path) -> Iterator[Order]:
        """
        Ingest data from a file and yield Order objects.
        
        Args:
            file_path: Path to the data file
            
        Yields:
            Order objects parsed from the file
            
        Raises:
            IngestionError: If the file cannot be read or processed
        """
        pass
    
    def record_error(self, row_number: int, error_message: str, raw_data: dict = None):
        """
        Record an error encountered during ingestion.
        
        Args:
            row_number: Row number where error occurred
            error_message: Description of the error
            raw_data: Optional raw data that caused the error
        """
        error_record = {
            "source": self.source_name,
            "row": row_number,
            "error": error_message,
            "data": raw_data
        }
        self.errors.append(error_record)
        self.stats["failed"] += 1
    
    def record_success(self):
        """Record a successful ingestion."""
        self.stats["successful"] += 1
    
    def record_skip(self):
        """Record a skipped row."""
        self.stats["skipped"] += 1
    
    def get_stats(self) -> dict:
        """Get ingestion statistics."""
        return {
            **self.stats,
            "error_count": len(self.errors),
            "source": self.source_name
        }


