"""
Base classes for data storage.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from pathlib import Path
from salespulse.models import Order, Customer, Product, Channel


class StorageError(Exception):
    """Base exception for storage errors."""
    pass


class StorageBackend(ABC):
    """Abstract base class for storage backends."""
    
    @abstractmethod
    def initialize(self) -> None:
        """Initialize the storage backend (create tables, etc.)."""
        pass
    
    @abstractmethod
    def insert_order(self, order: Order) -> None:
        """Insert a single order."""
        pass
    
    @abstractmethod
    def insert_orders(self, orders: List[Order]) -> None:
        """Insert multiple orders in batch."""
        pass
    
    @abstractmethod
    def insert_customer(self, customer: Customer) -> None:
        """Insert a single customer."""
        pass
    
    @abstractmethod
    def insert_product(self, product: Product) -> None:
        """Insert a single product."""
        pass
    
    @abstractmethod
    def insert_channel(self, channel: Channel) -> None:
        """Insert a single channel."""
        pass
    
    @abstractmethod
    def execute_query(self, query: str, parameters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Execute a SQL query and return results."""
        pass
    
    @abstractmethod
    def close(self) -> None:
        """Close the storage connection."""
        pass
