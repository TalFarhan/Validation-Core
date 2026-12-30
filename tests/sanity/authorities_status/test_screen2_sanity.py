"""Authorities Screen 2 checks against data/authorities_status/db_sanity.yaml."""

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
_BLOCK = "screen_2_service_targets"
_SECTIONS = (
    "date",
    "filters",
    "sector_profile",
    "protection_data",
    "service_targets",
    "data",
    "final_grade_trend",
    "table_data",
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
        fields=("name", "date", "English_Date", "מחוז", "title"),
        identity="candidate",
        key_text=TRIM_TEXT,
        text=TRIM_TEXT,
        nested=True,
        string_lists="first_string",
    ),
)


def _labels(value) -> list[str]:
    """One slicer call per label. A list stays a list of labels."""
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


@pytest.mark.sanity
def test_authorities_screen2_matches_golden(authorities_status_dashboard):
    """Objective: Screen 2 matches dashboard.screen_2_service_targets.

    Preconditions / Active Filters: Authorities status dashboard fixture. Golden
    block dashboard.screen_2_service_targets from data/authorities_status/db_sanity.yaml,
    including title, golden date, and filters when present.

    Test Steps:
    1. Open Screen 2 and apply the golden date and slicers from the block.
    2. Wait for Screen 2 idle and read metrics from the UI.
    3. Compare each visible section to the golden block.

    Expected Result: Every section the golden record contains matches the UI.
    Any missing expected section fails, and the message lists every missing section.
    """
    page = authorities_status_dashboard
    expected = load_sanity_data().get(_BLOCK) or {}
    title = expected.get("title")
    if title:
        with validation_step("Open Screen 2 from the golden title"):
            page.open_screen_2(str(title))
    report_date = expected.get("date")
    if report_date:
        with validation_step("Apply the golden report date on Screen 2"):
            page.select_screen_2_filter("date", str(report_date))
            page.wait_for_screen_2_idle()
    filters = expected.get("filters") or {}
    with validation_step("Apply each golden slicer from the block"):
        for slicer_id, value in filters.items():
            for label in _labels(value):
                page.select_screen_2_filter(str(slicer_id), label)
                page.wait_for_screen_2_idle()
    with validation_step("Wait for Screen 2 idle before reading metrics"):
        page.wait_for_screen_2_idle()
    with validation_step("Read Screen 2 metrics from the UI"):
        actual = page.read_screen_2_metrics()
    with validation_step("Compare visible sections to the golden block"):
        require_expected_sections(
            f"{_ROOT}.{_BLOCK}",
            missing_expected_sections(
                expected, _SECTIONS, page.screen_2_section_visible
            ),
        )
        for key in _SECTIONS:
            if key not in expected:
                continue
            assert_matches(
                actual.get(key),
                expected[key],
                {},
                rules=replace(COMPARISON_RULES, path=f"{_ROOT}.{_BLOCK}.{key}"),
            )
