from unittest.mock import patch

import pytest


@pytest.mark.gate
def test_live(client):
    assert client.get("/health/live/").json() == {"status": "ok"}


@pytest.mark.django_db
def test_ready(client):
    assert client.get("/health/ready/").status_code == 200


@pytest.mark.gate
def test_ready_failure_is_sanitized(client):
    with patch(
        "apps.operations.views.connection.cursor", side_effect=RuntimeError("secret db password")
    ):
        response = client.get("/health/ready/")
    assert response.status_code == 503
    assert b"secret" not in response.content
