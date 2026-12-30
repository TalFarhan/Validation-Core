"""Replay comparison outcomes captured from the original sanity implementation."""

import copy
import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

_CASES_PATH = Path(__file__).parent / "data" / "sanity_comparison_cases.json"
_CASES = json.loads(_CASES_PATH.read_text(encoding="utf-8"))["cases"]
_GROUPS = list(dict.fromkeys(case["group"] for case in _CASES))


def _replay(case):
    args = copy.deepcopy(case["args"])
    kwargs = copy.deepcopy(case["kwargs"])
    module = importlib.import_module(case["module"])
    function = case["function"]
    if case["group"] in ("hosen1", "hosen2", "hosen3", "hosen4"):
        from dataclasses import replace

        from core.text import TRIM_QUOTED_TEXT, TRIM_TEXT, normalize_text
        from tests.helpers.sanity_yaml import compare

        if function == "_assert_tree":
            path, actual, expected = args
            rules = replace(module.COMPARISON_RULES, path=path)
            if kwargs.get("fold_quotes"):
                rules = replace(rules, text=TRIM_QUOTED_TEXT)
            return compare.assert_matches(actual, expected, {}, rules=rules)
        if function == "_plain":
            return normalize_text(*args, rules=TRIM_TEXT)
        if function == "_fold_quotes":
            return normalize_text(*args, rules=TRIM_QUOTED_TEXT)
        lookup_helpers = {
            "_lookup": compare.lookup,
            "_has_data": compare.has_data,
            "_empty": compare.is_empty,
        }
        if function in lookup_helpers:
            return lookup_helpers[function](*args, **kwargs)
        raise RuntimeError(f"No migrated mapping for {case['id']}: {function}")
    if case["group"] == "hosen-page":
        from core.text import TRIM_TEXT, TextRules, normalize_text

        rules = TRIM_TEXT
        if function == "_fold_quotes":
            rules = TextRules(
                quotes=("hebrew_double", "hebrew_single", "curly_double"),
                collapse_whitespace=False,
            )
        return normalize_text(*args, rules=rules)
    if case["function"] == "assert_chart_matches":
        dashboard = SimpleNamespace(read_chart_segments=lambda _: args[1])
        return module.assert_chart_matches(dashboard, args[0], args[2])
    if case["group"] in ("rescue", "shared") or function in ("assert_dashboard_matches", "assert_summary"):
        return getattr(module, function)(*args, **kwargs)
    return _replay_migrated(module, case["group"], function, args)


def _replay_migrated(module, group, function, args):
    from dataclasses import replace

    from core import text
    from tests.helpers.sanity_yaml import compare

    def matches(actual, expected, rules):
        return compare.assert_matches(actual, expected, {}, rules=rules)

    if function == "_plain":
        return text.normalize_text(*args, rules=text.TRIM_TEXT)
    if function == "_fold_quotes":
        return text.normalize_text(*args, rules=module.COMPARISON_RULES.text)
    if function == "_assert_tree":
        path, actual, expected = args
        return matches(actual, expected, replace(module.COMPARISON_RULES, path=path))
    if function == "_numeric_text":
        return text.numeric_text(*args, rules=text.TRIM_TEXT)
    if function == "_ident_norm":
        return compare.identity_value(*args, module.COMPARISON_RULES.rows)
    if function == "_assert_nested":
        actual, expected, *path = args
        rules = module.COMPARISON_RULES
        return matches(actual, expected, replace(rules, path=path[0]) if path else rules)
    if function == "_assert_golden_rows":
        actual, expected, fields, label = args
        return matches(actual, expected, module.row_comparison_rules(tuple(fields), label))
    if function == "_fold_compare":
        return text.normalize_text(*args, rules=text.WHITESPACE_TEXT)
    if function == "assert_rows":
        path, actual, expected, key = args
        return matches(actual, expected, module.row_comparison_rules(key, path))
    if function == "_assert_feedback_rows":
        path, actual, expected = args
        return matches(actual, expected, replace(module.FEEDBACK_RULES, path=path))
    if function == "normalize_label":
        return text.normalize_text(*args, rules=module.LABEL_TEXT)
    if function in ("_assert_golden_keys", "_assert_golden_entries"):
        return matches(*args, module.COMPARISON_RULES)
    if function == "to_page_date":
        return text.to_page_date(*args)
    if function == "_normalize_hierarchy_key":
        return text.normalize_text(*args, rules=module.HIERARCHY_KEY_TEXT)
    if function == "_normalize_date_key":
        return text.normalize_date_key(*args)
    raise RuntimeError(f"No migrated mapping for {group}: {function}")


