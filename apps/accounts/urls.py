from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.OwnerLoginView.as_view(), name="login"),
    path("logout/", views.sign_out, name="logout"),
    path("configuracoes/menu/", views.toggle_sidebar, name="sidebar_toggle"),
    path("configuracoes/preferencias/", views.preferences, name="preferences"),
]
