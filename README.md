# SalesPulse: End-to-End Sales Analytics Pipeline

**SalesPulse** is a production-ready, modular analytics pipeline designed for processing and analyzing B2B and D2C sales data. Built with Python and DuckDB, it provides a complete solution from data ingestion to interactive dashboards, with a focus on correctness, clarity, and maintainability.

![SalesPulse Architecture](docs/images/architecture-overview.png) <!-- Screenshot placeholder: Architecture diagram showing data flow -->

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Data Flow](#data-flow)
- [Core Components](#core-components)
- [Metric Definitions](#metric-definitions)
- [Design Tradeoffs](#design-tradeoffs)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Example Commands](#example-commands)
- [Sample SQL Queries](#sample-sql-queries)
- [Development](#development)

---

## Overview

SalesPulse solves the common challenge of unifying and analyzing sales data from multiple sources (online sales, retail partners, wholesale) into actionable insights. It provides:

- **Unified Data Model**: Single source of truth for B2B and D2C sales
- **Declarative Metrics**: BI-style metric definitions with automatic SQL generation
- **Time-Based Analytics**: Built-in support for period-over-period comparisons (WoW, MoM, QoQ, YoY)
- **Direct SQL Access**: First-class SQL query interface for ad-hoc analysis
- **Interactive Dashboards**: Real-time visualizations with Streamlit
- **CLI Interface**: Production-ready command-line tool for all operations

### Key Features

✅ **Modular Architecture** - Clean separation of concerns across ingestion, transformation, storage, analytics, and dashboards  
✅ **B2B & D2C Support** - Handles both business-to-business and direct-to-consumer sales data  
✅ **Type-Safe Models** - Core data models with validation and business rules  
✅ **Extensible Design** - Easy to add new data sources, transformations, and analytics  
✅ **Production-Ready CLI** - Comprehensive command-line interface for all operations  
✅ **Comprehensive Testing** - 84+ unit tests focusing on correctness and edge cases  
✅ **YAML Configuration** - Runtime customization without code changes  

---

## Architecture

SalesPulse follows a **layered, modular architecture** where each component has a single, well-defined responsibility:

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLI Layer                                │
│  (salespulse ingest, transform, metrics, query, dashboard)      │
└───────────────────────┬─────────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼──────┐  ┌─────▼──────┐  ┌────▼─────────┐
│  Ingestion   │  │ Transform  │  │   Storage    │
│   Module     │─▶│  Pipeline  │─▶│   Backend    │
└──────────────┘  └────────────┘  └──────┬───────┘
                                          │
                ┌─────────────────────────┼─────────────────────────┐
                │                         │                         │
        ┌───────▼────────┐       ┌────────▼──────┐       ┌─────────▼────────┐
        │   Analytics    │       │   SQL Query   │       │    Dashboards    │
        │   Module       │       │   Interface   │       │    (Streamlit)   │
        │                │       │               │       │                  │
        │ • Metrics      │       │ • Direct SQL  │       │ • KPI Summary    │
        │ • Aggregations │       │ • Validation  │       │ • Trend Charts   │
        │ • Forecasting  │       │ • Examples    │       │ • Channel Break  │
        └────────────────┘       └───────────────┘       └──────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Key Classes |
|-----------|---------------|-------------|
| **Models** | Core data structures and validation | `Order`, `Customer`, `Product`, `Channel` |
| **Ingestion** | Read and parse data from sources | `OnlineSalesSource`, `RetailPartnerSource`, `WholesaleSource` |
| **Transform** | Clean, normalize, and deduplicate | `TransformationPipeline`, `TimestampNormalizer`, `CurrencyNormalizer`, `Deduplicator` |
| **Storage** | Persist data and execute queries | `DuckDBBackend`, `SQLQueryInterface` |
| **Analytics** | Compute metrics and aggregations | `Metric`, `TimeAggregator`, `RevenueForecaster` |
| **Dashboards** | Visualize data interactively | `streamlit_app.py` |
| **CLI** | Command-line interface | `salespulse` command |

---

## Data Flow

The complete data journey through SalesPulse:

```
┌──────────────────────────────────────────────────────────────────────────┐
│ 1. INGESTION                                                             │
│    ┌────────────┐    ┌────────────┐    ┌────────────┐                  │
│    │ Online CSV │    │ Retail CSV │    │Wholesale CSV│                  │
│    └─────┬──────┘    └─────┬──────┘    └─────┬──────┘                  │
│          │                 │                  │                          │
│          └─────────────────┼──────────────────┘                          │
│                            │                                             │
│                    ┌───────▼────────┐                                    │
│                    │ DataSource     │  Parses CSV, handles column        │
│                    │ (with stats)   │  variations, error tracking        │
│                    └───────┬────────┘                                    │
│                            │                                             │
└────────────────────────────┼─────────────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────────────┐
│ 2. TRANSFORMATION                                                         │
│                            │                                             │
│                    ┌───────▼────────┐                                    │
│                    │ Transformation │                                    │
│                    │    Pipeline    │                                    │
│                    └───────┬────────┘                                    │
│                            │                                             │
│        ┌───────────────────┼───────────────────┐                         │
│        │                   │                   │                         │
│  ┌─────▼──────┐    ┌──────▼──────┐    ┌──────▼──────┐                  │
│  │ Timestamp  │    │  Currency   │    │  Dedupe     │                  │
│  │ Normalizer │    │  Normalizer │    │  (optional) │                  │
│  └────────────┘    └─────────────┘    └─────────────┘                  │
│        │                   │                   │                         │
│        └───────────────────┼───────────────────┘                         │
│                            │                                             │
│                    ┌───────▼────────┐                                    │
│                    │ Validated      │                                    │
│                    │ Order Objects  │                                    │
│                    └───────┬────────┘                                    │
│                            │                                             │
└────────────────────────────┼─────────────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────────────┐
│ 3. STORAGE                                                                │
│                            │                                             │
│                    ┌───────▼────────┐                                    │
│                    │ DuckDBBackend  │                                    │
│                    │                │                                    │
│                    │ • orders       │                                    │
│                    │ • customers    │                                    │
│                    │ • products     │                                    │
│                    │ • channels     │                                    │
│                    └───────┬────────┘                                    │
│                            │                                             │
└────────────────────────────┼─────────────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼────────┐  ┌────────▼────────┐  ┌───────▼────────┐
│   Analytics    │  │  SQL Interface  │  │   Dashboard    │
│   Module       │  │                 │  │                │
│                │  │ • Direct SQL    │  │ • Streamlit UI │
│ • Metrics      │  │ • Validation    │  │ • Charts       │
│ • Aggregations │  │ • Examples      │  │ • Real-time    │
│ • Forecasting  │  │                 │  │                │
└────────────────┘  └─────────────────┘  └────────────────┘
```

### Data Transformation Pipeline

The transformation pipeline applies a series of normalizers in sequence:

1. **Timestamp Normalizer**: Converts all timestamps to UTC, handles timezone-aware/naive timestamps
2. **Currency Normalizer**: Rounds to 2 decimal places, validates ranges
3. **Product Name Normalizer**: Standardizes product IDs, applies mappings, removes special characters
4. **Channel Label Normalizer**: Normalizes channel names (e.g., "online" → "ONLINE")
5. **Deduplicator** (optional): Removes duplicate orders based on configurable strategy

Each transformer can log quality issues with severity levels (INFO, WARNING, ERROR).

---

## Core Components

### 1. Data Models

Core dataclasses with validation and business rules:

```python
from salespulse.models import Order, Customer, Product, Channel, ChannelType
from datetime import datetime

# Example: Creating a validated order
order = Order(
    order_id="ORD-001",
    customer_id="CUST-001",
    product_id="PROD-001",
    channel_id="CH-001",
    timestamp=datetime(2024, 1, 15, 12, 0, 0),
    revenue=299.99,
    quantity=2,
    channel_type=ChannelType.D2C
)

# Validation enforced:
# - revenue >= 0
# - quantity > 0
# - timestamp not in future
# - Required fields present
```

**Key Design Decision**: Strict validation at model creation prevents invalid data from entering the pipeline, catching errors early.

### 2. Ingestion Sources

Multiple source types handle different CSV formats:

- **OnlineSalesSource**: Direct-to-consumer online sales
- **RetailPartnerSource**: Retail partner data (may have missing fields)
- **WholesaleSource**: B2B wholesale transactions

All sources:
- Handle column name variations (e.g., "order_id", "orderid", "order_number")
- Parse currency with commas and dollar signs
- Track ingestion statistics (successful, failed, skipped)
- Log errors with row numbers for debugging

### 3. Transformation Pipeline

Modular pipeline with pluggable transformers:

```python
from salespulse.transform import TransformationPipeline

pipeline = TransformationPipeline.create_default_pipeline(
    dedupe=True,
    product_mapping={"OLD-ID": "NEW-ID"},
    channel_mapping={"web": "ONLINE"}
)

transformed_orders = pipeline.transform_batch(orders)
quality_report = pipeline.get_quality_report()
```

### 4. Storage Backend

DuckDB-based storage with SQL interface:

**Why DuckDB?**
- ✅ Fast analytical queries
- ✅ Single-file database (easy backup/deployment)
- ✅ Zero-configuration (no server needed)
- ✅ SQL-compliant
- ✅ Handles large datasets efficiently

**Schema**:
```sql
-- Core tables
orders (order_id, customer_id, product_id, channel_id, timestamp, revenue, quantity, ...)
customers (customer_id, name, email, customer_type, ...)
products (product_id, name, sku, price, ...)
channels (channel_id, name, channel_type, ...)

-- Computed tables (materialized views)
daily_metrics (date, metric_name, metric_value, dimensions, ...)
```

### 5. Analytics Module

**Metric Abstraction**: Declarative metric definitions (BI-style)

```python
from salespulse.analytics import Metric, TimeGrain

metric = Metric(
    name="total_revenue",
    expression="SUM(revenue)",
    dimensions=["channel_id", "channel_type"],
    grain=TimeGrain.DAILY,
    description="Total revenue across all orders"
)

# Automatically generates SQL:
sql = metric.to_sql(
    dimensions=["channel_id"],
    start_date="2024-01-01",
    end_date="2024-01-31"
)
```

**Time Aggregator**: Period-over-period comparisons

```python
from salespulse.analytics import TimeAggregator

aggregator = TimeAggregator(storage)

# Week-over-week comparison
comparisons = aggregator.week_over_week(
    metric=TOTAL_REVENUE,
    reference_date=datetime(2024, 1, 15)
)

for comp in comparisons:
    print(f"Current: ${comp.current_period.metric_value:,.2f}")
    print(f"Previous: ${comp.previous_period.metric_value:,.2f}")
    print(f"Change: {comp.percentage_change:.1f}%")
```

**Forecasting**: Simple statistical methods (SMA, EMA, Linear Regression)

```python
from salespulse.analytics import RevenueForecaster

forecaster = RevenueForecaster(aggregator)

forecast = forecaster.forecast_simple_moving_average(
    metric=TOTAL_REVENUE,
    periods_ahead=7,
    window_size=14,
    confidence_level=0.8
)
```

---

## Metric Definitions

SalesPulse uses a **declarative metric system** inspired by modern BI tools. Metrics are defined once and can be computed with different time grains and dimensions.

### Predefined Metrics

| Metric | Expression | Dimensions | Time Grain |
|--------|-----------|------------|------------|
| `total_revenue` | `SUM(revenue)` | channel_id, channel_type, product_id, customer_id | Daily |
| `avg_order_value` | `AVG(revenue)` | channel_id, channel_type, product_id | Daily |
| `order_count` | `COUNT(*)` | channel_id, channel_type, product_id, customer_id | Daily |
| `total_quantity` | `SUM(quantity)` | channel_id, channel_type, product_id | Daily |
| `revenue_by_channel` | `SUM(revenue)` | channel_id, channel_type | Daily |
| `unique_customers` | `COUNT(DISTINCT customer_id)` | channel_id, channel_type | Daily |
| `unique_products` | `COUNT(DISTINCT product_id)` | channel_id, channel_type | Daily |
| `customer_order_rate` | `COUNT(*) / COUNT(DISTINCT customer_id)` | channel_id, channel_type | Daily |
| `conversion_rate` | Custom expression | channel_id, channel_type | Daily |

### Creating Custom Metrics

```python
from salespulse.analytics import Metric, TimeGrain

# Revenue per customer
revenue_per_customer = Metric(
    name="revenue_per_customer",
    expression="SUM(revenue) / COUNT(DISTINCT customer_id)",
    dimensions=["channel_id"],
    grain=TimeGrain.WEEKLY,
    description="Average revenue per unique customer"
)

# High-value order percentage
high_value_pct = Metric(
    name="high_value_order_pct",
    expression="SUM(CASE WHEN revenue > 500 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)",
    dimensions=["channel_type"],
    grain=TimeGrain.MONTHLY,
    description="Percentage of orders over $500"
)
```

### Metric Configuration (YAML)

Metrics can also be defined in `config/salespulse.yaml`:

```yaml
metrics:
  total_revenue:
    name: total_revenue
    expression: SUM(revenue)
    description: Total revenue across all orders
    dimensions:
      - channel_id
      - channel_type
      - product_id
    grain: daily
    table: orders
```

This allows **runtime customization without code changes**.

---

## Design Tradeoffs

SalesPulse makes several key design decisions with clear tradeoffs:

### 1. DuckDB vs PostgreSQL/MySQL

**Choice**: DuckDB for analytical workload  
**Tradeoff**:
- ✅ **Pros**: Zero-configuration, single-file deployment, fast analytical queries, no server
- ❌ **Cons**: No concurrent writes, no network access, limited for high-throughput OLTP

**Rationale**: Sales analytics is primarily read-heavy with batch updates, making DuckDB ideal for this use case.

### 2. Strict Validation vs Flexible Ingestion

**Choice**: Strict validation at model creation  
**Tradeoff**:
- ✅ **Pros**: Data quality enforced early, prevents downstream errors, clear error messages
- ❌ **Cons**: Less flexible for "dirty" data sources, requires data cleaning before ingestion

**Rationale**: Better to fail fast with clear errors than silently corrupt data downstream.

### 3. Declarative Metrics vs Hardcoded Queries

**Choice**: Declarative metric system with SQL generation  
**Tradeoff**:
- ✅ **Pros**: Reusable, consistent, easy to test, supports multiple time grains
- ❌ **Cons**: Slightly more complex for one-off queries, SQL generation overhead

**Rationale**: Most analytics queries follow patterns; declarative approach scales better than ad-hoc SQL.

### 4. Simple Forecasting vs ML Models

**Choice**: Statistical methods (SMA, EMA, Linear Regression)  
**Tradeoff**:
- ✅ **Pros**: Interpretable, fast, no training data required, confidence bounds
- ❌ **Cons**: Less accurate than ML models, limited to linear trends

**Rationale**: For short-term forecasting, simple methods with confidence bounds are more practical than complex ML models that require maintenance.

### 5. Streamlit vs Custom Frontend

**Choice**: Streamlit for dashboards  
**Tradeoff**:
- ✅ **Pros**: Rapid development, Python-native, no frontend expertise needed
- ❌ **Cons**: Less customizable than React/Vue, limited interactivity

**Rationale**: Clarity > polish; Streamlit enables fast iteration and focuses on insights rather than UI complexity.

### 6. CLI vs Web UI Only

**Choice**: Comprehensive CLI interface  
**Tradeoff**:
- ✅ **Pros**: Scriptable, automatable, works in headless environments, easy to integrate
- ❌ **Cons**: Less user-friendly for non-technical users

**Rationale**: Power users and automation are first-class; web UI (dashboard) is for visualization.

### 7. In-Memory vs Persistent Transformations

**Choice**: In-memory transformation pipeline  
**Tradeoff**:
- ✅ **Pros**: Fast, no intermediate storage, simple to reason about
- ❌ **Cons**: Limited by RAM, cannot resume failed jobs

**Rationale**: For typical sales datasets, in-memory is sufficient; add persistence if needed for very large datasets.

---

## Installation

### Prerequisites

- Python 3.8+
- pip

### Install Dependencies

```bash
# Clone repository
git clone <repository-url>
cd SalesPulse

# Install dependencies
pip install -r requirements.txt
```

### Verify Installation

```bash
python3 -m pytest tests/ -v
```

---

## Quick Start

### 1. Ingest Data

```bash
# Ingest all CSV files from data directory
salespulse ingest data/

# Check what was ingested
salespulse status
```

### 2. Query Data

```bash
# Execute SQL query
salespulse query "SELECT channel_type, SUM(revenue) as total FROM orders GROUP BY channel_type"

# List available metrics
salespulse metrics list

# Show metric details
salespulse metrics show total_revenue
```

### 3. View Dashboard

```bash
# Launch Streamlit dashboard
salespulse dashboard

# Or directly
streamlit run dashboard.py
```

Then open http://localhost:8501 in your browser.

![Dashboard Screenshot](docs/images/dashboard-screenshot.png) <!-- Screenshot placeholder: Dashboard showing KPIs, trends, channel breakdown -->

---

## Example Commands

### Ingestion

```bash
# Ingest with custom database path
salespulse ingest data/ --db-path /path/to/database.duckdb

# Ingest specific source type
salespulse ingest data/ --source wholesale

# Ingest without transformation (raw data only)
salespulse ingest data/ --no-transform
```

### Transformation

```bash
# Transform existing data (if needed)
salespulse transform --db-path data/salespulse.duckdb
```

### Metrics

```bash
# List all available metrics
salespulse metrics list

# Show metric definition and example SQL
salespulse metrics show total_revenue

# Show metric with dimensions
salespulse metrics show revenue_by_channel
```

### Query

```bash
# Simple query
salespulse query "SELECT COUNT(*) FROM orders"

# Query with date filter
salespulse query "SELECT DATE(timestamp) as date, SUM(revenue) as revenue FROM orders WHERE timestamp >= '2024-01-01' GROUP BY DATE(timestamp) ORDER BY date"

# Save query results to file
salespulse query "SELECT * FROM orders" --output results.csv
```

### Dashboard

```bash
# Launch dashboard with custom database
salespulse dashboard --db-path data/custom.duckdb

# Launch with in-memory database (for testing)
salespulse dashboard --in-memory
```

### Status

```bash
# Check database status
salespulse status

# Custom database path
salespulse status --db-path data/custom.duckdb
```

---

## Sample SQL Queries

SalesPulse provides direct SQL access via `SQLQueryInterface`. Here are example queries for common analytical tasks:

### 1. B2B vs D2C Performance

```sql
SELECT 
    channel_type,
    COUNT(*) as order_count,
    SUM(revenue) as total_revenue,
    AVG(revenue) as avg_order_value,
    SUM(quantity) as total_quantity
FROM orders
WHERE timestamp >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY channel_type
ORDER BY total_revenue DESC;
```

### 2. Top Products by Revenue

```sql
SELECT 
    p.name as product_name,
    COUNT(o.order_id) as order_count,
    SUM(o.revenue) as total_revenue,
    SUM(o.quantity) as total_quantity
FROM orders o
JOIN products p ON o.product_id = p.product_id
WHERE o.timestamp >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY p.product_id, p.name
ORDER BY total_revenue DESC
LIMIT 10;
```

### 3. Revenue Trends Over Time

```sql
SELECT 
    DATE_TRUNC('week', timestamp) as week,
    SUM(revenue) as weekly_revenue,
    COUNT(*) as order_count,
    AVG(revenue) as avg_order_value
FROM orders
WHERE timestamp >= CURRENT_DATE - INTERVAL '12 weeks'
GROUP BY DATE_TRUNC('week', timestamp)
ORDER BY week;
```

### 4. Customer Lifetime Value

```sql
SELECT 
    c.customer_id,
    c.name,
    COUNT(DISTINCT o.order_id) as total_orders,
    SUM(o.revenue) as total_revenue,
    AVG(o.revenue) as avg_order_value,
    MIN(o.timestamp) as first_order_date,
    MAX(o.timestamp) as last_order_date,
    JULIAN(MAX(o.timestamp)) - JULIAN(MIN(o.timestamp)) as customer_lifetime_days
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.name
HAVING total_orders >= 3
ORDER BY total_revenue DESC;
```

### 5. Channel Breakdown with Growth

```sql
WITH monthly_revenue AS (
    SELECT 
        channel_id,
        DATE_TRUNC('month', timestamp) as month,
        SUM(revenue) as revenue
    FROM orders
    WHERE timestamp >= CURRENT_DATE - INTERVAL '6 months'
    GROUP BY channel_id, DATE_TRUNC('month', timestamp)
),
monthly_with_lag AS (
    SELECT 
        channel_id,
        month,
        revenue,
        LAG(revenue) OVER (PARTITION BY channel_id ORDER BY month) as prev_revenue
    FROM monthly_revenue
)
SELECT 
    mwl.channel_id,
    ch.name as channel_name,
    mwl.month,
    mwl.revenue,
    mwl.prev_revenue,
    CASE 
        WHEN mwl.prev_revenue > 0 
        THEN ((mwl.revenue - mwl.prev_revenue) / mwl.prev_revenue * 100)
        ELSE NULL
    END as growth_pct
FROM monthly_with_lag mwl
JOIN channels ch ON mwl.channel_id = ch.channel_id
ORDER BY mwl.channel_id, mwl.month;
```

### 6. Product Performance by Channel

```sql
SELECT 
    p.name as product_name,
    ch.channel_type,
    COUNT(o.order_id) as order_count,
    SUM(o.revenue) as total_revenue,
    SUM(o.quantity) as total_quantity,
    AVG(o.revenue) as avg_order_value
FROM orders o
JOIN products p ON o.product_id = p.product_id
JOIN channels ch ON o.channel_id = ch.channel_id
WHERE o.timestamp >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY p.product_id, p.name, ch.channel_type
ORDER BY total_revenue DESC;
```

### 7. Daily Active Customers

```sql
SELECT 
    DATE(timestamp) as date,
    COUNT(DISTINCT customer_id) as unique_customers,
    COUNT(*) as total_orders,
    SUM(revenue) as total_revenue
FROM orders
WHERE timestamp >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(timestamp)
ORDER BY date;
```

### 8. Orders Requiring Follow-up (High-Value B2B)

```sql
SELECT 
    o.order_id,
    o.timestamp,
    c.name as customer_name,
    c.email,
    o.revenue,
    p.name as product_name
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE o.channel_type = 'B2B'
  AND o.revenue >= 5000
  AND o.timestamp >= CURRENT_DATE - INTERVAL '7 days'
ORDER BY o.revenue DESC;
```

### Using SQL Interface in Python

```python
from salespulse.storage import DuckDBBackend, SQLQueryInterface

storage = DuckDBBackend(db_path="data/salespulse.duckdb")
sql = SQLQueryInterface(storage)

# Execute query
result = sql.execute("""
    SELECT channel_type, SUM(revenue) as total
    FROM orders
    GROUP BY channel_type
""")

# Access results
for row in result.rows:
    print(f"{row['channel_type']}: ${row['total']:,.2f}")
```

---

## Development

### Project Structure

```
SalesPulse/
├── salespulse/
│   ├── models/          # Core data models
│   ├── ingestion/       # Data ingestion sources
│   ├── transform/       # Transformation pipeline
│   ├── storage/         # Storage backend and SQL interface
│   ├── analytics/       # Metrics, aggregations, forecasting
│   ├── dashboards/      # Streamlit dashboard
│   ├── cli/             # Command-line interface
│   └── config.py        # Configuration management
├── data/                # Sample data files
├── tests/               # Comprehensive test suite (84+ tests)
├── examples/            # Example scripts
├── config/              # YAML configuration files
├── bin/                 # Executable scripts
└── README.md            # This file
```

### Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=salespulse --cov-report=html

# Run specific test file
pytest tests/test_metrics.py -v

# Run specific test
pytest tests/test_metrics.py::test_metric_calculation_correctness -v
```

### Adding a New Data Source

1. Create a new source class inheriting from `DataSource`:
```python
from salespulse.ingestion.base import DataSource

class CustomSource(DataSource):
    def __init__(self):
        super().__init__("custom_source")
    
    def ingest(self, file_path: Path) -> Iterator[Order]:
        # Implementation
        pass
```

2. Register in `salespulse/ingestion/__init__.py`

### Adding a New Metric

1. Define in code:
```python
from salespulse.analytics import Metric, TimeGrain

MY_METRIC = Metric(
    name="my_metric",
    expression="SUM(revenue) / COUNT(DISTINCT customer_id)",
    grain=TimeGrain.DAILY
)
```

2. Or add to `config/salespulse.yaml`:
```yaml
metrics:
  my_metric:
    name: my_metric
    expression: SUM(revenue) / COUNT(DISTINCT customer_id)
    grain: daily
```

### Code Style

- Follow PEP 8
- Use type hints
- Write docstrings for public functions/classes
- Add tests for new features

---

## Performance Considerations

### Query Optimization

- **Indexes**: DuckDB automatically creates indexes on primary keys and foreign keys
- **Aggregations**: Use appropriate time grains to avoid over-aggregation
- **Date Filtering**: Always filter by date range for large datasets

### Scaling

- **DuckDB Limits**: Handles datasets up to ~100GB efficiently
- **For Larger Datasets**: Consider PostgreSQL/ClickHouse with connection pooling
- **Batch Processing**: Process large CSV files in chunks if needed

---

## Troubleshooting

### Common Issues

**Issue**: "Database connection error"  
**Solution**: Ensure database file path is correct and writable

**Issue**: "No data in dashboard"  
**Solution**: Check date range filters and ensure data exists for that period

**Issue**: "Invalid metric definition"  
**Solution**: Verify SQL expression syntax and dimension names match schema

**Issue**: "Transformation pipeline errors"  
**Solution**: Check quality report for specific issues: `pipeline.get_quality_report()`

---

## License

[Specify license here]

## Contributing

[Contributing guidelines here]

## Contact

[Contact information here]

---

**Built with ❤️ for sales analytics**
