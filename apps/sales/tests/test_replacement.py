"""Linked replacement sales: only physical differences move and charge."""

import uuid
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.costing import rounded
from apps.inventory.models import StockBalance, StockMovement
from apps.inventory.services import register_purchase
from apps.sales import services
from apps.sales.models import PaymentEvent, Sale, SaleCancellationItem

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="sales-replacement")


@pytest.fixture
def catalog(actor):
    category = Category.objects.create(name="Trocas")
    products = [
        create_product(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "name": name,
                "category": category,
                "sale_price": Decimal("30"),
                "minimum_stock": 0,
                "target_stock": 0,
            },
        )
        for name in ("Shampoo", "Condicionador")
    ]
    for product in products:
        register_purchase(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "items": [{"product_id": product.pk, "quantity": 10, "unit_cost": Decimal("20")}]
            },
        )
    return products


def completed_sale(actor, product, quantity, unit_price):
    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "discount_type": "NONE",
                    "discount_input": Decimal("0"),
                }
            ],
        },
    )
    preview = services.completion_preview(sale=sale, actor=actor)
    return services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        payments=[{"payment_method": "CASH", "amount": sale.net_total}],
        review_token=preview["review_token"],
    )


def decomposition(sale, returned=0, lost=0):
    item = sale.items.get()
    return [{"sale_item_id": item.pk, "returned_quantity": returned, "lost_quantity": lost}]


def test_replacement_moves_only_new_units_and_charges_only_difference(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("65"))
    balance_after_sale = StockBalance.objects.get(pk=product.pk)
    assert (balance_after_sale.physical_quantity, balance_after_sale.stock_value) == (
        8,
        Decimal("160"),
    )
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Troca por unidade nova",
        items=decomposition(original, returned=1),
        new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("85")}],
        complement_payments=[{"payment_method": "CASH", "amount": Decimal("20")}],
    )
    original.refresh_from_db()
    assert original.status == Sale.Status.CANCELLED
    assert replacement.status == Sale.Status.COMPLETED
    assert replacement.replacement_of_id == original.pk
    assert replacement.net_total == Decimal("150.00")
    payments = replacement.payments.order_by("pk")
    assert [payment.amount for payment in payments] == [Decimal("130.00"), Decimal("20.00")]
    assert payments[0].origin_payment_id == original.payments.get().pk
    assert payments[1].origin_payment_id is None
    receipts = PaymentEvent.objects.filter(sale=replacement, event_type=PaymentEvent.Type.RECEIPT)
    assert [event.amount for event in receipts] == [Decimal("20.00")]
    assert not PaymentEvent.objects.filter(
        sale=original, event_type=PaymentEvent.Type.REFUND
    ).exists()
    balance = StockBalance.objects.get(pk=product.pk)
    assert (balance.physical_quantity, balance.stock_value) == (8, Decimal("160"))
    assert StockMovement.objects.filter(movement_type="SALE_RETURN").count() == 1
    assert StockMovement.objects.filter(movement_type="SALE").count() == 2
    detail = SaleCancellationItem.objects.get(sale=original)
    assert (detail.returned_quantity, detail.kept_quantity) == (1, 1)
    item = replacement.items.get()
    assert item.quantity == 2
    assert item.cost_total == original.items.get().cost_total


def test_replacement_equal_value_creates_no_new_receipt(actor, catalog):
    first, second = catalog
    original = completed_sale(actor, first, quantity=2, unit_price=Decimal("30"))
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Troca de produto",
        items=decomposition(original, returned=2),
        new_items=[{"product_id": second.pk, "quantity": 2, "unit_price": Decimal("30")}],
    )
    assert replacement.net_total == Decimal("60.00")
    assert not PaymentEvent.objects.filter(
        sale=replacement, event_type=PaymentEvent.Type.RECEIPT
    ).exists()
    assert not PaymentEvent.objects.filter(
        sale=original, event_type=PaymentEvent.Type.REFUND
    ).exists()
    assert (StockBalance.objects.get(pk=first.pk).physical_quantity) == 10
    assert (StockBalance.objects.get(pk=second.pk).physical_quantity) == 8


def test_replacement_cheaper_records_refund(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Cliente ficou com uma unidade",
        items=decomposition(original, returned=1),
        new_items=[],
        refund_justification="Diferença devolvida em dinheiro",
    )
    assert replacement.net_total == Decimal("30.00")
    refunds = PaymentEvent.objects.filter(sale=original, event_type=PaymentEvent.Type.REFUND)
    assert [event.amount for event in refunds] == [Decimal("30.00")]
    assert replacement.payments.get().amount == Decimal("30.00")


def test_replacement_preserves_kept_cost_and_uses_current_cost_for_new_units(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    original_cost = original.items.get().cost_total
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={"items": [{"product_id": product.pk, "quantity": 2, "unit_cost": Decimal("30")}]},
    )
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Troca com unidade nova",
        items=decomposition(original, returned=0),
        new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("60")}],
        complement_payments=[{"payment_method": "PIX", "amount": Decimal("60")}],
    )
    item = replacement.items.get()
    new_movement = StockMovement.objects.get(movement_type="SALE", sale_item=item)
    expected_cost = original_cost + abs(new_movement.value_delta)
    assert item.cost_total == expected_cost
    assert item.unit_cost_snapshot == rounded(expected_cost / item.quantity)


