"""Navigation state must come from the server, with exactly one current item."""

from types import SimpleNamespace

import pytest
from django.urls import reverse

from apps.accounts.context_processors import active_navigation

pytestmark = pytest.mark.django_db


class Match:
    def __init__(self, app_name, url_name):
        self.app_name = app_name
        self.url_name = url_name


def request_for(app_name, url_name):
    return SimpleNamespace(resolver_match=Match(app_name, url_name))


@pytest.mark.parametrize(
    ("app_name", "url_name", "key"),
    [
        ("reports", "dashboard", "dashboard"),
        ("reports", "center", "reports"),
        ("reports", "stock", "reports"),
        ("catalog", "product_list", "products"),
        ("catalog", "product_detail", "products"),
        ("catalog", "category_update", "categories"),
        ("catalog", "supplier_delete", "suppliers"),
        ("inventory", "position", "position"),
        ("inventory", "initial", "position"),
        ("inventory", "purchase_create", "purchase_new"),
        ("inventory", "movement_detail", "movements"),
        ("inventory", "inventory_confirm", "inventories"),
        ("sales", "create", "sale_new"),
        ("sales", "edit", "sale_new"),
        ("sales", "drafts", "drafts"),
        ("sales", "detail", "sales"),
        ("sales", "cancel", "sales"),
        ("accounts", "preferences", "preferences"),
    ],
)
def test_active_navigation_maps_routes(app_name, url_name, key):
    active, label = active_navigation(request_for(app_name, url_name))
    assert active == key
    assert label


def test_active_navigation_ignores_unknown_routes():
    assert active_navigation(request_for("unknown", "nothing")) == ("", "")


ROUTES = [
    ("reports:dashboard", "Visão geral"),
    ("catalog:product_list", "Produtos"),
    ("catalog:category_list", "Categorias"),
    ("catalog:supplier_list", "Fornecedores"),
    ("inventory:position", "Posição de estoque"),
    ("inventory:purchase_list", "Compras"),
    ("inventory:purchase_create", "Nova compra"),
    ("inventory:stock_out", "Saídas"),
    ("inventory:adjust", "Ajustes"),
    ("inventory:movement_list", "Movimentações"),
    ("inventory:replenishment", "Reposição"),
    ("inventory:inventory_list", "Inventários"),
    ("sales:create", "Nova venda"),
    ("sales:drafts", "Rascunhos"),
    ("sales:history", "Histórico de vendas"),
    ("reports:center", "Relatórios"),
    ("accounts:preferences", "Aparência"),
]


@pytest.mark.parametrize(("route", "label"), ROUTES)
def test_sidebar_marks_exactly_one_current_item(client, django_user_model, route, label):
    user = django_user_model.objects.create_user(username="nav-owner")
    client.force_login(user)
    response = client.get(reverse(route))
    assert response.status_code == 200
    content = response.content.decode()
    assert content.count('aria-current="page"') == 1
    assert response.context["nav_active_label"] == label
    if route not in {"sales:create", "inventory:purchase_create"}:
        expected_link = "Início" if route == "reports:dashboard" else label
        assert f'aria-label="{expected_link}"' in content
