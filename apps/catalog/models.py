from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower, Trim


class Category(models.Model):
    name = models.CharField("Nome", max_length=100)
    description = models.TextField("Descrição", blank=True)
    is_active = models.BooleanField("Ativa", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "categories"
        ordering = ["name", "pk"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="category_name_lower_unique"),
            models.CheckConstraint(
                condition=~models.Q(name="") & models.Q(name=Trim("name")),
                name="category_name_trimmed",
            ),
        ]

    def clean(self):
        self.name = self.name.strip()
        if not self.name:
            raise ValidationError({"name": "Informe o nome."})

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField("Nome", max_length=150)
    contact_name = models.CharField("Contato", max_length=150, blank=True)
    phone = models.CharField("Telefone", max_length=30, blank=True)
    email = models.EmailField("E-mail", blank=True)
    notes = models.TextField("Observações", blank=True)
    is_active = models.BooleanField("Ativo", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "suppliers"
        ordering = ["name", "pk"]

    def __str__(self):
        return self.name


class Product(models.Model):
    sku = models.CharField(max_length=30, unique=True, editable=False)
    name = models.CharField("Nome", max_length=200)
    description = models.TextField("Descrição", blank=True)
    brand = models.CharField("Marca", max_length=100, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="Categoria")
    preferred_supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Fornecedor preferencial",
    )
    sale_price = models.DecimalField(
        "Preço de venda", max_digits=18, decimal_places=2, null=True, blank=True
    )
    is_sellable = models.BooleanField("Comercializável", default=True)
    minimum_stock = models.IntegerField("Estoque mínimo", default=0)
    target_stock = models.IntegerField("Estoque desejado", default=0)
    notes = models.TextField("Observações", blank=True)
    is_active = models.BooleanField(default=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "products"
        ordering = ["name", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(minimum_stock__gte=0), name="product_minimum_nonnegative"
            ),
            models.CheckConstraint(
                condition=models.Q(target_stock__gte=models.F("minimum_stock")),
                name="product_target_above_minimum",
            ),
            models.CheckConstraint(
                condition=models.Q(sale_price__isnull=True) | models.Q(sale_price__gte=0),
                name="product_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(is_sellable=False)
                | (models.Q(sale_price__isnull=False) & models.Q(sale_price__gt=0)),
                name="product_sellable_price_positive",
            ),
        ]

    def clean(self):
        self.name = self.name.strip()
        errors = {}
        if not self.name:
            errors["name"] = "Informe o nome."
        if self.sale_price is not None and (
            not isinstance(self.sale_price, Decimal) or not self.sale_price.is_finite()
        ):
            errors["sale_price"] = "Informe um valor finito."
        elif self.is_sellable and (self.sale_price is None or self.sale_price <= 0):
            errors["sale_price"] = "Produto comercializável exige preço positivo."
        if self.minimum_stock is not None and (
            not isinstance(self.minimum_stock, int) or self.minimum_stock < 0
        ):
            errors["minimum_stock"] = "Informe zero ou mais."
        if self.target_stock is not None and (
            not isinstance(self.target_stock, int)
            or (isinstance(self.minimum_stock, int) and self.target_stock < self.minimum_stock)
        ):
            errors["target_stock"] = "O desejado deve ser maior ou igual ao mínimo."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.sku} · {self.name}"
