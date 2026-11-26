"""Browser harness opt-in is test-scoped and always restored."""

import os
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.gate


def test_browser_django_opt_in_covers_setup_and_teardown(monkeypatch):
    from conftest import pytest_runtest_protocol

    monkeypatch.delenv("DJANGO_ALLOW_ASYNC_UNSAFE", raising=False)
    item = SimpleNamespace(get_closest_marker=lambda name: object() if name == "e2e" else None)
    lifecycle = pytest_runtest_protocol(item, None)
    next(lifecycle)
    assert os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] == "true"
    with pytest.raises(StopIteration):
        lifecycle.send(True)
    assert "DJANGO_ALLOW_ASYNC_UNSAFE" not in os.environ


def test_nonbrowser_tests_do_not_enable_unsafe_orm(monkeypatch):
    from conftest import pytest_runtest_protocol

    monkeypatch.delenv("DJANGO_ALLOW_ASYNC_UNSAFE", raising=False)
    item = SimpleNamespace(get_closest_marker=lambda name: None)
    lifecycle = pytest_runtest_protocol(item, None)
    next(lifecycle)
    assert "DJANGO_ALLOW_ASYNC_UNSAFE" not in os.environ
    with pytest.raises(StopIteration):
        lifecycle.send(True)


def test_browser_opt_in_restores_preexisting_setting_on_error(monkeypatch):
    from conftest import pytest_runtest_protocol

    monkeypatch.setenv("DJANGO_ALLOW_ASYNC_UNSAFE", "original")
    item = SimpleNamespace(get_closest_marker=lambda name: object())
    lifecycle = pytest_runtest_protocol(item, None)
    next(lifecycle)
    with pytest.raises(RuntimeError, match="simulated test failure"):
        lifecycle.throw(RuntimeError("simulated test failure"))
    assert os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] == "original"
