"""Shared golden walk for authorities Screens 4–7."""

from pathlib import Path
import re

import yaml

from reports.test_run_report import validation_step

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "authorities_status" / "db_sanity.yaml"
)
_BIDI_MARKS = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
_SKIP = {"title", "screen_number", "view_mode", "type", "tab_name", "active_tab"}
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


def _plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    text = "" if raw is None else str(raw)
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text.strip()


def _fold_quotes(text: str) -> str:
    """Treat ASCII quotes and Hebrew gershayim as the same character."""
    return (
        _plain(text)
        .replace("\u05f4", '"')
        .replace("״", '"')
        .replace("\u05f3", "'")
        .replace("׳", "'")
    )


def _load_block(block_name: str) -> dict:
    """One dashboard block from the golden file."""
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        block = yaml.safe_load(handle)["dashboard"].get(block_name) or {}
    if not isinstance(block, dict):
        raise AssertionError(f"dashboard.{block_name} is not a mapping")
    return block


def _meaningful(expected) -> bool:
    """False when every remaining leaf is null or a locator key."""
    if isinstance(expected, dict):
        return any(
            key not in _SKIP and value is not None and _meaningful(value)
            for key, value in expected.items()
        )
    if isinstance(expected, list):
        return bool(expected)
    return expected is not None


def _assert_value(yaml_path: str, actual, expected) -> None:
    """Integers, floats, booleans, masked ``X``, and plain text."""
    if expected is None:
        return
    if isinstance(expected, bool):
        assert actual is expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    if _plain(expected) == "X":
        text = _plain(actual)
        assert text and text.lower() not in {"nan", "error"}, (
            f"{yaml_path}: ui={actual!r} golden={expected!r}"
        )
        return
    if isinstance(expected, int) and not isinstance(expected, bool):
        digits = (
            _plain(actual)
            .replace(",", "")
            .replace(" ", "")
            .replace("%", "")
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
            .replace("%", "")
            .replace("\u00a0", "")
            .replace("\u202f", "")
        )
        match = re.search(r"-?\d+(?:\.\d+)?", digits)
        parsed = float(match.group(0)) if match else actual
        assert parsed == expected, f"{yaml_path}: ui={actual!r} golden={expected!r}"
        return
    assert _fold_quotes(actual) == _fold_quotes(expected), (
        f"{yaml_path}: ui={actual!r} golden={expected!r}"
    )


def _row_key(row: dict) -> tuple:
    """Identity tuple for one golden or UI row."""
    return tuple((key, _fold_quotes(row.get(key, ""))) for key in _IDENTITY if key in row)


def _assert_rows(yaml_path: str, actual_rows: list, golden_rows: list) -> None:
    """Every golden row or string is present. Extra UI rows are ignored."""
    if golden_rows and not actual_rows:
        raise AssertionError(f"{yaml_path}: ui=[] golden={golden_rows!r}")
    if golden_rows and isinstance(golden_rows[0], str):
        present = {_fold_quotes(item) for item in actual_rows}
        for name in golden_rows:
            assert _fold_quotes(name) in present, (
                f"{yaml_path}: ui={sorted(present)!r} golden={name!r}"
            )
        return
    indexed: dict[tuple, dict] = {}
    for row in actual_rows:
        if isinstance(row, dict):
            indexed[_row_key(row)] = row
    for gold in golden_rows:
        if not isinstance(gold, dict):
            continue
        row_key = _row_key(gold)
        assert row_key in indexed, (
            f"{yaml_path}[{row_key!r}]: ui={list(indexed)!r} golden={row_key!r}"
        )
        actual = indexed[row_key]
        for field, value in gold.items():
            if field in _SKIP or value is None:
                continue
            _assert_tree(f"{yaml_path}[{row_key!r}].{field}", actual.get(field, ""), value)


def _assert_tree(yaml_path: str, actual, expected) -> None:
    """Walk a golden mapping. Null leaves and locator keys are not compared."""
    if expected is None:
        return
    if isinstance(expected, dict):
        if _meaningful(expected) and not actual:
            raise AssertionError(f"{yaml_path}: ui={actual!r} golden={expected!r}")
        for key, value in expected.items():
            if key in _SKIP or value is None:
                continue
            assert key in (actual or {}), (
                f"{yaml_path}.{key}: ui='missing' golden={value!r}"
            )
            _assert_tree(f"{yaml_path}.{key}", actual[key], value)
        return
    if isinstance(expected, list):
        _assert_rows(yaml_path, actual or [], expected)
        return
    _assert_value(yaml_path, actual, expected)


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
            if key in _SKIP or value is None or not _meaningful(value):
                continue
            if key not in actual:
                missing.append(key)
                continue
            _assert_tree(path, actual.get(key), value)
        for key in missing:
            raise AssertionError(
                f"dashboard.{block_name}.{key}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
