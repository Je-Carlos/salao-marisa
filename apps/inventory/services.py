"""Explicit stock write boundary. No external calls while database locks are held."""

from datetime import date
from decimal import Decimal, localcontext

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.audit.services import record_event
from apps.catalog.models import Product, Supplier
from apps.core.models import OperationRequest
from apps.core.services import execute_once

from .costing import (
    MAX_COMMERCIAL,
    MAX_UNIT,
    acquisition_value,
    average_cost,
    decimal_value,
    outgoing_value,
    quantity_value,
    rounded,
    validate_balance,
)
from .models import (
    InventoryCount,
    InventorySession,
    Purchase,
    PurchaseItem,
    StockBalance,
    StockMovement,
    StockReservation,
)

OUT_TYPES = {"INTERNAL_USE", "LOSS", "DAMAGE", "GIFT", "SUPPLIER_RETURN", "OTHER_OUT"}


def initialize_balance(*, product):
    return StockBalance.objects.create(product=product)


def _reason(reason):
    if not isinstance(reason, str) or not reason.strip():
        raise ValidationError("Informe a justificativa.")
    return reason.strip()


def _run(actor, request_id, kind, payload, callback, model=StockMovement):
    operation = execute_once(
        key=request_id,
        actor=actor,
        operation_type=f"inventory.{kind}",
        payload=payload,
        action=lambda: (model.__name__, callback().pk),
    )
    return model.objects.get(pk=operation.result_entity_id)


def _balance(product_id):
    Product.objects.select_for_update().get(pk=product_id)
    return StockBalance.objects.select_for_update().get(product_id=product_id)


def outgoing_costs(quantities, balances=None):
    """Value appropriated for each product quantity, without writing."""
    if balances is None:
        balances = {
            balance.product_id: balance
            for balance in StockBalance.objects.filter(product_id__in=sorted(quantities))
        }
    costs = []
    for product_id, quantity in quantities.items():
        balance = balances.get(product_id)
        if balance is None:
            raise ValidationError("Produto sem saldo cadastrado.")
        costs.append(outgoing_value(balance.physical_quantity, balance.stock_value, quantity))
    return costs


def lock_stock(product_ids):
    """Lock all products, then all balances, in ascending id order."""
    ids = sorted(set(product_ids))
    for pk in ids:
        Product.objects.select_for_update().get(pk=pk)
    balances = {pk: StockBalance.objects.select_for_update().get(product_id=pk) for pk in ids}
    return balances


def lock_sale_reservations(sale):
    return {
        reservation.product_id: reservation
        for reservation in StockReservation.objects.select_for_update()
        .filter(sale=sale)
        .order_by("product_id")
    }


def sync_sale_reservations(*, sale, quantities):
    """Replace a draft's reservations with the desired quantities, atomically."""
    existing = lock_sale_reservations(sale)
    product_ids = sorted(set(quantities) | set(existing))
    if not product_ids:
        return
    balances = lock_stock(product_ids)
    for product_id in product_ids:
        balance = balances[product_id]
        reservation = existing.get(product_id)
        previous = reservation.quantity if reservation else 0
        desired = quantities.get(product_id, 0)
        quantity_value(desired, allow_zero=True)
        if desired > balance.available_quantity + previous:
            raise ValidationError("Quantidade superior ao saldo disponível para esta venda.")
        balance.reserved_quantity += desired - previous
        validate_balance(balance.physical_quantity, balance.reserved_quantity, balance.stock_value)
        balance.save(update_fields=["reserved_quantity", "updated_at"])
        if desired and reservation:
            reservation.quantity = desired
            reservation.save(update_fields=["quantity", "updated_at"])
        elif desired:
            StockReservation.objects.create(sale=sale, product_id=product_id, quantity=desired)
        elif reservation:
            reservation.delete()


