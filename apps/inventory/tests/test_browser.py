import re
import uuid
from decimal import Decimal

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.models import InventorySession, Purchase, StockBalance, StockMovement

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]
VIEWPORTS = [(375, 812), (390, 844), (430, 932), (768, 1024), (1366, 768), (1920, 1080)]


@pytest.mark.parametrize("width,height", VIEWPORTS)
@pytest.mark.parametrize("theme", ["light", "dark", "auto"])
def test_grouped_purchase_position_history_out_and_correction(
    page, live_server, django_user_model, width, height, theme
):
    page.set_viewport_size({"width": width, "height": height})
    actor = django_user_model.objects.create_user(
        username="browser-inventory",
        password="Browser-Inventory-2026!",
        preferences={"theme": theme},
    )
    category = Category.objects.create(name="Estoque browser")
    products = [
        create_product(
            actor=actor,
            request_id=uuid.uuid4(),
            data={
                "name": name,
                "category": category,
                "sale_price": Decimal("40"),
                "minimum_stock": 0,
                "target_stock": 0,
            },
        )
        for name in ("Shampoo Estoque Browser", "Máscara Estoque Browser")
    ]
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-inventory")
    page.get_by_label("Senha", exact=True).fill("Browser-Inventory-2026!")
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}/")
    page.goto(f"{live_server.url}{reverse('inventory:purchase_create')}")
    for index, product in enumerate(products):
        if index:
            page.get_by_role("button", name="Adicionar item", exact=True).click()
        page.locator(f"#id_items-{index}-product").select_option(str(product.pk))
        page.locator(f"#id_items-{index}-quantity").fill("10")
        page.locator(f"#id_items-{index}-unit_cost").fill(str(20 + index * 10))
    page.get_by_role("button", name="Adicionar item", exact=True).click()
    expect(page.locator("#id_items-2-product")).to_be_visible()
    page.locator("fieldset:has(#id_items-2-product)").get_by_role(
        "button", name="Remover", exact=True
    ).click()
    expect(page.locator("#id_items-2-product")).to_be_hidden()
    page.get_by_role("button", name="Revisar compra", exact=True).click()
    expect(page.get_by_role("status")).to_contain_text("500,00")
    assert not Purchase.objects.exists()
    page.get_by_role("button", name="Confirmar compra", exact=True).click()
    expect(page).to_have_url(re.compile(r"/estoque/compras/\d+/$"))
    purchase = Purchase.objects.get()
    expect(page.get_by_role("heading", name=f"Compra {purchase.pk}", exact=True)).to_be_visible()
    assert purchase.items.count() == 2
    assert purchase.total_cost == Decimal("500")
    for product in products:
        expect(page.get_by_role("cell").filter(has_text=product.name)).to_be_visible()

    page.goto(f"{live_server.url}{reverse('inventory:position')}")
    expect(page.locator("html")).to_have_attribute("data-theme-preference", theme)
    for product in products:
        row = page.get_by_role("row").filter(has_text=product.name)
        expect(row.get_by_role("cell").nth(1)).to_have_text("10")
        expect(row.get_by_role("cell").nth(2)).to_have_text("0")
        expect(row.get_by_role("cell").nth(3)).to_have_text("10")
    product = products[0]
    page.get_by_role("link", name=f"{product.sku} {product.name}", exact=True).click()
    expect(page.get_by_role("heading", name=product.name, exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name="Últimas movimentações", exact=True)).to_be_visible()

    page.goto(f"{live_server.url}{reverse('inventory:stock_out')}")
    page.get_by_label("Produto", exact=True).select_option(str(product.pk))
    page.get_by_label("Quantidade", exact=True).fill("2")
    page.get_by_label("Tipo de saída").select_option("INTERNAL_USE")
    page.get_by_label("Justificativa").fill("Uso no salão")
    page.get_by_role("button", name="Confirmar movimentação", exact=True).click()
    expect(page).to_have_url(re.compile(r"/estoque/movimentacoes/\d+/$"))
    outgoing = StockMovement.objects.get(product=product, movement_type="INTERNAL_USE")
    expect(page.get_by_role("heading", name=f"Movimento {outgoing.pk}", exact=True)).to_be_visible()
    assert StockBalance.objects.get(product=product).physical_quantity == 8
    page.get_by_role("link", name="Corrigir movimento", exact=True).click()
    page.get_by_label("Justificativa").fill("Consumo lançado por engano")
    page.get_by_role("button", name="Revisar correção", exact=True).click()
    expect(page.get_by_role("status")).to_contain_text("EXACT")
    assert not outgoing.corrections.exists()
    page.get_by_role("button", name="Confirmar correção", exact=True).click()
    expect(page).to_have_url(re.compile(r"/estoque/movimentacoes/\d+/$"))
    correction = StockMovement.objects.get(reversal_of=outgoing)
    expect(
        page.get_by_role("heading", name=f"Movimento {correction.pk}", exact=True)
    ).to_be_visible()
    expect(page.get_by_role("link", name=f"movimento {outgoing.pk}", exact=True)).to_be_visible()
    balance = StockBalance.objects.get(product=product)
    assert (balance.physical_quantity, balance.stock_value) == (10, Decimal("200"))
    page.goto(f"{live_server.url}{reverse('inventory:movement_list')}?product={product.pk}")
    expect(page.get_by_role("table").get_by_role("row")).to_have_count(4)
    expect(page.get_by_role("table")).not_to_contain_text(products[1].name)
    page.get_by_role("link", name=str(outgoing.pk), exact=True).click()
    expect(page.get_by_role("link", name=f"Correção {correction.pk}", exact=True)).to_be_visible()
    assert page.locator("body").evaluate("(element) => element.scrollWidth <= window.innerWidth")


