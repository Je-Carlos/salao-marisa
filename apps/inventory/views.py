import uuid
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, ListView

from . import services
from .costing import MAX_COMMERCIAL, acquisition_value, decimal_value
from .forms import (
    AdjustmentForm,
    CorrectionForm,
    InitialForm,
    InventoryCountForm,
    InventoryReasonForm,
    InventoryStartForm,
    PurchaseForm,
    PurchaseLines,
    StockOutForm,
    inventory_start_data,
)
from .models import InventorySession, Purchase, StockBalance, StockMovement


class FilteredList(LoginRequiredMixin, ListView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        context["filter_query"] = params.urlencode()
        return context


class Position(FilteredList):
    template_name = "inventory/position.html"
    paginate_by = 25

    def get_queryset(self):
        qs = StockBalance.objects.select_related("product", "product__category").annotate(
            available=F("physical_quantity") - F("reserved_quantity")
        )
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(product__name__icontains=q)
                | Q(product__sku__icontains=q)
                | Q(product__brand__icontains=q)
                | Q(product__category__name__icontains=q)
            )
        if self.request.GET.get("status") == "low":
            qs = qs.filter(product__is_active=True, available__lte=F("product__minimum_stock"))
        return qs.order_by("product__name", "product_id")

    def get_template_names(self):
        return (
            ["inventory/position_results.html"]
            if self.request.headers.get("HX-Request") == "true"
            else [self.template_name]
        )


class Replenishment(FilteredList):
    template_name = "inventory/replenishment.html"
    paginate_by = 25

    def get_queryset(self):
        qs = StockBalance.objects.select_related("product", "product__category").annotate(
            available=F("physical_quantity") - F("reserved_quantity")
        )
        qs = qs.filter(
            product__is_active=True,
            product__is_sellable=True,
            available__lte=F("product__minimum_stock"),
        )
        query = self.request.GET.get("q", "").strip()
        if query:
            qs = qs.filter(
                Q(product__name__icontains=query)
                | Q(product__sku__icontains=query)
                | Q(product__brand__icontains=query)
            )
        return qs.order_by("product__name", "product_id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["rows"] = [
            {
                "balance": balance,
                "suggestion": max(0, balance.product.target_stock - balance.available_quantity),
            }
            for balance in context["object_list"]
        ]
        return context


class PurchaseList(FilteredList):
    template_name = "inventory/purchase_list.html"
    paginate_by = 25

    def get_queryset(self):
        qs = Purchase.objects.select_related("supplier", "created_by")
        for key, lookup in (("from", "purchase_date__gte"), ("to", "purchase_date__lte")):
            value = self.request.GET.get(key)
            if value:
                try:
                    qs = qs.filter(**{lookup: datetime.strptime(value, "%Y-%m-%d").date()})
                except ValueError:
                    return qs.none()
        supplier = self.request.GET.get("supplier")
        if supplier and supplier.isdecimal():
            qs = qs.filter(supplier_id=supplier)
        return qs.order_by("-purchase_date", "-pk")


class PurchaseDetail(LoginRequiredMixin, DetailView):
    model = Purchase
    template_name = "inventory/purchase_detail.html"


class MovementList(FilteredList):
    template_name = "inventory/movement_list.html"
    paginate_by = 25

    def get_queryset(self):
        qs = StockMovement.objects.select_related("product", "created_by")
        product = self.request.GET.get("product", "")
        if product.isdecimal():
            qs = qs.filter(product_id=product)
        kind = self.request.GET.get("type", "")
        if kind:
            qs = qs.filter(movement_type=kind)
        for key, lookup in (("from", "created_at__gte"), ("to", "created_at__lt")):
            value = self.request.GET.get(key)
            if value:
                try:
                    day = datetime.strptime(value, "%Y-%m-%d").date()
                    if key == "to":
                        day += timedelta(days=1)
                    qs = qs.filter(**{lookup: timezone.make_aware(datetime.combine(day, time.min))})
                except (ValueError, OverflowError):
                    return qs.none()
        return qs.order_by("-created_at", "-pk")


