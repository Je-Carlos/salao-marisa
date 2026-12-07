import uuid

from django import forms
from django.forms import formset_factory
from django.utils import timezone

from apps.catalog.models import Product

from .models import Sale, SalePayment


class SaleForm(forms.Form):
    request_id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)
    expected_version = forms.IntegerField(widget=forms.HiddenInput, required=False)
    customer_name = forms.CharField(label="Comprador (opcional)", max_length=200, required=False)
    sale_date = forms.DateField(
        label="Data comercial",
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    general_discount_type = forms.ChoiceField(
        label="Desconto geral", choices=Sale.DiscountType.choices, required=False
    )
    general_discount_input = forms.DecimalField(
        label="Valor (R$) ou percentual",
        max_digits=18,
        decimal_places=4,
        min_value=0,
        required=False,
        widget=forms.NumberInput(
            attrs={"step": "0.01", "inputmode": "decimal", "data-money": "true"}
        ),
    )
    notes = forms.CharField(
        label="Observações", required=False, widget=forms.Textarea(attrs={"rows": 2})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.HiddenInput):
                continue
            field.widget.attrs.setdefault(
                "class",
                "form-select" if isinstance(field.widget, forms.Select) else "form-control",
            )
            if name == "general_discount_type":
                field.widget.attrs["class"] += " general-discount-type"
            elif name == "general_discount_input":
                field.widget.attrs["class"] += " general-discount-input"
                field.widget.attrs["placeholder"] = "Selecione o tipo"


class SaleItemForm(forms.Form):
    product = forms.ModelChoiceField(label="Produto", queryset=Product.objects.all())
    quantity = forms.IntegerField(
        label="Quantidade",
        min_value=1,
        max_value=2147483647,
        widget=forms.NumberInput(attrs={"min": 1, "step": 1, "inputmode": "numeric"}),
    )
    unit_price = forms.DecimalField(
        label="Preço unitário",
        min_value=0,
        max_digits=18,
        decimal_places=2,
        widget=forms.NumberInput(
            attrs={"step": "0.01", "inputmode": "decimal", "data-money": "true"}
        ),
    )
    discount_type = forms.ChoiceField(
        label="Desconto",
        choices=[("", "---------"), *Sale.DiscountType.choices],
        required=False,
    )
    discount_input = forms.DecimalField(
        label="Valor/percentual do desconto",
        max_digits=18,
        decimal_places=4,
        min_value=0,
        required=False,
        widget=forms.NumberInput(
            attrs={"step": "0.01", "inputmode": "decimal", "data-money": "true"}
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault("discount_type", Sale.DiscountType.NONE)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault(
                "class",
                "form-select" if isinstance(field.widget, forms.Select) else "form-control",
            )
            if name == "product":
                field.widget.attrs["class"] += " sale-item-product"
            elif name == "unit_price":
                field.widget.attrs["class"] += " sale-item-price"
            elif name == "quantity":
                field.widget.attrs["class"] += " sale-item-quantity"
            elif name == "discount_type":
                field.widget.attrs["class"] += " sale-item-discount-type"
            elif name == "discount_input":
                field.widget.attrs["class"] += " sale-item-discount"
                field.widget.attrs["placeholder"] = "Selecione o tipo"


SaleItems = formset_factory(
    SaleItemForm,
    extra=0,
    min_num=1,
    validate_min=True,
    max_num=100,
    validate_max=True,
    can_delete=True,
)


class PaymentForm(forms.Form):
    payment_method = forms.ChoiceField(
        label="Forma",
        choices=[("", "Selecione"), *SalePayment.Method.choices],
        required=True,
    )
    amount = forms.DecimalField(
        label="Valor",
        min_value=0,
        max_digits=18,
        decimal_places=2,
        widget=forms.NumberInput(
            attrs={"step": "0.01", "inputmode": "decimal", "data-money": "true"}
        ),
    )
    notes = forms.CharField(label="Observação", required=False, max_length=200)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                "form-select" if isinstance(field.widget, forms.Select) else "form-control",
            )


class FinalizePaymentForm(PaymentForm):
    received_amount = forms.DecimalField(
        label="Valor recebido (dinheiro)",
        required=False,
        min_value=0,
        max_digits=18,
        decimal_places=2,
        widget=forms.NumberInput(
            attrs={"step": "0.01", "inputmode": "decimal", "data-money": "true"}
        ),
    )


FinalizePayments = formset_factory(
    FinalizePaymentForm, extra=0, min_num=1, validate_min=True, max_num=10, validate_max=True
)
OptionalPayments = formset_factory(
    PaymentForm, extra=1, min_num=0, validate_min=False, max_num=10, validate_max=True
)


class CancellationItemForm(forms.Form):
    sale_item_id = forms.IntegerField(widget=forms.HiddenInput)
    returned_quantity = forms.IntegerField(
        label="Retornado", min_value=0, initial=0, required=False
    )
    lost_quantity = forms.IntegerField(label="Perdido", min_value=0, initial=0, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.HiddenInput):
                field.widget.attrs.setdefault("class", "form-control")


CancellationItems = formset_factory(
    CancellationItemForm, extra=0, min_num=1, validate_min=True, max_num=100
)


class NewItemForm(forms.Form):
    product = forms.ModelChoiceField(
        label="Produto novo",
        queryset=Product.objects.filter(is_active=True, is_sellable=True),
    )
    quantity = forms.IntegerField(label="Quantidade", min_value=1)
    unit_price = forms.DecimalField(
        label="Preço unitário", min_value=0, max_digits=18, decimal_places=2
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault(
                "class",
                "form-select" if isinstance(field.widget, forms.Select) else "form-control",
            )
            if name == "unit_price":
                field.widget.attrs["step"] = "0.01"
                field.widget.attrs["data-money"] = "true"


NewItems = formset_factory(
    NewItemForm, extra=1, min_num=0, validate_min=False, max_num=100, validate_max=True
)


def cancellation_rows(formset):
    return [
        {
            "sale_item_id": row["sale_item_id"],
            "returned_quantity": row.get("returned_quantity") or 0,
            "lost_quantity": row.get("lost_quantity") or 0,
        }
        for row in formset.cleaned_data
        if row
    ]


def payment_rows(formset):
    return [
        {
            "payment_method": row["payment_method"],
            "amount": row["amount"],
            "notes": row.get("notes", ""),
        }
        for row in formset.cleaned_data
        if row
    ]


def sale_data(form, formset):
    data = {
        "customer_name": form.cleaned_data.get("customer_name", ""),
        "sale_date": form.cleaned_data.get("sale_date"),
        "notes": form.cleaned_data.get("notes", ""),
        "general_discount_type": form.cleaned_data.get("general_discount_type") or "NONE",
        "general_discount_input": form.cleaned_data.get("general_discount_input") or 0,
        "items": [
            {
                "product_id": row["product"].pk,
                "quantity": row["quantity"],
                "unit_price": row["unit_price"],
                "discount_type": row.get("discount_type") or "NONE",
                "discount_input": row.get("discount_input") or 0,
            }
            for row, form in zip(formset.cleaned_data, formset.forms, strict=False)
            if row and not form.cleaned_data.get("DELETE")
        ],
    }
    return data
