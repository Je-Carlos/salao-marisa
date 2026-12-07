import uuid

from django import forms
from django.forms import formset_factory
from django.utils import timezone

from apps.catalog.models import Product, Supplier

from .models import PurchaseItem, StockMovement


class StockForm(forms.Form):
    request_id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class", "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            )


class PurchaseForm(StockForm):
    supplier = forms.ModelChoiceField(
        label="Fornecedor efetivo", queryset=Supplier.objects.all(), required=False
    )
    document_number = forms.CharField(label="Documento", max_length=80, required=False)
    purchase_date = forms.DateField(
        label="Data da compra",
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    notes = forms.CharField(
        label="Observações", required=False, widget=forms.Textarea(attrs={"rows": 2})
    )


class PurchaseLineForm(forms.Form):
    product = forms.ModelChoiceField(label="Produto", queryset=Product.objects.all())
    quantity = forms.IntegerField(label="Quantidade", min_value=1, max_value=2147483647)
    unit_cost = forms.DecimalField(
        label="Custo unitário", min_value=0, max_digits=18, decimal_places=6
    )


PurchaseLines = formset_factory(
    PurchaseLineForm,
    extra=0,
    min_num=1,
    validate_min=True,
    max_num=100,
    validate_max=True,
    can_delete=True,
)


class InitialForm(StockForm):
    product = forms.ModelChoiceField(label="Produto", queryset=Product.objects.all())
    quantity = forms.IntegerField(label="Quantidade inicial", min_value=1, max_value=2147483647)
    unit_cost = forms.DecimalField(
        label="Custo unitário inicial", min_value=0, max_digits=18, decimal_places=6
    )


class StockOutForm(StockForm):
    product = forms.ModelChoiceField(label="Produto", queryset=Product.objects.all())
    quantity = forms.IntegerField(label="Quantidade", min_value=1, max_value=2147483647)
    movement_type = forms.ChoiceField(
        label="Tipo de saída",
        choices=[
            ("INTERNAL_USE", "Consumo interno"),
            ("LOSS", "Perda"),
            ("DAMAGE", "Avaria"),
            ("GIFT", "Brinde"),
            ("SUPPLIER_RETURN", "Devolução ao fornecedor"),
            ("OTHER_OUT", "Outra saída"),
        ],
    )
    purchase_item_id = forms.ModelChoiceField(
        label="Item da compra de origem (devolução)",
        queryset=PurchaseItem.objects.select_related("purchase", "product"),
        required=False,
    )
    reason = forms.CharField(label="Justificativa", widget=forms.Textarea(attrs={"rows": 2}))


class AdjustmentForm(StockForm):
    product = forms.ModelChoiceField(label="Produto", queryset=Product.objects.all())
    quantity_delta = forms.IntegerField(
        label="Variação de quantidade (negativa para retirar)", required=False
    )
    value_delta = forms.DecimalField(
        label="Variação exclusiva de valor", max_digits=24, decimal_places=6, required=False
    )
    unit_cost = forms.DecimalField(
        label="Custo unitário para entrada sem saldo",
        min_value=0,
        max_digits=18,
        decimal_places=6,
        required=False,
    )
    origin_movement_id = forms.ModelChoiceField(
        label="Movimento que motivou o ajuste",
        queryset=StockMovement.objects.select_related("product"),
        required=False,
    )
    reason = forms.CharField(label="Justificativa", widget=forms.Textarea(attrs={"rows": 2}))


class CorrectionForm(StockForm):
    quantity = forms.IntegerField(
        label="Quantidade a corrigir (vazio para todo restante)", min_value=1, required=False
    )
    value = forms.DecimalField(
        label="Valor a corrigir (apenas ajuste de custo)",
        min_value=0,
        max_digits=24,
        decimal_places=6,
        required=False,
    )
    unit_cost = forms.DecimalField(
        label="Custo unitário para entrada sem saldo",
        min_value=0,
        max_digits=18,
        decimal_places=6,
        required=False,
    )
    reason = forms.CharField(label="Justificativa", widget=forms.Textarea(attrs={"rows": 2}))
    expected_version = forms.IntegerField(widget=forms.HiddenInput, required=False)


class InventoryStartForm(StockForm):
    scope = forms.ChoiceField(
        label="Escopo",
        choices=[("FULL", "Inventário completo"), ("SELECTED", "Produtos selecionados")],
        initial="FULL",
    )
    products = forms.ModelMultipleChoiceField(
        label="Produtos selecionados",
        queryset=Product.objects.order_by("name"),
        required=False,
        widget=forms.SelectMultiple(attrs={"size": 8}),
    )
    notes = forms.CharField(
        label="Observações", required=False, widget=forms.Textarea(attrs={"rows": 2})
    )


class InventoryCountForm(StockForm):
    counted_physical = forms.IntegerField(label="Contagem física", min_value=0)
    notes = forms.CharField(label="Observação", required=False, max_length=200)


class InventoryReasonForm(StockForm):
    reason = forms.CharField(label="Justificativa", widget=forms.Textarea(attrs={"rows": 2}))


def inventory_start_data(form):
    scope = form.cleaned_data["scope"]
    products = form.cleaned_data.get("products")
    return {
        "product_ids": [product.pk for product in products] if scope == "SELECTED" else None,
        "notes": form.cleaned_data.get("notes", ""),
    }


class PurchaseItemChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return (
            f"Compra {obj.purchase_id}, {obj.purchase.purchase_date}: "
            f"{obj.sku_snapshot} {obj.product_name_snapshot} ({obj.quantity} un.)"
        )


StockOutForm.base_fields["purchase_item_id"] = PurchaseItemChoice(
    label="Item da compra de origem (devolução)",
    queryset=PurchaseItem.objects.select_related("purchase", "product"),
    required=False,
)


class MovementChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return (
            f"{obj.pk}: {obj.product.name}, {obj.get_movement_type_display()}, "
            f"{obj.quantity_delta} un., {obj.created_at:%d/%m/%Y}"
        )


AdjustmentForm.base_fields["origin_movement_id"] = MovementChoice(
    label="Movimento que motivou o ajuste",
    queryset=StockMovement.objects.select_related("product"),
    required=False,
)
