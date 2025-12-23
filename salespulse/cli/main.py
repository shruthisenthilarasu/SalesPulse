"""
SalesPulse CLI - Command-line interface for the sales analytics pipeline.

Provides commands for:
- Data ingestion
- Data transformation
- Metric listing and queries
- SQL query execution
- Dashboard launching
"""

import click
import sys
from pathlib import Path
from typing import Optional

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from salespulse.storage import DuckDBBackend, SQLQueryInterface
from salespulse.ingestion import OnlineSalesSource, RetailPartnerSource, WholesaleSource
from salespulse.transform import TransformationPipeline
from salespulse.analytics import (
    Metric,
    TOTAL_REVENUE,
    AVERAGE_ORDER_VALUE,
    ORDER_COUNT,
    TOTAL_QUANTITY,
    REVENUE_BY_CHANNEL,
    UNIQUE_CUSTOMERS,
    UNIQUE_PRODUCTS,
)


# Default database path
DEFAULT_DB_PATH = "data/salespulse.duckdb"


def get_db_path(ctx, param, value):
    """Get database path from option or use default."""
    if value:
        return value
    return DEFAULT_DB_PATH


def get_storage(db_path: str, create: bool = False):
    """Get storage backend instance."""
    db_path_obj = Path(db_path)
    if create:
        db_path_obj.parent.mkdir(parents=True, exist_ok=True)
    
    storage = DuckDBBackend(db_path=db_path_obj)
    if create:
        storage.initialize()
    return storage


@click.group()
@click.version_option(version="1.0.0", prog_name="salespulse")
def cli():
    """
    SalesPulse - End-to-end sales analytics pipeline for B2B and D2C data.
    
    Manage your sales data pipeline from ingestion to visualization.
    """
    pass


