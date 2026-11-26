"""Project test harness; never imported by the application.

Sync Playwright owns an asyncio loop on the pytest main thread. Django's
async guard therefore rejects synchronous database setup, test seeding and
teardown, although browser tests themselves execute serially. Opt in only
for the lifetime of e2e-marked pytest items. Each live-server thread keeps its
own database connection. Run browser and non-browser lanes separately.
"""

import pytest


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_protocol(item, nextitem):
    if item.get_closest_marker("e2e"):
        with pytest.MonkeyPatch.context() as environment:
            environment.setenv("DJANGO_ALLOW_ASYNC_UNSAFE", "true")
            return (yield)
    return (yield)
