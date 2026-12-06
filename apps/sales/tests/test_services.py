import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from threading import Barrier

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import close_old_connections
from django.utils import timezone

from apps.catalog.models import Category
from apps.catalog.services import create_product, update_product
from apps.inventory.costing import MAX_COMMERCIAL
from apps.inventory.models import StockBalance, StockMovement, StockReservation
from apps.inventory.services import register_purchase
from apps.sales import services
from apps.sales.models import Sale, SalePayment

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="sales-owner")


@pytest.fixture
def product(actor):
    category = Category.objects.create(name="Vendas")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Shampoo",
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


def draft(actor, product, quantity=4, unit_price=Decimal("30"), request_id=None, **extra):
    data = {
        "customer_name": "Cliente",
        "sale_date": timezone.localdate(),
        "general_discount_type": "NONE",
        "general_discount_input": Decimal("0"),
        "items": [
            {
                "product_id": product.pk,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_type": extra.pop("discount_type", "NONE"),
                "discount_input": extra.pop("discount_input", Decimal("0")),
            }
        ],
        **extra,
    }
    return services.create_draft(actor=actor, request_id=request_id or uuid.uuid4(), data=data)


def finalize(actor, sale, payments=None, token=True):
    preview = services.completion_preview(sale=sale, actor=actor)
    return services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        payments=payments or [{"payment_method": "CASH", "amount": sale.net_total}],
        review_token=preview["review_token"] if token else None,
    )


def test_draft_reserves_without_moving_stock(actor, product):
    sale = draft(actor, product, 4)
    balance = StockBalance.objects.get(pk=product.pk)
    assert (balance.physical_quantity, balance.reserved_quantity, balance.available_quantity) == (
        10,
        4,
        6,
    )
    assert sale.status == Sale.Status.DRAFT
    assert sale.net_total == Decimal("120")
    assert StockReservation.objects.get(sale=sale, product=product).quantity == 4
    assert not StockMovement.objects.filter(movement_type="SALE").exists()
    assert not SalePayment.objects.exists()


def test_edit_uses_own_reservation_and_updates_atomically(actor, product):
    sale = draft(actor, product, 4)
    sale = services.update_draft(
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
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 2
    sale = services.update_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        data={
            "sale_date": sale.sale_date,
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 10,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 10
    with pytest.raises(ValidationError, match="disponível"):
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
                        "quantity": 11,
                        "unit_price": Decimal("30"),
                        "discount_type": "NONE",
                        "discount_input": 0,
                    }
                ],
            },
        )
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 10


def test_discard_releases_and_preserves_draft_history(actor, product):
    sale = draft(actor, product, 4)
    discarded = services.discard_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
    )
    assert discarded.status == Sale.Status.DISCARDED
    assert discarded.items.count() == 1
    assert not StockReservation.objects.filter(sale=sale).exists()
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 0
    with pytest.raises(ValidationError, match="Somente rascunhos"):
        services.discard_draft(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=discarded.version,
        )


def test_version_conflict_detected(actor, product):
    sale = draft(actor, product, 4)
    data = {
        "sale_date": sale.sale_date,
        "items": [
            {
                "product_id": product.pk,
                "quantity": 3,
                "unit_price": Decimal("30"),
                "discount_type": "NONE",
                "discount_input": 0,
            }
        ],
    }
    services.update_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        data=data,
    )
    with pytest.raises(ValidationError, match="outra sessão"):
        services.update_draft(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            data=data,
        )


def test_finalize_consumes_reservation_and_writes_history(actor, product):
    sale = draft(actor, product, 4)
    completed = finalize(actor, sale)
    balance = StockBalance.objects.get(pk=product.pk)
    assert completed.status == Sale.Status.COMPLETED
    assert (balance.physical_quantity, balance.reserved_quantity, balance.stock_value) == (
        6,
        0,
        Decimal("120"),
    )
    movement = StockMovement.objects.get(movement_type="SALE")
    assert (movement.quantity_delta, movement.value_delta) == (-4, Decimal("-80"))
    assert movement.sale_item_id == completed.items.get().pk
    item = completed.items.get()
    assert (item.unit_cost_snapshot, item.cost_total) == (Decimal("20"), Decimal("80"))
    assert completed.payments.get().amount == Decimal("120")
    assert completed.payment_events.get().event_type == "RECEIPT"
    assert completed.completed_by_id == actor.pk
    assert completed.completed_at is not None


