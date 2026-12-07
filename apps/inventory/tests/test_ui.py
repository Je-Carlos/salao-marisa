import uuid
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core import signing
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory import services
from apps.inventory.models import InventorySession, StockBalance, StockMovement
from apps.inventory.services import register_purchase

pytestmark = pytest.mark.django_db


@pytest.fixture
def inventory_client(client):
    actor = get_user_model().objects.create_user(username="inventory-ui")
    client.force_login(actor)
    category = Category.objects.create(name="UI estoque")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto UI",
            "category": category,
            "sale_price": Decimal("20"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    return client, actor, product


def test_stock_pages_require_authentication(client):
    for name in (
        "position",
        "purchase_list",
        "purchase_create",
        "movement_list",
        "stock_out",
        "adjust",
        "initial",
        "inventory_list",
        "inventory_start",
    ):
        assert client.get(reverse(f"inventory:{name}")).status_code == 302


def test_inventory_start_count_and_confirm(inventory_client):
    client, actor, product = inventory_client
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={"items": [{"product_id": product.pk, "quantity": 10, "unit_cost": Decimal("20")}]},
    )
    start_url = reverse("inventory:inventory_start")
    assert client.get(start_url).status_code == 200
    response = client.post(
        start_url,
        {"request_id": str(uuid.uuid4()), "scope": "FULL", "notes": "Mensal"},
    )
    assert response.status_code == 302
    session = InventorySession.objects.get()
    detail = client.get(response.url)
    assert product.name in detail.content.decode()
    response = client.post(
        reverse("inventory:inventory_count", args=[session.pk]),
        {
            "request_id": str(uuid.uuid4()),
            "product_id": str(product.pk),
            "counted_physical": "8",
        },
    )
    assert response.status_code == 302
    session.refresh_from_db()
    confirm_url = reverse("inventory:inventory_confirm", args=[session.pk])
    page = client.get(confirm_url)
    assert "-2" in page.content.decode()
    response = client.post(
        confirm_url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(session.version),
            "reason": "Contagem mensal",
        },
    )
    assert response.status_code == 302
    session.refresh_from_db()
    assert session.status == InventorySession.Status.COMPLETED
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 8
    assert StockMovement.objects.filter(movement_type="INVENTORY_ADJUSTMENT").count() == 1


def test_inventory_closed_session_redirects_confirmation_pages(inventory_client):
    client, actor, product = inventory_client
    session = services.start_inventory(
        actor=actor, request_id=uuid.uuid4(), product_ids=[product.pk]
    )
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=0,
    )
    session.refresh_from_db()
    services.confirm_inventory(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        expected_version=session.version,
        reason="Confirmado",
    )
    for name in ("inventory_confirm", "inventory_cancel"):
        response = client.get(reverse(f"inventory:{name}", args=[session.pk]))
        assert response.status_code == 302
        assert response.url == reverse("inventory:inventory_detail", args=[session.pk])


def test_inventory_cancel_page_keeps_stock(inventory_client):
    client, actor, product = inventory_client
    session = services.start_inventory(
        actor=actor, request_id=uuid.uuid4(), product_ids=[product.pk]
    )
    url = reverse("inventory:inventory_cancel", args=[session.pk])
    assert client.get(url).status_code == 200
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(session.version),
            "reason": "Interrompido",
        },
    )
    assert response.status_code == 302
    session.refresh_from_db()
    assert session.status == InventorySession.Status.CANCELLED
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 0


def test_purchase_review_then_commit(inventory_client):
    client, actor, product = inventory_client
    data = {
        "request_id": str(uuid.uuid4()),
        "purchase_date": "2026-11-30",
        "items-TOTAL_FORMS": "1",
        "items-INITIAL_FORMS": "0",
        "items-0-product": product.pk,
        "items-0-quantity": "3",
        "items-0-unit_cost": "1.235",
    }
    url = reverse("inventory:purchase_create")
    response = client.post(url, data)
    assert response.status_code == 200
    assert b"Confirmar compra" in response.content
    assert StockBalance.objects.get(product=product).physical_quantity == 0
    response = client.post(url, {**data, "confirm": "yes"})
    assert response.status_code == 302
    balance = StockBalance.objects.get(product=product)
    assert balance.physical_quantity == 3
    assert balance.stock_value == Decimal("3.710000")
    assert client.post(url, {**data, "confirm": "yes"}).status_code == 302
    assert StockMovement.objects.filter(product=product).count() == 1


