"""Track human activity separately from background polling."""

from time import time as timestamp

from django.contrib.auth import logout


class InactivityMiddleware:
    timeout = 8 * 60 * 60

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            now = timestamp()
            previous = request.session.get("last_human_activity", now)
            if now - previous >= self.timeout:
                logout(request)
            elif request.headers.get(
                "X-Marisa-Activity"
            ) != "passive" and not request.path.startswith(("/static/", "/health/")):
                request.session["last_human_activity"] = now
        return self.get_response(request)