def release_sale_reservations(*, sale):
    reservations = list(lock_sale_reservations(sale).values())
    if not reservations:
        return
    balances = lock_stock({reservation.product_id for reservation in reservations})
    for reservation in reservations:
        balance = balances[reservation.product_id]
        balance.reserved_quantity -= reservation.quantity
        validate_balance(balance.physical_quantity, balance.reserved_quantity, balance.stock_value)
        balance.save(update_fields=["reserved_quantity", "updated_at"])
        reservation.delete()


def consume_sale_reservations(*, sale, items, actor, request_id):
    """Consume the sale's own reservations and write SALE movements."""
    product_ids = sorted({item["product_id"] for item in items})
    reservations = lock_sale_reservations(sale)
    balances = lock_stock(product_ids)
    for item in items:
        reservation = reservations.get(item["product_id"])
        quantity = item["quantity"]
        if reservation is None or reservation.quantity < quantity:
            raise ValidationError("Reserva insuficiente para concluir a venda.")
        balance = balances[item["product_id"]]
        balance.reserved_quantity -= quantity
        validate_balance(balance.physical_quantity, balance.reserved_quantity, balance.stock_value)
        balance.save(update_fields=["reserved_quantity", "updated_at"])
        reservation.quantity -= quantity
        if reservation.quantity:
            reservation.save(update_fields=["quantity", "updated_at"])
        else:
            reservation.delete()
        _movement(
            balance,
            actor,
            request_id,
            "SALE",
            -quantity,
            -item["value"],
            sale_item=item["sale_item"],
            unit_cost=rounded(item["value"] / quantity),
        )
    if StockReservation.objects.filter(sale=sale).exists():
        raise ValidationError("Existem reservas não consumidas nesta venda.")


def return_sale_stock(*, sale, items, actor, request_id):
    """Re-add eligible sale units at their historical cost. Never below zero."""
    if not items:
        return []
    product_ids = sorted({item["product_id"] for item in items})
    balances = lock_stock(product_ids)
    movements = []
    for item in items:
        sale_item = item["sale_item"]
        if sale_item.sale_id != sale.pk:
            raise ValidationError("Item pertence a outra venda.")
        quantity = quantity_value(item["quantity"])
        value = decimal_value(item["value"])
        movement = _movement(
            balances[item["product_id"]],
            actor,
            request_id,
            "SALE_RETURN",
            quantity,
            value,
            reason=f"Cancelamento da venda {sale.sale_number}",
            unit_cost=rounded(value / quantity),
            sale_item=sale_item,
        )
        movements.append(movement)
    return movements


def consume_sale_stock(*, sale, items, actor, request_id):
    """Write SALE movements for units leaving without a reservation (replacement)."""
    if not items:
        return []
    product_ids = sorted({item["product_id"] for item in items})
    balances = lock_stock(product_ids)
    costs = []
    for item in items:
        sale_item = item["sale_item"]
        if sale_item.sale_id != sale.pk:
            raise ValidationError("Item pertence a outra venda.")
        quantity = quantity_value(item["quantity"])
        balance = balances[item["product_id"]]
        value = outgoing_value(balance.physical_quantity, balance.stock_value, quantity)
        _movement(
            balance,
            actor,
            request_id,
            "SALE",
            -quantity,
            -value,
            unit_cost=rounded(value / quantity),
            sale_item=sale_item,
        )
        costs.append(value)
    return costs


