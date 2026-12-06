from decimal import Decimal
from uuid import uuid4

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.services import register_purchase


@pytest.mark.django_db
def test_grouped_purchase_locks_all_products_before_balances(django_user_model):
    actor = django_user_model.objects.create_user(username="lock-order")
    category = Category.objects.create(name="Locks")
    products = [
        create_product(
            actor=actor,
            request_id=uuid4(),
            data={
                "name": name,
                "category": category,
                "sale_price": Decimal("10"),
                "minimum_stock": 0,
                "target_stock": 0,
            },
        )
        for name in ("First", "Second")
    ]
    with CaptureQueriesContext(connection) as queries:
        register_purchase(
            actor=actor,
            request_id=uuid4(),
            data={
                "items": [
                    {"product_id": product.pk, "quantity": 1, "unit_cost": Decimal("1")}
                    for product in reversed(products)
                ]
            },
        )
    locks = [
        query["sql"]
        for query in queries
        if "FOR UPDATE" in query["sql"]
        and ('FROM "products"' in query["sql"] or 'FROM "stock_balances"' in query["sql"])
    ]
    assert len(locks) == 4
    assert all('FROM "products"' in query for query in locks[:2])
    assert all('FROM "stock_balances"' in query for query in locks[2:])
    for group in (locks[:2], locks[2:]):
        for query, product in zip(group, products, strict=True):
            assert f"= {product.pk} " in query
