from django.urls import path

from . import views

app_name = "catalog"
urlpatterns = [
    path("produtos/", views.ProductList.as_view(), name="product_list"),
    path("produtos/novo/", views.ProductCreate.as_view(), name="product_create"),
    path("produtos/<int:pk>/", views.ProductDetail.as_view(), name="product_detail"),
    path("produtos/<int:pk>/editar/", views.ProductUpdate.as_view(), name="product_update"),
    path("produtos/<int:pk>/status/", views.ProductStatus.as_view(), name="product_status"),
    path("produtos/<int:pk>/excluir/", views.ProductDelete.as_view(), name="product_delete"),
    path("categorias/", views.CategoryList.as_view(), name="category_list"),
    path("categorias/nova/", views.CategoryCreate.as_view(), name="category_create"),
    path("categorias/<int:pk>/editar/", views.CategoryUpdate.as_view(), name="category_update"),
    path("categorias/<int:pk>/excluir/", views.CategoryDelete.as_view(), name="category_delete"),
    path("fornecedores/", views.SupplierList.as_view(), name="supplier_list"),
    path("fornecedores/novo/", views.SupplierCreate.as_view(), name="supplier_create"),
    path("fornecedores/<int:pk>/editar/", views.SupplierUpdate.as_view(), name="supplier_update"),
    path("fornecedores/<int:pk>/excluir/", views.SupplierDelete.as_view(), name="supplier_delete"),
]
