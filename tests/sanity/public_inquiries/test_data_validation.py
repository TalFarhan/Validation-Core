"""Hasbara checks against data/public_inquiries/db_sanity.yaml for October 2026."""

from dataclasses import replace
from pathlib import Path

import pytest

from reports.test_run_report import validation_step
from tests.sanity.public_inquiries.conftest import (
    public_inquiries_dashboard,
)
from tests.helpers.sanity_yaml.loader import load_yaml
from tests.helpers.sanity_yaml.compare import (
    ComparisonRules,
    NumericRules,
    RowRules,
    assert_matches,
)
from core.text import TRIM_TEXT

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "public_inquiries" / "db_sanity.yaml"
)
_NAMED_SLICERS = ("hours", "language", "platform", "topic", "settlement")
_ROOT = "hasbara_dashboard"

_CHART_KEYS = {
    "written_media_breakdown": "platform",
    "language_breakdown": "language",
    "recurring_requests_breakdown": "type",
    "leading_topics": "topic",
}


def load_sanity_data() -> dict:
    """Load the hasbara_dashboard block from the golden file."""
    return load_yaml(_GOLDEN_RECORD)["hasbara_dashboard"]


COMPARISON_RULES = ComparisonRules(
    text=TRIM_TEXT,
    value_mode="exact_numbers",
    numeric=NumericRules(integer_remove=(",", " ", "\u00a0")),
    empty_mode="fail",
    mapping_access="direct",
    lists="scalar",
)
CONTAINS_RULES = ComparisonRules(value_mode="contains", root="scalar")
EXACT_RULES = ComparisonRules(value_mode="exact", root="scalar")
ROW_RULES = RowRules(
    key_text=TRIM_TEXT,
    text=TRIM_TEXT,
    nested=False,
    require_golden_key=True,
    require_mapping_rows=True,
)
# A blank or repeated request_id falls back to these keys, in order.
# Show as a table returns the full comment, so a golden comment may be a prefix.
FEEDBACK_RULES = replace(
    COMPARISON_RULES,
    root="rows",
    rows=replace(
        ROW_RULES,
        fields=("request_id",),
        require_golden_key=False,
        fallback_keys=(
            ("phone_number", "survey_sent_time"),
            ("request_id", "phone_number"),
            ("phone_number",),
        ),
        prefix_fields=frozenset({"comments"}),
        collect_errors=True,
    ),
)


def row_comparison_rules(key: str, path: str) -> ComparisonRules:
    """Rules for matching rows by one identity field. Extra UI rows are ignored."""
    return replace(COMPARISON_RULES, path=path, root="rows", rows=replace(ROW_RULES, fields=(key,)))


def _screen(screen_key: str) -> dict:
    return load_sanity_data()[screen_key]


def _dashboard_info(screen: dict) -> dict:
    """Nested dashboard_info, with a root date_range only when the nested one is absent."""
    raw = screen.get("dashboard_info")
    info = dict(raw) if isinstance(raw, dict) else {}
    nested = info.get("date_range")
    if not isinstance(nested, str) or not nested.strip():
        root = screen.get("date_range")
        if isinstance(root, str) and root.strip():
            info["date_range"] = root
    return info


def _apply_screen(page, screen_id: str, screen: dict) -> None:
    page.open_screen(screen_id)
    date_range = _dashboard_info(screen).get("date_range")
    if isinstance(date_range, str) and date_range.strip():
        page.apply_date_range(date_range)


def _assert_phrase(page, yaml_path: str, phrase) -> None:
    """A list is checked item by item. A string stays one phrase, including a legacy comma list."""
    if isinstance(phrase, list):
        assert page.items_are_visible(phrase), (
            f"{yaml_path}: ui='absent' golden={phrase!r}"
        )
        return
    text = phrase if isinstance(phrase, str) else ""
    assert page.phrase_is_visible(text), f"{yaml_path}: ui='absent' golden={phrase!r}"


