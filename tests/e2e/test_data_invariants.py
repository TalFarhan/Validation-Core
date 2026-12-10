import pytest

from reports.test_run_report import validation_step

@pytest.mark.data
@pytest.mark.regression
def test_db_in_use_not_exceeds_total(db_client):
    """Objective: In-use vehicles are a subset of received vehicles on DIM.

    Preconditions / Active Filters: None (warehouse query only).

    Test Steps:
    1. Query dashboard KPIs and assert in_use does not exceed total.

    Expected Result: Warehouse in_use is less than or equal to total.
    """
    with validation_step("Query dashboard KPIs and assert in_use does not exceed total"):
        kpis = db_client.get_dashboard_kpis()
        assert kpis["in_use"] <= kpis["total"]

@pytest.mark.data
@pytest.mark.regression
def test_ui_in_use_not_exceeds_total(dashboard):
    """Objective: In-use KPI cannot exceed total received on the dashboard.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Read in_use and total KPI values and assert in_use does not exceed total.

    Expected Result: UI in_use KPI is less than or equal to total KPI.
    """
    with validation_step("Read in_use and total KPIs and assert in_use does not exceed total"):
        assert dashboard.get_kpi_value("in_use") <= dashboard.get_kpi_value("total")

@pytest.mark.data
@pytest.mark.regression
def test_db_withdrawn_comes_from_fact_table(db_client):
    """Objective: Withdrawn KPI counts rows in FACT.SigningReturnVehicle (not DIM IsActive=0).

    Preconditions / Active Filters: None (warehouse query only).

    Test Steps:
    1. Query dashboard KPIs and compare withdrawn to the FACT withdrawn count.

    Expected Result: withdrawn KPI matches count_vehicles(withdrawn) and is non-negative.
    """
    with validation_step("Query dashboard KPIs and compare withdrawn to the FACT count"):
        kpis = db_client.get_dashboard_kpis()
        assert kpis["withdrawn"] == db_client.count_vehicles(kpi_type="withdrawn")
        assert kpis["withdrawn"] >= 0

@pytest.mark.data
@pytest.mark.regression
def test_db_allocated_comes_from_fact_table(db_client):
    """Objective: Allocated KPI counts rows in FACT.VehicleFlow.

    Preconditions / Active Filters: None (warehouse query only).

    Test Steps:
    1. Query dashboard KPIs and compare allocated to the FACT allocated count.

    Expected Result: allocated KPI matches count_vehicles(allocated) and is non-negative.
    """
    with validation_step("Query dashboard KPIs and compare allocated to the FACT count"):
        kpis = db_client.get_dashboard_kpis()
        assert kpis["allocated"] == db_client.count_vehicles(kpi_type="allocated")
        assert kpis["allocated"] >= 0

@pytest.mark.data
@pytest.mark.regression
def test_db_source_breakdown_sums_to_in_use(db_client):
    """Objective: Source chart segments must sum to the in-use total.

    Preconditions / Active Filters: None (warehouse query only).

    Test Steps:
    1. Query source breakdown and skip when empty, then assert the sum equals in_use.

    Expected Result: Sum of source segments equals the in-use vehicle count; empty
    grouping skips the test.
    """
    with validation_step("Query source breakdown and assert segments sum to in_use"):
        by_source = db_client.count_by_source()
        if not by_source:
            pytest.skip("No in-use vehicles grouped by source")
        assert sum(by_source.values()) == db_client.count_vehicles(kpi_type="in_use")

@pytest.mark.data
@pytest.mark.regression
def test_db_unit_breakdown_sums_to_in_use(db_client):
    """Objective: Unit chart segments must sum to the in-use total.

    Preconditions / Active Filters: None (warehouse query only).

    Test Steps:
    1. Query unit breakdown and skip when empty, then assert the sum equals in_use.

    Expected Result: Sum of unit segments equals the in-use vehicle count; empty
    grouping skips the test.
    """
    with validation_step("Query unit breakdown and assert segments sum to in_use"):
        by_unit = db_client.count_by_unit()
        if not by_unit:
            pytest.skip("No in-use vehicles grouped by unit")
        assert sum(by_unit.values()) == db_client.count_vehicles(kpi_type="in_use")

@pytest.mark.data
@pytest.mark.regression
def test_db_category_breakdown_sums_to_total(db_client):
    """Objective: Category chart segments must sum to the total vehicle count.

    Preconditions / Active Filters: None (warehouse query only).

    Test Steps:
    1. Query category breakdown and skip when empty, then assert the sum equals total.

    Expected Result: Sum of category segments equals the total vehicle count; empty
    grouping skips the test.
    """
    with validation_step("Query category breakdown and assert segments sum to total"):
        by_category = db_client.count_by_category()
        if not by_category:
            pytest.skip("No vehicles grouped by category")
        assert sum(by_category.values()) == db_client.count_vehicles(kpi_type="total")

@pytest.mark.data
@pytest.mark.regression
def test_db_withdrawal_reason_breakdown_sums_to_withdrawn(db_client):
    """Objective: Withdrawal-reason segments must sum to the withdrawn FACT total.

    Preconditions / Active Filters: None (warehouse query only).

    Test Steps:
    1. Query withdrawal reasons and skip when empty, then assert the sum equals withdrawn.

    Expected Result: Sum of TransferReason segments equals the withdrawn count; empty
    FACT rows skip the test.
    """
    with validation_step("Query withdrawal reasons and assert segments sum to withdrawn"):
        by_reason = db_client.count_by_withdrawal_reason()
        if not by_reason:
            pytest.skip("No TransferReason rows in SigningReturnVehicle")
        assert sum(by_reason.values()) == db_client.count_vehicles(kpi_type="withdrawn")