def _movement(
    balance, actor, request_id, kind, quantity, value, *, reason="", unit_cost=None, **links
):
    new_quantity = balance.physical_quantity + quantity
    new_value = balance.stock_value + value
    validate_balance(new_quantity, balance.reserved_quantity, new_value)
    if quantity < 0 and -quantity > balance.available_quantity:
        raise ValidationError("Quantidade superior ao saldo disponível.")
    reference = unit_cost
    if reference is None:
        reference = average_cost(balance.physical_quantity, balance.stock_value) or Decimal(0)
    reference = decimal_value(reference, maximum=MAX_UNIT)
    movement = StockMovement(
        product_id=balance.product_id,
        movement_type=kind,
        quantity_delta=quantity,
        quantity_before=balance.physical_quantity,
        quantity_after=new_quantity,
        value_before=balance.stock_value,
        value_after=new_value,
        value_delta=value,
        unit_cost=reference,
        stock_version=balance.stock_version + 1,
        operation_id=request_id,
        created_by=actor,
        reason=reason,
        **links,
    )
    movement.full_clean()
    movement.save()
    balance.physical_quantity, balance.stock_value = new_quantity, new_value
    balance.stock_version += 1
    balance.save(update_fields=["physical_quantity", "stock_value", "stock_version", "updated_at"])
    record_event(
        actor=actor,
        action=f"inventory.{kind.lower()}",
        entity_type="StockMovement",
        entity_id=str(movement.pk),
        operation=OperationRequest.objects.get(pk=request_id),
        before={"physical": movement.quantity_before, "value": str(movement.value_before)},
        after={"physical": new_quantity, "value": str(new_value), "version": balance.stock_version},
    )
    return movement


def register_purchase(*, actor, request_id, data):
    payload = {**data}
    if "purchase_date" in payload:
        payload["purchase_date"] = str(payload["purchase_date"])

    def action():
        rows = data.get("items", [])
        if not rows:
            raise ValidationError("Adicione ao menos um item.")
        supplier = None
        if data.get("supplier_id"):
            supplier = Supplier.objects.get(pk=data["supplier_id"])
        try:
            purchase_date = date.fromisoformat(
                str(payload.get("purchase_date", timezone.localdate()))
            )
        except ValueError:
            raise ValidationError("Data da compra inválida.") from None
        totals = [acquisition_value(row["quantity"], row["unit_cost"]) for row in rows]
        with localcontext() as ctx:
            ctx.prec = 60
            total = decimal_value(sum(totals), places=2, maximum=MAX_COMMERCIAL)
        product_ids = sorted({row["product_id"] for row in rows})
        # Lock each group completely before the next, including grouped purchases.
        products = {pk: Product.objects.select_for_update().get(pk=pk) for pk in product_ids}
        balances = {
            pk: StockBalance.objects.select_for_update().get(product_id=pk) for pk in product_ids
        }
        purchase = Purchase(
            supplier=supplier,
            supplier_name_snapshot=supplier.name if supplier else "",
            document_number=data.get("document_number", ""),
            purchase_date=purchase_date,
            total_cost=total,
            notes=data.get("notes", ""),
            created_by=actor,
            operation_id=request_id,
        )
        purchase.full_clean()
        purchase.save()
        for row, value in zip(rows, totals, strict=True):
            balance = balances[row["product_id"]]
            product = products[row["product_id"]]
            item = PurchaseItem.objects.create(
                purchase=purchase,
                product=product,
                quantity=row["quantity"],
                unit_cost=row["unit_cost"],
                total_cost=value,
                product_name_snapshot=product.name,
                sku_snapshot=product.sku,
            )
            _movement(
                balance,
                actor,
                request_id,
                "PURCHASE",
                row["quantity"],
                value,
                unit_cost=decimal_value(row["unit_cost"], maximum=MAX_UNIT),
                purchase_item=item,
            )
        return purchase

    return _run(actor, request_id, "purchase", payload, action, Purchase)


def register_initial_balance(*, actor, request_id, product_id, quantity, unit_cost):
    payload = dict(product_id=product_id, quantity=quantity, unit_cost=unit_cost)

    def action():
        value = acquisition_value(quantity, unit_cost)
        balance = _balance(product_id)
        if StockMovement.objects.filter(product_id=product_id).exists():
            raise ValidationError("Saldo inicial exige produto sem histórico.")
        return _movement(
            balance,
            actor,
            request_id,
            "INITIAL_BALANCE",
            quantity,
            value,
            unit_cost=decimal_value(unit_cost, maximum=MAX_UNIT),
        )

    return _run(actor, request_id, "initial", payload, action)


