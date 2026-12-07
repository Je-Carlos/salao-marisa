import uuid
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, ListView

from . import services
from .forms import (
    CancellationItems,
    FinalizePayments,
    NewItems,
    OptionalPayments,
    SaleForm,
    SaleItems,
    cancellation_rows,
    payment_rows,
    sale_data,
)
from .models import Sale


def _annotate_unit_costs(preview):
    for row in preview.get("items", []):
        quantity = row["item"].quantity
        row["unit_cost"] = (row["cost_total"] / quantity) if quantity else None
    return preview


def _sale_context(*, form, formset, title, sale=None):
    from apps.catalog.models import Product

    prices = {}
    for product in Product.objects.filter(
        is_active=True, is_sellable=True, sale_price__isnull=False
    ).select_related("stock_balance"):
        average_cost = product.stock_balance.average_cost
        prices[str(product.pk)] = {
            "price": str(product.sale_price),
            "cost": str(average_cost) if average_cost is not None else "",
        }
    return {
        "form": form,
        "formset": formset,
        "sale": sale,
        "title": title,
        "product_prices": prices,
    }


class SaleCreate(LoginRequiredMixin, View):
    def get(self, request):
        form = SaleForm(
            initial={
                "request_id": uuid.uuid4(),
                "sale_date": timezone.localdate(),
                "general_discount_type": "NONE",
            }
        )
        return render(
            request,
            "sales/form.html",
            _sale_context(form=form, formset=SaleItems(prefix="items"), title="Nova venda"),
        )

    def post(self, request):
        form = SaleForm(request.POST)
        formset = SaleItems(request.POST, prefix="items")
        context = _sale_context(form=form, formset=formset, title="Nova venda")
        if form.is_valid() and formset.is_valid():
            try:
                sale = services.create_draft(
                    actor=request.user,
                    request_id=form.cleaned_data["request_id"],
                    data=sale_data(form, formset),
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages)
            else:
                units = sum(item.quantity for item in sale.items.all())
                messages.success(
                    request,
                    f"Rascunho salvo. {units} unidade(s) reservada(s); sem expiração.",
                )
                return redirect("sales:edit", pk=sale.pk)
        return render(request, "sales/form.html", context)


class SaleEdit(LoginRequiredMixin, View):
    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk, status=Sale.Status.DRAFT)
        form = SaleForm(
            initial={
                "request_id": uuid.uuid4(),
                "expected_version": sale.version,
                "customer_name": sale.customer_name,
                "sale_date": sale.sale_date,
                "general_discount_type": sale.general_discount_type,
                "general_discount_input": sale.general_discount_input,
                "notes": sale.notes,
            }
        )
        initial_items = [
            {
                "product": item.product_id,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "discount_type": item.discount_type,
                "discount_input": item.discount_input,
            }
            for item in sale.items.order_by("pk")
        ]
        return render(
            request,
            "sales/form.html",
            _sale_context(
                form=form,
                formset=SaleItems(initial=initial_items, prefix="items"),
                sale=sale,
                title=f"Editar rascunho {sale.sale_number}",
            ),
        )

    def post(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk, status=Sale.Status.DRAFT)
        form = SaleForm(request.POST)
        formset = SaleItems(request.POST, prefix="items")
        context = _sale_context(
            form=form,
            formset=formset,
            sale=sale,
            title=f"Editar rascunho {sale.sale_number}",
        )
        if form.is_valid() and formset.is_valid():
            try:
                sale = services.update_draft(
                    actor=request.user,
                    request_id=form.cleaned_data["request_id"],
                    sale_id=sale.pk,
                    expected_version=form.cleaned_data["expected_version"],
                    data=sale_data(form, formset),
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages)
            else:
                units = sum(item.quantity for item in sale.items.all())
                messages.success(request, f"Rascunho atualizado. {units} unidade(s) reservada(s).")
                return redirect("sales:edit", pk=sale.pk)
        return render(request, "sales/form.html", context)


class SaleDiscard(LoginRequiredMixin, View):
    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk, status=Sale.Status.DRAFT)
        return render(request, "sales/discard.html", {"sale": sale})

    def post(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk, status=Sale.Status.DRAFT)
        try:
            expected_version = int(request.POST.get("expected_version", ""))
        except (TypeError, ValueError):
            messages.error(request, "Revisão do rascunho ausente. Recarregue a página.")
            return redirect("sales:edit", pk=sale.pk)
        try:
            services.discard_draft(
                actor=request.user,
                request_id=uuid.uuid4(),
                sale_id=sale.pk,
                expected_version=expected_version,
            )
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
            return redirect("sales:edit", pk=sale.pk)
        messages.success(request, "Rascunho descartado; reservas liberadas e histórico preservado.")
        return redirect("sales:drafts")


