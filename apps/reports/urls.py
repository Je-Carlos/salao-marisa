from django.urls import path

from . import views

app_name = "reports"
urlpatterns = [
    path("", views.Dashboard.as_view(), name="dashboard"),
    path("relatorios/", views.ReportCenter.as_view(), name="center"),
    path("relatorios/estoque/<slug:tipo>/", views.StockReport.as_view(), name="stock"),
    path("relatorios/vendas/<slug:tipo>/", views.SalesReport.as_view(), name="sales"),
]
