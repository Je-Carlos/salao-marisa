import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "migrate.sh"

pytestmark = pytest.mark.gate


def run_script(tmp_path, env_text):
    (tmp_path / ".env").write_text(env_text)
    binary_dir = tmp_path / "bin"
    binary_dir.mkdir()
    docker = binary_dir / "docker"
    docker.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CALLS"\n')
    docker.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{binary_dir}:{os.environ['PATH']}",
        "CALLS": str(tmp_path / "calls"),
    }
    return subprocess.run(
        ["sh", str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        text=True,
        capture_output=True,
    )


def test_migrate_loads_env_and_passes_migrator_password(tmp_path):
    result = run_script(tmp_path, "POSTGRES_MIGRATOR_PASSWORD=test-only-value\n")
    assert result.returncode == 0, result.stderr
    calls = (tmp_path / "calls").read_text()
    assert "POSTGRES_PASSWORD=test-only-value" in calls
    assert "manage.py migrate --noinput" in calls
    assert "manage.py collectstatic --noinput" in calls


def test_migrate_fails_clearly_without_migrator_password(tmp_path):
    result = run_script(tmp_path, "")
    assert result.returncode != 0
    assert "POSTGRES_MIGRATOR_PASSWORD" in result.stderr
