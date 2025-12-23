"""
CSV reading utilities with error handling.
"""

import csv
import logging
from pathlib import Path
from typing import Iterator, Dict, Optional, List
from datetime import datetime


logger = logging.getLogger(__name__)


class CSVReader:
    """Robust CSV reader with error handling."""
    
    def __init__(self, file_path: Path, encoding: str = "utf-8", delimiter: str = ","):
        """
        Initialize CSV reader.
        
        Args:
            file_path: Path to CSV file
            encoding: File encoding (default: utf-8)
            delimiter: CSV delimiter (default: comma)
        """
        self.file_path = file_path
        self.encoding = encoding
        self.delimiter = delimiter
    
    def read_rows(self) -> Iterator[Dict[str, str]]:
        """
        Read CSV rows as dictionaries.
        
        Yields:
            Dictionary mapping column names to values
            
        Raises:
            FileNotFoundError: If file doesn't exist
            UnicodeDecodeError: If file encoding is incorrect
        """
        if not self.file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.file_path}")
        
        try:
            with open(self.file_path, 'r', encoding=self.encoding, newline='') as f:
                # Try to detect dialect
                sample = f.read(1024)
                f.seek(0)
                sniffer = csv.Sniffer()
                try:
                    dialect = sniffer.sniff(sample, delimiters=self.delimiter)
                except csv.Error:
                    dialect = csv.excel  # Default dialect
                
                reader = csv.DictReader(f, dialect=dialect)
                
                for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
                    # Clean up whitespace in keys and values
                    cleaned_row = {
                        k.strip(): v.strip() if v else "" 
                        for k, v in row.items() 
                        if k  # Skip empty keys
                    }
                    yield row_num, cleaned_row
                    
        except UnicodeDecodeError as e:
            logger.error(f"Encoding error reading {self.file_path}: {e}")
            # Try with different encoding
            try:
                with open(self.file_path, 'r', encoding='latin-1', newline='') as f:
                    reader = csv.DictReader(f)
                    for row_num, row in enumerate(reader, start=2):
                        cleaned_row = {
                            k.strip(): v.strip() if v else "" 
                            for k, v in row.items() 
                            if k
                        }
                        yield row_num, cleaned_row
            except Exception as e2:
                raise UnicodeDecodeError(
                    f"Could not decode file {self.file_path} with utf-8 or latin-1: {e2}"
                )
    
    @staticmethod
    def parse_float(value: str, default: float = 0.0) -> Optional[float]:
        """
        Safely parse a float value.
        
        Args:
            value: String value to parse
            default: Default value if parsing fails
            
        Returns:
            Parsed float or default value
        """
        if not value or value.strip() == "":
            return default
        
        # Remove currency symbols and commas
        cleaned = value.replace("$", "").replace(",", "").strip()
        
        try:
            return float(cleaned)
        except (ValueError, AttributeError):
            return default
    
    @staticmethod
    def parse_int(value: str, default: int = 1) -> Optional[int]:
        """
        Safely parse an integer value.
        
        Args:
            value: String value to parse
            default: Default value if parsing fails
            
        Returns:
            Parsed integer or default value
        """
        if not value or value.strip() == "":
            return default
        
        # Remove commas
        cleaned = value.replace(",", "").strip()
        
        try:
            return int(float(cleaned))  # Convert via float to handle "1.0" -> 1
        except (ValueError, AttributeError):
            return default
    
    @staticmethod
    def parse_datetime(value: str, formats: List[str] = None) -> Optional[datetime]:
        """
        Safely parse a datetime value.
        
        Args:
            value: String value to parse
            formats: List of datetime format strings to try
            
        Returns:
            Parsed datetime or None
        """
        if not value or value.strip() == "":
            return None
        
        if formats is None:
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d",
                "%m/%d/%Y %H:%M:%S",
                "%m/%d/%Y",
                "%d/%m/%Y",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
            ]
        
        for fmt in formats:
            try:
                return datetime.strptime(value.strip(), fmt)
            except ValueError:
                continue
        
        # Try ISO format
        try:
            return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            return None


