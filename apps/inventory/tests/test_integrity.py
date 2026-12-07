"""Database and transaction regressions not covered by the workflow suite."""

import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import StringIO
from threading import Barrier
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError, IntegrityError, close_old_connections, connection, transaction
from django.test.utils import CaptureQueriesContext

from apps.audit.models import AuditLog
from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.core.models import OperationRequest
from apps.inventory import services
from apps.inventory.costing import MAX_COMMERCIAL, MAX_QUANTITY, MAX_UNIT
from apps.inventory.models import Purchase, PurchaseItem, StockBalance, StockMovement

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="inventory-integrity")


@pytest.fixture
def products(actor):
    category = Category.objects.create(name="Integrity")
    return [
        create_product(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "name": name,
                "category": category,
                "sale_price": Decimal("30"),
                "is_sellable": True,
                "minimum_stock": 0,
                "target_stock": 0,
            },
        )
        for name in ("Shampoo", "Condicionador")
    ]


def purchase(actor, product, quantity=10, unit_cost=Decimal("20"), request_id=None):
    return services.register_purchase(
        actor=actor,
        request_id=request_id or uuid.uuid4(),
        data={"items": [{"product_id": product.pk, "quantity": quantity, "unit_cost": unit_cost}]},
    )


def database_state():
    return {
        model._meta.label: list(model.objects.order_by("pk").values())
        for model in (
            Purchase,
            PurchaseItem,
            StockMovement,
            StockBalance,
            OperationRequest,
            AuditLog,
        )
    }


def test_grouped_purchase_rolls_back_after_second_movement_is_written(actor, products):
    before = database_state()
    request_id = uuid.uuid4()
    record_event = services.record_event
    observed = []

    def fail_second_audit(**kwargs):
        observed.append(StockMovement.objects.filter(operation_id=request_id).count())
        if len(observed) == 2:
            assert PurchaseItem.objects.filter(purchase__operation_id=request_id).count() == 2
            assert all(
                balance.physical_quantity == 2 and balance.stock_version == 1
                for balance in StockBalance.objects.filter(product__in=products)
            )
            raise RuntimeError("second movement audit failed")
        return record_event(**kwargs)

    with (
        patch("apps.inventory.services.record_event", side_effect=fail_second_audit),
        pytest.raises(RuntimeError, match="second movement audit failed"),
    ):
        services.register_purchase(
            actor=actor,
            request_id=request_id,
            data={
                "items": [
                    {"product_id": product.pk, "quantity": 2, "unit_cost": Decimal("3")}
                    for product in products
                ]
            },
        )
    assert observed == [1, 2]
    assert database_state() == before
    assert not OperationRequest.objects.filter(pk=request_id).exists()
    assert purchase(actor, products[0], request_id=request_id).operation_id == request_id


@pytest.mark.parametrize("command", ["initial", "out", "physical", "value", "correction"])
def test_audit_failure_reverts_movement_balance_and_operation(actor, products, command):
    product = products[0]
    if command != "initial":
        original = purchase(actor, product).items.get().movements.get()
    before = database_state()
    request_id = uuid.uuid4()
    common = {"actor": actor, "request_id": request_id, "product_id": product.pk}

    def fail_after_write(**kwargs):
        assert StockMovement.objects.filter(operation_id=request_id).exists()
        assert OperationRequest.objects.filter(pk=request_id).exists()
        assert StockBalance.objects.get(pk=product.pk).stock_version == (
            1 if command == "initial" else 2
        )
        raise RuntimeError("audit unavailable")

    with (
        patch("apps.inventory.services.record_event", side_effect=fail_after_write),
        pytest.raises(RuntimeError, match="audit unavailable"),
    ):
        if command == "initial":
            services.register_initial_balance(**common, quantity=2, unit_cost=Decimal("3"))
        elif command == "out":
            services.register_stock_out(**common, quantity=1, movement_type="LOSS", reason="Quebra")
        elif command == "physical":
            services.adjust_stock(**common, quantity_delta=1, reason="Contagem")
        elif command == "value":
            services.adjust_stock(**common, value_delta=Decimal("1"), reason="Custo")
        else:
            services.correct_movement(
                actor=actor,
                request_id=request_id,
                movement_id=original.pk,
                expected_version=1,
                reason="Correção",
            )
    assert database_state() == before