def test_inventory_count_and_confirm_in_browser(page, live_server, django_user_model):
    from apps.inventory.services import register_purchase

    actor = django_user_model.objects.create_user(
        username="browser-inventory-session",
        password="Browser-Inventory-Session-2026!",
    )
    category = Category.objects.create(name="Inventário browser")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto Inventário Browser",
            "category": category,
            "sale_price": Decimal("40"),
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
    page.get_by_label("Usuário").fill("browser-inventory-session")
    page.get_by_label("Senha", exact=True).fill("Browser-Inventory-Session-2026!")
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}/")
    page.goto(f"{live_server.url}{reverse('inventory:inventory_start')}")
    page.get_by_label("Escopo").select_option("FULL")
    page.get_by_role("button", name="Iniciar", exact=True).click()
    expect(page).to_have_url(re.compile(r"/estoque/inventarios/\d+/$"))
    page.get_by_label(f"Contagem de {product.name}").fill("8")
    page.get_by_role("button", name="Salvar", exact=True).click()
    expect(page.locator(".alert-success")).to_contain_text("Contagem registrada")
    page.get_by_role("link", name="Revisar e confirmar", exact=True).click()
    page.get_by_label("Justificativa").fill("Contagem mensal no browser")
    page.get_by_role("button", name="Confirmar inventário", exact=True).click()
    expect(page.locator(".alert-success")).to_contain_text("Inventário confirmado")
    session = InventorySession.objects.get()
    assert session.status == InventorySession.Status.COMPLETED
    assert StockBalance.objects.get(product=product).physical_quantity == 8
    assert StockMovement.objects.filter(movement_type="INVENTORY_ADJUSTMENT").count() == 1


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_position_filter_reacts_to_select_and_pushes_url(page, live_server, django_user_model):
    django_user_model.objects.create_user(
        username="browser-position-filter", password="Browser-Position-Filter-2026!"
    )
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-position-filter")
    page.get_by_label("Senha", exact=True).fill("Browser-Position-Filter-2026!")
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/estoque/")
    page.get_by_label("Situação").select_option("low")
    page.wait_for_url(re.compile(r"/estoque/\?.*status=low"))
    expect(page.locator("#stock-results")).to_contain_text("Nenhum produto encontrado.")
