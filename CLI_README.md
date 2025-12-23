# SalesPulse CLI

Command-line interface for the SalesPulse sales analytics pipeline.

## Installation

After installing dependencies:
```bash
pip install -r requirements.txt
```

## Usage

The CLI can be run in several ways:

1. **Using the bin script** (recommended):
   ```bash
   python3 bin/salespulse --help
   ```

2. **As a module**:
   ```bash
   python3 -m salespulse.cli.main --help
   ```

3. **After installation** (if set up with entry points):
   ```bash
   salespulse --help
   ```

## Commands

### `salespulse ingest <DATA_PATH>`

Ingest data from CSV files in a directory.

**Options:**
- `--db-path, -d`: Database file path (default: `data/salespulse.duckdb`)
- `--source, -s`: Data source type: `online`, `retail`, `wholesale`, or `auto` (default: `auto`)
- `--transform / --no-transform`: Apply transformation pipeline (default: enabled)

**Examples:**
```bash
# Ingest all CSV files from data directory
salespulse ingest data/

# Ingest with custom database path
salespulse ingest data/ --db-path /path/to/database.duckdb

# Ingest without transformation
salespulse ingest data/ --no-transform

# Specify source type
salespulse ingest data/ --source online
```

### `salespulse transform`

Transform existing data in the database.

**Options:**
- `--db-path, -d`: Database file path

**Note:** Transformation is typically done during ingestion. This command is provided for re-processing existing data.

### `salespulse metrics list`

List all available metrics.

**Example:**
```bash
salespulse metrics list
```

### `salespulse metrics show <METRIC_NAME>`

Show detailed information about a specific metric.

**Example:**
```bash
salespulse metrics show total_revenue
```

**Available metrics:**
- `total_revenue`
- `avg_order_value`
- `order_count`
- `total_quantity`
- `revenue_by_channel`
- `unique_customers`
- `unique_products`

### `salespulse query "<SQL>"`

Execute a SQL query against the warehouse.

**Options:**
- `--db-path, -d`: Database file path
- `--format, -f`: Output format: `table`, `csv`, or `json` (default: `table`)
- `--output, -o`: Output file path (optional)

**Examples:**
```bash
# Simple query
salespulse query "SELECT * FROM orders LIMIT 10"

# Query with output to file
salespulse query "SELECT SUM(revenue) FROM orders" --format csv --output results.csv

# JSON output
salespulse query "SELECT channel_type, SUM(revenue) as total FROM orders GROUP BY channel_type" --format json
```

**Safety:** Only SELECT queries are allowed. Write operations (INSERT, UPDATE, DELETE) are blocked.

### `salespulse dashboard`

Launch the Streamlit dashboard.

**Options:**
- `--db-path, -d`: Database file path
- `--port, -p`: Port to run dashboard on (default: 8501)
- `--host`: Host to bind to (default: localhost)

**Examples:**
```bash
# Launch dashboard with default settings
salespulse dashboard

# Custom port
salespulse dashboard --port 8080

# Custom database
salespulse dashboard --db-path /path/to/database.duckdb
```

### `salespulse status`

Show database status and summary statistics.

**Options:**
- `--db-path, -d`: Database file path

**Example:**
```bash
salespulse status
```

**Output includes:**
- Total orders
- Total revenue
- Unique customers, products, channels
- Date range of data

## Common Workflows

### Complete Pipeline

```bash
# 1. Ingest data
salespulse ingest data/

# 2. Check status
salespulse status

# 3. Query data
salespulse query "SELECT COUNT(*) FROM orders"

# 4. View metrics
salespulse metrics list

# 5. Launch dashboard
salespulse dashboard
```

### Data Exploration

```bash
# List available metrics
salespulse metrics list

# Get metric details
salespulse metrics show total_revenue

# Run custom queries
salespulse query "SELECT channel_type, SUM(revenue) FROM orders GROUP BY channel_type"

# Export results
salespulse query "SELECT * FROM orders" --format csv --output orders.csv
```

### Database Management

```bash
# Check database status
salespulse status --db-path data/salespulse.duckdb

# Ingest to specific database
salespulse ingest data/ --db-path data/my_database.duckdb

# Query specific database
salespulse query "SELECT COUNT(*) FROM orders" --db-path data/my_database.duckdb
```

## Configuration

Default database path: `data/salespulse.duckdb`

You can override this with the `--db-path` option on any command, or set the `SALESPULSE_DB_PATH` environment variable (if implemented).

## Error Handling

The CLI provides clear error messages:

- **File not found**: Check that file paths are correct
- **Database errors**: Ensure database exists and is accessible
- **Query errors**: Verify SQL syntax and table names
- **Missing dependencies**: Install required packages from `requirements.txt`

## Tips

1. **Use `--help`** on any command to see detailed usage:
   ```bash
   salespulse ingest --help
   ```

2. **Output formats**: Use `--format csv` or `--format json` for programmatic processing

3. **Database path**: Keep database path consistent across commands, or use a config file

4. **Transformation**: Enable transformation during ingestion for best results (default behavior)

5. **Dashboard**: Dashboard reads directly from the warehouse, so data updates are reflected immediately

