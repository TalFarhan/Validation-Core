"""Hosen Screen 2 checks against data/hosen_status/db_sanity.yaml."""

from dataclasses import replace
from pathlib import Path

import pytest

from core.text import TRIM_QUOTED_TEXT, TRIM_TEXT
from reports.test_run_report import validation_step
from tests.helpers.sanity_yaml.compare import ComparisonRules, RowRules, assert_matches, has_data, is_empty, lookup
from tests.helpers.sanity_yaml.sections import require_expected_sections
from tests.helpers.sanity_yaml.loader import load_yaml

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "hosen_status" / "db_sanity.yaml"
)
_ROOT = "hosen_dashboard.screen_2_investigation"
_BLOCKS = (
    ("title", "title"),
    ("date", "date"),
    ("filters", "filters"),
    ("tables.authorities_breakdown_table", "authorities_breakdown_table"),
    ("tables.totals_row", "totals_row"),
    ("tables.trends_by_date_table", "trends_by_date_table"),
)


_TEXT = TRIM_TEXT
_QUOTED_TEXT = TRIM_QUOTED_TEXT
COMPARISON_RULES = ComparisonRules(
    text=_TEXT,
    field_text=(("title", _QUOTED_TEXT),),
    null_mode="empty",
    rows=RowRules(
        fields=("title",),
        path_rules=(
            ("authorities_breakdown_table", "authority"),
            ("trends_by_date_table", "creation_date"),
        ),
        key_text=_TEXT,
        text=_TEXT,
        nested=False,
    ),
)


def load_sanity_data() -> dict:
    """Load the hosen_dashboard block from the golden file."""
    return load_yaml(_GOLDEN_RECORD)["hosen_dashboard"]


@pytest.mark.sanity
def test_hosen_screen2_matches_golden(hosen_status_dashboard):
    """Objective: Screen 2 title, date, filters, and tables match the golden block.

    Preconditions / Active Filters: Hosen status dashboard fixture. Golden block
    hosen_dashboard.screen_2_investigation from data/hosen_status/db_sanity.yaml,
    including title, golden date, and filters when present.

    Test Steps:
    1. Open the investigation screen and apply the golden date and slicers.
    2. Wait for Screen 2 idle and read metrics from the UI.
    3. Compare each visible section to the golden block.

    Expected Result: Every section the golden record contains matches the UI.
    Any missing expected section fails, and the message lists every missing section.
    """
    page = hosen_status_dashboard
    expected = load_sanity_data().get("screen_2_investigation") or {}
    with validation_step("Open the investigation screen from the golden title"):
        page.open_investigation_screen(str(expected["title"]))
    with validation_step("Apply the golden report date and slicers on Screen 2"):
        report_date = expected.get("date")
        if report_date:
            page.select_screen_2_filter("date", str(report_date))
        filters = expected.get("filters") or {}
        for slicer_id, value in filters.items():
            page.select_screen_2_filter(str(slicer_id), str(value))
    with validation_step("Wait for Screen 2 idle and read metrics from the UI"):
        page.wait_for_screen_2_idle()
        actual = page.read_screen_2_metrics()
    with validation_step("Compare visible sections to the golden block"):
        missing = [
            section
            for path, section in _BLOCKS
            if lookup(expected, path) is not None
            and not page.screen_2_section_visible(section)
        ]
        require_expected_sections(_ROOT, missing)
        for path, section in _BLOCKS:
            golden = lookup(expected, path)
            if golden is None:
                continue
            reading = lookup(actual, path)
            yaml_path = f"{_ROOT}.{path}"
            if has_data(golden) and is_empty(reading):
                raise AssertionError(f"{yaml_path}: ui={reading!r} golden={golden!r}")
            assert_matches(
                reading,
                golden,
                {"screen": "screen_2_investigation"},
                rules=replace(
                    COMPARISON_RULES,
                    path=yaml_path,
                    text=_QUOTED_TEXT if path == "title" else _TEXT,
                ),
            )
