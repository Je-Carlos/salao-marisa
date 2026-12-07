import pytest
from playwright.sync_api import expect


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_catalog_create_and_search_browser(page, live_server, django_user_model):
    django_user_model.objects.create_user(
        username="browser-catalog", password="Browser-Catalog-2026!"
    )
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário").fill("browser-catalog")
    page.get_by_label("Senha", exact=True).fill("Browser-Catalog-2026!")
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/categorias/nova/")
    page.get_by_label("Nome", exact=True).fill("Cuidados capilares")
    page.get_by_role("button", name="Salvar", exact=True).click()
    page.goto(f"{live_server.url}/produtos/novo/")
    page.get_by_label("Nome", exact=True).fill("Shampoo Browser")
    page.get_by_label("Categoria", exact=True).select_option(label="Cuidados capilares")
    page.get_by_label("Preço de venda").fill("29.90")
    page.get_by_label("Estoque mínimo").fill("2")
    page.get_by_label("Estoque desejado").fill("6")
    page.get_by_role("button", name="Salvar", exact=True).click()
    page.get_by_role("heading", name="Shampoo Browser").wait_for()
    expect(page.get_by_text("Preço de venda", exact=True)).to_be_visible()
    expect(page.get_by_text("Preço de custo", exact=True)).to_be_visible()
    expect(page.get_by_text("Lucro un.", exact=True)).to_be_visible()
    page.goto(f"{live_server.url}/produtos/")
    expect(page.get_by_role("columnheader", name="Custo un.")).to_be_visible()
    page.get_by_label("Pesquisar SKU, nome, marca ou categoria").fill("Shampoo Browser")
    page.get_by_role("link", name="PRD-", exact=False).wait_for()
    assert page.locator("body").evaluate("(element) => element.scrollWidth <= window.innerWidth")
