import uuid
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.models import StockBalance, StockMovement
from apps.inventory.services import register_purchase
from apps.sales import services
from apps.sales.models import Sale

pytestmark = pytest.mark.django_db


@pytest.fixture
def sales_client(client):
    actor = get_user_model().objects.create_user(username="sales-ui")
    client.force_login(actor)
    category = Category.objects.create(name="Vendas UI")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto venda",
            "category": category,
            "sale_price": Decimal("30"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={"items": [{"product_id": product.pk, "quantity": 10, "unit_cost": Decimal("20")}]},
    )
    return client, actor, product


def form_data(product, quantity=4, unit_price="30", request_id=None, **extra):
    data = {
        "request_id": str(request_id or uuid.uuid4()),
        "sale_date": timezone.localdate().isoformat(),
        "general_discount_type": "NONE",
        "general_discount_input": "",
        "items-TOTAL_FORMS": "1",
        "items-INITIAL_FORMS": "0",
        "items-0-product": product.pk,
        "items-0-quantity": str(quantity),
        "items-0-unit_price": unit_price,
        "items-0-discount_type": "NONE",
        "items-0-discount_input": "",
    }
    data.update(extra)
    return data


def test_sale_item_form_has_unique_discount_labels():
    from apps.sales.forms import SaleItemForm

    labels = [label for _, label in SaleItemForm.base_fields["discount_type"].choices]
    assert len(labels) == len(set(labels))


def test_sales_pages_require_authentication(client):
    for name in ("create", "drafts", "history"):
        assert client.get(reverse(f"sales:{name}")).status_code == 302


def test_new_sale_starts_with_one_item_and_product_prices(sales_client):
    client, actor, product = sales_client
    response = client.get(reverse("sales:create"))
    assert response.status_code == 200
    assert response.context["formset"].total_form_count() == 1
    assert response.context["product_prices"][str(product.pk)] == {
        "price": "30.00",
        "cost": "20.000000",
    }
    assert b'id="add-sale-item"' in response.content
    assert b"id_items-1-product" not in response.content


def test_create_edit_and_discard_draft(sales_client):
    client, actor, product = sales_client
    response = client.post(reverse("sales:create"), form_data(product, 4))
    assert response.status_code == 302
    sale = Sale.objects.get()
    assert response.url == reverse("sales:edit", args=[sale.pk])
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 4
    assert "4 un." in client.get(reverse("sales:drafts")).content.decode()

    edit_url = reverse("sales:edit", args=[sale.pk])
    data = form_data(product, 2, request_id=uuid.uuid4(), expected_version=str(sale.version))
    response = client.post(edit_url, data)
    assert response.status_code == 302
    sale.refresh_from_db()
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 2
    stale = form_data(product, 3, request_id=uuid.uuid4(), expected_version="1")
    response = client.post(edit_url, stale)
    assert response.status_code == 200
    assert "outra sessão" in response.content.decode()

    assert client.get(reverse("sales:discard", args=[sale.pk])).status_code == 200
    response = client.post(
        reverse("sales:discard", args=[sale.pk]), {"expected_version": sale.version}
    )
    assert response.status_code == 302
    sale.refresh_from_db()
    assert sale.status == Sale.Status.DISCARDED
    assert sale.items.count() == 1
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 0


def test_discard_requires_expected_version(sales_client):
    client, actor, product = sales_client
    client.post(reverse("sales:create"), form_data(product, 2))
    sale = Sale.objects.get()
    response = client.post(reverse("sales:discard", args=[sale.pk]), {})
    assert response.status_code == 302
    assert response.url == reverse("sales:edit", args=[sale.pk])
    sale.refresh_from_db()
    assert sale.status == Sale.Status.DRAFT
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 2


