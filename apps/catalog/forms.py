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