def _assert_info_fields(page, prefix: str, info: dict, keys: tuple[str, ...]) -> None:
    """Assert dashboard_info phrases that are present. A missing key is skipped."""
    for key in keys:
        if key not in info:
            continue
        _assert_phrase(page, f"{prefix}.dashboard_info.{key}", info[key])


def _service_questions(service: dict) -> list:
    """Courtesy blocks. A questions list wins. A legacy active_tab map is one block."""
    if not isinstance(service, dict):
        return []
    questions = service.get("questions")
    if isinstance(questions, list):
        return [item for item in questions if isinstance(item, dict)]
    if "active_tab" in service or "question" in service:
        return [service]
    return []


def _assert_date_and_filters(page, screen_id: str, screen: dict, prefix: str) -> None:
    """Date range from YAML, then every active_filters value. הכל is not selected."""
    _apply_screen(page, screen_id, screen)
    active = screen.get("active_filters") or {}
    for slicer_id, expected in active.items():
        text = page.read_slicer_text(slicer_id)
        assert_matches(
            text,
            expected,
            {},
            rules=replace(CONTAINS_RULES, path=f"{prefix}.active_filters.{slicer_id}"),
        )
    for slicer_id in _NAMED_SLICERS:
        if slicer_id in active:
            continue
        if not page.slicer_is_visible(slicer_id):
            continue
        text = page.read_slicer_text(slicer_id)
        assert "הכל" in text, (
            f"{prefix}.active_filters.{slicer_id}: ui={text!r} golden='הכל'"
        )
    date_range = _dashboard_info(screen).get("date_range")
    if isinstance(date_range, str) and date_range.strip():
        assert_matches(
            page.read_date_range(),
            date_range,
            {},
            rules=replace(COMPARISON_RULES, path=f"{prefix}.dashboard_info.date_range"),
        )


@pytest.mark.sanity
def test_hasbara_screen1_filters_match_golden(public_inquiries_dashboard):
    """Objective: Screen 1 date range and default slicers match the golden active_filters.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_1_written_response from data/public_inquiries/db_sanity.yaml.

    Test Steps:
    1. Open Screen 1 and compare date range and slicer defaults to the golden block.

    Expected Result: UI date range and active_filters match the golden YAML,
    including הכל on slicers not listed in active_filters.
    """
    screen = _screen("screen_1_written_response")
    with validation_step(
        "Compare Screen 1 date range and slicers to the golden active_filters"
    ):
        _assert_date_and_filters(
            public_inquiries_dashboard,
            "screen_1",
            screen,
            f"{_ROOT}.screen_1_written_response",
        )


@pytest.mark.sanity
def test_hasbara_screen2_filters_match_golden(public_inquiries_dashboard):
    """Objective: Written-investigation tab keeps the golden date range and הכל slicers.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_2_written_response_investigation from data/public_inquiries/db_sanity.yaml.

    Test Steps:
    1. Open Screen 2 and compare date range and slicer defaults to the golden block.

    Expected Result: UI date range and active_filters match the golden YAML,
    including הכל on slicers not listed in active_filters.
    """
    screen = _screen("screen_2_written_response_investigation")
    with validation_step(
        "Compare Screen 2 date range and slicers to the golden active_filters"
    ):
        _assert_date_and_filters(
            public_inquiries_dashboard,
            "screen_2",
            screen,
            f"{_ROOT}.screen_2_written_response_investigation",
        )


@pytest.mark.sanity
def test_hasbara_screen3_filters_match_golden(public_inquiries_dashboard):
    """Objective: Satisfaction tab has a date range and no active_filters map.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_3_satisfaction_feedback from data/public_inquiries/db_sanity.yaml.

    Test Steps:
    1. Open Screen 3 and compare date range and slicer defaults to the golden block.
    2. Confirm the golden platforms_included phrase is visible.

    Expected Result: UI date range and slicers match the golden YAML. The
    platforms_included phrase appears on Screen 3.
    """
    screen = _screen("screen_3_satisfaction_feedback")
    prefix = f"{_ROOT}.screen_3_satisfaction_feedback"
    with validation_step(
        "Compare Screen 3 date range and slicers to the golden block"
    ):
        _assert_date_and_filters(
            public_inquiries_dashboard, "screen_3", screen, prefix
        )
    with validation_step("Confirm the golden platforms_included phrase is visible"):
        info = _dashboard_info(screen)
        _assert_info_fields(
            public_inquiries_dashboard,
            prefix,
            info,
            ("platforms_included",),
        )


