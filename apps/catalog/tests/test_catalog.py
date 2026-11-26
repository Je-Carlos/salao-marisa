import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, close_old_connections, connection, transaction
from django.db.models import ProtectedError
from django.urls import reverse

from apps.catalog.forms import CategoryForm, ProductForm
from apps.catalog.models import Category, Product, Supplier
from apps.catalog.services import create_product, update_product
from apps.inventory.models import StockBalance

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(
        username="catalog-owner", password="test-password-123"
    )


@pytest.fixture
def category():
    return Category.objects.create(name="Cabelos")


def product_data(category, **kwargs):
    return {
        "name": "Shampoo",
        "category": category,
        "sale_price": Decimal("25.90"),
        "is_sellable": True,
        "minimum_stock": 2,
        "target_stock": 6,
        **kwargs,
    }


def test_create_product_has_sku_and_empty_balance(actor, category):
    product = create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category))
    assert product.sku.startswith("PRD-")
    assert product.sku[4:].isdecimal()
    balance = product.stock_balance
    assert (
        balance.physical_quantity,
        balance.reserved_quantity,
        balance.stock_value,
        balance.stock_version,
    ) == (0, 0, 0, 0)


def test_product_replay_and_divergent_payload(actor, category):
    key = uuid.uuid4()
    original = create_product(actor=actor, request_id=key, data=product_data(category))
    assert (
        create_product(actor=actor, request_id=key, data=product_data(category)).pk == original.pk
    )
    assert Product.objects.count() == StockBalance.objects.count() == 1
    with pytest.raises(ValidationError):
        create_product(actor=actor, request_id=key, data=product_data(category, name="Outro"))


def test_balance_failure_rolls_back_product(actor, category):
    with patch("apps.catalog.services.initialize_balance", side_effect=RuntimeError("failed")):
        with pytest.raises(RuntimeError):
            create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category))
    assert not Product.objects.exists()


@pytest.mark.parametrize(
    "changes",
    [
        {"minimum_stock": -1},
        {"target_stock": 1},
        {"sale_price": None},
        {"sale_price": Decimal("0")},
        {"sale_price": Decimal("NaN")},
        {"sale_price": Decimal("Infinity")},
    ],
)
def test_invalid_product_rejected(actor, category, changes):
    with pytest.raises(ValidationError):
        create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category, **changes))
    assert not Product.objects.exists()


def test_non_sellable_product_without_price(actor, category):
    p = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data=product_data(category, is_sellable=False, sale_price=None),
    )
    assert p.sale_price is None


def test_category_case_and_space_normalization():
    form = CategoryForm(data={"name": "  Cabelos  ", "is_active": True, "request_id": uuid.uuid4()})
    assert form.is_valid(), form.errors
    form.save()
    assert Category.objects.get().name == "Cabelos"
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(name="cabelos")


def test_related_objects_are_protected(actor, category):
    supplier = Supplier.objects.create(name="Fornecedor")
    create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data=product_data(category, preferred_supplier=supplier),
    )
    for obj in (category, supplier):
        with pytest.raises(ProtectedError):
            obj.delete()


def test_sku_immutable_even_direct_sql(actor, category):
    product = create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category))
    with pytest.raises(DatabaseError), transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("UPDATE products SET sku = %s WHERE id = %s", ["PRD-999999", product.pk])
    product.refresh_from_db()
    assert product.sku != "PRD-999999"


def test_sku_unique_constraint(actor, category):
    product = create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category))
    with pytest.raises(IntegrityError), transaction.atomic():
        Product.objects.create(sku=product.sku, name="Outro", category=category, sale_price=1)


def test_edit_cannot_change_sku_or_balance(actor, category):
    product = create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category))
    saved = update_product(
        actor=actor,
        product_id=product.pk,
        data={"sku": "BAD", "physical_quantity": 100, "sale_price": Decimal("35.00")},
    )
    assert saved.sku == product.sku
    assert saved.sale_price == Decimal("35.00")
    assert saved.stock_balance.physical_quantity == 0


def test_search_htmx_and_auth(client, actor, category):
    p = create_product(
        actor=actor, request_id=uuid.uuid4(), data=product_data(category, brand="Marca Exclusiva")
    )
    url = reverse("catalog:product_list")
    assert client.get(url).status_code == 302
    client.force_login(actor)
    for query in ("Shampoo", p.sku, "Marca Exclusiva", "Cabelos"):
        response = client.get(url, {"q": query}, HTTP_HX_REQUEST="true")
        assert response.status_code == 200
        assert p.sku.encode() in response.content
        assert b"<html" not in response.content
    assert b"Nenhum produto" in client.get(url, {"q": "Ausente"}).content


def test_bad_integer_form_does_not_crash(category):
    form = ProductForm(
        data={
            "name": "Bad",
            "category": category.pk,
            "minimum_stock": "invalid",
            "target_stock": "0",
            "request_id": uuid.uuid4(),
        }
    )
    assert not form.is_valid()


@pytest.mark.django_db(transaction=True)
def test_concurrent_sku_creation(actor, category):
    def create(index):
        close_old_connections()
        try:
            user = get_user_model().objects.get(pk=actor.pk)
            cat = Category.objects.get(pk=category.pk)
            return create_product(
                actor=user, request_id=uuid.uuid4(), data=product_data(cat, name=f"Produto {index}")
            ).sku
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=4) as pool:
        skus = list(pool.map(create, range(8)))
    assert len(set(skus)) == 8
    assert StockBalance.objects.count() == 8


def test_create_post_replay(client, actor, category):
    client.force_login(actor)
    data = {
        "name": "Creme",
        "category": category.pk,
        "sale_price": "30.00",
        "is_sellable": "on",
        "minimum_stock": "0",
        "target_stock": "3",
        "request_id": str(uuid.uuid4()),
    }
    url = reverse("catalog:product_create")
    first = client.post(url, data)
    second = client.post(url, data)
    assert first.status_code == second.status_code == 302
    assert first.url == second.url
    assert Product.objects.count() == StockBalance.objects.count() == 1


def test_catalog_mutations_require_csrf(actor, category):
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    client.force_login(actor)
    response = client.post(reverse("catalog:product_create"), {"name": "Missing CSRF"})
    assert response.status_code == 403


def test_product_database_constraints(actor, category):
    product = create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category))
    for updates in (
        {"minimum_stock": -1},
        {"target_stock": 0},
        {"sale_price": 0},
        {"sale_price": None},
    ):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Product.objects.filter(pk=product.pk).update(**updates)
    for updates in ({"physical_quantity": -1}, {"reserved_quantity": 1}, {"stock_value": 1}):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                StockBalance.objects.filter(product=product).update(**updates)


def test_supplier_create_post_replay(client, actor):
    client.force_login(actor)
    data = {"name": "Fornecedor idempotente", "is_active": "on", "request_id": str(uuid.uuid4())}
    url = reverse("catalog:supplier_create")
    assert client.post(url, data).status_code == 302
    assert client.post(url, data).status_code == 302
    assert Supplier.objects.count() == 1


def test_nan_price_direct_sql_rejected(actor, category):
    product = create_product(actor=actor, request_id=uuid.uuid4(), data=product_data(category))
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE products SET sale_price = 'NaN'::numeric WHERE id = %s", [product.pk]
                )
