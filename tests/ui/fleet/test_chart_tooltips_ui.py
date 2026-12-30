"""Chart tooltip presence and dismissal."""

import pytest

from reports.test_run_report import validation_step
from tests.ui.fleet.dashboard_validation import CHART_KEYS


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
