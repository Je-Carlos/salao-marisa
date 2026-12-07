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
    def average_cost(self):
        from .costing import average_cost

        return average_cost(self.physical_quantity, self.stock_value)

    @property
    def available_quantity(self):
        return self.physical_quantity - self.reserved_quantity


class StockReservation(models.Model):
    """Persistent draft reservation. It never changes physical stock or value."""

    sale = models.ForeignKey("sales.Sale", related_name="reservations", on_delete=models.PROTECT)
    product = models.ForeignKey(
        "catalog.Product", related_name="stock_reservations", on_delete=models.PROTECT
    )
    quantity = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "stock_reservations"
        constraints = [
            models.UniqueConstraint(
                fields=["sale", "product"], name="reservation_sale_product_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="reservation_quantity_positive"
            ),
        ]
        indexes = [models.Index(fields=["product"])]


class Purchase(models.Model):
    supplier = models.ForeignKey(
        "catalog.Supplier", null=True, blank=True, on_delete=models.PROTECT
    )
    supplier_name_snapshot = models.CharField(max_length=150, blank=True)
    document_number = models.CharField(max_length=80, blank=True)
    purchase_date = models.DateField()
    total_cost = models.DecimalField(max_digits=18, decimal_places=2)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    operation = models.OneToOneField("core.OperationRequest", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "purchases"
        ordering = ["-purchase_date", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_cost__gte=0), name="purchase_total_nonnegative"
            )
        ]


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, related_name="items", on_delete=models.PROTECT)
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_cost = models.DecimalField(max_digits=18, decimal_places=6)
    total_cost = models.DecimalField(max_digits=18, decimal_places=2)
    product_name_snapshot = models.CharField(max_length=200)
    sku_snapshot = models.CharField(max_length=30)

    class Meta:
        db_table = "purchase_items"
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0, unit_cost__gte=0, total_cost__gte=0),
                name="purchase_item_values_valid",
            )
        ]


class StockMovement(models.Model):
    class Type(models.TextChoices):
        INITIAL_BALANCE = "INITIAL_BALANCE", "Saldo inicial"
        PURCHASE = "PURCHASE", "Compra"
        SALE = "SALE", "Venda"
        SALE_RETURN = "SALE_RETURN", "Retorno de venda"
        INTERNAL_USE = "INTERNAL_USE", "Consumo interno"
        LOSS = "LOSS", "Perda"
        DAMAGE = "DAMAGE", "Avaria"
        GIFT = "GIFT", "Brinde"
        SUPPLIER_RETURN = "SUPPLIER_RETURN", "Devolução ao fornecedor"
        OTHER_OUT = "OTHER_OUT", "Outra saída"
        ADJUSTMENT = "ADJUSTMENT", "Ajuste"
        INVENTORY_ADJUSTMENT = "INVENTORY_ADJUSTMENT", "Ajuste de inventário"
        COST_ADJUSTMENT = "COST_ADJUSTMENT", "Ajuste de custo"
        REVERSAL = "REVERSAL", "Correção"

    product = models.ForeignKey(
        "catalog.Product", related_name="stock_movements", on_delete=models.PROTECT
    )
    movement_type = models.CharField(max_length=32, choices=Type.choices)
    quantity_delta = models.IntegerField()
    quantity_before = models.PositiveIntegerField()
    quantity_after = models.PositiveIntegerField()
    unit_cost = models.DecimalField(max_digits=18, decimal_places=6)
    value_delta = models.DecimalField(max_digits=24, decimal_places=6)
    value_before = models.DecimalField(max_digits=24, decimal_places=6)
    value_after = models.DecimalField(max_digits=24, decimal_places=6)
    stock_version = models.PositiveBigIntegerField()
    purchase_item = models.ForeignKey(
        PurchaseItem, null=True, blank=True, related_name="movements", on_delete=models.PROTECT
    )
    sale_item = models.ForeignKey(
        "sales.SaleItem",
        null=True,
        blank=True,
        related_name="movements",
        on_delete=models.PROTECT,
    )
    reversal_of = models.ForeignKey(
        "self", null=True, blank=True, related_name="corrections", on_delete=models.PROTECT
    )
    origin_movement = models.ForeignKey(
        "self", null=True, blank=True, related_name="linked_adjustments", on_delete=models.PROTECT
    )
    correction_mode = models.CharField(max_length=20, blank=True)
    operation = models.ForeignKey("core.OperationRequest", on_delete=models.PROTECT)
    reason = models.TextField(blank=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "stock_movements"
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "stock_version"], name="movement_product_version_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    quantity_after=models.F("quantity_before") + models.F("quantity_delta")
                ),
                name="movement_quantity_equation",
            ),
            models.CheckConstraint(
                condition=models.Q(value_after=models.F("value_before") + models.F("value_delta")),
                name="movement_value_equation",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    value_before__gte=0, value_after__gte=0, unit_cost__gte=0, stock_version__gt=0
                ),
                name="movement_values_nonnegative",
            ),
            models.CheckConstraint(
                condition=(models.Q(quantity_after__gt=0) | models.Q(value_after=0))
                & (models.Q(quantity_before__gt=0) | models.Q(value_before=0)),
                name="movement_empty_zero",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(movement_type="COST_ADJUSTMENT", quantity_delta=0)
                    & ~models.Q(value_delta=0)
                )
                | (~models.Q(movement_type="COST_ADJUSTMENT") & ~models.Q(quantity_delta=0)),
                name="movement_nonzero_delta",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    movement_type__in=[
                        "INITIAL_BALANCE",
                        "PURCHASE",
                        "SALE",
                        "SALE_RETURN",
                        "INTERNAL_USE",
                        "LOSS",
                        "DAMAGE",
                        "GIFT",
                        "SUPPLIER_RETURN",
                        "OTHER_OUT",
                        "ADJUSTMENT",
                        "INVENTORY_ADJUSTMENT",
                        "COST_ADJUSTMENT",
                        "REVERSAL",
                    ]
                ),
                name="movement_known_type",
            ),
        ]
        constraints += [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        movement_type__in=["INITIAL_BALANCE", "PURCHASE", "SALE_RETURN"],
                        quantity_delta__gt=0,
                        value_delta__gte=0,
                    )
                    | models.Q(
                        movement_type__in=[
                            "SALE",
                            "INTERNAL_USE",
                            "LOSS",
                            "DAMAGE",
                            "GIFT",
                            "SUPPLIER_RETURN",
                            "OTHER_OUT",
                        ],
                        quantity_delta__lt=0,
                        value_delta__lte=0,
                    )
                    | models.Q(
                        movement_type__in=[
                            "ADJUSTMENT",
                            "INVENTORY_ADJUSTMENT",
                            "COST_ADJUSTMENT",
                            "REVERSAL",
                        ]
                    )
                ),
                name="movement_type_sign",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(movement_type="REVERSAL")
                    | models.Q(
                        reversal_of__isnull=False, correction_mode__in=["EXACT", "COMPENSATION"]
                    )
                ),
                name="movement_reversal_origin",
            ),
            models.CheckConstraint(
                condition=~models.Q(movement_type="PURCHASE")
                | models.Q(purchase_item__isnull=False),
                name="movement_purchase_origin",
            ),
            models.CheckConstraint(
                condition=~models.Q(movement_type="SUPPLIER_RETURN")
                | models.Q(purchase_item__isnull=False),
                name="movement_supplier_return_origin",
            ),
            models.CheckConstraint(
                condition=~models.Q(movement_type="SALE") | models.Q(sale_item__isnull=False),
                name="movement_sale_origin",
            ),
            models.CheckConstraint(
                condition=~models.Q(movement_type="SALE_RETURN")
                | models.Q(sale_item__isnull=False),
                name="movement_sale_return_origin",
            ),
        ]
        indexes = [
            models.Index(fields=["product", "-created_at"]),
            models.Index(fields=["movement_type", "-created_at"]),
        ]


