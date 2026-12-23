"""Compare a UI reading to a golden sanity tree."""

from __future__ import annotations

from tests.helpers.sanity_yaml.normalize import numbers_equal, plain

_SKIP = {
    "title",
    "view_code",
    "id",
    "kind",
    "parts",
    "join",
    "tags",
    "chart_type",
    "type",
    "direction",
    "theme",
    "has_table",
    "path_field",
    "aggregate",
    "overrides",
    "card_titles",
    "captions",
    "columns",
}
_MEASURES = {
    "value",
    "total",
    "percentage",
    "count",
    "score",
    "unit_size",
    "ready",
    "not_ready",
    "total_label",
    "establishment_year",
}
_MISSING_REASON = "העוגן לא נמצא ולכן הבלוק לא נבדק"


def assert_matches(actual, expected, context: dict) -> None:
    """Raise ``AssertionError`` on the first mismatch.

    ``context`` carries ``screen``, ``tab``, and ``filters``. View
    declarations are expanded before the leaf walk.
    """
    expected = _expand(expected)
    _reject_rows_when_table_hidden(actual, expected, "", context)
    _walk(actual, expected, "", context, section=True)


def _expand(node):
    """Replace view declarations with the concrete leaves they imply."""
    if isinstance(node, list):
        return [_expand(item) for item in node]
    if not isinstance(node, dict):
        return node
    expanded = {key: _expand(value) for key, value in node.items()}
    rows = expanded.get("rows")
    views = node.get("views")
    if isinstance(rows, list) and isinstance(views, dict):
        source = next((row for row in rows if isinstance(row, dict)), {})
        expanded["views"] = {
            name: _project(source, view)
            for name, view in views.items()
            if isinstance(view, dict)
        }
    return expanded


def _project(source: dict, view: dict) -> dict:
    """Build the expected view body from the source row and overrides."""
    kind = view.get("kind")
    overrides = view.get("overrides") if isinstance(view.get("overrides"), dict) else {}
    if kind == "summary":
        projected = {
            key: value
            for key, value in source.items()
            if key not in _SKIP
        }
        label = view.get("label")
        if isinstance(label, str):
            projected["label"] = label
        projected.update(overrides)
        return projected
    parts = view.get("parts") if isinstance(view.get("parts"), list) else []
    join = view.get("join") if isinstance(view.get("join"), str) else ""
    path_field = view.get("path_field")
    if kind == "composed_path":
        projected = {
            key: value
            for key, value in source.items()
            if key not in _SKIP
        }
        if isinstance(path_field, str) and path_field:
            projected[path_field] = join.join(
                str(source.get(part, "")) for part in parts
            )
        projected.update(overrides)
        return projected
    projected = dict(overrides)
    if isinstance(path_field, str) and path_field:
        projected[path_field] = join.join(str(source.get(part, "")) for part in parts)
    return projected


def _reject_rows_when_table_hidden(actual, expected, path: str, context: dict) -> None:
    if isinstance(expected, dict):
        if expected.get("has_table") is False and _has_rows(actual):
            _fail(path or "table", False, actual, context, missing=False)
        for key, value in expected.items():
            child = actual.get(key) if isinstance(actual, dict) else None
            child_path = f"{path}.{key}" if path else str(key)
            _reject_rows_when_table_hidden(child, value, child_path, context)
    elif isinstance(expected, list) and isinstance(actual, list):
        for index, value in enumerate(expected):
            child = actual[index] if index < len(actual) else None
            _reject_rows_when_table_hidden(child, value, f"{path}[{index}]", context)


def _has_rows(actual) -> bool:
    if isinstance(actual, list):
        return bool(actual)
    if not isinstance(actual, dict):
        return False
    for key in ("rows", "table"):
        value = actual.get(key)
        if key == "table" and isinstance(value, dict):
            if value.get("rows"):
                return True
        elif key == "rows" and value:
            return True
    return False


def _walk(actual, expected, path: str, context: dict, *, section: bool) -> None:
    if expected is None:
        return
    if isinstance(expected, dict):
        if not _meaningful(expected):
            return
        if not isinstance(actual, dict):
            _fail(path, expected, "missing", context, missing=section)
        for key, value in expected.items():
            if _skipped(key, expected) or value is None:
                continue
            child_path = f"{path}.{key}" if path else str(key)
            if key not in actual:
                if _meaningful(value):
                    _fail(child_path, value, "missing", context, missing=True)
                continue
            _walk(actual.get(key), value, child_path, context, section=False)
        return
    if isinstance(expected, list):
        if not isinstance(actual, list):
            _fail(path, expected, "missing", context, missing=True)
        _rows(actual, expected, path, context)
        return
    _value(actual, expected, path, context)


