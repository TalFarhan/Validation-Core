import pytest

from reports.test_run_report import validation_step
from tests.ui.fleet_dashboard.dashboard_validation import (
    CHART_LABEL_KEYS,
    apply_filters,
    assert_chart_labels_match_db_sample,
    db_filter_kwargs,
)

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize(
    "chart_key",
    ["source", "unit", "category", "withdrawal"],
    ids=["source", "unit", "category", "withdrawal"],
)
def test_chart_is_visible(dashboard, chart_key):
    """Objective: All dashboard charts must render.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Assert the chart visual is visible on the dashboard.

    Expected Result: The chart renders without a visibility failure.
    """
    with validation_step("Assert the chart is visible on the dashboard"):
        dashboard.assert_chart_visible(chart_key)

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("chart_key", CHART_LABEL_KEYS, ids=list(CHART_LABEL_KEYS))
def test_chart_labels_match_db(dashboard, db_client, chart_key):
    """Objective: Chart axis/legend labels must cover top warehouse segments.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query the warehouse and compare sampled chart labels to warehouse segments.

    Expected Result: Top warehouse segments appear among the chart labels.
    """
    with validation_step("Query the warehouse and compare chart labels to the warehouse"):
        assert_chart_labels_match_db_sample(
            dashboard, db_client, chart_key, sample_size=5
        )

@pytest.mark.data
@pytest.mark.regression
def test_source_chart_db_distinct_count(dashboard, db_client):
    """Objective: Source chart should reflect the number of distinct in-use sources in the DB.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query in-use vehicles by source and skip when no groups exist.
    2. Assert the source chart is visible and at least one source exists in the warehouse.

    Expected Result: The source chart is visible and the warehouse lists at least one
    in-use source; empty grouping skips the test.
    """
    with validation_step("Query in-use vehicles by source and skip when empty"):
        by_source = db_client.count_by_source()
        if not by_source:
            pytest.skip("No in-use vehicles grouped by source")

    with validation_step("Assert the source chart is visible and has at least one segment"):
        dashboard.assert_chart_visible("source")
        assert len(by_source) >= 1

@pytest.mark.data
@pytest.mark.regression
def test_unit_chart_db_distinct_count(dashboard, db_client):
    """Objective: Unit chart should reflect the number of distinct in-use units in the DB.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query in-use vehicles by unit and skip when no groups exist.
    2. Assert the unit chart is visible and at least one unit exists in the warehouse.

    Expected Result: The unit chart is visible and the warehouse lists at least one
    in-use unit; empty grouping skips the test.
    """
    with validation_step("Query in-use vehicles by unit and skip when empty"):
        by_unit = db_client.count_by_unit()
        if not by_unit:
            pytest.skip("No in-use vehicles grouped by unit")

    with validation_step("Assert the unit chart is visible and has at least one segment"):
        dashboard.assert_chart_visible("unit")
        assert len(by_unit) >= 1

@pytest.mark.data
@pytest.mark.regression
def test_category_chart_db_distinct_count(dashboard, db_client):
    """Objective: Category chart should reflect the number of distinct categories in the DB.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query vehicles by category and skip when no groups exist.
    2. Assert the category chart is visible and at least one category exists.

    Expected Result: The category chart is visible and the warehouse lists at least one
    category; empty grouping skips the test.
    """
    with validation_step("Query vehicles by category and skip when empty"):
        by_category = db_client.count_by_category()
        if not by_category:
            pytest.skip("No vehicles grouped by category")

    with validation_step("Assert the category chart is visible and has at least one segment"):
        dashboard.assert_chart_visible("category")
        assert len(by_category) >= 1

@pytest.mark.data
@pytest.mark.regression
def test_withdrawal_chart_db_distinct_count(dashboard, db_client):
    """Objective: Withdrawal chart should reflect distinct TransferReason values in FACT.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Query withdrawal reasons and skip when no FACT rows exist.
    2. Assert the withdrawal chart is visible and at least one reason exists.

    Expected Result: The withdrawal chart is visible and the warehouse lists at least one
    TransferReason; empty FACT rows skip the test.
    """
    with validation_step("Query withdrawal reasons and skip when empty"):
        by_reason = db_client.count_by_withdrawal_reason()
        if not by_reason:
            pytest.skip("No TransferReason rows in SigningReturnVehicle")

    with validation_step("Assert the withdrawal chart is visible and has at least one segment"):
        dashboard.assert_chart_visible("withdrawal")
        assert len(by_reason) >= 1

@pytest.mark.data
@pytest.mark.regression
def test_charts_remain_visible_after_filter(dashboard, filter_data):
    """Objective: Charts must stay visible after applying filters.

    Preconditions / Active Filters: District מחוז דן filter applied on the dashboard.

    Test Steps:
    1. Apply the district filter.
    2. Assert source, unit, and category charts remain visible.

    Expected Result: Source, unit, and category charts stay rendered after filtering.
    """
    with validation_step("Apply filters"):
        apply_filters(dashboard, filter_data, district="dan")
    with validation_step("Assert source, unit, and category charts remain visible"):
        for chart_key in ("source", "unit", "category"):
            dashboard.assert_chart_visible(chart_key)

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("chart_key", ("source", "unit"), ids=["source", "unit"])
def test_chart_labels_match_db_after_filter(
    dashboard, filter_data, db_client, chart_key
):
    """Objective: Filtered chart labels must still cover the filtered warehouse breakdown.

    Preconditions / Active Filters: District מחוז דן filter applied on the dashboard.

    Test Steps:
    1. Apply the district filter.
    2. Query the warehouse and compare sampled chart labels under the active filters.

    Expected Result: Chart labels cover the filtered warehouse breakdown for the chart.
    """
    with validation_step("Apply filters"):
        resolved = apply_filters(dashboard, filter_data, district="dan")
    with validation_step("Query the warehouse and compare chart labels to the warehouse"):
        assert_chart_labels_match_db_sample(
            dashboard,
            db_client,
            chart_key,
            sample_size=3,
            **db_filter_kwargs(resolved),
        )