def test_catalog_initial_balance_in_hash_and_transaction(inventory_client):
    client, actor, product = inventory_client
    category = product.category
    data = {
        "name": "Inicial",
        "category": category,
        "sale_price": Decimal("10"),
        "minimum_stock": 0,
        "target_stock": 0,
    }
    key = uuid.uuid4()
    result = create_product(
        actor=actor,
        request_id=key,
        data=data,
        initial_balance={"quantity": 4, "unit_cost": Decimal("2.5")},
    )
    assert result.stock_balance.physical_quantity == 4
    from django.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        create_product(
            actor=actor,
            request_id=key,
            data=data,
            initial_balance={"quantity": 5, "unit_cost": Decimal("2.5")},
        )


@pytest.fixture
def correction_review(inventory_client):
    client, actor, product = inventory_client
    movement = services.register_initial_balance(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity=10,
        unit_cost=Decimal("20"),
    )
    url = reverse("inventory:correction", args=[movement.pk])
    data = {
        "request_id": str(uuid.uuid4()),
        "quantity": "2",
        "reason": "Quantidade inicial incorreta",
    }
    response = client.post(url, data)
    assert response.status_code == 200
    assert response.context["preview"]["quantity_delta"] == -2
    assert response.context["preview"]["expected_version"] == 1
    assert b"Confirmar corre" in response.content
    assert StockMovement.objects.filter(product=product).count() == 1
    assert StockBalance.objects.get(product=product).physical_quantity == 10
    return (
        client,
        actor,
        product,
        movement,
        url,
        {
            **data,
            "expected_version": str(response.context["preview"]["expected_version"]),
            "review_token": response.context["review_token"],
            "confirm": "yes",
        },
    )


def test_correction_confirmation_and_replay_after_stock_changes(correction_review):
    client, actor, product, original, url, data = correction_review
    response = client.post(url, data)
    correction = StockMovement.objects.get(reversal_of=original)
    assert response.status_code == 302
    assert response.url == reverse("inventory:movement_detail", args=[correction.pk])
    assert correction.quantity_delta == -2
    assert correction.value_delta == Decimal("-40")
    assert correction.correction_mode == "COMPENSATION"
    balance = StockBalance.objects.get(product=product)
    assert (balance.physical_quantity, balance.stock_value, balance.stock_version) == (
        8,
        Decimal("160"),
        2,
    )

    services.register_stock_out(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity=1,
        movement_type="INTERNAL_USE",
        reason="Consumo posterior à correção",
    )
    replay = client.post(url, data)
    assert replay.status_code == 302
    assert replay.url == response.url
    balance.refresh_from_db()
    assert (balance.physical_quantity, balance.stock_value, balance.stock_version) == (
        7,
        Decimal("140"),
        3,
    )
    assert StockMovement.objects.filter(reversal_of=original).count() == 1


@pytest.mark.parametrize("token", ["", "adulterado"])
def test_correction_requires_valid_review_token(correction_review, token):
    client, actor, product, original, url, data = correction_review
    response = client.post(url, {**data, "review_token": token})
    assert response.status_code == 200
    assert "Revisão inválida ou expirada" in response.context["form"].non_field_errors()[0]
    assert not original.corrections.exists()
    assert StockBalance.objects.get(product=product).physical_quantity == 10


def test_correction_rejects_tampered_signed_payload(correction_review):
    client, actor, product, original, url, data = correction_review
    payload, timestamp, signature = data["review_token"].rsplit(":", 2)
    response = client.post(url, {**data, "review_token": f"{payload}x:{timestamp}:{signature}"})
    assert "Revisão inválida ou expirada" in response.context["form"].non_field_errors()[0]
    assert not original.corrections.exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("quantity", "3"),
        ("reason", "Outra justificativa"),
        ("unit_cost", "5"),
        ("value", "1"),
        ("expected_version", "2"),
        ("expected_version", ""),
        ("request_id", "00000000-0000-0000-0000-000000000001"),
    ],
)
def test_correction_rejects_data_changed_after_review(correction_review, field, value):
    client, actor, product, original, url, data = correction_review
    response = client.post(url, {**data, field: value})
    assert response.status_code == 200
    assert "Os dados mudaram após a revisão" in response.context["form"].non_field_errors()[0]
    assert not original.corrections.exists()


