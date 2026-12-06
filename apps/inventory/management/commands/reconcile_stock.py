"""Read-only reconciliation of the physical/value ledger."""

import json
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.inventory.costing import validate_balance
from apps.inventory.models import StockBalance


class Command(BaseCommand):
    help = "Reconcilia físico/valor/versões sem alterar dados. Reservas reais pertencem à v0.5."

    def handle(self, *args, **options):
        if connection.in_atomic_block:
            raise CommandError("Execute a reconciliação fora de uma transação existente.")
        issues = []
        count = 0
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            for balance in StockBalance.objects.order_by("pk"):
                count += 1
                quantity, value, version = 0, Decimal(0), 0
                for movement in balance.product.stock_movements.order_by("stock_version"):
                    if (
                        movement.quantity_before,
                        movement.value_before,
                        movement.stock_version,
                    ) != (quantity, value, version + 1):
                        issues.append(
                            {"product_id": balance.pk, "movement_id": movement.pk, "error": "chain"}
                        )
                    quantity, value, version = (
                        movement.quantity_after,
                        movement.value_after,
                        movement.stock_version,
                    )
                if (balance.physical_quantity, balance.stock_value, balance.stock_version) != (
                    quantity,
                    value,
                    version,
                ):
                    issues.append({"product_id": balance.pk, "error": "balance"})
                reserved = sum(
                    reservation.quantity for reservation in balance.product.stock_reservations.all()
                )
                if reserved != balance.reserved_quantity:
                    issues.append({"product_id": balance.pk, "error": "reservations"})
                try:
                    validate_balance(
                        balance.physical_quantity, balance.reserved_quantity, balance.stock_value
                    )
                except ValidationError:
                    issues.append({"product_id": balance.pk, "error": "invariants"})
        self.stdout.write(
            json.dumps(
                {
                    "products": count,
                    "issues": issues,
                    "reservation_sum": "FAIL" if issues else "PASS",
                }
            )
        )
        if issues:
            raise CommandError("Reconciliação encontrou divergências.")