def _purchase_item_lock(pk):
    item = PurchaseItem.objects.get(pk=pk)
    Purchase.objects.select_for_update().get(pk=item.purchase_id)
    return PurchaseItem.objects.select_for_update().get(pk=pk)


def _remaining(movement):
    corrections = list(movement.corrections.all())
    return (
        abs(movement.quantity_delta) - sum(abs(m.quantity_delta) for m in corrections),
        abs(movement.value_delta) - sum(abs(m.value_delta) for m in corrections),
    )


def _return_capacity(item):
    movements = list(item.movements.filter(reversal_of__isnull=True))
    purchased = sum(_remaining(m)[0] for m in movements if m.movement_type == "PURCHASE")
    returned = sum(_remaining(m)[0] for m in movements if m.movement_type == "SUPPLIER_RETURN")
    return purchased - returned


def register_stock_out(
    *, actor, request_id, product_id, quantity, movement_type, reason, purchase_item_id=None
):
    payload = dict(
        product_id=product_id,
        quantity=quantity,
        movement_type=movement_type,
        reason=reason,
        purchase_item_id=purchase_item_id,
    )

    def action():
        quantity_value(quantity)
        justification = _reason(reason)
        if movement_type not in OUT_TYPES:
            raise ValidationError("Tipo de saída inválido.")
        item = _purchase_item_lock(purchase_item_id) if purchase_item_id else None
        if movement_type == "SUPPLIER_RETURN":
            if not item or item.product_id != product_id or quantity > _return_capacity(item):
                raise ValidationError("Devolução excede a quantidade líquida da compra de origem.")
        elif item:
            raise ValidationError("Compra de origem só se aplica à devolução ao fornecedor.")
        balance = _balance(product_id)
        value = outgoing_value(balance.physical_quantity, balance.stock_value, quantity)
        return _movement(
            balance,
            actor,
            request_id,
            movement_type,
            -quantity,
            -value,
            reason=justification,
            purchase_item=item,
        )

    return _run(actor, request_id, "out", payload, action)


def adjust_stock(
    *,
    actor,
    request_id,
    product_id,
    reason,
    quantity_delta=0,
    value_delta=None,
    unit_cost=None,
    origin_movement_id=None,
):
    payload = dict(
        product_id=product_id,
        reason=reason,
        quantity_delta=quantity_delta,
        value_delta=value_delta,
        unit_cost=unit_cost,
        origin_movement_id=origin_movement_id,
    )

    def action():
        justification = _reason(reason)
        quantity_value(quantity_delta, signed=True, allow_zero=True)
        origin = None
        if origin_movement_id:
            origin = StockMovement.objects.select_for_update().get(pk=origin_movement_id)
            if origin.product_id != product_id:
                raise ValidationError("Movimento de origem pertence a outro produto.")
        balance = _balance(product_id)
        if quantity_delta == 0:
            value = decimal_value(value_delta, signed=True)
            if not value or not balance.physical_quantity:
                raise ValidationError("Ajuste de custo exige saldo físico e variação não nula.")
            kind = "COST_ADJUSTMENT"
        else:
            if value_delta is not None:
                raise ValidationError("Ajuste físico não aceita alteração livre de valor.")
            value = _quantity_value(balance, quantity_delta, unit_cost)
            kind = "ADJUSTMENT"
        return _movement(
            balance,
            actor,
            request_id,
            kind,
            quantity_delta,
            value,
            reason=justification,
            origin_movement=origin,
            unit_cost=average_cost(balance.physical_quantity, balance.stock_value)
            if balance.physical_quantity
            else decimal_value(unit_cost or 0, maximum=MAX_UNIT),
        )

    return _run(actor, request_id, "adjust", payload, action)


