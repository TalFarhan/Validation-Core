"""Objective: Marsal dashboard matches dashboard in data/marsel/db_sanity.yaml.

Preconditions: The MarsalPage fixture opened the report through bind_dashboard.

Test Steps:
1. Open the report with navigate.
2. Apply the golden date range, then each filter.
3. Read the dashboard.
4. Compare the reading to the golden block.

Expected Result: Locator keys are not data. A null filter is skipped. Measures
match the golden block. A missing anchor fails with העוגן לא נמצא ולכן הבלוק לא נבדק.
"""

import pytest

from reports.test_run_report import validation_step
from tests.sanity.marsal_dashboard.conftest import dashboard
from tests.sanity.marsal_dashboard.yaml_screen import (
    assert_dashboard_matches,
    load_dashboard,
)


@pytest.mark.sanity
def test_marsal_dashboard_matches_golden(dashboard):
    """Objective: Marsal dashboard matches dashboard in data/marsel/db_sanity.yaml.

    Preconditions: The MarsalPage fixture opened the report through bind_dashboard.

    Test Steps:
    1. Open the report with navigate.
    2. Apply the golden date range, then each filter.
    3. Read the dashboard.
    4. Compare the reading to the golden block.

    Expected Result: Locator keys are not data. A null filter is skipped. Measures
    match the golden block. A missing anchor fails with העוגן לא נמצא ולכן הבלוק לא נבדק.
    """
    block = load_dashboard()
    with validation_step("Open the Marsal report"):
        dashboard.navigate()
    with validation_step("Apply the golden date range and filters"):
        dashboard.apply_dashboard_filters(block)
        dashboard.wait_for_dashboard_idle()
    with validation_step("Read the dashboard from the UI"):
        actual = dashboard.read_dashboard(block)
    with validation_step("Compare the reading to the golden dashboard"):
        assert_dashboard_matches(actual, block)
