"""Chart tooltip coverage — presence (UX) and value match vs warehouse."""

import pytest

from reports.test_run_report import validation_step
from tests.ui.fleet_dashboard.dashboard_validation import (
    CHART_DB_KEYS,
    CHART_KEYS,
    apply_filters,
    assert_chart_tooltips_match_db_sample,
    db_filter_kwargs,
    get_chart_breakdown,
)

@pytest.mark.sanity
@pytest.mark.regression
@pytest.mark.parametrize("chart_key", CHART_KEYS, ids=list(CHART_KEYS))
def test_chart_tooltip_appears_on_hover(dashboard, chart_key):
    """Objective: Every chart must expose a non-empty tooltip when hovered.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Confirm the chart is visible, hover it, and assert the tooltip appears.
    2. Read the tooltip text and assert it is non-empty.

    Expected Result: A visible tooltip with non-empty text appears for the chart.
    """
    with validation_step("Confirm the chart is visible, hover it, and assert tooltip visibility"):
        dashboard.assert_chart_visible(chart_key)
        dashboard.hover_chart(chart_key)
        dashboard.assert_tooltip_visible()
    with validation_step("Read the tooltip text"):
        assert dashboard.get_tooltip_text(), f"Empty tooltip for chart '{chart_key}'"

@pytest.mark.sanity
@pytest.mark.regression
@pytest.mark.parametrize("chart_key", CHART_KEYS, ids=list(CHART_KEYS))
def test_chart_tooltip_dismisses_on_leave(dashboard, chart_key):
    """Objective: Tooltip must close after the pointer leaves the chart.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Hover the chart and assert the tooltip is visible.
    2. Dismiss the tooltip and assert it is hidden.

    Expected Result: The tooltip is hidden after the pointer leaves the chart.
    """
    with validation_step("Hover the chart and assert the tooltip is visible"):
        dashboard.assert_chart_visible(chart_key)
        dashboard.hover_chart(chart_key)
        dashboard.assert_tooltip_visible()
    with validation_step("Dismiss the tooltip and assert it is hidden"):
        dashboard.dismiss_tooltip()
        dashboard.assert_tooltip_hidden()

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("chart_key", CHART_DB_KEYS, ids=list(CHART_DB_KEYS))
def test_chart_tooltip_segment_matches_db(dashboard, db_client, chart_key):
    """Objective: Largest segments on source/unit/withdrawal charts must match DB counts.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Load the warehouse chart breakdown and skip when no segments exist.
    2. Query the warehouse and compare sampled tooltip values to the warehouse.

    Expected Result: Sampled tooltip segment values match warehouse counts; empty
    breakdown skips the test.
    """
    with validation_step("Load the warehouse chart breakdown and skip when empty"):
        breakdown = get_chart_breakdown(db_client, chart_key)
        if not breakdown:
            pytest.skip(f"No warehouse segments for chart '{chart_key}'")

    with validation_step("Query the warehouse and compare chart tooltips to the warehouse"):
        assert_chart_tooltips_match_db_sample(
            dashboard,
            db_client,
            chart_key,
            sample_size=2,
        )

@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("chart_key", CHART_DB_KEYS, ids=list(CHART_DB_KEYS))
def test_chart_tooltip_matches_db_after_filter(
    dashboard, filter_data, db_client, chart_key
):
    """Objective: Filtered chart tooltips must match the filtered warehouse breakdown.

    Preconditions / Active Filters: District מחוז דן filter applied on the dashboard.

    Test Steps:
    1. Apply the district filter.
    2. Load the filtered warehouse breakdown and skip when no segments exist.
    3. Query the warehouse and compare tooltip values under the active filters.

    Expected Result: Tooltip values match the filtered warehouse breakdown; empty
    filtered breakdown skips the test.
    """
    with validation_step("Apply filters"):
        resolved = apply_filters(dashboard, filter_data, district="dan")
        db_filters = db_filter_kwargs(resolved)
    with validation_step("Load the filtered warehouse breakdown and skip when empty"):
        breakdown = get_chart_breakdown(db_client, chart_key, **db_filters)
        if not breakdown:
            pytest.skip(
                f"No warehouse segments for chart '{chart_key}' with filters={db_filters}"
            )

    with validation_step("Query the warehouse and compare chart tooltips to the warehouse"):
        assert_chart_tooltips_match_db_sample(
            dashboard,
            db_client,
            chart_key,
            sample_size=2,
            **db_filters,
        )