def _quantity_value(balance, quantity, unit_cost):
    if quantity < 0:
        return -outgoing_value(balance.physical_quantity, balance.stock_value, -quantity)
    if balance.physical_quantity:
        with localcontext() as ctx:
            ctx.prec = 60
            return rounded(balance.stock_value * quantity / balance.physical_quantity)
    if unit_cost is None:
        raise ValidationError("Informe o custo para uma entrada sem saldo físico.")
    with localcontext() as ctx:
        ctx.prec = 60
        return rounded(decimal_value(unit_cost, maximum=MAX_UNIT) * quantity)


def _correction_preview(movement, balance, quantity, value, unit_cost):
    if movement.sale_item_id:
        raise ValidationError("Movimentos de venda são corrigidos pelo cancelamento ou troca.")
    if movement.reversal_of_id:
        raise ValidationError("Corrija este movimento por ajuste justificado vinculado.")
    remaining_q, remaining_v = _remaining(movement)
    if movement.quantity_delta:
        requested = remaining_q if quantity is None else quantity_value(quantity)
        if not requested or requested > remaining_q or value is not None:
            raise ValidationError("Quantidade excede o restante corrigível.")
        delta_q = -requested if movement.quantity_delta > 0 else requested
        exact = (
            balance.stock_version == movement.stock_version
            and requested == abs(movement.quantity_delta)
            and not movement.corrections.exists()
        )
        delta_v = -movement.value_delta if exact else _quantity_value(balance, delta_q, unit_cost)
    else:
        if quantity is not None:
            raise ValidationError("Correção de custo não aceita quantidade.")
        requested = remaining_v if value is None else decimal_value(value)
        if not requested or requested > remaining_v:
            raise ValidationError("Valor excede o restante corrigível.")
        delta_q = 0
        delta_v = -requested if movement.value_delta > 0 else requested
        exact = balance.stock_version == movement.stock_version and requested == abs(
            movement.value_delta
        )
    validate_balance(
        balance.physical_quantity + delta_q,
        balance.reserved_quantity,
        balance.stock_value + delta_v,
    )
    if movement.movement_type == "PURCHASE" and -delta_q > _return_capacity(movement.purchase_item):
        raise ValidationError("Corrigir a compra conflita com devoluções já registradas.")
    return dict(
        mode="EXACT" if exact else "COMPENSATION",
        quantity_delta=delta_q,
        value_delta=delta_v,
        remaining_quantity=remaining_q,
        remaining_value=max(Decimal(0), remaining_v),
        expected_version=balance.stock_version,
        unit_cost=unit_cost,
    )


def preview_correction(*, movement_id, quantity=None, value=None, unit_cost=None):
    movement = StockMovement.objects.get(pk=movement_id)
    balance = StockBalance.objects.get(product_id=movement.product_id)
    return _correction_preview(movement, balance, quantity, value, unit_cost)


def correct_movement(
    *,
    actor,
    request_id,
    movement_id,
    expected_version,
    reason,
    quantity=None,
    value=None,
    unit_cost=None,
):
    payload = dict(
        movement_id=movement_id,
        expected_version=expected_version,
        reason=reason,
        quantity=quantity,
        value=value,
        unit_cost=unit_cost,
    )

    def action():
        justification = _reason(reason)
        original = StockMovement.objects.get(pk=movement_id)
        if original.purchase_item_id:
            _purchase_item_lock(original.purchase_item_id)
        original = StockMovement.objects.select_for_update().get(pk=movement_id)
        balance = _balance(original.product_id)
        if balance.stock_version != expected_version:
            raise ValidationError("Estoque alterado após revisão. Revise novamente.")
        preview = _correction_preview(original, balance, quantity, value, unit_cost)
        kind = "REVERSAL" if preview["quantity_delta"] else "COST_ADJUSTMENT"
        return _movement(
            balance,
            actor,
            request_id,
            kind,
            preview["quantity_delta"],
            preview["value_delta"],
            reason=justification,
            reversal_of=original,
            correction_mode=preview["mode"],
            purchase_item=original.purchase_item,
            unit_cost=original.unit_cost
            if preview["mode"] == "EXACT"
            else (
                average_cost(balance.physical_quantity, balance.stock_value)
                if balance.physical_quantity
                else decimal_value(unit_cost or 0, maximum=MAX_UNIT)
            ),
        )

    return _run(actor, request_id, "correct", payload, action)


