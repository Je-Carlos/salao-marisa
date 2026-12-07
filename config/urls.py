from django.urls import include, path

urlpatterns = [
    path("", include("apps.reports.urls")),
    path("", include("apps.inventory.urls")),
    path("", include("apps.sales.urls")),
    path("health/", include("apps.operations.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.catalog.urls")),
]