class InventorySession(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "Em contagem"
        COMPLETED = "COMPLETED", "Confirmado"
        CANCELLED = "CANCELLED", "Cancelado"

    class Scope(models.TextChoices):
        FULL = "FULL", "Completo"
        SELECTED = "SELECTED", "Selecionado"

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.FULL)
    notes = models.TextField(blank=True)
    version = models.BigIntegerField(default=1)
    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="inventory_sessions"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="completed_inventory_sessions",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="cancelled_inventory_sessions",
    )

    class Meta:
        db_table = "inventory_sessions"
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(version__gte=1), name="inventory_session_version_valid"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status="COMPLETED",
                        completed_at__isnull=False,
                        completed_by__isnull=False,
                        cancelled_at__isnull=True,
                        cancelled_by__isnull=True,
                    )
                    | models.Q(
                        status="CANCELLED",
                        cancelled_at__isnull=False,
                        cancelled_by__isnull=False,
                        completed_at__isnull=True,
                        completed_by__isnull=True,
                    )
                    | models.Q(
                        status="IN_PROGRESS",
                        completed_at__isnull=True,
                        completed_by__isnull=True,
                        cancelled_at__isnull=True,
                        cancelled_by__isnull=True,
                    )
                ),
                name="inventory_status_consistent",
            ),
        ]

    def __str__(self):
        return f"Inventário {self.pk}"


class InventoryCount(models.Model):
    session = models.ForeignKey(InventorySession, related_name="counts", on_delete=models.PROTECT)
    product = models.ForeignKey(
        "catalog.Product", related_name="inventory_counts", on_delete=models.PROTECT
    )
    expected_physical = models.PositiveIntegerField()
    counted_physical = models.PositiveIntegerField()
    captured_version = models.PositiveBigIntegerField()
    counted_by = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="inventory_counts"
    )
    counted_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "inventory_counts"
        ordering = ["product__name", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["session", "product"], name="inventory_count_unique"),
        ]
