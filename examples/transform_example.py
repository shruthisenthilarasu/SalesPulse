"""
Example usage of SalesPulse transformation module.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.models import Order, ChannelType
from salespulse.ingestion import OnlineSalesSource
from salespulse.transform import TransformationPipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def main():
    """Demonstrate data transformation pipeline."""
    
    print("=" * 60)
    print("SalesPulse Transformation Example")
    print("=" * 60)
    
    # Step 1: Ingest some data
    print("\n1. Ingesting raw data...")
    print("-" * 60)
    source = OnlineSalesSource()
    data_file = Path("data/online_sales_sample.csv")
    
    if not data_file.exists():
        print(f"✗ Data file not found: {data_file}")
        print("Creating sample data...")
        return
    
    raw_orders = list(source.ingest(data_file))
    print(f"✓ Ingested {len(raw_orders)} raw orders")
    
    if raw_orders:
        sample_raw = raw_orders[0]
        print(f"\n  Sample raw order:")
        print(f"    Order ID: {sample_raw.order_id}")
        print(f"    Product ID: '{sample_raw.product_id}'")
        print(f"    Channel ID: '{sample_raw.channel_id}'")
        print(f"    Revenue: ${sample_raw.revenue}")
        print(f"    Timestamp: {sample_raw.timestamp}")
    
    # Step 2: Create transformation pipeline
    print("\n2. Creating transformation pipeline...")
    print("-" * 60)
    
    # Custom mappings
    product_mapping = {
        "PROD-101": "PROD-101-STD",
        "PROD-102": "PROD-102-STD",
    }
    
    channel_mapping = {
        "online": "ONLINE",
        "web": "ONLINE",
        "ecommerce": "ONLINE",
    }
    
    pipeline = TransformationPipeline.create_default_pipeline(
        dedupe=True,
        dedupe_key="order_id",
        product_mapping=product_mapping,
        channel_mapping=channel_mapping
    )
    
    print(f"✓ Pipeline created with {len(pipeline.transformers)} transformers:")
    for transformer in pipeline.transformers:
        print(f"    - {transformer.name}")
    
    # Step 3: Transform data
    print("\n3. Transforming data...")
    print("-" * 60)
    
    transformed_orders = pipeline.transform_batch(raw_orders)
    
    print(f"✓ Transformed {len(transformed_orders)} orders")
    print(f"  Input: {pipeline.pipeline_stats['total_input']}")
    print(f"  Output: {pipeline.pipeline_stats['total_output']}")
    print(f"  Filtered: {pipeline.pipeline_stats['total_filtered']}")
    stats = pipeline.get_pipeline_stats()
    efficiency = stats.get('pipeline_efficiency', 0.0)
    print(f"  Efficiency: {efficiency:.1%}")
    
    if transformed_orders:
        sample_transformed = transformed_orders[0]
        print(f"\n  Sample transformed order:")
        print(f"    Order ID: {sample_transformed.order_id}")
        print(f"    Product ID: '{sample_transformed.product_id}'")
        print(f"    Channel ID: '{sample_transformed.channel_id}'")
        print(f"    Revenue: ${sample_transformed.revenue:.2f}")
        print(f"    Timestamp: {sample_transformed.timestamp}")
        if sample_transformed.timestamp.tzinfo:
            print(f"    Timezone: {sample_transformed.timestamp.tzinfo}")
    
    # Step 4: Data quality report
    print("\n4. Data Quality Report")
    print("-" * 60)
    
    quality_report = pipeline.get_quality_report()
    
    print(f"Total issues: {quality_report['total_issues']}")
    print(f"\nBy severity:")
    for severity, count in quality_report['by_severity'].items():
        print(f"  {severity}: {count}")
    
    print(f"\nBy type:")
    for issue_type, count in quality_report['by_type'].items():
        print(f"  {issue_type}: {count}")
    
    # Show sample issues
    if quality_report['all_issues']:
        print(f"\nSample issues (first 5):")
        for issue in quality_report['all_issues'][:5]:
            print(f"  [{issue.severity.upper()}] {issue.issue_type}: {issue.message}")
            if issue.order_id:
                print(f"    Order: {issue.order_id}")
    
    # Step 5: Transformer-specific stats
    print("\n5. Transformer Statistics")
    print("-" * 60)
    
    pipeline_stats = pipeline.get_pipeline_stats()
    for transformer_stat in pipeline_stats['transformers']:
        print(f"\n{transformer_stat['transformer']}:")
        print(f"  Processed: {transformer_stat['processed']}")
        print(f"  Transformed: {transformer_stat['transformed']}")
        print(f"  Errors: {transformer_stat['errors']}")
        print(f"  Warnings: {transformer_stat['warnings']}")
        if 'duplicates_found' in transformer_stat:
            print(f"  Duplicates found: {transformer_stat['duplicates_found']}")
    
    print("\n" + "=" * 60)
    print("Transformation demonstration complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()

