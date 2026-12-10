import pytest

from reports.test_run_report import validation_step

@pytest.mark.sanity
def test_dashboard_updated_within_24_hours(dashboard):
    """Objective: Last-refresh caption on the open Life Saving Guidelines report must be within 24 hours.

    Preconditions / Active Filters: The Life Saving Guidelines dashboard fixture has opened the report.

    Test Steps:
    1. Verify dashboard freshness via the last-refresh caption.

    Expected Result: verify_freshness passes without assertion failure.
    """
    with validation_step("Verify the last-refresh caption is within 24 hours"):
        dashboard.verify_freshness()