"""Hosen Screen 3 checks against data/hosen/db_sanity.yaml."""

from pathlib import Path

import pytest
import yaml

from reports.test_run_report import validation_step

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "hosen" / "db_sanity.yaml"
)
_BIDI_MARKS = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
_ROOT = "hosen_dashboard.screen_3_geographic_investigation"
_BLOCKS = (
    ("title", "title"),
    ("date_range", "date_range"),
    ("filters", "filters"),
    ("graphs.final_resilience_score", "final_resilience_score"),
    ("graphs.categories", "categories"),
)


def load_sanity_data() -> dict:
    """Load the hosen_dashboard block from the golden file."""
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)["hosen_dashboard"]


def _plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    text = "" if raw is None else str(raw)
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text.strip()


def _fold_quotes(text: str) -> str:
    """Treat ASCII quotes and Hebrew gershayim as the same character."""
    return _plain(text).replace("״", '"').replace("׳", "'")


def _lookup(node, path: str):
    """Walk a dotted path. Missing keys return None."""
    current = node
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _has_data(value) -> bool:
    """True when the golden node is a value the reader must return."""
    if value is None:
        return False
    if isinstance(value, (dict, list, str)):
        return len(value) > 0
    return True


def _empty(value) -> bool:
    """True when the reader returned nothing for a block."""
    if value is None:
        return True
    if isinstance(value, (dict, list, str)):
        return len(value) == 0
    return False


def _row_key(yaml_path: str) -> str:
    """Chart points match on date. Category charts match on title."""
    if yaml_path.endswith(".data"):
        return "date"
    return "title"


def assert_value(yaml_path: str, actual, expected, *, fold_quotes: bool = False) -> None:
    """Display text matches. YAML null matches an empty cell, not 0%."""
    if expected is None:
        assert _plain(actual) == "", f"{yaml_path}: ui={actual!r} golden=null"
        return
    left = _plain(actual)
    right = _plain(expected)
    if fold_quotes:
        left = _fold_quotes(left)
        right = _fold_quotes(right)
    assert left == right, f"{yaml_path}: ui={actual!r} golden={expected!r}"


def _assert_rows(yaml_path: str, actual_rows: list, golden_rows: list) -> None:
    """Every golden row matches. Extra UI rows are ignored."""
    if golden_rows and not actual_rows:
        raise AssertionError(f"{yaml_path}: ui=[] golden={golden_rows!r}")
    key = _row_key(yaml_path)
    indexed: dict[str, dict] = {}
    for row in actual_rows:
        if isinstance(row, dict):
            label = _plain(row.get(key, ""))
            if key == "title":
                label = _fold_quotes(label)
            indexed[label] = row
    for gold in golden_rows:
        row_key = _plain(gold.get(key, ""))
        lookup = _fold_quotes(row_key) if key == "title" else row_key
        assert lookup in indexed, (
            f"{yaml_path}[{key}={row_key}]: ui={sorted(indexed)!r} golden={row_key!r}"
        )
        actual = indexed[lookup]
        for field, value in gold.items():
            _assert_tree(
                f"{yaml_path}[{key}={row_key}].{field}",
                actual.get(field, ""),
                value,
                fold_quotes=field in ("title", "authority"),
            )


def _assert_tree(yaml_path: str, actual, expected, *, fold_quotes: bool = False) -> None:
    """Walk a golden mapping. An empty actual value fails when expected has data."""
    if isinstance(expected, dict):
        if expected and not actual:
            raise AssertionError(f"{yaml_path}: ui={actual!r} golden={expected!r}")
        for key, value in expected.items():
            assert isinstance(actual, dict) and key in actual, (
                f"{yaml_path}.{key}: ui='missing' golden={value!r}"
            )
            _assert_tree(
                f"{yaml_path}.{key}",
                actual[key],
                value,
                fold_quotes=fold_quotes or key in ("title", "authority"),
            )
        return
    if isinstance(expected, list):
        _assert_rows(yaml_path, actual or [], expected)
        return
    assert_value(yaml_path, actual, expected, fold_quotes=fold_quotes)


@pytest.mark.sanity
def test_hosen_screen3_matches_golden(hosen_status_dashboard):
    """Objective: Screen 3 title, date range, filters, and charts match the golden block.

    Preconditions / Active Filters: Hosen status dashboard fixture. Golden block
    hosen_dashboard.screen_3_geographic_investigation from data/hosen/db_sanity.yaml,
    including title, golden date range, and filters when present.

    Test Steps:
    1. Open the geographic screen and apply the golden date range and slicers.
    2. Wait for Screen 3 idle and read metrics from the UI.
    3. Compare each visible chart or table section to the golden block.

    Expected Result: Visible sections match the golden YAML. When every anchor is
    missing, pytest.skip with the Screen 3 anchors are not rendered message.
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
        skipped: list[str] = []
        checked: list[str] = []
        for path, section in _BLOCKS:
            golden = _lookup(expected, path)
            reading = _lookup(actual, path)
            yaml_path = f"{_ROOT}.{path}"
            if not page.screen_3_section_visible(section):
                skipped.append(section)
                continue
            checked.append(section)
            if _has_data(golden) and _empty(reading):
                raise AssertionError(f"{yaml_path}: ui={reading!r} golden={golden!r}")
            _assert_tree(yaml_path, reading, golden, fold_quotes=(path == "title"))
        if expected and skipped and not checked:
            pytest.skip("Screen 3 anchors are not rendered: " + ", ".join(skipped))