def test_replacement_merges_kept_and_new_units_on_same_line(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Acrescentou uma unidade",
        items=decomposition(original, returned=0),
        new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("40")}],
        complement_payments=[{"payment_method": "CASH", "amount": Decimal("40")}],
    )
    item = replacement.items.get()
    assert item.quantity == 3
    assert item.net_total == Decimal("100.00")
    assert item.gross_total - item.discount_total - item.allocated_discount == item.net_total
    assert replacement.net_total == Decimal("100.00")
    assert replacement.payments.count() == 2


def test_replacement_requires_complement_and_positive_total(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    with pytest.raises(ValidationError, match="complemento"):
        services.create_replacement(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=original.pk,
            expected_version=original.version,
            reason="Troca",
            items=decomposition(original, returned=0),
            new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("40")}],
        )
    with pytest.raises(ValidationError, match="substituta"):
        services.create_replacement(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=original.pk,
            expected_version=original.version,
            reason="Devolução total",
            items=decomposition(original, returned=2),
            new_items=[],
        )


def test_replacement_rolls_back_when_audit_fails(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    before = StockBalance.objects.get(pk=product.pk)

    def fail(**kwargs):
        raise RuntimeError("audit unavailable")

    with (
        patch("apps.sales.services.record_event", side_effect=fail),
        pytest.raises(RuntimeError, match="audit unavailable"),
    ):
        services.create_replacement(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=original.pk,
            expected_version=original.version,
            reason="Troca",
            items=decomposition(original, returned=1),
            new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("40")}],
            complement_payments=[{"payment_method": "CASH", "amount": Decimal("10")}],
        )
    original.refresh_from_db()
    after = StockBalance.objects.get(pk=product.pk)
    assert original.status == Sale.Status.COMPLETED
    assert (after.physical_quantity, after.stock_value) == (
        before.physical_quantity,
        before.stock_value,
    )
    assert not Sale.objects.filter(replacement_of=original).exists()
    assert not SaleCancellationItem.objects.filter(sale=original).exists()


def test_replacement_replay_is_idempotent(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    request_id = uuid.uuid4()
    kwargs = {
        "actor": actor,
        "request_id": request_id,
        "sale_id": original.pk,
        "expected_version": original.version,
        "reason": "Troca",
        "items": decomposition(original, returned=2),
        "new_items": [{"product_id": product.pk, "quantity": 2, "unit_price": Decimal("30")}],
    }
    first = services.create_replacement(**kwargs)
    second = services.create_replacement(**kwargs)
    assert second.pk == first.pk
    assert Sale.objects.filter(replacement_of=original).count() == 1
    assert StockMovement.objects.filter(movement_type="SALE_RETURN").count() == 1


def test_replacement_cycle_is_rejected(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Troca",
        items=decomposition(original, returned=2),
        new_items=[{"product_id": product.pk, "quantity": 2, "unit_price": Decimal("30")}],
    )
    with pytest.raises(DatabaseError, match="immutable"), transaction.atomic():
        Sale.objects.filter(pk=original.pk).update(replacement_of=replacement)


def test_replacement_lost_unit_is_charged_without_refund(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Uma unidade não retornou",
        items=decomposition(original, lost=1),
        new_items=[],
    )
    assert replacement.net_total == Decimal("60.00")
    assert not PaymentEvent.objects.filter(
        sale=original, event_type=PaymentEvent.Type.REFUND
    ).exists()
    assert replacement.items.get().quantity == 2
    assert not StockMovement.objects.filter(movement_type="SALE_RETURN").exists()


def test_replacement_without_any_difference_is_rejected(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    with pytest.raises(ValidationError, match="diferença física ou comercial"):
        services.create_replacement(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=original.pk,
            expected_version=original.version,
            reason="Nada mudou",
            items=decomposition(original),
            new_items=[],
        )


def test_replacement_below_cost_requires_confirmation(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    with pytest.raises(ValidationError, match="abaixo do custo"):
        services.create_replacement(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=original.pk,
            expected_version=original.version,
            reason="Troca com item barato",
            items=decomposition(original),
            new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("1")}],
            complement_payments=[{"payment_method": "CASH", "amount": Decimal("1")}],
        )
    replacement = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Troca com item barato confirmada",
        items=decomposition(original),
        new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("1")}],
        complement_payments=[{"payment_method": "CASH", "amount": Decimal("1")}],
        below_cost_confirmed=True,
    )
    assert replacement.below_cost_confirmed_by_id == actor.pk
    assert replacement.below_cost_confirmed_at is not None


def test_replacement_chain_cannot_cancel_the_original_twice(actor, catalog):
    product = catalog[0]
    original = completed_sale(actor, product, quantity=2, unit_price=Decimal("30"))
    first = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=original.pk,
        expected_version=original.version,
        reason="Primeira troca",
        items=decomposition(original, returned=2),
        new_items=[{"product_id": product.pk, "quantity": 2, "unit_price": Decimal("30")}],
    )
    second = services.create_replacement(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=first.pk,
        expected_version=first.version,
        reason="Segunda troca",
        items=decomposition(first, returned=2),
        new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("25")}],
        refund_justification="Diferença devolvida",
    )
    assert second.replacement_of_id == first.pk
    assert second.net_total == Decimal("25.00")
    with pytest.raises(ValidationError, match="já cancelada"):
        services.create_replacement(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=original.pk,
            expected_version=original.version,
            reason="Terceira tentativa",
            items=decomposition(original, returned=2),
            new_items=[{"product_id": product.pk, "quantity": 1, "unit_price": Decimal("25")}],
        )
    assert Sale.objects.filter(replacement_of=original).count() == 1
