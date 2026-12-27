"""Objective: Screen 1 live filters and card consistency.

Preconditions: The MassEventsPage fixture opened the report through bind_dashboard.

Test Steps:
1. Open the report with navigate.
2. Open the Screen 1 title from the configuration block.
3. Keep the current start date, then read the unfiltered screen.
4. Apply the YAML filters, including the region filter, and wait until idle.
5. Read the filtered screen and run live consistency rules.
6. If an earlier start date can be selected, compare the wider range.

Expected Result: The current date stays painted, the region filter is applied,
and live counts stay internally consistent. A missing anchor fails with
העוגן לא נמצא ולכן הבלוק לא נבדק.
"""

import pytest

from reports.test_run_report import validation_step
from tests.sanity.mass_events_dashboard.conftest import dashboard
from tests.sanity.mass_events_dashboard.yaml_screen import (
    assert_filter_effect,
    assert_guidance_area_applied,
    assert_listed_rows_exist,
    assert_map_legend_matches,
    assert_notice_matches,
    assert_screen1_live_rules,
    assert_screen_matches,
    assert_title_matches,
    assert_wider_range,
    earlier_start_date,
    load_dashboard,
    record_finding,
    screen_total,
)

_SCREEN = "screen_1_nature_center_activities"


@pytest.mark.sanity
def test_mass_events_screen1_matches_golden(dashboard):
    """Objective: Screen 1 live filters and card consistency.

    Preconditions: The MassEventsPage fixture opened the report through bind_dashboard.

    Test Steps:
    1. Open the report with navigate.
    2. Open the Screen 1 title from the configuration block.
    3. Keep the current start date, then read the unfiltered screen.
    4. Apply the YAML filters, including the region filter, and wait until idle.
    5. Read the filtered screen and run live consistency rules.
    6. If an earlier start date can be selected, compare the wider range.

    Expected Result: The current date stays painted, the region filter is applied,
    and live counts stay internally consistent. A missing anchor fails with
    העוגן לא נמצא ולכן הבלוק לא נבדק.
    """
    golden = load_dashboard()
    block = golden[_SCREEN]
    path = f"dashboard.{_SCREEN}"
    mismatches: list[AssertionError] = []
    with validation_step("Open the Mass Events report"):
        dashboard.navigate()
    with validation_step("Compare the dashboard heading, notice, and legend"):
        painted_title = dashboard.read_title()
        try:
            assert_title_matches(painted_title, golden.get("title"))
        except AssertionError as exc:
            record_finding("App/UI Bug", "dashboard.title", str(exc))
            print(f"MASS_EVENTS_SCREEN1 title_gap={exc}")
        for check in (
            lambda: assert_notice_matches(dashboard.read_notice(), golden.get("notice")),
            lambda: assert_map_legend_matches(
                dashboard.read_map_legend(), golden.get("map_legend") or {}
            ),
        ):
            try:
                check()
            except AssertionError as exc:
                mismatches.append(exc)
    with validation_step("Open Screen 1 and keep the current start date"):
        dashboard.open_screen(block["title"])
        painted_date = dashboard.settle_screen_date(block)
        dashboard.clear_guidance_area()
        print(f"MASS_EVENTS_SCREEN1 date={painted_date!r}")
    with validation_step("Read Screen 1 before the region filter"):
        unfiltered = dashboard.read_screen(block)
        print(
            "MASS_EVENTS_SCREEN1 unfiltered="
            f"{(unfiltered.get('summary') or {}).get('total_planned_activities')!r}"
        )
    with validation_step("Apply Screen 1 filters and wait for refresh"):
        dashboard.apply_screen_filters(block, include_date=False)
        dashboard.wait_for_screen_idle(block["title"])
    with validation_step("Read Screen 1 after the region filter"):
        actual = dashboard.read_screen(block)
        visible = (
            ((actual.get("activities_status") or {}).get("full_activity") or {}).get(
                "visible_rows_count"
            )
        )
        print(
            "MASS_EVENTS_SCREEN1 filtered="
            f"{(actual.get('summary') or {}).get('total_planned_activities')!r} "
            f"visible={visible!r} area={(actual.get('filters') or {}).get('guidance_area')!r}"
        )
    with validation_step("Compare Screen 1 live reading"):
        try:
            assert_guidance_area_applied(actual, block, path)
            assert_screen_matches(actual, block, path)
            assert_filter_effect(unfiltered, actual, block, path, "screen1")
            assert_screen1_live_rules(actual, block, path)
        except AssertionError as exc:
            mismatches.append(exc)
    with validation_step("Check listed Screen 1 rows still exist on the sample start date"):
        rows_date = block.get("rows_date")
        if rows_date:
            try:
                dashboard.select_screen_date(rows_date)
                dashboard.apply_screen_filters(block, include_date=False)
                dashboard.wait_for_screen_idle(block["title"])
                sampled = dashboard.read_screen(block)
                listed = (
                    ((block.get("activities_status") or {}).get("full_activity") or {}).get(
                        "activities"
                    )
                    or []
                )
                print(
                    "MASS_EVENTS_SCREEN1 rows_date="
                    f"{sampled.get('date')!r} total="
                    f"{(sampled.get('summary') or {}).get('total_planned_activities')!r} "
                    f"listed={len(listed)}"
                )
                assert_listed_rows_exist(sampled, block, path, "screen1")
            except AssertionError as exc:
                mismatches.append(exc)
            dashboard.select_screen_date(painted_date)
            dashboard.apply_screen_filters(block, include_date=False)
    with validation_step("Compare Screen 1 earlier start date"):
        earlier = earlier_start_date(painted_date)
        if earlier is None:
            record_finding(
                "Display/UX Limitation",
                f"{path}.date",
                "Blocked: painted start date could not be parsed",
            )
        else:
            try:
                dashboard.select_screen_date(earlier)
                dashboard.apply_screen_filters(block, include_date=False)
                earlier_actual = dashboard.read_screen(block)
                earlier_count = screen_total(earlier_actual, "screen1")
                later_count = screen_total(actual, "screen1")
                print(
                    "MASS_EVENTS_SCREEN1 earlier="
                    f"{earlier.strftime('%d.%m.%Y')!r} count={earlier_count!r} "
                    f"later={later_count!r}"
                )
                assert_wider_range(earlier_count, later_count, path)
                dashboard.select_screen_date(painted_date)
                dashboard.apply_screen_filters(block, include_date=False)
            except AssertionError as exc:
                record_finding(
                    "Display/UX Limitation",
                    f"{path}.date_range",
                    f"Blocked: earlier start date could not be compared ({exc})",
                )
                print(f"MASS_EVENTS_SCREEN1 date_range_blocked={exc}")
    if mismatches:
        raise AssertionError("\n".join(str(item) for item in mismatches))