def _outcome(case):
    try:
        value = _replay(case)
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException as exc:
        return {"status": "error", "exception": type(exc).__name__}
    return {"status": "ok", "value": value}


def _check_cases(cases):
    failures = []
    for case in cases:
        actual = _outcome(case)
        expected = case["outcome"]
        same_type = (
            actual["status"] != "ok"
            or expected["status"] != "ok"
            or type(actual.get("value")) is type(expected.get("value"))
        )
        if actual != expected or not same_type:
            failures.append(
                f"{case['id']} ({case['function']}, {case['label']}): "
                f"original={expected!r} current={actual!r}"
            )
    assert not failures, f"{len(failures)} replay mismatches:\n" + "\n".join(failures[:40])


def test_captured_cases_cover_all_yaml_dashboards():
    """Objective: The captured cases cover every YAML-based dashboard.

    Preconditions / Active Filters: Original outcomes are stored in the offline fixture.
    Test Steps: Read the dashboard groups and case identifiers.
    Expected Result: All nine dashboards are represented and every identifier is unique.
    """
    required = {
        "hosen1", "hosen2", "hosen3", "hosen4",
        "authorities1", "authorities2", "authorities3", "authorities4",
        "marsal", "credit", "public", "fleet", "alerts", "status", "rescue",
    }
    assert required <= set(_GROUPS)
    ids = [case["id"] for case in _CASES]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("group", _GROUPS)
def test_replay_original_comparison_outcomes(group):
    """Objective: Comparisons and normalization preserve the original offline outcomes.

    Preconditions / Active Filters: Original outcomes are stored in the offline fixture.
    Test Steps: Replay each captured case for the selected group.
    Expected Result: Returned values, success, failure, and exception types match the original.
    """
    _check_cases([case for case in _CASES if case["group"] == group])


@pytest.mark.parametrize("function", ["plain", "numeric_text", "parse_number", "numbers_equal"])
def test_shared_normalization_matches_original(function):
    """Objective: Existing shared normalization functions preserve their original results.

    Preconditions / Active Filters: Captured inputs include nulls, numbers, quotes, BiDi marks, and whitespace.
    Test Steps: Replay the captured cases for the selected normalization function.
    Expected Result: Every result matches the original output or exception.
    """
    cases = [
        case for case in _CASES
        if case["group"] == "shared" and case["function"] == function
    ]
    assert cases
    _check_cases(cases)


def test_normalization_reexports_identical_objects():
    """Objective: The compatibility module exports the shared normalization objects.

    Preconditions / Active Filters: Both normalization modules can be imported.
    Test Steps: Compare each exported function in the two modules.
    Expected Result: The four exported functions are identical objects.
    """
    from core import text
    from tests.helpers.sanity_yaml import normalize

    for name in ("plain", "numeric_text", "parse_number", "numbers_equal"):
        assert getattr(normalize, name) is getattr(text, name)


def test_bidi_removal_preserves_other_text():
    """Objective: Directional marks are removed without changing other text.

    Preconditions / Active Filters: Text contains directional marks and surrounding whitespace.
    Test Steps: Remove all standard marks, then remove only the right-to-left mark.
    Expected Result: Only the selected marks are removed and non-string input raises an error.
    """
    from core.text import BIDI_MARKS, RLM, strip_bidi

    assert BIDI_MARKS == ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
    assert RLM == "\u200f"
    assert strip_bidi(" " + "".join(BIDI_MARKS) + "א  ב ") == " א  ב "
    assert strip_bidi("\u200fא\u200e", marks=(RLM,)) == "א\u200e"
    with pytest.raises(AttributeError):
        strip_bidi(None)
    with pytest.raises(AttributeError):
        strip_bidi(None, marks=())


