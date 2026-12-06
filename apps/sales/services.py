"""Explicit sales write boundary. Stock is only changed through inventory services."""

from datetime import date
from decimal import Decimal

from django.core import signing
from django.core.exceptions import ValidationError
from django.db import connection
from django.utils import timezone

from apps.audit.services import record_event
from apps.catalog.models import Product
from apps.core.models import OperationRequest
from apps.core.services import execute_once
from apps.inventory.costing import (
    MAX_COMMERCIAL,
    decimal_value,
    outgoing_value,
    quantity_value,
    rounded,
)
from apps.inventory.models import StockBalance
from apps.inventory.services import (
    consume_sale_reservations,
    lock_sale_reservations,
    lock_stock,
    release_sale_reservations,
    sync_sale_reservations,
)

from .models import PaymentEvent, Sale, SaleItem, SalePayment

CENT = Decimal("0.01")
REVIEW_SALT = "sales-below-cost"
REVIEW_MAX_AGE = 1800
METHODS = set(SalePayment.Method.values)


def _payload(data):
    def encode(value):
        if isinstance(value, (Decimal, date)):
            return str(value)
        return value

    return {
        **{key: encode(value) for key, value in data.items() if key != "items"},
        "items": [
            {key: encode(value) for key, value in row.items()} for row in data.get("items", [])
        ],
    }


def _run(actor, request_id, kind, payload, callback):
    operation = execute_once(
        key=request_id,
        actor=actor,
        operation_type=f"sales.{kind}",
        payload=payload,
        action=lambda: ("Sale", callback().pk),
    )
    return Sale.objects.get(pk=operation.result_entity_id)


def _next_number():
    with connection.cursor() as cursor:
        cursor.execute("SELECT nextval('sale_number_sequence')")
        return cursor.fetchone()[0]


def _discount(base, kind, value, label):
    if kind == "NONE":
        return Decimal("0.00")
    if kind == "FIXED":
        amount = rounded(decimal_value(value, places=4), CENT)
    elif kind == "PERCENT":
        percent = decimal_value(value, places=4)
        if percent > 100:
            raise ValidationError(f"{label}: percentual não pode exceder 100.")
        amount = rounded(base * percent / 100, CENT)
    else:
        raise ValidationError(f"{label}: tipo de desconto inválido.")
    if amount > base:
        raise ValidationError(f"{label}: desconto superior ao valor.")
    return amount


