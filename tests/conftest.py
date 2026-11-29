"""Solvers that are not written yet show up as skipped, with the reason.

`pytest --no-pending` turns them into failures. Use it before a release.
"""

import pytest


def pytest_addoption(parser):
    parser.addoption("--no-pending", action="store_true", help="fail on unwritten solvers")


@pytest.hookimpl(hookwrapper=True)
def pytest_pyfunc_call(pyfuncitem):
    outcome = yield
    error = outcome.excinfo[1] if outcome.excinfo else None
    if isinstance(error, NotImplementedError):
        if not pyfuncitem.config.getoption("--no-pending"):
            outcome.force_exception(pytest.skip.Exception(f"pending {error}"))