@pytest.mark.parametrize(
    "quotes, expected",
    [
        ((), 'א״ב׳ג “ד”'),
        (("hebrew_double",), 'א"ב׳ג “ד”'),
        (("hebrew_single",), "א״ב'ג “ד”"),
        (("hebrew_double", "hebrew_single"), 'א"ב\'ג “ד”'),
        (("curly_double",), 'א״ב׳ג "ד"'),
        (("hebrew_double", "hebrew_single", "curly_double"), 'א"ב\'ג "ד"'),
    ],
)
def test_trim_normalization_folds_selected_quotes(quotes, expected):
    """Objective: Trim-only normalization folds each quote type independently.

    Preconditions / Active Filters: Text contains Hebrew quotes, curly quotes, and internal whitespace.
    Test Steps: Normalize the text with the selected quote options.
    Expected Result: Surrounding whitespace and BiDi marks are removed, internal whitespace remains, and only selected quotes change.
    """
    from core.text import TextRules, normalize_text

    rules = TextRules(quotes=quotes, collapse_whitespace=False)
    assert normalize_text(' \u200fא״ב׳ג “ד”\u200e ', rules=rules) == expected
    assert normalize_text(None, rules=rules) == ""
    assert normalize_text(0, rules=rules) == "0"
    assert normalize_text(" a  b\u00a0c ", rules=rules) == "a  b\u00a0c"


def test_default_text_rules_are_immutable_and_preserve_defaults():
    """Objective: Default text rules preserve the existing shared normalization.

    Preconditions / Active Filters: The default frozen text rules are available.
    Test Steps: Normalize several values and attempt to modify the rules.
    Expected Result: Default results remain unchanged and modifying the rules fails.
    """
    from dataclasses import FrozenInstanceError

    from core.text import TextRules, normalize_text, plain

    rules = TextRules()
    for raw in (None, 0, False, 2.5, " \u200fא״ב׳ג\u00a0 “ד” "):
        assert normalize_text(raw) == normalize_text(raw, rules=rules) == plain(raw)
    assert plain(" \u200fא״ב׳ג\u00a0 “ד” ") == 'א"ב\'ג “ד”'
    with pytest.raises(FrozenInstanceError):
        rules.trim = False
    assert normalize_text(" a  b ", rules=TextRules(trim=False, collapse_whitespace=False)) == " a  b "


def test_load_yaml_returns_alternate_roots(tmp_path):
    """Objective: Shared loading returns the complete YAML document.

    Preconditions / Active Filters: Temporary UTF-8 YAML files contain alternate roots.
    Test Steps: Load an alternate root, a list, an empty file, and a dashboard document.
    Expected Result: The complete content is returned and dashboard loading retains its validation.
    """
    from tests.helpers.sanity_yaml.loader import load_dashboard, load_yaml

    path = tmp_path / "data.yaml"
    path.write_text("hosen_dashboard:\n  title: שלום\n", encoding="utf-8")
    assert load_yaml(path) == {"hosen_dashboard": {"title": "שלום"}}
    with pytest.raises(AssertionError, match="dashboard is not a mapping"):
        load_dashboard(path)
    path.write_text("- one\n- two\n", encoding="utf-8")
    assert load_yaml(path) == ["one", "two"]
    path.write_text("", encoding="utf-8")
    assert load_yaml(path) is None
    path.write_text("dashboard:\n  value: 1\n", encoding="utf-8")
    assert load_dashboard(path) == {"value": 1}


def test_load_yaml_propagates_errors(tmp_path):
    """Objective: Shared loading reports missing, invalid, and undecodable files.

    Preconditions / Active Filters: Temporary files are missing or contain invalid content.
    Test Steps: Load each file through the shared loader.
    Expected Result: The original file, YAML, or decoding error is raised.
    """
    import yaml

    from tests.helpers.sanity_yaml.loader import load_dashboard, load_yaml

    path = tmp_path / "missing.yaml"
    with pytest.raises(FileNotFoundError):
        load_yaml(path)
    with pytest.raises(AssertionError, match="file is missing"):
        load_dashboard(path)
    path.write_text("root: [unclosed", encoding="utf-8")
    with pytest.raises(yaml.YAMLError):
        load_yaml(path)
    path.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(UnicodeDecodeError):
        load_yaml(path)


