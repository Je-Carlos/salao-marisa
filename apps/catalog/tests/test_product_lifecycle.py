import uuid
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Category, Product
from apps.catalog.services import create_product, set_product_active
from apps.inventory.models import StockBalance
from apps.inventory.services import register_purchase
from apps.sales import services

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="catalog-lifecycle")


@pytest.fixture
def category():
    return Category.objects.create(name="Ciclo")


def make_product(actor, category, name="Produto ciclo", minimum=0, target=0):
    return create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": name,
            "category": category,
            "sale_price": Decimal("30"),
            "minimum_stock": minimum,
            "target_stock": target,
        },
    )


def stock(actor, product, quantity=10):
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "items": [{"product_id": product.pk, "quantity": quantity, "unit_cost": Decimal("20")}]
        },
    )


def draft(actor, product, quantity=1):
    return services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": quantity,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )


def test_deactivation_blocked_by_active_reservation(actor, category):
    from django.core.exceptions import ValidationError

    product = make_product(actor, category)
    stock(actor, product)
    sale = draft(actor, product, 2)
    with pytest.raises(ValidationError, match="reservas ativas"):
        set_product_active(
            actor=actor, request_id=uuid.uuid4(), product_id=product.pk, active=False
        )
    product.refresh_from_db()
    assert product.is_active
    services.discard_draft(
        actor=actor, request_id=uuid.uuid4(), sale_id=sale.pk, expected_version=sale.version
    )
    set_product_active(actor=actor, request_id=uuid.uuid4(), product_id=product.pk, active=False)
    product.refresh_from_db()
    assert not product.is_active


def test_non_sellable_change_blocked_by_reservation(actor, category):
    from django.core.exceptions import ValidationError

    from apps.catalog.services import update_product

    product = make_product(actor, category)
    stock(actor, product)
    draft(actor, product, 2)
    with pytest.raises(ValidationError, match="reservas ativas"):
        update_product(
            actor=actor,
            product_id=product.pk,
            data={
                "name": product.name,
                "category": category,
                "sale_price": Decimal("30"),
                "is_sellable": False,
                "minimum_stock": 0,
                "target_stock": 0,
            },
        )
    product.refresh_from_db()
    assert product.is_sellable


def test_delete_eligible_product_without_history(actor, category):
    from apps.catalog.services import delete_product

    product = make_product(actor, category)
    delete_product(actor=actor, request_id=uuid.uuid4(), product_id=product.pk)
    assert not Product.objects.filter(pk=product.pk).exists()
    assert not StockBalance.objects.filter(product_id=product.pk).exists()


def test_delete_blocked_by_sale_history_and_movements(actor, category):
    from django.core.exceptions import ValidationError

    from apps.catalog.services import delete_product

    product = make_product(actor, category)
    stock(actor, product)
    sale = draft(actor, product, 1)
    preview = services.completion_preview(sale=sale, actor=actor)
    services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        payments=[{"payment_method": "CASH", "amount": sale.net_total}],
        review_token=preview["review_token"],
    )
    with pytest.raises(ValidationError, match="histórico"):
        delete_product(actor=actor, request_id=uuid.uuid4(), product_id=product.pk)
    assert Product.objects.filter(pk=product.pk).exists()


def test_product_status_rejects_unknown_action(client, actor, category):
    product = make_product(actor, category, name="Status inválido")
    client.force_login(actor)
    response = client.post(
        reverse("catalog:product_status", args=[product.pk]), {"active": "bogus"}
    )
    assert response.status_code == 302
    product.refresh_from_db()
    assert product.is_active


def test_replenishment_uses_available_and_skips_inactive(client, actor, category):
    client.force_login(actor)
    low = make_product(actor, category, name="Baixo", minimum=2, target=5)
    stock(actor, low, 3)
    draft(actor, low, 2)
    inactive = make_product(actor, category, name="Inativo", minimum=2, target=5)
    stock(actor, inactive, 3)
    set_product_active(actor=actor, request_id=uuid.uuid4(), product_id=inactive.pk, active=False)
    response = client.get(reverse("inventory:replenishment"))
    content = response.content.decode()
    assert "Baixo" in content
    assert "4 un." in content
    assert "Inativo" not in content
    assert response.context["rows"][0]["suggestion"] == 4