class SaleFinalize(LoginRequiredMixin, View):
    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk, status=Sale.Status.DRAFT)
        try:
            preview = services.completion_preview(sale=sale, actor=request.user)
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
            return redirect("sales:edit", pk=sale.pk)
        payments = FinalizePayments(
            prefix="payments",
            initial=[{"payment_method": "", "amount": sale.net_total}],
        )
        return render(
            request,
            "sales/finalize.html",
            {
                "sale": sale,
                "preview": _annotate_unit_costs(preview),
                "formset": payments,
                "expected_version": sale.version,
                "request_id": uuid.uuid4(),
            },
        )

    def post(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        if sale.status != Sale.Status.DRAFT:
            messages.error(request, "Esta venda não está mais em rascunho.")
            return redirect("sales:detail", pk=sale.pk)
        formset = FinalizePayments(request.POST, prefix="payments")
        context = {"sale": sale}
        if not formset.is_valid():
            context["error"] = "Revise os pagamentos informados."
        else:
            payments = [
                {
                    "payment_method": row["payment_method"],
                    "amount": row["amount"],
                    "received_amount": row.get("received_amount") or None,
                    "notes": row.get("notes", ""),
                }
                for row in formset.cleaned_data
                if row
            ]
            try:
                expected_version = int(request.POST.get("expected_version") or 0)
            except (TypeError, ValueError):
                expected_version = 0
            try:
                result = services.finalize_sale(
                    actor=request.user,
                    request_id=request.POST.get("request_id") or uuid.uuid4(),
                    sale_id=sale.pk,
                    expected_version=expected_version,
                    payments=payments,
                    review_token=request.POST.get("review_token"),
                )
            except ValidationError as exc:
                context["error"] = exc.messages[0]
            else:
                messages.success(request, "Venda concluída e estoque baixado.")
                return redirect("sales:detail", pk=result.pk)
        sale.refresh_from_db()
        if sale.status != Sale.Status.DRAFT:
            messages.error(request, "Esta venda foi alterada em outra sessão.")
            return redirect("sales:detail", pk=sale.pk)
        try:
            context["preview"] = _annotate_unit_costs(
                services.completion_preview(sale=sale, actor=request.user)
            )
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
            return redirect("sales:edit", pk=sale.pk)
        context["formset"] = formset
        context["expected_version"] = sale.version
        context["request_id"] = uuid.uuid4()
        return render(request, "sales/finalize.html", context)


class SaleReplacement(LoginRequiredMixin, View):
    template_name = "sales/replacement.html"

    def _sale(self, pk):
        return get_object_or_404(Sale, pk=pk, status=Sale.Status.COMPLETED)

    def _context(self, sale, formset, new_items, complement, **extra):
        items = list(sale.items.order_by("pk"))
        return {
            "sale": sale,
            "rows": list(zip(formset.forms, items, strict=False)),
            "formset": formset,
            "new_items": new_items,
            "complement": complement,
            "expected_version": sale.version,
            "request_id": uuid.uuid4(),
            **extra,
        }

    def get(self, request, pk):
        sale = self._sale(pk)
        initial = [
            {"sale_item_id": item.pk, "returned_quantity": 0, "lost_quantity": 0}
            for item in sale.items.order_by("pk")
        ]
        return render(
            request,
            self.template_name,
            self._context(
                sale,
                CancellationItems(initial=initial, prefix="items"),
                NewItems(prefix="new_items"),
                OptionalPayments(prefix="complement"),
            ),
        )

    def post(self, request, pk):
        sale = self._sale(pk)
        formset = CancellationItems(request.POST, prefix="items")
        new_items = NewItems(request.POST, prefix="new_items")
        complement = OptionalPayments(request.POST, prefix="complement")
        context = self._context(
            sale,
            formset,
            new_items,
            complement,
            error=None,
            reason=request.POST.get("reason", ""),
            refund_justification=request.POST.get("refund_justification", ""),
            sale_date=request.POST.get("sale_date", ""),
        )
        if formset.is_valid() and new_items.is_valid() and complement.is_valid():
            try:
                replacement = services.create_replacement(
                    actor=request.user,
                    request_id=request.POST.get("request_id") or uuid.uuid4(),
                    sale_id=sale.pk,
                    expected_version=int(request.POST.get("expected_version") or 0),
                    reason=request.POST.get("reason", ""),
                    items=cancellation_rows(formset),
                    new_items=[
                        {
                            "product_id": row["product"].pk,
                            "quantity": row["quantity"],
                            "unit_price": row["unit_price"],
                        }
                        for row in new_items.cleaned_data
                        if row
                    ],
                    complement_payments=payment_rows(complement),
                    refund_justification=request.POST.get("refund_justification", ""),
                    sale_date=request.POST.get("sale_date") or None,
                    below_cost_confirmed=request.POST.get("below_cost_confirmed") == "on",
                )
            except (ValidationError, ValueError) as exc:
                context["error"] = (
                    exc.messages[0] if isinstance(exc, ValidationError) else "Revisão inválida."
                )
            else:
                messages.success(request, "Troca registrada com venda substituta vinculada.")
                return redirect("sales:detail", pk=replacement.pk)
        return render(request, self.template_name, context)


class SaleCancel(LoginRequiredMixin, View):
    template_name = "sales/cancel.html"

    def _sale(self, pk):
        return get_object_or_404(Sale, pk=pk, status=Sale.Status.COMPLETED)

    def _context(self, sale, formset, refunds, **extra):
        items = list(sale.items.order_by("pk"))
        return {
            "sale": sale,
            "rows": list(zip(formset.forms, items, strict=False)),
            "formset": formset,
            "refunds": refunds,
            "expected_version": sale.version,
            "request_id": uuid.uuid4(),
            **extra,
        }

    def get(self, request, pk):
        sale = self._sale(pk)
        initial = [
            {"sale_item_id": item.pk, "returned_quantity": item.quantity, "lost_quantity": 0}
            for item in sale.items.order_by("pk")
        ]
        return render(
            request,
            self.template_name,
            self._context(
                sale,
                CancellationItems(initial=initial, prefix="items"),
                OptionalPayments(prefix="refunds"),
            ),
        )

    def post(self, request, pk):
        sale = self._sale(pk)
        formset = CancellationItems(request.POST, prefix="items")
        refunds = OptionalPayments(request.POST, prefix="refunds")
        context = self._context(
            sale,
            formset,
            refunds,
            error=None,
            reason=request.POST.get("reason", ""),
            refund_justification=request.POST.get("refund_justification", ""),
        )
        if formset.is_valid() and refunds.is_valid():
            try:
                services.cancel_sale(
                    actor=request.user,
                    request_id=request.POST.get("request_id") or uuid.uuid4(),
                    sale_id=sale.pk,
                    expected_version=int(request.POST.get("expected_version") or 0),
                    reason=request.POST.get("reason", ""),
                    items=cancellation_rows(formset),
                    refunds=payment_rows(refunds),
                    refund_justification=request.POST.get("refund_justification", ""),
                )
            except (ValidationError, ValueError) as exc:
                context["error"] = (
                    exc.messages[0] if isinstance(exc, ValidationError) else "Revisão inválida."
                )
            else:
                messages.success(request, "Venda cancelada; devoluções e reembolsos registrados.")
                return redirect("sales:detail", pk=sale.pk)
        return render(request, self.template_name, context)


class SaleDraftList(LoginRequiredMixin, ListView):
    template_name = "sales/draft_list.html"
    paginate_by = 25

    def get_queryset(self):
        return (
            Sale.objects.filter(status=Sale.Status.DRAFT)
            .annotate(reserved_units=Sum("reservations__quantity"))
            .order_by("-updated_at", "-pk")
        )


class SaleHistory(LoginRequiredMixin, ListView):
    template_name = "sales/history.html"
    paginate_by = 25

    def get_queryset(self):
        queryset = Sale.objects.exclude(status=Sale.Status.DRAFT).select_related(
            "created_by", "completed_by"
        )
        status = self.request.GET.get("status", Sale.Status.COMPLETED)
        allowed = (Sale.Status.COMPLETED, Sale.Status.CANCELLED, Sale.Status.DISCARDED)
        if status not in (*allowed, "all"):
            status = Sale.Status.COMPLETED
        if status in allowed:
            queryset = queryset.filter(status=status)
        query = self.request.GET.get("q", "").strip()
        if query:
            if query.isdecimal():
                queryset = queryset.filter(sale_number=int(query))
            else:
                queryset = queryset.filter(customer_name__icontains=query)
        for key, lookup in (("from", "gte"), ("to", "lte")):
            value = self.request.GET.get(key)
            if value:
                try:
                    day = datetime.strptime(value, "%Y-%m-%d").date()
                except ValueError:
                    return queryset.none()
                field = "cancelled_at__date" if status == Sale.Status.CANCELLED else "sale_date"
                queryset = queryset.filter(**{f"{field}__{lookup}": day})
        if status == Sale.Status.CANCELLED:
            return queryset.order_by("-cancelled_at", "-pk")
        return queryset.order_by("-sale_date", "-pk")


class SaleDetail(LoginRequiredMixin, DetailView):
    queryset = Sale.objects.select_related("created_by", "completed_by")
    template_name = "sales/detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        items = list(self.object.items.select_related("product").order_by("pk"))
        for item in items:
            if item.cost_total is not None and item.quantity:
                item.unit_cost = item.cost_total / item.quantity
            else:
                item.unit_cost = None
        context["items"] = items
        context["payments"] = self.object.payments.order_by("pk")
        context["reservations"] = self.object.reservations.select_related("product").order_by(
            "product_id"
        )
        context["cancellation_items"] = self.object.cancellation_items.select_related(
            "sale_item"
        ).order_by("pk")
        context["payment_events"] = self.object.payment_events.order_by("pk")
        context["replacement"] = self.object.replacements.first()
        return context
