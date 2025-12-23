"""
Example usage of SalesPulse core data models.
"""

from salespulse.models import (
    ChannelType,
    Customer,
    Product,
    Channel,
    Order,
)


def main():
    """Demonstrate creating and using core data models."""
    
    # Create a B2B customer
    customer = Customer(
        customer_id="C001",
        name="Acme Corporation",
        email="sales@acme.com",
        customer_type=ChannelType.B2B
    )
    print(f"Created customer: {customer.name} ({customer.customer_type})")
    
    # Create a product
    product = Product(
        product_id="P001",
        name="Premium Widget",
        sku="WID-PREM-001",
        price=299.99
    )
    print(f"Created product: {product.name} - ${product.price}")
    
    # Create a sales channel
    channel = Channel(
        channel_id="CH001",
        name="Enterprise Sales Portal",
        channel_type=ChannelType.B2B
    )
    print(f"Created channel: {channel.name} ({channel.channel_type})")
    
    # Create an order
    order = Order(
        order_id="O001",
        customer_id=customer.customer_id,
        product_id=product.product_id,
        channel_id=channel.channel_id,
        revenue=599.98,
        quantity=2,
        channel_type=ChannelType.B2B
    )
    print(f"Created order: {order.order_id} - ${order.revenue} ({order.quantity} units)")
    
    # Demonstrate validation
    print("\n--- Validation Examples ---")
    try:
        invalid_customer = Customer(
            customer_id="",
            name="Test",
            email="test@test.com",
            customer_type=ChannelType.B2B
        )
    except ValueError as e:
        print(f"✓ Validation caught error: {e}")
    
    try:
        invalid_order = Order(
            order_id="O002",
            customer_id="C001",
            product_id="P001",
            channel_id="CH001",
            revenue=-100.0
        )
    except ValueError as e:
        print(f"✓ Validation caught error: {e}")


if __name__ == "__main__":
    main()