@pytest.mark.django_db(transaction=True)
def test_concurrent_corrections_allow_only_one_reviewed_version(actor, products):
    assert connection.vendor == "postgresql"
    product = products[0]
    original = purchase(actor, product).items.get().movements.get()
    barrier = Barrier(2)
    keys = [uuid.uuid4(), uuid.uuid4()]

    def worker(key):
        close_old_connections()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid()")
                backend_pid = cursor.fetchone()[0]
            barrier.wait(timeout=10)
            try:
                correction = services.correct_movement(
                    actor=actor,
                    request_id=key,
                    movement_id=original.pk,
                    expected_version=1,
                    quantity=7,
                    reason="Contagem revisada",
                )
            except ValidationError as error:
                return backend_pid, None, error.messages
            return backend_pid, correction.pk, []
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, keys))
    assert len({pid for pid, _, _ in results}) == 2
    assert sum(pk is not None for _, pk, _ in results) == 1
    assert any("Revise novamente" in message for _, _, errors in results for message in errors)
    balance = StockBalance.objects.get(pk=product.pk)
    assert (balance.physical_quantity, balance.stock_value, balance.stock_version) == (
        3,
        Decimal("60"),
        2,
    )
    assert original.corrections.count() == 1
    assert OperationRequest.objects.filter(pk__in=keys).count() == 1
    assert AuditLog.objects.filter(operation_id__in=keys).count() == 1


@pytest.mark.parametrize("model", [Purchase, PurchaseItem, StockMovement])
@pytest.mark.parametrize("access", ["sql", "orm"])
@pytest.mark.parametrize("action", ["update", "delete"])
def test_purchase_history_rejects_update_and_delete(actor, products, model, access, action):
    document = purchase(actor, products[0])
    objects = {
        Purchase: document,
        PurchaseItem: document.items.get(),
        StockMovement: document.items.get().movements.get(),
    }
    instance = objects[model]
    before = database_state()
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
    assert database_state() == before


@pytest.mark.parametrize(
    ("changes", "constraint"),
    [
        ({"physical_quantity": -1, "stock_value": 0}, "stock_physical_nonnegative"),
        ({"reserved_quantity": -1}, "stock_reserved_within_physical"),
        ({"reserved_quantity": 11}, "stock_reserved_within_physical"),
        ({"stock_value": Decimal("-1")}, "stock_value_nonnegative"),
        ({"physical_quantity": 0}, "stock_empty_zero_value"),
        ({"stock_version": -1}, "stock_version_nonnegative"),
    ],
)
def test_postgres_balance_checks_bypass_model_validation(actor, products, changes, constraint):
    purchase(actor, products[0])
    with pytest.raises(IntegrityError, match=constraint), transaction.atomic():
        StockBalance.objects.filter(pk=products[0].pk).update(**changes)


@pytest.mark.parametrize(
    ("changes", "constraint"),
    [
        ({"quantity_delta": 9}, "movement_quantity_equation"),
        ({"value_delta": Decimal("199")}, "movement_value_equation"),
        ({"unit_cost": Decimal("-1")}, "movement_values_nonnegative"),
        (
            {"quantity_before": 10, "quantity_delta": -10, "quantity_after": 0},
            "movement_empty_zero",
        ),
        ({"movement_type": "COST_ADJUSTMENT"}, "movement_nonzero_delta"),
        ({"movement_type": "LOSS"}, "movement_type_sign"),
        ({"movement_type": "SALE_RETURN", "sale_item_id": None}, "movement_sale_return_origin"),
        ({"purchase_item_id": None}, "movement_purchase_origin"),
    ],
)
def test_postgres_movement_checks_bypass_model_validation(actor, products, changes, constraint):
    movement = purchase(actor, products[0]).items.get().movements.get()
    values = StockMovement.objects.filter(pk=movement.pk).values().get()
    values.pop("id")
    values["stock_version"] += 1
    values.update(changes)
    with pytest.raises(IntegrityError, match=constraint), transaction.atomic():
        StockMovement.objects.create(**values)


@pytest.mark.parametrize(
    "changes",
    [
        {"quantity": 0},
        {"quantity": -1},
        {"unit_cost": Decimal("-0.000001")},
        {"total_cost": Decimal("-0.01")},
    ],
)
def test_postgres_purchase_item_checks(actor, products, changes):
    item = purchase(actor, products[0]).items.get()
    values = PurchaseItem.objects.filter(pk=item.pk).values().get()
    values.pop("id")
    values.update(changes)
    with pytest.raises(IntegrityError), transaction.atomic():
        PurchaseItem.objects.create(**values)


