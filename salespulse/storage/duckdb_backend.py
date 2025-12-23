"""
DuckDB storage backend implementation.
"""

import logging
from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime
import duckdb

from salespulse.models import Order, Customer, Product, Channel, ChannelType
from salespulse.storage.base import StorageBackend, StorageError

logger = logging.getLogger(__name__)


class DuckDBBackend(StorageBackend):
    """DuckDB storage backend for analytics-optimized data storage."""
    
    def __init__(self, db_path: Optional[Path] = None, in_memory: bool = False):
        """
        Initialize DuckDB backend.
        
        Args:
            db_path: Path to database file (None for in-memory)
            in_memory: If True, use in-memory database
        """
        self.db_path = db_path
        self.in_memory = in_memory
        self.conn: Optional[duckdb.DuckDBPyConnection] = None
        self._connect()
    
    def _connect(self):
        """Establish database connection."""
        try:
            if self.in_memory or self.db_path is None:
                self.conn = duckdb.connect(":memory:")
                logger.info("Connected to in-memory DuckDB database")
            else:
                # Ensure parent directory exists
                if self.db_path.parent:
                    self.db_path.parent.mkdir(parents=True, exist_ok=True)
                self.conn = duckdb.connect(str(self.db_path))
                logger.info(f"Connected to DuckDB database: {self.db_path}")
        except Exception as e:
            raise StorageError(f"Failed to connect to DuckDB: {str(e)}") from e
    
    def initialize(self) -> None:
        """Create database schema."""
        if not self.conn:
            raise StorageError("Database connection not established")
        
        try:
            # Create customers table
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    customer_id VARCHAR PRIMARY KEY,
                    name VARCHAR NOT NULL,
                    email VARCHAR NOT NULL,
                    customer_type VARCHAR NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP
                )
            """)
            
            # Create products table
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    product_id VARCHAR PRIMARY KEY,
                    name VARCHAR NOT NULL,
                    sku VARCHAR NOT NULL,
                    price DECIMAL(10, 2) NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP
                )
            """)
            
            # Create channels table
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS channels (
                    channel_id VARCHAR PRIMARY KEY,
                    name VARCHAR NOT NULL,
                    channel_type VARCHAR NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP
                )
            """)
            
            # Create orders table
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    order_id VARCHAR PRIMARY KEY,
                    customer_id VARCHAR NOT NULL,
                    product_id VARCHAR NOT NULL,
                    channel_id VARCHAR NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    revenue DECIMAL(10, 2) NOT NULL,
                    quantity INTEGER NOT NULL,
                    channel_type VARCHAR,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP,
                    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
                    FOREIGN KEY (product_id) REFERENCES products(product_id),
                    FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
                )
            """)
            
            # Create aggregated metrics table (materialized view)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_metrics (
                    metric_date DATE NOT NULL,
                    channel_type VARCHAR,
                    channel_id VARCHAR,
                    total_revenue DECIMAL(12, 2) NOT NULL,
                    total_orders INTEGER NOT NULL,
                    total_quantity INTEGER NOT NULL,
                    avg_order_value DECIMAL(10, 2) NOT NULL,
                    unique_customers INTEGER NOT NULL,
                    unique_products INTEGER NOT NULL,
                    PRIMARY KEY (metric_date, channel_type, channel_id)
                )
            """)
            
            # Create indexes for performance
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_timestamp ON orders(timestamp)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_channel ON orders(channel_id)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_product ON orders(product_id)")
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_channel_type ON orders(channel_type)")
            
            logger.info("Database schema initialized successfully")
            
        except Exception as e:
            raise StorageError(f"Failed to initialize schema: {str(e)}") from e
    
    def insert_customer(self, customer: Customer) -> None:
        """Insert a single customer (upsert)."""
        if not self.conn:
            raise StorageError("Database connection not established")
        
        try:
            self.conn.execute("""
                INSERT INTO customers (customer_id, name, email, customer_type, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (customer_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    email = EXCLUDED.email,
                    customer_type = EXCLUDED.customer_type,
                    updated_at = EXCLUDED.updated_at
            """, [
                customer.customer_id,
                customer.name,
                customer.email,
                customer.customer_type.value,
                customer.created_at,
                customer.updated_at or datetime.now()
            ])
        except Exception as e:
            raise StorageError(f"Failed to insert customer {customer.customer_id}: {str(e)}") from e
    
    def insert_product(self, product: Product) -> None:
        """Insert a single product (upsert)."""
        if not self.conn:
            raise StorageError("Database connection not established")
        
        try:
            self.conn.execute("""
                INSERT INTO products (product_id, name, sku, price, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (product_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    sku = EXCLUDED.sku,
                    price = EXCLUDED.price,
                    updated_at = EXCLUDED.updated_at
            """, [
                product.product_id,
                product.name,
                product.sku,
                product.price,
                product.created_at,
                product.updated_at or datetime.now()
            ])
        except Exception as e:
            raise StorageError(f"Failed to insert product {product.product_id}: {str(e)}") from e
    
    def insert_channel(self, channel: Channel) -> None:
        """Insert a single channel (upsert)."""
        if not self.conn:
            raise StorageError("Database connection not established")
        
        try:
            self.conn.execute("""
                INSERT INTO channels (channel_id, name, channel_type, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (channel_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    channel_type = EXCLUDED.channel_type,
                    updated_at = EXCLUDED.updated_at
            """, [
                channel.channel_id,
                channel.name,
                channel.channel_type.value,
                channel.created_at,
                channel.updated_at or datetime.now()
            ])
        except Exception as e:
            raise StorageError(f"Failed to insert channel {channel.channel_id}: {str(e)}") from e
    
    def insert_order(self, order: Order) -> None:
        """Insert a single order."""
        if not self.conn:
            raise StorageError("Database connection not established")
        
        try:
            self.conn.execute("""
                INSERT INTO orders (
                    order_id, customer_id, product_id, channel_id,
                    timestamp, revenue, quantity, channel_type,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (order_id) DO UPDATE SET
                    customer_id = EXCLUDED.customer_id,
                    product_id = EXCLUDED.product_id,
                    channel_id = EXCLUDED.channel_id,
                    timestamp = EXCLUDED.timestamp,
                    revenue = EXCLUDED.revenue,
                    quantity = EXCLUDED.quantity,
                    channel_type = EXCLUDED.channel_type,
                    updated_at = EXCLUDED.updated_at
            """, [
                order.order_id,
                order.customer_id,
                order.product_id,
                order.channel_id,
                order.timestamp,
                order.revenue,
                order.quantity,
                order.channel_type.value if order.channel_type else None,
                order.created_at,
                order.updated_at or datetime.now()
            ])
        except Exception as e:
            raise StorageError(f"Failed to insert order {order.order_id}: {str(e)}") from e
    
    def insert_orders(self, orders: List[Order]) -> None:
        """Insert multiple orders in batch for better performance."""
        if not self.conn:
            raise StorageError("Database connection not established")
        
        if not orders:
            return
        
        try:
            # Prepare data for batch insert
            data = [
                (
                    order.order_id,
                    order.customer_id,
                    order.product_id,
                    order.channel_id,
                    order.timestamp,
                    order.revenue,
                    order.quantity,
                    order.channel_type.value if order.channel_type else None,
                    order.created_at,
                    order.updated_at or datetime.now()
                )
                for order in orders
            ]
            
            self.conn.executemany("""
                INSERT INTO orders (
                    order_id, customer_id, product_id, channel_id,
                    timestamp, revenue, quantity, channel_type,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (order_id) DO UPDATE SET
                    customer_id = EXCLUDED.customer_id,
                    product_id = EXCLUDED.product_id,
                    channel_id = EXCLUDED.channel_id,
                    timestamp = EXCLUDED.timestamp,
                    revenue = EXCLUDED.revenue,
                    quantity = EXCLUDED.quantity,
                    channel_type = EXCLUDED.channel_type,
                    updated_at = EXCLUDED.updated_at
            """, data)
            
            logger.info(f"Inserted {len(orders)} orders in batch")
            
        except Exception as e:
            raise StorageError(f"Failed to insert orders batch: {str(e)}") from e
    
    def execute_query(self, query: str, parameters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Execute a SQL query and return results as list of dictionaries."""
        if not self.conn:
            raise StorageError("Database connection not established")
        
        try:
            if parameters:
                result = self.conn.execute(query, parameters).fetchall()
            else:
                result = self.conn.execute(query).fetchall()
            
            # Get column names
            if result:
                columns = [desc[0] for desc in self.conn.description]
                return [dict(zip(columns, row)) for row in result]
            return []
            
        except Exception as e:
            raise StorageError(f"Query execution failed: {str(e)}") from e
    
    def compute_daily_metrics(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> None:
        """
        Compute and store daily aggregated metrics.
        
        Args:
            start_date: Start date for metrics computation (None for all data)
            end_date: End date for metrics computation (None for all data)
        """
        if not self.conn:
            raise StorageError("Database connection not established")
        
        try:
            date_filter = ""
            params = []
            
            if start_date or end_date:
                conditions = []
                if start_date:
                    conditions.append("DATE(timestamp) >= ?")
                    params.append(start_date.date())
                if end_date:
                    conditions.append("DATE(timestamp) <= ?")
                    params.append(end_date.date())
                date_filter = f"WHERE {' AND '.join(conditions)}"
            
            # Compute metrics
            self.conn.execute(f"""
                INSERT INTO daily_metrics (
                    metric_date, channel_type, channel_id,
                    total_revenue, total_orders, total_quantity,
                    avg_order_value, unique_customers, unique_products
                )
                SELECT
                    DATE(timestamp) as metric_date,
                    channel_type,
                    channel_id,
                    SUM(revenue) as total_revenue,
                    COUNT(*) as total_orders,
                    SUM(quantity) as total_quantity,
                    AVG(revenue) as avg_order_value,
                    COUNT(DISTINCT customer_id) as unique_customers,
                    COUNT(DISTINCT product_id) as unique_products
                FROM orders
                {date_filter}
                GROUP BY DATE(timestamp), channel_type, channel_id
                ON CONFLICT (metric_date, channel_type, channel_id) DO UPDATE SET
                    total_revenue = EXCLUDED.total_revenue,
                    total_orders = EXCLUDED.total_orders,
                    total_quantity = EXCLUDED.total_quantity,
                    avg_order_value = EXCLUDED.avg_order_value,
                    unique_customers = EXCLUDED.unique_customers,
                    unique_products = EXCLUDED.unique_products
            """, params)
            
            logger.info("Daily metrics computed successfully")
            
        except Exception as e:
            raise StorageError(f"Failed to compute daily metrics: {str(e)}") from e
    
    def close(self) -> None:
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
            logger.info("Database connection closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
