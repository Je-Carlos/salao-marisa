import re
import uuid
from decimal import Decimal

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.services import register_purchase
from apps.sales import services
from apps.sales.models import Sale

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]
VIEWPORTS = [(375, 812), (390, 844), (430, 932), (768, 1024), (1366, 768), (1920, 1080)]


@pytest.mark.parametrize("width,height", VIEWPORTS)
@pytest.mark.parametrize("theme", ["light", "dark", "auto"])
def test_draft_reservation_finalize_and_history(
    page, live_server, django_user_model, width, height, theme
):
    page.set_viewport_size({"width": width, "height": height})
    actor = django_user_model.objects.create_user(
        username="browser-sales",
        password="Browser-Sales-2026!",
        preferences={"theme": theme},
    )
    category = Category.objects.create(name="Vendas browser")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Shampoo Vendas Browser",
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
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-sales")
    page.get_by_label("Senha", exact=True).fill("Browser-Sales-2026!")
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}/")
    page.goto(f"{live_server.url}{reverse('sales:create')}")
    page.get_by_label("Comprador (opcional)").fill("Cliente Browser")
    page.locator("#id_items-0-product").select_option(str(product.pk))
    page.locator("#id_items-0-quantity").fill("2")
    page.locator("#id_items-0-unit_price").fill("30.00")
    page.get_by_role("button", name="Salvar rascunho", exact=True).click()
    expect(page).to_have_url(re.compile(r"/vendas/\d+/editar/$"))
    sale = Sale.objects.get()
    expect(
        page.get_by_role("heading", name=f"Editar rascunho {sale.sale_number}", exact=True)
    ).to_be_visible()
    assert sale.status == Sale.Status.DRAFT
    assert product.stock_balance.reserved_quantity == 2

    page.locator("#id_items-0-quantity").fill("1")
    with page.expect_navigation():
        page.get_by_role("button", name="Salvar rascunho", exact=True).click()
    expect(page).to_have_url(re.compile(r"/vendas/\d+/editar/$"))
    expect(page.locator(".alert-success")).to_contain_text("Rascunho atualizado")
    product.stock_balance.refresh_from_db()
    assert product.stock_balance.reserved_quantity == 1

    page.get_by_role("link", name="Revisar e finalizar", exact=True).click()
    expect(page).to_have_url(re.compile(r"/vendas/\d+/finalizar/$"))
    expect(
        page.get_by_role("heading", name=f"Revisar venda {sale.sale_number}", exact=True)
    ).to_be_visible()
    assert page.locator("body").evaluate("(element) => element.scrollWidth <= window.innerWidth")
    expect(page.locator("#payment-lines fieldset")).to_have_count(1)
    expect(page.locator("#id_payments-0-payment_method")).to_have_value("")
    expect(page.locator("#id_payments-0-amount")).to_have_value("30.00")
    expect(page.get_by_text("Pagamentos conferem com o total.")).to_be_visible()
    page.locator("#id_payments-0-payment_method").select_option("CASH")
    page.locator("#id_payments-0-amount").fill("30.00")
    page.get_by_role("button", name="Finalizar venda", exact=True).click()
    expect(page).to_have_url(re.compile(r"/vendas/\d+/$"))
    sale.refresh_from_db()
    assert sale.status == Sale.Status.COMPLETED
    product.stock_balance.refresh_from_db()
    assert (product.stock_balance.physical_quantity, product.stock_balance.reserved_quantity) == (
        9,
        0,
    )
    expect(
        page.get_by_role("heading", name=f"Venda {sale.sale_number}", exact=True)
    ).to_be_visible()
    expect(page.get_by_role("cell", name="Shampoo Vendas Browser", exact=True)).to_be_visible()
    expect(page.get_by_text(re.compile(r"Dinheiro: R\$ 30,00"))).to_be_visible()

    page.goto(f"{live_server.url}{reverse('sales:history')}?q=Cliente")
    expect(page.get_by_role("cell", name=str(sale.sale_number), exact=True)).to_be_visible()
    page.goto(f"{live_server.url}{reverse('sales:drafts')}")
    expect(page.get_by_text("Nenhum rascunho ativo.")).to_be_visible()
    assert page.locator("html").get_attribute("data-theme-preference") == theme
    assert page.locator("body").evaluate("(element) => element.scrollWidth <= window.innerWidth")