class MovementDetail(LoginRequiredMixin, DetailView):
    model = StockMovement
    template_name = "inventory/movement_detail.html"


class PurchaseCreate(LoginRequiredMixin, View):
    def get(self, request):
        return render(
            request,
            "inventory/purchase_form.html",
            {"form": PurchaseForm(), "formset": PurchaseLines(prefix="items")},
        )

    def post(self, request):
        form, lines = PurchaseForm(request.POST), PurchaseLines(request.POST, prefix="items")
        context = {"form": form, "formset": lines}
        if form.is_valid() and lines.is_valid():
            data = {
                key: value
                for key, value in form.cleaned_data.items()
                if key not in ("request_id", "supplier")
            }
            data["supplier_id"] = (
                form.cleaned_data["supplier"].pk if form.cleaned_data["supplier"] else None
            )
            data["items"] = [
                {
                    "product_id": line["product"].pk,
                    "quantity": line["quantity"],
                    "unit_cost": line["unit_cost"],
                }
                for line, line_form in zip(lines.cleaned_data, lines.forms, strict=False)
                if line and not line_form.cleaned_data.get("DELETE")
            ]
            try:
                context["total"] = decimal_value(
                    sum(
                        (
                            acquisition_value(line["quantity"], line["unit_cost"])
                            for line in data["items"]
                        ),
                        Decimal(0),
                    ),
                    places=2,
                    maximum=MAX_COMMERCIAL,
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages)
                return render(request, "inventory/purchase_form.html", context)
            if request.POST.get("confirm") == "yes":
                try:
                    purchase = services.register_purchase(
                        actor=request.user, request_id=form.cleaned_data["request_id"], data=data
                    )
                except (ValidationError, IntegrityError) as exc:
                    form.add_error(
                        None,
                        exc.messages
                        if isinstance(exc, ValidationError)
                        else "A compra conflita com outra operação. Revise os dados.",
                    )
                else:
                    messages.success(request, "Compra registrada.")
                    return redirect("inventory:purchase_detail", pk=purchase.pk)
            else:
                context["review"] = True
        return render(request, "inventory/purchase_form.html", context)


class StockAction(LoginRequiredMixin, View):
    form_class = InitialForm
    title = "Saldo inicial"
    service = "register_initial_balance"

    def get(self, request):
        return render(
            request,
            "inventory/action_form.html",
            {
                "form": self.form_class(initial={"product": request.GET.get("product")}),
                "title": self.title,
            },
        )

    def post(self, request):
        form = self.form_class(request.POST)
        if form.is_valid():
            data = dict(form.cleaned_data)
            product = data.pop("product")
            if self.service == "adjust_stock":
                data["quantity_delta"] = data.get("quantity_delta") or 0
            for field in ("purchase_item_id", "origin_movement_id"):
                if field in data and data[field] is not None:
                    data[field] = data[field].pk
            try:
                movement = getattr(services, self.service)(
                    actor=request.user, product_id=product.pk, **data
                )
            except (ValidationError, IntegrityError) as exc:
                form.add_error(
                    None,
                    exc.messages
                    if isinstance(exc, ValidationError)
                    else "A operação conflita com o estoque atual. Revise os dados.",
                )
            else:
                messages.success(request, "Movimentação registrada.")
                return redirect("inventory:movement_detail", pk=movement.pk)
        return render(request, "inventory/action_form.html", {"form": form, "title": self.title})


class StockOut(StockAction):
    form_class = StockOutForm
    title = "Registrar saída"
    service = "register_stock_out"


class Adjustment(StockAction):
    form_class = AdjustmentForm
    title = "Ajustar estoque"
    service = "adjust_stock"


