"""Use pytest-django's migrated test database, never a separate database harness."""

from decimal import Decimal

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder

from apps.inventory.models import Purchase, PurchaseItem, StockBalance, StockMovement

pytestmark = pytest.mark.django_db(transaction=True)


def test_standard_pytest_database_has_complete_inventory_schema():
    """Normal pytest setup creates an empty database and applies the whole graph."""
    assert connection.vendor == "postgresql"
    executor = MigrationExecutor(connection)
    applied = MigrationRecorder(connection).applied_migrations()
    assert all(node in applied for node in executor.loader.graph.leaf_nodes("inventory"))
    assert executor.migration_plan(executor.loader.graph.leaf_nodes()) == []
    tables = connection.introspection.table_names()
    for model in (StockBalance, Purchase, PurchaseItem, StockMovement):
        assert model._meta.db_table in tables
        assert model.objects.count() == 0
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT tgname FROM pg_trigger WHERE NOT tgisinternal "
            "AND tgrelid IN ('purchases'::regclass, 'purchase_items'::regclass, "
            "'stock_movements'::regclass)"
        )
        triggers = {row[0] for row in cursor.fetchall()}
    assert {
        "purchases_immutable",
        "purchase_items_immutable",
        "stock_movements_immutable",
    } <= triggers


def test_upgrade_from_v03_preserves_catalog_and_zero_balance():
    assert connection.vendor == "postgresql"
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    baseline = [node for node in latest if node[0] != "inventory"] + [("inventory", "0001_initial")]
    try:
        executor.migrate(baseline)
        old_apps = executor.loader.project_state(baseline).apps
        category = old_apps.get_model("catalog", "Category").objects.create(
            name="Catálogo fictício v0.3", description="Preservar descrição"
        )
        supplier = old_apps.get_model("catalog", "Supplier").objects.create(
            name="Fornecedor fictício", contact_name="Contato", email="fixture@example.test"
        )
        product = old_apps.get_model("catalog", "Product").objects.create(
            sku="PRD-000042",
            name="Produto legado fictício",
            description="Descrição legada",
            brand="Marca",
            category_id=category.pk,
            preferred_supplier_id=supplier.pk,
            sale_price=Decimal("37.90"),
            is_sellable=True,
            minimum_stock=2,
            target_stock=5,
            notes="Não alterar",
            is_active=False,
        )
        balance = old_apps.get_model("inventory", "StockBalance").objects.create(
            product_id=product.pk
        )
        models = [
            ("catalog", "Category", category.pk),
            ("catalog", "Supplier", supplier.pk),
            ("catalog", "Product", product.pk),
            ("inventory", "StockBalance", balance.pk),
        ]
        before = {
            (app, name): old_apps.get_model(app, name).objects.filter(pk=pk).values().get()
            for app, name, pk in models
        }
        executor = MigrationExecutor(connection)
        executor.migrate(latest)
        new_apps = executor.loader.project_state(latest).apps
        for app, name, pk in models:
            assert (
                new_apps.get_model(app, name).objects.filter(pk=pk).values().get()
                == (before[app, name])
            )
        for name in ("Purchase", "PurchaseItem", "StockMovement"):
            assert not new_apps.get_model("inventory", name).objects.exists()
        assert connection.introspection.table_names().count("stock_balances") == 1
    finally:
        # Always restore the schema, including when a preservation assertion fails.
        MigrationExecutor(connection).migrate(latest)
