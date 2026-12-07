"""Run with pytest --browser chromium --browser firefox --browser webkit -m e2e."""

import pytest
from django.contrib.auth import get_user_model
from playwright.sync_api import expect

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]
VIEWPORTS = [(375, 812), (390, 844), (430, 932), (768, 1024), (1366, 768), (1920, 1080)]


@pytest.mark.parametrize("width,height", VIEWPORTS)
def test_login_preferences_offline_assets_and_responsive_layout(page, live_server, width, height):
    get_user_model().objects.create_user(
        username="browser-owner", password="a-browser-test-password-938!"
    )
    page.set_viewport_size({"width": width, "height": height})
    external = []
    page.on(
        "request",
        lambda req: external.append(req.url) if not req.url.startswith(live_server.url) else None,
    )
    page.goto(f"{live_server.url}/login/")
    logo = page.locator(".auth-brand-logo img")
    expect(logo).to_be_visible()
    box = logo.bounding_box()
    assert box and abs(box["width"] - box["height"]) <= 1
    page.get_by_label("Usuário", exact=True).fill("browser-owner")
    page.get_by_label("Senha", exact=True).fill("a-browser-test-password-938!")
    page.get_by_role("button", name="Entrar", exact=True).click()
    expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
    active = page.locator('[aria-current="page"]')
    assert active.count() == 1
    assert active.get_attribute("aria-label") == "Início"
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    if width < 992:
        page.get_by_role("button", name="Abrir menu").click()
    page.get_by_role("link", name="Aparência", exact=True).click()
    for theme in ("dark", "light", "auto"):
        page.get_by_label("Tema", exact=True).select_option(theme)
        page.get_by_role("button", name="Salvar preferências").click()
        expect(page.get_by_role("status")).to_contain_text("Preferências salvas.")
        assert page.locator("html").get_attribute("data-theme-preference") == theme
        if theme != "auto":
            assert page.locator("html").get_attribute("data-bs-theme") == theme
    page.emulate_media(color_scheme="dark")
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")
    page.emulate_media(color_scheme="light")
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "light")
    page.reload()
    assert page.locator("html").get_attribute("data-theme-preference") == "auto"
    assert not external


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_320_reflow_skip_link_and_single_navigation(page, live_server, django_user_model):
    django_user_model.objects.create_user(
        username="browser-narrow", password="a-browser-narrow-password-938!"
    )
    page.set_viewport_size({"width": 320, "height": 700})
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário", exact=True).fill("browser-narrow")
    page.get_by_label("Senha", exact=True).fill("a-browser-narrow-password-938!")
    page.get_by_role("button", name="Entrar", exact=True).click()
    expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
    page.goto(f"{live_server.url}/")
    page.keyboard.press("Tab")
    skip = page.locator(".skip-link")
    expect(skip).to_be_focused()
    assert skip.bounding_box()["y"] >= 0
    for url in ("/", "/produtos/", "/vendas/nova/", "/relatorios/"):
        page.goto(f"{live_server.url}{url}")
        page.wait_for_load_state("networkidle")
        assert page.locator("body").evaluate(
            "(element) => element.scrollWidth <= window.innerWidth"
        )
        assert page.locator('[aria-current="page"]').count() == 1
    page.goto(f"{live_server.url}/vendas/nova/")
    expect(page.get_by_role("button", name="Salvar rascunho", exact=True)).to_be_visible()
    page.goto(f"{live_server.url}/estoque/")
    region = page.locator(".table-responsive").first
    expect(region).to_have_attribute("tabindex", "0")
    expect(region).to_have_attribute("role", "region")


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_sidebar_scrolls_with_page_and_collapses_on_any_viewport(
    page, live_server, django_user_model
):
    django_user_model.objects.create_user(
        username="browser-sidebar", password="a-browser-sidebar-password-938!"
    )
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(f"{live_server.url}/login/")
    page.get_by_label("Usuário", exact=True).fill("browser-sidebar")
    page.get_by_label("Senha", exact=True).fill("a-browser-sidebar-password-938!")
    page.get_by_role("button", name="Entrar", exact=True).click()
    expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()

    before = page.locator("#navigation").bounding_box()["y"]
    page.evaluate("window.scrollTo(0, 420)")
    page.wait_for_function("window.scrollY > 300")
    after = page.locator("#navigation").bounding_box()["y"]
    assert after < before
    page.evaluate("window.scrollTo(0, 0)")

    page.get_by_role("button", name="Recolher menu").click()
    expect(page.locator("html")).to_have_attribute("data-sidebar-collapsed", "true")
    expect(page.get_by_role("button", name="Expandir menu")).to_be_visible()
    page.wait_for_function(
        "document.getElementById('navigation').getBoundingClientRect().width < 100"
    )
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-sidebar-collapsed", "true")
    page.get_by_role("button", name="Expandir menu").click()
    expect(page.locator("html")).to_have_attribute("data-sidebar-collapsed", "false")

    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{live_server.url}/")
    page.get_by_role("button", name="Abrir menu").click()
    expect(page.get_by_role("button", name="Recolher menu")).to_be_visible()
    page.get_by_role("button", name="Recolher menu").click()
    expect(page.locator("html")).to_have_attribute("data-sidebar-collapsed", "true")
    page.wait_for_function(
        "document.getElementById('navigation').getBoundingClientRect().width < 100"
    )
    page.get_by_role("button", name="Expandir menu").click()
    expect(page.locator("html")).to_have_attribute("data-sidebar-collapsed", "false")
    page.wait_for_function(
        "document.getElementById('navigation').getBoundingClientRect().width > 200"
    )
