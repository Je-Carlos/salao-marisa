from uuid import uuid5

from django.db import connection, transaction

from apps.audit.services import record_event
from apps.core.services import execute_once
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
