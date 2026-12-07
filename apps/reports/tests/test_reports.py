"""Reports: read-only indicators, historical snapshots and exports."""

import csv
import io
import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from apps.catalog.models import Category
from apps.catalog.services import create_product
from apps.inventory.services import register_purchase
from apps.reports import queries
from apps.sales import services

pytestmark = pytest.mark.django_db


@pytest.fixture
def actor():
    return get_user_model().objects.create_user(username="reports-owner")


@pytest.fixture
def catalog(actor):
    category = Category.objects.create(name="Shampoos")
    active = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Shampoo",
            "category": category,
            "sale_price": Decimal("30"),
            "minimum_stock": 2,
            "target_stock": 5,
        },
    )
    inactive = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Inativo",
            "category": category,
            "sale_price": Decimal("10"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    empty = create_product(
        actor=actor,
        request_id=uuid.uuid4(),
        data={
            "name": "Zerado",
            "category": category,
            "sale_price": Decimal("15"),
            "minimum_stock": 0,
            "target_stock": 0,
        },
    )
    for product, quantity, cost in (
        (active, 10, Decimal("20")),
        (inactive, 5, Decimal("10")),
    ):
        register_purchase(
            actor=actor,
            request_id=uuid.uuid4(),
            data={"items": [{"product_id": product.pk, "quantity": quantity, "unit_cost": cost}]},
        )
    inactive.is_active = False
    inactive.save(update_fields=["is_active"])
    return category, active, inactive, empty


def make_sale(actor, product, quantity, price, sale_date=None, request_id=None):
    sale = services.create_draft(
        actor=actor,
        request_id=request_id or uuid.uuid4(),
        data={
            "sale_date": sale_date or timezone.localdate(),
            "items": [
                {
                    "product_id": product.pk,
                    "quantity": quantity,
                    "unit_price": price,
                    "discount_type": "NONE",
                    "discount_input": Decimal("0"),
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


def cancel_sale(actor, sale):
    return services.cancel_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        reason="Cancelamento de teste",
        items=[
            {
                "sale_item_id": sale.items.get().pk,
                "returned_quantity": sale.items.get().quantity,
                "lost_quantity": 0,
            }
        ],
        refund_justification="Sem reembolso",
    )


def test_stock_indicators_use_current_physical_and_valuation(actor, catalog):
    indicator = queries.stock_indicators()
    assert indicator["active_products"] == 2
    assert indicator["physical_units"] == 15
    assert indicator["reserved_units"] == 0
    assert indicator["stock_cost"] == Decimal("250")
    assert indicator["potential_value"] == Decimal("300")
    assert indicator["potential_profit"] == Decimal("100")
    assert indicator["unavailable"] == 1
    assert indicator["unavailable_physical_zero"] == 1
    assert indicator["unavailable_reserved"] == 0


def test_sales_indicators_exclude_cancelled_and_use_event_date(actor, catalog):
    _, active, _, _ = catalog
    make_sale(actor, active, 3, Decimal("30"))
    old_date = timezone.localdate() - timedelta(days=45)
    cancelled = make_sale(actor, active, 1, Decimal("30"), sale_date=old_date)
    cancel_sale(actor, cancelled)
    today = timezone.localdate()
    indicator = queries.sales_indicators(today.replace(day=1), today)
    assert indicator["gross_revenue"] == Decimal("90")
    assert indicator["net_revenue"] == Decimal("90")
    assert indicator["sales_count"] == 1
    assert indicator["units_sold"] == 3
    assert indicator["cmv"] == Decimal("60")
    assert indicator["gross_profit"] == Decimal("30")
    assert round(indicator["margin"], 2) == Decimal("33.33")
    assert indicator["average_ticket"] == Decimal("90")
    assert indicator["cancelled_count"] == 1
    detail = queries.sales_report("detalhadas", today.replace(day=1), today)
    assert len(detail[2]) == 1
    refunded = queries.sales_report("canceladas", today.replace(day=1), today)
    assert refunded[2][0]["numero"] == cancelled.sale_number
    assert refunded[2][0]["data"] == old_date


def test_historical_snapshot_survives_category_and_price_changes(actor, catalog):
    category, active, _, _ = catalog
    make_sale(actor, active, 2, Decimal("30"))
    category.name = "Nova categoria"
    category.save(update_fields=["name"])
    active.name = "Shampoo novo"
    active.sale_price = Decimal("99")
    active.save(update_fields=["name", "sale_price"])
    today = timezone.localdate()
    _, columns, rows = queries.sales_report("categorias", today, today)
    assert columns[0][0] == "categoria"
    assert rows[0]["categoria"] == "Shampoos"
    assert rows[0]["liquido"] == Decimal("60")
    _, _, product_rows = queries.sales_report("produtos", today, today)
    assert product_rows[0]["produto"] == "Shampoo"
    assert product_rows[0]["liquido"] == Decimal("60")


def test_dashboard_and_report_center_render(client, actor, catalog):
    make_sale(actor, catalog[1], 2, Decimal("30"))
    client.force_login(actor)
    dashboard = client.get(reverse("reports:dashboard"))
    assert dashboard.status_code == 200
    content = dashboard.content.decode()
    for chart in (
        "chart-revenue",
        "chart-profit",
        "chart-methods",
        "chart-products",
        "chart-categories",
        "chart-product-profit",
        "chart-stock-category",
        "chart-flow",
    ):
        assert chart in content
    center = client.get(reverse("reports:center"))
    assert center.status_code == 200
    assert "Vendas canceladas" in center.content.decode()
    assert "Produtos sem movimentação" in center.content.decode()


def test_reports_require_authentication(client):
    for name in ("dashboard", "center"):
        assert client.get(reverse(f"reports:{name}")).status_code == 302
    assert client.get(reverse("reports:stock", args=["posicao"])).status_code == 302


def test_export_csv_and_xlsx_include_all_rows_and_neutralize_formulas(client, actor, catalog):
    category, active, _, _ = catalog
    active.name = "=SUM(A1)"
    active.save(update_fields=["name"])
    make_sale(actor, active, 2, Decimal("30"))
    make_sale(actor, active, 1, Decimal("30"))
    client.force_login(actor)
    url = reverse("reports:stock", args=["posicao"])
    response = client.get(url, {"exportar": "csv"})
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/csv")
    text = response.content.decode("utf-8-sig")
    assert "Produto;SKU;Categoria" in text
    assert "'=SUM(A1)" in text
    parsed = list(csv.reader(io.StringIO(text), delimiter=";"))
    assert len(parsed) == 1 + 3
    xlsx = client.get(url, {"exportar": "xlsx"})
    assert xlsx.status_code == 200
    workbook = load_workbook(io.BytesIO(xlsx.content))
    sheet = workbook.active
    assert sheet.cell(row=1, column=1).value == "Produto"
    assert sheet.max_row == 4
    names = [sheet.cell(row=row, column=1).value for row in range(2, sheet.max_row + 1)]
    assert "'=SUM(A1)" in names


@pytest.mark.parametrize("kind", list(queries.STOCK_REPORTS))
def test_every_stock_report_produces_columns_and_rows(kind, actor, catalog):
    _, active, _, _ = catalog
    make_sale(actor, active, 1, Decimal("30"))
    today = timezone.localdate()
    title, columns, rows = queries.stock_report(kind, today, today, 30)
    assert title
    assert columns
    assert isinstance(rows, list)


@pytest.mark.parametrize("kind", list(queries.SALES_REPORTS))
def test_every_sales_report_produces_columns_and_rows(kind, actor, catalog):
    _, active, _, _ = catalog
    make_sale(actor, active, 1, Decimal("30"))
    today = timezone.localdate()
    title, columns, rows = queries.sales_report(kind, today, today)
    assert title
    assert columns
    assert isinstance(rows, list)


def test_period_presets_and_chart_payload(actor, catalog):
    _, active, _, _ = catalog
    make_sale(actor, active, 1, Decimal("30"))
    for preset, _ in queries.PERIOD_CHOICES:
        start, end, label = queries.resolve_period({"periodo": preset})
        assert start <= end
        assert label
    charts = queries.chart_payload(timezone.localdate(), timezone.localdate())
    assert set(charts) == {
        "revenue",
        "profit",
        "methods",
        "products",
        "categories",
        "product_profit",
        "stock_category",
        "flow",
    }
    assert charts["revenue"]["labels"]
    assert charts["flow"]["labels"]


def test_cancellation_loss_and_refund_appear_in_reports(actor, catalog):
    _, active, _, _ = catalog
    old_date = timezone.localdate() - timedelta(days=45)
    sale = make_sale(actor, active, 2, Decimal("30"), sale_date=old_date)
    services.cancel_sale(
        actor=actor,
        request_id=uuid.uuid4(),
        sale_id=sale.pk,
        expected_version=sale.version,
        reason="Perda de uma unidade",
        items=[
            {
                "sale_item_id": sale.items.get().pk,
                "returned_quantity": 1,
                "lost_quantity": 1,
            }
        ],
        refunds=[{"payment_method": "CASH", "amount": Decimal("30")}],
    )
    today = timezone.localdate()
    _, _, rows = queries.sales_report("canceladas", today, today)
    assert rows[0]["reembolso"] == Decimal("30")
    _, _, losses = queries.stock_report("perdas", today, today)
    assert any(row["tipo"] == "Perda de cancelamento" for row in losses)


def test_empty_report_explains_absence_of_data(client, actor):
    client.force_login(actor)
    response = client.get(
        reverse("reports:sales", args=["detalhadas"]),
        {"periodo": "hoje"},
    )
    assert response.status_code == 200
    assert "Nenhum dado" in response.content.decode()


def test_dashboard_keeps_all_indicators_and_accessible_chart_data(client, actor, catalog):
    make_sale(actor, catalog[1], 2, Decimal("30"))
    client.force_login(actor)
    response = client.get(reverse("reports:dashboard"))
    assert response.status_code == 200
    content = response.content.decode()
    labels = (
        "Produtos ativos",
        "Unidades em estoque",
        "Estoque baixo",
        "Sem estoque disponível",
        "Valor de custo",
        "Valor potencial de venda",
        "Lucro potencial",
        "Faturamento bruto",
        "Faturamento válido",
        "Vendas válidas",
        "Unidades vendidas",
        "CMV",
        "Lucro bruto",
        "Margem bruta",
        "Ticket médio",
        "Descontos concedidos",
        "Vendas canceladas",
    )
    assert all(label in content for label in labels)
    assert isinstance(response.context["charts"], dict)
    assert len(response.context["chart_cards"]) == 8
    assert content.count('class="metric ') + content.count('class="metric"') == 17
    assert content.count('class="chart-data"') == 8
    assert content.count('id="chart-') == 8
    assert '\\"revenue\\"' not in content
    assert "Ver dados de evolução do faturamento" in content


def test_report_rows_carry_column_kind_for_numeric_alignment(client, actor, catalog):
    client.force_login(actor)
    response = client.get(reverse("reports:stock", args=["posicao"]))
    assert response.status_code == 200
    first_row = response.context["rows"][0]
    assert set(first_row[0]) == {"value", "kind"}
    assert first_row[-1]["kind"] == "cost"
    content = response.content.decode()
    assert 'class="num"' in content
    assert "<caption" in content


def test_report_cost_display_respects_user_preference(client, actor, catalog):
    client.force_login(actor)
    url = reverse("reports:stock", args=["posicao"])
    rounded = client.get(url)
    rounded_content = rounded.content.decode()
    assert "R$ 200,00" in rounded_content
    assert "R$ 200,000000" not in rounded_content
    actor.preferences = {"cost_display": "full"}
    actor.save(update_fields=["preferences"])
    full = client.get(url)
    full_content = full.content.decode()
    assert "R$ 200,000000" in full_content


def test_export_csv_rounds_cost_columns_to_cents(client, actor, catalog):
    client.force_login(actor)
    response = client.get(reverse("reports:stock", args=["posicao"]), {"exportar": "csv"})
    text = response.content.decode("utf-8-sig")
    assert "200,000000" not in text
    assert "200,00" in text


def test_payment_report_includes_received_and_change(client, actor, catalog):
    product = catalog[1]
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
                    "discount_input": Decimal("0"),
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
        payments=[
            {
                "payment_method": "CASH",
                "amount": sale.net_total,
                "received_amount": Decimal("100.00"),
            }
        ],
        review_token=preview["review_token"],
    )
    today = timezone.localdate()
    _, columns, rows = queries.sales_report("pagamentos", today, today)
    assert ("recebido", "Recebido", "money") in columns
    assert ("troco", "Troco", "money") in columns
    assert rows[0]["recebido"] == Decimal("100.00")
    assert rows[0]["troco"] == Decimal("40.00")
    client.force_login(actor)
    response = client.get(reverse("reports:sales", args=["pagamentos"]), {"exportar": "csv"})
    text = response.content.decode("utf-8-sig")
    assert "Recebido;Troco" in text
    assert "100,00;40,00" in text
