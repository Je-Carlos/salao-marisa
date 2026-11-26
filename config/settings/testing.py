import os

os.environ.setdefault(
    "DJANGO_SECRET_KEY", "test-only-nonproduction-key-not-for-use-in-production-12345"
)
from .base import *  # noqa: E402,F403

DATABASES["default"]["CONN_MAX_AGE"] = 0  # noqa: F405