def test_sale_return_movement_requires_sale_item_origin(actor, products):
    document = purchase(actor, products[0])
    balance = StockBalance.objects.get(pk=products[0].pk)
    movement = StockMovement(
        product_id=products[0].pk,
        movement_type="SALE_RETURN",
        quantity_delta=1,
        quantity_before=balance.physical_quantity,
        quantity_after=balance.physical_quantity + 1,
        unit_cost=Decimal("1"),
        value_delta=Decimal("1"),
        value_before=balance.stock_value,
        value_after=balance.stock_value + 1,
        stock_version=balance.stock_version + 1,
        operation=document.operation,
        created_by=actor,
    )
    with pytest.raises(ValidationError, match="movement_sale_return_origin"):
        movement.full_clean()


@pytest.mark.parametrize(
    "changes",
    [
        {"quantity": MAX_QUANTITY + 1},
        {"unit_cost": MAX_UNIT + Decimal("0.000001")},
        {"total_cost": MAX_COMMERCIAL + Decimal("0.01")},
    ],
)
def test_postgres_purchase_item_column_limits(actor, products, changes):
    item = purchase(actor, products[0]).items.get()
    values = PurchaseItem.objects.filter(pk=item.pk).values().get()
    values.pop("id")
    values.update(changes)
    with pytest.raises(DatabaseError), transaction.atomic():
        PurchaseItem.objects.create(**values)


def test_postgres_purchase_total_cannot_be_negative(actor, products):
    document = purchase(actor, products[0])
    values = Purchase.objects.filter(pk=document.pk).values().get()
    values.pop("id")
    values["operation_id"] = OperationRequest.objects.exclude(pk=document.operation_id).first().pk
    values["total_cost"] = Decimal("-0.01")
    with pytest.raises(IntegrityError, match="purchase_total_nonnegative"), transaction.atomic():
        Purchase.objects.create(**values)


@pytest.mark.parametrize("reason", ["", "   ", None])
@pytest.mark.parametrize("command", ["out", "physical", "value", "correction"])
def test_commands_require_nonblank_justification(actor, products, reason, command):
    original = purchase(actor, products[0]).items.get().movements.get()
    before = database_state()
    common = {"actor": actor, "request_id": uuid.uuid4(), "reason": reason}
    with pytest.raises(ValidationError, match="justificativa"):
        if command == "out":
            services.register_stock_out(
                **common, product_id=products[0].pk, quantity=1, movement_type="GIFT"
            )
        elif command == "correction":
            services.correct_movement(**common, movement_id=original.pk, expected_version=1)
        else:
            services.adjust_stock(
                **common,
                product_id=products[0].pk,
                **({"quantity_delta": 1} if command == "physical" else {"value_delta": 1}),
            )
    assert database_state() == before


@pytest.mark.parametrize(
    ("seed", "adjustment"),
    [
        (False, {"quantity_delta": 1}),
        (False, {"value_delta": Decimal("1")}),
        (True, {"value_delta": Decimal("0")}),
        (True, {"value_delta": Decimal("-201")}),
        (True, {"quantity_delta": 1, "value_delta": Decimal("1")}),
        (True, {"quantity_delta": -11}),
        (True, {"quantity_delta": MAX_QUANTITY + 1}),
        (True, {"value_delta": MAX_UNIT * 10}),
    ],
)
def test_invalid_adjustments_leave_no_operation(actor, products, seed, adjustment):
    if seed:
        purchase(actor, products[0])
    before = database_state()
    with pytest.raises(ValidationError):
        services.adjust_stock(
            actor=actor,
            request_id=uuid.uuid4(),
            product_id=products[0].pk,
            reason="Revisão",
            **adjustment,
        )
    assert database_state() == before


