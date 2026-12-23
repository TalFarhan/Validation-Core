"""Objective: Screen 1 matches dashboard.screen_1_nature_center_activities.

Preconditions: The MassEventsPage fixture opened the report through bind_dashboard.

Test Steps:
1. Open the report with navigate.
2. Open the Screen 1 title from the golden block.
3. Apply the golden date and filters.
4. Read the screen.
5. Compare the reading to the golden block and run derived rules.

Expected Result: Snapshot leaves match. Derived rules hold on the reading.
A missing anchor fails with העוגן לא נמצא ולכן הבלוק לא נבדק.
"""

import pytest

from reports.test_run_report import validation_step
from tests.sanity.mass_events_dashboard.conftest import dashboard
from tests.sanity.mass_events_dashboard.yaml_screen import (
    assert_map_legend_matches,
    assert_notice_matches,
    assert_screen1_derived_rules,
    assert_screen_matches,
    assert_title_matches,
    load_dashboard,
)

_SCREEN = "screen_1_nature_center_activities"


@pytest.mark.sanity
def test_mass_events_screen1_matches_golden(dashboard):
    """Objective: Screen 1 matches dashboard.screen_1_nature_center_activities.

    Preconditions: The MassEventsPage fixture opened the report through bind_dashboard.

    Test Steps:
    1. Open the report with navigate.
    2. Open the Screen 1 title from the golden block.
    3. Apply the golden date and filters.
    4. Read the screen.
    5. Compare the reading to the golden block and run derived rules.

    Expected Result: Snapshot leaves match. Derived rules hold on the reading.
    A missing anchor fails with העוגן לא נמצא ולכן הבלוק לא נבדק.
    """
    golden = load_dashboard()
    block = golden[_SCREEN]
    path = f"dashboard.{_SCREEN}"
    with validation_step("Open the Mass Events report"):
        dashboard.navigate()
    with validation_step("Compare the dashboard heading, notice, and legend"):
        assert_title_matches(dashboard.read_title(), golden.get("title"))
        assert_notice_matches(dashboard.read_notice(), golden.get("notice"))
        assert_map_legend_matches(dashboard.read_map_legend(), golden.get("map_legend") or {})
    with validation_step("Open Screen 1 and apply the golden date and filters"):
        dashboard.open_screen(block["title"])
        dashboard.apply_screen_filters(block)
        dashboard.wait_for_screen_idle(block["title"])
    with validation_step("Read Screen 1 from the UI"):
        actual = dashboard.read_screen(block)
    with validation_step("Compare Screen 1 to the golden block"):
        assert_screen_matches(actual, block, path)
        assert_screen1_derived_rules(actual, block, path)