@pytest.mark.sanity
def test_hasbara_screen4_filters_match_golden(public_inquiries_dashboard):
    """Objective: Feedback tab slicers, including settlement, stay on the golden defaults.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_4_feedback_investigation from data/public_inquiries/db_sanity.yaml.

    Test Steps:
    1. Open Screen 4 and compare date range and slicer defaults to the golden block.

    Expected Result: UI date range and active_filters match the golden YAML,
    including settlement and הכל on slicers not listed in active_filters.
    """
    screen = _screen("screen_4_feedback_investigation")
    with validation_step(
        "Compare Screen 4 date range and slicers to the golden active_filters"
    ):
        _assert_date_and_filters(
            public_inquiries_dashboard,
            "screen_4",
            screen,
            f"{_ROOT}.screen_4_feedback_investigation",
        )


@pytest.mark.sanity
def test_hasbara_screen1_kpi_match_golden(public_inquiries_dashboard):
    """Objective: Screen 1 KPI cards, title, and data source match the golden block.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_1_written_response date range applied on Screen 1.

    Test Steps:
    1. Open Screen 1 and apply the golden date range.
    2. Read KPI cards and compare title, data source, and kpi_metrics to the golden block.

    Expected Result: KPI cards and phrases match the golden YAML, or a failure when
    Screen 1 KPI cards are not rendered.
    """
    page = public_inquiries_dashboard
    screen = _screen("screen_1_written_response")
    prefix = f"{_ROOT}.screen_1_written_response"
    with validation_step("Open Screen 1 and apply the golden date range"):
        _apply_screen(page, "screen_1", screen)
    with validation_step(
        "Compare Screen 1 KPI cards and dashboard info to the golden block"
    ):
        if not page.kpi_cards_rendered():
            raise AssertionError("Screen 1 KPI cards are not rendered")
        info = _dashboard_info(screen)
        _assert_info_fields(page, prefix, info, ("title", "data_source"))
        assert_matches(
            page.read_kpi_metrics(),
            screen["kpi_metrics"],
            {},
            rules=replace(COMPARISON_RULES, path=f"{prefix}.kpi_metrics"),
        )


@pytest.mark.sanity
def test_hasbara_screen1_charts_match_golden(public_inquiries_dashboard):
    """Objective: Screen 1 charts match the golden block. The hourly trend checks labels only.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_1_written_response date range applied on Screen 1.

    Test Steps:
    1. Open Screen 1 and apply the golden date range.
    2. Read Screen 1 charts and compare each golden chart block to the UI.

    Expected Result: Each rendered chart matches the golden YAML. The hourly trend
    compares series names and x_axis_labels only. The test fails when no charts render.
    """
    page = public_inquiries_dashboard
    screen = _screen("screen_1_written_response")
    prefix = f"{_ROOT}.screen_1_written_response.charts"
    with validation_step("Open Screen 1 and apply the golden date range"):
        _apply_screen(page, "screen_1", screen)
    with validation_step("Compare Screen 1 charts to the golden block"):
        rendered = [key for key in screen["charts"] if page.chart_is_rendered(key)]
        if not rendered:
            raise AssertionError("Screen 1 charts are not rendered")
        actual = page.read_screen1_charts()
        for key, expected in screen["charts"].items():
            path = f"{prefix}.{key}"
            if not page.chart_is_rendered(key):
                raise AssertionError(f"{path}: ui='absent' golden={expected!r}")
            if key == "requests_by_hour_trend":
                got = actual.get(key) or {}
                if not got.get("x_axis_labels") and not got.get("series"):
                    raise AssertionError(f"{path}: ui=[] golden={expected!r}")
                golden_names = [item["name"] for item in expected["series"]]
                actual_names = [item["name"] for item in got.get("series", [])]
                present = [name for name in actual_names if name in golden_names]
                assert_matches(
                    present,
                    golden_names,
                    {},
                    rules=replace(EXACT_RULES, path=f"{path}.series"),
                )
                assert_matches(
                    got.get("x_axis_labels"),
                    expected["x_axis_labels"],
                    {},
                    rules=replace(EXACT_RULES, path=f"{path}.x_axis_labels"),
                )
                continue
            assert_matches(
                actual.get(key) or [],
                expected,
                {},
                rules=row_comparison_rules(_CHART_KEYS[key], path),
            )


