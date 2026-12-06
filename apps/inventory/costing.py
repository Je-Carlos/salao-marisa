"""Exact deterministic valuation, shared by previews and committed movements."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext

from django.core.exceptions import ValidationError

SIX = Decimal("0.000001")
CENT = Decimal("0.01")
MAX_UNIT = Decimal("999999999999.999999")
MAX_VALUE = Decimal("999999999999999999.999999")
MAX_COMMERCIAL = Decimal("9999999999999999.99")
MAX_QUANTITY = 2147483647


def decimal_value(value, *, places=6, maximum=MAX_VALUE, signed=False):
    try:
        if isinstance(value, (float, bool)):
            raise ValueError
        number = Decimal(value)
        with localcontext() as ctx:
            ctx.prec = 60
            if (
                not number.is_finite()
                or abs(number) > maximum
                or (number < 0 and not signed)
                or number != number.quantize(Decimal(1).scaleb(-places))
            ):
                raise ValueError
        return number
    except (ValueError, TypeError, InvalidOperation):
        raise ValidationError("Informe um valor decimal finito dentro dos limites.") from None


def quantity_value(value, *, signed=False, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, int) or abs(value) > MAX_QUANTITY:
        raise ValidationError("Informe uma quantidade inteira dentro dos limites.")
    if (not signed and value < 0) or (value == 0 and not allow_zero):
        raise ValidationError("Informe uma quantidade válida.")
    return value


def rounded(value, precision=SIX):
    with localcontext() as ctx:
        ctx.prec = 60
        return value.quantize(precision, rounding=ROUND_HALF_UP)


def acquisition_value(quantity, unit_cost):
    quantity_value(quantity)
    cost = decimal_value(unit_cost, maximum=MAX_UNIT)
    with localcontext() as ctx:
        ctx.prec = 60
        return decimal_value(rounded(quantity * cost, CENT), places=2, maximum=MAX_COMMERCIAL)


def outgoing_value(physical, value, quantity):
    quantity_value(quantity)
    if physical < quantity:
        raise ValidationError("Quantidade superior ao saldo disponível.")
    with localcontext() as ctx:
        ctx.prec = 60
        return value if quantity == physical else rounded(value * quantity / physical)


def average_cost(physical, value):
    if not physical:
        return None
    with localcontext() as ctx:
        ctx.prec = 60
        return rounded(value / physical)


def validate_balance(physical, reserved, value):
    quantity_value(physical, allow_zero=True)
    quantity_value(reserved, allow_zero=True)
    decimal_value(value)
    if reserved > physical or (physical == 0 and value != 0):
        raise ValidationError("Operação incompatível com saldo físico, reservado ou valor.")
    average = average_cost(physical, value)
    if average is not None and average > MAX_UNIT:
        raise ValidationError("Custo médio excede o limite permitido.")