def test_finalize_flow_posts_payment_and_moves_stock(sales_client):
    client, actor, product = sales_client
    client.post(reverse("sales:create"), form_data(product, 2))
    sale = Sale.objects.get()
    url = reverse("sales:finalize", args=[sale.pk])
    page = client.get(url)
    assert page.status_code == 200
    assert "Finalizar venda" in page.content.decode()
    token = page.context["preview"]["review_token"]
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "review_token": token,
            "payments-TOTAL_FORMS": "1",
            "payments-INITIAL_FORMS": "0",
            "payments-0-payment_method": "CASH",
            "payments-0-amount": "60.00",
        },
    )
    assert response.status_code == 302
    sale.refresh_from_db()
    assert sale.status == Sale.Status.COMPLETED
    assert response.url == reverse("sales:detail", args=[sale.pk])
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 8
    assert StockMovement.objects.get(movement_type="SALE").value_delta == Decimal("-40")
    detail = client.get(response.url)
    assert "Produto venda" in detail.content.decode()
    assert "Dinheiro" in detail.content.decode()


def test_finalize_rejects_wrong_payment_sum(sales_client):
    client, actor, product = sales_client
    client.post(reverse("sales:create"), form_data(product, 2))
    sale = Sale.objects.get()
    url = reverse("sales:finalize", args=[sale.pk])
    token = client.get(url).context["preview"]["review_token"]
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "review_token": token,
            "payments-TOTAL_FORMS": "1",
            "payments-INITIAL_FORMS": "0",
            "payments-0-payment_method": "CASH",
            "payments-0-amount": "10.00",
        },
    )
    assert response.status_code == 200
    assert "soma dos pagamentos" in response.content.decode()
    sale.refresh_from_db()
    assert sale.status == Sale.Status.DRAFT
    assert StockBalance.objects.get(pk=product.pk).reserved_quantity == 2


def test_finalize_accepts_combined_payments(sales_client):
    client, actor, product = sales_client
    client.post(reverse("sales:create"), form_data(product, 2))
    sale = Sale.objects.get()
    url = reverse("sales:finalize", args=[sale.pk])
    token = client.get(url).context["preview"]["review_token"]
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "review_token": token,
            "payments-TOTAL_FORMS": "2",
            "payments-INITIAL_FORMS": "0",
            "payments-0-payment_method": "CASH",
            "payments-0-amount": "20.00",
            "payments-1-payment_method": "PIX",
            "payments-1-amount": "40.00",
        },
    )
    assert response.status_code == 302
    sale.refresh_from_db()
    assert sale.status == Sale.Status.COMPLETED
    assert list(sale.payments.values_list("payment_method", "amount")) == [
        ("CASH", Decimal("20.00")),
        ("PIX", Decimal("40.00")),
    ]
    assert sale.payment_events.count() == 2


def test_below_cost_requires_fresh_review(sales_client):
    client, actor, product = sales_client
    client.post(reverse("sales:create"), form_data(product, 1, unit_price="10"))
    sale = Sale.objects.get()
    url = reverse("sales:finalize", args=[sale.pk])
    page = client.get(url)
    assert "abaixo do custo" in page.content.decode()
    stale = page.context["preview"]["review_token"]
    services.update_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        data={
            "sale_date": sale.sale_date,
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 1,
                    "unit_price": Decimal("11"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    sale.refresh_from_db()
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "review_token": stale,
            "payments-TOTAL_FORMS": "1",
            "payments-INITIAL_FORMS": "0",
            "payments-0-payment_method": "CASH",
            "payments-0-amount": "11.00",
        },
    )
    assert response.status_code == 200
    assert "mudaram" in response.content.decode()
    assert Sale.objects.get().status == Sale.Status.DRAFT
    fresh = client.get(url)
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "review_token": fresh.context["preview"]["review_token"],
            "payments-TOTAL_FORMS": "1",
            "payments-INITIAL_FORMS": "0",
            "payments-0-payment_method": "PIX",
            "payments-0-amount": "11.00",
        },
    )
    assert response.status_code == 302
    sale.refresh_from_db()
    assert sale.below_cost_confirmed_by_id == actor.pk


def completed_sale(actor, product, quantity=2, unit_price=Decimal("30")):
    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    preview = services.completion_preview(sale=sale, actor=actor)
    return services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        payments=[{"payment_method": "CASH", "amount": sale.net_total}],
        review_token=preview["review_token"],
    )


