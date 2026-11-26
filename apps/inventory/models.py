from django.db import models


class StockBalance(models.Model):
    product = models.OneToOneField(
        "catalog.Product", primary_key=True, on_delete=models.PROTECT, related_name="stock_balance"
    )
    physical_quantity = models.IntegerField(default=0)
    reserved_quantity = models.IntegerField(default=0)
    stock_value = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    stock_version = models.BigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "stock_balances"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(physical_quantity__gte=0), name="stock_physical_nonnegative"
            ),
            models.CheckConstraint(
                condition=models.Q(reserved_quantity__gte=0)
                & models.Q(reserved_quantity__lte=models.F("physical_quantity")),
                name="stock_reserved_within_physical",
            ),
            models.CheckConstraint(
                condition=models.Q(stock_value__gte=0), name="stock_value_nonnegative"
            ),
            models.CheckConstraint(
                condition=models.Q(physical_quantity__gt=0) | models.Q(stock_value=0),
                name="stock_empty_zero_value",
            ),
            models.CheckConstraint(
                condition=models.Q(stock_version__gte=0), name="stock_version_nonnegative"
            ),
        ]

    @property
    def available_quantity(self):
        return self.physical_quantity - self.reserved_quantity