def test_correction_rejects_expired_review(correction_review):
    client, actor, product, original, url, data = correction_review
    with patch("django.core.signing.time.time", return_value=signing.time.time() + 1801):
        response = client.post(url, data)
    assert "Revisão inválida ou expirada" in response.context["form"].non_field_errors()[0]
    assert not original.corrections.exists()


def test_correction_review_is_bound_to_actor_and_movement(correction_review):
    client, actor, product, original, url, data = correction_review
    other = get_user_model().objects.create_user(username="other-inventory-ui")
    client.force_login(other)
    response = client.post(url, data)
    assert "Os dados mudaram após a revisão" in response.context["form"].non_field_errors()[0]
    client.force_login(actor)
    movement = services.register_stock_out(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity=1,
        movement_type="LOSS",
        reason="Perda",
    )
    response = client.post(reverse("inventory:correction", args=[movement.pk]), data)
    assert "Os dados mudaram após a revisão" in response.context["form"].non_field_errors()[0]
    assert not StockMovement.objects.filter(reversal_of__isnull=False).exists()


def test_correction_requires_new_review_when_stock_version_changes(correction_review):
    client, actor, product, original, url, data = correction_review
    services.register_stock_out(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity=1,
        movement_type="LOSS",
        reason="Perda após revisão",
    )
    response = client.post(url, data)
    assert response.status_code == 200
    assert "Estoque alterado após revisão" in response.context["form"].non_field_errors()[0]
    assert not original.corrections.exists()
    assert StockBalance.objects.get(product=product).physical_quantity == 9
    response = client.post(
        url, {key: value for key, value in data.items() if key not in ("confirm", "review_token")}
    )
    assert response.context["preview"]["expected_version"] == 2
    response = client.post(
        url,
        {
            **data,
            "expected_version": "2",
            "review_token": response.context["review_token"],
        },
    )
    assert response.status_code == 302
    assert StockBalance.objects.get(product=product).physical_quantity == 7


def test_position_purchase_and_movement_filters(inventory_client):
    client, actor, product = inventory_client
    position_url = reverse("inventory:position")
    assert "Indisponível" in client.get(position_url).content.decode()
    purchase = services.register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "purchase_date": "2026-12-01",
            "items": [{"product_id": product.pk, "quantity": 2, "unit_cost": Decimal("3")}],
        },
    )
    position = client.get(position_url, {"q": product.sku}, HTTP_HX_REQUEST="true")
    assert len(position.context["object_list"]) == 1
    assert "R$ 3,00" in position.content.decode()
    assert b"<html" not in position.content
    actor.preferences = {"cost_display": "full"}
    actor.save(update_fields=["preferences"])
    full = client.get(position_url, {"q": product.sku}, HTTP_HX_REQUEST="true")
    assert "R$ 3,000000" in full.content.decode()
    assert not client.get(position_url, {"q": "missing"}).context["object_list"]
    assert not client.get(position_url, {"status": "low"}).context["object_list"]
    purchase_url = reverse("inventory:purchase_list")
    assert list(
        client.get(purchase_url, {"from": "2026-12-01", "to": "2026-12-01"}).context["object_list"]
    ) == [purchase]
    assert not client.get(purchase_url, {"from": "invalid"}).context["object_list"]
    movement_url = reverse("inventory:movement_list")
    movement = purchase.items.get().movements.get()
    day = timezone.localdate(movement.created_at).isoformat()
    assert list(
        client.get(
            movement_url,
            {"product": product.pk, "type": "PURCHASE", "from": day, "to": day},
        ).context["object_list"]
    ) == [movement]
    assert not client.get(movement_url, {"type": "LOSS"}).context["object_list"]
    assert not client.get(movement_url, {"to": "invalid"}).context["object_list"]
    assert not client.get(movement_url, {"to": "9999-12-31"}).context["object_list"]
    assert client.get(reverse("inventory:purchase_detail", args=[purchase.pk])).status_code == 200
    assert client.get(reverse("inventory:movement_detail", args=[movement.pk])).status_code == 200
    client.logout()
    for name, pk in (
        ("purchase_detail", purchase.pk),
        ("movement_detail", movement.pk),
        ("correction", movement.pk),
    ):
        assert client.get(reverse(f"inventory:{name}", args=[pk])).status_code == 302