@pytest.mark.sanity
def test_hasbara_screen2_investigation_rows_match_golden(public_inquiries_dashboard):
    """Objective: Investigation rows match on request_id, including handling time, platform, and topic.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_2_written_response_investigation date range on Screen 2.

    Test Steps:
    1. Open Screen 2 and apply the golden date range.
    2. Read investigation rows and compare each golden row to the UI grid.

    Expected Result: Investigation table rows match the golden YAML, or a failure
    when the Screen 2 investigation grid is not rendered.
    """
    page = public_inquiries_dashboard
    screen = _screen("screen_2_written_response_investigation")
    prefix = f"{_ROOT}.screen_2_written_response_investigation"
    with validation_step("Open Screen 2 and apply the golden date range"):
        _apply_screen(page, "screen_2", screen)
    with validation_step(
        "Compare Screen 2 investigation rows to the golden table data"
    ):
        if not page.grid_is_rendered("screen_2"):
            raise AssertionError("Screen 2 investigation grid is not rendered")
        info = _dashboard_info(screen)
        _assert_info_fields(page, prefix, info, ("title", "platforms_included"))
        assert_matches(
            page.read_investigation_rows(),
            screen["investigation_table_data"],
            {},
            rules=row_comparison_rules("request_id", f"{prefix}.investigation_table_data"),
        )


@pytest.mark.sanity
def test_hasbara_screen3_surveys_match_golden(public_inquiries_dashboard):
    """Objective: Survey summary cards match, including the comma string 1,062 and אין מידע.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_3_satisfaction_feedback date range on Screen 3.

    Test Steps:
    1. Open Screen 3 and apply the golden date range.
    2. Read satisfaction surveys_summary and compare to the golden block.

    Expected Result: Survey summary and dashboard info phrases match the golden YAML,
    or a failure when Screen 3 survey cards are not rendered.
    """
    page = public_inquiries_dashboard
    screen = _screen("screen_3_satisfaction_feedback")
    prefix = f"{_ROOT}.screen_3_satisfaction_feedback"
    with validation_step("Open Screen 3 and apply the golden date range"):
        _apply_screen(page, "screen_3", screen)
    with validation_step(
        "Compare Screen 3 survey summary cards to the golden block"
    ):
        if not page.phrase_is_visible("מוקד טלפוני") and not page.phrase_is_visible("בקרת איכות"):
            raise AssertionError("Screen 3 survey cards are not rendered")
        info = _dashboard_info(screen)
        _assert_info_fields(
            page, prefix, info, ("title", "data_source", "platforms_included")
        )
        assert_matches(
            page.read_satisfaction()["surveys_summary"],
            screen["surveys_summary"],
            {},
            rules=replace(COMPARISON_RULES, path=f"{prefix}.surveys_summary"),
        )