def _rows(actual: list, expected: list, path: str, context: dict) -> None:
    if not expected:
        return
    if all(isinstance(item, str) for item in expected):
        present = {plain(item) for item in actual}
        for name in expected:
            if plain(name) not in present:
                _fail(path, name, sorted(present), context, missing=False)
        return
    if path.endswith(".data") and all(
        isinstance(item, (int, float)) and not isinstance(item, bool) for item in expected
    ):
        if len(actual) != len(expected):
            _fail(path, expected, actual, context, missing=False)
        for index, value in enumerate(expected):
            _value(actual[index], value, f"{path}[{index}]", context)
        return
    for index, gold in enumerate(expected):
        if not isinstance(gold, dict):
            continue
        keys = _identity(gold)
        row_path = _row_path(path, gold, keys, index)
        if keys:
            match = next(
                (
                    row
                    for row in actual
                    if isinstance(row, dict) and _same_identity(row, gold, keys)
                ),
                None,
            )
        else:
            match = actual[index] if index < len(actual) and isinstance(actual[index], dict) else None
        if match is None:
            _fail(row_path, gold, "missing", context, missing=True)
        _walk(match, gold, row_path, context, section=False)


def _identity(row: dict) -> list[str]:
    keys: list[str] = []
    if row.get("id") not in (None, ""):
        return ["id"]
    for key, value in row.items():
        if key in _MEASURES or key in _SKIP or value is None:
            continue
        if isinstance(value, (dict, list, bool)):
            continue
        if plain(value) == "X":
            continue
        if isinstance(value, str):
            keys.append(key)
    return keys


def _same_identity(actual: dict, expected: dict, keys: list[str]) -> bool:
    for key in keys:
        if plain(actual.get(key)) != plain(expected.get(key)):
            return False
    return True


def _row_path(path: str, gold: dict, keys: list[str], index: int) -> str:
    if keys:
        shown = ",".join(f"{key}={gold.get(key)}" for key in keys)
        return f"{path}[{shown}]"
    return f"{path}[{index}]"


def _value(actual, expected, path: str, context: dict) -> None:
    if isinstance(expected, bool):
        if actual is not expected:
            _fail(path, expected, actual, context, missing=False)
        return
    if isinstance(expected, str) and plain(expected) == "X":
        text = plain(actual)
        if not text or text.lower() in {"nan", "error"}:
            _fail(path, expected, actual, context, missing=False)
        return
    if isinstance(expected, str) and expected == "":
        if plain(actual) != "":
            _fail(path, expected, actual, context, missing=False)
        return
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if not numbers_equal(expected, actual):
            _fail(path, expected, actual, context, missing=False)
        return
    if isinstance(expected, str) and (expected.endswith("%") or plain(actual).endswith("%")):
        if numbers_equal(expected, actual):
            return
    if plain(actual) != plain(expected):
        _fail(path, expected, actual, context, missing=False)


def _meaningful(expected) -> bool:
    if expected is None:
        return False
    if isinstance(expected, dict):
        return any(
            not _skipped(key, expected) and value is not None and _meaningful(value)
            for key, value in expected.items()
        )
    if isinstance(expected, list):
        return bool(expected)
    return True


def _skipped(key: str, parent: dict) -> bool:
    if key in _SKIP:
        return True
    if key != "label":
        return False
    return "has_table" in parent or "value" in parent or "kind" in parent


def _fail(path: str, expected, actual, context: dict, *, missing: bool) -> None:
    screen = context.get("screen") or ""
    tab = context.get("tab") or ""
    filters = context.get("filters") if isinstance(context.get("filters"), dict) else {}
    shown_actual = "missing" if actual == "missing" else repr(actual)
    shown_expected = "missing" if expected == "missing" else repr(expected)
    message = (
        f"{path}: expected={shown_expected} actual={shown_actual} "
        f"context=screen={screen} tab={tab} filters={filters!r}"
    )
    if missing:
        message += f" reason={_MISSING_REASON}"
    raise AssertionError(message)
