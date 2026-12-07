"""Explicit sales write boundary. Stock is only changed through inventory services."""

from datetime import date
from decimal import ROUND_UP, Decimal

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
    quantity_value,
    rounded,
)
from apps.inventory.services import (
    consume_sale_reservations,
    consume_sale_stock,
    lock_sale_reservations,
    lock_stock,
    outgoing_costs,
    release_sale_reservations,
    return_sale_stock,
    sync_sale_reservations,
)

from .models import PaymentEvent, Sale, SaleCancellationItem, SaleItem, SalePayment

CENT = Decimal("0.01")
MICRO = Decimal("0.000001")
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
    quantities = {item.product_id: item.quantity for item in items}
    return outgoing_costs(quantities, balances)


def completion_preview(*, sale, actor):
    items = list(sale.items.select_related("product").order_by("pk"))
    if not items:
        raise ValidationError("A venda não possui itens.")
    costs = _item_costs(items)
    cost_total = decimal_value(sum(costs, Decimal("0")), places=6)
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
        received = payment.get("received_amount")
        change = None
        if received is not None:
            if method != SalePayment.Method.CASH:
                raise ValidationError(
                    "Valor recebido e troco só se aplicam a pagamento em dinheiro."
                )
            received = decimal_value(received, places=2)
            if received < amount:
                raise ValidationError(
                    "O valor recebido não pode ser menor que o valor do pagamento."
                )
            change = received - amount
        total += amount
        clean.append(
            {
                "payment_method": method,
                "amount": amount,
                "received_amount": received,
                "change_amount": change,
                "notes": payment.get("notes", ""),
            }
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
                "received_amount": (
                    str(payment.get("received_amount"))
                    if payment.get("received_amount") is not None
                    else None
                ),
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
        cost_total = decimal_value(sum(costs, Decimal("0")), places=6)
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
                "received_total": str(
                    sum(
                        (payment["received_amount"] or Decimal("0") for payment in clean_payments),
                        Decimal("0"),
                    )
                ),
                "change_total": str(
                    sum(
                        (payment["change_amount"] or Decimal("0") for payment in clean_payments),
                        Decimal("0"),
                    )
                ),
                "below_cost": below_cost,
                "version": sale.version,
            },
        )
        return sale

    return _run(actor, request_id, "finalize", payload, action)


def _required_text(value, message):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(message)
    return value.strip()