@pytest.mark.parametrize("screen", [1, 2, 3, 4])
def test_hosen_preserves_titles_nulls_and_last_duplicate(screen):
    """Objective: Each Hosen screen preserves its title, null, and duplicate-row checks.

    Preconditions / Active Filters: The selected Hosen screen provides its comparison rules.
    Test Steps: Compare titles, null values, and rows with duplicate identities.
    Expected Result: Changed titles fail, null handling matches the screen, and the last duplicate row is used.
    """
    from dataclasses import replace

    from tests.helpers.sanity_yaml.compare import assert_matches

    module = importlib.import_module(f"tests.sanity.hosen_status.test_screen{screen}_sanity")
    rules = replace(module.COMPARISON_RULES, path="root")
    with pytest.raises(AssertionError, match=r"root\.title"):
        assert_matches({"title": "changed"}, {"title": "original"}, {}, rules=rules)

    if screen == 1:
        assert_matches(None, None, {}, rules=rules)
        with pytest.raises(AssertionError):
            assert_matches("value", None, {}, rules=rules)
    else:
        assert_matches("", None, {}, rules=rules)
        assert_matches("\u200f ", None, {}, rules=rules)
        with pytest.raises(AssertionError, match="root"):
            assert_matches(0, None, {}, rules=rules)

    key = "authority" if screen == 4 else "title"
    expected = [{key: "a", "value": "1"}]
    good = {key: "a", "value": "1"}
    bad = {key: "a", "value": "2"}
    assert_matches([bad, good], expected, {}, rules=rules)
    with pytest.raises(AssertionError):
        assert_matches([good, bad], expected, {}, rules=rules)


def test_custom_comparison_ignores_only_configured_keys():
    """Objective: Custom rules exclude configured keys and preserve default behavior.

    Preconditions / Active Filters: A mapping contains a title and a value.
    Test Steps: Compare the mapping with default rules, custom rules, and custom ignored keys.
    Expected Result: Only configured or default metadata keys are ignored, and inputs remain unchanged.
    """
    from dataclasses import FrozenInstanceError

    from core.text import TRIM_TEXT
    from tests.helpers.sanity_yaml.compare import ComparisonRules, RowRules, assert_matches

    rules = ComparisonRules(path="root", text=TRIM_TEXT, rows=RowRules(fields=("title",)))
    actual = {"title": "changed", "value": "1"}
    expected = {"title": "original", "value": "1"}
    before = copy.deepcopy((actual, expected))
    assert_matches(actual, expected, {})
    assert_matches(actual, expected, {}, rules=None)
    with pytest.raises(AssertionError, match=r"root\.title"):
        assert_matches(actual, expected, {}, rules=rules)
    ignored = ComparisonRules(text=TRIM_TEXT, ignored_keys=frozenset({"title"}))
    assert_matches(actual, expected, {}, rules=ignored)
    with pytest.raises(AssertionError):
        assert_matches({"title": "changed", "value": "2"}, expected, {}, rules=ignored)
    assert (actual, expected) == before
    with pytest.raises(FrozenInstanceError):
        rules.path = "other"
    with pytest.raises(FrozenInstanceError):
        rules.rows.nested = False
    with pytest.raises(TypeError):
        assert_matches(actual, expected, {}, rules)


def test_default_comparison_remains_unchanged():
    """Objective: The default comparison engine retains its original rescue behavior.

    Preconditions / Active Filters: Original default comparison outcomes are recorded.
    Test Steps: Replay every default comparison case through the three-argument public function.
    Expected Result: Every outcome and exception type matches the original.
    """
    from tests.helpers.sanity_yaml.compare import assert_matches

    cases = [case for case in _CASES if case["kind"] == "default"]
    assert cases
    _check_cases(cases)
    assert_matches({"title": "a"}, {"title": "b", "value": None}, {})


@pytest.mark.parametrize("screen", [1, 2, 3, 4])
def test_hosen_sanity_test_uses_screen_rules(screen, monkeypatch):
    """Objective: Each Hosen sanity test compares its visible sections with the shared engine.

    Preconditions / Active Filters: A fake dashboard returns the screen's golden data.
    Test Steps: Run the sanity test with matching data, then change the data and run it again.
    Expected Result: Matching data passes, changed data fails, and every comparison uses the original path.
    """
    from unittest.mock import MagicMock

    module = importlib.import_module(f"tests.sanity.hosen_status.test_screen{screen}_sanity")
    data = module.load_sanity_data()
    screen_key = next(key for key in data if key.startswith(f"screen_{screen}_"))
    reading = copy.deepcopy(data[screen_key])
    page = MagicMock()
    getattr(page, f"read_screen_{screen}_metrics").return_value = reading
    calls = []
    original = module.assert_matches

    def record(actual, expected, context, *, rules):
        calls.append((rules.path, rules.text))
        return original(actual, expected, context, rules=rules)

    monkeypatch.setattr(module, "assert_matches", record)
    test = getattr(module, f"test_hosen_screen{screen}_matches_golden")
    test(page)
    assert calls
    assert all(path.startswith(f"hosen_dashboard.{screen_key}.") for path, _ in calls)

    from core.text import TRIM_QUOTED_TEXT

    for path, text in calls:
        if screen > 1 and path.endswith(".title"):
            assert text == TRIM_QUOTED_TEXT

    if screen == 1:
        reading["kpis"] = {"unexpected": "changed"}
    else:
        reading["title"] = "__changed_title__"
    with pytest.raises(AssertionError):
        test(page)


