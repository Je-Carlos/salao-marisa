import uuid

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.audit.services import record_event
from apps.core.services import execute_once

from .forms import CategoryForm, ProductCreateForm, ProductForm, SupplierForm
from .models import Category, Product, Supplier
from .services import create_product, delete_product, set_product_active, update_product


class ProductList(LoginRequiredMixin, ListView):
    model = Product
    template_name = "catalog/product_list.html"
    paginate_by = 25

    def get_queryset(self):
        queryset = Product.objects.select_related("category", "preferred_supplier", "stock_balance")
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(sku__icontains=query)
                | Q(name__icontains=query)
                | Q(brand__icontains=query)
                | Q(category__name__icontains=query)
            )
        category = self.request.GET.get("category", "")
        if category.isdecimal():
            queryset = queryset.filter(category_id=category)
        sellable = self.request.GET.get("sellable")
        if sellable in ("yes", "no"):
            queryset = queryset.filter(is_sellable=sellable == "yes")
        return queryset.order_by("name", "pk")

    def get_template_names(self):
        if self.request.headers.get("HX-Request") == "true":
            return ["catalog/product_results.html"]
        return [self.template_name]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.all()
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_string"] = params.urlencode()
        return context


class ProductDetail(LoginRequiredMixin, DetailView):
    queryset = Product.objects.select_related("category", "preferred_supplier", "stock_balance")
    template_name = "catalog/product_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["movements"] = self.object.stock_movements.select_related("product").order_by(
            "-stock_version"
        )[:25]
        context["request_id"] = uuid.uuid4()
        balance = self.object.stock_balance
        context["unit_cost"] = balance.average_cost
        if self.object.sale_price is not None and balance.average_cost is not None:
            context["unit_margin"] = self.object.sale_price - balance.average_cost
        else:
            context["unit_margin"] = None
        return context


class ProductCreate(LoginRequiredMixin, CreateView):
    model = Product
    form_class = ProductCreateForm
    template_name = "catalog/form.html"
    extra_context = {"title": "Novo produto", "cancel_url": reverse_lazy("catalog:product_list")}

    def get_initial(self):
        return {"request_id": uuid.uuid4()}

    def form_valid(self, form):
        try:
            self.object = create_product(
                actor=self.request.user,
                request_id=form.cleaned_data["request_id"],
                data=form.cleaned_data,
                initial_balance={
                    "quantity": form.cleaned_data["initial_quantity"],
                    "unit_cost": form.cleaned_data["initial_unit_cost"],
                }
                if form.cleaned_data.get("initial_quantity")
                else None,
            )
        except (ValidationError, IntegrityError) as exc:
            form.add_error(
                None,
                exc
                if isinstance(exc, ValidationError)
                else "Não foi possível salvar. Revise os dados e tente novamente.",
            )
            return self.form_invalid(form)
        messages.success(
            self.request,
            "Produto cadastrado com saldo inicial informado."
            if form.cleaned_data.get("initial_quantity")
            else "Produto cadastrado. Estoque inicial: zero.",
        )
        return redirect("catalog:product_detail", pk=self.object.pk)


