import json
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


def _display(kind, value):
    if value is None or value == "":
        return ""
    if kind == "int":
        return str(int(value))
    if kind == "money":
        return _money(value, 2)
    if kind == "cost":
        return _money(value, 6)
    if kind == "date":
        if isinstance(value, datetime):
            return timezone.localtime(value).strftime("%d/%m/%Y %H:%M")
        if isinstance(value, date):
            return value.strftime("%d/%m/%Y")
    return str(value)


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
                "charts": json.dumps(charts),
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
        display_rows = [[_display(kind, row.get(key)) for key, _, kind in columns] for row in rows]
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
