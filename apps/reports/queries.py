"""Read-only reporting queries. No writes, no business mutations."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db.models import F, Sum
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from apps.catalog.models import Product
from apps.inventory.models import (
    InventorySession,
    Purchase,
    PurchaseItem,
    StockBalance,
    StockMovement,
)
from apps.sales.models import PaymentEvent, Sale, SaleCancellationItem, SaleItem, SalePayment

ZERO = Decimal("0.00")
PERIOD_CHOICES = (
    ("hoje", "Hoje"),
    ("ontem", "Ontem"),
    ("semana", "Semana atual"),
    ("mes", "Mês atual"),
    ("mes_anterior", "Mês anterior"),
    ("7d", "Últimos 7 dias"),
    ("30d", "Últimos 30 dias"),
    ("ano", "Ano atual"),
    ("custom", "Personalizado"),
)


def resolve_period(params):
    """Return (start, end, label) inclusive local dates for the requested preset."""
    today = timezone.localdate()
    key = params.get("periodo") or "mes"
    if key == "hoje":
        return today, today, "Hoje"
    if key == "ontem":
        day = today - timedelta(days=1)
        return day, day, "Ontem"
    if key == "semana":
        return today - timedelta(days=today.weekday()), today, "Semana atual"
    if key == "mes_anterior":
        first = today.replace(day=1) - timedelta(days=1)
        return first.replace(day=1), first, "Mês anterior"
    if key == "7d":
        return today - timedelta(days=6), today, "Últimos 7 dias"
    if key == "30d":
        return today - timedelta(days=29), today, "Últimos 30 dias"
    if key == "ano":
        return today.replace(month=1, day=1), today, "Ano atual"
    if key == "custom":
        start = _parse_date(params.get("de")) or today.replace(day=1)
        end = _parse_date(params.get("ate")) or today
        if start > end:
            start, end = end, start
        return start, end, "Personalizado"
    return today.replace(day=1), today, "Mês atual"


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def local_bounds(start, end):
    """Convert inclusive local dates to an exclusive UTC-aware datetime range."""
    zone = timezone.get_current_timezone()
    return (
        timezone.make_aware(datetime.combine(start, time.min), zone),
        timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min), zone),
    )


def _sum(queryset, field, default=ZERO):
    return queryset.aggregate(total=Coalesce(Sum(field), default))["total"]


def valid_sales(start, end):
    return Sale.objects.filter(status=Sale.Status.COMPLETED, sale_date__range=(start, end))


def cancelling_sales(start, end):
    return Sale.objects.filter(status=Sale.Status.CANCELLED, cancelled_at__date__range=(start, end))


def stock_indicators():
    actives = Product.objects.filter(is_active=True)
    balances = StockBalance.objects.select_related("product")
    physical = _sum(balances, "physical_quantity", 0)
    reserved = _sum(balances, "reserved_quantity", 0)
    available_low = actives.filter(
        stock_balance__physical_quantity__gt=F("stock_balance__reserved_quantity"),
        stock_balance__physical_quantity__lte=F("stock_balance__reserved_quantity")
        + F("minimum_stock"),
    ).count()
    unavailable = actives.filter(
        stock_balance__physical_quantity=F("stock_balance__reserved_quantity")
    )
    sellable = actives.filter(is_sellable=True, sale_price__isnull=False)
    return {
        "active_products": actives.count(),
        "physical_units": physical,
        "reserved_units": reserved,
        "available_units": physical - reserved,
        "low_stock": available_low,
        "unavailable": unavailable.count(),
        "unavailable_physical_zero": unavailable.filter(stock_balance__physical_quantity=0).count(),
        "unavailable_reserved": unavailable.filter(stock_balance__physical_quantity__gt=0).count(),
        "stock_cost": _sum(balances, "stock_value"),
        "potential_value": _potential_value(sellable),
        "potential_profit": _potential_profit(sellable),
    }


def _potential_value(sellable):
    total = ZERO
    for balance in StockBalance.objects.filter(product__in=sellable).select_related("product"):
        total += balance.physical_quantity * balance.product.sale_price
    return total


def _potential_profit(sellable):
    balances = StockBalance.objects.filter(product__in=sellable)
    return _potential_value(sellable) - _sum(balances, "stock_value")


def sales_indicators(start, end):
    sales = valid_sales(start, end)
    items = SaleItem.objects.filter(sale__in=sales)
    gross = _sum(items, "gross_total")
    net = _sum(sales, "net_total")
    cost = _sum(items, "cost_total")
    count = sales.count()
    profit = net - cost
    discounts = _sum(items, "discount_total") + _sum(sales, "general_discount_total")
    return {
        "gross_revenue": gross,
        "net_revenue": net,
        "sales_count": count,
        "units_sold": _sum(items, "quantity", 0),
        "cmv": cost,
        "gross_profit": profit,
        "margin": (profit / net * 100) if net else None,
        "average_ticket": (net / count) if count else None,
        "discounts": discounts,
        "cancelled_count": cancelling_sales(start, end).count(),
    }


def revenue_series(start, end):
    rows = (
        valid_sales(start, end)
        .values("sale_date")
        .annotate(value=Coalesce(Sum("net_total"), ZERO))
        .order_by("sale_date")
    )
    return {
        "labels": [row["sale_date"].strftime("%d/%m") for row in rows],
        "values": [float(row["value"]) for row in rows],
    }


def profit_series(start, end):
    rows = (
        valid_sales(start, end)
        .values("sale_date")
        .annotate(net=Coalesce(Sum("net_total"), ZERO), cost=Coalesce(Sum("cost_total"), ZERO))
        .order_by("sale_date")
    )
    return {
        "labels": [row["sale_date"].strftime("%d/%m") for row in rows],
        "values": [float(row["net"] - row["cost"]) for row in rows],
    }


def method_series(start, end):
    rows = (
        SalePayment.objects.filter(sale__in=valid_sales(start, end))
        .values("payment_method")
        .annotate(value=Coalesce(Sum("amount"), ZERO))
        .order_by("-value")
    )
    labels = dict(SalePayment.Method.choices)
    return {
        "labels": [labels.get(row["payment_method"], row["payment_method"]) for row in rows],
        "values": [float(row["value"]) for row in rows],
    }


def top_products_series(start, end, limit=8):
    rows = (
        SaleItem.objects.filter(sale__in=valid_sales(start, end))
        .values("product_name_snapshot")
        .annotate(value=Coalesce(Sum("quantity"), 0))
        .order_by("-value")[:limit]
    )
    return {
        "labels": [row["product_name_snapshot"] for row in rows],
        "values": [row["value"] for row in rows],
    }


def top_categories_series(start, end, limit=8):
    rows = (
        SaleItem.objects.filter(sale__in=valid_sales(start, end))
        .values("category_name_snapshot")
        .annotate(value=Coalesce(Sum("quantity"), 0))
        .order_by("-value")[:limit]
    )
    return {
        "labels": [row["category_name_snapshot"] for row in rows],
        "values": [row["value"] for row in rows],
    }


def top_profit_series(start, end, limit=8):
    rows = (
        SaleItem.objects.filter(sale__in=valid_sales(start, end))
        .values("product_name_snapshot")
        .annotate(net=Coalesce(Sum("net_total"), ZERO), cost=Coalesce(Sum("cost_total"), ZERO))
        .order_by("-net")[:limit]
    )
    ordered = sorted(rows, key=lambda row: row["net"] - row["cost"], reverse=True)
    return {
        "labels": [row["product_name_snapshot"] for row in ordered],
        "values": [float(row["net"] - row["cost"]) for row in ordered],
    }


def stock_value_series():
    rows = (
        StockBalance.objects.values("product__category__name")
        .annotate(value=Coalesce(Sum("stock_value"), ZERO))
        .order_by("-value")
    )
    return {
        "labels": [row["product__category__name"] for row in rows],
        "values": [float(row["value"]) for row in rows],
    }


def flow_series(start, end):
    start_dt, end_dt = local_bounds(start, end)
    rows = (
        StockMovement.objects.filter(created_at__gte=start_dt, created_at__lt=end_dt)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(value=Coalesce(Sum("quantity_delta"), 0))
        .order_by("day")
    )
    labels, entries, exits = [], [], []
    for row in rows:
        labels.append(row["day"].strftime("%d/%m"))
        value = row["value"]
        entries.append(max(value, 0))
        exits.append(abs(min(value, 0)))
    return {"labels": labels, "entries": entries, "exits": exits}


def chart_payload(start, end):
    return {
        "revenue": revenue_series(start, end),
        "profit": profit_series(start, end),
        "methods": method_series(start, end),
        "products": top_products_series(start, end),
        "categories": top_categories_series(start, end),
        "product_profit": top_profit_series(start, end),
        "stock_category": stock_value_series(),
        "flow": flow_series(start, end),
    }


COLUMNS = {
    "text": "text",
    "int": "int",
    "money": "money",
    "cost": "cost",
    "date": "date",
}


def _rows(queryset, fields):
    return [{key: getattr(row, key) for key in fields} for row in queryset]


def stock_report(kind, start, end, days=30):
    start_dt, end_dt = local_bounds(start, end)
    if kind == "posicao":
        rows = [
            {
                "produto": balance.product.name,
                "sku": balance.product.sku,
                "categoria": balance.product.category.name,
                "fisico": balance.physical_quantity,
                "reservado": balance.reserved_quantity,
                "disponivel": balance.available_quantity,
                "valor": balance.stock_value,
            }
            for balance in StockBalance.objects.select_related("product", "product__category")
        ]
        columns = [
            ("produto", "Produto", "text"),
            ("sku", "SKU", "text"),
            ("categoria", "Categoria", "text"),
            ("fisico", "Físico", "int"),
            ("reservado", "Reservado", "int"),
            ("disponivel", "Disponível", "int"),
            ("valor", "Valor de custo", "cost"),
        ]
        return "Posição atual", columns, rows
    if kind == "baixo":
        rows = []
        for balance in StockBalance.objects.select_related("product").filter(
            product__is_active=True
        ):
            available = balance.available_quantity
            if available <= balance.product.minimum_stock:
                rows.append(
                    {
                        "produto": balance.product.name,
                        "sku": balance.product.sku,
                        "fisico": balance.physical_quantity,
                        "reservado": balance.reserved_quantity,
                        "disponivel": available,
                        "minimo": balance.product.minimum_stock,
                        "desejado": balance.product.target_stock,
                    }
                )
        columns = [
            ("produto", "Produto", "text"),
            ("sku", "SKU", "text"),
            ("fisico", "Físico", "int"),
            ("reservado", "Reservado", "int"),
            ("disponivel", "Disponível", "int"),
            ("minimo", "Mínimo", "int"),
            ("desejado", "Desejado", "int"),
        ]
        return "Estoque baixo ou zerado", columns, rows
    if kind == "movimentacoes":
        queryset = StockMovement.objects.select_related("product").filter(
            created_at__gte=start_dt, created_at__lt=end_dt
        )
        rows = [
            {
                "data": timezone.localtime(movement.created_at),
                "produto": movement.product.name,
                "tipo": movement.get_movement_type_display(),
                "quantidade": movement.quantity_delta,
                "valor": movement.value_delta,
                "motivo": movement.reason,
            }
            for movement in queryset
        ]
        columns = [
            ("data", "Data", "date"),
            ("produto", "Produto", "text"),
            ("tipo", "Tipo", "text"),
            ("quantidade", "Quantidade", "int"),
            ("valor", "Valor", "cost"),
            ("motivo", "Motivo", "text"),
        ]
        return "Histórico de movimentações", columns, rows
    if kind == "compras":
        rows = [
            {
                "data": purchase.purchase_date,
                "fornecedor": purchase.supplier_name_snapshot or "Não informado",
                "documento": purchase.document_number,
                "total": purchase.total_cost,
            }
            for purchase in Purchase.objects.filter(purchase_date__range=(start, end))
        ]
        columns = [
            ("data", "Data", "date"),
            ("fornecedor", "Fornecedor", "text"),
            ("documento", "Documento", "text"),
            ("total", "Total", "money"),
        ]
        return "Histórico de compras", columns, rows
    if kind == "custos":
        rows = [
            {
                "data": item.purchase.purchase_date,
                "produto": item.product_name_snapshot,
                "quantidade": item.quantity,
                "custo": item.unit_cost,
                "total": item.total_cost,
            }
            for item in PurchaseItem.objects.select_related("purchase").filter(
                purchase__purchase_date__range=(start, end)
            )
        ]
        columns = [
            ("data", "Data", "date"),
            ("produto", "Produto", "text"),
            ("quantidade", "Quantidade", "int"),
            ("custo", "Custo unitário", "cost"),
            ("total", "Total", "money"),
        ]
        return "Custos de aquisição", columns, rows
    if kind == "consumo":
        return _movement_report("INTERNAL_USE", "Consumo interno", start_dt, end_dt)
    if kind == "perdas":
        title, columns, rows = _movement_report(
            ("LOSS", "DAMAGE", "GIFT"), "Perdas, avarias e brindes", start_dt, end_dt
        )
        for detail in SaleCancellationItem.objects.select_related("sale", "sale_item").filter(
            sale__status=Sale.Status.CANCELLED,
            sale__cancelled_at__date__range=(start, end),
            lost_quantity__gt=0,
        ):
            rows.append(
                {
                    "data": timezone.localtime(detail.sale.cancelled_at),
                    "produto": detail.sale_item.product_name_snapshot,
                    "tipo": "Perda de cancelamento",
                    "quantidade": -detail.lost_quantity,
                    "valor": -detail.lost_cost,
                    "motivo": detail.sale.cancellation_reason,
                }
            )
        return title, columns, rows
    if kind == "inventarios":
        rows = [
            {
                "data": timezone.localtime(session.created_at),
                "escopo": session.get_scope_display(),
                "situacao": session.get_status_display(),
                "itens": session.counts.count(),
            }
            for session in InventorySession.objects.filter(
                created_at__gte=start_dt, created_at__lt=end_dt
            )
        ]
        columns = [
            ("data", "Data", "date"),
            ("escopo", "Escopo", "text"),
            ("situacao", "Situação", "text"),
            ("itens", "Itens", "int"),
        ]
        return "Inventários", columns, rows
    if kind == "reposicao":
        rows = []
        for balance in StockBalance.objects.select_related("product").filter(
            product__is_active=True, product__is_sellable=True
        ):
            available = balance.available_quantity
            if available <= balance.product.minimum_stock:
                rows.append(
                    {
                        "produto": balance.product.name,
                        "disponivel": available,
                        "minimo": balance.product.minimum_stock,
                        "desejado": balance.product.target_stock,
                        "sugestao": max(0, balance.product.target_stock - available),
                    }
                )
        columns = [
            ("produto", "Produto", "text"),
            ("disponivel", "Disponível", "int"),
            ("minimo", "Mínimo", "int"),
            ("desejado", "Desejado", "int"),
            ("sugestao", "Sugestão", "int"),
        ]
        return "Sugestão de reposição", columns, rows
    if kind == "parados":
        cutoff = timezone.localdate() - timedelta(days=days)
        rows = []
        for product in Product.objects.filter(is_active=True):
            last = (
                StockMovement.objects.filter(product=product)
                .order_by("-created_at")
                .values_list("created_at", flat=True)
                .first()
            )
            if last is None or timezone.localtime(last).date() < cutoff:
                rows.append(
                    {
                        "produto": product.name,
                        "ultimo": timezone.localtime(last) if last else None,
                        "dias": (timezone.localdate() - timezone.localtime(last).date()).days
                        if last
                        else "",
                    }
                )
        columns = [
            ("produto", "Produto", "text"),
            ("ultimo", "Último movimento", "date"),
            ("dias", "Dias sem movimento", "int"),
        ]
        return f"Produtos sem movimentação ({days} dias)", columns, rows
    return None


def _movement_report(kinds, title, start_dt, end_dt):
    if isinstance(kinds, str):
        kinds = (kinds,)
    rows = [
        {
            "data": timezone.localtime(movement.created_at),
            "produto": movement.product.name,
            "tipo": movement.get_movement_type_display(),
            "quantidade": movement.quantity_delta,
            "valor": movement.value_delta,
            "motivo": movement.reason,
        }
        for movement in StockMovement.objects.select_related("product").filter(
            movement_type__in=kinds, created_at__gte=start_dt, created_at__lt=end_dt
        )
    ]
    columns = [
        ("data", "Data", "date"),
        ("produto", "Produto", "text"),
        ("tipo", "Tipo", "text"),
        ("quantidade", "Quantidade", "int"),
        ("valor", "Valor", "cost"),
        ("motivo", "Motivo", "text"),
    ]
    return title, columns, rows


def sales_report(kind, start, end):
    sales = valid_sales(start, end)
    if kind == "detalhadas":
        rows = [
            {
                "numero": sale.sale_number,
                "data": sale.sale_date,
                "comprador": sale.customer_name or "Não informado",
                "total": sale.net_total,
                "custo": sale.cost_total,
                "lucro": sale.net_total - sale.cost_total,
            }
            for sale in sales
        ]
        columns = [
            ("numero", "Venda", "int"),
            ("data", "Data comercial", "date"),
            ("comprador", "Comprador", "text"),
            ("total", "Total", "money"),
            ("custo", "Custo", "cost"),
            ("lucro", "Lucro bruto", "cost"),
        ]
        return "Vendas detalhadas", columns, rows
    if kind == "pagamentos":
        rows = [
            {
                "data": payment.sale.sale_date,
                "forma": payment.get_payment_method_display(),
                "valor": payment.amount,
                "recebido": payment.received_amount,
                "troco": payment.change_amount,
            }
            for payment in SalePayment.objects.select_related("sale")
            .filter(sale__in=sales)
            .order_by("sale__sale_date", "pk")
        ]
        columns = [
            ("data", "Data comercial", "date"),
            ("forma", "Forma", "text"),
            ("valor", "Valor", "money"),
            ("recebido", "Recebido", "money"),
            ("troco", "Troco", "money"),
        ]
        return "Resumo diário por forma de pagamento", columns, rows
    if kind in ("produtos", "lucratividade_produto"):
        rows = [
            {
                "produto": row["product_name_snapshot"],
                "quantidade": row["quantity"],
                "bruto": row["gross"],
                "liquido": row["net"],
                "custo": row["cost"],
                "lucro": row["net"] - row["cost"],
            }
            for row in _item_totals(sales, "product_name_snapshot")
        ]
        columns = [
            ("produto", "Produto", "text"),
            ("quantidade", "Quantidade", "int"),
            ("bruto", "Bruto", "money"),
            ("liquido", "Líquido", "money"),
            ("custo", "Custo", "cost"),
            ("lucro", "Lucro bruto", "cost"),
        ]
        title = "Vendas por produto" if kind == "produtos" else "Lucratividade por produto"
        if kind == "lucratividade_produto":
            rows.sort(key=lambda row: row["lucro"], reverse=True)
        return title, columns, rows
    if kind == "categorias":
        rows = [
            {
                "categoria": row["category_name_snapshot"],
                "quantidade": row["quantity"],
                "bruto": row["gross"],
                "liquido": row["net"],
                "custo": row["cost"],
                "lucro": row["net"] - row["cost"],
            }
            for row in _item_totals(sales, "category_name_snapshot")
        ]
        columns = [
            ("categoria", "Categoria histórica", "text"),
            ("quantidade", "Quantidade", "int"),
            ("bruto", "Bruto", "money"),
            ("liquido", "Líquido", "money"),
            ("custo", "Custo", "cost"),
            ("lucro", "Lucro bruto", "cost"),
        ]
        return "Vendas por categoria histórica", columns, rows
    if kind == "lucratividade_periodo":
        rows = [
            {
                "data": row["sale_date"],
                "liquido": row["net"],
                "custo": row["cost"],
                "lucro": row["net"] - row["cost"],
            }
            for row in sales.values("sale_date")
            .annotate(net=Coalesce(Sum("net_total"), ZERO), cost=Coalesce(Sum("cost_total"), ZERO))
            .order_by("sale_date")
        ]
        columns = [
            ("data", "Data comercial", "date"),
            ("liquido", "Líquido", "money"),
            ("custo", "Custo", "cost"),
            ("lucro", "Lucro bruto", "cost"),
        ]
        return "Lucratividade por período", columns, rows
    if kind == "descontos":
        rows = [
            {
                "numero": sale.sale_number,
                "data": sale.sale_date,
                "itens": sale.item_discount_total,
                "geral": sale.general_discount_total,
                "total": sale.net_total,
            }
            for sale in sales
        ]
        columns = [
            ("numero", "Venda", "int"),
            ("data", "Data comercial", "date"),
            ("itens", "Desconto dos itens", "money"),
            ("geral", "Desconto geral", "money"),
            ("total", "Total líquido", "money"),
        ]
        return "Descontos concedidos", columns, rows
    if kind == "canceladas":
        cancelled = cancelling_sales(start, end)
        refunds = {
            row["sale_id"]: row["total"]
            for row in PaymentEvent.objects.filter(
                sale__in=cancelled, event_type=PaymentEvent.Type.REFUND
            )
            .values("sale_id")
            .annotate(total=Coalesce(Sum("amount"), ZERO))
        }
        rows = [
            {
                "numero": sale.sale_number,
                "data": sale.sale_date,
                "cancelada": timezone.localtime(sale.cancelled_at),
                "motivo": sale.cancellation_reason,
                "total": sale.net_total,
                "reembolso": refunds.get(sale.pk, ZERO),
            }
            for sale in cancelled
        ]
        columns = [
            ("numero", "Venda", "int"),
            ("data", "Data comercial", "date"),
            ("cancelada", "Cancelada em", "date"),
            ("motivo", "Motivo", "text"),
            ("total", "Total original", "money"),
            ("reembolso", "Reembolso", "money"),
        ]
        return "Vendas canceladas", columns, rows
    return None


def _item_totals(sales, field):
    return (
        SaleItem.objects.filter(sale__in=sales)
        .values(field)
        .annotate(
            quantity=Coalesce(Sum("quantity"), 0),
            gross=Coalesce(Sum("gross_total"), ZERO),
            net=Coalesce(Sum("net_total"), ZERO),
            cost=Coalesce(Sum("cost_total"), ZERO),
        )
    )


STOCK_REPORTS = {
    "posicao": "Posição atual",
    "baixo": "Estoque baixo ou zerado",
    "movimentacoes": "Histórico de movimentações",
    "compras": "Histórico de compras",
    "custos": "Custos de aquisição",
    "consumo": "Consumo interno",
    "perdas": "Perdas, avarias e brindes",
    "inventarios": "Inventários",
    "reposicao": "Sugestão de reposição",
    "parados": "Produtos sem movimentação",
}
SALES_REPORTS = {
    "detalhadas": "Vendas detalhadas",
    "pagamentos": "Resumo diário por forma de pagamento",
    "produtos": "Vendas por produto",
    "categorias": "Vendas por categoria histórica",
    "lucratividade_produto": "Lucratividade por produto",
    "lucratividade_periodo": "Lucratividade por período",
    "descontos": "Descontos concedidos",
    "canceladas": "Vendas canceladas",
}
