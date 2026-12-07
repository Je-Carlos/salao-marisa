"""Cancellation of completed sales: decomposition, refunds and history."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection
from django.utils import timezone

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.models import StockBalance, StockMovement
from apps.inventory.services import register_purchase
from apps.sales import services
from apps.sales.models import PaymentEvent, Sale, SaleCancellationItem

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="sales-cancel")


@pytest.fixture
def product(actor):
    category = Category.objects.create(name="Cancelamento")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Máscara",
            "category": category,
            "sale_price": Decimal("30"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={"items": [{"product_id": product.pk, "quantity": 10, "unit_cost": Decimal("20")}]},
    )
    return product


def completed_sale(actor, product, quantity=2, unit_price=Decimal("30"), request_id=None):
    sale = services.create_draft(
        actor=actor,
        request_id=request_id or uuid.uuid4(),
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


def cancellation_items(sale, returned=0, lost=0):
    item = sale.items.get()
    return [{"sale_item_id": item.pk, "returned_quantity": returned, "lost_quantity": lost}]


def test_cancel_returns_eligible_units_at_historical_cost_and_separates_loss(actor, product):
    sale = completed_sale(actor, product, quantity=2)
    item = sale.items.get()
    sale_movement_pk = item.movements.get().pk
    result = services.cancel_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        reason="Cliente desistiu",
        items=cancellation_items(sale, returned=1, lost=1),
        refund_justification="Sem reembolso; unidade perdida",
    )
    balance = StockBalance.objects.get(pk=product.pk)
    assert (balance.physical_quantity, balance.stock_value) == (9, Decimal("180"))
    detail = SaleCancellationItem.objects.get(sale=result)
    assert (detail.returned_quantity, detail.kept_quantity, detail.lost_quantity) == (1, 0, 1)
    assert detail.returned_cost + detail.kept_cost + detail.lost_cost == item.cost_total
    assert detail.returned_cost == Decimal("20.000000")
    assert detail.lost_cost == Decimal("20.000000")
    returns = StockMovement.objects.filter(movement_type="SALE_RETURN")
    assert returns.count() == 1
    assert (returns.get().quantity_delta, returns.get().value_delta) == (1, Decimal("20"))
    assert not StockMovement.objects.filter(
        movement_type__in=["LOSS", "SALE"], pk__gt=sale_movement_pk
    ).exists()
    assert result.status == Sale.Status.CANCELLED
    assert result.cancelled_by == actor


def test_cancel_requires_reason_refund_or_justification(actor, product):
    sale = completed_sale(actor, product)
    base = {
        "actor": actor,
        "request_id": uuid.uuid4(),
        "sale_id": sale.pk,
        "expected_version": sale.version,
        "items": cancellation_items(sale, returned=2),
    }
    with pytest.raises(ValidationError, match="motivo do cancelamento"):
        services.cancel_sale(**base, reason=" ", refund_justification="Sem reembolso")
    with pytest.raises(ValidationError, match="reembolso efetuado"):
        services.cancel_sale(**base, reason="Cliente desistiu")
    cancelled = services.cancel_sale(
        **base, reason="Cliente desistiu", refund_justification="Cortesia sem devolução"
    )
    assert cancelled.status == Sale.Status.CANCELLED


def test_cancel_records_refund_events_and_blocks_second_cancel(actor, product):
    sale = completed_sale(actor, product)
    services.cancel_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        reason="Devolução integral",
        items=cancellation_items(sale, returned=2),
        refunds=[{"payment_method": "CASH", "amount": Decimal("60")}],
    )
    refunds = PaymentEvent.objects.filter(sale=sale, event_type=PaymentEvent.Type.REFUND)
    assert [(event.payment_method, event.amount) for event in refunds] == [("CASH", Decimal("60"))]
    sale.refresh_from_db()
    with pytest.raises(ValidationError, match="já cancelada|Cancelada"):
        services.cancel_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            reason="Segundo cancelamento",
            items=cancellation_items(sale, returned=2),
            refund_justification="Nada",
        )


def test_cancel_replay_is_idempotent(actor, product):
    sale = completed_sale(actor, product)
    request_id = uuid.uuid4()
    kwargs = {
        "actor": actor,
        "request_id": request_id,
        "sale_id": sale.pk,
        "expected_version": sale.version,
        "reason": "Arrependimento",
        "items": cancellation_items(sale, returned=2),
        "refund_justification": "Sem reembolso",
    }
    first = services.cancel_sale(**kwargs)
    second = services.cancel_sale(**kwargs)
    assert second.pk == first.pk
    assert StockMovement.objects.filter(movement_type="SALE_RETURN").count() == 1
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 10


def test_cancel_requires_every_item_and_rejects_kept_units(actor, product):
    sale = completed_sale(actor, product, quantity=2)
    with pytest.raises(ValidationError, match="Decomponha todos"):
        services.cancel_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            reason="Teste",
            items=[],
            refund_justification="Sem reembolso",
        )
    with pytest.raises(ValidationError, match="mantido"):
        services.cancel_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            reason="Teste",
            items=cancellation_items(sale, returned=1),
            refund_justification="Sem reembolso",
        )


def test_cancel_splits_residual_cost_exactly(actor, product):
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={"items": [{"product_id": product.pk, "quantity": 3, "unit_cost": Decimal("3.3333")}]},
    )
    sale = completed_sale(actor, product, quantity=3)
    item = sale.items.get()
    services.cancel_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        reason="Devolução",
        items=cancellation_items(sale, returned=1, lost=2),
        refund_justification="Perda de duas unidades",
    )
    detail = SaleCancellationItem.objects.get(sale=sale)
    assert detail.returned_cost + detail.kept_cost + detail.lost_cost == item.cost_total
    assert detail.returned_cost > 0 and detail.lost_cost > 0


def test_cancel_rejects_refund_above_net_total(actor, product):
    sale = completed_sale(actor, product)
    with pytest.raises(ValidationError, match="Reembolso"):
        services.cancel_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            reason="Teste",
            items=cancellation_items(sale, returned=2),
            refunds=[{"payment_method": "PIX", "amount": Decimal("99")}],
        )


def test_cancel_refund_cannot_exceed_returned_value_or_use_new_method(actor, product):
    sale = completed_sale(actor, product, quantity=2)
    with pytest.raises(ValidationError, match="Reembolso"):
        services.cancel_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            reason="Teste",
            items=cancellation_items(sale, returned=1, lost=1),
            refunds=[{"payment_method": "CASH", "amount": Decimal("60")}],
        )
    with pytest.raises(ValidationError, match="não utilizada"):
        services.cancel_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            reason="Teste",
            items=cancellation_items(sale, returned=2),
            refunds=[{"payment_method": "PIX", "amount": Decimal("60")}],
        )


def test_cancel_rolls_back_when_audit_fails(actor, product):
    sale = completed_sale(actor, product)

    def fail(**kwargs):
        assert StockMovement.objects.filter(movement_type="SALE_RETURN").exists()
        raise RuntimeError("audit unavailable")

    with (
        patch("apps.sales.services.record_event", side_effect=fail),
        pytest.raises(RuntimeError, match="audit unavailable"),
    ):
        services.cancel_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            reason="Teste",
            items=cancellation_items(sale, returned=2),
            refund_justification="Sem reembolso",
        )
    sale.refresh_from_db()
    assert sale.status == Sale.Status.COMPLETED
    assert not StockMovement.objects.filter(movement_type="SALE_RETURN").exists()
    assert not SaleCancellationItem.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_concurrent_cancellations_allow_only_one(actor, product):
    assert connection.vendor == "postgresql"
    sale = completed_sale(actor, product)
    barrier = Barrier(2)

    def worker():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            try:
                result = services.cancel_sale(
                    actor=actor,
                    request_id=uuid.uuid4(),
                    sale_id=sale.pk,
                    expected_version=sale.version,
                    reason="Concorrência",
                    items=cancellation_items(sale, returned=2),
                    refund_justification="Sem reembolso",
                )
            except ValidationError as error:
                return None, error.messages
            return result.pk, []
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))
    assert sum(pk is not None for pk, _ in results) == 1
    assert StockMovement.objects.filter(movement_type="SALE_RETURN").count() == 1
