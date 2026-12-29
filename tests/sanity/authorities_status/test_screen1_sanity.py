"""Authorities Screen 1 checks against data/authorities_status/db_sanity.yaml."""

from pathlib import Path
import re

import pytest
import yaml

from reports.test_run_report import validation_step
from tests.helpers.sanity_yaml.sections import (
    missing_expected_sections,
    require_expected_sections,
)
from tests.sanity.authorities_status.conftest import (
    authorities_status_dashboard,
)

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "authorities_status" / "db_sanity.yaml"
)
_BIDI_MARKS = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
_ROOT = "dashboard"
BLOCK = "screen_1_national_status"
_SECTIONS = (
    "date",
    "filters",
    "survey_status",
    "authorities_status",
    "facilities",
    "missing_daily_report",
)


def load_sanity_data() -> dict:
    """Load the dashboard block from the golden file."""
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)["dashboard"]


def _plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    text = "" if raw is None else str(raw)
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text.strip()


def _labels(value) -> list[str]:
    """One slicer call per label. A list stays a list of labels."""
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def assert_value(yaml_path: str, actual, expected) -> None:
    """Integers parse grouped digits. Floats parse the displayed number."""
    if isinstance(expected, bool):
        assert actual is expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    if isinstance(expected, int) and not isinstance(expected, bool):
        digits = (
            _plain(actual)
            .replace(",", "")
            .replace(" ", "")
            .replace("\u00a0", "")
            .replace("\u202f", "")
        )
        match = re.search(r"-?\d+", digits)
        parsed = int(match.group(0)) if match else actual
        assert parsed == expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    if isinstance(expected, float):
        digits = (
            _plain(actual)
            .replace(",", "")
            .replace(" ", "")
            .replace("\u00a0", "")
            .replace("\u202f", "")
        )
        match = re.search(r"-?\d+(?:\.\d+)?", digits)
        parsed = float(match.group(0)) if match else actual
        assert parsed == expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    assert _plain(actual) == _plain(expected), (
        f"{yaml_path}: ui={actual!r} golden={expected!r}"
    )


def _assert_rows(yaml_path: str, actual_rows: list, golden_rows: list) -> None:
    """Every golden row matches. Extra UI rows are ignored."""
    if golden_rows and not actual_rows:
        raise AssertionError(f"{yaml_path}: ui=[] golden={golden_rows!r}")
    if golden_rows and isinstance(golden_rows[0], str):
        present = {_plain(item) for item in actual_rows}
        for name in golden_rows:
            assert _plain(name) in present, (
                f"{yaml_path}: ui={sorted(present)!r} golden={name!r}"
            )
        return
    key = "name" if golden_rows and isinstance(golden_rows[0], dict) and "name" in golden_rows[0] else "title"
    indexed: dict[str, dict] = {}
    for row in actual_rows:
        if isinstance(row, dict):
            indexed[_plain(row.get(key, ""))] = row
    for gold in golden_rows:
        row_key = _plain(gold.get(key, ""))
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


def _assert_tree(yaml_path: str, actual, expected) -> None:
    """Walk a golden mapping. An empty actual value fails when expected has data."""
    if isinstance(expected, dict):
        if expected and not actual:
            raise AssertionError(f"{yaml_path}: ui={actual!r} golden={expected!r}")
        for key, value in expected.items():
            assert key in (actual or {}), (
                f"{yaml_path}.{key}: ui='missing' golden={value!r}"
            )
            _assert_tree(f"{yaml_path}.{key}", actual[key], value)
        return
    if isinstance(expected, list):
        _assert_rows(yaml_path, actual or [], expected)
        return
    assert_value(yaml_path, actual, expected)


@pytest.mark.sanity
def test_authorities_screen1_matches_golden(authorities_status_dashboard):
    """Objective: Screen 1 matches dashboard.screen_1_national_status.

    Preconditions / Active Filters: Authorities status dashboard fixture. Golden
    block dashboard.screen_1_national_status from data/authorities_status/db_sanity.yaml,
    including golden date and filters when present.

    Test Steps:
    1. Apply the golden district, then each remaining slicer, then the report date.
    2. Wait for Screen 1 idle and live filter labels, then read metrics from the UI.
    3. Compare each visible section anchor to the golden block.

    Expected Result: Every section the golden record contains matches the UI.
    Any missing expected section fails, and the message lists every missing section.
    """
    page = authorities_status_dashboard
    expected = load_sanity_data().get(BLOCK) or {}
    filters = expected.get("filters") or {}
    district = filters.get("district") if isinstance(filters, dict) else None
    if district:
        with validation_step("Apply the golden district on Screen 1"):
            for label in _labels(district):
                page.select_screen_1_filter("district", label)
                page.wait_for_screen_1_idle()
    
    if isinstance(filters, dict):
        with validation_step("Apply each remaining golden slicer from the block"):
            for slicer_id, value in filters.items():
                if slicer_id == "district":
                    continue
                for label in _labels(value):
                    page.select_screen_1_filter(str(slicer_id), label)
                    page.wait_for_screen_1_idle()
    report_date = expected.get("date")
    if report_date:
        with validation_step("Apply the golden report date on Screen 1"):
            page.select_screen_1_filter("date", str(report_date))
            page.wait_for_screen_1_idle()
            page.wait_for_screen_1_filter_labels()

    with validation_step("Wait for Screen 1 idle before reading metrics"):
        page.wait_for_screen_1_idle()
        page.wait_for_screen_1_filter_labels()
    with validation_step("Read Screen 1 metrics from the UI"):
        actual = page.read_screen_1_metrics()
    with validation_step("Compare visible section anchors to the golden block"):
        require_expected_sections(
            f"{_ROOT}.{BLOCK}",
            missing_expected_sections(
                expected, _SECTIONS, page.section_anchor_visible
            ),
        )
        for key in _SECTIONS:
            if key not in expected:
                continue
            _assert_tree(f"{_ROOT}.{BLOCK}.{key}", actual.get(key), expected[key])
