"""Hosen Screen 3 checks against data/hosen_status/db_sanity.yaml."""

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
_ROOT = "hosen_dashboard.screen_3_geographic_investigation"
_BLOCKS = (
    ("title", "title"),
    ("date_range", "date_range"),
    ("filters", "filters"),
    ("graphs.final_resilience_score", "final_resilience_score"),
    ("graphs.categories", "categories"),
)


_TEXT = TRIM_TEXT
_QUOTED_TEXT = TRIM_QUOTED_TEXT
COMPARISON_RULES = ComparisonRules(
    text=_TEXT,
    field_text=(("title", _QUOTED_TEXT), ("authority", _QUOTED_TEXT)),
    null_mode="empty",
    rows=RowRules(
        fields=("title",),
        path_rules=((".data", "date"),),
        key_text=_TEXT,
        key_text_by_field=(("title", _QUOTED_TEXT),),
        text=_TEXT,
        field_text=(("title", _QUOTED_TEXT), ("authority", _QUOTED_TEXT)),
        nested=True,
    ),
)


def load_sanity_data() -> dict:
    """Load the hosen_dashboard block from the golden file."""
    return load_yaml(_GOLDEN_RECORD)["hosen_dashboard"]


@pytest.mark.sanity
def test_hosen_screen3_matches_golden(hosen_status_dashboard):
    """Objective: Screen 3 title, date range, filters, and charts match the golden block.

    Preconditions / Active Filters: Hosen status dashboard fixture. Golden block
    hosen_dashboard.screen_3_geographic_investigation from data/hosen_status/db_sanity.yaml,
    including title, golden date range, and filters when present.

    Test Steps:
    1. Open the geographic screen and apply the golden date range and slicers.
    2. Wait for Screen 3 idle and read metrics from the UI.
    3. Compare each visible chart or table section to the golden block.

    Expected Result: Every section the golden record contains matches the UI.
    Any missing expected section fails, and the message lists every missing section.
    """
    page = hosen_status_dashboard
    expected = load_sanity_data().get("screen_3_geographic_investigation") or {}
    with validation_step("Open the geographic screen from the golden title"):
        page.open_geographic_screen(str(expected["title"]))
    with validation_step(
        "Apply the golden date range and slicers on Screen 3"
    ):
        date_range = expected.get("date_range") or {}
        if date_range.get("start") and date_range.get("end"):
            page.select_screen_3_date_range(
                str(date_range["start"]), str(date_range["end"])
            )
        filters = expected.get("filters") or {}
        for slicer_id, value in filters.items():
            if value is None:
                continue
            page.select_screen_3_filter(str(slicer_id), str(value))
    with validation_step("Wait for Screen 3 idle and read metrics from the UI"):
        page.wait_for_screen_3_idle()
        actual = page.read_screen_3_metrics()
    with validation_step("Compare visible sections to the golden block"):
        missing = [
            section
            for path, section in _BLOCKS
            if lookup(expected, path) is not None
            and not page.screen_3_section_visible(section)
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
                {"screen": "screen_3_geographic_investigation"},
                rules=replace(
                    COMPARISON_RULES,
                    path=yaml_path,
                    text=_QUOTED_TEXT if path == "title" else _TEXT,
                ),
            )
