from uuid import uuid5

from django.core.exceptions import ValidationError
from django.db import connection, transaction

from apps.audit.services import record_event
from apps.core.services import execute_once
from apps.inventory.models import StockBalance
from apps.inventory.services import initialize_balance, register_initial_balance

from .models import Product

PRODUCT_FIELDS = (
    "name",
    "description",
    "brand",
    "category",
    "preferred_supplier",
    "sale_price",
    "is_sellable",
    "minimum_stock",
    "target_stock",
    "notes",
)


def create_product(*, actor, request_id, data, initial_balance=None):
    payload = {
        key: str(value.pk if hasattr(value, "pk") else value)
        for key, value in data.items()
        if key in PRODUCT_FIELDS
    }

    if initial_balance:
        payload["initial_balance"] = initial_balance

    def action():
        with connection.cursor() as cursor:
            cursor.execute("SELECT nextval('product_sku_sequence')")
            sku = f"PRD-{cursor.fetchone()[0]:06d}"
        product = Product(
            sku=sku, **{key: value for key, value in data.items() if key in PRODUCT_FIELDS}
        )
        product.full_clean()
        product.save()
        initialize_balance(product=product)
        if initial_balance:
            from uuid import UUID

            register_initial_balance(
                actor=actor,
                request_id=uuid5(UUID(str(request_id)), "initial_balance"),
                product_id=product.pk,
                **initial_balance,
            )
        record_event(
            actor=actor,
            action="product.created",
            entity_type="Product",
            entity_id=str(product.pk),
            after={"sku": sku, "name": product.name},
        )
        return "Product", product.pk

    operation = execute_once(
        key=request_id,
        actor=actor,
        operation_type="catalog.create_product",
        payload=payload,
        action=action,
    )
    return Product.objects.get(pk=operation.result_entity_id)


@transaction.atomic
def update_product(*, actor, product_id, data):
    product = Product.objects.select_for_update().get(pk=product_id)
    if data.get("is_sellable") is False and product.is_sellable:
        balance = StockBalance.objects.select_for_update().get(product_id=product_id)
        if balance.reserved_quantity:
            raise ValidationError(
                "Existem reservas ativas. Resolva os rascunhos antes de desmarcar comercializável."
            )
    before = {"name": product.name, "sale_price": str(product.sale_price)}
    for key in PRODUCT_FIELDS:
        if key in data:
            setattr(product, key, data[key])
    product.full_clean()
    product.save()
    record_event(
        actor=actor,
        action="product.updated",
        entity_type="Product",
        entity_id=str(product.pk),
        before=before,
        after={"name": product.name, "sale_price": str(product.sale_price)},
    )
    return product


def set_product_active(*, actor, request_id, product_id, active):
    payload = {"product_id": product_id, "active": bool(active)}

    def action():
        product = Product.objects.select_for_update().get(pk=product_id)
        if not active:
            balance = StockBalance.objects.select_for_update().get(product_id=product_id)
            if balance.reserved_quantity:
                raise ValidationError(
                    "Existem reservas ativas. Resolva os rascunhos antes de inativar o produto."
                )
        product.is_active = bool(active)
        product.save(update_fields=["is_active", "updated_at"])
        record_event(
            actor=actor,
            action="product.activated" if active else "product.deactivated",
            entity_type="Product",
            entity_id=str(product.pk),
            after={"is_active": product.is_active},
        )
        return "Product", product.pk

    execute_once(
        key=request_id,
        actor=actor,
        operation_type="catalog.set_product_active",
        payload=payload,
        action=action,
    )
    return Product.objects.get(pk=product_id)


def delete_product(*, actor, request_id, product_id):
    def action():
        product = Product.objects.select_for_update().get(pk=product_id)
        if (
            product.stock_movements.exists()
            or product.sale_items.exists()
            or product.stock_reservations.exists()
            or product.purchaseitem_set.exists()
        ):
            raise ValidationError(
                "Produto com histórico ou reservas não pode ser excluído; inative-o."
            )
        balance = StockBalance.objects.select_for_update().get(product_id=product_id)
        if balance.reserved_quantity:
            raise ValidationError("Produto com reservas ativas não pode ser excluído; inative-o.")
        balance.delete()
        pk, name = product.pk, product.name
        product.delete()
        record_event(
            actor=actor,
            action="product.deleted",
            entity_type="Product",
            entity_id=str(pk),
            before={"name": name},
        )
        return "Product", pk

    execute_once(
        key=request_id,
        actor=actor,
        operation_type="catalog.delete_product",
        payload={"product_id": product_id},
        action=action,
    )