def test_cancel_completed_sale_in_browser(page, live_server, django_user_model):
    from django.utils import timezone

    actor = django_user_model.objects.create_user(
        username="browser-cancel",
        password="Browser-Cancel-2026!",
    )
    category = Category.objects.create(name="Cancelamento browser")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Máscara Cancelamento",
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
    sale = services.create_draft(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "sale_date": timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 2,
                    "unit_price": Decimal("30"),
                    "discount_type": "NONE",
                    "discount_input": 0,
                }
            ],
        },
    )
    preview = services.completion_preview(sale=sale, actor=actor)
    services.finalize_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        payments=[{"payment_method": "CASH", "amount": sale.net_total}],
        review_token=preview["review_token"],
    )
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-cancel")
    page.get_by_label("Senha", exact=True).fill("Browser-Cancel-2026!")
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}/")
    page.goto(f"{live_server.url}{reverse('sales:detail', args=[sale.pk])}")
    page.get_by_role("link", name="Cancelar venda", exact=True).click()
    expect(page.get_by_role("heading", name=f"Cancelar venda {sale.sale_number}")).to_be_visible()
    page.locator("#cancel-reason").fill("Cliente desistiu no browser")
    page.locator("#refund-justification").fill("Sem reembolso")
    page.get_by_role("button", name="Cancelar venda", exact=True).click()
    expect(page.locator(".alert-success")).to_contain_text("Venda cancelada")
    expect(page.get_by_text("Cancelada em")).to_be_visible()
    sale.refresh_from_db()
    assert sale.status == Sale.Status.CANCELLED
    product.stock_balance.refresh_from_db()
    assert product.stock_balance.physical_quantity == 10


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_sale_summary_cost_hint_and_money_mask(page, live_server, django_user_model):
    actor = django_user_model.objects.create_user(
        username="browser-sale-summary",
        password="Browser-Sale-Summary-2026!",
    )
    category = Category.objects.create(name="Resumo browser")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto Resumo",
            "category": category,
            "sale_price": Decimal("149.90"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": 10,
                    "unit_cost": Decimal("69.90"),
                }
            ]
        },
    )
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-sale-summary")
    page.get_by_label("Senha", exact=True).fill("Browser-Sale-Summary-2026!")
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}{reverse('sales:create')}")
    page.locator("#id_items-0-product").select_option(str(product.pk))
    expect(page.locator("#id_items-0-unit_price")).to_have_value(re.compile(r"^149\.90?$"))
    expect(page.get_by_text("Custo un.: R$ 69,90")).to_be_visible()
    page.locator("#id_items-0-quantity").fill("2")
    expect(page.locator('[data-summary="total"]')).to_have_text("R$ 299,80")
    page.locator("#id_items-0-discount_type").select_option("PERCENT")
    page.locator("#id_items-0-discount_input").fill("10")
    expect(page.locator("#id_items-0-discount_input")).to_be_enabled()
    expect(page.locator("[data-sale-line-total]").first).to_have_text("R$ 269,82")
    expect(page.locator('[data-summary="total"]')).to_have_text("R$ 269,82")
    page.locator("#id_general_discount_type").select_option("FIXED")
    page.locator("#id_general_discount_input").fill("9.82")
    expect(page.locator('[data-summary="total"]')).to_have_text("R$ 260,00")
    page.locator("#id_general_discount_input").fill("9.999")
    page.locator("#id_general_discount_input").blur()
    expect(page.locator("#id_general_discount_input")).to_have_value("10.00")


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_sale_remove_item_line(page, live_server, django_user_model):
    actor = django_user_model.objects.create_user(
        username="browser-sale-remove", password="Browser-Sale-Remove-2026!"
    )
    category = Category.objects.create(name="Remoção browser")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto Removível",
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
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-sale-remove")
    page.get_by_label("Senha", exact=True).fill("Browser-Sale-Remove-2026!")
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}{reverse('sales:create')}")
    page.locator("#id_items-0-product").select_option(str(product.pk))
    page.locator("#id_items-0-quantity").fill("2")
    page.locator("#id_items-0-unit_price").fill("30.00")
    page.get_by_role("button", name="Adicionar item", exact=True).click()
    page.locator("#id_items-1-product").select_option(str(product.pk))
    page.locator("fieldset:has(#id_items-1-product)").get_by_role(
        "button", name="Remover", exact=True
    ).click()
    expect(page.locator("#id_items-1-product")).to_be_hidden()
    page.get_by_role("button", name="Salvar rascunho", exact=True).click()
    expect(page).to_have_url(re.compile(r"/vendas/\d+/editar/$"))
    sale = Sale.objects.get()
    assert sale.items.count() == 1
    assert sale.items.get().quantity == 2
    assert product.stock_balance.reserved_quantity == 2


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_cash_change_is_recorded_and_reported(page, live_server, django_user_model):
    actor = django_user_model.objects.create_user(
        username="browser-cash-change", password="Browser-Cash-Change-2026!"
    )
    category = Category.objects.create(name="Troco browser")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto Troco",
            "category": category,
            "sale_price": Decimal("150"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    register_purchase(
        actor=actor,
        request_id=uuid.uuid4(),
        data={"items": [{"product_id": product.pk, "quantity": 10, "unit_cost": Decimal("69.90")}]},
    )
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-cash-change")
    page.get_by_label("Senha", exact=True).fill("Browser-Cash-Change-2026!")
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}{reverse('sales:create')}")
    page.locator("#id_items-0-product").select_option(str(product.pk))
    page.locator("#id_items-0-quantity").fill("1")
    page.locator("#id_items-0-unit_price").fill("150.00")
    page.get_by_role("button", name="Salvar rascunho", exact=True).click()
    expect(page).to_have_url(re.compile(r"/vendas/\d+/editar/$"))
    page.get_by_role("link", name="Revisar e finalizar", exact=True).click()
    page.locator("#id_payments-0-payment_method").select_option("CASH")
    page.locator("#id_payments-0-received_amount").fill("200.00")
    expect(page.get_by_text("Troco: R$ 50,00", exact=True)).to_be_visible()
    page.get_by_role("button", name="Finalizar venda", exact=True).click()
    expect(page.get_by_role("heading", name=re.compile(r"Venda \d+"))).to_be_visible()
    expect(page.get_by_text(re.compile(r"recebidos R\$ 200,00"))).to_be_visible()
    expect(page.get_by_text(re.compile(r"troco R\$ 50,00"))).to_be_visible()
    page.goto(f"{live_server.url}{reverse('reports:sales', args=['pagamentos'])}")
    expect(page.get_by_role("columnheader", name="Recebido", exact=True)).to_be_visible()
    expect(page.get_by_role("columnheader", name="Troco", exact=True)).to_be_visible()
    row = page.get_by_role("row").filter(has_text="Dinheiro").first
    expect(row).to_contain_text("R$ 200,00")
    expect(row).to_contain_text("R$ 50,00")