def test_finalize_requires_exact_payment_sum_and_positive_total(actor, product):
    sale = draft(actor, product, 4)
    with pytest.raises(ValidationError, match="soma dos pagamentos"):
        finalize(actor, sale, payments=[{"payment_method": "CASH", "amount": Decimal("100")}])
    assert sale.status == Sale.Status.DRAFT
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 4
    free = draft(
        actor,
        product,
        1,
        discount_type="PERCENT",
        discount_input=Decimal("100"),
    )
    assert free.net_total == 0
    with pytest.raises(ValidationError, match="zerada"):
        finalize(actor, free)


def test_below_cost_requires_review_and_revalidates_values(actor, product):
    sale = draft(actor, product, 2, unit_price=Decimal("10"))
    preview = services.completion_preview(sale=sale, actor=actor)
    assert preview["below_cost"] is True
    with pytest.raises(ValidationError, match="Confirme a revisão"):
        finalize(actor, sale, token=False)
    stale = preview["review_token"]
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
                    "unit_price": Decimal("11"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    sale.refresh_from_db()
    with pytest.raises(ValidationError, match="mudaram"):
        services.finalize_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            payments=[{"payment_method": "CASH", "amount": sale.net_total}],
            review_token=stale,
        )
    completed = finalize(actor, sale)
    assert completed.below_cost_confirmed_by_id == actor.pk
    assert completed.below_cost_confirmed_at is not None


