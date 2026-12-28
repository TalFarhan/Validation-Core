"""Fleet UI data invariants."""

import pytest

from reports.test_run_report import validation_step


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
