from time import time as timestamp

from django.contrib import messages
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .context_processors import DEFAULT_PREFERENCES
from .forms import OwnerAuthenticationForm, PreferencesForm


def audit_event(actor, action):
    from apps.audit.services import record_event

    record_event(actor=actor, action=action, entity_type="user", entity_id=str(actor.pk))


class OwnerLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = OwnerAuthenticationForm
    redirect_authenticated_user = True
    next_page = "/"

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session["last_human_activity"] = timestamp()
        audit_event(self.request.user, "auth.login")
        return response

    def form_invalid(self, form):
        from apps.audit.services import record_event

        record_event(action="auth.login_failed", entity_type="user")
        return super().form_invalid(form)


@login_required
@require_POST
def sign_out(request):
    audit_event(request.user, "auth.logout")
    logout(request)
    return redirect("accounts:login")


def lockout(request, credentials=None, *args, **kwargs):
    return render(request, "accounts/locked.html", status=429)


@login_required
def home(request):
    return render(request, "accounts/home.html")


@login_required
@require_POST
def toggle_sidebar(request):
    next_url = request.POST.get("next") or reverse("reports:dashboard")
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("reports:dashboard")
    with transaction.atomic():
        user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
        preferences = dict(user.preferences) if isinstance(user.preferences, dict) else {}
        preferences["sidebar_collapsed"] = not preferences.get("sidebar_collapsed", False)
        user.preferences = preferences
        user.save(update_fields=["preferences"])
        audit_event(user, "preferences.sidebar_toggled")
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"collapsed": preferences["sidebar_collapsed"]})
    return redirect(next_url)


@login_required
def preferences(request):
    initial = DEFAULT_PREFERENCES | (request.user.preferences or {})
    form = PreferencesForm(request.POST if request.method == "POST" else None, initial=initial)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
            cleaned = dict(form.cleaned_data)
            if not cleaned.get("cost_display"):
                cleaned.pop("cost_display", None)
            user.preferences = (user.preferences or {}) | cleaned
            user.save(update_fields=["preferences"])
            audit_event(user, "preferences.updated")
        messages.success(request, "Preferências salvas.")
        return redirect("accounts:preferences")
    return render(request, "accounts/preferences.html", {"form": form})
