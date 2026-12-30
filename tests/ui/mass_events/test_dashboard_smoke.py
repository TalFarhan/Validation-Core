import pytest

from reports.test_run_report import validation_step

@pytest.mark.sanity
def test_dashboard_updated_within_24_hours(dashboard):
    """Objective: The open Mass Events ArcGIS report is loaded and key content is visible.

    Preconditions / Active Filters: The Mass Events dashboard fixture has opened the report.

    Test Steps:
    1. Verify the ArcGIS report is ready: title, tabs, notice, date filter, indicators, legend, and map.
    2. If ArcGIS paints its own last-update text, require that timestamp to be within 24 hours.

    Expected Result: The dashboard loaded and key content is visible. A missing report fails. An ArcGIS last-update caption older than 24 hours fails.
    """
    with validation_step("Verify the ArcGIS Mass Events report is loaded and key content is visible"):
        dashboard.verify_freshness()
