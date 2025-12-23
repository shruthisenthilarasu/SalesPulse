"""
Example usage of SalesPulse ingestion module.
"""

import logging
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from salespulse.ingestion import (
    OnlineSalesSource,
    RetailPartnerSource,
    WholesaleSource,
)
from salespulse.models import ChannelType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def main():
    """Demonstrate ingestion from different sources."""
    
    print("=" * 60)
    print("SalesPulse Ingestion Example")
    print("=" * 60)
    
    # Example 1: Online Sales (D2C)
    print("\n1. Ingesting Online Sales Data (D2C)")
    print("-" * 60)
    online_source = OnlineSalesSource(channel_id="ONLINE", channel_type=ChannelType.D2C)
    online_file = Path("data/online_sales_sample.csv")
    
    if online_file.exists():
        orders = list(online_source.ingest(online_file))
        print(f"✓ Processed {len(orders)} orders from {online_file.name}")
        print(f"  Total rows: {online_source.stats['total_rows']}")
        print(f"  Successful: {online_source.stats['successful']}")
        print(f"  Failed: {online_source.stats['failed']}")
        print(f"  Skipped: {online_source.stats['skipped']}")
        
        if orders:
            print(f"\n  Sample order: {orders[0].order_id} - ${orders[0].revenue}")
    else:
        print(f"✗ File not found: {online_file}")
    
    # Example 2: Retail Partner (D2C)
    print("\n2. Ingesting Retail Partner Data (D2C)")
    print("-" * 60)
    retail_source = RetailPartnerSource(channel_id="RETAIL", channel_type=ChannelType.D2C)
    retail_file = Path("data/retail_partner_sample.csv")
    
    if retail_file.exists():
        orders = list(retail_source.ingest(retail_file))
        print(f"✓ Processed {len(orders)} orders from {retail_file.name}")
        print(f"  Total rows: {retail_source.stats['total_rows']}")
        print(f"  Successful: {retail_source.stats['successful']}")
        print(f"  Failed: {retail_source.stats['failed']}")
        
        if orders:
            print(f"\n  Sample order: {orders[0].order_id} - ${orders[0].revenue}")
            # Show generated customer_id if any
            generated_customers = [o for o in orders if o.customer_id.startswith("RETAIL_")]
            if generated_customers:
                print(f"  Note: {len(generated_customers)} orders had generated customer IDs")
    else:
        print(f"✗ File not found: {retail_file}")
    
    # Example 3: Wholesale (B2B)
    print("\n3. Ingesting Wholesale Data (B2B)")
    print("-" * 60)
    wholesale_source = WholesaleSource(channel_id="WHOLESALE", channel_type=ChannelType.B2B)
    wholesale_file = Path("data/wholesale_sample.csv")
    
    if wholesale_file.exists():
        orders = list(wholesale_source.ingest(wholesale_file))
        print(f"✓ Processed {len(orders)} orders from {wholesale_file.name}")
        print(f"  Total rows: {wholesale_source.stats['total_rows']}")
        print(f"  Successful: {wholesale_source.stats['successful']}")
        print(f"  Failed: {wholesale_source.stats['failed']}")
        
        if orders:
            print(f"\n  Sample order: {orders[0].order_id} - ${orders[0].revenue}")
            total_revenue = sum(o.revenue for o in orders)
            print(f"  Total revenue: ${total_revenue:,.2f}")
    else:
        print(f"✗ File not found: {wholesale_file}")
    
    # Example 4: Handling Malformed Data
    print("\n4. Handling Malformed Data")
    print("-" * 60)
    malformed_file = Path("data/malformed_sample.csv")
    
    if malformed_file.exists():
        malformed_source = OnlineSalesSource()
        orders = list(malformed_source.ingest(malformed_file))
        
        print(f"✓ Processed {len(orders)} valid orders from {malformed_file.name}")
        print(f"  Total rows: {malformed_source.stats['total_rows']}")
        print(f"  Successful: {malformed_source.stats['successful']}")
        print(f"  Failed: {malformed_source.stats['failed']}")
        
        if malformed_source.errors:
            print(f"\n  Errors encountered:")
            for error in malformed_source.errors[:3]:  # Show first 3 errors
                print(f"    Row {error['row']}: {error['error']}")
    else:
        print(f"✗ File not found: {malformed_file}")
    
    print("\n" + "=" * 60)
    print("Ingestion demonstration complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()