def test_hosen_page_preserves_quote_folding():
    """Objective: The Hosen page folds Hebrew quotes and curly double quotes.

    Preconditions / Active Filters: Labels contain different quotation marks.
    Test Steps: Generate label spellings through the Hosen page.
    Expected Result: Hebrew and curly double quotes produce the same folded spelling.
    """
    page = importlib.import_module("pages.hosen_status.page")
    variants = getattr(page, "quote_variants")
    for label in ('א״ב', "א“ב", "א”ב", 'א"ב'):
        assert 'א"ב' in variants(label)
    assert "א'ב" in variants("א׳ב")
    assert not hasattr(page, "_BIDI")


def _class_chars(pattern):
    import re

    found = set()
    for start, end in re.findall(r"\\u([0-9a-f]{4})(?:-\\u([0-9a-f]{4}))?", pattern):
        found.update(range(int(start, 16), int(end or start, 16) + 1))
    return found


@pytest.mark.parametrize(
    "name, original",
    [
        ("standard", r"\u200e\u200f\u202a-\u202c"),
        ("embedding", r"\u200e\u200f\u202a-\u202e"),
        ("extended", r"\u200e\u200f\u202a-\u202e\u2066-\u2069"),
        ("format", r"\u200b\u200c\u200d\u2060\ufeff\u00ad"),
        ("extended_format", r"\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\u2060\ufeff\u00ad"),
        ("extended_zero_width", r"\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff"),
    ],
)
def test_generated_bidi_patterns_match_original_scripts(name, original):
    """Objective: Generated browser character classes cover the original characters.

    Preconditions / Active Filters: The original character class from the browser scripts.
    Test Steps: Render a placeholder and expand both character classes.
    Expected Result: Both classes contain the same characters and unknown placeholders fail.
    """
    from core.text import render_bidi_patterns

    rendered = render_bidi_patterns("/[{{bidi:" + name + "}}]/g")
    assert rendered.startswith("/[\\u") and _class_chars(rendered) == _class_chars(original)
    with pytest.raises(ValueError, match="unknown bidi placeholder"):
        render_bidi_patterns("[{{bidi:missing}}]")


def test_browser_scripts_have_no_unresolved_bidi_placeholders():
    """Objective: Every browser script receives its generated character classes.

    Preconditions / Active Filters: Authorities script assets and inline page scripts.
    Test Steps: Load each script through its owning module.
    Expected Result: No placeholder remains in a loaded script.
    """
    root = Path(__file__).resolve().parents[2] / "pages" / "authorities_status" / "js"
    common = importlib.import_module("pages.authorities_status.common")
    scripts = [common.load_script(path.relative_to(root).as_posix()) for path in root.rglob("*.js")]
    for name in ("marsal", "public_inquiries", "rescue_capabilities"):
        for path in (root.parents[1] / name).glob("*.py"):
            module = importlib.import_module(f"pages.{name}.{path.stem}")
            scripts += [value for key, value in vars(module).items() if key.endswith("_JS") and isinstance(value, str)]
    assert any("\\u200e" in script for script in scripts)
    assert not any("{{bidi:" in script for script in scripts)


def test_reader_text_rules_preserve_reader_behavior():
    """Objective: Shared reader normalization keeps each reader's original output.

    Preconditions / Active Filters: Labels contain BiDi marks, doubled text, and quotes.
    Test Steps: Normalize the labels with the rules used by each reader.
    Expected Result: Each output matches the behavior of the replaced local helper.
    """
    from core.text import dedupe_doubled, normalize_text

    def rules(module, name):
        return getattr(importlib.import_module(module), name)

    assert dedupe_doubled("aa") == "aa" and dedupe_doubled("abab") == "ab"
    assert normalize_text(0, rules=rules("core.components.visual_table", "CELL_TEXT")) == ""
    assert normalize_text(" aa ", rules=rules("pages.alerts_analysis.population_page", "CELL_TEXT")) == "a"
    assert normalize_text("\u200fa\u00a0b a b", rules=rules("pages.credit_consumption.page", "CELL_TEXT")) == "a b a b"
    assert normalize_text("a״b", rules=rules("pages.credit_consumption.page", "LABEL_TEXT")) == 'a"b'
    assert normalize_text(" abab\u200f", rules=rules("pages.public_inquiries.page", "CELL_TEXT")) == "ab"
    with pytest.raises(TypeError):
        normalize_text(5, rules=rules("pages.public_inquiries.page", "SPACE_TEXT"))
    assert normalize_text('" a\'\'b "', rules=rules("pages.rescue_capabilities.page", "_UNQUOTED_TEXT")) == " ab "


