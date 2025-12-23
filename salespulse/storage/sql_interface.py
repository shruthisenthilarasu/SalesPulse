"""
SQL Query Interface for SalesPulse.

Provides a first-class SQL interface for querying the data warehouse.
Includes example queries and helper methods for common analytical tasks.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass
import re

from salespulse.storage.base import StorageBackend, StorageError


class QueryError(Exception):
    """Exception raised for SQL query errors."""
    pass


@dataclass
class QueryResult:
    """
    Result of a SQL query execution.
    
    Attributes:
        columns: List of column names
        rows: List of rows, each as a dictionary mapping column names to values
        row_count: Number of rows returned
        execution_time_ms: Query execution time in milliseconds (if available)
    """
    columns: List[str]
    rows: List[Dict[str, Any]]
    row_count: int
    execution_time_ms: Optional[float] = None
    
    def __repr__(self) -> str:
        return f"QueryResult(columns={len(self.columns)}, rows={self.row_count})"
    
    def to_list_of_dicts(self) -> List[Dict[str, Any]]:
        """Convert result to list of dictionaries (backward compatibility)."""
        return self.rows
    
    def get_column(self, column_name: str) -> List[Any]:
        """Extract a single column as a list."""
        return [row.get(column_name) for row in self.rows]


class SQLQueryInterface:
    """
    First-class SQL query interface for SalesPulse data warehouse.
    
    Provides methods to execute SQL queries directly against the warehouse,
    along with example queries for common analytical tasks.
    
    Example:
        >>> from salespulse.storage import DuckDBBackend, SQLQueryInterface
        >>> storage = DuckDBBackend()
        >>> sql = SQLQueryInterface(storage)
        >>> 
        >>> # Execute custom SQL
        >>> result = sql.execute("SELECT * FROM orders LIMIT 10")
        >>> 
        >>> # Use example queries
        >>> b2b_vs_d2c = sql.b2b_vs_d2c_performance()
    """
    
    # List of allowed SQL keywords for basic validation (read-only operations)
    ALLOWED_KEYWORDS = {
        'SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING',
        'JOIN', 'INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'FULL JOIN',
        'UNION', 'UNION ALL', 'LIMIT', 'OFFSET', 'DISTINCT',
        'AS', 'ON', 'AND', 'OR', 'NOT', 'IN', 'EXISTS', 'LIKE', 'ILIKE',
        'SUM', 'COUNT', 'AVG', 'MAX', 'MIN', 'CAST', 'DATE', 'DATE_TRUNC'
    }
    
    # List of forbidden keywords (write operations)
    FORBIDDEN_KEYWORDS = {
        'INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE', 'TRUNCATE',
        'GRANT', 'REVOKE', 'EXEC', 'EXECUTE'
    }
    
    def __init__(self, storage: StorageBackend, validate_queries: bool = True):
        """
        Initialize SQL query interface.
        
        Args:
            storage: Storage backend instance
            validate_queries: If True, perform basic validation on queries (default: True)
        """
        self.storage = storage
        self.validate_queries = validate_queries
    
    def execute(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> QueryResult:
        """
        Execute a SQL query against the warehouse.
        
        Args:
            query: SQL query string
            parameters: Optional query parameters (for parameterized queries)
            
        Returns:
            QueryResult object containing columns, rows, and metadata
            
        Raises:
            QueryError: If query validation fails or execution errors occur
        """
        if self.validate_queries:
            self._validate_query(query)
        
        try:
            import time
            start_time = time.time()
            
            # Execute query through storage backend
            # Note: For simplicity, we embed parameters in the query string
            # For production use, consider implementing proper parameterized queries
            # based on the specific backend's parameterization style
            rows = self.storage.execute_query(query, parameters)
            
            execution_time_ms = (time.time() - start_time) * 1000
            
            # Extract column names from first row if available
            columns = []
            if rows:
                columns = list(rows[0].keys())
            
            return QueryResult(
                columns=columns,
                rows=rows,
                row_count=len(rows),
                execution_time_ms=execution_time_ms
            )
            
        except Exception as e:
            raise QueryError(f"Query execution failed: {str(e)}") from e
    
    def _validate_query(self, query: str) -> None:
        """
        Perform basic validation on SQL query.
        
        Checks for forbidden keywords and basic syntax safety.
        
        Args:
            query: SQL query string
            
        Raises:
            QueryError: If query fails validation
        """
        # Remove leading/trailing whitespace and normalize
        query_clean = query.strip()
        query_upper = query_clean.upper()
        
        # Check for forbidden keywords first
        for forbidden in self.FORBIDDEN_KEYWORDS:
            # Use word boundaries to avoid false positives
            pattern = r'\b' + re.escape(forbidden) + r'\b'
            if re.search(pattern, query_upper):
                raise QueryError(
                    f"Query contains forbidden keyword: {forbidden}. "
                    "Only SELECT queries are allowed."
                )
        
        # Check: query should start with SELECT or WITH (CTE)
        # Remove leading comments if any
        query_lines = [line.strip() for line in query_clean.split('\n') if line.strip()]
        first_line = query_lines[0].upper() if query_lines else ""
        
        # Skip SQL comments (-- and /* */)
        if first_line.startswith('--') or first_line.startswith('/*'):
            # Find first non-comment line
            for line in query_lines:
                line_upper = line.upper().strip()
                if not (line_upper.startswith('--') or line_upper.startswith('/*') or not line_upper):
                    first_line = line_upper
                    break
        
        if not (first_line.startswith('SELECT') or first_line.startswith('WITH')):
            raise QueryError(
                "Query must start with SELECT or WITH (CTE). Only read operations are allowed."
            )
        
        # Check for semicolons (potential for SQL injection via multiple statements)
        # Remove trailing semicolon for check
        query_no_trailing_semi = query_clean.rstrip(';')
        if ';' in query_no_trailing_semi:
            raise QueryError(
                "Query contains multiple statements (semicolons). "
                "Only single SELECT statements are allowed."
            )
    
    # ============================================================================
    # Example Queries
    # ============================================================================
    
    def b2b_vs_d2c_performance(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> QueryResult:
        """
        Compare B2B vs D2C performance metrics.
        
        Args:
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            QueryResult with channel_type, total_revenue, order_count, avg_order_value,
            unique_customers, and unique_products
        """
        date_filter = ""
        if start_date or end_date:
            conditions = []
            if start_date:
                conditions.append(f"timestamp >= '{start_date.isoformat()}'")
            if end_date:
                conditions.append(f"timestamp <= '{end_date.isoformat()}'")
            date_filter = f"WHERE {' AND '.join(conditions)}"
        
        query = f"""
            SELECT
                channel_type,
                SUM(revenue) as total_revenue,
                COUNT(*) as order_count,
                AVG(revenue) as avg_order_value,
                COUNT(DISTINCT customer_id) as unique_customers,
                COUNT(DISTINCT product_id) as unique_products,
                SUM(quantity) as total_quantity
            FROM orders
            {date_filter}
            GROUP BY channel_type
            ORDER BY total_revenue DESC
        """
        
        return self.execute(query)
    
    def top_products(
        self,
        limit: int = 10,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel_type: Optional[str] = None
    ) -> QueryResult:
        """
        Get top products by revenue.
        
        Args:
            limit: Number of top products to return (default: 10)
            start_date: Optional start date filter
            end_date: Optional end date filter
            channel_type: Optional channel type filter (B2B or D2C)
            
        Returns:
            QueryResult with product_id, total_revenue, order_count, avg_price,
            total_quantity, and revenue_percentage
        """
        conditions = []
        if start_date:
            conditions.append(f"timestamp >= '{start_date.isoformat()}'")
        if end_date:
            conditions.append(f"timestamp <= '{end_date.isoformat()}'")
        if channel_type:
            conditions.append(f"channel_type = '{channel_type}'")
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            WITH product_stats AS (
                SELECT
                    product_id,
                    SUM(revenue) as total_revenue,
                    COUNT(*) as order_count,
                    AVG(revenue) as avg_price,
                    SUM(quantity) as total_quantity
                FROM orders
                {where_clause}
                GROUP BY product_id
            ),
            total_revenue AS (
                SELECT SUM(total_revenue) as grand_total
                FROM product_stats
            )
            SELECT
                ps.product_id,
                ps.total_revenue,
                ps.order_count,
                ps.avg_price,
                ps.total_quantity,
                ROUND((ps.total_revenue * 100.0 / tr.grand_total), 2) as revenue_percentage
            FROM product_stats ps
            CROSS JOIN total_revenue tr
            ORDER BY ps.total_revenue DESC
            LIMIT {limit}
        """
        
        return self.execute(query)
    
    def revenue_trends_over_time(
        self,
        grain: str = 'daily',
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel_type: Optional[str] = None
    ) -> QueryResult:
        """
        Get revenue trends over time.
        
        Args:
            grain: Time grain - 'daily', 'weekly', 'monthly', 'quarterly', or 'yearly'
            start_date: Optional start date filter
            end_date: Optional end date filter
            channel_type: Optional channel type filter (B2B or D2C)
            
        Returns:
            QueryResult with date, total_revenue, order_count, avg_order_value,
            unique_customers, and cumulative_revenue
        """
        # Map grain to SQL date function
        grain_map = {
            'daily': "DATE(timestamp)",
            'weekly': "DATE_TRUNC('week', timestamp)",
            'monthly': "DATE_TRUNC('month', timestamp)",
            'quarterly': "DATE_TRUNC('quarter', timestamp)",
            'yearly': "DATE_TRUNC('year', timestamp)"
        }
        
        if grain not in grain_map:
            raise ValueError(
                f"Invalid grain: {grain}. Must be one of: {list(grain_map.keys())}"
            )
        
        date_expr = grain_map[grain]
        
        conditions = []
        if start_date:
            conditions.append(f"timestamp >= '{start_date.isoformat()}'")
        if end_date:
            conditions.append(f"timestamp <= '{end_date.isoformat()}'")
        if channel_type:
            conditions.append(f"channel_type = '{channel_type}'")
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            WITH daily_revenue AS (
                SELECT
                    {date_expr} as date,
                    SUM(revenue) as total_revenue,
                    COUNT(*) as order_count,
                    AVG(revenue) as avg_order_value,
                    COUNT(DISTINCT customer_id) as unique_customers
                FROM orders
                {where_clause}
                GROUP BY {date_expr}
            )
            SELECT
                date,
                total_revenue,
                order_count,
                avg_order_value,
                unique_customers,
                SUM(total_revenue) OVER (ORDER BY date) as cumulative_revenue
            FROM daily_revenue
            ORDER BY date ASC
        """
        
        return self.execute(query)
    
    def customer_lifetime_value(
        self,
        limit: int = 20,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> QueryResult:
        """
        Calculate customer lifetime value (CLV).
        
        Args:
            limit: Number of top customers to return (default: 20)
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            QueryResult with customer_id, total_revenue, order_count, avg_order_value,
            first_order_date, last_order_date, and days_active
        """
        conditions = []
        if start_date:
            conditions.append(f"timestamp >= '{start_date.isoformat()}'")
        if end_date:
            conditions.append(f"timestamp <= '{end_date.isoformat()}'")
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            SELECT
                customer_id,
                SUM(revenue) as total_revenue,
                COUNT(*) as order_count,
                AVG(revenue) as avg_order_value,
                MIN(timestamp) as first_order_date,
                MAX(timestamp) as last_order_date,
                CAST(MAX(timestamp) AS DATE) - CAST(MIN(timestamp) AS DATE) as days_active
            FROM orders
            {where_clause}
            GROUP BY customer_id
            ORDER BY total_revenue DESC
            LIMIT {limit}
        """
        
        return self.execute(query)
    
    def channel_performance_detailed(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> QueryResult:
        """
        Get detailed channel performance metrics.
        
        Args:
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            QueryResult with channel_id, channel_type, total_revenue, order_count,
            avg_order_value, unique_customers, unique_products, and avg_days_between_orders
        """
        conditions = []
        if start_date:
            conditions.append(f"o1.timestamp >= '{start_date.isoformat()}'")
        if end_date:
            conditions.append(f"o1.timestamp <= '{end_date.isoformat()}'")
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            WITH channel_stats AS (
                SELECT
                    channel_id,
                    channel_type,
                    SUM(revenue) as total_revenue,
                    COUNT(*) as order_count,
                    AVG(revenue) as avg_order_value,
                    COUNT(DISTINCT customer_id) as unique_customers,
                    COUNT(DISTINCT product_id) as unique_products
                FROM orders
                {where_clause}
                GROUP BY channel_id, channel_type
            )
            SELECT
                cs.*,
                ROUND(cs.total_revenue / NULLIF(cs.unique_customers, 0), 2) as revenue_per_customer
            FROM channel_stats cs
            ORDER BY cs.total_revenue DESC
        """
        
        return self.execute(query)
    
    def monthly_comparison(
        self,
        year: int,
        channel_type: Optional[str] = None
    ) -> QueryResult:
        """
        Compare monthly performance for a given year.
        
        Args:
            year: Year to analyze
            channel_type: Optional channel type filter (B2B or D2C)
            
        Returns:
            QueryResult with month, total_revenue, order_count, and month_over_month_change
        """
        conditions = [f"EXTRACT(YEAR FROM timestamp) = {year}"]
        if channel_type:
            conditions.append(f"channel_type = '{channel_type}'")
        
        where_clause = f"WHERE {' AND '.join(conditions)}"
        
        query = f"""
            WITH monthly_stats AS (
                SELECT
                    EXTRACT(MONTH FROM timestamp) as month,
                    SUM(revenue) as total_revenue,
                    COUNT(*) as order_count
                FROM orders
                {where_clause}
                GROUP BY EXTRACT(MONTH FROM timestamp)
            )
            SELECT
                month,
                total_revenue,
                order_count,
                LAG(total_revenue) OVER (ORDER BY month) as previous_month_revenue,
                total_revenue - LAG(total_revenue) OVER (ORDER BY month) as mom_change,
                ROUND(
                    ((total_revenue - LAG(total_revenue) OVER (ORDER BY month)) * 100.0 / 
                     NULLIF(LAG(total_revenue) OVER (ORDER BY month), 0)), 2
                ) as mom_change_percentage
            FROM monthly_stats
            ORDER BY month ASC
        """
        
        return self.execute(query)
    
    def get_table_schema(self, table_name: str) -> QueryResult:
        """
        Get schema information for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            QueryResult with column information (column_name, column_type, etc.)
        """
        # Use DESCRIBE query (DuckDB supports this)
        # Temporarily disable validation for this special query
        original_validate = self.validate_queries
        self.validate_queries = False
        try:
            query = f"DESCRIBE {table_name}"
            return self.execute(query)
        finally:
            self.validate_queries = original_validate
    
    def list_tables(self) -> QueryResult:
        """
        List all available tables in the warehouse.
        
        Returns:
            QueryResult with table names
        """
        # DuckDB query to list tables from information_schema
        query = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'main'
            ORDER BY table_name
        """
        
        return self.execute(query)


__all__ = [
    "QueryError",
    "QueryResult",
    "SQLQueryInterface",
]

