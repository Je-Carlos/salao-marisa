"""Sidebar collapse persistence and safe redirect behavior."""

import pytest
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


def make_user(django_user_model, **preferences):
    return django_user_model.objects.create_user(
        username="sidebar-owner",
        preferences=preferences or {"theme": "dark", "density": "compact"},
    )


def test_toggle_persists_and_redirects(client, django_user_model):
    user = make_user(django_user_model)
    client.force_login(user)
    url = reverse("accounts:sidebar_toggle")
    response = client.post(url, {"next": reverse("reports:dashboard")})
    assert response.status_code == 302
    assert response.url == reverse("reports:dashboard")
    user.refresh_from_db()
    assert user.preferences == {
        "theme": "dark",
        "density": "compact",
        "sidebar_collapsed": True,
    }
    response = client.post(url, {"next": reverse("reports:dashboard")})
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.preferences["sidebar_collapsed"] is False


def test_toggle_rejects_external_next(client, django_user_model):
    user = make_user(django_user_model)
    client.force_login(user)
    response = client.post(
        reverse("accounts:sidebar_toggle"),
        {"next": "https://evil.example/phishing"},
    )
    assert response.status_code == 302
    assert response.url == reverse("reports:dashboard")


def test_toggle_returns_json_for_fetch(client, django_user_model):
    user = make_user(django_user_model)
    client.force_login(user)
    response = client.post(
        reverse("accounts:sidebar_toggle"),
        {"next": "/produtos/"},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )
    assert response.status_code == 200
    assert response.json() == {"collapsed": True}
    assert response["Content-Type"].startswith("application/json")


def test_toggle_requires_post_and_authentication(client, django_user_model):
    url = reverse("accounts:sidebar_toggle")
    user = make_user(django_user_model)
    client.force_login(user)
    assert client.get(url).status_code == 405
    anonymous = Client()
    response = anonymous.post(url)
    assert response.status_code == 302
    assert reverse("accounts:login") in response.url
