"""Hosen Screen 1 checks against data/hosen_status/db_sanity.yaml."""

from dataclasses import replace
from pathlib import Path

import pytest

from core.text import TRIM_TEXT
from reports.test_run_report import validation_step
from tests.helpers.sanity_yaml.compare import ComparisonRules, RowRules, assert_matches
from tests.helpers.sanity_yaml.loader import load_yaml
from tests.helpers.sanity_yaml.sections import (
    missing_expected_sections,
    require_expected_sections,
)
from tests.sanity.hosen_status.conftest import hosen_status_dashboard

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "hosen_status" / "db_sanity.yaml"
)
_ROOT = "hosen_dashboard"
_BLOCKS = ("survey_status", "kpis", "resilience_scores", "filters")
_SECTIONS = ("date", "filters", "survey_status", "kpis", "resilience_scores")


_TEXT = TRIM_TEXT
COMPARISON_RULES = ComparisonRules(
    text=_TEXT,
    value_mode="exact_numbers",
    mapping_access="membership",
    rows=RowRules(
        fields=("title",),
        path_rules=(("categories", "title"), ("resilience_scores", "authority")),
        key_text=_TEXT,
        text=_TEXT,
        nested=False,
        string_lists="first_string",
        require_golden_key=True,
    ),
)


def load_sanity_data() -> dict:
    """Load the hosen_dashboard block from the golden file."""
    return load_yaml(_GOLDEN_RECORD)["hosen_dashboard"]


@pytest.mark.sanity
def test_hosen_screen1_matches_golden(hosen_status_dashboard):
    """Objective: Screen 1 survey, KPIs, resilience rows, and filters match the golden block.

    Preconditions / Active Filters: Hosen status dashboard fixture. Golden block
    hosen_dashboard.screen_1_landing from data/hosen_status/db_sanity.yaml, including
    golden date and filters when present.

    Test Steps:
    1. Apply the golden report date and each golden slicer from the block.
    2. Wait for Screen 1 idle and read metrics from the UI.
    3. Compare each visible section anchor to the golden block.

    Expected Result: Every section the golden record contains matches the UI.
    Any missing expected section fails, and the message lists every missing section.
    """
    page = hosen_status_dashboard
    expected = load_sanity_data().get("screen_1_landing") or {}
    report_date = expected.get("date")
    with validation_step("Apply the golden report date and slicers on Screen 1"):
        if report_date:
            page.select_screen_1_filter("date", str(report_date))
        filters = expected.get("filters", {})
        for slicer_id, value in filters.items():
            page.select_screen_1_filter(str(slicer_id), str(value))
    with validation_step("Wait for Screen 1 idle and read metrics from the UI"):
        # Read metrics only after every golden filter has been applied.
        page.wait_for_screen_1_idle()
        actual = page.read_screen_1_metrics()
    with validation_step("Compare visible section anchors to the golden block"):
        for key in _BLOCKS:
            assert key in actual, f"{_ROOT}.screen_1_landing.{key}: ui='missing'"
        require_expected_sections(
            f"{_ROOT}.screen_1_landing",
            missing_expected_sections(
                expected, _SECTIONS, page.section_anchor_visible
            ),
        )
        for key in _SECTIONS:
            if key not in expected:
                continue
            path = f"{_ROOT}.screen_1_landing.{key}"
            assert_matches(
                actual.get(key),
                expected[key],
                {"screen": "screen_1_landing"},
                rules=replace(COMPARISON_RULES, path=path),
            )