def test_physical_adjustment_values_at_current_average_and_respects_reserved(actor, products):
    product = products[0]
    incoming = services.adjust_stock(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity_delta=2,
        unit_cost=Decimal("3.123456"),
        reason="Contagem inicial",
    )
    assert incoming.value_delta == Decimal("6.246912")
    increased = services.adjust_stock(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity_delta=1,
        reason="Unidade localizada",
    )
    assert increased.value_delta == Decimal("3.123456")
    StockBalance.objects.filter(pk=product.pk).update(reserved_quantity=2)
    before = database_state()
    with pytest.raises(ValidationError):
        services.adjust_stock(
            actor=actor,
            request_id=uuid.uuid4(),
            product_id=product.pk,
            quantity_delta=-2,
            reason="Recontagem",
        )
    assert database_state() == before
    decreased = services.adjust_stock(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=product.pk,
        quantity_delta=-1,
        reason="Recontagem",
    )
    assert decreased.value_delta == Decimal("-3.123456")
    assert (decreased.quantity_after, decreased.value_after) == (2, Decimal("6.246912"))


@pytest.mark.parametrize(
    ("quantity", "unit_cost"),
    [
        (MAX_QUANTITY + 1, Decimal("1")),
        (1, MAX_UNIT + Decimal("0.000001")),
        (MAX_QUANTITY, MAX_UNIT),
        (1, MAX_UNIT),  # Cent rounding pushes the resulting average above MAX_UNIT.
        (1, Decimal("0.0000001")),
        (1, Decimal("NaN")),
        (1, Decimal("Infinity")),
    ],
)
def test_purchase_rejects_cost_quantity_and_resulting_average_overflow(
    actor, products, quantity, unit_cost
):
    before = database_state()
    with pytest.raises(ValidationError):
        purchase(actor, products[0], quantity=quantity, unit_cost=unit_cost)
    assert database_state() == before


def test_grouped_purchase_rejects_commercial_total_overflow(actor, products):
    before = database_state()
    # Each line fits; their sum does not.
    with pytest.raises(ValidationError):
        services.register_purchase(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "items": [
                    {"product_id": product.pk, "quantity": 600_000, "unit_cost": Decimal("1e10")}
                    for product in products
                ]
            },
        )
    assert MAX_COMMERCIAL < Decimal("1e16")
    assert database_state() == before


def test_free_purchase_and_final_out_preserve_zero_valuation(actor, products):
    document = purchase(actor, products[0], quantity=2, unit_cost=Decimal("0"))
    item = document.items.get()
    movement = item.movements.get()
    assert (document.total_cost, item.total_cost, movement.value_delta) == (0, 0, 0)
    balance = StockBalance.objects.get(pk=products[0].pk)
    assert (balance.physical_quantity, balance.average_cost) == (2, 0)
    outgoing = services.register_stock_out(
        actor=actor,
        request_id=uuid.uuid4(),
        product_id=products[0].pk,
        quantity=2,
        movement_type="GIFT",
        reason="Brinde gratuito",
    )
    assert (outgoing.quantity_after, outgoing.value_after, outgoing.value_delta) == (0, 0, 0)


def test_correction_replay_returns_original_result_after_later_balance(actor, products):
    original = purchase(actor, products[0]).items.get().movements.get()
    kwargs = {
        "actor": actor,
        "request_id": uuid.uuid4(),
        "movement_id": original.pk,
        "expected_version": 1,
        "quantity": 2,
        "reason": "Correção parcial",
    }
    correction = services.correct_movement(**kwargs)
    purchase(actor, products[0], quantity=3, unit_cost=Decimal("30"))
    before = database_state()
    replay = services.correct_movement(**kwargs)
    assert replay.pk == correction.pk
    assert (replay.quantity_after, replay.value_after, replay.stock_version) == (
        8,
        Decimal("160"),
        2,
    )
    assert database_state() == before


@pytest.mark.django_db(transaction=True)
def test_reconciliation_reports_divergence_without_writing(actor, products):
    product = products[0]
    purchase(actor, product)
    StockBalance.objects.filter(pk=product.pk).update(physical_quantity=9)
    before = database_state()
    output = StringIO()
    with (
        CaptureQueriesContext(connection) as queries,
        pytest.raises(CommandError, match="divergências"),
    ):
        call_command("reconcile_stock", stdout=output)
    report = json.loads(output.getvalue())
    assert report == {
        "products": 2,
        "issues": [{"product_id": product.pk, "error": "balance"}],
        "reservation_sum": "FAIL",
    }
    assert any("READ ONLY" in query["sql"].upper() for query in queries)
    assert not any(
        query["sql"].lstrip().upper().startswith(("UPDATE ", "INSERT ", "DELETE "))
        for query in queries
    )
    assert database_state() == before
