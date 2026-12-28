import pytest

from db.clients.alerts_analysis import AlertsDBRunner
from tests.ui.alerts_analysis.conftest import dashboard  # noqa: F401


@pytest.fixture(scope="session")
def alerts_db():
    """Read-only Alerts DB runner for UI-to-DB parity validation."""
    return AlertsDBRunner()
