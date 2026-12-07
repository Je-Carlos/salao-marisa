"""Inventory sessions: atomic counting with captured version."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.utils import timezone

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory import services
from apps.inventory.models import (
    InventoryCount,
    InventorySession,
    StockBalance,
    StockMovement,
)
from apps.inventory.services import register_purchase, register_stock_out
from apps.sales import services as sales_services

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="inventory-session")


@pytest.fixture
def product(actor):
    category = Category.objects.create(name="Inventário")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto inventário",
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


def test_record_count_invalidates_open_confirmation(actor, product):
    session = services.start_inventory(actor=actor, request_id=uuid.uuid4())
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=8,
    )
    session.refresh_from_db()
    reviewed_version = session.version
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=2,
    )
    with pytest.raises(ValidationError, match="alterado"):
        services.confirm_inventory(
            actor=actor,
            request_id=uuid.uuid4(),
            session_id=session.pk,
            expected_version=reviewed_version,
            reason="Confirmação aberta antes da segunda contagem",
        )
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 10


def test_start_full_inventory_creates_counts_for_all_balances(actor, product):
    session = services.start_inventory(
        actor=actor, request_id=uuid.uuid4(), notes="Contagem mensal"
    )
    assert session.scope == InventorySession.Scope.FULL
    counts = InventoryCount.objects.filter(session=session)
    assert counts.count() == StockBalance.objects.count()
    count = counts.get(product=product)
    assert (count.expected_physical, count.counted_physical, count.captured_version) == (10, 10, 1)
    selected = services.start_inventory(
        actor=actor, request_id=uuid.uuid4(), product_ids=[product.pk]
    )
    assert selected.scope == InventorySession.Scope.SELECTED
    assert list(selected.counts.values_list("product_id", flat=True)) == [product.pk]


def test_record_count_and_confirm_apply_adjustment(actor, product):
    session = services.start_inventory(actor=actor, request_id=uuid.uuid4())
    count = services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=8,
        notes="Duas avariadas",
    )
    assert count.counted_physical == 8
    session.refresh_from_db()
    preview = services.inventory_preview(session=session)
    row = next(row for row in preview if row["product"].pk == product.pk)
    assert (row["difference"], row["stale"], row["reserved_conflict"]) == (-2, False, False)
    result = services.confirm_inventory(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        expected_version=session.version,
        reason="Contagem mensal confirmada",
    )
    assert result.status == InventorySession.Status.COMPLETED
    balance = StockBalance.objects.get(pk=product.pk)
    assert (balance.physical_quantity, balance.stock_value) == (8, Decimal("160"))
    movement = StockMovement.objects.get(movement_type="INVENTORY_ADJUSTMENT")
    assert (movement.quantity_delta, movement.value_delta) == (-2, Decimal("-40"))


def test_confirm_blocks_while_counted_is_below_reserved(actor, product):
    draft = sales_services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 8,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    session = services.start_inventory(actor=actor, request_id=uuid.uuid4())
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=6,
    )
    session.refresh_from_db()
    with pytest.raises(ValidationError, match="menor que o reservado"):
        services.confirm_inventory(
            actor=actor,
            request_id=uuid.uuid4(),
            session_id=session.pk,
            expected_version=session.version,
            reason="Contagem",
        )
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 10
    sales_services.discard_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=draft.pk,
        expected_version=draft.version,
    )
    confirmed = services.confirm_inventory(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        expected_version=session.version,
        reason="Reserva resolvida e contagem confirmada",
    )
    assert confirmed.status == InventorySession.Status.COMPLETED
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 6


def test_confirm_requires_recount_after_stock_changes(actor, product):
    session = services.start_inventory(actor=actor, request_id=uuid.uuid4())
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=8,
    )
    session.refresh_from_db()
    register_stock_out(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity=1,
        movement_type="LOSS",
        reason="Avaria após contagem",
    )
    with pytest.raises(ValidationError, match="desatualizada"):
        services.confirm_inventory(
            actor=actor,
            request_id=uuid.uuid4(),
            session_id=session.pk,
            expected_version=session.version,
            reason="Contagem",
        )
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=8,
    )
    session.refresh_from_db()
    services.confirm_inventory(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        expected_version=session.version,
        reason="Recontagem após avaria",
    )
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 8


def test_cancel_inventory_does_not_change_stock(actor, product):
    session = services.start_inventory(actor=actor, request_id=uuid.uuid4())
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=5,
    )
    session.refresh_from_db()
    before = StockBalance.objects.get(pk=product.pk)
    cancelled = services.cancel_inventory(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        expected_version=session.version,
        reason="Contagem interrompida",
    )
    after = StockBalance.objects.get(pk=product.pk)
    assert cancelled.status == InventorySession.Status.CANCELLED
    assert (after.physical_quantity, after.stock_value) == (
        before.physical_quantity,
        before.stock_value,
    )
    assert not StockMovement.objects.filter(movement_type="INVENTORY_ADJUSTMENT").exists()


def test_confirm_replay_is_idempotent(actor, product):
    session = services.start_inventory(actor=actor, request_id=uuid.uuid4())
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=9,
    )
    session.refresh_from_db()
    request_id = uuid.uuid4()
    kwargs = {
        "actor": actor,
        "request_id": request_id,
        "session_id": session.pk,
        "expected_version": session.version,
        "reason": "Contagem",
    }
    first = services.confirm_inventory(**kwargs)
    second = services.confirm_inventory(**kwargs)
    assert second.pk == first.pk
    assert StockMovement.objects.filter(movement_type="INVENTORY_ADJUSTMENT").count() == 1
    with pytest.raises(ValidationError, match="em andamento"):
        services.confirm_inventory(
            actor=actor,
            request_id=uuid.uuid4(),
            session_id=session.pk,
            expected_version=first.version,
            reason="Repetição",
        )


def test_record_count_rejects_product_outside_session(actor, product):
    session = services.start_inventory(
        actor=actor, request_id=uuid.uuid4(), product_ids=[product.pk]
    )
    category = Category.objects.create(name="Fora")
    other = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Fora do inventário",
            "category": category,
            "sale_price": Decimal("30"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    with pytest.raises(ValidationError, match="não pertence"):
        services.record_count(
            actor=actor,
            request_id=uuid.uuid4(),
            session_id=session.pk,
            product_id=other.pk,
            counted_physical=1,
        )


def test_invalid_session_status_is_protected(actor):
    session = InventorySession.objects.create(created_by=actor)
    with pytest.raises(IntegrityError, match="inventory_status_consistent"), transaction.atomic():
        InventorySession.objects.filter(pk=session.pk).update(status="COMPLETED")


@pytest.mark.django_db(transaction=True)
def test_confirm_races_stock_out_without_lost_update(actor, product):
    assert connection.vendor == "postgresql"
    session = services.start_inventory(actor=actor, request_id=uuid.uuid4())
    services.record_count(
        actor=actor,
        request_id=uuid.uuid4(),
        session_id=session.pk,
        product_id=product.pk,
        counted_physical=8,
    )
    session.refresh_from_db()
    barrier = Barrier(2)

    def confirm():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            try:
                services.confirm_inventory(
                    actor=actor,
                    request_id=uuid.uuid4(),
                    session_id=session.pk,
                    expected_version=session.version,
                    reason="Contagem concorrente",
                )
            except ValidationError as error:
                return "stale", error.messages
            return "confirmed", []
        finally:
            connection.close()

    def output():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            register_stock_out(
                actor=actor,
                request_id=uuid.uuid4(),
                product_id=product.pk,
                quantity=1,
                movement_type="LOSS",
                reason="Saída concorrente",
            )
            return "out", []
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda function: function(), (confirm, output)))
    outcome = dict(results)
    assert outcome["out"] == []
    balance = StockBalance.objects.get(pk=product.pk)
    if "confirmed" in outcome:
        assert balance.physical_quantity == 7
    else:
        assert outcome["stale"]
        assert balance.physical_quantity == 9
    assert balance.physical_quantity >= balance.reserved_quantity
