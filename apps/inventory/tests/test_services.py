import uuid
from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import DatabaseError, transaction

from apps.catalog.models import Category, Supplier
from apps.catalog.services import create_product
from apps.inventory.models import Purchase, StockBalance, StockMovement
from apps.inventory.services import (
    adjust_stock,
    correct_movement,
    preview_correction,
    register_initial_balance,
    register_purchase,
    register_stock_out,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="stock-owner")


@pytest.fixture
def product(actor):
    category = Category.objects.create(name="Stock")
    return create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data=dict(
            name="Shampoo",
            category=category,
            sale_price=Decimal("30"),
            is_sellable=True,
            minimum_stock=0,
            target_stock=0,
        ),
    )


def buy(actor, product, quantity=10, unit_cost=Decimal("20"), request_id=None):
    return register_purchase(
        actor=actor,
        request_id=request_id or uuid.uuid4(),
        data={"items": [dict(product_id=product.pk, quantity=quantity, unit_cost=unit_cost)]},
    )


def out(actor, product, quantity, **extra):
    return register_stock_out(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity=quantity,
        movement_type=extra.pop("movement_type", "INTERNAL_USE"),
        reason="Uso",
        **extra,
    )


def correct(actor, movement, **extra):
    preview = preview_correction(movement_id=movement.pk, **extra)
    return correct_movement(
        actor=actor,
        request_id=uuid.uuid4(),
        movement_id=movement.pk,
        expected_version=preview["expected_version"],
        reason="Correção",
        **extra,
    )


@pytest.mark.django_db(transaction=True)
def test_purchase_average_and_last_unit(actor, product):
    buy(actor, product)
    buy(actor, product, unit_cost=Decimal("30"))
    balance = StockBalance.objects.get(pk=product.pk)
    assert (balance.physical_quantity, balance.stock_value, balance.average_cost) == (
        20,
        Decimal("500"),
        Decimal("25"),
    )
    out(actor, product, 20)
    balance.refresh_from_db()
    assert (balance.physical_quantity, balance.stock_value) == (0, 0)
    output = StringIO()
    call_command("reconcile_stock", stdout=output)
    assert '"issues": []' in output.getvalue()


def test_purchase_replay_and_group_rollback(actor, product):
    key = uuid.uuid4()
    assert buy(actor, product, request_id=key).pk == buy(actor, product, request_id=key).pk
    with pytest.raises(ValidationError):
        buy(actor, product, quantity=11, request_id=key)
    before = StockMovement.objects.count()
    with pytest.raises(ValidationError):
        register_purchase(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "items": [
                    dict(product_id=product.pk, quantity=2, unit_cost=Decimal("2")),
                    dict(product_id=product.pk, quantity=-1, unit_cost=Decimal("2")),
                ]
            },
        )
    assert StockMovement.objects.count() == before
    with (
        patch("apps.inventory.services.record_event", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        buy(actor, product)
    assert Purchase.objects.count() == 1


def test_purchase_without_date_replays_after_midnight(actor, product):
    key = uuid.uuid4()
    with patch("apps.inventory.services.timezone.localdate", return_value=date(2026, 12, 1)):
        original = buy(actor, product, request_id=key)
    with patch("apps.inventory.services.timezone.localdate", return_value=date(2026, 12, 2)):
        assert buy(actor, product, request_id=key).pk == original.pk
    assert original.purchase_date == date(2026, 12, 1)
    assert Purchase.objects.count() == 1
    assert StockBalance.objects.get(pk=product.pk).stock_version == 1


def test_purchase_effective_supplier_can_differ_from_preferred_and_is_snapshotted(actor, product):
    preferred = Supplier.objects.create(name="Preferencial")
    effective = Supplier.objects.create(name="Efetivo")
    product.preferred_supplier = preferred
    product.save(update_fields=["preferred_supplier"])
    purchase = register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "supplier_id": effective.pk,
            "items": [{"product_id": product.pk, "quantity": 1, "unit_cost": Decimal("2")}],
        },
    )
    effective.name = "Efetivo renomeado"
    effective.save(update_fields=["name"])
    purchase.refresh_from_db()
    assert purchase.supplier_id == effective.pk
    assert purchase.supplier_name_snapshot == "Efetivo"
    assert product.preferred_supplier_id == preferred.pk


def test_physical_compensation_uses_current_cost_not_original_value_ceiling(actor, product):
    original = buy(actor, product, quantity=2, unit_cost=Decimal("1")).items.get().movements.get()
    buy(actor, product, quantity=2, unit_cost=Decimal("9"))
    correction = correct(actor, original, quantity=1)
    assert correction.quantity_delta == -1
    assert correction.value_delta == Decimal("-5")
    assert correction.correction_mode == "COMPENSATION"
    assert (correction.quantity_after, correction.value_after) == (3, Decimal("15"))


