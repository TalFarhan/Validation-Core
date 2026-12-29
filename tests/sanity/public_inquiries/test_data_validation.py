"""Hasbara checks against data/public_inquiries/db_sanity.yaml for October 2026."""

from pathlib import Path
import re

import pytest
import yaml

from reports.test_run_report import validation_step
from tests.sanity.public_inquiries.conftest import (
    public_inquiries_dashboard,
)

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "public_inquiries" / "db_sanity.yaml"
)
_BIDI_MARKS = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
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
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)["hasbara_dashboard"]


def _plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    text = "" if raw is None else str(raw)
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text.strip()


def assert_value(yaml_path: str, actual, expected) -> None:
    """Compare one golden node. Integers parse grouped digits. Strings stay display text."""
    if isinstance(expected, bool):
        assert actual is expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    if isinstance(expected, int):
        digits = _plain(actual).replace(",", "").replace(" ", "").replace("\u00a0", "")
        match = re.search(r"-?\d+", digits)
        parsed = int(match.group(0)) if match else actual
        assert parsed == expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    if isinstance(expected, float):
        digits = _plain(actual).replace(",", "").replace(" ", "")
        assert float(digits) == expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    assert _plain(actual) == _plain(expected), (
        f"{yaml_path}: ui={actual!r} golden={expected!r}"
    )


def _assert_feedback_rows(yaml_path: str, actual_rows: list, golden_rows: list) -> None:
    """Match each golden feedback row without depending on UI row order.

    ``request_id`` multiplicity is counted on the golden list and the UI list.
    A blank id, or an id that appears more than once on either list, matches
    on ``(request_id, phone_number)`` and then on ``phone_number``. A unique
    non-empty id matches on ``request_id``. Every field mismatch is collected
    before the assertion is raised.
    """

    def request_id(row: dict) -> str:
        return _plain(row.get("request_id", ""))

    def phone(row: dict) -> str:
        return _plain(row.get("phone_number", ""))

    golden_counts: dict[str, int] = {}
    for row in golden_rows:
        key = request_id(row)
        golden_counts[key] = golden_counts.get(key, 0) + 1
    actual_counts: dict[str, int] = {}
    for row in actual_rows:
        key = request_id(row)
        actual_counts[key] = actual_counts.get(key, 0) + 1
    def survey_sent(row: dict) -> str:
        return _plain(row.get("survey_sent_time", ""))

    by_id: dict[str, dict] = {}
    by_phone: dict[str, dict] = {}
    by_pair: dict[tuple[str, str], dict] = {}
    by_phone_survey: dict[tuple[str, str], dict] = {}
    for row in actual_rows:
        key = request_id(row)
        by_id.setdefault(key, row)
        by_phone[phone(row)] = row
        by_pair[(key, phone(row))] = row
        by_phone_survey[(phone(row), survey_sent(row))] = row
    if golden_rows and not actual_rows:
        raise AssertionError(f"{yaml_path}: ui=[] golden={golden_rows!r}")
    mismatches: list[str] = []
    for gold in golden_rows:
        key = request_id(gold)
        repeated = (
            not key
            or golden_counts.get(key, 0) > 1
            or actual_counts.get(key, 0) > 1
        )
        if repeated:
            actual = by_phone_survey.get((phone(gold), survey_sent(gold)))
            if actual is None:
                actual = by_pair.get((key, phone(gold)))
            if actual is None:
                actual = by_phone.get(phone(gold))
            lookup = f"phone_number={phone(gold)}"
        else:
            actual = by_id.get(key)
            lookup = f"request_id={key}"
        if actual is None:
            mismatches.append(
                f"{yaml_path}[{lookup}]: ui missing golden request_id={key!r}"
            )
            continue
        for field, value in gold.items():
            actual_value = actual.get(field, "")
            # Show as a table returns the full comment. A golden comment can
            # stop at the earlier on-canvas display width.
            if (
                field == "comments"
                and _plain(value)
                and _plain(actual_value).startswith(_plain(value))
            ):
                continue
            try:
                assert_value(f"{yaml_path}[{lookup}].{field}", actual_value, value)
            except AssertionError as exc:
                mismatches.append(str(exc))
    if mismatches:
        raise AssertionError("\n".join(mismatches))


