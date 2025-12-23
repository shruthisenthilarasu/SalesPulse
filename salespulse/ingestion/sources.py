"""
Source-specific ingestion handlers for different data sources.
"""

import logging
from pathlib import Path
from typing import Iterator, Optional
from datetime import datetime

from salespulse.models import Order, ChannelType
from salespulse.ingestion.base import DataSource, IngestionError
from salespulse.ingestion.csv_reader import CSVReader


logger = logging.getLogger(__name__)


class OnlineSalesSource(DataSource):
    """Ingestion handler for online sales data."""
    
    # Expected column mappings (flexible - handles variations)
    COLUMN_MAPPINGS = {
        "order_id": ["order_id", "orderid", "order_number", "order#", "id"],
        "customer_id": ["customer_id", "customerid", "customer", "cust_id"],
        "product_id": ["product_id", "productid", "product", "sku", "item_id"],
        "channel_id": ["channel_id", "channelid", "channel", "source"],
        "revenue": ["revenue", "amount", "total", "price", "sales", "value"],
        "quantity": ["quantity", "qty", "qty_sold", "units"],
        "timestamp": ["timestamp", "date", "order_date", "created_at", "time"],
    }
    
    def __init__(self, channel_id: str = "ONLINE", channel_type: ChannelType = ChannelType.D2C):
        """
        Initialize online sales source.
        
        Args:
            channel_id: Default channel ID for online sales
            channel_type: Channel type (default: D2C)
        """
        super().__init__("online_sales")
        self.channel_id = channel_id
        self.channel_type = channel_type
    
    def _find_column(self, row: dict, possible_names: list) -> Optional[str]:
        """Find column name in row using possible variations."""
        row_lower = {k.lower(): v for k, v in row.items()}
        for name in possible_names:
            if name.lower() in row_lower:
                return row_lower[name.lower()]
        return None
    
    def _map_row_to_order(self, row: dict, row_number: int) -> Optional[Order]:
        """
        Map a CSV row to an Order object.
        
        Args:
            row: Dictionary of CSV row data
            row_number: Row number for error reporting
            
        Returns:
            Order object or None if row should be skipped
        """
        try:
            # Extract required fields with fallbacks
            order_id = self._find_column(row, self.COLUMN_MAPPINGS["order_id"])
            customer_id = self._find_column(row, self.COLUMN_MAPPINGS["customer_id"])
            product_id = self._find_column(row, self.COLUMN_MAPPINGS["product_id"])
            
            # Validate required fields
            if not order_id:
                self.record_error(row_number, "Missing order_id", row)
                return None
            
            if not customer_id:
                self.record_error(row_number, "Missing customer_id", row)
                return None
            
            if not product_id:
                self.record_error(row_number, "Missing product_id", row)
                return None
            
            # Extract optional fields
            channel_id = self._find_column(row, self.COLUMN_MAPPINGS["channel_id"]) or self.channel_id
            revenue_str = self._find_column(row, self.COLUMN_MAPPINGS["revenue"])
            quantity_str = self._find_column(row, self.COLUMN_MAPPINGS["quantity"])
            timestamp_str = self._find_column(row, self.COLUMN_MAPPINGS["timestamp"])
            
            # Parse values
            revenue = CSVReader.parse_float(revenue_str, default=0.0)
            quantity = CSVReader.parse_int(quantity_str, default=1)
            timestamp = CSVReader.parse_datetime(timestamp_str) if timestamp_str else datetime.now()
            
            # Create Order object
            order = Order(
                order_id=str(order_id),
                customer_id=str(customer_id),
                product_id=str(product_id),
                channel_id=str(channel_id),
                revenue=revenue,
                quantity=quantity,
                timestamp=timestamp,
                channel_type=self.channel_type
            )
            
            self.record_success()
            return order
            
        except ValueError as e:
            self.record_error(row_number, f"Validation error: {str(e)}", row)
            return None
        except Exception as e:
            self.record_error(row_number, f"Unexpected error: {str(e)}", row)
            logger.exception(f"Error processing row {row_number}")
            return None
    
    def ingest(self, file_path: Path) -> Iterator[Order]:
        """Ingest online sales data from CSV file."""
        self.file_path = file_path
        reader = CSVReader(file_path)
        
        self.stats["total_rows"] = 0
        
        try:
            for row_number, row in reader.read_rows():
                self.stats["total_rows"] += 1
                
                # Skip completely empty rows
                if not any(row.values()):
                    self.record_skip()
                    continue
                
                order = self._map_row_to_order(row, row_number)
                if order:
                    yield order
                    
        except Exception as e:
            raise IngestionError(f"Failed to ingest {file_path}: {str(e)}") from e


