import pytest

from reports.test_run_report import get_current_report, validation_step
from tests.ui.fleet_dashboard.dashboard_validation import (
    DISTRICT_KEYS,
    KPI_TYPES,
    assert_all_kpis_match_db,
    assert_kpi_matches_db,
    apply_filters,
    db_filter_kwargs,
)

@pytest.mark.data
@pytest.mark.regression
def test_dashboard_kpi_baseline_matches_db(dashboard, db_client):
    """Objective: Validates unfiltered KPI cards against the warehouse.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query the warehouse and compare all unfiltered KPI cards to the dashboard.

    Expected Result: All KPI cards match the unfiltered warehouse counts.
    """
    with validation_step("Query the warehouse and compare all KPIs to the dashboard"):
        assert_all_kpis_match_db(dashboard, db_client)

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("district_key", DISTRICT_KEYS)
@pytest.mark.parametrize("kpi_type", KPI_TYPES)
def test_district_kpi_matches_db(dashboard, filter_data, db_client, district_key, kpi_type):
    """Objective: Each district filter must align every KPI with the database.

    Preconditions / Active Filters: One district from filter_data applied on the dashboard.

    Test Steps:
    1. Select the district on the dashboard.
    2. Query the warehouse and compare the KPI to the dashboard for that district.

    Expected Result: UI KPI equals the warehouse count for the district and KPI type.
    """
    district = filter_data["districts"][district_key]
    with validation_step("Apply filters"):
        dashboard.select_district(district)
    with validation_step("Query the warehouse and compare the KPI to the dashboard"):
        assert_kpi_matches_db(dashboard, db_client, kpi_type, district=district)

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("kpi_type", KPI_TYPES)
def test_filtered_kpis_match_db_get_dashboard_kpis(dashboard, filter_data, db_client, kpi_type):
    """Objective: Filtered get_dashboard_kpis() must match UI for all KPI types.

    Preconditions / Active Filters: District מחוז דן and truck category applied on the dashboard.

    Test Steps:
    1. Apply dan district and truck category filters.
    2. Read the KPI from the UI and filtered get_dashboard_kpis() and compare.

    Expected Result: UI KPI equals get_dashboard_kpis()[kpi_type] for the active filters.
    """
    with validation_step("Apply filters"):
        resolved = apply_filters(dashboard, filter_data, district="dan", category="truck")
        db_filters = db_filter_kwargs(resolved)
        db_kpis = db_client.get_dashboard_kpis(**db_filters)
    with validation_step("Query the warehouse and compare the KPI to the dashboard"):
        ui_value = dashboard.get_kpi_value(kpi_type)
        db_value = db_kpis[kpi_type]
        report = get_current_report()
        if report is not None:
            report.log_assertion(
                label=f"KPI '{kpi_type}'",
                ui_value=ui_value,
                db_value=db_value,
                passed=ui_value == db_value,
                filters=db_filters,
            )
        assert ui_value == db_value