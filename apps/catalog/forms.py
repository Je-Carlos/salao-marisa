from django import forms

from .models import Category, Product, Supplier
from .services import PRODUCT_FIELDS


class StyledForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-check-input"
                if isinstance(field.widget, forms.CheckboxInput)
                else "form-select"
                if isinstance(field.widget, forms.Select)
                else "form-control"
            )


class ReferenceForm(StyledForm):
    request_id = forms.UUIDField(widget=forms.HiddenInput)


class CategoryForm(ReferenceForm):
    class Meta:
        model = Category
        fields = ["name", "description", "is_active"]


class SupplierForm(ReferenceForm):
    class Meta:
        model = Supplier
        fields = ["name", "contact_name", "phone", "email", "notes", "is_active"]


class ProductForm(StyledForm):
    request_id = forms.UUIDField(widget=forms.HiddenInput)

    class Meta:
        model = Product
        fields = list(PRODUCT_FIELDS)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sale_price"].widget.attrs["data-money"] = "true"
        self.fields["sale_price"].widget.attrs.setdefault("step", "0.01")
        self.fields["sale_price"].widget.attrs.setdefault("inputmode", "decimal")


class ProductCreateForm(ProductForm):
    initial_quantity = forms.IntegerField(
        label="Quantidade inicial", required=False, min_value=0, max_value=2147483647
    )
    initial_unit_cost = forms.DecimalField(
        label="Custo unitário inicial", required=False, min_value=0, max_digits=18, decimal_places=6
    )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("initial_quantity") and cleaned.get("initial_unit_cost") is None:
            self.add_error(
                "initial_unit_cost", "Informe o custo inicial, inclusive zero quando gratuito."
            )
        return cleaned
