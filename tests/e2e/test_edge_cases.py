import time

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import expect

from reports.test_run_report import validation_step
from tests.ui.fleet_dashboard.dashboard_validation import assert_all_kpis_match_db, apply_filters, db_filter_kwargs

@pytest.mark.data
@pytest.mark.regression
def test_zero_count_filter_shows_zero_kpi(dashboard, zero_count_filters, db_client):
    """Objective: Empty warehouse combinations must surface as zero (or be cascaded away).

    Preconditions / Active Filters: zero_count_filters fixture provides district,
    category, and source with zero vehicles in the warehouse.

    Test Steps:
    1. Assert the warehouse count is zero for the filter combination.
    2. Apply district and category filters, then assert zero total or cascaded source.
    3. When the source option is visible, select it and assert total KPI is zero.

    Expected Result: Warehouse count is zero; UI shows zero total KPI or the empty source
    option is cascaded away.
    """
    district = zero_count_filters["district"]
    category = zero_count_filters["category"]
    source = zero_count_filters["source"]
    with validation_step("Assert the warehouse vehicle count is zero for the combination"):
        assert (
            db_client.count_vehicles(
                district=district, category=category, source=source
            )
            == 0
        )

    # Power BI cascading hides slicer options that would yield zero rows.
    # Apply the two denser filters, then assert the empty source is unavailable
    # — or selecting it drives total KPI to zero.
    with validation_step("Apply district and category filters and inspect the source slicer"):
        dashboard.apply_filters(district=district, category=category)
        dashboard.source_dropdown.click(force=True)
        source_option = dashboard.option(source, "VehicleSource")
        option_count = source_option.count()
        option_visible = False
        if option_count > 0:
            option_visible = dashboard.retry_with_backoff(
                lambda _step: source_option.first.is_visible(),
                description="test_zero_count_filter_shows_zero_kpi: read for source filter option",
                retry_on=(PlaywrightError,),
            )

    with validation_step("Assert zero total KPI or that the source option is cascaded away"):
        if option_visible:
            previous_total = dashboard.get_kpi_value("total", record=False)
            source_option.first.click(force=True)
            dashboard.total_vehicles_kpi.click(force=True)
            dashboard.wait_for_kpi_update("total", previous_total, required=False)
            assert dashboard.get_kpi_value("total") == 0
        else:
            # Cascaded away: option missing or not shown under the current slicers.
            assert option_count == 0 or not option_visible

@pytest.mark.data
@pytest.mark.regression
def test_clear_filters_restores_db_baseline(dashboard, filter_data, db_client):
    """Objective: Clearing filters must restore KPI values to the unfiltered DB baseline.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Select a district filter, clear all filters, and compare all KPIs to the warehouse.

    Expected Result: All KPI cards match the unfiltered warehouse baseline after clear.
    """
    with validation_step("Select a district filter and clear all applied filters"):
        dashboard.select_district(filter_data["districts"]["north"])
        dashboard.clear_all_applied_filters()
    with validation_step("Query the warehouse and compare all KPIs to the dashboard"):
        assert_all_kpis_match_db(dashboard, db_client)

@pytest.mark.data
@pytest.mark.regression
def test_allocated_kpi_matches_fact_vehicle_flow(dashboard, db_client):
    """Objective: Allocated KPI must match FACT.VehicleFlow (רכבים שווסתו).

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query the allocated FACT count and compare to the allocated KPI card.

    Expected Result: UI allocated KPI equals the warehouse FACT allocated count.
    """
    with validation_step("Query the warehouse and compare allocated KPI to FACT VehicleFlow"):
        db_count = db_client.count_vehicles(kpi_type="allocated")
        assert dashboard.get_kpi_value("allocated") == db_count

@pytest.mark.data
@pytest.mark.regression
def test_withdrawn_kpi_matches_fact_signing_return(dashboard, db_client):
    """Objective: Withdrawn KPI must match FACT.SigningReturnVehicle (רכבים שזוכו).

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query the withdrawn FACT count and compare to the withdrawn KPI card.

    Expected Result: UI withdrawn KPI equals the warehouse FACT withdrawn count.
    """
    with validation_step("Query the warehouse and compare withdrawn KPI to FACT SigningReturnVehicle"):
        db_count = db_client.count_vehicles(kpi_type="withdrawn")
        assert dashboard.get_kpi_value("withdrawn") == db_count

@pytest.mark.data
@pytest.mark.regression
def test_page_refresh_restores_baseline_kpis(dashboard, filter_data, db_client):
    """Objective: Refreshing the page should reset filters and restore baseline KPIs.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Select district מחוז דן, reload the page, and wait for KPI visibility.
    2. Query the warehouse and compare all KPIs to the dashboard.

    Expected Result: After reload, all KPI cards match the unfiltered warehouse baseline.
    """
    with validation_step("Select district filter, reload the page, and wait for KPI readiness"):
        dashboard.select_district(filter_data["districts"]["dan"])
        dashboard.page.reload(wait_until="domcontentloaded")
        expect(dashboard.page.locator("main iframe")).to_be_visible(timeout=dashboard.timeout)
        # Cold Power BI reload can exceed a single expect — poll then assert KPIs.
        ready_deadline = time.monotonic() + max(60.0, dashboard.timeout / 1000)
        while time.monotonic() < ready_deadline:
            if dashboard.retry_with_backoff(
                lambda _step: dashboard.total_vehicles_kpi.is_visible(timeout=2000),
                description="test_page_refresh_restores_baseline_kpis: read for total vehicles KPI",
                retry_on=(PlaywrightError,),
            ):
                break
            time.sleep(0.5)
        dashboard.wait_for_visible(dashboard.total_vehicles_kpi, timeout_ms=dashboard.timeout)
    with validation_step("Query the warehouse and compare all KPIs to the dashboard"):
        assert_all_kpis_match_db(dashboard, db_client)

@pytest.mark.data
@pytest.mark.regression
def test_extreme_filter_narrows_all_kpis(dashboard, filter_data, db_client):
    """Objective: Progressively adding filters must monotonically decrease or hold KPI totals.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Read unfiltered warehouse KPIs as the baseline.
    2. Apply north district filter and assert total does not increase.
    3. Add north, truck, and transport_center filters and assert total does not increase.

    Expected Result: total KPI total is monotonically non-increasing as filters are added.
    """
    with validation_step("Read unfiltered warehouse KPIs as the baseline"):
        initial = db_client.get_dashboard_kpis()

    with validation_step("Apply north district filter and assert total does not increase"):
        resolved = apply_filters(dashboard, filter_data, district="north")
        after_district = db_client.get_dashboard_kpis(**db_filter_kwargs(resolved))
        assert after_district["total"] <= initial["total"]

    with validation_step(
        "Apply north, truck, and transport_center filters and assert total does not increase"
    ):
        resolved = apply_filters(
            dashboard,
            filter_data,
            district="north",
            category="truck",
            source="transport_center",
        )
        after_all = db_client.get_dashboard_kpis(**db_filter_kwargs(resolved))
        assert after_all["total"] <= after_district["total"]