@pytest.mark.sanity
def test_hasbara_screen3_distributions_match_golden(public_inquiries_dashboard):
    """Objective: Helpfulness bars, the courtesy tab, channels, and platforms match the golden block.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_3_satisfaction_feedback date range on Screen 3.

    Test Steps:
    1. Open Screen 3 and apply the golden date range.
    2. Read distribution charts and compare message, service, channel, and platform data to golden.

    Expected Result: Distribution rows and questions match the golden YAML, or
    a failure when Screen 3 distribution charts are not rendered.
    """
    page = public_inquiries_dashboard
    screen = _screen("screen_3_satisfaction_feedback")
    prefix = f"{_ROOT}.screen_3_satisfaction_feedback"
    with validation_step("Open Screen 3 and apply the golden date range"):
        _apply_screen(page, "screen_3", screen)
    with validation_step(
        "Compare Screen 3 distribution charts to the golden block"
    ):
        rendered = [
            key
            for key in (
                "message_reception",
                "service_reception",
                "leading_contact_channels",
                "platforms_breakdown",
            )
            if page.chart_is_rendered(key)
        ]
        if not rendered:
            raise AssertionError("Screen 3 distribution charts are not rendered")
        message = screen["message_reception"]
        _assert_phrase(page, f"{prefix}.message_reception.question", message["question"])
        assert_matches(
            page.read_satisfaction()["message_reception"]["responses"],
            message["responses"],
            {},
            rules=row_comparison_rules("level", f"{prefix}.message_reception.responses"),
        )
        service = screen.get("service_reception") or {}
        for index, item in enumerate(_service_questions(service)):
            tab = item.get("active_tab")
            if isinstance(tab, str) and tab.strip():
                page.select_satisfaction_tab(tab)
            question = item.get("question")
            if isinstance(question, str):
                _assert_phrase(
                    page,
                    f"{prefix}.service_reception.questions[{index}].question",
                    question,
                )
            assert_matches(
                page.read_satisfaction()["service_reception"]["responses"],
                item.get("responses") or [],
                {},
                rules=row_comparison_rules("level", f"{prefix}.service_reception.questions[{index}].responses"),
            )
        assert_matches(
            page.read_satisfaction()["leading_contact_channels"],
            screen["leading_contact_channels"],
            {},
            rules=row_comparison_rules("channel", f"{prefix}.leading_contact_channels"),
        )
        assert_matches(
            page.read_satisfaction()["platforms_breakdown"],
            screen["platforms_breakdown"],
            {},
            rules=row_comparison_rules("platform", f"{prefix}.platforms_breakdown"),
        )


@pytest.mark.sanity
def test_hasbara_screen4_feedback_rows_match_golden(public_inquiries_dashboard):
    """Objective: Feedback rows match on request_id, or on phone_number when that id is blank or repeated.

    Preconditions / Active Filters: Public inquiries dashboard fixture. Golden
    hasbara_dashboard.screen_4_feedback_investigation date range on Screen 4.

    Test Steps:
    1. Open Screen 4 and apply the golden date range.
    2. Confirm the live date range matches the golden YAML.
    3. Read feedback rows and compare each golden row to the UI grid.

    Expected Result: Feedback table rows match the golden YAML, or a failure when
    the Screen 4 feedback grid is not rendered.
    """
    page = public_inquiries_dashboard
    screen = _screen("screen_4_feedback_investigation")
    prefix = f"{_ROOT}.screen_4_feedback_investigation"
    with validation_step("Open Screen 4 and apply the golden date range"):
        _apply_screen(page, "screen_4", screen)
        date_range = _dashboard_info(screen).get("date_range")
        if isinstance(date_range, str) and date_range.strip():
            assert_matches(
                page.read_date_range(),
                date_range,
                {},
                rules=replace(COMPARISON_RULES, path=f"{prefix}.dashboard_info.date_range"),
            )
    with validation_step("Compare Screen 4 feedback rows to the golden table data"):
        if not page.grid_is_rendered("screen_4"):
            raise AssertionError("Screen 4 feedback grid is not rendered")
        info = _dashboard_info(screen)
        _assert_info_fields(page, prefix, info, ("title", "platforms_included"))
        assert_matches(
            page.read_feedback_rows(),
            screen["feedback_investigation_table_data"],
            {},
            rules=replace(FEEDBACK_RULES, path=f"{prefix}.feedback_investigation_table_data"),
        )
