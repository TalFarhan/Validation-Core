import pytest
from playwright.sync_api import expect

from reports.test_run_report import validation_step

@pytest.mark.sanity
def test_basic_district_and_category_filtering(dashboard, filter_data):
    """Objective: Verifies standard filters update KPIs logic correctly.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report with no slicers applied.

    Test Steps:
    1. Read the baseline total, apply district and category filters, then read the filtered total.
    2. Assert filtered totals and clear-filters visibility.

    Expected Result: Filtered total is strictly below the baseline and the clear-filters button is visible.
    """
    with validation_step("Read the baseline total and apply district and category filters"):
        initial_total = dashboard.get_kpi_value("total")

        dashboard.select_district(filter_data["districts"]["dan"])
        dashboard.select_category(filter_data["categories"]["truck"])

        filtered_total = dashboard.get_kpi_value("total")
    with validation_step("Assert the filtered total is below the baseline and clear filters is visible"):
        assert filtered_total <= initial_total, "Filtered total should not exceed the unfiltered baseline."
        assert filtered_total < initial_total, "Applying district and category filters should reduce the total count."
        expect(dashboard.clear_filters_btn).to_be_visible()

@pytest.mark.sanity
def test_cross_category_filter_aggregation(dashboard, filter_data):
    """Objective: Validates combined filters progressively narrow KPI results.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report with no slicers applied.

    Test Steps:
    1. Apply district, category, and source filters in sequence while reading totals after each step.
    2. Assert totals narrow monotonically and the combined total stays positive.

    Expected Result: after_district <= initial_total, after_category <= after_district, combined_total <= after_category, and combined_total > 0.
    """
    with validation_step("Apply district, category, and source filters and read totals after each step"):
        initial_total = dashboard.get_kpi_value("total")

        dashboard.select_district(filter_data["districts"]["dan"])
        after_district = dashboard.get_kpi_value("total")

        dashboard.select_category(filter_data["categories"]["truck"])
        after_category = dashboard.get_kpi_value("total")

        dashboard.select_source(filter_data["sources"]["organic"])
        combined_total = dashboard.get_kpi_value("total")

    with validation_step("Assert filtered totals narrow monotonically and stay positive"):
        assert after_district <= initial_total
        assert after_category <= after_district
        assert combined_total <= after_category
        assert combined_total > 0, "Combined filters should still return a positive vehicle count."

@pytest.mark.sanity
def test_cascading_dropdown_dependency(dashboard, filter_data):
    """Objective: Ensures sub-filters dynamically adapt depending on top-level parent scope.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report with no slicers applied.

    Test Steps:
    1. Select the South district filter.
    2. Open the sub-unit dropdown and assert South options appear while Dan options do not.

    Expected Result: The South sub-unit option is visible and the Dan sub-unit option is not visible.
    """
    with validation_step("Select the South district filter"):
        dashboard.select_district(filter_data["districts"]["south"])

    with validation_step("Open the sub-unit dropdown and confirm South-only options"):
        dashboard.sub_unit_dropdown.click()

        south_sub_unit = dashboard.option(filter_data["sub_units"]["south"], "SubUnit")
        expect(south_sub_unit).to_be_visible(timeout=5000)

        # Sub-unit belonging to a different district must not appear under South.
        dan_sub_unit = dashboard.option(filter_data["sub_units"]["dan"], "SubUnit")
        expect(dan_sub_unit).not_to_be_visible()

@pytest.mark.sanity
def test_clear_filter_functionality_restoration(dashboard, filter_data):
    """Objective: Confirms reset action restores default view parameters.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report with no slicers applied.

    Test Steps:
    1. Record the baseline total, apply the North district filter, then clear all filters.
    2. Assert the total KPI matches the baseline.

    Expected Result: restored_total equals baseline_total.
    """
    with validation_step("Apply the North district filter then clear all filters"):
        baseline_total = dashboard.get_kpi_value("total")

        dashboard.select_district(filter_data["districts"]["north"])
        dashboard.clear_all_applied_filters()

        restored_total = dashboard.get_kpi_value("total")
    with validation_step("Assert the total KPI matches the pre-filter baseline"):
        assert restored_total == baseline_total, "Clearing filters should restore exact baseline totals."

@pytest.mark.sanity
def test_tab_navigation_functionality(dashboard):
    """Objective: Verifies each tab exposes its KPI card with a readable value.

    Preconditions / Active Filters: The fleet dashboard fixture has opened the report.

    Test Steps:
    1. Click each fleet tab and confirm its KPI card is visible with a non-negative value.

    Expected Result: Each tab's KPI card is visible and get_kpi_value for that metric is >= 0.
    """
    tabs = [
        ("all", dashboard.total_vehicles_kpi, "total"),
        ("in_use", dashboard.in_use_kpi, "in_use"),
        ("allocated", dashboard.allocated_vehicles_kpi, "allocated"),
        ("withdrawn", dashboard.withdrawn_vehicles_kpi, "withdrawn"),
    ]

    with validation_step("Click each fleet tab and confirm its KPI card is visible with a non-negative value"):
        for tab_name, kpi_card, kpi_metric in tabs:
            dashboard.click_tab(tab_name)
            expect(kpi_card).to_be_visible(timeout=dashboard.timeout)
            assert dashboard.get_kpi_value(kpi_metric) >= 0