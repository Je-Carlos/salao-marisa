import uuid
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.services import register_purchase
from apps.sales import services

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_dashboard_and_reports_render_in_browser(page, live_server, theme):
    actor = get_user_model().objects.create_user(
        username=f"browser-reports-{theme}",
        password="Browser-Reports-2026!",
        preferences={"theme": theme},
    )
    category = Category.objects.create(name="Relatórios browser")
    product = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Produto Relatório",
            "category": category,
            "sale_price": Decimal("30"),
            "minimum_stock": 1,
            "target_stock": 5,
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
    page.get_by_label("Usuário").fill(f"browser-reports-{theme}")
    page.get_by_label("Senha", exact=True).fill("Browser-Reports-2026!")
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}/")
    expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
    expect(page.locator(".metric")).to_have_count(17)
    expect(page.locator("details.chart-data")).to_have_count(8)
    assert page.locator('[aria-current="page"]').count() == 1
    for chart in ("chart-revenue", "chart-flow"):
        expect(page.locator(f"#{chart}")).to_be_visible()
        box = page.locator(f"#{chart}").bounding_box()
        assert box and box["height"] >= 200
    expect(page.locator("html")).to_have_attribute("data-theme-preference", theme)
    page.get_by_role("link", name="Relatórios", exact=True).click()
    expect(page.get_by_role("heading", name="Relatórios", exact=True)).to_be_visible()
    page.get_by_role("link", name="Posição atual", exact=True).click()
    expect(page.get_by_role("cell", name="Produto Relatório", exact=True)).to_be_visible()
    expect(page.locator("html")).to_have_attribute("data-theme-preference", theme)
    page.goto(f"{live_server.url}{reverse('reports:sales', args=['detalhadas'])}")
    expect(page.get_by_role("cell", name=str(sale.sale_number), exact=True)).to_be_visible()
    assert page.locator("body").evaluate("(element) => element.scrollWidth <= window.innerWidth")
    assert page.url.endswith(reverse("reports:sales", args=["detalhadas"]))