def _allocate(total, weights):
    """Largest remainder allocation; stable by index and exact in cents."""
    total_cents = int((total * 100).to_integral_value())
    weight_cents = [int((weight * 100).to_integral_value()) for weight in weights]
    denominator = sum(weight_cents)
    if total_cents == 0 or denominator == 0:
        return [Decimal("0.00") for _ in weights]
    shares = [(total_cents * weight) // denominator for weight in weight_cents]
    remainders = [(total_cents * weight) % denominator for weight in weight_cents]
    order = sorted(range(len(weights)), key=lambda index: (-remainders[index], index))
    for index in order[: total_cents - sum(shares)]:
        shares[index] += 1
    return [Decimal(share) / 100 for share in shares]


def _validate_rows(rows):
    if not rows:
        raise ValidationError("Adicione ao menos um item.")
    seen = set()
    validated = []
    for row in rows:
        product_id = row.get("product_id")
        if not isinstance(product_id, int) or product_id in seen:
            raise ValidationError("Produto inválido ou repetido na venda.")
        seen.add(product_id)
        quantity = quantity_value(row.get("quantity"))
        unit_price = decimal_value(row.get("unit_price"), places=2)
        if unit_price <= 0:
            raise ValidationError("O preço negociado deve ser positivo.")
        discount_type = row.get("discount_type") or "NONE"
        discount_input = row.get("discount_input") or Decimal("0")
        if discount_type not in Sale.DiscountType.values:
            raise ValidationError("Tipo de desconto do item inválido.")
        decimal_value(discount_input, places=4, signed=False)
        validated.append(
            {
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_type": discount_type,
                "discount_input": discount_input,
            }
        )
    return validated


def _compute(rows, products, general_type, general_input):
    computed = []
    for row in rows:
        product = products[row["product_id"]]
        if not product.is_active or not product.is_sellable:
            raise ValidationError(f"{product.name} não está ativo e comercializável.")
        if product.sale_price is None or product.sale_price <= 0:
            raise ValidationError(f"{product.name} não possui preço de venda válido.")
        gross = decimal_value(
            rounded(row["unit_price"] * row["quantity"], CENT),
            places=2,
            maximum=MAX_COMMERCIAL,
        )
        discount = _discount(gross, row["discount_type"], row["discount_input"], "Item")
        computed.append(
            {
                **row,
                "product": product,
                "gross_total": gross,
                "discount_total": discount,
                "line_net": gross - discount,
            }
        )
    subtotal = decimal_value(
        sum((row["line_net"] for row in computed), Decimal("0.00")),
        places=2,
        maximum=MAX_COMMERCIAL,
    )
    general_total = _discount(subtotal, general_type, general_input, "Desconto geral")
    allocated = _allocate(general_total, [row["line_net"] for row in computed])
    for row, share in zip(computed, allocated, strict=True):
        row["allocated_discount"] = share
        row["net_total"] = row["line_net"] - share
    totals = {
        "gross_total": decimal_value(
            sum((row["gross_total"] for row in computed), Decimal("0.00")),
            places=2,
            maximum=MAX_COMMERCIAL,
        ),
        "item_discount_total": decimal_value(
            sum((row["discount_total"] for row in computed), Decimal("0.00")),
            places=2,
            maximum=MAX_COMMERCIAL,
        ),
        "general_discount_total": general_total,
        "net_total": decimal_value(
            sum((row["net_total"] for row in computed), Decimal("0.00")),
            places=2,
            maximum=MAX_COMMERCIAL,
        ),
    }
    if totals["net_total"] != totals["gross_total"] - totals["item_discount_total"] - general_total:
        raise ValidationError("Totais inconsistentes após o rateio.")
    return computed, totals


def _lock_products(product_ids):
    return {pk: Product.objects.select_for_update().get(pk=pk) for pk in sorted(product_ids)}


def _replace_items(sale, computed):
    sale.items.all().delete()
    for row in computed:
        product = row["product"]
        SaleItem.objects.create(
            sale=sale,
            product=product,
            quantity=row["quantity"],
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            category=product.category,
            category_name_snapshot=product.category.name,
            catalog_unit_price=product.sale_price,
            unit_price=row["unit_price"],
            gross_total=row["gross_total"],
            discount_type=row["discount_type"],
            discount_input=row["discount_input"],
            discount_total=row["discount_total"],
            allocated_discount=row["allocated_discount"],
            net_total=row["net_total"],
        )


def _apply_totals(sale, totals, general_type, general_input):
    sale.gross_total = totals["gross_total"]
    sale.item_discount_total = totals["item_discount_total"]
    sale.general_discount_type = general_type
    sale.general_discount_input = general_input
    sale.general_discount_total = totals["general_discount_total"]
    sale.net_total = totals["net_total"]
    sale.full_clean()
    sale.save()


def _quantities(computed):
    return {row["product_id"]: row["quantity"] for row in computed}


def _draft_action(sale, data):
    if sale.pk:
        lock_sale_reservations(sale)
    rows = _validate_rows(data.get("items", []))
    products = _lock_products({row["product_id"] for row in rows})
    general_type = data.get("general_discount_type") or "NONE"
    general_input = data.get("general_discount_input") or Decimal("0")
    if general_type not in Sale.DiscountType.values:
        raise ValidationError("Tipo de desconto geral inválido.")
    decimal_value(general_input, places=4, signed=False)
    computed, totals = _compute(rows, products, general_type, general_input)
    sale.customer_name = (data.get("customer_name") or "").strip()
    sale_date = data.get("sale_date") or timezone.localdate()
    if isinstance(sale_date, str):
        try:
            sale_date = date.fromisoformat(sale_date)
        except ValueError:
            raise ValidationError("Data comercial inválida.") from None
    if sale_date > timezone.localdate():
        raise ValidationError("A data comercial não pode ser futura.")
    sale.sale_date = sale_date
    sale.notes = data.get("notes") or ""
    _apply_totals(sale, totals, general_type, general_input)
    _replace_items(sale, computed)
    sync_sale_reservations(sale=sale, quantities=_quantities(computed))
    return sale


def create_draft(*, actor, request_id, data):
    payload = _payload(data)

    def action():
        sale = Sale(
            sale_number=_next_number(),
            status=Sale.Status.DRAFT,
            created_by=actor,
            version=1,
        )
        _draft_action(sale, data)
        record_event(
            actor=actor,
            action="sales.draft_created",
            entity_type="Sale",
            entity_id=str(sale.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            after={"sale_number": sale.sale_number, "net_total": str(sale.net_total)},
        )
        return sale

    return _run(actor, request_id, "draft_create", payload, action)


def update_draft(*, actor, request_id, sale_id, expected_version, data):
    payload = {"sale_id": sale_id, "expected_version": expected_version, **_payload(data)}

    def action():
        sale = Sale.objects.select_for_update().get(pk=sale_id)
        if sale.status != Sale.Status.DRAFT:
            raise ValidationError("Somente rascunhos podem ser editados.")
        if sale.version != expected_version:
            raise ValidationError("Rascunho alterado por outra sessão. Recarregue e revise.")
        _draft_action(sale, data)
        sale.version += 1
        sale.save(update_fields=["version", "updated_at"])
        record_event(
            actor=actor,
            action="sales.draft_updated",
            entity_type="Sale",
            entity_id=str(sale.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            after={"version": sale.version, "net_total": str(sale.net_total)},
        )
        return sale

    return _run(actor, request_id, "draft_update", payload, action)


def discard_draft(*, actor, request_id, sale_id, expected_version):
    payload = {"sale_id": sale_id, "expected_version": expected_version}

    def action():
        sale = Sale.objects.select_for_update().get(pk=sale_id)
        if sale.status != Sale.Status.DRAFT:
            raise ValidationError("Somente rascunhos podem ser descartados.")
        if sale.version != expected_version:
            raise ValidationError("Rascunho alterado por outra sessão. Recarregue e revise.")
        release_sale_reservations(sale=sale)
        sale.status = Sale.Status.DISCARDED
        sale.version += 1
        sale.full_clean()
        sale.save()
        record_event(
            actor=actor,
            action="sales.draft_discarded",
            entity_type="Sale",
            entity_id=str(sale.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            after={"version": sale.version},
        )
        return sale

    return _run(actor, request_id, "draft_discard", payload, action)


def _review_payload(sale, item_rows, cost_total, actor_id):
    return {
        "sale_id": sale.pk,
        "version": sale.version,
        "net_total": str(sale.net_total),
        "cost_total": str(cost_total),
        "actor_id": actor_id,
        "items": item_rows,
    }


def _item_costs(items, balances=None):
    if balances is None:
        balances = {
            balance.product_id: balance
            for balance in StockBalance.objects.filter(
                product_id__in=[item.product_id for item in items]
            )
        }
    costs = []
    for item in items:
        balance = balances.get(item.product_id)
        if balance is None:
            raise ValidationError("Produto sem saldo cadastrado.")
        costs.append(outgoing_value(balance.physical_quantity, balance.stock_value, item.quantity))
    return costs


def completion_preview(*, sale, actor):
    items = list(sale.items.select_related("product").order_by("pk"))
    if not items:
        raise ValidationError("A venda não possui itens.")
    costs = _item_costs(items)
    cost_total = sum(costs, Decimal("0"))
    below_cost = any(cost > item.net_total for cost, item in zip(costs, items, strict=True)) or (
        cost_total > sale.net_total
    )
    rows = [
        [item.pk, str(item.net_total), str(cost), str(item.product.sale_price)]
        for item, cost in zip(items, costs, strict=True)
    ]
    token = signing.dumps(
        _review_payload(sale, rows, cost_total, actor.pk), salt=REVIEW_SALT, compress=True
    )
    preview_items = []
    for item, cost in zip(items, costs, strict=True):
        preview_items.append(
            {
                "item": item,
                "cost_total": cost,
                "unit_cost": rounded(cost / item.quantity),
                "below_cost": cost > item.net_total,
                "catalog_changed": item.product.sale_price != item.catalog_unit_price,
            }
        )
    return {
        "items": preview_items,
        "cost_total": cost_total,
        "below_cost": below_cost,
        "catalog_changed": any(row["catalog_changed"] for row in preview_items),
        "review_token": token,
        "version": sale.version,
    }


def _validate_review(token, expected):
    if not token:
        raise ValidationError("Confirme a revisão antes de concluir a venda.")
    try:
        reviewed = signing.loads(token, salt=REVIEW_SALT, max_age=REVIEW_MAX_AGE)
    except signing.BadSignature:
        raise ValidationError("Revisão inválida ou expirada. Revise novamente.") from None
    if reviewed != expected:
        raise ValidationError("Os dados da venda mudaram após a revisão. Revise novamente.")


def _validate_payments(payments, net_total):
    if not payments:
        raise ValidationError("Informe ao menos um pagamento.")
    total = Decimal("0.00")
    clean = []
    for payment in payments:
        method = payment.get("payment_method")
        if method not in METHODS:
            raise ValidationError("Forma de pagamento inválida.")
        amount = decimal_value(payment.get("amount"), places=2)
        if amount <= 0:
            raise ValidationError("Cada pagamento deve ser positivo.")
        total += amount
        clean.append(
            {"payment_method": method, "amount": amount, "notes": payment.get("notes", "")}
        )
    if total != net_total:
        raise ValidationError(
            f"A soma dos pagamentos ({total}) deve ser igual ao total da venda ({net_total})."
        )
    return clean


def finalize_sale(*, actor, request_id, sale_id, expected_version, payments, review_token=None):
    payload = {
        "sale_id": sale_id,
        "expected_version": expected_version,
        "payments": [
            {
                "payment_method": payment.get("payment_method"),
                "amount": str(payment.get("amount")),
                "notes": payment.get("notes", ""),
            }
            for payment in payments
        ],
    }

    def action():
        sale = Sale.objects.select_for_update().get(pk=sale_id)
        if sale.status != Sale.Status.DRAFT:
            raise ValidationError("Somente rascunhos podem ser concluídos.")
        if sale.version != expected_version:
            raise ValidationError("Rascunho alterado por outra sessão. Recarregue e revise.")
        items = list(sale.items.select_related("product").order_by("pk"))
        if not items:
            raise ValidationError("A venda não possui itens.")
        if any(not item.product.is_active or not item.product.is_sellable for item in items):
            raise ValidationError("Produto inativo ou não comercializável na venda.")
        if sale.net_total <= 0:
            raise ValidationError("Não é possível concluir uma venda zerada.")
        lock_sale_reservations(sale)
        balances = lock_stock({item.product_id for item in items})
        costs = _item_costs(items, balances)
        cost_total = sum(costs, Decimal("0"))
        below_cost = (
            any(cost > item.net_total for cost, item in zip(costs, items, strict=True))
            or cost_total > sale.net_total
        )
        rows = [
            [item.pk, str(item.net_total), str(cost), str(item.product.sale_price)]
            for item, cost in zip(items, costs, strict=True)
        ]
        expected_review = _review_payload(sale, rows, cost_total, actor.pk)
        catalog_changed = any(item.product.sale_price != item.catalog_unit_price for item in items)
        if below_cost or catalog_changed or review_token:
            _validate_review(review_token, expected_review)
        clean_payments = _validate_payments(payments, sale.net_total)
        consume_sale_reservations(
            sale=sale,
            items=[
                {
                    "sale_item": item,
                    "product_id": item.product_id,
                    "quantity": item.quantity,
                    "value": cost,
                }
                for item, cost in zip(items, costs, strict=True)
            ],
            actor=actor,
            request_id=request_id,
        )
        for item, cost in zip(items, costs, strict=True):
            item.unit_cost_snapshot = rounded(cost / item.quantity)
            item.cost_total = cost
            item.save(update_fields=["unit_cost_snapshot", "cost_total"])
        operation = OperationRequest.objects.get(pk=request_id)
        for payment in clean_payments:
            SalePayment.objects.create(sale=sale, **payment)
            PaymentEvent.objects.create(
                sale=sale,
                event_type=PaymentEvent.Type.RECEIPT,
                payment_method=payment["payment_method"],
                amount=payment["amount"],
                effective_date=sale.sale_date,
                operation=operation,
                created_by=actor,
                notes=payment["notes"],
            )
        sale.status = Sale.Status.COMPLETED
        sale.completed_by = actor
        sale.completed_at = timezone.now()
        sale.cost_total = cost_total
        if below_cost:
            sale.below_cost_confirmed_at = timezone.now()
            sale.below_cost_confirmed_by = actor
        sale.version += 1
        sale.full_clean()
        sale.save()
        record_event(
            actor=actor,
            action="sales.completed",
            entity_type="Sale",
            entity_id=str(sale.pk),
            operation=operation,
            before={"status": Sale.Status.DRAFT, "version": expected_version},
            after={
                "status": sale.status,
                "net_total": str(sale.net_total),
                "cost_total": str(sale.cost_total),
                "below_cost": below_cost,
                "version": sale.version,
            },
        )
        return sale

    return _run(actor, request_id, "finalize", payload, action)
