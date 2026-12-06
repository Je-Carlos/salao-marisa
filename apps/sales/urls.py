from django.urls import path

from . import views

app_name = "sales"
urlpatterns = [
    path("vendas/nova/", views.SaleCreate.as_view(), name="create"),
    path("vendas/rascunhos/", views.SaleDraftList.as_view(), name="drafts"),
    path("vendas/", views.SaleHistory.as_view(), name="history"),
    path("vendas/<int:pk>/", views.SaleDetail.as_view(), name="detail"),
    path("vendas/<int:pk>/editar/", views.SaleEdit.as_view(), name="edit"),
    path("vendas/<int:pk>/descartar/", views.SaleDiscard.as_view(), name="discard"),
    path("vendas/<int:pk>/finalizar/", views.SaleFinalize.as_view(), name="finalize"),
]