def test_stock_action_forms_write_only_valid_commands(inventory_client):
    client, actor, product = inventory_client
    for name in ("purchase_create", "initial", "stock_out", "adjust"):
        assert client.get(reverse(f"inventory:{name}")).status_code == 200
    common = {"product": product.pk, "request_id": str(uuid.uuid4())}
    initial = {"quantity": 3, "unit_cost": "2"}
    assert client.post(reverse("inventory:initial"), {**common, **initial}).status_code == 302
    invalid_out = {
        "product": product.pk,
        "request_id": str(uuid.uuid4()),
        "quantity": 4,
        "movement_type": "INTERNAL_USE",
        "reason": "Consumo",
    }
    response = client.post(reverse("inventory:stock_out"), invalid_out)
    assert response.status_code == 200
    assert response.context["form"].non_field_errors()
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 3
    assert (
        client.post(reverse("inventory:stock_out"), {**invalid_out, "quantity": 1}).status_code
        == 302
    )
    adjustment = {
        "product": product.pk,
        "request_id": str(uuid.uuid4()),
        "value_delta": "1",
        "reason": "Custo revisado",
    }
    assert client.post(reverse("inventory:adjust"), adjustment).status_code == 302
    assert StockBalance.objects.get(pk=product.pk).stock_value == Decimal("5")
    response = client.post(
        reverse("inventory:initial"), {**common, "request_id": str(uuid.uuid4()), **initial}
    )
    assert response.status_code == 200
    assert response.context["form"].non_field_errors()
    assert client.post(reverse("inventory:adjust"), {}).context["form"].errors


def test_stock_post_requires_csrf(inventory_client):
    from django.test import Client

    _, actor, product = inventory_client
    client = Client(enforce_csrf_checks=True)
    client.force_login(actor)
    assert (
        client.post(
            reverse("inventory:initial"),
            {"product": product.pk, "request_id": str(uuid.uuid4()), "quantity": 1, "unit_cost": 1},
        ).status_code
        == 403
    )
    assert not product.stock_movements.exists()


def test_catalog_form_accepts_optional_initial_balance_and_rolls_back(inventory_client):
    from apps.catalog.models import Product
    from apps.core.models import OperationRequest

    client, actor, product = inventory_client
    data = {
        "name": "Produto com saldo inicial",
        "category": product.category_id,
        "is_sellable": "on",
        "sale_price": "10",
        "minimum_stock": 0,
        "target_stock": 0,
        "request_id": str(uuid.uuid4()),
        "initial_quantity": 3,
        "initial_unit_cost": "2",
    }
    url = reverse("catalog:product_create")
    response = client.post(url, {**data, "initial_unit_cost": ""})
    assert response.status_code == 200
    assert "initial_unit_cost" in response.context["form"].errors
    assert not Product.objects.filter(name=data["name"]).exists()
    assert client.post(url, data).status_code == 302
    created = Product.objects.get(name=data["name"])
    assert (created.stock_balance.physical_quantity, created.stock_balance.stock_value) == (3, 6)
    assert created.stock_movements.get().movement_type == "INITIAL_BALANCE"
    failed = {**data, "name": "Rollback inicial", "request_id": str(uuid.uuid4())}
    before = StockMovement.objects.count()
    with patch("apps.catalog.services.record_event", side_effect=RuntimeError("Audit failed")):
        with pytest.raises(RuntimeError, match="Audit failed"):
            client.post(url, failed)
    assert not Product.objects.filter(name=failed["name"]).exists()
    assert not OperationRequest.objects.filter(pk=failed["request_id"]).exists()
    assert StockMovement.objects.count() == before


def test_purchase_form_starts_with_one_line_and_ignores_deleted_line(inventory_client):
    client, actor, product = inventory_client
    url = reverse("inventory:purchase_create")
    response = client.get(url)
    assert response.context["formset"].total_form_count() == 1
    assert "Remover" in response.content.decode()
    data = {
        "request_id": str(uuid.uuid4()),
        "purchase_date": "2026-12-01",
        "items-TOTAL_FORMS": "2",
        "items-INITIAL_FORMS": "0",
        "items-0-product": product.pk,
        "items-0-quantity": "2",
        "items-0-unit_cost": "1.00",
        "items-1-product": product.pk,
        "items-1-quantity": "3",
        "items-1-unit_cost": "1.00",
        "items-1-DELETE": "on",
    }
    response = client.post(url, data)
    assert response.status_code == 200
    assert response.context["total"] == Decimal("2.00")