class ProductUpdate(LoginRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = "catalog/form.html"
    extra_context = {"title": "Editar produto", "cancel_url": reverse_lazy("catalog:product_list")}

    def get_initial(self):
        return {"request_id": uuid.uuid4()}

    def form_valid(self, form):
        try:
            self.object = update_product(
                actor=self.request.user, product_id=self.object.pk, data=form.cleaned_data
            )
        except (ValidationError, IntegrityError) as exc:
            form.add_error(
                None,
                exc
                if isinstance(exc, ValidationError)
                else "Não foi possível salvar. Revise os dados.",
            )
            return self.form_invalid(form)
        messages.success(self.request, "Produto atualizado.")
        return redirect("catalog:product_detail", pk=self.object.pk)


class ProductStatus(LoginRequiredMixin, View):
    def post(self, request, pk):
        raw = request.POST.get("active")
        if raw not in ("true", "false"):
            messages.error(request, "Ação de status inválida. Recarregue a página.")
            return redirect("catalog:product_detail", pk=pk)
        active = raw == "true"
        try:
            set_product_active(
                actor=request.user,
                request_id=request.POST.get("request_id") or uuid.uuid4(),
                product_id=pk,
                active=active,
            )
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
        else:
            messages.success(request, "Produto reativado." if active else "Produto inativado.")
        return redirect("catalog:product_detail", pk=pk)


class ProductDelete(LoginRequiredMixin, View):
    template_name = "catalog/confirm_delete.html"

    def get(self, request, pk):
        return render(
            request,
            self.template_name,
            {
                "object": get_object_or_404(Product, pk=pk),
                "cancel_url": reverse("catalog:product_detail", args=[pk]),
            },
        )

    def post(self, request, pk):
        try:
            delete_product(
                actor=request.user,
                request_id=request.POST.get("request_id") or uuid.uuid4(),
                product_id=pk,
            )
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
            return redirect("catalog:product_detail", pk=pk)
        messages.success(request, "Produto excluído.")
        return redirect("catalog:product_list")


class ReferenceList(LoginRequiredMixin, ListView):
    template_name = "catalog/reference_list.html"
    paginate_by = 25


class ReferenceSave(LoginRequiredMixin):
    template_name = "catalog/form.html"

    def get_initial(self):
        return {"request_id": uuid.uuid4()}

    def form_valid(self, form):
        model = form._meta.model
        payload = {key: value for key, value in form.cleaned_data.items() if key != "request_id"}
        payload["entity_id"] = form.instance.pk

        def action():
            saved = form.save()
            record_event(
                actor=self.request.user,
                action="catalog.saved",
                entity_type=model.__name__,
                entity_id=str(saved.pk),
                after={"name": saved.name},
            )
            return model.__name__, saved.pk

        try:
            result = execute_once(
                key=form.cleaned_data["request_id"],
                actor=self.request.user,
                operation_type=f"catalog.save_{model.__name__.lower()}",
                payload=payload,
                action=action,
            )
            self.object = model.objects.get(pk=result.result_entity_id)
        except (IntegrityError, ValidationError):
            form.add_error(None, "Este envio conflita com outro registro. Revise os dados.")
            return self.form_invalid(form)
        messages.success(self.request, "Cadastro salvo.")
        return redirect(self.success_url)


class CategoryList(ReferenceList):
    model = Category
    extra_context = {"title": "Categorias", "kind": "category"}


class CategoryCreate(ReferenceSave, CreateView):
    form_class = CategoryForm
    success_url = reverse_lazy("catalog:category_list")
    extra_context = {
        "title": "Nova categoria",
        "cancel_url": reverse_lazy("catalog:category_list"),
        "kind": "category",
    }


class CategoryUpdate(ReferenceSave, UpdateView):
    model = Category
    form_class = CategoryForm
    success_url = reverse_lazy("catalog:category_list")
    extra_context = {
        "title": "Editar categoria",
        "cancel_url": reverse_lazy("catalog:category_list"),
        "kind": "category",
    }


class SupplierList(ReferenceList):
    model = Supplier
    extra_context = {"title": "Fornecedores", "kind": "supplier"}


class SupplierCreate(ReferenceSave, CreateView):
    form_class = SupplierForm
    success_url = reverse_lazy("catalog:supplier_list")
    extra_context = {
        "title": "Novo fornecedor",
        "cancel_url": reverse_lazy("catalog:supplier_list"),
        "kind": "supplier",
    }


class SupplierUpdate(ReferenceSave, UpdateView):
    model = Supplier
    form_class = SupplierForm
    success_url = reverse_lazy("catalog:supplier_list")
    extra_context = {
        "title": "Editar fornecedor",
        "cancel_url": reverse_lazy("catalog:supplier_list"),
        "kind": "supplier",
    }


class ReferenceDelete(LoginRequiredMixin, DeleteView):
    template_name = "catalog/confirm_delete.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["cancel_url"] = self.success_url
        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                pk, name = self.object.pk, self.object.name
                self.object.delete()
                record_event(
                    actor=self.request.user,
                    action="catalog.deleted",
                    entity_type=type(self.object).__name__,
                    entity_id=str(pk),
                    before={"name": name},
                )
        except ProtectedError:
            messages.error(
                self.request,
                "Cadastro vinculado a produtos. Remova os vínculos permitidos antes de excluir.",
            )
        else:
            messages.success(self.request, "Cadastro excluído.")
        return redirect(self.success_url)


class CategoryDelete(ReferenceDelete):
    model = Category
    success_url = reverse_lazy("catalog:category_list")


class SupplierDelete(ReferenceDelete):
    model = Supplier
    success_url = reverse_lazy("catalog:supplier_list")