class Correction(LoginRequiredMixin, View):
    def get(self, request, pk):
        movement = get_object_or_404(StockMovement, pk=pk)
        if movement.sale_item_id:
            messages.error(
                request, "Movimentos de venda são corrigidos pelo cancelamento ou troca."
            )
            return redirect("inventory:movement_detail", pk=pk)
        return render(
            request,
            "inventory/correction.html",
            {"movement": movement, "form": CorrectionForm()},
        )

    def post(self, request, pk):
        movement = get_object_or_404(StockMovement, pk=pk)
        if movement.sale_item_id:
            messages.error(
                request, "Movimentos de venda são corrigidos pelo cancelamento ou troca."
            )
            return redirect("inventory:movement_detail", pk=pk)
        form = CorrectionForm(request.POST)
        context = {"movement": movement, "form": form}
        if form.is_valid():
            data = dict(form.cleaned_data)
            try:
                signature_data = {key: str(value) for key, value in data.items()}
                signature_data.update(movement_id=pk, actor_id=request.user.pk)
                if request.POST.get("confirm") == "yes":
                    try:
                        reviewed = signing.loads(
                            request.POST.get("review_token", ""),
                            salt="inventory-correction",
                            max_age=1800,
                        )
                    except signing.BadSignature:
                        raise ValidationError(
                            "Revisão inválida ou expirada. Revise novamente."
                        ) from None
                    if reviewed != signature_data:
                        raise ValidationError("Os dados mudaram após a revisão. Revise novamente.")
                    if data["expected_version"] is None:
                        raise ValidationError("Revise a correção antes de confirmar.")
                    result = services.correct_movement(actor=request.user, movement_id=pk, **data)
                    messages.success(request, "Correção registrada.")
                    return redirect("inventory:movement_detail", pk=result.pk)
                preview = services.preview_correction(
                    movement_id=pk,
                    quantity=data["quantity"],
                    value=data["value"],
                    unit_cost=data["unit_cost"],
                )
                bound = request.POST.copy()
                bound["expected_version"] = preview["expected_version"]
                signature_data["expected_version"] = str(preview["expected_version"])
                context.update(
                    form=CorrectionForm(bound),
                    preview=preview,
                    review_token=signing.dumps(signature_data, salt="inventory-correction"),
                )
            except (ValidationError, IntegrityError) as exc:
                form.add_error(
                    None,
                    exc.messages
                    if isinstance(exc, ValidationError)
                    else "Conflito no estoque. Faça nova revisão.",
                )
        return render(request, "inventory/correction.html", context)


class InventoryList(FilteredList):
    template_name = "inventory/inventory_list.html"
    paginate_by = 25

    def get_queryset(self):
        queryset = InventorySession.objects.select_related(
            "created_by", "completed_by", "cancelled_by"
        )
        status = self.request.GET.get("status", "")
        if status in InventorySession.Status.values:
            queryset = queryset.filter(status=status)
        return queryset.order_by("-created_at", "-pk")


class InventoryStart(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, "inventory/inventory_start.html", {"form": InventoryStartForm()})

    def post(self, request):
        form = InventoryStartForm(request.POST)
        if form.is_valid():
            try:
                session = services.start_inventory(
                    actor=request.user,
                    request_id=form.cleaned_data["request_id"],
                    **inventory_start_data(form),
                )
            except (ValidationError, IntegrityError) as exc:
                form.add_error(
                    None,
                    exc.messages
                    if isinstance(exc, ValidationError)
                    else "O inventário conflita com outra operação.",
                )
            else:
                messages.success(request, "Inventário iniciado. Registre as contagens.")
                return redirect("inventory:inventory_detail", pk=session.pk)
        return render(request, "inventory/inventory_start.html", {"form": form})


class InventoryDetail(LoginRequiredMixin, DetailView):
    model = InventorySession
    template_name = "inventory/inventory_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["preview"] = (
            services.inventory_preview(session=self.object)
            if self.object.status == InventorySession.Status.IN_PROGRESS
            else None
        )
        if context["preview"]:
            for row in context["preview"]:
                row["request_id"] = uuid.uuid4()
        context["count_form"] = InventoryCountForm()
        return context


