from datetime import date, datetime
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.views import View

from . import queries
from .exports import export_response


def _money(value, places=2):
    if value is None:
        return ""
    text = f"{Decimal(value):,.{places}f}"
    return "R$ " + text.replace(",", "X").replace(".", ",").replace("X", ".")


def _cost_precision(request):
    preferences = getattr(request.user, "preferences", {})
    if isinstance(preferences, dict) and preferences.get("cost_display") == "full":
        return 6
    return 2


def _display(kind, value, cost_precision=2):
    if value is None or value == "":
        return ""
    if kind == "int":
        return str(int(value))
    if kind == "money":
        return _money(value, 2)
    if kind == "cost":
        return _money(value, cost_precision)
    if kind == "date":
        if isinstance(value, datetime):
            return timezone.localtime(value).strftime("%d/%m/%Y %H:%M")
        if isinstance(value, date):
            return value.strftime("%d/%m/%Y")
    return str(value)


def _series_rows(series, unit="money"):
    rows = []
    for label, value in zip(series.get("labels", []), series.get("values", []), strict=False):
        display = _money(value, 2) if unit == "money" else str(int(value))
        rows.append({"label": label, "value": display})
    return rows


def _flow_rows(series):
    return [
        {"label": label, "entries": str(int(entries)), "exits": str(int(exits))}
        for label, entries, exits in zip(
            series.get("labels", []),
            series.get("entries", []),
            series.get("exits", []),
            strict=False,
        )
    ]


def _chart_cards(charts):
    return [
        {
            "id": "chart-revenue",
            "title": "Evolução do faturamento",
            "subtitle": "Faturamento válido por dia.",
            "label_header": "Período",
            "value_label": "Faturamento",
            "rows": _series_rows(charts["revenue"]),
            "wide": True,
        },
        {
            "id": "chart-profit",
            "title": "Evolução do lucro bruto",
            "subtitle": "Lucro bruto por dia.",
            "label_header": "Período",
            "value_label": "Lucro",
            "rows": _series_rows(charts["profit"]),
        },
        {
            "id": "chart-methods",
            "title": "Vendas por modalidade",
            "subtitle": "Valores recebidos por forma de pagamento.",
            "label_header": "Modalidade",
            "value_label": "Valor",
            "rows": _series_rows(charts["methods"]),
        },
        {
            "id": "chart-products",
            "title": "Produtos mais vendidos",
            "subtitle": "Unidades vendidas no período.",
            "label_header": "Produto",
            "value_label": "Unidades",
            "rows": _series_rows(charts["products"], unit="units"),
        },
        {
            "id": "chart-categories",
            "title": "Categorias mais vendidas",
            "subtitle": "Unidades por categoria histórica.",
            "label_header": "Categoria",
            "value_label": "Unidades",
            "rows": _series_rows(charts["categories"], unit="units"),
        },
        {
            "id": "chart-product-profit",
            "title": "Produtos mais lucrativos",
            "subtitle": "Lucro bruto por produto.",
            "label_header": "Produto",
            "value_label": "Lucro",
            "rows": _series_rows(charts["product_profit"]),
        },
        {
            "id": "chart-stock-category",
            "title": "Valor de estoque por categoria",
            "subtitle": "Valor de custo atual.",
            "label_header": "Categoria",
            "value_label": "Valor",
            "rows": _series_rows(charts["stock_category"]),
            "empty_message": "Sem estoque para exibir.",
        },
        {
            "id": "chart-flow",
            "title": "Entradas e saídas",
            "subtitle": "Movimentações de estoque por dia.",
            "label_header": "Período",
            "rows": _flow_rows(charts["flow"]),
            "flow": True,
            "wide": True,
        },
    ]


class Dashboard(LoginRequiredMixin, View):
    template_name = "reports/dashboard.html"

    def get(self, request):
        start, end, label = queries.resolve_period(request.GET)
        stock = queries.stock_indicators()
        sales = queries.sales_indicators(start, end)
        charts = queries.chart_payload(start, end)
        return render(
            request,
            self.template_name,
            {
                "stock": stock,
                "sales": sales,
                "charts": charts,
                "chart_cards": _chart_cards(charts),
                "period": request.GET.get("periodo") or "mes",
                "period_choices": queries.PERIOD_CHOICES,
                "period_label": label,
                "start": start,
                "end": end,
            },
        )


class ReportCenter(LoginRequiredMixin, View):
    template_name = "reports/center.html"

    def get(self, request):
        return render(
            request,
            self.template_name,
            {
                "stock_reports": queries.STOCK_REPORTS,
                "sales_reports": queries.SALES_REPORTS,
            },
        )


class BaseReport(LoginRequiredMixin, View):
    template_name = "reports/report.html"

    def resolve(self, kind, start, end, request):
        raise NotImplementedError

    def get(self, request, tipo):
        start, end, label = queries.resolve_period(request.GET)
        days = request.GET.get("dias", "30")
        if days not in {"15", "30", "60", "90", "180"}:
            days = "30"
        report = self.resolve(tipo, start, end, int(days))
        if report is None:
            raise Http404("Relatório inexistente.")
        title, columns, rows = report
        export = request.GET.get("exportar")
        if export in {"csv", "xlsx"}:
            return export_response(export, title, columns, rows)
        display_rows = [
            [
                {
                    "value": _display(kind, row.get(key), _cost_precision(request)),
                    "kind": kind,
                }
                for key, _, kind in columns
            ]
            for row in rows
        ]
        params = request.GET.copy()
        params.pop("exportar", None)
        return render(
            request,
            self.template_name,
            {
                "title": title,
                "columns": columns,
                "rows": display_rows,
                "row_count": len(rows),
                "period": request.GET.get("periodo") or "mes",
                "period_choices": queries.PERIOD_CHOICES,
                "period_label": label,
                "start": start,
                "end": end,
                "days": days,
                "query": params.urlencode(),
                "kind": tipo,
                "section": self.section,
            },
        )


class StockReport(BaseReport):
    section = "estoque"

    def resolve(self, kind, start, end, days):
        return queries.stock_report(kind, start, end, days)


class SalesReport(BaseReport):
    section = "vendas"

    def resolve(self, kind, start, end, days):
        return queries.sales_report(kind, start, end)
