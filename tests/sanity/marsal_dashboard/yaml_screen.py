"""Golden walk for the Marsal dashboard block."""

from pathlib import Path
import re

import yaml

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "marsel" / "db_sanity.yaml"
)
_BIDI_MARKS = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
_SKIP = {
    "title",
    "label",
    "id",
    "chart_type",
    "type",
    "direction",
    "theme",
    "table_columns",
}
_MEASURES = {"value", "total", "percentage", "selected_value"}
_ANCHOR = "העוגן לא נמצא ולכן הבלוק לא נבדק"


def _plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    text = "" if raw is None else str(raw)
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text.strip()


def _fold_quotes(text: str) -> str:
    """Treat ASCII quotes and Hebrew gershayim as the same character."""
    return _plain(text).replace("\u05f4", '"').replace("״", '"')


def _anchor(path: str) -> AssertionError:
    return AssertionError(f"{path}: {_ANCHOR}")


def _mismatch(path: str, actual, expected) -> AssertionError:
    return AssertionError(f"{path}: ui={actual!r} golden={expected!r}")


def load_dashboard() -> dict:
    """The `dashboard` mapping from data/marsel/db_sanity.yaml."""
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    block = loaded.get("dashboard")
    if not isinstance(block, dict):
        raise AssertionError("dashboard is not a mapping")
    return block


def _numeric_text(raw) -> str:
    """Drop grouping characters and a trailing percent sign."""
    return (
        _plain(raw)
        .replace(",", "")
        .replace(" ", "")
        .replace("%", "")
        .replace("\u00a0", "")
        .replace("\u202f", "")
    )


def _ident_norm(value):
    """Identity token: numbers compare as numbers, text with quotes folded."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    digits = _numeric_text(value)
    if re.fullmatch(r"-?\d+", digits):
        return int(digits)
    if re.fullmatch(r"-?\d+\.\d+", digits):
        return float(digits)
    return _fold_quotes(_plain(value))


def _identity_keys(row: dict) -> list[str]:
    """Keys that locate a row. Measures, booleans, and nested values do not."""
    keys: list[str] = []
    for key, value in row.items():
        if value is None or isinstance(value, (dict, list, bool)):
            continue
        if key in _MEASURES:
            continue
        keys.append(key)
    return keys


def _row_key(row: dict, keys: list[str]) -> tuple:
    return tuple((key, _ident_norm(row.get(key))) for key in keys)


def _item_path(path: str, gold) -> str:
    if isinstance(gold, dict) and gold.get("id"):
        return f"{path}[{gold['id']}]"
    if isinstance(gold, dict):
        keys = _identity_keys(gold)
        if keys:
            shown = ",".join(f"{key}={gold[key]}" for key in keys)
            return f"{path}[{shown}]"
    return path


def _assert_value(path: str, actual, expected) -> None:
    """Integers, floats, booleans, masked ``X``, and plain text."""
    if expected is None:
        return
    if isinstance(expected, bool):
        if actual is not expected:
            raise _mismatch(path, actual, expected)
        return
    if _plain(expected) == "X":
        text = _plain(actual)
        if not text or text.lower() in {"nan", "error"}:
            raise _mismatch(path, actual, expected)
        return
    if isinstance(expected, int) and not isinstance(expected, bool):
        match = re.search(r"-?\d+", _numeric_text(actual))
        parsed = int(match.group(0)) if match else actual
        if parsed != expected:
            raise _mismatch(path, actual, expected)
        return
    if isinstance(expected, float):
        match = re.search(r"-?\d+(?:\.\d+)?", _numeric_text(actual))
        parsed = float(match.group(0)) if match else actual
        if parsed != expected:
            raise _mismatch(path, actual, expected)
        return
    if _fold_quotes(actual) != _fold_quotes(expected):
        raise _mismatch(path, actual, expected)


def _assert_rows(path: str, actual_rows: list, golden_rows: list) -> None:
    """Every golden row is present. Extra UI rows are ignored."""
    if golden_rows and isinstance(golden_rows[0], str):
        present = {_fold_quotes(item) for item in actual_rows}
        for name in golden_rows:
            if _fold_quotes(name) not in present:
                raise _mismatch(path, sorted(present), name)
        return
    for gold in golden_rows:
        if not isinstance(gold, dict):
            continue
        keys = _identity_keys(gold)
        wanted = _row_key(gold, keys)
        row_path = _item_path(path, gold)
        actual = next(
            (
                row
                for row in actual_rows
                if isinstance(row, dict) and _row_key(row, keys) == wanted
            ),
            None,
        )
        if actual is None:
            raise _anchor(row_path)
        for field, value in gold.items():
            if field in _SKIP or value is None:
                continue
            if field not in actual:
                raise _anchor(f"{row_path}.{field}")
            _assert_tree(f"{row_path}.{field}", actual.get(field), value)


def _assert_tree(path: str, actual, expected) -> None:
    """Walk a golden mapping. Null leaves and locator keys are not compared."""
    if expected is None:
        return
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            raise _anchor(path)
        comparable = [
            key
            for key, value in expected.items()
            if key not in _SKIP and value is not None
        ]
        if not comparable:
            return
        for key in comparable:
            if key not in actual:
                raise _anchor(f"{path}.{key}")
            _assert_tree(f"{path}.{key}", actual[key], expected[key])
        return
    if isinstance(expected, list):
        if not isinstance(actual, list):
            raise _anchor(path)
        _assert_rows(path, actual, expected)
        return
    _assert_value(path, actual, expected)


def assert_dashboard_matches(actual, expected: dict) -> None:
    """Compare one UI reading to the golden dashboard mapping."""
    if not isinstance(expected, dict):
        raise AssertionError("dashboard is not a mapping")
    _assert_tree("dashboard", actual, expected)