class RetailPartnerSource(DataSource):
    """Ingestion handler for retail partner data."""
    
    COLUMN_MAPPINGS = {
        "order_id": ["order_id", "orderid", "transaction_id", "txn_id", "receipt"],
        "customer_id": ["customer_id", "customerid", "customer", "member_id"],
        "product_id": ["product_id", "productid", "sku", "item_code", "upc"],
        "channel_id": ["channel_id", "channelid", "store_id", "location"],
        "revenue": ["revenue", "amount", "total", "sale_price", "price"],
        "quantity": ["quantity", "qty", "units_sold"],
        "timestamp": ["timestamp", "date", "sale_date", "transaction_date"],
    }
    
    def __init__(self, channel_id: str = "RETAIL", channel_type: ChannelType = ChannelType.D2C):
        """Initialize retail partner source."""
        super().__init__("retail_partner")
        self.channel_id = channel_id
        self.channel_type = channel_type
    
    def _find_column(self, row: dict, possible_names: list) -> Optional[str]:
        """Find column name in row using possible variations."""
        row_lower = {k.lower(): v for k, v in row.items()}
        for name in possible_names:
            if name.lower() in row_lower:
                return row_lower[name.lower()]
        return None
    
    def _map_row_to_order(self, row: dict, row_number: int) -> Optional[Order]:
        """Map a CSV row to an Order object."""
        try:
            order_id = self._find_column(row, self.COLUMN_MAPPINGS["order_id"])
            customer_id = self._find_column(row, self.COLUMN_MAPPINGS["customer_id"])
            product_id = self._find_column(row, self.COLUMN_MAPPINGS["product_id"])
            
            if not order_id:
                self.record_error(row_number, "Missing order_id", row)
                return None
            
            if not customer_id:
                # Retail might not always have customer_id - generate one
                customer_id = f"RETAIL_{order_id}"
            
            if not product_id:
                self.record_error(row_number, "Missing product_id", row)
                return None
            
            channel_id = self._find_column(row, self.COLUMN_MAPPINGS["channel_id"]) or self.channel_id
            revenue_str = self._find_column(row, self.COLUMN_MAPPINGS["revenue"])
            quantity_str = self._find_column(row, self.COLUMN_MAPPINGS["quantity"])
            timestamp_str = self._find_column(row, self.COLUMN_MAPPINGS["timestamp"])
            
            reader = CSVReader(self.file_path) if hasattr(self, 'file_path') else CSVReader(Path("."))
            revenue = reader.parse_float(revenue_str, default=0.0)
            quantity = reader.parse_int(quantity_str, default=1)
            timestamp = reader.parse_datetime(timestamp_str) if timestamp_str else datetime.now()
            
            order = Order(
                order_id=str(order_id),
                customer_id=str(customer_id),
                product_id=str(product_id),
                channel_id=str(channel_id),
                revenue=revenue,
                quantity=quantity,
                timestamp=timestamp,
                channel_type=self.channel_type
            )
            
            self.record_success()
            return order
            
        except ValueError as e:
            self.record_error(row_number, f"Validation error: {str(e)}", row)
            return None
        except Exception as e:
            self.record_error(row_number, f"Unexpected error: {str(e)}", row)
            logger.exception(f"Error processing row {row_number}")
            return None
    
    def ingest(self, file_path: Path) -> Iterator[Order]:
        """Ingest retail partner data from CSV file."""
        self.file_path = file_path
        reader = CSVReader(file_path)
        
        self.stats["total_rows"] = 0
        
        try:
            for row_number, row in reader.read_rows():
                self.stats["total_rows"] += 1
                
                if not any(row.values()):
                    self.record_skip()
                    continue
                
                order = self._map_row_to_order(row, row_number)
                if order:
                    yield order
                    
        except Exception as e:
            raise IngestionError(f"Failed to ingest {file_path}: {str(e)}") from e


