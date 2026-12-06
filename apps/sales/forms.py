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
        label="Valor ou percentual do desconto geral",
        max_digits=18,
        decimal_places=4,
        min_value=0,
        required=False,
    )
    notes = forms.CharField(
        label="Observações", required=False, widget=forms.Textarea(attrs={"rows": 2})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.HiddenInput):
                continue
            field.widget.attrs.setdefault(
                "class",
                "form-select" if isinstance(field.widget, forms.Select) else "form-control",
            )


class SaleItemForm(forms.Form):
    product = forms.ModelChoiceField(label="Produto", queryset=Product.objects.all())
    quantity = forms.IntegerField(label="Quantidade", min_value=1, max_value=2147483647)
    unit_price = forms.DecimalField(
        label="Preço negociado", min_value=0, max_digits=18, decimal_places=2
    )
    discount_type = forms.ChoiceField(
        label="Desconto do item",
        choices=[("", "Sem desconto"), *Sale.DiscountType.choices],
        required=False,
    )
    discount_input = forms.DecimalField(
        label="Valor ou percentual do desconto",
        max_digits=18,
        decimal_places=4,
        min_value=0,
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                "form-select" if isinstance(field.widget, forms.Select) else "form-control",
            )


SaleItems = formset_factory(
    SaleItemForm, extra=3, min_num=1, validate_min=True, max_num=100, validate_max=True
)


class PaymentForm(forms.Form):
    payment_method = forms.ChoiceField(
        label="Forma",
        choices=[("", "Selecione"), *SalePayment.Method.choices],
        required=True,
    )
    amount = forms.DecimalField(label="Valor", min_value=0, max_digits=18, decimal_places=2)
    notes = forms.CharField(label="Observação", required=False, max_length=200)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                "form-select" if isinstance(field.widget, forms.Select) else "form-control",
            )


Payments = formset_factory(
    PaymentForm, extra=1, min_num=1, validate_min=True, max_num=10, validate_max=True
)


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
            for row in formset.cleaned_data
            if row
        ],
    }
    return data
