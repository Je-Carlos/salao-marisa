"""Synthetic, replayable ledger for compose-smoke.sh. Never run against production.

Run via manage.py shell: exec(open("scripts/stock_smoke.py").read()).
STOCK_SMOKE_SEED=1 replays public services; otherwise validation is read-only
apart from rolled-back immutability probes. The generated SKU stays stable through
the fixed catalog operation UUID. Historical fixture rows are deliberately retained.
"""

import os
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

NAME = "Compose smoke v0.4.0 synthetic stock"
USERNAME = "persistence_smoke"


def key(operation):
    return uuid5(NAMESPACE_URL, f"salao-marisa/compose-smoke/v0.4.0/{operation}")


def expected_snapshot(sku):
    return {
        "balance": (7, 0, 7, Decimal("140"), Decimal("20"), 2),
        "purchase": ("2026-12-01", "COMPOSE-SMOKE-V040", Decimal("200")),
        "items": [(NAME, sku, 10, Decimal("20"), Decimal("200"))],
        "history": [
            ("PURCHASE", 10, 0, 10, Decimal("200"), Decimal("0"), Decimal("200"), 1),
            ("INTERNAL_USE", -3, 10, 7, Decimal("-60"), Decimal("200"), Decimal("140"), 2),
        ],
        "audit": [
            (
                "inventory.purchase",
                {"physical": 0, "value": "0.000000"},
                {"physical": 10, "value": "200.000000", "version": 1},
            ),
            (
                "inventory.internal_use",
                {"physical": 10, "value": "200.000000"},
                {"physical": 7, "value": "140.000000", "version": 2},
            ),
        ],
    }


def validate_snapshot(snapshot, sku):
    expected = expected_snapshot(sku)
    assert snapshot.keys() == expected.keys(), "Incomplete stock smoke snapshot"
    for field, value in expected.items():
        assert snapshot[field] == value, f"Stock smoke mismatch: {field}: {snapshot[field]!r}"


def seed_fixture():
    from apps.accounts.models import User
    from apps.catalog.models import Category
    from apps.catalog.services import create_product
    from apps.inventory.services import register_purchase, register_stock_out

    actor, _ = User.objects.get_or_create(username=USERNAME)
    category, _ = Category.objects.get_or_create(name=NAME)
    product = create_product(
        actor=actor,
        request_id=key("product"),
        data={
            "name": NAME,
            "category": category,
            "is_sellable": False,
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    register_purchase(
        actor=actor,
        request_id=key("purchase"),
        data={
            "purchase_date": "2026-12-01",
            "document_number": "COMPOSE-SMOKE-V040",
            "items": [{"product_id": product.pk, "quantity": 10, "unit_cost": Decimal("20")}],
        },
    )
    register_stock_out(
        actor=actor,
        request_id=key("out"),
        product_id=product.pk,
        quantity=3,
        movement_type="INTERNAL_USE",
        reason=NAME,
    )


def assert_immutable(table, pk):
    from django.db import DatabaseError, connection, transaction

    # Both attempted writes are rolled back even if a trigger is accidentally missing.
    for statement in (f"UPDATE {table} SET id=id WHERE id=%s", f"DELETE FROM {table} WHERE id=%s"):
        try:
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(statement, [pk])
                transaction.set_rollback(True)
        except DatabaseError as exc:
            assert getattr(exc.__cause__, "sqlstate", None) == "P0001", str(exc)
            assert "Inventory history is immutable" in str(exc), str(exc)
        else:
            raise AssertionError(f"Runtime could mutate {table}")


def verify_fixture():
    from django.core.management import call_command
    from django.db import connection

    from apps.audit.models import AuditLog
    from apps.catalog.models import Product
    from apps.core.models import OperationRequest
    from apps.inventory.models import Purchase

    operation = OperationRequest.objects.get(pk=key("product"), completed_at__isnull=False)
    product = Product.objects.get(pk=operation.result_entity_id, name=NAME)
    purchase = Purchase.objects.get(operation_id=key("purchase"), created_by__username=USERNAME)
    item = purchase.items.get(product=product)
    balance = product.stock_balance
    movements = list(product.stock_movements.order_by("stock_version"))
    assert [m.operation_id for m in movements] == [key("purchase"), key("out")]
    assert movements[0].purchase_item_id == item.pk
    assert all(m.created_by_id == purchase.created_by_id for m in movements)
    logs = []
    for movement in movements:
        event = AuditLog.objects.get(
            operation_id=movement.operation_id,
            entity_type="StockMovement",
            entity_id=str(movement.pk),
        )
        assert event.user_id == purchase.created_by_id
        logs.append((event.action, event.before_data, event.after_data))
    validate_snapshot(
        {
            "balance": (
                balance.physical_quantity,
                balance.reserved_quantity,
                balance.available_quantity,
                balance.stock_value,
                balance.average_cost,
                balance.stock_version,
            ),
            "purchase": (
                str(purchase.purchase_date),
                purchase.document_number,
                purchase.total_cost,
            ),
            "items": list(
                purchase.items.values_list(
                    "product_name_snapshot", "sku_snapshot", "quantity", "unit_cost", "total_cost"
                )
            ),
            "history": [
                (
                    m.movement_type,
                    m.quantity_delta,
                    m.quantity_before,
                    m.quantity_after,
                    m.value_delta,
                    m.value_before,
                    m.value_after,
                    m.stock_version,
                )
                for m in movements
            ],
            "audit": logs,
        },
        product.sku,
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user")
        assert cursor.fetchone()[0] == "marisa_app", "Smoke must use the runtime role"
        for table in ("stock_balances", "stock_movements", "purchases", "purchase_items"):
            for role, permissions in (
                ("marisa_app", {"SELECT", "INSERT", "UPDATE", "DELETE"}),
                ("marisa_backup", {"SELECT"}),
            ):
                for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "TRIGGER"):
                    cursor.execute(
                        "SELECT has_table_privilege(%s, %s, %s)", [role, table, privilege]
                    )
                    assert cursor.fetchone()[0] == (privilege in permissions), (
                        role,
                        table,
                        privilege,
                    )
    for table, pk in (
        ("stock_movements", movements[0].pk),
        ("purchases", purchase.pk),
        ("purchase_items", item.pk),
    ):
        assert_immutable(table, pk)
    call_command("reconcile_stock")
    print(
        f"PASS stock fixture sku={product.sku} physical=7 value=140 version=2 "
        "history=2 audit=2 runtime privileges and immutability"
    )


if __name__ == "__main__":
    if os.environ.get("STOCK_SMOKE_SEED") == "1":
        seed_fixture()
    verify_fixture()
