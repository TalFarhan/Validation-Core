"""Unit tests for the page-load budget. No browser."""

from pathlib import Path

from config.settings import settings
from reports.test_run_report import validation_step

_ROOT = Path(__file__).resolve().parents[2]


def _text(relative: str) -> str:
    return (_ROOT / relative).read_text(encoding="utf-8")


def test_load_budget_is_longer_than_the_action_budget():
    """Objective: Navigation may wait longer than a click.

    Preconditions / Active Filters: None

    Test Steps:
    1. Read LOAD_TIMEOUT_MS and the action timeout.
    2. Read the session navigation timeout and the chart reader.

    Expected Result: The load budget is 120000 ms and the chart reader does not use it.
    """
    with validation_step("LOAD_TIMEOUT_MS is 120000 and exceeds DEFAULT_TIMEOUT."):
        assert settings.LOAD_TIMEOUT_MS > settings.DEFAULT_TIMEOUT
        assert settings.LOAD_TIMEOUT_MS == 120000
        settings_text = _text("config/settings.py")
        assert '_env("DEFAULT_TIMEOUT", "15000")' in settings_text
        assert '_env("DASHBOARD_LOAD_SLA_MS", "30000")' in settings_text
        conftest = _text("tests/plugins/browser.py")
        assert "set_default_navigation_timeout(settings.LOAD_TIMEOUT_MS)" in conftest
        assert "set_default_timeout(settings.DEFAULT_TIMEOUT)" in conftest
        assert "LOAD_TIMEOUT" not in _text("core/components/visual_table.py")
