from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


class Sale(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Rascunho"
        COMPLETED = "COMPLETED", "Concluída"
        DISCARDED = "DISCARDED", "Descartada"
        CANCELLED = "CANCELLED", "Cancelada"

    class DiscountType(models.TextChoices):
        NONE = "NONE", "Sem desconto"
        FIXED = "FIXED", "Valor"
        PERCENT = "PERCENT", "Percentual"

    sale_number = models.BigIntegerField(unique=True, editable=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    customer_name = models.CharField("Comprador", max_length=200, blank=True)
    sale_date = models.DateField("Data comercial", default=timezone.localdate)
    gross_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    item_discount_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    general_discount_type = models.CharField(
        max_length=10, choices=DiscountType.choices, default=DiscountType.NONE
    )
    general_discount_input = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    general_discount_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    net_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    cost_total = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    below_cost_confirmed_at = models.DateTimeField(null=True, blank=True)
    below_cost_confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="below_cost_sales",
    )
    notes = models.TextField("Observações", blank=True)
    version = models.BigIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_sales"
    )
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="completed_sales",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="cancelled_sales",
    )
    cancellation_reason = models.TextField(blank=True)
    refund_justification = models.TextField(blank=True)
    replacement_of = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="replacements",
    )

    class Meta:
        db_table = "sales"
        ordering = ["-sale_date", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    gross_total__gte=0,
                    item_discount_total__gte=0,
                    general_discount_total__gte=0,
                    net_total__gte=0,
                    cost_total__gte=0,
                    version__gte=1,
                ),
                name="sale_totals_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    net_total=models.F("gross_total")
                    - models.F("item_discount_total")
                    - models.F("general_discount_total")
                ),
                name="sale_net_equation",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status="COMPLETED",
                        net_total__gt=0,
                        completed_at__isnull=False,
                        completed_by__isnull=False,
                        cancelled_at__isnull=True,
                        cancelled_by__isnull=True,
                    )
                    | models.Q(
                        status="CANCELLED",
                        completed_at__isnull=False,
                        completed_by__isnull=False,
                        cancelled_at__isnull=False,
                        cancelled_by__isnull=False,
                    )
                    | models.Q(
                        status__in=["DRAFT", "DISCARDED"],
                        completed_at__isnull=True,
                        completed_by__isnull=True,
                        cancelled_at__isnull=True,
                        cancelled_by__isnull=True,
                    )
                ),
                name="sale_status_consistent",
            ),
            models.UniqueConstraint(
                fields=["replacement_of"],
                condition=models.Q(replacement_of__isnull=False),
                name="sale_single_replacement",
            ),
        ]

    def __str__(self):
        return f"Venda {self.sale_number}"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, related_name="items", on_delete=models.PROTECT)
    product = models.ForeignKey(
        "catalog.Product", related_name="sale_items", on_delete=models.PROTECT
    )
    quantity = models.PositiveIntegerField()
    product_name_snapshot = models.CharField(max_length=200)
    sku_snapshot = models.CharField(max_length=30)
    category = models.ForeignKey(
        "catalog.Category", related_name="sale_items", on_delete=models.PROTECT
    )
    category_name_snapshot = models.CharField(max_length=100)
    catalog_unit_price = models.DecimalField(max_digits=18, decimal_places=2)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2)
    gross_total = models.DecimalField(max_digits=18, decimal_places=2)
    discount_type = models.CharField(
        max_length=10, choices=Sale.DiscountType.choices, default=Sale.DiscountType.NONE
    )
    discount_input = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    discount_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    allocated_discount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    net_total = models.DecimalField(max_digits=18, decimal_places=2)
    unit_cost_snapshot = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    cost_total = models.DecimalField(max_digits=24, decimal_places=6, null=True, blank=True)

    class Meta:
        db_table = "sale_items"
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(fields=["sale", "product"], name="sale_item_product_unique"),
            models.CheckConstraint(
                condition=models.Q(
                    quantity__gt=0,
                    catalog_unit_price__gte=0,
                    unit_price__gte=0,
                    discount_total__gte=0,
                    allocated_discount__gte=0,
                    net_total__gte=0,
                ),
                name="sale_item_values_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(gross_total=models.F("unit_price") * models.F("quantity")),
                name="sale_item_gross_equation",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    net_total=models.F("gross_total")
                    - models.F("discount_total")
                    - models.F("allocated_discount")
                ),
                name="sale_item_net_equation",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(unit_cost_snapshot__isnull=True, cost_total__isnull=True)
                    | models.Q(unit_cost_snapshot__gte=0, cost_total__gte=0)
                ),
                name="sale_item_cost_valid",
            ),
        ]


