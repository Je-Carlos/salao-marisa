"""Inventory sessions: atomic counting with captured version."""

import uuid

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.models import InventoryCount, InventorySession

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="inventory-session")


@pytest.fixture
def product(actor):
    category = Category.objects.create(name="Inventário")
    return create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto inventário",
            "category": category,
            "sale_price": 30,
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )


def test_inventory_count_is_unique_per_session_and_product(actor, product):
    session = InventorySession.objects.create(created_by=actor)
    InventoryCount.objects.create(
        session=session,
        product=product,
        expected_physical=0,
        counted_physical=0,
        captured_version=0,
        counted_by=actor,
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        InventoryCount.objects.create(
            session=session,
            product=product,
            expected_physical=0,
            counted_physical=1,
            captured_version=0,
            counted_by=actor,
        )


def test_completed_session_requires_actor_and_time(actor):
    session = InventorySession.objects.create(created_by=actor)
    with pytest.raises(IntegrityError, match="inventory_status_consistent"), transaction.atomic():
        InventorySession.objects.filter(pk=session.pk).update(status="COMPLETED")


def test_session_defaults_and_version(actor):
    session = InventorySession.objects.create(created_by=actor)
    assert session.status == InventorySession.Status.IN_PROGRESS
    assert session.scope == InventorySession.Scope.FULL
    assert session.version == 1
