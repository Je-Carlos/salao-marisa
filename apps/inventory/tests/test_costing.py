from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.inventory.costing import acquisition_value, outgoing_value, validate_balance

pytestmark = pytest.mark.gate


def test_line_rounds_to_commercial_cents():
    assert acquisition_value(3, Decimal("0.335")) == Decimal("1.01")


def test_last_unit_absorbs_residual():
    assert outgoing_value(3, Decimal("1.000001"), 3) == Decimal("1.000001")
    assert outgoing_value(3, Decimal("1.000001"), 1) == Decimal("0.333334")


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-1"])
def test_invalid_cost_rejected(value):
    with pytest.raises(ValidationError):
        acquisition_value(1, Decimal(value))


def test_average_cannot_overflow_unit_field():
    with pytest.raises(ValidationError):
        validate_balance(1, 0, Decimal("1000000000000"))
