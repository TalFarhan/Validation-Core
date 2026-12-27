"""Chart hierarchy drilldown — unit chart הסתעפות / כינוס + SubUnit vs DB.

Simple rules:
- הסתעפות = go down one level (Unit → SubUnit)
- כינוס = opposite — go back up (SubUnit → Unit)
- Header forked arrows for expand (not the single down arrow)
- If absent / disabled / click has no effect → skip (not fail)
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Error as PlaywrightError

from core.errors import LoadTimeoutError, ReadError, redact_read_error

from pages.fleet_dashboard.main_dashboard_page import ExpandHierarchyUnavailable
from reports.test_run_report import validation_step
from tests.ui.fleet_dashboard.dashboard_validation import (
    DRILLDOWN_DB_CHART_KEY,
    apply_filters,
    assert_sub_units_sum_to_parent,
    assert_unit_drilldown_matches_db,
    db_filter_kwargs,
    labels_cover_segments,
)

def _skip_unless_expand_enabled(
    dashboard,
    *,
    chart_key: str = DRILLDOWN_DB_CHART_KEY,
    segment_label: str | None = None,
    expected_value: int | None = None,
) -> None:
    state = dashboard.probe_expand_hierarchy(
        chart_key,
        segment_label=segment_label,
        expected_value=expected_value,
    )
    if state != "enabled":
        pytest.skip(
            f"הסתעפות header icon not found on chart '{chart_key}' "
            f"(state={state})"
        )

def _skip_if_expand_absent(exc: ExpandHierarchyUnavailable) -> None:
    """Skip only when a successful probe confirmed that expansion is unavailable."""
    if exc.reason in {"control absent", "control disabled"}:
        pytest.skip(str(exc))
    raise exc


def _expand_or_skip(
    dashboard,
    *,
    segment_label: str,
    expected_value: int | None,
    expected_children: dict[str, int],
) -> list[str]:
    try:
        return dashboard.expand_chart_hierarchy(
            DRILLDOWN_DB_CHART_KEY,
            segment_label=segment_label,
            expected_value=expected_value,
            expected_child_labels=list(expected_children),
        )
    except ExpandHierarchyUnavailable as exc:
        _skip_if_expand_absent(exc)

@pytest.fixture
def unit_chart_ready(dashboard, filter_data, db_client):
    """Unit chart filtered to מחוז דן, with DB parent/child counts."""
    with validation_step("clear filters"):
        try:
            dashboard.clear_all_applied_filters()
        except (PlaywrightError, AssertionError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"unit_chart_ready: clear filters failed for chart {DRILLDOWN_DB_CHART_KEY!r}: "
                f"{type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error
    with validation_step("apply the district filter"):
        resolved = apply_filters(dashboard, filter_data, district="dan")
        dashboard.assert_chart_visible(DRILLDOWN_DB_CHART_KEY)
    with validation_step("read the parent and child warehouse counts"):
        db_filters = db_filter_kwargs(resolved)
        parent = db_client.count_by_unit(**db_filters)
        children = db_client.count_by_sub_unit(**db_filters)
    return {
        **resolved,
        "expected_value": parent.get(resolved["district"]),
        "db_filters": db_filters,
        "children": children,
    }

@pytest.mark.sanity
@pytest.mark.regression
def test_unit_expand_control_enabled_or_skip(dashboard, unit_chart_ready):
    """Objective: Probe only: icon found → continue; missing → skip.

    Preconditions / Active Filters: unit_chart_ready has cleared filters,
    selected district מחוז דן, and loaded warehouse parent and child counts.

    Test Steps:
    1. Probe whether the expand hierarchy control is enabled for the district segment.

    Expected Result: The test continues when the הסתעפות header icon is enabled;
    pytest.skip when the control is missing or disabled.
    """
    with validation_step("Probe whether the expand hierarchy control is enabled"):
        _skip_unless_expand_enabled(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
        )

@pytest.mark.sanity
@pytest.mark.regression
def test_expand_hierarchy_changes_unit_chart_labels(dashboard, unit_chart_ready):
    """Objective: After הסתעפות, unit chart shows SubUnit labels.

    Preconditions / Active Filters: unit_chart_ready has cleared filters,
    selected district מחוז דן, and loaded warehouse parent and child counts.

    Test Steps:
    1. Skip when the warehouse has no SubUnits or the expand control is absent.
    2. Read chart labels, then trigger drilldown on the district segment.
    3. Compare the new labels to the warehouse SubUnits.

    Expected Result: At least one SubUnit label from the warehouse is present
    after expand; missing control or empty child map skips the test.
    """
    children = unit_chart_ready["children"]
    with validation_step(
        "Skip when there are no SubUnits or probe the expand hierarchy control"
    ):
        if not children:
            pytest.skip(f"No SubUnits under filters={unit_chart_ready['db_filters']}")

        _skip_unless_expand_enabled(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
        )
    with validation_step("Extract UI labels and trigger drilldown on the unit chart"):
        before = dashboard.get_chart_segment_labels(DRILLDOWN_DB_CHART_KEY)
        after = _expand_or_skip(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
            expected_children=children,
        )

    with validation_step("Compare chart labels to the warehouse SubUnits"):
        matched, missing = labels_cover_segments(after, children)
        assert matched, (
            f"After expand expected SubUnit labels. before={before}, after={after}, "
            f"DB={children}, missing={missing}"
        )

@pytest.mark.sanity
@pytest.mark.regression
def test_tooltip_expand_shows_sub_unit_children(dashboard, unit_chart_ready):
    """Objective: Clicking הסתעפות in the chart tooltip must reveal SubUnit children.

    Preconditions / Active Filters: unit_chart_ready has cleared filters,
    selected district מחוז דן, and loaded warehouse parent and child counts.

    Test Steps:
    1. Skip when the warehouse has no SubUnits.
    2. Read labels, then trigger drilldown via the chart tooltip.
    3. Compare the new labels to the warehouse SubUnits.

    Expected Result: SubUnit labels from the warehouse appear after tooltip
    הסתעפות; empty child map or unavailable expand skips the test.
    """
    children = unit_chart_ready["children"]
    with validation_step("Skip when there are no SubUnits under the active filters"):
        if not children:
            pytest.skip(f"No SubUnits under filters={unit_chart_ready['db_filters']}")

    with validation_step("Extract UI labels and trigger drilldown via the tooltip"):
        before = dashboard.get_chart_segment_labels(DRILLDOWN_DB_CHART_KEY)
        try:
            after = dashboard.expand_via_tooltip_drilldown(
                DRILLDOWN_DB_CHART_KEY,
                unit_chart_ready["district"],
                expected_value=unit_chart_ready["expected_value"],
            )
        except ExpandHierarchyUnavailable as exc:
            _skip_if_expand_absent(exc)

    with validation_step("Compare chart labels to the warehouse SubUnits"):
        matched, missing = labels_cover_segments(after, children)
        assert matched, (
            f"After tooltip הסתעפות expected SubUnit labels. "
            f"before={before}, after={after}, DB={children}, missing={missing}"
        )

@pytest.mark.data
@pytest.mark.regression
def test_unit_drilldown_sub_units_match_db(dashboard, unit_chart_ready, db_client):
    """Objective: After expand, labels match warehouse SubUnits.

    Preconditions / Active Filters: unit_chart_ready has cleared filters,
    selected district מחוז דן, and loaded warehouse parent and child counts.

    Test Steps:
    1. Skip when there are no SubUnits or the expand control is absent.
    2. Trigger drilldown on the district segment.
    3. Query the warehouse and compare chart labels to SubUnit counts.

    Expected Result: Sampled chart segments match warehouse SubUnits after expand;
    missing expand control or empty child map skips the test.
    """
    children = unit_chart_ready["children"]
    with validation_step(
        "Skip when there are no SubUnits or probe the expand hierarchy control"
    ):
        if not children:
            pytest.skip(f"No SubUnits under filters={unit_chart_ready['db_filters']}")

        _skip_unless_expand_enabled(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
        )
    with validation_step("Trigger drilldown on the unit chart"):
        _expand_or_skip(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
            expected_children=children,
        )
    with validation_step("Query the warehouse and compare chart labels to SubUnits"):
        assert_unit_drilldown_matches_db(
            dashboard, db_client, sample_size=5, **unit_chart_ready["db_filters"]
        )

@pytest.mark.data
@pytest.mark.regression
def test_unit_drilldown_children_sum_to_parent(dashboard, unit_chart_ready, db_client):
    """Objective: Σ SubUnit (in_use) equals parent in_use for the filter scope.

    Preconditions / Active Filters: unit_chart_ready has cleared filters,
    selected district מחוז דן, and loaded warehouse parent and child counts.

    Test Steps:
    1. Skip when there are no SubUnits or the expand control is absent.
    2. Trigger drilldown on the district segment.
    3. Query the warehouse and compare SubUnit sums to the parent in_use total.

    Expected Result: Summed SubUnit in_use equals the parent in_use for the filter
    scope; missing expand control or empty child map skips the test.
    """
    children = unit_chart_ready["children"]
    with validation_step(
        "Skip when there are no SubUnits or probe the expand hierarchy control"
    ):
        if not children:
            pytest.skip(f"No SubUnits under filters={unit_chart_ready['db_filters']}")

        _skip_unless_expand_enabled(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
        )
    with validation_step("Trigger drilldown on the unit chart"):
        _expand_or_skip(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
            expected_children=children,
        )
    with validation_step("Query the warehouse and compare SubUnit sums to the parent"):
        assert_sub_units_sum_to_parent(db_client, **unit_chart_ready["db_filters"])

@pytest.mark.data
@pytest.mark.regression
def test_unit_drilldown_respects_active_filters(dashboard, filter_data, db_client):
    """Objective: Expand under district+source matches that filtered SubUnit breakdown.

    Preconditions / Active Filters: Dashboard with filters cleared, then district
    מחוז דן and organic source applied.

    Test Steps:
    1. Clear filters, apply district and source filters, and load warehouse counts.
    2. Skip when there are no SubUnits or the expand control is absent.
    3. Trigger drilldown on the district segment.
    4. Query the warehouse and compare labels and SubUnit sums.

    Expected Result: Chart labels match filtered SubUnits and children sum to parent;
    empty SubUnit map or missing expand control skips the test.
    """
    with validation_step("Clear filters and apply district and source filters"):
        try:
            dashboard.clear_all_applied_filters()
        except (PlaywrightError, AssertionError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"unit_chart_ready: clear filters failed for chart {DRILLDOWN_DB_CHART_KEY!r}: "
                f"{type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error
        resolved = apply_filters(
            dashboard,
            filter_data,
            district="dan",
            source="organic",
        )
    with validation_step("Read warehouse parent and SubUnit counts"):
        db_filters = db_filter_kwargs(resolved)
        children = db_client.count_by_sub_unit(**db_filters)
        if not children:
            pytest.skip(f"No SubUnits for filtered scope {db_filters}")
        parent = db_client.count_by_unit(**db_filters)

    with validation_step("Probe whether the expand hierarchy control is enabled"):
        _skip_unless_expand_enabled(
            dashboard,
            segment_label=resolved["district"],
            expected_value=parent.get(resolved["district"]),
        )
    with validation_step("Trigger drilldown on the unit chart"):
        _expand_or_skip(
            dashboard,
            segment_label=resolved["district"],
            expected_value=parent.get(resolved["district"]),
            expected_children=children,
        )
    with validation_step("Query the warehouse and compare chart labels and SubUnit sums"):
        assert_unit_drilldown_matches_db(dashboard, db_client, sample_size=5, **db_filters)
        assert_sub_units_sum_to_parent(db_client, **db_filters)

@pytest.mark.sanity
@pytest.mark.regression
def test_drill_up_returns_to_unit_level(dashboard, unit_chart_ready, db_client):
    """Objective: כינוס after הסתעפות restores Unit-level labels when control exists.

    Preconditions / Active Filters: unit_chart_ready has cleared filters,
    selected district מחוז דן, and loaded warehouse parent and child counts.

    Test Steps:
    1. Skip when Unit or SubUnit rows are missing or expand is absent.
    2. Extract unit-level labels, trigger drilldown, then drill up.
    3. Compare restored labels to warehouse Units or the original top-level set.

    Expected Result: After כינוס, Unit labels from the warehouse or the original
    top labels are restored; unavailable drill-up skips the test.
    """
    children = unit_chart_ready["children"]
    parent_units = db_client.count_by_unit(**unit_chart_ready["db_filters"])
    with validation_step(
        "Skip when Unit or SubUnit data is missing or probe the expand control"
    ):
        if not children or not parent_units:
            pytest.skip("Need both Unit and SubUnit rows")

        _skip_unless_expand_enabled(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
        )
    with validation_step(
        "Extract UI labels, trigger drilldown, then drill up on the unit chart"
    ):
        top_labels = dashboard.get_chart_segment_labels(DRILLDOWN_DB_CHART_KEY)
        _expand_or_skip(
            dashboard,
            segment_label=unit_chart_ready["district"],
            expected_value=unit_chart_ready["expected_value"],
            expected_children=children,
        )
        try:
            restored = dashboard.drill_up_chart(DRILLDOWN_DB_CHART_KEY)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError as exc:
            # Only a successful search that found no drill-up control permits a skip.
            if "Drill-up not available on chart" in str(exc):
                pytest.skip(f"Drill-up not available: {exc}")
            raise

    with validation_step("Compare restored labels to warehouse Units or top-level labels"):
        matched, missing = labels_cover_segments(restored, parent_units)
        assert matched or set(restored) == set(top_labels), (
            f"After drill-up expected Unit labels. restored={restored}, "
            f"DB={parent_units}, original={top_labels}, missing={missing}"
        )