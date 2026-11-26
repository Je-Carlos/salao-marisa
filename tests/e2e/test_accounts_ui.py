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
    page.get_by_label("Usuário", exact=True).fill("browser-owner")
    page.get_by_label("Senha", exact=True).fill("a-browser-test-password-938!")
    page.get_by_role("button", name="Entrar", exact=True).click()
    expect(page.get_by_role("heading", name="Tudo começa com organização.")).to_be_visible()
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