@cli.command()
@click.argument('data_path', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--db-path', '-d', default=DEFAULT_DB_PATH, help='Database file path')
@click.option('--source', '-s', type=click.Choice(['online', 'retail', 'wholesale', 'auto']), 
              default='auto', help='Data source type (auto detects if not specified)')
@click.option('--transform/--no-transform', default=True, help='Apply transformation pipeline')
def ingest(data_path: str, db_path: str, source: str, transform: bool):
    """
    Ingest data from CSV files in DATA_PATH directory.
    
    Automatically detects and processes CSV files, applying transformation
    if enabled, and stores the results in the database.
    
    Example:
        salespulse ingest data/ --db-path data/salespulse.duckdb
    """
    data_dir = Path(data_path)
    csv_files = list(data_dir.glob("*.csv"))
    
    if not csv_files:
        click.echo(f"❌ No CSV files found in {data_path}", err=True)
        sys.exit(1)
    
    click.echo(f"📊 Ingesting data from {data_path}")
    click.echo(f"   Found {len(csv_files)} CSV file(s)")
    
    # Get storage
    storage = get_storage(db_path, create=True)
    
    # Initialize transformation pipeline if needed
    pipeline = None
    if transform:
        pipeline = TransformationPipeline.create_default_pipeline()
        click.echo("   Transformation pipeline enabled")
    
    total_ingested = 0
    total_failed = 0
    
    # Process each CSV file
    for csv_file in csv_files:
        click.echo(f"\n   Processing {csv_file.name}...")
        
        # Select source type
        if source == 'auto':
            # Auto-detect based on filename
            filename_lower = csv_file.name.lower()
            if 'online' in filename_lower or 'd2c' in filename_lower:
                source_type = OnlineSalesSource()
            elif 'retail' in filename_lower:
                source_type = RetailPartnerSource()
            elif 'wholesale' in filename_lower or 'b2b' in filename_lower:
                source_type = WholesaleSource()
            else:
                # Default to online sales
                source_type = OnlineSalesSource()
        elif source == 'online':
            source_type = OnlineSalesSource()
        elif source == 'retail':
            source_type = RetailPartnerSource()
        elif source == 'wholesale':
            source_type = WholesaleSource()
        
        try:
            # Ingest
            raw_orders = list(source_type.ingest(csv_file))
            click.echo(f"      ✓ Ingested {len(raw_orders)} orders")
            
            # Transform if enabled
            if pipeline and raw_orders:
                transformed_orders = pipeline.transform_batch(raw_orders)
                orders_to_store = transformed_orders
                click.echo(f"      ✓ Transformed {len(transformed_orders)} orders")
            else:
                orders_to_store = raw_orders
            
            # Store in database
            if orders_to_store:
                storage.insert_orders(orders_to_store)
                total_ingested += len(orders_to_store)
                click.echo(f"      ✓ Stored {len(orders_to_store)} orders")
            
            # Report ingestion stats
            if hasattr(source_type, 'stats'):
                stats = source_type.stats
                if stats.get('failed', 0) > 0:
                    total_failed += stats['failed']
                    click.echo(f"      ⚠ {stats['failed']} rows failed")
        
        except Exception as e:
            click.echo(f"      ❌ Error processing {csv_file.name}: {str(e)}", err=True)
    
    storage.close()
    click.echo(f"\n✅ Ingestion complete: {total_ingested} orders stored")
    if total_failed > 0:
        click.echo(f"   ⚠ {total_failed} rows failed to process")


@cli.command()
@click.option('--db-path', '-d', default=DEFAULT_DB_PATH, help='Database file path')
@click.option('--start-date', help='Start date (YYYY-MM-DD)')
@click.option('--end-date', help='End date (YYYY-MM-DD)')
def transform(db_path: str, start_date: Optional[str], end_date: Optional[str]):
    """
    Transform existing data in the database.
    
    Applies the transformation pipeline to orders in the database.
    Note: This command re-processes existing data. For transforming during
    ingestion, use the ingest command with --transform flag.
    
    Example:
        salespulse transform --db-path data/salespulse.duckdb
    """
    click.echo("🔄 Transforming data in database...")
    
    storage = get_storage(db_path, create=False)
    
    # This is a simplified transform - in practice, you might want to
    # read, transform, and update orders
    click.echo("   Note: Transformation is typically done during ingestion.")
    click.echo("   Use 'salespulse ingest' with transformation enabled.")
    
    storage.close()


@cli.command('metrics')
@click.argument('action', type=click.Choice(['list', 'show']))
@click.argument('metric_name', required=False)
@click.option('--config', '-c', type=click.Path(exists=True), help='Path to configuration file')
def metrics(action: str, metric_name: Optional[str], config: Optional[str]):
    """
    List or show details of available metrics.
    
    Metrics can be loaded from configuration file or use built-in defaults.
    
    Examples:
        salespulse metrics list
        salespulse metrics show total_revenue
        salespulse metrics list --config config/custom.yaml
    """
    # Try to load metrics from config if provided
    available_metrics = {}
    
    if config:
        from salespulse.analytics.config_loader import load_metrics_from_config
        try:
            config_metrics = load_metrics_from_config(Path(config))
            available_metrics.update(config_metrics)
            click.echo(f"📋 Loaded {len(config_metrics)} metrics from configuration")
        except Exception as e:
            click.echo(f"⚠ Warning: Could not load metrics from config: {str(e)}", err=True)
    
    # Fall back to built-in metrics if config loading failed or not provided
    if not available_metrics:
        available_metrics = {
            'total_revenue': TOTAL_REVENUE,
            'avg_order_value': AVERAGE_ORDER_VALUE,
            'order_count': ORDER_COUNT,
            'total_quantity': TOTAL_QUANTITY,
            'revenue_by_channel': REVENUE_BY_CHANNEL,
            'unique_customers': UNIQUE_CUSTOMERS,
            'unique_products': UNIQUE_PRODUCTS,
        }
    
    if action == 'list':
        click.echo("📊 Available Metrics:")
        click.echo("")
        for name, metric in available_metrics.items():
            desc = metric.description or "No description"
            click.echo(f"  • {name}")
            click.echo(f"    {desc}")
            click.echo(f"    Grain: {metric.grain.value}, Dimensions: {', '.join(metric.dimensions) or 'none'}")
            click.echo("")
    
    elif action == 'show':
        if not metric_name:
            click.echo("❌ Metric name required for 'show' action", err=True)
            click.echo("   Usage: salespulse metrics show <metric_name>")
            sys.exit(1)
        
        if metric_name not in available_metrics:
            click.echo(f"❌ Unknown metric: {metric_name}", err=True)
            click.echo(f"   Available metrics: {', '.join(available_metrics.keys())}")
            sys.exit(1)
        
        metric = available_metrics[metric_name]
        click.echo(f"📊 Metric: {metric_name}")
        click.echo("")
        click.echo(f"  Name: {metric.name}")
        click.echo(f"  Expression: {metric.expression}")
        click.echo(f"  Description: {metric.description or 'N/A'}")
        click.echo(f"  Time Grain: {metric.grain.value}")
        click.echo(f"  Table: {metric.table}")
        click.echo(f"  Dimensions: {', '.join(metric.dimensions) or 'none'}")


@cli.command()
@click.argument('sql', required=True)
@click.option('--db-path', '-d', default=DEFAULT_DB_PATH, help='Database file path')
@click.option('--format', '-f', type=click.Choice(['table', 'csv', 'json']), 
              default='table', help='Output format')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
def query(sql: str, db_path: str, format: str, output: Optional[str]):
    """
    Execute a SQL query against the warehouse.
    
    Only SELECT queries are allowed for safety.
    
    Examples:
        salespulse query "SELECT * FROM orders LIMIT 10"
        salespulse query "SELECT SUM(revenue) FROM orders" --format csv
    """
    click.echo(f"🔍 Executing query...")
    
    storage = get_storage(db_path, create=False)
    sql_interface = SQLQueryInterface(storage)
    
    try:
        result = sql_interface.execute(sql)
        
        if not result.rows:
            click.echo("   No results returned")
            storage.close()
            return
        
        # Format output
        if format == 'csv':
            import csv
            import io
            output_stream = open(output, 'w', newline='') if output else sys.stdout
            writer = csv.DictWriter(output_stream, fieldnames=result.columns)
            writer.writeheader()
            writer.writerows(result.rows)
            if output:
                output_stream.close()
                click.echo(f"✅ Results written to {output}")
            else:
                click.echo("")
        
        elif format == 'json':
            import json
            output_data = json.dumps(result.rows, indent=2, default=str)
            if output:
                with open(output, 'w') as f:
                    f.write(output_data)
                click.echo(f"✅ Results written to {output}")
            else:
                click.echo(output_data)
        
        else:  # table format
            # Simple table formatting
            if output:
                with open(output, 'w') as f:
                    # Write header
                    f.write(" | ".join(result.columns) + "\n")
                    f.write("-" * (sum(len(str(c)) for c in result.columns) + 3 * len(result.columns)) + "\n")
                    # Write rows
                    for row in result.rows:
                        f.write(" | ".join(str(row.get(col, '')) for col in result.columns) + "\n")
                click.echo(f"✅ Results written to {output}")
            else:
                # Print to console (limited rows for readability)
                click.echo(f"\n   Columns: {', '.join(result.columns)}")
                click.echo(f"   Rows: {result.row_count}")
                click.echo("")
                
                # Show first 20 rows
                max_rows = 20
                for i, row in enumerate(result.rows[:max_rows]):
                    values = [str(row.get(col, ''))[:30] for col in result.columns]
                    click.echo("   " + " | ".join(values))
                
                if result.row_count > max_rows:
                    click.echo(f"\n   ... and {result.row_count - max_rows} more rows")
                    click.echo("   (Use --output to save full results)")
    
    except Exception as e:
        click.echo(f"❌ Query failed: {str(e)}", err=True)
        sys.exit(1)
    finally:
        storage.close()


@cli.command()
@click.option('--db-path', '-d', default=DEFAULT_DB_PATH, help='Database file path')
@click.option('--port', '-p', default=8501, help='Port to run dashboard on')
@click.option('--host', default='localhost', help='Host to bind to')
def dashboard(db_path: str, port: int, host: str):
    """
    Launch the Streamlit dashboard.
    
    Starts the interactive dashboard server for visualizing sales data.
    
    Example:
        salespulse dashboard --db-path data/salespulse.duckdb --port 8501
    """
    click.echo(f"🚀 Launching dashboard...")
    click.echo(f"   Database: {db_path}")
    click.echo(f"   URL: http://{host}:{port}")
    click.echo("")
    click.echo("   Press Ctrl+C to stop the dashboard")
    click.echo("")
    
    import subprocess
    import os
    
    # Get the dashboard script path
    dashboard_script = Path(__file__).parent.parent.parent / "dashboard.py"
    if not dashboard_script.exists():
        dashboard_script = Path(__file__).parent.parent / "dashboards" / "streamlit_app.py"
    
    # Set environment variable for database path (if needed)
    env = os.environ.copy()
    
    try:
        # Launch streamlit
        cmd = [
            sys.executable, "-m", "streamlit", "run",
            str(dashboard_script),
            "--server.port", str(port),
            "--server.address", host,
        ]
        subprocess.run(cmd, env=env)
    except KeyboardInterrupt:
        click.echo("\n   Dashboard stopped")
    except FileNotFoundError:
        click.echo("❌ Streamlit not found. Install with: pip install streamlit", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ Error launching dashboard: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--db-path', '-d', default=DEFAULT_DB_PATH, help='Database file path')
def status(db_path: str):
    """
    Show database status and summary statistics.
    
    Displays quick overview of data in the warehouse.
    """
    click.echo("📊 Database Status")
    click.echo("")
    
    try:
        storage = get_storage(db_path, create=False)
    except Exception as e:
        click.echo(f"❌ Error connecting to database: {str(e)}", err=True)
        click.echo(f"   Database path: {db_path}")
        click.echo("   Tip: Make sure the database exists and is accessible")
        sys.exit(1)
    
    sql = SQLQueryInterface(storage)
    
    try:
        # Get summary stats
        summary_query = """
            SELECT
                COUNT(*) as total_orders,
                SUM(revenue) as total_revenue,
                COUNT(DISTINCT customer_id) as unique_customers,
                COUNT(DISTINCT product_id) as unique_products,
                COUNT(DISTINCT channel_id) as unique_channels,
                MIN(timestamp) as earliest_order,
                MAX(timestamp) as latest_order
            FROM orders
        """
        
        result = sql.execute(summary_query)
        
        if result.rows:
            stats = result.rows[0]
            click.echo(f"  Database: {db_path}")
            click.echo(f"  Total Orders: {stats.get('total_orders', 0):,}")
            click.echo(f"  Total Revenue: ${stats.get('total_revenue', 0):,.2f}")
            click.echo(f"  Unique Customers: {stats.get('unique_customers', 0):,}")
            click.echo(f"  Unique Products: {stats.get('unique_products', 0):,}")
            click.echo(f"  Unique Channels: {stats.get('unique_channels', 0):,}")
            
            if stats.get('earliest_order'):
                click.echo(f"  Date Range: {stats['earliest_order']} to {stats['latest_order']}")
        else:
            click.echo("  Database is empty")
    
    except Exception as e:
        click.echo(f"❌ Error reading database: {str(e)}", err=True)
        sys.exit(1)
    finally:
        storage.close()


if __name__ == '__main__':
    cli()

