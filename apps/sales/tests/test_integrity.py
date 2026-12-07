"""PostgreSQL protections for completed sales and their history."""

import uuid
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.utils import timezone

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.services import register_purchase
from apps.sales import services
from apps.sales.models import PaymentEvent, Sale, SaleItem, SalePayment

pytestmark = pytest.mark.django_db


@pytest.fixture
def completed(actor, product):
    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 2,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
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


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="sales-integrity")


@pytest.fixture
def product(actor):
    category = Category.objects.create(name="Integridade vendas")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto integridade",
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


@pytest.mark.parametrize("model", [Sale, SaleItem, SalePayment, PaymentEvent])
@pytest.mark.parametrize("action", ["update", "delete"])
@pytest.mark.parametrize("access", ["orm", "sql"])
def test_completed_sale_history_is_immutable(completed, model, action, access):
    objects = {
        Sale: completed,
        SaleItem: completed.items.get(),
        SalePayment: completed.payments.get(),
        PaymentEvent: completed.payment_events.get(),
    }
    instance = objects[model]
    with pytest.raises(DatabaseError), transaction.atomic():
        if access == "orm":
            queryset = model.objects.filter(pk=instance.pk)
            if action == "update":
                queryset.update(id=instance.pk)
            else:
                queryset.delete()
        else:
            table = connection.ops.quote_name(model._meta.db_table)
            with connection.cursor() as cursor:
                if action == "update":
                    cursor.execute(f"UPDATE {table} SET id = id WHERE id = %s", [instance.pk])
                else:
                    cursor.execute(f"DELETE FROM {table} WHERE id = %s", [instance.pk])


def test_draft_can_be_edited_but_not_after_completion(actor, product):
    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 1,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    services.update_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        data={
            "sale_date": sale.sale_date,
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 2,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    preview = services.completion_preview(sale=Sale.objects.get(pk=sale.pk), actor=actor)
    completed = services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=preview["version"],
        payments=[{"payment_method": "PIX", "amount": Decimal("60")}],
        review_token=preview["review_token"],
    )
    with pytest.raises(ValidationError, match="Somente rascunhos"):
        services.update_draft(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=completed.pk,
            expected_version=completed.version,
            data={"items": []},
        )


def test_cancel_transition_preserves_totals_and_allows_refund_event(completed, actor):
    from apps.sales.models import SaleCancellationItem

    item = completed.items.get()
    SaleCancellationItem.objects.create(
        sale=completed,
        sale_item=item,
        returned_quantity=item.quantity,
        returned_cost=item.cost_total,
    )
    operation = completed.payment_events.get().operation
    PaymentEvent.objects.create(
        sale=completed,
        event_type=PaymentEvent.Type.REFUND,
        payment_method=SalePayment.Method.CASH,
        amount=Decimal("10"),
        effective_date=timezone.localdate(),
        operation=operation,
        created_by=actor,
        notes="Reembolso parcial",
    )
    Sale.objects.filter(pk=completed.pk).update(
        status=Sale.Status.CANCELLED,
        cancelled_at=timezone.now(),
        cancelled_by=actor,
        cancellation_reason="Cliente desistiu",
        version=completed.version + 1,
    )
    completed.refresh_from_db()
    assert completed.status == Sale.Status.CANCELLED
    assert completed.cancelled_by == actor
    assert completed.payment_events.filter(event_type=PaymentEvent.Type.REFUND).count() == 1


def test_cancel_transition_rejects_financial_changes(completed, actor):
    with pytest.raises(DatabaseError, match="immutable"), transaction.atomic():
        Sale.objects.filter(pk=completed.pk).update(
            status=Sale.Status.CANCELLED,
            net_total=Decimal("1.00"),
            cancelled_at=timezone.now(),
            cancelled_by=actor,
            cancellation_reason="Tentativa",
        )


def test_cancelled_status_requires_actor_and_time(completed, actor):
    from apps.sales.models import SaleCancellationItem

    item = completed.items.get()
    SaleCancellationItem.objects.create(
        sale=completed,
        sale_item=item,
        returned_quantity=item.quantity,
        returned_cost=item.cost_total,
    )
    with pytest.raises(IntegrityError, match="sale_status_consistent"), transaction.atomic():
        Sale.objects.filter(pk=completed.pk).update(status=Sale.Status.CANCELLED)


def test_direct_cancel_without_decomposition_is_rejected(completed, actor):
    with pytest.raises(DatabaseError, match="decomposition"), transaction.atomic():
        Sale.objects.filter(pk=completed.pk).update(
            status=Sale.Status.CANCELLED,
            cancelled_at=timezone.now(),
            cancelled_by=actor,
            cancellation_reason="Sem decomposição",
        )


def test_completed_sale_rejects_receipt_event(completed, actor):
    operation = completed.payment_events.get().operation
    with pytest.raises(DatabaseError, match="immutable"), transaction.atomic():
        PaymentEvent.objects.create(
            sale=completed,
            event_type=PaymentEvent.Type.RECEIPT,
            payment_method=SalePayment.Method.CASH,
            amount=Decimal("999"),
            effective_date=timezone.localdate(),
            operation=operation,
            created_by=actor,
        )


def test_completed_payment_cannot_move_to_draft(completed, actor, product):
    draft = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 1,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    payment = completed.payments.get()
    with pytest.raises(DatabaseError, match="immutable"), transaction.atomic():
        SalePayment.objects.filter(pk=payment.pk).update(sale=draft)


def test_sale_movement_cannot_be_corrected(completed, actor):
    from apps.inventory import services as inventory_services
    from apps.inventory.models import StockBalance

    movement = completed.items.get().movements.get()
    before = StockBalance.objects.get(pk=movement.product_id)
    with pytest.raises(ValidationError, match="cancelamento ou troca"):
        inventory_services.preview_correction(movement_id=movement.pk)
    with pytest.raises(ValidationError, match="cancelamento ou troca"):
        inventory_services.correct_movement(
            actor=actor,
            request_id=uuid.uuid4(),
            movement_id=movement.pk,
            expected_version=movement.stock_version,
            reason="Tentativa",
        )
    after = StockBalance.objects.get(pk=movement.product_id)
    assert (after.physical_quantity, after.stock_value) == (
        before.physical_quantity,
        before.stock_value,
    )


def test_replacement_link_is_unique(actor, product):
    def new_draft():
        return services.create_draft(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "sale_date": timezone.localdate(),
                "items": [
                    {
                        "product_id": product.pk,
                        "quantity": 1,
                        "unit_price": Decimal("30"),
                        "discount_type": "NONE",
                        "discount_input": 0,
                    }
                ],
            },
        )

    original, first, second = new_draft(), new_draft(), new_draft()
    Sale.objects.filter(pk=first.pk).update(replacement_of=original)
    with pytest.raises(IntegrityError, match="sale_single_replacement"), transaction.atomic():
        Sale.objects.filter(pk=second.pk).update(replacement_of=original)

    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 1,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    with pytest.raises(IntegrityError, match="sale_net_equation"), transaction.atomic():
        Sale.objects.filter(pk=sale.pk).update(net_total=Decimal("999"))
    with pytest.raises(IntegrityError, match="sale_payment_positive"), transaction.atomic():
        SalePayment.objects.create(sale=sale, payment_method="CASH", amount=Decimal("0"))
    with pytest.raises(IntegrityError, match="sale_item_gross_equation"), transaction.atomic():
        SaleItem.objects.filter(pk=sale.items.get().pk).update(gross_total=Decimal("99"))