def assert_rows(yaml_path: str, actual_rows: list, golden_rows: list, key: str) -> None:
    """Every golden row matches on key. Extra UI rows are ignored."""
    if golden_rows and not actual_rows:
        raise AssertionError(f"{yaml_path}: ui=[] golden={golden_rows!r}")
    indexed: dict[str, dict] = {}
    for row in actual_rows:
        indexed[_plain(row.get(key, ""))] = row
    for gold in golden_rows:
        row_key = _plain(gold[key])
        assert row_key in indexed, (
            f"{yaml_path}[{key}={row_key}]: ui={sorted(indexed)!r} golden={row_key!r}"
        )
        actual = indexed[row_key]
        for field, value in gold.items():
            assert_value(
                f"{yaml_path}[{key}={row_key}].{field}",
                actual.get(field, ""),
                value,
            )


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
        assert expected in text, (
            f"{prefix}.active_filters.{slicer_id}: ui={text!r} golden={expected!r}"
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
        assert_value(
            f"{prefix}.dashboard_info.date_range",
            page.read_date_range(),
            date_range,
        )


def _assert_tree(yaml_path: str, actual, expected) -> None:
    """Walk a golden mapping. An empty actual map fails when expected has keys."""
    if isinstance(expected, dict):
        if not actual:
            raise AssertionError(f"{yaml_path}: ui={actual!r} golden={expected!r}")
        for key, value in expected.items():
            assert key in actual, f"{yaml_path}.{key}: ui='missing' golden={value!r}"
            _assert_tree(f"{yaml_path}.{key}", actual[key], value)
        return
    assert_value(yaml_path, actual, expected)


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
        _assert_tree(f"{prefix}.kpi_metrics", page.read_kpi_metrics(), screen["kpi_metrics"])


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
                assert present == golden_names, (
                    f"{path}.series: ui={actual_names!r} golden={golden_names!r}"
                )
                assert got.get("x_axis_labels") == expected["x_axis_labels"], (
                    f"{path}.x_axis_labels: ui={got.get('x_axis_labels')!r} "
                    f"golden={expected['x_axis_labels']!r}"
                )
                continue
            assert_rows(path, actual.get(key) or [], expected, _CHART_KEYS[key])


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
        assert_rows(
            f"{prefix}.investigation_table_data",
            page.read_investigation_rows(),
            screen["investigation_table_data"],
            "request_id",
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
        _assert_tree(
            f"{prefix}.surveys_summary",
            page.read_satisfaction()["surveys_summary"],
            screen["surveys_summary"],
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
        assert_rows(
            f"{prefix}.message_reception.responses",
            page.read_satisfaction()["message_reception"]["responses"],
            message["responses"],
            "level",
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
            assert_rows(
                f"{prefix}.service_reception.questions[{index}].responses",
                page.read_satisfaction()["service_reception"]["responses"],
                item.get("responses") or [],
                "level",
            )
        assert_rows(
            f"{prefix}.leading_contact_channels",
            page.read_satisfaction()["leading_contact_channels"],
            screen["leading_contact_channels"],
            "channel",
        )
        assert_rows(
            f"{prefix}.platforms_breakdown",
            page.read_satisfaction()["platforms_breakdown"],
            screen["platforms_breakdown"],
            "platform",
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
            assert_value(
                f"{prefix}.dashboard_info.date_range",
                page.read_date_range(),
                date_range,
            )
    with validation_step("Compare Screen 4 feedback rows to the golden table data"):
        if not page.grid_is_rendered("screen_4"):
            raise AssertionError("Screen 4 feedback grid is not rendered")
        info = _dashboard_info(screen)
        _assert_info_fields(page, prefix, info, ("title", "platforms_included"))
        _assert_feedback_rows(
            f"{prefix}.feedback_investigation_table_data",
            page.read_feedback_rows(),
            screen["feedback_investigation_table_data"],
        )