def test_general_discount_uses_largest_remainder_exactly(actor, product):
    second = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Condicionador",
            "category": product.category,
            "sale_price": Decimal("10"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    third = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Máscara",
            "category": product.category,
            "sale_price": Decimal("10"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    for item in (second, third):
        register_purchase(
            actor=actor,
            request_id=uuid.uuid4(),
            data={"items": [{"product_id": item.pk, "quantity": 10, "unit_cost": Decimal("5")}]},
        )
    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "general_discount_type": "FIXED",
            "general_discount_input": Decimal("0.10"),
            "items": [
                {
                    "product_id": item.pk,
                    "quantity": 1,
                    "unit_price": Decimal("10"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
                for item in (product, second, third)
            ],
        },
    )
    allocations = list(sale.items.order_by("pk").values_list("allocated_discount", flat=True))
    assert allocations == [Decimal("0.04"), Decimal("0.03"), Decimal("0.03")]
    assert sum(allocations) == sale.general_discount_total == Decimal("0.10")
    assert sale.net_total == Decimal("29.90")


def test_catalog_price_change_requires_fresh_review(actor, product):
    sale = draft(actor, product, 1)
    preview = services.completion_preview(sale=sale, actor=actor)
    assert preview["catalog_changed"] is False
    update_product(
        actor=actor,
        product_id=product.pk,
        data={
            "name": product.name,
            "category": product.category,
            "sale_price": Decimal("35"),
            "is_sellable": True,
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    with pytest.raises(ValidationError, match="mudaram"):
        services.finalize_sale(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            payments=[{"payment_method": "CASH", "amount": sale.net_total}],
            review_token=preview["review_token"],
        )
    sale.refresh_from_db()
    fresh = services.completion_preview(sale=sale, actor=actor)
    assert fresh["catalog_changed"] is True
    completed = services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        payments=[{"payment_method": "CASH", "amount": sale.net_total}],
        review_token=fresh["review_token"],
    )
    item = completed.items.get()
    assert item.catalog_unit_price == Decimal("30")
    assert item.unit_price == Decimal("30")


def test_fixed_discount_rounds_to_cents(actor, product):
    sale = draft(
        actor,
        product,
        1,
        unit_price=Decimal("10"),
        discount_type="FIXED",
        discount_input=Decimal("1.2345"),
    )
    item = sale.items.get()
    assert item.discount_total == Decimal("1.23")
    assert item.net_total == Decimal("8.77")


def test_sale_total_overflow_rejected(actor, product):
    with pytest.raises(ValidationError):
        draft(actor, product, 2, unit_price=MAX_COMMERCIAL)
    assert not Sale.objects.exists()


def test_snapshots_survive_catalog_changes(actor, product):
    sale = finalize(actor, draft(actor, product, 2))
    item = sale.items.get()
    update_product(
        actor=actor,
        product_id=product.pk,
        data={
            "name": "Shampoo renomeado",
            "category": product.category,
            "sale_price": Decimal("45"),
            "is_sellable": True,
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    item.refresh_from_db()
    assert item.product_name_snapshot == "Shampoo"
    assert item.catalog_unit_price == Decimal("30")
    assert item.net_total == Decimal("60")
    assert item.category_name_snapshot == "Vendas"


def test_future_sale_date_rejected_and_past_allowed(actor, product):
    with pytest.raises(ValidationError, match="futura"):
        services.create_draft(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "sale_date": timezone.localdate() + timedelta(days=1),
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
    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate() - timedelta(days=5),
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
    assert sale.sale_date == timezone.localdate() - timedelta(days=5)


def test_idempotent_create_finalize_and_divergent_replay(actor, product):
    key = uuid.uuid4()
    first = draft(actor, product, 2, request_id=key)
    assert draft(actor, product, 2, request_id=key).pk == first.pk
    with pytest.raises(ValidationError, match="conteúdo diferente"):
        draft(actor, product, 3, request_id=key)
    preview = services.completion_preview(sale=first, actor=actor)
    finalize_key = uuid.uuid4()
    completed = services.finalize_sale(
        actor=actor,
        request_id=finalize_key,
        sale_id=first.pk,
        expected_version=first.version,
        payments=[{"payment_method": "PIX", "amount": first.net_total}],
        review_token=preview["review_token"],
    )
    replay = services.finalize_sale(
        actor=actor,
        request_id=finalize_key,
        sale_id=first.pk,
        expected_version=first.version,
        payments=[{"payment_method": "PIX", "amount": first.net_total}],
        review_token=preview["review_token"],
    )
    assert replay.pk == completed.pk
    assert StockMovement.objects.filter(movement_type="SALE").count() == 1
    with pytest.raises(ValidationError, match="conteúdo diferente"):
        services.finalize_sale(
            actor=actor,
            request_id=finalize_key,
            sale_id=first.pk,
            expected_version=first.version,
            payments=[{"payment_method": "CASH", "amount": first.net_total}],
            review_token=preview["review_token"],
        )


def test_completed_sale_is_not_editable_or_discardable(actor, product):
    sale = finalize(actor, draft(actor, product, 1))
    with pytest.raises(ValidationError, match="Somente rascunhos"):
        services.update_draft(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
            data={"items": []},
        )
    with pytest.raises(ValidationError, match="Somente rascunhos"):
        services.discard_draft(
            actor=actor,
            request_id=uuid.uuid4(),
            sale_id=sale.pk,
            expected_version=sale.version,
        )


def test_inactive_non_sellable_and_duplicate_products_rejected(actor, product):
    other = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Inativo",
            "category": product.category,
            "sale_price": Decimal("10"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    update_product(
        actor=actor,
        product_id=other.pk,
        data={
            "name": other.name,
            "category": other.category,
            "sale_price": Decimal("10"),
            "is_sellable": False,
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    with pytest.raises(ValidationError, match="comercializável"):
        draft(actor, other, 1)
    with pytest.raises(ValidationError, match="repetido"):
        services.create_draft(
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
                    },
                    {
                        "product_id": product.pk,
                        "quantity": 1,
                        "unit_price": Decimal("30"),
                        "discount_type": "NONE",
                        "discount_input": 0,
                    },
                ],
            },
        )


@pytest.mark.django_db(transaction=True)
def test_two_drafts_dispute_last_unit(actor, product):
    StockBalance.objects.filter(pk=product.pk).update(
        physical_quantity=1, stock_value=Decimal("20")
    )
    barrier = Barrier(2)

    def worker():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return draft(actor, product, 1).pk
        except ValidationError:
            return None
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))
    assert sum(result is not None for result in results) == 1
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 1


@pytest.mark.django_db(transaction=True)
def test_reconciliation_includes_reservations(actor, product):
    sale = draft(actor, product, 4)
    output = StringIO()
    call_command("reconcile_stock", stdout=output)
    assert '"reservation_sum": "PASS"' in output.getvalue()
    StockReservation.objects.filter(sale=sale).update(quantity=3)
    output = StringIO()
    from django.core.management.base import CommandError

    with pytest.raises(CommandError):
        call_command("reconcile_stock", stdout=output)
    assert '"error": "reservations"' in output.getvalue()
