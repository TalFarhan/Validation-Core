"""Shared golden walk for authorities Screens 4–7."""

from dataclasses import replace
from pathlib import Path

from reports.test_run_report import validation_step
from tests.helpers.sanity_yaml.loader import load_yaml
from tests.helpers.sanity_yaml.compare import (
    PERCENT_NUMERIC,
    ComparisonRules,
    RowRules,
    assert_matches,
    has_comparable_data,
)
from core.text import TRIM_QUOTED_TEXT

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "authorities_status" / "db_sanity.yaml"
)
_SKIP = frozenset({"title", "screen_number", "view_mode", "type", "tab_name", "active_tab"})
_IDENTITY = (
    "רשות",
    "פער",
    "אזור_הנחייה",
    "role",
    "name",
    "date",
    "English_Date",
    "מחוז",
    "סיבות_לפערי_פתיחה",
    "תפקיד_נוסף",
)
_SCREENS = {
    "screen_4_protection_and_activation": ("open_screen_4", "read_screen_4_metrics"),
    "screen_5_tasks_and_targets": ("open_screen_5", "read_screen_5_metrics"),
    "screen_6_yaklar_attendance": ("open_screen_6", "read_screen_6_metrics"),
    "screen_7_educational_institutions": ("open_screen_7", "read_screen_7_metrics"),
}


COMPARISON_RULES = ComparisonRules(
    text=TRIM_QUOTED_TEXT,
    ignored_keys=_SKIP,
    null_mode="ignore",
    value_mode="exact_numbers",
    numeric=PERCENT_NUMERIC,
    masked_value="X",
    empty_mode="fail_if_meaningful",
    mapping_access="membership",
    rows=RowRules(
        fields=_IDENTITY,
        identity="present",
        key_text=TRIM_QUOTED_TEXT,
        text=TRIM_QUOTED_TEXT,
        string_lists="first_string",
        skip_non_mapping_rows=True,
    ),
)


def _load_block(block_name: str) -> dict:
    """One dashboard block from the golden file."""
    block = load_yaml(_GOLDEN_RECORD)["dashboard"].get(block_name) or {}
    if not isinstance(block, dict):
        raise AssertionError(f"dashboard.{block_name} is not a mapping")
    return block


def assert_screen_matches_golden(page, block_name: str) -> None:
    """Open one block, apply its filters, and compare every data key."""
    opener_name, reader_name = _SCREENS[block_name]
    expected = _load_block(block_name)
    title = expected.get("title")
    if title:
        with validation_step("Open the screen from the golden title"):
            getattr(page, opener_name)(str(title))
    with validation_step("Apply the golden date and slicers from the block"):
        page.apply_block_filters(expected)
        page.wait_for_block_idle()
    with validation_step("Read the screen metrics from the UI"):
        actual = getattr(page, reader_name)(expected)
    with validation_step("Compare visible sections to the golden block"):
        missing: list[str] = []
        for key, value in expected.items():
            path = f"dashboard.{block_name}.{key}"
            if key in _SKIP or value is None or not has_comparable_data(value, COMPARISON_RULES):
                continue
            if key not in actual:
                missing.append(key)
                continue
            assert_matches(actual.get(key), value, {}, rules=replace(COMPARISON_RULES, path=path))
        for key in missing:
            raise AssertionError(
                f"dashboard.{block_name}.{key}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