def test_initial_never_repeated_even_after_reversal(actor, product):
    movement = register_initial_balance(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity=2,
        unit_cost=Decimal("3"),
    )
    correct(actor, movement)
    with pytest.raises(ValidationError):
        register_initial_balance(
            actor=actor,
            request_id=uuid.uuid4(),
            product_id=product.pk,
            quantity=2,
            unit_cost=Decimal("3"),
        )


def test_reservations_protected_and_history_immutable(actor, product):
    buy(actor, product)
    StockBalance.objects.filter(pk=product.pk).update(reserved_quantity=8)
    with pytest.raises(ValidationError):
        out(actor, product, 3)
    for model in (StockMovement, Purchase):
        with pytest.raises(DatabaseError), transaction.atomic():
            model.objects.all().delete()
    with pytest.raises(DatabaseError), transaction.atomic():
        StockMovement.objects.update(reason="tamper")


def test_exact_partial_compensation_and_conflict(actor, product):
    original = buy(actor, product).items.get().movements.get()
    first = correct(actor, original, quantity=2)
    assert first.correction_mode == "COMPENSATION"
    assert first.value_delta == Decimal("-40")
    buy(actor, product, quantity=2, unit_cost=Decimal("30"))
    second = correct(actor, original, quantity=3)
    assert second.value_delta == Decimal("-66")
    with pytest.raises(ValidationError):
        correct(actor, original, quantity=6)
    preview = preview_correction(movement_id=original.pk, quantity=1)
    out(actor, product, 1)
    with pytest.raises(ValidationError):
        correct_movement(
            actor=actor,
            request_id=uuid.uuid4(),
            movement_id=original.pk,
            expected_version=preview["expected_version"],
            reason="Changed",
            quantity=1,
        )
    last = out(actor, product, 1)
    reverted = correct(actor, last)
    assert reverted.correction_mode == "EXACT"
    assert reverted.value_delta == -last.value_delta


def test_supplier_net_capacity(actor, product):
    original = buy(actor, product).items.get().movements.get()
    returned = out(
        actor,
        product,
        4,
        movement_type="SUPPLIER_RETURN",
        purchase_item_id=original.purchase_item_id,
    )
    with pytest.raises(ValidationError):
        correct(actor, original, quantity=7)
    correct(actor, returned, quantity=2)
    correct(actor, original, quantity=8)
    with pytest.raises(ValidationError):
        out(
            actor,
            product,
            1,
            movement_type="SUPPLIER_RETURN",
            purchase_item_id=original.purchase_item_id,
        )


def test_cost_adjustment_and_partial_value_correction(actor, product):
    buy(actor, product)
    adjustment = adjust_stock(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        reason="Revalorização",
        value_delta=Decimal("10"),
    )
    correction = correct(actor, adjustment, value=Decimal("3"))
    assert correction.movement_type == "COST_ADJUSTMENT"
    assert correction.quantity_delta == 0 and correction.value_delta == Decimal("-3")
    with pytest.raises(ValidationError):
        correct(actor, adjustment, value=Decimal("8"))
    with pytest.raises(ValidationError):
        adjust_stock(
            actor=actor, request_id=uuid.uuid4(), product_id=product.pk, reason="", quantity_delta=1
        )


@pytest.mark.django_db(transaction=True)
def test_concurrent_outs_and_same_key(actor, product):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import close_old_connections

    buy(actor, product, quantity=1)
    barrier = Barrier(2)

    def worker():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return out(actor, product, 1).pk
        except ValidationError:
            return None
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))
    assert sum(result is not None for result in results) == 1
    key = uuid.uuid4()
    barrier = Barrier(2)

    def same_key():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return buy(actor, product, request_id=key).pk
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: same_key(), range(2)))
    assert results[0] == results[1]
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 10


@pytest.mark.django_db(transaction=True)
def test_concurrent_supplier_return_and_purchase_correction(actor, product):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import close_old_connections

    original = buy(actor, product, quantity=10).items.get().movements.get()
    barrier = Barrier(2)

    def worker(correcting):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            if correcting:
                return correct_movement(
                    actor=actor,
                    request_id=uuid.uuid4(),
                    movement_id=original.pk,
                    expected_version=1,
                    reason="Correction",
                    quantity=7,
                ).pk
            return out(
                actor,
                product,
                7,
                movement_type="SUPPLIER_RETURN",
                purchase_item_id=original.purchase_item_id,
            ).pk
        except ValidationError:
            return None
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, [True, False]))
    assert sum(result is not None for result in results) == 1
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 3
