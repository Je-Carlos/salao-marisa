from django.urls import path

from . import views

app_name = "inventory"
urlpatterns = [
    path("estoque/", views.Position.as_view(), name="position"),
    path("estoque/compras/", views.PurchaseList.as_view(), name="purchase_list"),
    path("estoque/compras/nova/", views.PurchaseCreate.as_view(), name="purchase_create"),
    path("estoque/compras/<int:pk>/", views.PurchaseDetail.as_view(), name="purchase_detail"),
    path("estoque/saldo-inicial/", views.StockAction.as_view(), name="initial"),
    path("estoque/saidas/nova/", views.StockOut.as_view(), name="stock_out"),
    path("estoque/ajustes/novo/", views.Adjustment.as_view(), name="adjust"),
    path("estoque/movimentacoes/", views.MovementList.as_view(), name="movement_list"),
    path("estoque/movimentacoes/<int:pk>/", views.MovementDetail.as_view(), name="movement_detail"),
    path("estoque/movimentacoes/<int:pk>/corrigir/", views.Correction.as_view(), name="correction"),
    path("estoque/reposicao/", views.Replenishment.as_view(), name="replenishment"),
]