class InventoryCount(LoginRequiredMixin, View):
    def post(self, request, pk):
        session = get_object_or_404(InventorySession, pk=pk)
        form = InventoryCountForm(request.POST)
        if form.is_valid():
            try:
                services.record_count(
                    actor=request.user,
                    request_id=form.cleaned_data["request_id"],
                    session_id=session.pk,
                    product_id=int(request.POST.get("product_id", 0)),
                    counted_physical=form.cleaned_data["counted_physical"],
                    notes=form.cleaned_data.get("notes", ""),
                )
            except (ValidationError, ValueError) as exc:
                messages.error(
                    request,
                    exc.messages[0] if isinstance(exc, ValidationError) else "Contagem inválida.",
                )
            else:
                messages.success(request, "Contagem registrada.")
        else:
            messages.error(request, "Revise a contagem informada.")
        return redirect("inventory:inventory_detail", pk=session.pk)


class InventoryConfirm(LoginRequiredMixin, View):
    def get(self, request, pk):
        session = get_object_or_404(InventorySession, pk=pk)
        if session.status != InventorySession.Status.IN_PROGRESS:
            messages.error(request, "O inventário não está em andamento.")
            return redirect("inventory:inventory_detail", pk=session.pk)
        return render(
            request,
            "inventory/inventory_confirm.html",
            {
                "session": session,
                "preview": services.inventory_preview(session=session),
                "form": InventoryReasonForm(),
            },
        )

    def post(self, request, pk):
        session = get_object_or_404(InventorySession, pk=pk)
        form = InventoryReasonForm(request.POST)
        if form.is_valid():
            try:
                services.confirm_inventory(
                    actor=request.user,
                    request_id=form.cleaned_data["request_id"],
                    session_id=session.pk,
                    expected_version=int(request.POST.get("expected_version") or 0),
                    reason=form.cleaned_data["reason"],
                )
            except (ValidationError, ValueError) as exc:
                form.add_error(
                    None,
                    exc.messages[0] if isinstance(exc, ValidationError) else "Revisão inválida.",
                )
            else:
                messages.success(request, "Inventário confirmado; ajustes aplicados.")
                return redirect("inventory:inventory_detail", pk=session.pk)
        return render(
            request,
            "inventory/inventory_confirm.html",
            {
                "session": session,
                "preview": services.inventory_preview(session=session),
                "form": form,
            },
        )


class InventoryCancel(LoginRequiredMixin, View):
    def get(self, request, pk):
        session = get_object_or_404(InventorySession, pk=pk)
        if session.status != InventorySession.Status.IN_PROGRESS:
            messages.error(request, "O inventário não está em andamento.")
            return redirect("inventory:inventory_detail", pk=session.pk)
        return render(
            request,
            "inventory/inventory_cancel.html",
            {"session": session, "form": InventoryReasonForm()},
        )

    def post(self, request, pk):
        session = get_object_or_404(InventorySession, pk=pk)
        form = InventoryReasonForm(request.POST)
        if form.is_valid():
            try:
                services.cancel_inventory(
                    actor=request.user,
                    request_id=form.cleaned_data["request_id"],
                    session_id=session.pk,
                    expected_version=int(request.POST.get("expected_version") or 0),
                    reason=form.cleaned_data["reason"],
                )
            except (ValidationError, ValueError) as exc:
                form.add_error(
                    None,
                    exc.messages[0] if isinstance(exc, ValidationError) else "Revisão inválida.",
                )
            else:
                messages.success(request, "Inventário cancelado sem alterar o saldo.")
                return redirect("inventory:inventory_detail", pk=session.pk)
        return render(
            request,
            "inventory/inventory_cancel.html",
            {"session": session, "form": form},
        )
