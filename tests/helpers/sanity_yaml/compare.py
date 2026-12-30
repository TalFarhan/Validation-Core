"""Compare a UI reading to a golden sanity tree."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace

from core.text import DEFAULT_TEXT, TextRules, normalize_text, numbers_equal, numeric_text, plain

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
    """Characters removed before exact numeric comparison.

    ``float_mode`` is ``strict`` for ``float(text)`` or ``extract`` for the
    first number found in the text.
    """

    integer_remove: tuple[str, ...] = (",", " ", "\u00a0", "\u202f")
    float_remove: tuple[str, ...] = (",", " ")
    float_mode: str = "strict"


PERCENT_NUMERIC = NumericRules(
    integer_remove=(",", " ", "%", "\u00a0", "\u202f"),
    float_remove=(",", " ", "%", "\u00a0", "\u202f"),
    float_mode="extract",
)


@dataclass(frozen=True)
class RowRules:
    """Match object rows by caller-selected identity fields.

    ``identity`` selects how ``fields`` are used:
    ``field`` uses the first field, ``candidate`` the first field present in
    the first golden row, ``composite`` every field, ``present`` the fields
    present in each row, ``inferred`` every scalar field outside ``measures``,
    and ``loose`` every field with prefix-tolerant matching.
    ``key_mode`` is ``text`` or ``number``.
    """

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
    identity: str = "field"
    key_mode: str = "text"
    measures: frozenset[str] = frozenset()
    fail_on_empty: bool = True
    require_mapping_rows: bool = False
    skip_non_mapping_rows: bool = False
    require_fields: bool = False
    fallback_keys: tuple[tuple[str, ...], ...] = ()
    prefix_fields: frozenset[str] = frozenset()
    collect_errors: bool = False


@dataclass(frozen=True)
class ComparisonRules:
    """Optional comparison rules. Omitting this configuration uses the default engine.

    ``value_mode``: ``display``, ``exact_numbers``, ``exact``,
    ``exact_folded``, or ``contains``.
    ``empty_mode``: ``fail_if_expected``, ``fail``, ``fail_if_meaningful``, or ``allow``.
    ``mapping_access``: ``mapping``, ``membership``, or ``direct``.
    ``root``: ``auto`` infers the shape from the expected value; ``mapping``,
    ``rows``, and ``scalar`` force one shape.
    """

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
    root: str = "auto"
    strict_types: bool = False
    missing_reason: str = ""
    masked_value: str | None = None
    key_text: TextRules | Callable | None = None
    raw_actual_keys: bool = False
    missing_keys_message: str = ""
    truncation_suffix: str = ""
    on_truncated: Callable[[str], None] | None = None


def has_comparable_data(expected, rules: ComparisonRules) -> bool:
    """False when every remaining leaf is null or under an ignored key."""
    if isinstance(expected, dict):
        return any(
            key not in rules.ignored_keys and value is not None
            and has_comparable_data(value, rules)
            for key, value in expected.items()
        )
    if isinstance(expected, list):
        return bool(expected)
    return expected is not None


def identity_value(value, rules: RowRules):
    """Comparable identity token for one row field."""
    if rules.key_mode == "number":
        if isinstance(value, (int, float)):
            return value
        digits = numeric_text(value, rules=rules.key_text)
        if re.fullmatch(r"-?\d+", digits):
            return int(digits)
        if re.fullmatch(r"-?\d+\.\d+", digits):
            return float(digits)
    return normalize_text(value, rules=rules.key_text)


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
        _walk(actual, expected, rules.path, context, section=True, rules=rules, text=rules.text,
              shape=rules.root)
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
        if message is None and missing and rules.missing_reason:
            message = f"{path}: {rules.missing_reason}"
        if message is None:
            shown = "null" if expected is None and rules.null_mode == "empty" else repr(expected)
            message = f"{path}: ui={actual!r} golden={shown}"
        raise AssertionError(message)
    _fail(path, expected, actual, context, missing=missing)


def _ignored(key, value, rules: ComparisonRules) -> bool:
    return key in rules.ignored_keys or (value is None and rules.null_mode == "ignore")


def _mapping_key(key, rules: ComparisonRules, *, observed: bool = False):
    if rules.key_text is None:
        return key
    if not (observed and rules.raw_actual_keys):
        key = str(key)
    if isinstance(rules.key_text, TextRules):
        return normalize_text(key, rules=rules.key_text)
    return rules.key_text(key)


def _empty_mapping(actual, expected, rules: ComparisonRules) -> bool:
    if actual:
        return False
    if rules.empty_mode == "fail":
        return True
    if rules.empty_mode == "fail_if_expected":
        return bool(expected)
    if rules.empty_mode == "fail_if_meaningful":
        return has_comparable_data(expected, rules)
    return False


def _walk(actual, expected, path: str, context: dict, *, section: bool,
          rules: ComparisonRules | None = None, text: TextRules | None = None,
          scalar: bool = False, shape: str = "auto") -> None:
    custom = rules is not None
    if shape == "scalar":
        scalar = True
    if expected is None and shape in ("auto", "scalar"):
        if not custom or rules.null_mode == "ignore":
            return
        if rules.null_mode == "empty":
            if normalize_text(actual, rules=replace(rules.text, quotes=())) != "":
                _mismatch(path, expected, actual, context, rules=rules)
            return
    if not scalar and (shape == "mapping" or (shape == "auto" and isinstance(expected, dict))):
        if not custom:
            if not _meaningful(expected):
                return
            if not isinstance(actual, dict):
                _fail(path, expected, "missing", context, missing=section)
        else:
            if rules.strict_types and not isinstance(actual, dict):
                _mismatch(path, expected, actual, context, missing=True, rules=rules)
            if _empty_mapping(actual, expected, rules):
                _mismatch(path, expected, actual, context, rules=rules)
            if rules.key_text is not None:
                actual = {_mapping_key(key, rules, observed=True): value for key, value in actual.items()}
            if rules.missing_keys_message:
                absent = [key for key in expected if _mapping_key(str(key) if rules.key_text else key, rules) not in actual]
                if absent:
                    _mismatch(path, expected, actual, context, rules=rules,
                              message=f"{path} {rules.missing_keys_message}: {absent!r}")
        for key, value in expected.items():
            lookup_key = key
            if not custom:
                if _skipped(key, expected) or value is None:
                    continue
                child_path = f"{path}.{key}" if path else str(key)
            else:
                if _ignored(key, value, rules):
                    continue
                child_path = f"{path}.{key}" if path else str(key)
                if rules.key_text is not None:
                    lookup_key = _mapping_key(str(key), rules)
            if not custom:
                present = key in actual
            elif rules.mapping_access == "membership":
                present = lookup_key in (actual or {})
            elif rules.mapping_access == "direct":
                present = lookup_key in actual
            else:
                present = isinstance(actual, dict) and lookup_key in actual
            if not present:
                if not custom:
                    if _meaningful(value):
                        _fail(child_path, value, "missing", context, missing=True)
                    continue
                if rules.mapping_access == "direct":
                    # Sorting keeps the original error for keys that cannot be ordered.
                    sorted(actual)
                _mismatch(child_path, value, "missing", context, missing=True, rules=rules)
            if custom:
                child_text = dict(rules.field_text).get(key, text)
                _walk(actual[lookup_key], value, child_path, context, section=False,
                      rules=rules, text=child_text,
                      scalar=rules.root == "mapping")
            else:
                _walk(actual.get(key), value, child_path, context, section=False)
        return
    if not scalar and (shape == "rows" or (
            isinstance(expected, list) and (not custom or rules.lists == "traverse"))):
        if custom:
            if rules.strict_types and not isinstance(actual, list):
                _mismatch(path, expected, actual, context, missing=True, rules=rules)
            rows = actual if rules.strict_types or shape == "rows" else actual or []
            _rows(rows, expected, path, context, rules=rules)
            return
        if not isinstance(actual, list):
            _fail(path, expected, "missing", context, missing=True)
        _rows(actual, expected, path, context)
        return
    if custom:
        _value(actual, expected, path, context, rules=rules, text=text)
    else:
        _value(actual, expected, path, context)


def _single_key(expected, path, row_rules: RowRules):
    key = row_rules.fields[0]
    if row_rules.identity == "candidate":
        first = expected[0] if expected else None
        key = row_rules.fields[-1]
        if isinstance(first, dict):
            key = next((name for name in row_rules.fields if name in first), key)
    for suffix, field in row_rules.path_rules:
        if path.endswith(suffix):
            key = field
            break
    return key


def _identity_fields(row, row_rules: RowRules):
    if row_rules.identity == "present":
        return [name for name in row_rules.fields if name in row]
    if row_rules.identity == "inferred":
        return [
            name for name, value in row.items()
            if value is not None and not isinstance(value, (dict, list, bool))
            and name not in row_rules.measures
        ]
    return list(row_rules.fields)


def _composite_key(row, fields, row_rules: RowRules, *, golden=False):
    return tuple(
        (name, identity_value(row[name] if golden and row_rules.require_golden_key else row.get(name), row_rules))
        for name in fields
    )


def _loose_match(actual, expected, row_rules: RowRules, suffix: str) -> bool:
    for name in row_rules.fields:
        gold, got = expected.get(name), actual.get(name)
        if isinstance(gold, int) and not isinstance(gold, bool):
            match = re.search(r"-?\d+", numeric_text(got, rules=row_rules.key_text))
            if not match or int(match.group(0)) != gold:
                return False
            continue
        wanted = normalize_text(gold, rules=row_rules.key_text)
        shown = normalize_text(got, rules=row_rules.key_text)
        if suffix and wanted.endswith(suffix):
            prefix = wanted[:-len(suffix)]
            if not (shown.startswith(prefix)
                    or prefix.startswith(shown[:max(len(shown) - len(suffix), 0)])
                    or wanted.startswith(shown.rstrip(suffix[-1]))):
                return False
        elif shown != wanted and not shown.startswith(wanted) and not wanted.startswith(shown):
            return False
    return True


def _row_matcher(actual, expected, path, row_rules: RowRules, rules: ComparisonRules):
    """Return a function mapping one golden row to ``(row_path, shown_key, match, known)``."""
    rows = actual if row_rules.require_mapping_rows else [row for row in actual if isinstance(row, dict)]

    def store(index, identity, row):
        if row_rules.duplicates == "first" and identity in index:
            return
        index[identity] = row

    if row_rules.identity in ("inferred", "loose"):
        def scan(gold, position):
            fields = _identity_fields(gold, row_rules)
            if row_rules.identity == "loose":
                row_path = f"{path}[{position}]"
                found = next((row for row in rows if _loose_match(row, gold, row_rules, rules.truncation_suffix)), None)
                return row_path, gold, found, "missing"
            wanted = _composite_key(gold, fields, row_rules, golden=True)
            found = next((row for row in rows if _composite_key(row, fields, row_rules) == wanted), None)
            shown = ",".join(f"{name}={gold[name]}" for name in fields)
            return (f"{path}[{shown}]" if fields else path), gold, found, "missing"
        return scan

    if row_rules.identity in ("composite", "present"):
        indexed = {}
        for row in rows:
            store(indexed, _composite_key(row, _identity_fields(row, row_rules), row_rules), row)

        def composite(gold, position):
            identity = _composite_key(gold, _identity_fields(gold, row_rules), row_rules, golden=True)
            if identity not in indexed and row_rules.identity == "composite":
                sorted(tuple(value for _, value in item) for item in indexed)
            shown = ",".join(f"{name}={value}" for name, value in identity)
            return f"{path}[{shown}]", identity, indexed.get(identity), list(indexed)
        return composite

    key = _single_key(expected, path, row_rules)
    identity_text = dict(row_rules.key_text_by_field).get(key, row_rules.key_text)

    def identify(row, golden=False):
        raw = row[key] if golden and row_rules.require_golden_key else row.get(key, "")
        return raw, normalize_text(raw, rules=identity_text)

    def fallback(row, fields):
        return tuple(normalize_text(row.get(name, ""), rules=row_rules.key_text) for name in fields)

    indexed = {}
    fallbacks = [{} for _ in row_rules.fallback_keys]
    actual_counts = Counter()
    for row in rows:
        identity = identify(row)[1]
        store(indexed, identity, row)
        actual_counts[identity] += 1
        for fields, index in zip(row_rules.fallback_keys, fallbacks):
            index[fallback(row, fields)] = row
    golden_counts = Counter(identify(gold, True)[1] for gold in expected) if fallbacks else Counter()

    def single(gold, position):
        raw, identity = identify(gold, True)
        shown_key = normalize_text(raw, rules=row_rules.key_text)
        row_path = f"{path}[{key}={shown_key}]"
        if fallbacks and (not identity or golden_counts[identity] > 1 or actual_counts[identity] > 1):
            found = None
            for fields, index in zip(row_rules.fallback_keys, fallbacks):
                found = index.get(fallback(gold, fields))
                if found is not None:
                    break
            last = row_rules.fallback_keys[-1]
            row_path = f"{path}[{','.join(f'{name}={value}' for name, value in zip(last, fallback(gold, last)))}]"
            return row_path, shown_key, found, "missing"
        if identity in indexed:
            return row_path, shown_key, indexed[identity], None
        return row_path, shown_key, None, sorted(indexed)
    return single


def _rows(actual: list, expected: list, path: str, context: dict,
          *, rules: ComparisonRules | None = None) -> None:
    custom = rules is not None and rules.rows is not None
    if not custom and not expected:
        return
    row_rules = rules.rows if custom else None
    if custom and row_rules.fail_on_empty and expected and not actual:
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
        locate = _row_matcher(actual, expected, path, row_rules, rules)
        overrides = dict(row_rules.field_text)
        errors: list[str] = []

        def attempt(check):
            if not row_rules.collect_errors:
                check()
                return
            try:
                check()
            except AssertionError as exc:
                errors.append(str(exc))

    for index, gold in enumerate(expected):
        if custom:
            if row_rules.skip_non_mapping_rows and not isinstance(gold, dict):
                continue
            row_path, shown_key, match, known = locate(gold, index)
            if match is None:
                attempt(lambda: _mismatch(row_path, shown_key, known, context, missing=True, rules=rules))
                continue
            for field, value in gold.items():
                if _ignored(field, value, rules):
                    continue
                field_path = f"{row_path}.{field}"
                if row_rules.require_fields and field not in match:
                    attempt(lambda: _mismatch(field_path, value, "missing", context, missing=True, rules=rules))
                    continue
                observed = match.get(field, row_rules.missing_value)
                field_text = overrides.get(field, row_rules.text)
                if field in row_rules.prefix_fields:
                    prefix = normalize_text(value, rules=field_text)
                    if prefix and normalize_text(observed, rules=field_text).startswith(prefix):
                        continue
                attempt(lambda: _walk(
                    observed,
                    value,
                    field_path,
                    context,
                    section=False,
                    rules=rules,
                    text=field_text,
                    scalar=not row_rules.nested,
                ))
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
    if custom and errors:
        raise AssertionError("\n".join(errors))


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


def _digits(raw, text: TextRules, remove) -> str:
    digits = normalize_text(raw, rules=text)
    for char in remove:
        digits = digits.replace(char, "")
    return digits


def _value(actual, expected, path: str, context: dict, *,
           rules: ComparisonRules | None = None, text: TextRules | None = None) -> None:
    if rules is not None:
        text = rules.text if text is None else text
        if rules.value_mode == "display":
            matched = normalize_text(actual, rules=text) == normalize_text(expected, rules=text)
        elif rules.value_mode == "exact":
            matched = actual == expected
        elif rules.value_mode == "exact_folded":
            if isinstance(expected, str) or isinstance(actual, str):
                matched = normalize_text(actual, rules=text) == normalize_text(expected, rules=text)
            else:
                matched = actual == expected
        elif rules.value_mode == "contains":
            matched = expected in actual
        elif rules.value_mode == "exact_numbers":
            if isinstance(expected, bool):
                matched = actual is expected
            elif rules.masked_value is not None and normalize_text(expected, rules=text) == rules.masked_value:
                shown = normalize_text(actual, rules=text)
                matched = bool(shown) and shown.lower() not in {"nan", "error"}
            elif isinstance(expected, int):
                match = re.search(r"-?\d+", _digits(actual, text, rules.numeric.integer_remove))
                parsed = int(match.group(0)) if match else actual
                matched = parsed == expected
            elif isinstance(expected, float):
                digits = _digits(actual, text, rules.numeric.float_remove)
                if rules.numeric.float_mode == "extract":
                    match = re.search(r"-?\d+(?:\.\d+)?", digits)
                    parsed = float(match.group(0)) if match else actual
                    matched = parsed == expected
                else:
                    matched = float(digits) == expected
            else:
                wanted = normalize_text(expected, rules=text)
                shown = normalize_text(actual, rules=text)
                suffix = rules.truncation_suffix
                if suffix and wanted.endswith(suffix):
                    matched = shown.startswith(wanted[:-len(suffix)])
                    if matched and rules.on_truncated is not None:
                        rules.on_truncated(path)
                else:
                    matched = shown == wanted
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