def test_cancel_page_and_post(sales_client):
    client, actor, product = sales_client
    sale = completed_sale(actor, product, quantity=2)
    item = sale.items.get()
    url = reverse("sales:cancel", args=[sale.pk])
    page = client.get(url)
    assert page.status_code == 200
    assert "Cancelar venda" in page.content.decode()
    assert "refund-empty-line" in page.content.decode()
    assert "data-add-formset-line" in page.content.decode()
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "items-TOTAL_FORMS": "1",
            "items-INITIAL_FORMS": "1",
            "items-0-sale_item_id": str(item.pk),
            "items-0-returned_quantity": "2",
            "items-0-lost_quantity": "0",
            "reason": "Cliente desistiu",
            "refund_justification": "",
            "refunds-TOTAL_FORMS": "1",
            "refunds-INITIAL_FORMS": "0",
            "refunds-0-payment_method": "CASH",
            "refunds-0-amount": "60.00",
        },
    )
    assert response.status_code == 302
    sale.refresh_from_db()
    assert sale.status == Sale.Status.CANCELLED
    assert StockBalance.objects.get(pk=product.pk).physical_quantity == 10
    detail = client.get(reverse("sales:detail", args=[sale.pk]))
    assert "Decomposi" in detail.content.decode()
    assert "Recebimentos e reembolsos" in detail.content.decode()
    assert "R$ 60,00" in detail.content.decode()
    history = client.get(
        reverse("sales:history"),
        {"status": "CANCELLED", "from": timezone.localdate().isoformat()},
    )
    assert list(history.context["object_list"]) == [sale]


def test_cancel_rejects_blank_reason_in_ui(sales_client):
    client, actor, product = sales_client
    sale = completed_sale(actor, product, quantity=1)
    item = sale.items.get()
    response = client.post(
        reverse("sales:cancel", args=[sale.pk]),
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "items-TOTAL_FORMS": "1",
            "items-INITIAL_FORMS": "1",
            "items-0-sale_item_id": str(item.pk),
            "items-0-returned_quantity": "1",
            "items-0-lost_quantity": "0",
            "reason": "",
            "refund_justification": "Sem reembolso",
            "refunds-TOTAL_FORMS": "1",
            "refunds-INITIAL_FORMS": "0",
            "refunds-0-payment_method": "",
            "refunds-0-amount": "",
        },
    )
    assert response.status_code == 200
    assert "motivo do cancelamento" in response.content.decode()
    sale.refresh_from_db()
    assert sale.status == Sale.Status.COMPLETED


def test_replacement_page_and_post(sales_client):
    client, actor, product = sales_client
    sale = completed_sale(actor, product, quantity=2)
    item = sale.items.get()
    url = reverse("sales:replacement", args=[sale.pk])
    page = client.get(url)
    assert page.status_code == 200
    assert "Registrar troca" in page.content.decode()
    assert "new-item-empty-line" in page.content.decode()
    assert "complement-empty-line" in page.content.decode()
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "sale_date": timezone.localdate().isoformat(),
            "items-TOTAL_FORMS": "1",
            "items-INITIAL_FORMS": "1",
            "items-0-sale_item_id": str(item.pk),
            "items-0-returned_quantity": "1",
            "items-0-lost_quantity": "0",
            "new_items-TOTAL_FORMS": "1",
            "new_items-INITIAL_FORMS": "0",
            "new_items-0-product": str(product.pk),
            "new_items-0-quantity": "1",
            "new_items-0-unit_price": "40.00",
            "complement-TOTAL_FORMS": "1",
            "complement-INITIAL_FORMS": "0",
            "complement-0-payment_method": "CASH",
            "complement-0-amount": "10.00",
            "reason": "Acrescentou uma unidade",
            "refund_justification": "",
        },
    )
    assert response.status_code == 302
    sale.refresh_from_db()
    assert sale.status == Sale.Status.CANCELLED
    replacement = Sale.objects.get(replacement_of=sale)
    assert replacement.status == Sale.Status.COMPLETED
    assert replacement.net_total == Decimal("70.00")
    assert response.url == reverse("sales:detail", args=[replacement.pk])
    original_page = client.get(reverse("sales:detail", args=[sale.pk]))
    assert "Substituta vinculada" in original_page.content.decode()
    replacement_page = client.get(reverse("sales:detail", args=[replacement.pk]))
    assert "substitui a" in replacement_page.content.decode()


