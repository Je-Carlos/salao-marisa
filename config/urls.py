from django.urls import include, path

urlpatterns = [
    path("health/", include("apps.operations.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.catalog.urls")),
]
