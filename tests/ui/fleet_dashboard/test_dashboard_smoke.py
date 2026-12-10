import pytest
from playwright.sync_api import expect

from config.settings import settings
from reports.test_run_report import validation_step
from tests.ui.fleet_dashboard.dashboard_validation import KPI_TYPES

@pytest.mark.sanity
def test_dashboard_loads_within_sla(dashboard):
    """Objective: Authenticated reload must show the total KPI within the load SLA (default 5s).

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report.

    Test Steps:
    1. Reload the dashboard, measure ready time, and assert the total KPI is non-negative.

    Expected Result: Elapsed load time is at most DASHBOARD_LOAD_SLA_MS and total KPI is >= 0.
    """
    with validation_step("Reload the dashboard and assert load time and total KPI"):
        elapsed_ms = dashboard.reload_and_measure_ready_ms()
        assert elapsed_ms <= settings.DASHBOARD_LOAD_SLA_MS, (
            f"Dashboard load took {elapsed_ms}ms; "
            f"SLA is {settings.DASHBOARD_LOAD_SLA_MS}ms "
            f"(set DASHBOARD_LOAD_SLA_MS to override)"
        )
        assert dashboard.get_kpi_value("total") >= 0

@pytest.mark.sanity
def test_dashboard_loads_all_kpi_cards(dashboard):
    """Objective: All KPI cards must load with non-negative values.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report.

    Test Steps:
    1. Read each KPI card value and assert it is non-negative.

    Expected Result: Every KPI type in KPI_TYPES reports a value >= 0.
    """
    with validation_step("Read each KPI card and assert non-negative values"):
        for kpi_type in KPI_TYPES:
            assert dashboard.get_kpi_value(kpi_type) >= 0

@pytest.mark.sanity
def test_iframe_and_filters_visible(dashboard):
    """Objective: Core iframe and slicers must be visible on load.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report.

    Test Steps:
    1. Assert the main iframe and each filter control is visible.

    Expected Result: The iframe, district, sub-unit, source, category dropdowns, and clear-filters button are visible.
    """
    with validation_step("Assert the iframe and filter controls are visible"):
        expect(dashboard.page.locator("main iframe")).to_be_visible(timeout=dashboard.timeout)
        expect(dashboard.district_dropdown).to_be_visible()
        expect(dashboard.sub_unit_dropdown).to_be_visible()
        expect(dashboard.source_dropdown).to_be_visible()
        expect(dashboard.category_dropdown).to_be_visible()
        expect(dashboard.clear_filters_btn).to_be_visible()

@pytest.mark.sanity
def test_all_charts_visible_on_load(dashboard):
    """Objective: All chart sections must render on initial load.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report.

    Test Steps:
    1. Assert each chart section is visible.

    Expected Result: Source, unit, category, and withdrawal charts are visible.
    """
    with validation_step("Assert each chart section is visible on load"):
        for chart_key in ("source", "unit", "category", "withdrawal"):
            dashboard.assert_chart_visible(chart_key)

@pytest.mark.sanity
def test_vehicle_table_visible_on_load(dashboard):
    """Objective: The vehicle table must be visible on initial load.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report.

    Test Steps:
    1. Assert the vehicle table is visible.

    Expected Result: dashboard.vehicle_table is visible within the dashboard timeout.
    """
    with validation_step("Assert the vehicle table is visible on load"):
        expect(dashboard.vehicle_table).to_be_visible(timeout=dashboard.timeout)

@pytest.mark.sanity
def test_dashboard_updated_within_24_hours(dashboard):
    """Objective: Last-refresh caption on the open report must be within 24 hours.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report.

    Test Steps:
    1. Verify dashboard freshness via the last-refresh caption.

    Expected Result: verify_freshness passes without assertion failure.
    """
    with validation_step("Verify the last-refresh caption is within 24 hours"):
        dashboard.verify_freshness()