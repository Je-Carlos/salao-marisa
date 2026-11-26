from io import StringIO
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError


@pytest.mark.gate
def test_bootstrap_requires_matching_passwords():
    with patch("getpass.getpass", side_effect=["UniqueStrongPassword912!", "different"]):
        with pytest.raises(CommandError, match="não coincidem"):
            call_command("bootstrap_owner", "marisa", stdout=StringIO())


@pytest.mark.django_db
def test_bootstrap_creates_hashed_password_and_refuses_second_owner():
    password = "UniqueStrongPassword912!"
    with patch("getpass.getpass", return_value=password):
        call_command("bootstrap_owner", "marisa", stdout=StringIO())
    user = get_user_model().objects.get(username="marisa")
    assert user.check_password(password)
    assert user.password != password
    assert user.is_superuser and user.is_staff
    from apps.audit.models import AuditLog

    assert AuditLog.objects.filter(
        action="auth.owner_bootstrapped", entity_id=str(user.pk)
    ).exists()
    with patch("getpass.getpass", return_value=password):
        with pytest.raises(CommandError, match="já existe"):
            call_command("bootstrap_owner", "other", stdout=StringIO())
    assert get_user_model().objects.count() == 1