def test_fallback_row_matching_collects_every_mismatch():
    """Objective: Repeated identities use fallback keys and report all mismatches together.

    Preconditions / Active Filters: Two feedback rows share one request id.
    Test Steps: Compare matching rows, then rows with two changed fields.
    Expected Result: Rows match by fallback keys, comments match by prefix, and both mismatches are reported.
    """
    from tests.helpers.sanity_yaml.compare import assert_matches

    rules = importlib.import_module("tests.sanity.public_inquiries.test_data_validation").FEEDBACK_RULES
    expected = [
        {"request_id": "1", "phone_number": "050", "survey_sent_time": "9", "comments": "good", "score": 1},
        {"request_id": "1", "phone_number": "051", "survey_sent_time": "9", "comments": "fine", "score": 2},
    ]
    actual = [dict(row, comments=row["comments"] + " service") for row in reversed(expected)]
    assert_matches(actual, expected, {}, rules=rules)
    for row in actual:
        row["score"] = 9
    with pytest.raises(AssertionError) as failure:
        assert_matches(actual, expected, {}, rules=rules)
    assert len(str(failure.value).splitlines()) == 2


def test_normalized_mapping_keys_and_truncation():
    """Objective: Date keys, hierarchy keys, and truncated values keep their original matching.

    Preconditions / Active Filters: Comparison rules from the alerts and mass events suites.
    Test Steps: Compare keys in different formats and a golden value ending in an ellipsis.
    Expected Result: Equivalent keys match and a truncated match records one finding.
    """
    from dataclasses import replace

    from tests.helpers.sanity_yaml.compare import assert_matches

    alerts = importlib.import_module("tests.sanity.alerts_analysis.test_data_validation")
    assert_matches({"02/01/2026": 3}, {"2026-01-02": 3}, {}, rules=alerts.DATE_RULES)
    assert_matches({"ג'ת": 3}, {"גת": 3}, {}, rules=alerts.HIERARCHY_RULES)
    assert_matches({7: 3}, {"7": 3}, {}, rules=alerts.COMPARISON_RULES)

    events = importlib.import_module("tests.sanity.mass_events.yaml_screen")
    before = len(events.FINDINGS)
    try:
        assert_matches("abcdef", "abc...", {}, rules=replace(events.COMPARISON_RULES, path="p"))
        assert [item["path"] for item in events.FINDINGS[before:]] == ["p"]
    finally:
        del events.FINDINGS[before:]
    rows = events.row_comparison_rules(("name", "participants"), "rows")
    assert_matches([{"name": "abc", "participants": "1,200 people"}], [{"name": "abc", "participants": 1200}], {}, rules=rows)
    with pytest.raises(AssertionError, match=r"rows\[0\]"):
        assert_matches([{"name": "x"}], [{"name": "abc", "participants": 1}], {}, rules=rows)


def test_no_duplicate_yaml_loaders_or_bidi_definitions():
    """Objective: YAML loading and BiDi definitions each live in one module.

    Preconditions / Active Filters: Source under core, pages, and tests outside the unit tests.
    Test Steps: Search for direct YAML loading and escaped BiDi characters.
    Expected Result: Only the shared loader and the shared text module define them.
    """
    import re

    root = Path(__file__).resolve().parents[2]
    bidi = re.compile(r"\\u(200[ef]|202[a-e])", re.IGNORECASE)
    found = []
    for folder in ("core", "pages", "tests"):
        for path in (root / folder).rglob("*"):
            relative = path.relative_to(root).as_posix()
            if path.suffix not in (".py", ".js") or relative.startswith("tests/unit/"):
                continue
            source = path.read_text(encoding="utf-8")
            if "yaml.safe_load" in source and relative != "tests/helpers/sanity_yaml/loader.py":
                found.append(relative)
            if bidi.search(source) and relative != "core/text.py":
                found.append(relative)
    assert not found
