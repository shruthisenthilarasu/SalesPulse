"""
Predefined analytical queries for sales data.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from salespulse.storage.base import StorageBackend


class SalesQueries:
    """Collection of analytical queries for sales data."""
    
    def __init__(self, storage: StorageBackend):
        """
        Initialize with storage backend.
        
        Args:
            storage: Storage backend instance
        """
        self.storage = storage
    
    def revenue_by_channel(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get total revenue grouped by channel.
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            channel_type: Filter by channel type (B2B or D2C)
            
        Returns:
            List of dictionaries with channel_id and total_revenue
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        if channel_type:
            conditions.append("channel_type = ?")
            params.append(channel_type)
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            SELECT
                channel_id,
                channel_type,
                SUM(revenue) as total_revenue,
                COUNT(*) as order_count,
                AVG(revenue) as avg_order_value
            FROM orders
            {where_clause}
            GROUP BY channel_id, channel_type
            ORDER BY total_revenue DESC
        """
        
        return self.storage.execute_query(query, params if params else None)
    
    def revenue_by_product(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get top products by revenue.
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            limit: Number of top products to return
            
        Returns:
            List of dictionaries with product_id and revenue metrics
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)
        
        query = f"""
            SELECT
                product_id,
                SUM(revenue) as total_revenue,
                SUM(quantity) as total_quantity,
                COUNT(*) as order_count,
                AVG(revenue) as avg_price
            FROM orders
            {where_clause}
            GROUP BY product_id
            ORDER BY total_revenue DESC
            LIMIT ?
        """
        
        return self.storage.execute_query(query, params if params else None)
    
    def revenue_by_customer(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get top customers by revenue.
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            limit: Number of top customers to return
            
        Returns:
            List of dictionaries with customer_id and revenue metrics
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)
        
        query = f"""
            SELECT
                customer_id,
                SUM(revenue) as total_revenue,
                COUNT(*) as order_count,
                AVG(revenue) as avg_order_value,
                MAX(timestamp) as last_order_date
            FROM orders
            {where_clause}
            GROUP BY customer_id
            ORDER BY total_revenue DESC
            LIMIT ?
        """
        
        return self.storage.execute_query(query, params if params else None)
    
    def daily_revenue_trend(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get daily revenue trend.
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            channel_type: Filter by channel type
            
        Returns:
            List of dictionaries with date and revenue metrics
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("DATE(timestamp) >= ?")
            params.append(start_date.date())
        if end_date:
            conditions.append("DATE(timestamp) <= ?")
            params.append(end_date.date())
        if channel_type:
            conditions.append("channel_type = ?")
            params.append(channel_type)
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            SELECT
                DATE(timestamp) as date,
                channel_type,
                SUM(revenue) as total_revenue,
                COUNT(*) as order_count,
                COUNT(DISTINCT customer_id) as unique_customers
            FROM orders
            {where_clause}
            GROUP BY DATE(timestamp), channel_type
            ORDER BY date ASC
        """
        
        return self.storage.execute_query(query, params if params else None)
    
    def channel_comparison(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Compare performance across channels.
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            
        Returns:
            List of dictionaries with channel comparison metrics
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            SELECT
                channel_type,
                COUNT(DISTINCT channel_id) as channel_count,
                SUM(revenue) as total_revenue,
                COUNT(*) as total_orders,
                AVG(revenue) as avg_order_value,
                COUNT(DISTINCT customer_id) as unique_customers,
                COUNT(DISTINCT product_id) as unique_products
            FROM orders
            {where_clause}
            GROUP BY channel_type
            ORDER BY total_revenue DESC
        """
        
        return self.storage.execute_query(query, params if params else None)
    
    def get_metrics_summary(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get overall metrics summary.
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            
        Returns:
            Dictionary with overall metrics
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            SELECT
                SUM(revenue) as total_revenue,
                COUNT(*) as total_orders,
                SUM(quantity) as total_quantity,
                AVG(revenue) as avg_order_value,
                COUNT(DISTINCT customer_id) as unique_customers,
                COUNT(DISTINCT product_id) as unique_products,
                COUNT(DISTINCT channel_id) as unique_channels,
                MIN(timestamp) as first_order_date,
                MAX(timestamp) as last_order_date
            FROM orders
            {where_clause}
        """
        
        results = self.storage.execute_query(query, params if params else None)
        return results[0] if results else {}
    
    def get_daily_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get pre-computed daily metrics (from daily_metrics table).
        
        Args:
            start_date: Start date filter
            end_date: End date filter
            channel_type: Filter by channel type
            
        Returns:
            List of daily metric records
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("metric_date >= ?")
            params.append(start_date.date())
        if end_date:
            conditions.append("metric_date <= ?")
            params.append(end_date.date())
        if channel_type:
            conditions.append("channel_type = ?")
            params.append(channel_type)
        
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        
        query = f"""
            SELECT *
            FROM daily_metrics
            {where_clause}
            ORDER BY metric_date ASC, channel_type ASC
        """
        
        return self.storage.execute_query(query, params if params else None)


