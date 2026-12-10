import json
from pathlib import Path

import pytest

from reports.test_run_report import get_current_report, validation_step
from tests.ui.fleet_dashboard.dashboard_validation import (
    KPI_TYPES,
    assert_all_kpis_match_db,
    apply_filters,
    db_filter_kwargs,
)

MATRIX_PATH = Path(__file__).resolve().parents[2] / "data" / "fleet" / "filter_matrix.json"

def _load_matrix():
    with open(MATRIX_PATH, encoding="utf-8") as file:
        return json.load(file)

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("filter_combo", _load_matrix()["single_filters"], ids=str)
def test_single_filter_all_kpis_match_db(dashboard, filter_data, db_client, filter_combo):
    """Objective: Every single-filter scenario must keep all KPI cards aligned with the DB.

    Preconditions / Active Filters: Filter combination from filter_matrix.json single_filters.

    Test Steps:
    1. Apply the single filter from the matrix.
    2. Query the warehouse and compare all KPI cards under the active filters.

    Expected Result: All KPI cards match the warehouse for the applied filter.
    """
    with validation_step("Apply filters"):
        resolved = apply_filters(dashboard, filter_data, **filter_combo)
    with validation_step("Query the warehouse and compare all KPIs to the dashboard"):
        assert_all_kpis_match_db(dashboard, db_client, **db_filter_kwargs(resolved))

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("filter_combo", _load_matrix()["combined_filters"], ids=str)
def test_combined_filter_all_kpis_match_db(dashboard, filter_data, db_client, filter_combo):
    """Objective: Multi-filter combinations must keep all KPI cards aligned with the DB.

    Preconditions / Active Filters: Filter combination from filter_matrix.json combined_filters.

    Test Steps:
    1. Apply the combined filters from the matrix.
    2. Query the warehouse and compare all KPI cards under the active filters.

    Expected Result: All KPI cards match the warehouse for the applied filter combination.
    """
    with validation_step("Apply filters"):
        resolved = apply_filters(dashboard, filter_data, **filter_combo)
    with validation_step("Query the warehouse and compare all KPIs to the dashboard"):
        assert_all_kpis_match_db(dashboard, db_client, **db_filter_kwargs(resolved))

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("kpi_type", KPI_TYPES)
def test_north_truck_transport_center_matches_db(
    dashboard, filter_data, db_client, kpi_type
):
    """Objective: North + truck + transport center slice must match DB for every KPI.

    Preconditions / Active Filters: North district, truck category, and transport_center
    source applied on the dashboard.

    Test Steps:
    1. Apply north, truck, and transport_center filters.
    2. Read the KPI from the UI and warehouse and compare with report logging.

    Expected Result: UI KPI equals the warehouse count for the KPI type under the slice.
    """
    with validation_step("Apply filters"):
        resolved = apply_filters(
            dashboard,
            filter_data,
            district="north",
            category="truck",
            source="transport_center",
        )
        db_filters = db_filter_kwargs(resolved)
    with validation_step("Query the warehouse and compare the KPI to the dashboard"):
        ui_value = dashboard.get_kpi_value(kpi_type)
        db_value = db_client.count_vehicles(kpi_type=kpi_type, **db_filters)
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

@pytest.mark.data
@pytest.mark.regression
def test_south_sub_unit_matches_db(dashboard, filter_data, db_client):
    """Objective: South district with its SubUnit must match DB baseline KPIs.

    Preconditions / Active Filters: South district and south SubUnit applied on the dashboard.

    Test Steps:
    1. Apply south district and south SubUnit filters.
    2. Query the warehouse and compare all KPI cards under the active filters.

    Expected Result: All KPI cards match the warehouse for the south SubUnit slice.
    """
    with validation_step("Apply filters"):
        resolved = apply_filters(
            dashboard,
            filter_data,
            district="south",
            sub_unit="south",
        )
    with validation_step("Query the warehouse and compare all KPIs to the dashboard"):
        assert_all_kpis_match_db(dashboard, db_client, **db_filter_kwargs(resolved))