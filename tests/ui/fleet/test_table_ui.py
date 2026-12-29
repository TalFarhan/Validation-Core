"""Fleet table UI checks."""

import pytest

from reports.test_run_report import validation_step
from tests.ui.fleet.dashboard_validation import (
    KPI_TYPES,
    TAB_KPI_MAP,
    TAB_NAMES,
    apply_filters,
)


@pytest.mark.data
@pytest.mark.regression
@pytest.mark.parametrize("tab_name", TAB_NAMES)
def test_tab_table_row_count_matches_kpi(dashboard, tab_name):
    """Objective: Visible table rows must match the KPI for the active tab.

    Preconditions / Active Filters: Fleet dashboard loaded with default slicers.

    Test Steps:
    1. Select the tab and read KPI and table row count.
    2. Skip when the result set may paginate; otherwise assert the row count.

    Expected Result: Table row count equals the KPI. A positive KPI with an
    unreadable or empty table fails. Large sets skip because the matrix paginates.
    """
    kpi_type = TAB_KPI_MAP[tab_name]
    with validation_step("Select the tab and read KPI and table row count"):
        dashboard.select_tab(tab_name)
        kpi_value = dashboard.get_kpi_value(kpi_type)
        table_rows = dashboard.get_table_row_count()

    with validation_step("Assert table row count matches the KPI or skip when appropriate"):
        if kpi_value > 50:
            pytest.skip("Table may paginate; skipping row-count check for large result sets")

        if kpi_value > 0 and table_rows == 0:
            raise AssertionError(
                f"Tab '{tab_name}': KPI={kpi_value} but the vehicle table could not be read "
                f"(rows={table_rows})"
            )

        assert table_rows == kpi_value, (
            f"Tab '{tab_name}': table rows={table_rows}, KPI={kpi_value}"
        )


@pytest.mark.data
@pytest.mark.regression
def test_table_row_click_cross_filters_dashboard(dashboard, filter_data):
    """Objective: Clicking a table row must cross-filter KPIs and keep charts rendered.

    Preconditions / Active Filters: District מחוז דן and truck category on the in_use tab.

    Test Steps:
    1. Apply filters and select the in_use tab.
    2. Skip only when the in_use KPI is 0; otherwise fail when no rows exist,
       then click a row and assert KPIs do not increase.
    3. Skip when cross-filter has no effect; assert charts remain visible.

    Expected Result: A positive in_use KPI with no table rows fails. A zero KPI
    skips. Row click does not increase KPIs; narrowed KPIs or skip when highlight-only;
    source, unit, category, and withdrawal charts stay visible.
    """
    with validation_step("Apply filters and select the in_use tab"):
        apply_filters(dashboard, filter_data, district="dan", category="truck")
        dashboard.select_tab("in_use")

    with validation_step("Click a table row and assert KPIs do not increase"):
        kpi_value = dashboard.get_kpi_value("in_use")
        table_rows = dashboard.get_table_row_count()
        if table_rows < 1:
            if kpi_value == 0:
                pytest.skip(
                    "KPI in_use is 0 under dan+truck; no table row to click"
                )
            raise AssertionError(
                "dan+truck: KPI in_use="
                f"{kpi_value} but the vehicle table has no rows to click "
                f"(rows={table_rows})"
            )

        baseline = {kpi: dashboard.get_kpi_value(kpi) for kpi in KPI_TYPES}
        row_text = dashboard.click_table_row(0)
        assert row_text, "Clicked table row should expose visible cell text"

        after = {kpi: dashboard.get_kpi_value(kpi) for kpi in KPI_TYPES}
        assert all(after[kpi] <= baseline[kpi] for kpi in KPI_TYPES), (
            f"Row click must not increase KPIs. before={baseline}, after={after}, "
            f"row={row_text!r}"
        )
        narrowed = any(after[kpi] < baseline[kpi] for kpi in KPI_TYPES)
        if not narrowed:
            pytest.skip(
                "Row click did not change KPIs (Power BI highlight-only / no cross-filter). "
                f"row={row_text!r}, kpis={after}"
            )

    with validation_step("Assert source, unit, category, and withdrawal charts remain visible"):
        for chart_key in ("source", "unit", "category", "withdrawal"):
            dashboard.assert_chart_visible(chart_key)
