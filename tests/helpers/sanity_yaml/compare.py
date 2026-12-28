"""Compare a UI reading to a golden sanity tree."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from core.text import DEFAULT_TEXT, TextRules, normalize_text, numbers_equal, plain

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


@dataclass(frozen=True)
class NumericRules:
    """Characters removed before exact numeric comparison."""

    integer_remove: tuple[str, ...] = (",", " ", "\u00a0", "\u202f")
    float_remove: tuple[str, ...] = (",", " ")


@dataclass(frozen=True)
class RowRules:
    """Match object rows by a caller-selected identity field."""

    fields: tuple[str, ...] = ()
    path_rules: tuple[tuple[str, str], ...] = ()
    key_text: TextRules = DEFAULT_TEXT
    key_text_by_field: tuple[tuple[str, TextRules], ...] = ()
    duplicates: str = "last"
    nested: bool = True
    string_lists: str = "rows"
    require_golden_key: bool = False
    text: TextRules = DEFAULT_TEXT
    field_text: tuple[tuple[str, TextRules], ...] = ()
    missing_value: object = ""


@dataclass(frozen=True)
class ComparisonRules:
    """Optional comparison rules. Omitting this configuration uses the default engine."""

    path: str = ""
    text: TextRules = DEFAULT_TEXT
    field_text: tuple[tuple[str, TextRules], ...] = ()
    ignored_keys: frozenset[str] = frozenset()
    null_mode: str = "compare"
    value_mode: str = "display"
    numeric: NumericRules = NumericRules()
    expand_views: bool = False
    empty_mode: str = "fail_if_expected"
    mapping_access: str = "mapping"
    rows: RowRules | None = None
    lists: str = "traverse"


def lookup(node, path: str):
    """Walk a dotted path. Missing keys return None."""
    current = node
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def has_data(value) -> bool:
    """True when the golden node is a value the reader must return."""
    if value is None:
        return False
    if isinstance(value, (dict, list, str)):
        return len(value) > 0
    return True


def is_empty(value) -> bool:
    """True when the reader returned nothing for a block."""
    if value is None:
        return True
    if isinstance(value, (dict, list, str)):
        return len(value) == 0
    return False


def assert_matches(
    actual, expected, context: dict, *, rules: ComparisonRules | None = None
) -> None:
    """Raise ``AssertionError`` on the first mismatch.

    ``context`` carries ``screen``, ``tab``, and ``filters``. View
    declarations are expanded before the leaf walk.
    """
    if rules is not None:
        if rules.expand_views:
            expected = _expand(expected)
            _reject_rows_when_table_hidden(actual, expected, "", context)
        _walk(actual, expected, rules.path, context, section=True, rules=rules, text=rules.text)
        return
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


def _mismatch(path, expected, actual, context, *, missing=False, rules=None, message=None):
    if rules is not None:
        if message is None:
            shown = "null" if expected is None and rules.null_mode == "empty" else repr(expected)
            message = f"{path}: ui={actual!r} golden={shown}"
        raise AssertionError(message)
    _fail(path, expected, actual, context, missing=missing)


def _walk(actual, expected, path: str, context: dict, *, section: bool,
          rules: ComparisonRules | None = None, text: TextRules | None = None,
          scalar: bool = False) -> None:
    custom = rules is not None
    if expected is None:
        if not custom or rules.null_mode == "ignore":
            return
        if rules.null_mode == "empty":
            if normalize_text(actual, rules=replace(rules.text, quotes=())) != "":
                _mismatch(path, expected, actual, context, rules=rules)
            return
    if not scalar and isinstance(expected, dict):
        if not custom:
            if not _meaningful(expected):
                return
            if not isinstance(actual, dict):
                _fail(path, expected, "missing", context, missing=section)
        elif rules.empty_mode == "fail_if_expected" and expected and not actual:
            _mismatch(path, expected, actual, context, rules=rules)
        for key, value in expected.items():
            if not custom:
                if _skipped(key, expected) or value is None:
                    continue
                child_path = f"{path}.{key}" if path else str(key)
            else:
                if key in rules.ignored_keys:
                    continue
                child_path = f"{path}.{key}"
            if not custom:
                present = key in actual
            elif rules.mapping_access == "membership":
                present = key in (actual or {})
            else:
                present = isinstance(actual, dict) and key in actual
            if not present:
                if not custom:
                    if _meaningful(value):
                        _fail(child_path, value, "missing", context, missing=True)
                    continue
                _mismatch(child_path, value, "missing", context, rules=rules)
            if custom:
                child_text = dict(rules.field_text).get(key, text)
                _walk(actual[key], value, child_path, context, section=False,
                      rules=rules, text=child_text)
            else:
                _walk(actual.get(key), value, child_path, context, section=False)
        return
    if not scalar and isinstance(expected, list) and (not custom or rules.lists == "traverse"):
        if custom:
            _rows(actual or [], expected, path, context, rules=rules)
            return
        if not isinstance(actual, list):
            _fail(path, expected, "missing", context, missing=True)
        _rows(actual, expected, path, context)
        return
    if custom:
        _value(actual, expected, path, context, rules=rules, text=text)
    else:
        _value(actual, expected, path, context)


def _rows(actual: list, expected: list, path: str, context: dict,
          *, rules: ComparisonRules | None = None) -> None:
    custom = rules is not None and rules.rows is not None
    if not custom and not expected:
        return
    row_rules = rules.rows if custom else None
    if custom and expected and not actual:
        _mismatch(path, expected, [], context, rules=rules, message=f"{path}: ui=[] golden={expected!r}")
    if not custom:
        string_membership = all(isinstance(item, str) for item in expected)
    else:
        string_membership = (
            row_rules.string_lists == "first_string"
            and bool(expected) and isinstance(expected[0], str)
        )
    if string_membership:
        normalize = (lambda item: normalize_text(item, rules=rules.text)) if custom else plain
        present = {normalize(item) for item in actual}
        for name in expected:
            if normalize(name) not in present:
                _mismatch(path, name, sorted(present), context, rules=rules)
        return
    if not custom and path.endswith(".data") and all(
        isinstance(item, (int, float)) and not isinstance(item, bool) for item in expected
    ):
        if len(actual) != len(expected):
            _fail(path, expected, actual, context, missing=False)
        for index, value in enumerate(expected):
            _value(actual[index], value, f"{path}[{index}]", context)
        return

    if custom:
        key = row_rules.fields[0]
        for suffix, field in row_rules.path_rules:
            if path.endswith(suffix):
                key = field
                break
        identity_text = dict(row_rules.key_text_by_field).get(key, row_rules.key_text)
        indexed = {}
        for row in actual:
            if isinstance(row, dict):
                identity = normalize_text(row.get(key, ""), rules=identity_text)
                if row_rules.duplicates == "first" and identity in indexed:
                    continue
                indexed[identity] = row

    for index, gold in enumerate(expected):
        if custom:
            raw_key = gold[key] if row_rules.require_golden_key else gold.get(key, "")
            shown_key = normalize_text(raw_key, rules=row_rules.key_text)
            identity = normalize_text(raw_key, rules=identity_text)
            row_path = f"{path}[{key}={shown_key}]"
            if identity not in indexed:
                _mismatch(row_path, shown_key, sorted(indexed), context, rules=rules)
            match = indexed[identity]
            overrides = dict(row_rules.field_text)
            for field, value in gold.items():
                if field in rules.ignored_keys:
                    continue
                _walk(
                    match.get(field, row_rules.missing_value),
                    value,
                    f"{row_path}.{field}",
                    context,
                    section=False,
                    rules=rules,
                    text=overrides.get(field, row_rules.text),
                    scalar=not row_rules.nested,
                )
            continue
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


def _value(actual, expected, path: str, context: dict, *,
           rules: ComparisonRules | None = None, text: TextRules | None = None) -> None:
    if rules is not None:
        text = rules.text if text is None else text
        if rules.value_mode == "display":
            matched = normalize_text(actual, rules=text) == normalize_text(expected, rules=text)
        elif rules.value_mode == "exact_numbers":
            if isinstance(expected, bool):
                matched = actual is expected
            elif isinstance(expected, int):
                digits = normalize_text(actual, rules=text)
                for char in rules.numeric.integer_remove:
                    digits = digits.replace(char, "")
                match = re.search(r"-?\d+", digits)
                parsed = int(match.group(0)) if match else actual
                matched = parsed == expected
            elif isinstance(expected, float):
                digits = normalize_text(actual, rules=text)
                for char in rules.numeric.float_remove:
                    digits = digits.replace(char, "")
                matched = float(digits) == expected
            else:
                matched = normalize_text(actual, rules=text) == normalize_text(expected, rules=text)
        else:
            raise ValueError(f"unknown comparison value mode: {rules.value_mode}")
        if not matched:
            _mismatch(path, expected, actual, context, rules=rules)
        return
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
