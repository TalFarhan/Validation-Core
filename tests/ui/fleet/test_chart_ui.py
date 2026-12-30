"""Fleet chart visibility."""

import pytest

from reports.test_run_report import validation_step
from tests.ui.fleet.dashboard_validation import apply_filters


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