class WholesaleSource(DataSource):
    """Ingestion handler for wholesale/B2B data."""
    
    COLUMN_MAPPINGS = {
        "order_id": ["order_id", "orderid", "po_number", "purchase_order", "po"],
        "customer_id": ["customer_id", "customerid", "account_id", "account", "client_id"],
        "product_id": ["product_id", "productid", "sku", "item_number", "part_number"],
        "channel_id": ["channel_id", "channelid", "sales_rep", "territory"],
        "revenue": ["revenue", "amount", "total", "invoice_amount", "net_amount"],
        "quantity": ["quantity", "qty", "units", "cases"],
        "timestamp": ["timestamp", "date", "order_date", "invoice_date", "ship_date"],
    }
    
    def __init__(self, channel_id: str = "WHOLESALE", channel_type: ChannelType = ChannelType.B2B):
        """Initialize wholesale source."""
        super().__init__("wholesale")
        self.channel_id = channel_id
        self.channel_type = channel_type
    
    def _find_column(self, row: dict, possible_names: list) -> Optional[str]:
        """Find column name in row using possible variations."""
        row_lower = {k.lower(): v for k, v in row.items()}
        for name in possible_names:
            if name.lower() in row_lower:
                return row_lower[name.lower()]
        return None
    
    def _map_row_to_order(self, row: dict, row_number: int) -> Optional[Order]:
        """Map a CSV row to an Order object."""
        try:
            order_id = self._find_column(row, self.COLUMN_MAPPINGS["order_id"])
            customer_id = self._find_column(row, self.COLUMN_MAPPINGS["customer_id"])
            product_id = self._find_column(row, self.COLUMN_MAPPINGS["product_id"])
            
            if not order_id:
                self.record_error(row_number, "Missing order_id", row)
                return None
            
            if not customer_id:
                self.record_error(row_number, "Missing customer_id (required for B2B)", row)
                return None
            
            if not product_id:
                self.record_error(row_number, "Missing product_id", row)
                return None
            
            channel_id = self._find_column(row, self.COLUMN_MAPPINGS["channel_id"]) or self.channel_id
            revenue_str = self._find_column(row, self.COLUMN_MAPPINGS["revenue"])
            quantity_str = self._find_column(row, self.COLUMN_MAPPINGS["quantity"])
            timestamp_str = self._find_column(row, self.COLUMN_MAPPINGS["timestamp"])
            
            reader = CSVReader(self.file_path) if hasattr(self, 'file_path') else CSVReader(Path("."))
            revenue = reader.parse_float(revenue_str, default=0.0)
            quantity = reader.parse_int(quantity_str, default=1)
            timestamp = reader.parse_datetime(timestamp_str) if timestamp_str else datetime.now()
            
            order = Order(
                order_id=str(order_id),
                customer_id=str(customer_id),
                product_id=str(product_id),
                channel_id=str(channel_id),
                revenue=revenue,
                quantity=quantity,
                timestamp=timestamp,
                channel_type=self.channel_type
            )
            
            self.record_success()
            return order
            
        except ValueError as e:
            self.record_error(row_number, f"Validation error: {str(e)}", row)
            return None
        except Exception as e:
            self.record_error(row_number, f"Unexpected error: {str(e)}", row)
            logger.exception(f"Error processing row {row_number}")
            return None
    
    def ingest(self, file_path: Path) -> Iterator[Order]:
        """Ingest wholesale data from CSV file."""
        self.file_path = file_path
        reader = CSVReader(file_path)
        
        self.stats["total_rows"] = 0
        
        try:
            for row_number, row in reader.read_rows():
                self.stats["total_rows"] += 1
                
                if not any(row.values()):
                    self.record_skip()
                    continue
                
                order = self._map_row_to_order(row, row_number)
                if order:
                    yield order
                    
        except Exception as e:
            raise IngestionError(f"Failed to ingest {file_path}: {str(e)}") from e

