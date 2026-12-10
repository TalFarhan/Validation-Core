"""Unit tests for Layer 0 freshness stdout (pytest-html Captured Stdout)."""

from datetime import datetime, timedelta

from core.portal.page import ReportShell
from reports.test_run_report import validation_step


def test_verify_freshness_prints_extracted_date_to_stdout(capsys, monkeypatch):
    """Objective: Verify freshness prints extracted date to stdout.

Preconditions / Active Filters: None

Test Steps:
1. Call verify_freshness on the stubbed ReportShell.

Expected Result: f"---> EXTRACTED DASHBOARD DATE: {stamp} <---" in out.
"""
    with validation_step('f"---> EXTRACTED DASHBOARD DATE: {stamp} <---" in out.'):
        shell = ReportShell.__new__(ReportShell)
        stamp = (datetime.now() - timedelta(hours=1)).strftime("%d/%m/%Y %H:%M")
        monkeypatch.setattr(shell, "_wait_for_dashboard_iframe", lambda: True)
        monkeypatch.setattr(
            shell,
            "_last_refresh_caption_text",
            lambda: f"הדשבורד עודכן לאחרונה ב: {stamp}",
        )

        shell.verify_freshness()

        out = capsys.readouterr().out
        assert f"---> EXTRACTED DASHBOARD DATE: {stamp} <---" in out
