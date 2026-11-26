from pathlib import Path

import pytest


@pytest.mark.gate
def test_runtime_services_do_not_receive_admin_secrets():
    compose = Path("compose.yaml").read_text()
    for service, next_service in (("app", "proxy"), ("backup", None)):
        section = compose.split(f"\n  {service}:\n", 1)[1]
        section = (
            section.split(f"\n  {next_service}:\n", 1)[0]
            if next_service
            else section.split("\nnetworks:", 1)[0]
        )
        assert "env_file:" not in section
        assert "POSTGRES_ADMIN_PASSWORD" not in section
        assert "POSTGRES_MIGRATOR_PASSWORD" not in section