def _allocate_amount(total, weights, quantum):
    """Largest remainder allocation exact to the quantum, stable by index."""
    total_units = int((total / quantum).to_integral_value())
    denominator = sum(weights)
    if total_units == 0 or denominator == 0:
        return [Decimal(0).quantize(quantum) for _ in weights]
    shares = [(total_units * weight) // denominator for weight in weights]
    remainders = [(total_units * weight) % denominator for weight in weights]
    order = sorted(range(len(weights)), key=lambda index: (-remainders[index], index))
    for index in order[: total_units - sum(shares)]:
        shares[index] += 1
    return [Decimal(share) * quantum for share in shares]


def _decompose_cancellation(sale, items, *, allow_kept):
    sale_items = {
        item.pk: item
        for item in SaleItem.objects.select_for_update().filter(sale=sale).order_by("pk")
    }
    if not sale_items:
        raise ValidationError("A venda não possui itens.")
    rows, seen = [], set()
    for payload in items or []:
        sale_item_id = payload.get("sale_item_id")
        if (
            not isinstance(sale_item_id, int)
            or sale_item_id not in sale_items
            or sale_item_id in seen
        ):
            raise ValidationError("Item de venda inválido ou repetido.")
        seen.add(sale_item_id)
        item = sale_items[sale_item_id]
        returned = quantity_value(payload.get("returned_quantity", 0), allow_zero=True)
        lost = quantity_value(payload.get("lost_quantity", 0), allow_zero=True)
        kept = item.quantity - returned - lost
        if kept < 0:
            raise ValidationError("Retornado e perdido excedem a quantidade do item.")
        if kept and not allow_kept:
            raise ValidationError("Item mantido exige troca vinculada.")
        if item.cost_total is None:
            raise ValidationError("Venda sem custo histórico.")
        returned_cost, kept_cost, lost_cost = _allocate_amount(
            item.cost_total, [returned, kept, lost], MICRO
        )
        returned_net, kept_net, lost_net = _allocate_amount(
            item.net_total, [returned, kept, lost], CENT
        )
        rows.append(
            {
                "sale_item": item,
                "returned_quantity": returned,
                "kept_quantity": kept,
                "lost_quantity": lost,
                "returned_cost": returned_cost,
                "kept_cost": kept_cost,
                "lost_cost": lost_cost,
                "returned_net": returned_net,
                "kept_net": kept_net,
                "lost_net": lost_net,
            }
        )
    if seen != set(sale_items):
        raise ValidationError("Decomponha todos os itens da venda.")
    return rows


def _validate_refunds(refunds, net_total, label="Reembolso"):
    total = Decimal("0.00")
    clean = []
    for refund in refunds or []:
        method = refund.get("payment_method")
        if method not in METHODS:
            raise ValidationError(f"Forma de {label.lower()} inválida.")
        amount = decimal_value(refund.get("amount"), places=2)
        if amount <= 0:
            raise ValidationError(f"Cada {label.lower()} deve ser positivo.")
        total += amount
        clean.append({"payment_method": method, "amount": amount, "notes": refund.get("notes", "")})
    if total > net_total:
        raise ValidationError(f"{label} superior ao limite da venda.")
    return clean, total


def _cancellation_payload(sale_id, expected_version, reason, items, refunds, refund_justification):
    return {
        "sale_id": sale_id,
        "expected_version": expected_version,
        "reason": reason,
        "refund_justification": refund_justification,
        "items": [
            {
                "sale_item_id": row.get("sale_item_id"),
                "returned_quantity": row.get("returned_quantity", 0),
                "lost_quantity": row.get("lost_quantity", 0),
            }
            for row in items or []
        ],
        "refunds": [
            {
                "payment_method": refund.get("payment_method"),
                "amount": str(refund.get("amount")),
                "notes": refund.get("notes", ""),
            }
            for refund in refunds or []
        ],
    }


def _write_cancellation_details(sale, rows):
    for row in rows:
        SaleCancellationItem.objects.create(
            sale=sale,
            sale_item=row["sale_item"],
            returned_quantity=row["returned_quantity"],
            kept_quantity=row["kept_quantity"],
            lost_quantity=row["lost_quantity"],
            returned_cost=row["returned_cost"],
            kept_cost=row["kept_cost"],
            lost_cost=row["lost_cost"],
        )


def _return_eligible_units(*, sale, rows, actor, request_id):
    return_sale_stock(
        sale=sale,
        items=[
            {
                "sale_item": row["sale_item"],
                "product_id": row["sale_item"].product_id,
                "quantity": row["returned_quantity"],
                "value": row["returned_cost"],
            }
            for row in rows
            if row["returned_quantity"]
        ],
        actor=actor,
        request_id=request_id,
    )


def _write_refund_events(*, sale, refunds, actor, request_id, notes):
    operation = OperationRequest.objects.get(pk=request_id)
    for refund in refunds:
        PaymentEvent.objects.create(
            sale=sale,
            event_type=PaymentEvent.Type.REFUND,
            payment_method=refund["payment_method"],
            amount=refund["amount"],
            effective_date=timezone.localdate(),
            operation=operation,
            created_by=actor,
            notes=refund["notes"] or notes,
        )


def cancel_sale(
    *,
    actor,
    request_id,
    sale_id,
    expected_version,
    reason,
    items,
    refunds=None,
    refund_justification="",
):
    payload = _cancellation_payload(
        sale_id, expected_version, reason, items, refunds, refund_justification
    )

    def action():
        sale = Sale.objects.select_for_update().get(pk=sale_id)
        if sale.status == Sale.Status.CANCELLED:
            raise ValidationError("Venda já cancelada.")
        if sale.status != Sale.Status.COMPLETED:
            raise ValidationError("Somente vendas concluídas podem ser canceladas.")
        if sale.version != expected_version:
            raise ValidationError("Venda alterada por outra sessão. Recarregue e revise.")
        justification = _required_text(reason, "Informe o motivo do cancelamento.")
        rows = _decompose_cancellation(sale, items, allow_kept=False)
        returned_net = sum((row["returned_net"] for row in rows), Decimal("0.00"))
        clean_refunds, _ = _validate_refunds(refunds, returned_net, label="Reembolso")
        refund_note = (refund_justification or "").strip()
        if not clean_refunds and not refund_note:
            raise ValidationError("Informe o reembolso efetuado ou justifique a ausência.")
        if clean_refunds:
            original_methods = set(sale.payments.values_list("payment_method", flat=True))
            if any(refund["payment_method"] not in original_methods for refund in clean_refunds):
                raise ValidationError("Forma de reembolso não utilizada na venda.")
        _return_eligible_units(sale=sale, rows=rows, actor=actor, request_id=request_id)
        _write_cancellation_details(sale, rows)
        _write_refund_events(
            sale=sale,
            refunds=clean_refunds,
            actor=actor,
            request_id=request_id,
            notes=refund_note,
        )
        sale.status = Sale.Status.CANCELLED
        sale.cancelled_at = timezone.now()
        sale.cancelled_by = actor
        sale.cancellation_reason = justification
        sale.refund_justification = refund_note
        sale.version += 1
        sale.full_clean()
        sale.save()
        record_event(
            actor=actor,
            action="sales.cancelled",
            entity_type="Sale",
            entity_id=str(sale.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            before={"status": Sale.Status.COMPLETED, "version": expected_version},
            after={
                "status": sale.status,
                "version": sale.version,
                "reason": justification,
                "returned_value": str(sum((row["returned_cost"] for row in rows), Decimal("0"))),
                "lost_value": str(sum((row["lost_cost"] for row in rows), Decimal("0"))),
                "refund_total": str(
                    sum((refund["amount"] for refund in clean_refunds), Decimal("0"))
                ),
            },
        )
        return sale

    return _run(actor, request_id, "cancel", payload, action)


def _validate_new_items(new_items):
    seen = set()
    clean = []
    for row in new_items or []:
        product_id = row.get("product_id")
        if not isinstance(product_id, int) or product_id in seen:
            raise ValidationError("Produto novo inválido ou repetido na troca.")
        seen.add(product_id)
        quantity = quantity_value(row.get("quantity"))
        unit_price = decimal_value(row.get("unit_price"), places=2)
        if unit_price <= 0:
            raise ValidationError("O preço do item novo deve ser positivo.")
        clean.append({"product_id": product_id, "quantity": quantity, "unit_price": unit_price})
    return clean


def _replacement_payload(
    sale_id,
    expected_version,
    reason,
    items,
    new_items,
    complement_payments,
    refund_justification,
    sale_date,
):
    return {
        "sale_id": sale_id,
        "expected_version": expected_version,
        "reason": reason,
        "refund_justification": refund_justification,
        "sale_date": str(sale_date) if sale_date else "",
        "items": [
            {
                "sale_item_id": row.get("sale_item_id"),
                "returned_quantity": row.get("returned_quantity", 0),
                "lost_quantity": row.get("lost_quantity", 0),
            }
            for row in items or []
        ],
        "new_items": [
            {
                "product_id": row.get("product_id"),
                "quantity": row.get("quantity"),
                "unit_price": str(row.get("unit_price")),
            }
            for row in new_items or []
        ],
        "complement_payments": [
            {
                "payment_method": payment.get("payment_method"),
                "amount": str(payment.get("amount")),
                "notes": payment.get("notes", ""),
            }
            for payment in complement_payments or []
        ],
    }


def _compose_replacement(rows, new_items, products):
    composition = {}
    for row in rows:
        product_id = row["sale_item"].product_id
        composition[product_id] = {
            "retained_quantity": row["kept_quantity"] + row["lost_quantity"],
            "retained_net": row["kept_net"] + row["lost_net"],
            "retained_cost": row["kept_cost"] + row["lost_cost"],
            "original_item": row["sale_item"],
            "new_quantity": 0,
            "new_net": Decimal("0.00"),
            "new_unit_price": Decimal("0.00"),
        }
    for row in new_items:
        product = products[row["product_id"]]
        if not product.is_active or not product.is_sellable:
            raise ValidationError(f"{product.name} não está ativo e comercializável.")
        entry = composition.setdefault(
            row["product_id"],
            {
                "retained_quantity": 0,
                "retained_net": Decimal("0.00"),
                "retained_cost": Decimal("0.000000"),
                "original_item": None,
                "new_quantity": 0,
                "new_net": Decimal("0.00"),
                "new_unit_price": Decimal("0.00"),
            },
        )
        entry["new_quantity"] += row["quantity"]
        entry["new_net"] += row["unit_price"] * row["quantity"]
        entry["new_unit_price"] = row["unit_price"]
    composed = []
    for product_id in sorted(composition):
        entry = composition[product_id]
        quantity = entry["retained_quantity"] + entry["new_quantity"]
        if quantity == 0:
            continue
        desired_net = entry["retained_net"] + entry["new_net"]
        original = entry["original_item"]
        unit_price = entry["new_unit_price"] if entry["new_quantity"] else original.unit_price
        gross = rounded(unit_price * quantity, CENT)
        if gross < desired_net:
            unit_price = (desired_net / quantity).quantize(CENT, rounding=ROUND_UP)
            gross = rounded(unit_price * quantity, CENT)
        composed.append(
            {
                **entry,
                "product": products[product_id],
                "quantity": quantity,
                "unit_price": unit_price,
                "gross_total": gross,
                "discount_total": gross - desired_net,
                "net_total": desired_net,
            }
        )
    return composed


def _write_reused_payments(original, replacement):
    reuse_target = min(original.net_total, replacement.net_total)
    remaining = reuse_target
    reused = {}
    for payment in original.payments.order_by("pk"):
        if remaining <= 0:
            break
        amount = min(payment.amount, remaining)
        SalePayment.objects.create(
            sale=replacement,
            payment_method=payment.payment_method,
            amount=amount,
            notes=f"Reaproveitado da venda {original.sale_number}",
            origin_payment=payment,
        )
        reused[payment.pk] = amount
        remaining -= amount
    return reuse_target, reused


def create_replacement(
    *,
    actor,
    request_id,
    sale_id,
    expected_version,
    reason,
    items,
    new_items,
    complement_payments=None,
    refund_justification="",
    sale_date=None,
    below_cost_confirmed=False,
):
    payload = _replacement_payload(
        sale_id,
        expected_version,
        reason,
        items,
        new_items,
        complement_payments,
        refund_justification,
        sale_date,
    )
    payload["below_cost_confirmed"] = bool(below_cost_confirmed)

    def action():
        original = Sale.objects.select_for_update().get(pk=sale_id)
        if original.status == Sale.Status.CANCELLED:
            raise ValidationError("Venda já cancelada.")
        if original.status != Sale.Status.COMPLETED:
            raise ValidationError("Somente vendas concluídas podem gerar troca.")
        if original.version != expected_version:
            raise ValidationError("Venda alterada por outra sessão. Recarregue e revise.")
        if Sale.objects.filter(replacement_of=original).exists():
            raise ValidationError("Esta venda já possui substituta vinculada.")
        justification = _required_text(reason, "Informe o motivo da troca.")
        rows = _decompose_cancellation(original, items, allow_kept=True)
        clean_new = _validate_new_items(new_items)
        if not clean_new and all(
            row["returned_quantity"] == 0 and row["lost_quantity"] == 0 for row in rows
        ):
            raise ValidationError("A troca não tem diferença física ou comercial.")
        product_ids = {row["sale_item"].product_id for row in rows} | {
            row["product_id"] for row in clean_new
        }
        try:
            products = _lock_products(product_ids)
        except Product.DoesNotExist:
            raise ValidationError("Produto novo inexistente.") from None
        composed = _compose_replacement(rows, clean_new, products)
        replacement_total = decimal_value(
            sum((entry["net_total"] for entry in composed), Decimal("0.00")),
            places=2,
            maximum=MAX_COMMERCIAL,
        )
        if replacement_total <= 0:
            raise ValidationError("Troca sem itens não gera venda substituta.")
        trade_date = sale_date or timezone.localdate()
        if isinstance(trade_date, str):
            try:
                trade_date = date.fromisoformat(trade_date)
            except ValueError:
                raise ValidationError("Data da troca inválida.") from None
        if trade_date > timezone.localdate():
            raise ValidationError("A data da troca não pode ser futura.")

        replacement = Sale(
            sale_number=_next_number(),
            status=Sale.Status.DRAFT,
            customer_name=original.customer_name,
            sale_date=trade_date,
            notes=f"Troca da venda {original.sale_number}",
            created_by=actor,
            version=1,
            replacement_of=original,
        )
        replacement.full_clean()
        replacement.save()

        created_items = []
        for entry in composed:
            product = entry["product"]
            discount = entry["discount_total"]
            item = SaleItem.objects.create(
                sale=replacement,
                product=product,
                quantity=entry["quantity"],
                product_name_snapshot=product.name,
                sku_snapshot=product.sku,
                category=product.category,
                category_name_snapshot=product.category.name,
                catalog_unit_price=product.sale_price or Decimal("0.00"),
                unit_price=entry["unit_price"],
                gross_total=entry["gross_total"],
                discount_type=Sale.DiscountType.FIXED if discount else Sale.DiscountType.NONE,
                discount_input=discount,
                discount_total=discount,
                allocated_discount=Decimal("0.00"),
                net_total=entry["net_total"],
            )
            created_items.append((item, entry))
        replacement.gross_total = sum((entry["gross_total"] for entry in composed), Decimal("0.00"))
        replacement.item_discount_total = sum(
            (entry["discount_total"] for entry in composed), Decimal("0.00")
        )
        replacement.general_discount_type = Sale.DiscountType.NONE
        replacement.general_discount_input = Decimal("0")
        replacement.general_discount_total = Decimal("0.00")
        replacement.net_total = replacement_total

        if replacement.gross_total - replacement.item_discount_total != replacement.net_total:
            raise ValidationError("Totais inconsistentes na troca.")
        replacement.full_clean()
        replacement.save()

        _return_eligible_units(sale=original, rows=rows, actor=actor, request_id=request_id)
        new_pairs = [(item, entry) for item, entry in created_items if entry["new_quantity"]]
        new_costs = consume_sale_stock(
            sale=replacement,
            items=[
                {
                    "sale_item": item,
                    "product_id": item.product_id,
                    "quantity": entry["new_quantity"],
                }
                for item, entry in new_pairs
            ],
            actor=actor,
            request_id=request_id,
        )
        new_cost_by_item = {
            item.pk: cost for (item, _), cost in zip(new_pairs, new_costs, strict=True)
        }
        below_cost = any(
            cost > entry["new_net"] for (_, entry), cost in zip(new_pairs, new_costs, strict=True)
        )
        if below_cost and not below_cost_confirmed:
            raise ValidationError("Itens novos abaixo do custo exigem confirmação explícita.")
        cost_total = Decimal("0.000000")
        for item, entry in created_items:
            total = entry["retained_cost"] + new_cost_by_item.get(item.pk, Decimal("0.000000"))
            item.cost_total = total
            item.unit_cost_snapshot = rounded(total / item.quantity)
            item.save(update_fields=["cost_total", "unit_cost_snapshot"])
            cost_total += total
        replacement.cost_total = cost_total

        reuse_target, reused = _write_reused_payments(original, replacement)
        complement = replacement_total - reuse_target
        if complement > 0:
            clean_complement, complement_total = _validate_refunds(
                complement_payments, complement, label="Complemento"
            )
            if complement_total != complement:
                raise ValidationError(
                    f"O complemento ({complement_total}) deve ser igual à diferença "
                    f"da troca ({complement})."
                )
            operation = OperationRequest.objects.get(pk=request_id)
            for payment in clean_complement:
                SalePayment.objects.create(sale=replacement, **payment)
                PaymentEvent.objects.create(
                    sale=replacement,
                    event_type=PaymentEvent.Type.RECEIPT,
                    payment_method=payment["payment_method"],
                    amount=payment["amount"],
                    effective_date=trade_date,
                    operation=operation,
                    created_by=actor,
                    notes=payment["notes"],
                )
        elif complement_payments:
            raise ValidationError("Não há complemento a receber nesta troca.")

        refund_total = original.net_total - reuse_target
        if refund_total > 0:
            refunds = []
            for payment in original.payments.order_by("pk"):
                leftover = payment.amount - reused.get(payment.pk, Decimal("0.00"))
                if leftover > 0:
                    refunds.append(
                        {
                            "payment_method": payment.payment_method,
                            "amount": leftover,
                            "notes": refund_justification,
                        }
                    )
            _write_refund_events(
                sale=original,
                refunds=refunds,
                actor=actor,
                request_id=request_id,
                notes=refund_justification or "Diferença da troca",
            )
        elif refund_justification:
            original.refund_justification = refund_justification

        _write_cancellation_details(original, rows)
        original.status = Sale.Status.CANCELLED
        original.cancelled_at = timezone.now()
        original.cancelled_by = actor
        original.cancellation_reason = justification
        original.refund_justification = (refund_justification or "").strip()
        original.version += 1
        original.full_clean()
        original.save()

        replacement.status = Sale.Status.COMPLETED
        replacement.completed_by = actor
        replacement.completed_at = timezone.now()
        if below_cost:
            replacement.below_cost_confirmed_at = timezone.now()
            replacement.below_cost_confirmed_by = actor
        replacement.version += 1
        replacement.full_clean()
        replacement.save()

        operation = OperationRequest.objects.get(pk=request_id)
        record_event(
            actor=actor,
            action="sales.cancelled",
            entity_type="Sale",
            entity_id=str(original.pk),
            operation=operation,
            before={"status": Sale.Status.COMPLETED, "version": expected_version},
            after={
                "status": original.status,
                "version": original.version,
                "reason": justification,
                "replacement_id": replacement.pk,
            },
        )
        record_event(
            actor=actor,
            action="sales.replacement_created",
            entity_type="Sale",
            entity_id=str(replacement.pk),
            operation=operation,
            after={
                "status": replacement.status,
                "net_total": str(replacement.net_total),
                "complement": str(complement),
                "refund": str(refund_total),
                "original_id": original.pk,
            },
        )
        return replacement

    return _run(actor, request_id, "replacement", payload, action)