class SalePayment(models.Model):
    class Method(models.TextChoices):
        CASH = "CASH", "Dinheiro"
        PIX = "PIX", "Pix"
        DEBIT_CARD = "DEBIT_CARD", "Débito"
        CREDIT_CARD = "CREDIT_CARD", "Crédito"
        BANK_TRANSFER = "BANK_TRANSFER", "Transferência"
        OTHER = "OTHER", "Outro"

    sale = models.ForeignKey(Sale, related_name="payments", on_delete=models.PROTECT)
    payment_method = models.CharField(max_length=25, choices=Method.choices)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    received_amount = models.DecimalField(
        "Valor recebido", max_digits=18, decimal_places=2, null=True, blank=True
    )
    change_amount = models.DecimalField(
        "Troco", max_digits=18, decimal_places=2, null=True, blank=True
    )
    notes = models.TextField(blank=True)
    origin_payment = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reused_payments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sale_payments"
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="sale_payment_positive"),
            models.CheckConstraint(
                condition=models.Q(received_amount__isnull=True)
                & models.Q(change_amount__isnull=True)
                | models.Q(received_amount__isnull=False) & models.Q(change_amount__isnull=False),
                name="sale_payment_change_pair",
            ),
            models.CheckConstraint(
                condition=models.Q(received_amount__isnull=True)
                | models.Q(received_amount__gte=models.F("amount")),
                name="sale_payment_received_covers_amount",
            ),
            models.CheckConstraint(
                condition=models.Q(change_amount__isnull=True)
                | models.Q(change_amount=models.F("received_amount") - models.F("amount")),
                name="sale_payment_change_matches",
            ),
            models.CheckConstraint(
                condition=models.Q(payment_method="CASH") | models.Q(received_amount__isnull=True),
                name="sale_payment_change_cash_only",
            ),
        ]


class SaleCancellationItem(models.Model):
    sale = models.ForeignKey(Sale, related_name="cancellation_items", on_delete=models.PROTECT)
    sale_item = models.OneToOneField(
        SaleItem, related_name="cancellation", on_delete=models.PROTECT
    )
    returned_quantity = models.PositiveIntegerField(default=0)
    kept_quantity = models.PositiveIntegerField(default=0)
    lost_quantity = models.PositiveIntegerField(default=0)
    returned_cost = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    kept_cost = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    lost_cost = models.DecimalField(max_digits=24, decimal_places=6, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sale_cancellation_items"
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    returned_quantity__gte=0,
                    kept_quantity__gte=0,
                    lost_quantity__gte=0,
                    returned_cost__gte=0,
                    kept_cost__gte=0,
                    lost_cost__gte=0,
                ),
                name="cancellation_item_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(returned_quantity__gt=0)
                | models.Q(kept_quantity__gt=0)
                | models.Q(lost_quantity__gt=0),
                name="cancellation_item_has_quantity",
            ),
        ]


class PaymentEvent(models.Model):
    class Type(models.TextChoices):
        RECEIPT = "RECEIPT", "Recebimento"
        REFUND = "REFUND", "Restituição"

    sale = models.ForeignKey(Sale, related_name="payment_events", on_delete=models.PROTECT)
    event_type = models.CharField(max_length=20, choices=Type.choices)
    payment_method = models.CharField(max_length=25, choices=SalePayment.Method.choices)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    effective_date = models.DateField()
    operation = models.ForeignKey(
        "core.OperationRequest", on_delete=models.PROTECT, related_name="payment_events"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "payment_events"
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_event_positive")
        ]


ZERO = Decimal("0.00")