def test_history_filters_and_status(sales_client):
    client, actor, product = sales_client
    first = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "customer_name": "Ana",
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 1,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    preview = services.completion_preview(sale=first, actor=actor)
    services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=first.pk,
        expected_version=first.version,
        payments=[{"payment_method": "PIX", "amount": first.net_total}],
        review_token=preview["review_token"],
    )
    discarded = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "customer_name": "Bia",
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 1,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    services.discard_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=discarded.pk,
        expected_version=discarded.version,
    )
    url = reverse("sales:history")
    assert list(client.get(url).context["object_list"]) == [first]
    assert list(client.get(url, {"status": "DISCARDED"}).context["object_list"]) == [discarded]
    assert len(client.get(url, {"status": "all"}).context["object_list"]) == 2
    assert list(client.get(url, {"q": "Ana"}).context["object_list"]) == [first]
    assert list(client.get(url, {"q": str(first.sale_number)}).context["object_list"]) == [first]
    assert list(client.get(url, {"status": "bogus"}).context["object_list"]) == [first]
    assert not client.get(url, {"from": "invalid"}).context["object_list"]


def test_deleted_sale_item_is_ignored(sales_client):
    client, actor, product = sales_client
    data = form_data(product, 2)
    data.update(
        {
            "items-TOTAL_FORMS": "2",
            "items-1-product": product.pk,
            "items-1-quantity": "1",
            "items-1-unit_price": "30.00",
            "items-1-discount_type": "NONE",
            "items-1-discount_input": "",
            "items-1-DELETE": "on",
        }
    )
    response = client.post(reverse("sales:create"), data)
    assert response.status_code == 302
    sale = Sale.objects.get()
    assert sale.items.count() == 1
    assert sale.items.get().quantity == 2


def test_finalize_records_cash_received_and_change(sales_client):
    client, actor, product = sales_client
    client.post(reverse("sales:create"), form_data(product, 2))
    sale = Sale.objects.get()
    url = reverse("sales:finalize", args=[sale.pk])
    token = client.get(url).context["preview"]["review_token"]
    response = client.post(
        url,
        {
            "request_id": str(uuid.uuid4()),
            "expected_version": str(sale.version),
            "review_token": token,
            "payments-TOTAL_FORMS": "1",
            "payments-INITIAL_FORMS": "0",
            "payments-0-payment_method": "CASH",
            "payments-0-amount": "60.00",
            "payments-0-received_amount": "100.00",
        },
    )
    assert response.status_code == 302
    payment = sale.payments.get()
    assert payment.received_amount == Decimal("100.00")
    assert payment.change_amount == Decimal("40.00")
    detail = client.get(response.url).content.decode()
    assert "recebidos R$ 100,00" in detail
    assert "troco R$ 40,00" in detail


def test_finalize_rejects_change_for_non_cash_and_short_received(sales_client):
    client, actor, product = sales_client
    client.post(reverse("sales:create"), form_data(product, 2))
    sale = Sale.objects.get()
    url = reverse("sales:finalize", args=[sale.pk])
    token = client.get(url).context["preview"]["review_token"]
    base = {
        "request_id": str(uuid.uuid4()),
        "expected_version": str(sale.version),
        "review_token": token,
        "payments-TOTAL_FORMS": "1",
        "payments-INITIAL_FORMS": "0",
        "payments-0-amount": "60.00",
        "payments-0-received_amount": "100.00",
    }
    for method, message in (
        ("PIX", "só se aplicam a pagamento em dinheiro"),
        ("CASH", "não pode ser menor"),
    ):
        data = {**base, "payments-0-payment_method": method}
        if method == "CASH":
            data["payments-0-received_amount"] = "50.00"
        response = client.post(url, data)
        assert response.status_code == 200
        assert message in response.content.decode()
    sale.refresh_from_db()
    assert sale.status == Sale.Status.DRAFT