def start_inventory(*, actor, request_id, product_ids=None, notes=""):
    payload = {
        "product_ids": sorted(product_ids) if product_ids is not None else None,
        "notes": notes,
    }

    def action():
        if product_ids is None:
            scope = InventorySession.Scope.FULL
            ids = list(
                StockBalance.objects.order_by("product_id").values_list("product_id", flat=True)
            )
        else:
            scope = InventorySession.Scope.SELECTED
            ids = sorted({int(pk) for pk in product_ids})
            if not ids:
                raise ValidationError("Selecione ao menos um produto.")
        balances = {
            balance.product_id: balance
            for balance in StockBalance.objects.select_for_update()
            .filter(product_id__in=ids)
            .order_by("product_id")
        }
        if set(balances) != set(ids):
            raise ValidationError("Produto sem saldo cadastrado.")
        if not ids:
            raise ValidationError("Nenhum saldo cadastrado para inventariar.")
        session = InventorySession(scope=scope, notes=notes, created_by=actor)
        session.full_clean()
        session.save()
        for product_id in ids:
            balance = balances[product_id]
            InventoryCount.objects.create(
                session=session,
                product_id=product_id,
                expected_physical=balance.physical_quantity,
                counted_physical=balance.physical_quantity,
                captured_version=balance.stock_version,
                counted_by=actor,
            )
        record_event(
            actor=actor,
            action="inventory.session_started",
            entity_type="InventorySession",
            entity_id=str(session.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            after={"scope": scope, "products": len(ids)},
        )
        return session

    return _run(actor, request_id, "inventory_start", payload, action, InventorySession)


def record_count(*, actor, request_id, session_id, product_id, counted_physical, notes=""):
    payload = {
        "session_id": session_id,
        "product_id": product_id,
        "counted_physical": counted_physical,
        "notes": notes,
    }

    def action():
        session = InventorySession.objects.select_for_update().get(pk=session_id)
        if session.status != InventorySession.Status.IN_PROGRESS:
            raise ValidationError("O inventário não está em andamento.")
        count = (
            InventoryCount.objects.filter(session=session, product_id=product_id)
            .select_related("product")
            .first()
        )
        if count is None:
            raise ValidationError("Produto não pertence a este inventário.")
        quantity_value(counted_physical, allow_zero=True)
        balance = StockBalance.objects.select_for_update().get(product_id=product_id)
        count.expected_physical = balance.physical_quantity
        count.counted_physical = counted_physical
        count.captured_version = balance.stock_version
        count.counted_by = actor
        count.notes = notes
        count.full_clean()
        count.save()
        session.version += 1
        session.save(update_fields=["version"])
        record_event(
            actor=actor,
            action="inventory.count_recorded",
            entity_type="InventoryCount",
            entity_id=str(count.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            after={
                "session_id": session.pk,
                "product_id": product_id,
                "counted": counted_physical,
                "version": balance.stock_version,
            },
        )
        return count

    return _run(actor, request_id, "inventory_count", payload, action, InventoryCount)


def inventory_preview(*, session):
    rows = []
    for count in session.counts.select_related("product").order_by("product_id"):
        balance = StockBalance.objects.get(product_id=count.product_id)
        rows.append(
            {
                "count": count,
                "product": count.product,
                "expected_physical": balance.physical_quantity,
                "counted_physical": count.counted_physical,
                "difference": count.counted_physical - balance.physical_quantity,
                "reserved_quantity": balance.reserved_quantity,
                "stale": balance.stock_version != count.captured_version,
                "reserved_conflict": count.counted_physical < balance.reserved_quantity,
                "current_version": balance.stock_version,
            }
        )
    return rows


def confirm_inventory(*, actor, request_id, session_id, expected_version, reason):
    payload = {
        "session_id": session_id,
        "expected_version": expected_version,
        "reason": reason,
    }

    def action():
        justification = _reason(reason)
        session = InventorySession.objects.select_for_update().get(pk=session_id)
        if session.status != InventorySession.Status.IN_PROGRESS:
            raise ValidationError("O inventário não está em andamento.")
        if session.version != expected_version:
            raise ValidationError("Inventário alterado por outra sessão. Recarregue e revise.")
        counts = list(session.counts.select_related("product").order_by("product_id"))
        if not counts:
            raise ValidationError("O inventário não possui contagens.")
        balances = lock_stock({count.product_id for count in counts})
        stale = [
            count.product.name
            for count in counts
            if balances[count.product_id].stock_version != count.captured_version
        ]
        if stale:
            raise ValidationError(
                "Contagem desatualizada para: " + ", ".join(stale) + ". Reconte antes de confirmar."
            )
        conflicts = [
            count.product.name
            for count in counts
            if count.counted_physical < balances[count.product_id].reserved_quantity
        ]
        if conflicts:
            raise ValidationError(
                "Contagem menor que o reservado para: "
                + ", ".join(conflicts)
                + ". Resolva os rascunhos antes de confirmar."
            )
        for count in counts:
            balance = balances[count.product_id]
            delta = count.counted_physical - balance.physical_quantity
            if delta == 0:
                continue
            try:
                value = _quantity_value(balance, delta, None)
            except ValidationError:
                raise ValidationError(
                    f"{count.product.name} sem saldo físico exige ajuste de custo "
                    "antes do inventário."
                ) from None
            _movement(
                balance,
                actor,
                request_id,
                "INVENTORY_ADJUSTMENT",
                delta,
                value,
                reason=f"Inventário {session.pk}: {justification}",
                unit_cost=rounded(abs(value) / abs(delta)),
            )
        session.status = InventorySession.Status.COMPLETED
        session.completed_at = timezone.now()
        session.completed_by = actor
        session.version += 1
        session.full_clean()
        session.save()
        record_event(
            actor=actor,
            action="inventory.session_confirmed",
            entity_type="InventorySession",
            entity_id=str(session.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            before={"status": InventorySession.Status.IN_PROGRESS},
            after={
                "status": session.status,
                "version": session.version,
                "counts": len(counts),
                "reason": justification,
            },
        )
        return session

    return _run(actor, request_id, "inventory_confirm", payload, action, InventorySession)


def cancel_inventory(*, actor, request_id, session_id, expected_version, reason):
    payload = {
        "session_id": session_id,
        "expected_version": expected_version,
        "reason": reason,
    }

    def action():
        justification = _reason(reason)
        session = InventorySession.objects.select_for_update().get(pk=session_id)
        if session.status != InventorySession.Status.IN_PROGRESS:
            raise ValidationError("O inventário não está em andamento.")
        if session.version != expected_version:
            raise ValidationError("Inventário alterado por outra sessão. Recarregue e revise.")
        session.status = InventorySession.Status.CANCELLED
        session.cancelled_at = timezone.now()
        session.cancelled_by = actor
        session.version += 1
        session.full_clean()
        session.save()
        record_event(
            actor=actor,
            action="inventory.session_cancelled",
            entity_type="InventorySession",
            entity_id=str(session.pk),
            operation=OperationRequest.objects.get(pk=request_id),
            before={"status": InventorySession.Status.IN_PROGRESS},
            after={
                "status": session.status,
                "version": session.version,
                "reason": justification,
            },
        )
        return session

    return _run(actor, request_id, "inventory_cancel", payload, action, InventorySession)
