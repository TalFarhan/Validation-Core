"""Offline checks that missing expected validation data fails the test."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tests.e2e.fleet import test_chart_drilldown as drilldown
from tests.helpers.sanity_yaml.sections import (
    missing_expected_sections,
    require_expected_sections,
)
from tests.sanity.alerts_analysis.test_data_validation import (
    test_alerted_population_by_settlement_matches_db as check_settlement_population,
)
from tests.sanity.fleet.test_golden_validation import assert_chart_matches
from tests.ui.fleet.dashboard_validation import (
    assert_chart_tooltip_segment_matches_db,
    assert_chart_tooltips_match_db_sample,
)
from tests.ui.fleet.test_table_ui import (
    test_table_row_click_cross_filters_dashboard as check_row_click,
)


def test_missing_expected_sections_lists_every_absent_section():
    """Objective: A partial miss of golden sections fails and names every missing section.

    Preconditions / Active Filters: Offline visibility map. Golden sections kpis and filters.

    Test Steps:
    1. Report kpis absent and filters present.
    2. Require the expected sections.

    Expected Result: The failure lists kpis and does not mention a section absent from the golden record.
    """
    expected = {"kpis": {"total": 1}, "filters": {"district": "dan"}}
    missing = missing_expected_sections(
        expected,
        ("date", "kpis", "filters"),
        lambda key: key != "kpis",
    )
    assert missing == ["kpis"]
    with pytest.raises(AssertionError, match="missing expected sections: kpis"):
        require_expected_sections("screen", missing)


def test_absent_golden_section_is_not_required():
    """Objective: A section the golden record does not contain is not required.

    Preconditions / Active Filters: Offline visibility map. Golden record has only kpis.

    Test Steps:
    1. Ask for missing sections when date is not in the golden record and is not visible.

    Expected Result: date is not reported missing.
    """
    missing = missing_expected_sections(
        {"kpis": {"total": 1}},
        ("date", "kpis"),
        lambda key: key == "kpis",
    )
    assert missing == []


def test_empty_settlement_read_fails_instead_of_skip(monkeypatch):
    """Objective: An empty settlement population read fails the golden comparison.

    Preconditions / Active Filters: Fake population page. Golden range applied. Reader returns {}.

    Test Steps:
    1. Run the settlement comparison with an empty reader result.

    Expected Result: The check raises AssertionError and does not skip.
    """
    from tests.sanity.alerts_analysis import test_data_validation as alerts

    page = SimpleNamespace(read_settlement_warned=lambda: {})
    monkeypatch.setattr(
        alerts,
        "_apply_golden_range",
        lambda _page: {
            "metrics": {"alerted_population_by_settlement": {"values": {"חיפה": 1}}}
        },
    )
    with pytest.raises(AssertionError, match="returned no values"):
        check_settlement_population(page)


def test_partial_missing_golden_chart_labels_fail():
    """Objective: A chart that shows only some golden labels fails and lists every missing label.

    Preconditions / Active Filters: Fake chart reader returns one of two golden labels.

    Test Steps:
    1. Compare the chart to a golden mapping with two labels.

    Expected Result: The failure lists the missing label and does not skip.
    """
    dashboard = SimpleNamespace(read_chart_segments=lambda _key: {"צפון": 2})
    with pytest.raises(AssertionError, match="missing golden labels: \\['דרום'\\]"):
        assert_chart_matches(dashboard, "unit", {"צפון": 2, "דרום": 1})


def test_row_click_fails_when_kpi_positive_and_table_empty(monkeypatch):
    """Objective: A positive in_use KPI with no table rows fails the row-click check.

    Preconditions / Active Filters: Fake dashboard. dan+truck. KPI in_use=3. Rows=0.

    Test Steps:
    1. Run the row-click check with an empty table.

    Expected Result: The check raises AssertionError and does not skip.
    """
    from tests.ui.fleet import test_table_ui as table_ui

    monkeypatch.setattr(table_ui, "apply_filters", lambda *args, **kwargs: None)
    dashboard = SimpleNamespace(
        select_tab=Mock(),
        get_kpi_value=Mock(return_value=3),
        get_table_row_count=Mock(return_value=0),
    )
    with pytest.raises(AssertionError, match="no rows to click"):
        check_row_click(dashboard, {})


def test_row_click_skips_only_when_kpi_is_zero(monkeypatch):
    """Objective: The row-click check skips only when the in_use KPI is confirmed 0.

    Preconditions / Active Filters: Fake dashboard. dan+truck. KPI in_use=0. Rows=0.

    Test Steps:
    1. Run the row-click check with a zero KPI and no rows.

    Expected Result: The check skips with the zero-KPI reason.
    """
    from tests.ui.fleet import test_table_ui as table_ui

    monkeypatch.setattr(table_ui, "apply_filters", lambda *args, **kwargs: None)
    dashboard = SimpleNamespace(
        select_tab=Mock(),
        get_kpi_value=Mock(return_value=0),
        get_table_row_count=Mock(return_value=0),
    )
    with pytest.raises(pytest.skip.Exception, match="KPI in_use is 0"):
        check_row_click(dashboard, {})


def test_expand_fails_when_warehouse_has_subunits_and_control_missing():
    """Objective: A missing expand control fails when the warehouse has SubUnits.

    Preconditions / Active Filters: Fake chart probe returns absent.

    Test Steps:
    1. Require the expand control after a SubUnit read.

    Expected Result: The check raises AssertionError and does not skip.
    """
    dashboard = SimpleNamespace(probe_expand_hierarchy=Mock(return_value="absent"))
    with pytest.raises(AssertionError, match="הסתעפות is not available"):
        drilldown._require_expand_enabled(
            dashboard, segment_label="מחוז דן", expected_value=4
        )


def test_drilldown_skips_only_when_warehouse_has_no_subunits():
    """Objective: Drilldown skips only after the warehouse confirms there are no SubUnits.

    Preconditions / Active Filters: Empty SubUnit mapping from a successful warehouse read.

    Test Steps:
    1. Apply the SubUnit precondition with an empty mapping.

    Expected Result: The check skips with the no-SubUnits reason.
    """
    with pytest.raises(pytest.skip.Exception, match="No SubUnits"):
        drilldown._skip_unless_subunits({}, {"district": "dan"})


def test_tooltip_segment_missing_from_chart_fails(monkeypatch):
    """Objective: A warehouse segment that is absent from the chart fails the tooltip check.

    Preconditions / Active Filters: Fake chart with no matching title or text. Warehouse count=2.

    Test Steps:
    1. Compare one warehouse segment to the chart.

    Expected Result: The check raises AssertionError and does not skip.
    """
    from tests.ui.fleet import dashboard_validation as validation

    titles = SimpleNamespace(count=lambda: 0)
    section = SimpleNamespace(
        locator=lambda *_args, **_kwargs: titles,
        get_by_text=lambda *_args, **_kwargs: SimpleNamespace(count=lambda: 0),
    )
    dashboard = SimpleNamespace(chart_section=lambda _key: section)
    monkeypatch.setattr(validation, "get_chart_breakdown", lambda *args, **kwargs: {"דן": 2})
    with pytest.raises(AssertionError, match="not shown on chart"):
        assert_chart_tooltip_segment_matches_db(dashboard, object(), "unit", "דן")


def test_tooltip_sample_fails_when_no_warehouse_segment_is_on_the_chart(monkeypatch):
    """Objective: Tooltip sampling fails when warehouse segments are absent from the chart.

    Preconditions / Active Filters: Fake chart with no labels. Warehouse has one segment.

    Test Steps:
    1. Sample chart tooltips against the warehouse breakdown.

    Expected Result: The check raises AssertionError and does not skip.
    """
    from tests.ui.fleet import dashboard_validation as validation

    titles = SimpleNamespace(count=lambda: 0)
    section = SimpleNamespace(
        locator=lambda *_args, **_kwargs: titles,
        get_by_text=lambda *_args, **_kwargs: SimpleNamespace(count=lambda: 0),
    )
    dashboard = SimpleNamespace(
        chart_section=lambda _key: section,
        assert_chart_visible=lambda _key: None,
    )
    monkeypatch.setattr(validation, "get_chart_breakdown", lambda *args, **kwargs: {"דן": 2})
    with pytest.raises(AssertionError, match="appear as labels"):
        assert_chart_tooltips_match_db_sample(dashboard, object(), "unit")
