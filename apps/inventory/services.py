from .models import StockBalance


def initialize_balance(*, product):
    """Called inside the product-creation transaction; never sets physical stock."""
    return StockBalance.objects.create(product=product)
