from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from apps.accounts.context_processors import preferences
from apps.accounts.forms import PreferencesForm
from apps.accounts.middleware import InactivityMiddleware

pytestmark = pytest.mark.gate


def request(last=100, *, passive=False, path="/"):
    return SimpleNamespace(
        user=SimpleNamespace(is_authenticated=True),
        session={"last_human_activity": last},
        headers={"X-Marisa-Activity": "passive"} if passive else {},
        path=path,
    )


def test_exact_inactivity_boundary_expires_before_view():
    req = request()
    view = Mock(return_value="response")
    with (
        patch("apps.accounts.middleware.timestamp", return_value=28900),
        patch("apps.accounts.middleware.logout") as logout,
    ):
        assert InactivityMiddleware(view)(req) == "response"
    logout.assert_called_once_with(req)
    view.assert_called_once_with(req)


def test_activity_renews_only_before_deadline():
    req = request()
    with patch("apps.accounts.middleware.timestamp", return_value=28899):
        InactivityMiddleware(lambda _: None)(req)
    assert req.session["last_human_activity"] == 28899


@pytest.mark.parametrize(
    "path,passive", [("/", True), ("/static/app.js", False), ("/health/", False)]
)
def test_background_requests_never_extend_activity(path, passive):
    req = request(path=path, passive=passive)
    with patch("apps.accounts.middleware.timestamp", return_value=200):
        InactivityMiddleware(lambda _: None)(req)
    assert req.session["last_human_activity"] == 100


def test_preferences_filter_untrusted_stored_options():
    req = SimpleNamespace(
        user=SimpleNamespace(
            is_authenticated=True,
            preferences={"theme": "<script>", "density": "unbounded", "sidebar_collapsed": "true"},
        )
    )
    assert preferences(req)["visual_preferences"] == {
        "theme": "auto",
        "density": "comfortable",
        "cost_display": "rounded",
        "sidebar_collapsed": False,
    }


def test_preferences_allow_only_known_fields_and_values():
    assert not PreferencesForm({"theme": "other", "density": "compact"}).is_valid()
    form = PreferencesForm({"theme": "dark", "density": "compact", "admin": "true"})
    assert form.is_valid()
    assert set(form.cleaned_data) == {"theme", "density", "cost_display", "sidebar_collapsed"}


def test_layout_uses_local_assets_and_authenticated_preferences():
    from django.template.loader import render_to_string
    from django.test import RequestFactory

    req = RequestFactory().get("/")
    req.user = SimpleNamespace(
        is_authenticated=True,
        preferences={"theme": "dark"},
        username="owner",
        get_short_name=lambda: "Marisa",
    )
    html = render_to_string("accounts/home.html", request=req)
    assert 'data-theme-preference="dark"' in html
    assert '<script src="/static/js/theme.js"></script>' in html
    assert html.index("/static/js/theme.js") < html.index("/static/vendor/bootstrap.min.css")
    assert "https://" not in html and "http://" not in html
    assert 'aria-label="Produtos"' in html
    assert 'href="#main-content"' in html
    assert "Tudo começa com organização." in html


def test_preference_save_accepts_lazy_authenticated_user():
    from django.test import RequestFactory
    from django.utils.functional import SimpleLazyObject

    from apps.accounts import views

    req = RequestFactory().post(
        "/configuracoes/preferencias/", {"theme": "dark", "density": "compact"}
    )
    req.user = SimpleLazyObject(
        lambda: SimpleNamespace(pk=7, is_authenticated=True, preferences={})
    )
    stored_user = SimpleNamespace(pk=7, preferences={"unrelated": "preserved"}, save=Mock())
    model = Mock()
    model.objects.select_for_update.return_value.get.return_value = stored_user
    with (
        patch("apps.accounts.views.get_user_model", create=True, return_value=model),
        patch("apps.accounts.views.transaction.atomic"),
        patch("apps.accounts.views.audit_event"),
        patch("apps.accounts.views.messages.success"),
    ):
        response = views.preferences(req)
    assert response.status_code == 302
    assert stored_user.preferences == {
        "unrelated": "preserved",
        "theme": "dark",
        "density": "compact",
        "sidebar_collapsed": False,
    }
    stored_user.save.assert_called_once_with(update_fields=["preferences"])
    model.objects.select_for_update.return_value.get.assert_called_once_with(pk=7)
