from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner():
    return get_user_model().objects.create_user(
        username="marisa", password="a-strong-test-password-981"
    )


def test_login_logout_requires_post_and_authentication(client, owner):
    assert client.get("/").status_code == 302
    assert (
        client.post(
            reverse("accounts:login"), {"username": owner.username, "password": "wrong"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            reverse("accounts:login"),
            {"username": owner.username, "password": "a-strong-test-password-981"},
        ).status_code
        == 302
    )
    assert client.get("/").status_code == 200
    assert client.get(reverse("accounts:logout")).status_code == 405
    assert client.post(reverse("accounts:logout")).status_code == 302
    assert client.get("/").status_code == 302


def test_login_rejects_missing_csrf(owner):
    browser = Client(enforce_csrf_checks=True)
    assert (
        browser.post(
            reverse("accounts:login"),
            {"username": owner.username, "password": "a-strong-test-password-981"},
        ).status_code
        == 403
    )


def test_inactivity_expiration_and_independent_sessions(client, owner):
    other = Client()
    client.force_login(owner)
    other.force_login(owner)
    with patch("apps.accounts.middleware.timestamp", return_value=100):
        assert client.get("/").status_code == 200
    with patch("apps.accounts.middleware.timestamp", return_value=28900):
        assert client.get("/").status_code == 302
        assert other.get("/").status_code == 200


def test_passive_polling_does_not_extend_session(client, owner):
    client.force_login(owner)
    with patch("apps.accounts.middleware.timestamp", return_value=100):
        client.get("/")
    with patch("apps.accounts.middleware.timestamp", return_value=200):
        client.get("/", HTTP_X_MARISA_ACTIVITY="passive")
    assert client.session["last_human_activity"] == 100


def test_preferences_persist_and_reject_unknown_values(client, owner):
    client.force_login(owner)
    url = reverse("accounts:preferences")
    assert (
        client.post(
            url,
            {
                "theme": "dark",
                "density": "compact",
                "cost_display": "full",
                "sidebar_collapsed": "on",
            },
        ).status_code
        == 302
    )
    owner.refresh_from_db()
    assert owner.preferences["theme"] == "dark"
    assert owner.preferences["cost_display"] == "full"
    assert owner.preferences["sidebar_collapsed"] is True
    assert client.post(url, {"theme": "invalid", "density": "compact"}).status_code == 200
    owner.refresh_from_db()
    assert owner.preferences["theme"] == "dark"


def test_reset_invalidates_existing_session(client, owner, monkeypatch):
    from django.core.management import call_command

    client.force_login(owner)
    monkeypatch.setattr(
        "apps.accounts.management.commands.reset_owner_password.getpass.getpass",
        lambda _: "another-strong-password-832!",
    )
    call_command("reset_owner_password", owner.username)
    assert client.get("/").status_code == 302


def test_login_rate_limited_after_five_failures(client, owner):
    url = reverse("accounts:login")
    for _ in range(5):
        client.post(url, {"username": owner.username, "password": "wrong"})
    assert (
        client.post(
            url, {"username": owner.username, "password": "a-strong-test-password-981"}
        ).status_code
        == 429
    )


def test_cost_precision_defaults_to_rounded_and_respects_full(client, owner):
    client.force_login(owner)
    response = client.get(reverse("accounts:preferences"))
    assert response.context["cost_precision"] == 2
    owner.preferences = {"cost_display": "full"}
    owner.save(update_fields=["preferences"])
    response = client.get(reverse("accounts:preferences"))
    assert response.context["cost_precision"] == 6
