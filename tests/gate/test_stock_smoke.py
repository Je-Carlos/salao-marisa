"""The smoke's fixed ledger oracle rejects lost balances, history and audit."""

from copy import deepcopy
from unittest.mock import MagicMock, patch

import pytest

from scripts.stock_smoke import (
    assert_immutable,
    expected_snapshot,
    key,
    seed_fixture,
    validate_snapshot,
)

pytestmark = pytest.mark.gate


def test_fixed_fixture_keys_and_snapshot_are_replayable():
    assert key("purchase") == key("purchase")
    assert len({key(name) for name in ("product", "purchase", "out", "sale", "sale_finalize")}) == 5
    validate_snapshot(expected_snapshot("PRD-000001"), "PRD-000001")


@pytest.mark.parametrize(
    "field",
    ["balance", "purchase", "items", "history", "audit", "sale", "payments", "reservation"],
)
def test_snapshot_rejects_missing_or_corrupt_persisted_data(field):
    snapshot = deepcopy(expected_snapshot("PRD-000001"))
    snapshot[field] = []
    with pytest.raises(AssertionError, match=field):
        validate_snapshot(snapshot, "PRD-000001")


def test_snapshot_rejects_changed_sku_snapshot():
    with pytest.raises(AssertionError, match="items"):
        validate_snapshot(expected_snapshot("PRD-000001"), "PRD-000002")


def test_snapshot_rejects_changed_audit_payload():
    snapshot = expected_snapshot("PRD-000001")
    snapshot["audit"][1][2]["physical"] = 8
    with pytest.raises(AssertionError, match="audit"):
        validate_snapshot(snapshot, "PRD-000001")


def test_seed_replays_same_public_service_payloads_without_deleting_history():
    actor, category, product = MagicMock(), MagicMock(), MagicMock(pk=17)
    sale = MagicMock(pk=23, version=1, status="DRAFT")
    preview = {"review_token": "token"}
    with (
        patch("apps.accounts.models.User.objects.get_or_create", return_value=(actor, False)),
        patch("apps.catalog.models.Category.objects.get_or_create", return_value=(category, False)),
        patch("apps.catalog.services.create_product", return_value=product) as create,
        patch("apps.inventory.services.register_purchase") as purchase,
        patch("apps.inventory.services.register_stock_out") as stock_out,
        patch("apps.sales.services.create_draft", return_value=sale) as draft,
        patch("apps.sales.services.completion_preview", return_value=preview) as completion,
        patch("apps.sales.services.finalize_sale") as finalize,
    ):
        seed_fixture()
        seed_fixture()
    for service, operation in (
        (create, "product"),
        (purchase, "purchase"),
        (stock_out, "out"),
        (draft, "sale"),
        (finalize, "sale_finalize"),
    ):
        assert service.call_count == 2
        assert service.call_args_list[0] == service.call_args_list[1]
        assert service.call_args.kwargs["request_id"] == key(operation)
    assert completion.call_count == 2
    assert purchase.call_args.kwargs["data"]["purchase_date"] == "2026-12-01"
    assert purchase.call_args.kwargs["data"]["items"][0]["product_id"] == 17
    assert stock_out.call_args.kwargs["product_id"] == 17
    assert finalize.call_args.kwargs["sale_id"] == 23
    assert finalize.call_args.kwargs["payments"][0]["amount"] == 30


def test_missing_trigger_probe_rolls_back_before_failing():
    with (
        patch("django.db.transaction.atomic"),
        patch("django.db.transaction.set_rollback") as rollback,
        patch("django.db.connection.cursor") as cursor,
        pytest.raises(AssertionError, match="Runtime could mutate purchases"),
    ):
        assert_immutable("purchases", 42)
    rollback.assert_called_once_with(True)
    cursor.return_value.__enter__.return_value.execute.assert_called_once_with(
        "UPDATE purchases SET id=id WHERE id=%s", [42]
    )


@pytest.mark.parametrize(
    "sqlstate,message",
    [
        ("P0001", "Inventory history is immutable"),
        ("42501", "permission denied"),
        ("P0001", "another trigger failed"),
    ],
)
def test_only_inventory_trigger_rejection_counts_as_immutable(sqlstate, message):
    from django.db import DatabaseError

    cause = Exception(message)
    cause.sqlstate = sqlstate
    error = DatabaseError(message)
    error.__cause__ = cause
    cursor = MagicMock()
    cursor.execute.side_effect = error
    with (
        patch("django.db.transaction.atomic"),
        patch("django.db.connection.cursor") as cursor_factory,
    ):
        cursor_factory.return_value.__enter__.return_value = cursor
        if sqlstate == "P0001" and message == "Inventory history is immutable":
            assert_immutable("purchases", 42)
            assert cursor.execute.call_count == 2
        else:
            with pytest.raises(AssertionError, match=message):
                assert_immutable("purchases", 42)
