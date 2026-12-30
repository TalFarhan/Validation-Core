"""Authorities Screen 1 checks against data/authorities_status/db_sanity.yaml."""

from dataclasses import replace
from pathlib import Path

import pytest

from reports.test_run_report import validation_step
from tests.helpers.sanity_yaml.sections import (
    missing_expected_sections,
    require_expected_sections,
)
from tests.sanity.authorities_status.conftest import (
    authorities_status_dashboard,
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
    Path(__file__).resolve().parents[3] / "data" / "authorities_status" / "db_sanity.yaml"
)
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
    return load_yaml(_GOLDEN_RECORD)["dashboard"]


_GROUPING = (",", " ", "\u00a0", "\u202f")
# The last identity field is the fallback when the first golden row has none of the others.
COMPARISON_RULES = ComparisonRules(
    text=TRIM_TEXT,
    value_mode="exact_numbers",
    numeric=NumericRules(integer_remove=_GROUPING, float_remove=_GROUPING, float_mode="extract"),
    mapping_access="membership",
    rows=RowRules(
        fields=("name", "title"),
        identity="candidate",
        key_text=TRIM_TEXT,
        text=TRIM_TEXT,
        nested=False,
        string_lists="first_string",
    ),
)


def _labels(value) -> list[str]:
    """One slicer call per label. A list stays a list of labels."""
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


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
            assert_matches(
                actual.get(key),
                expected[key],
                {},
                rules=replace(COMPARISON_RULES, path=f"{_ROOT}.{BLOCK}.{key}"),
            )
