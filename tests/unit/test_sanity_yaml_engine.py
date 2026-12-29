"""Offline cases for sanity normalization and comparison."""

import pytest

from tests.helpers.sanity_yaml.compare import assert_matches

_CONTEXT = {
    "screen": "screen_1_national_status",
    "tab": "",
    "filters": {"district": "מחוז דרום"},
}
_PATH = "ביקורת חטיבה, מועצה אזורית אשכול, אשכול, נפת הבשור, מחוז דרום"
_SOURCE = {
    "district": "מחוז דרום",
    "sub_district": "נפת הבשור",
    "authority": "אשכול",
    "unit": "מועצה אזורית אשכול",
    "next_year_event": "ביקורת חטיבה",
    "execution_status": "X",
    "unit_size": 27,
}


def test_null_leaf_is_skipped():
    """Objective: A golden null leaf is not compared.

    Preconditions / Active Filters: None. Comparison uses the default sanity engine.

    Test Steps:
    1. Compare an actual score of 5 with a golden score of null.
    2. Compare a mapping that omits score with the same golden null.

    Expected Result: Both comparisons pass. A present actual value and a missing
    actual key are accepted when the golden leaf is null.
    """
    assert_matches({"score": 5}, {"score": None}, _CONTEXT)
    assert_matches({}, {"score": None}, _CONTEXT)


def test_zero_does_not_match_one():
    """Objective: Zero does not match one.

    Preconditions / Active Filters: None. Comparison uses the default sanity engine.

    Test Steps:
    1. Compare the actual number 1 with the golden number 0.

    Expected Result: AssertionError. Zero is compared as a value, not treated as empty.
    """
    with pytest.raises(AssertionError):
        assert_matches(1, 0, _CONTEXT)


def test_empty_string_does_not_match_text():
    """Objective: An empty golden string does not match display text.

    Preconditions / Active Filters: None. Comparison uses the default sanity engine.

    Test Steps:
    1. Compare the actual text סער with a golden empty string.

    Expected Result: AssertionError. An empty string is compared, not skipped like a null leaf.
    """
    with pytest.raises(AssertionError):
        assert_matches("סער", "", _CONTEXT)


def test_presence_token_accepts_text_and_rejects_blanks():
    """Objective: The presence token X accepts visible text and rejects blanks.

    Preconditions / Active Filters: None. Comparison uses the default sanity engine.

    Test Steps:
    1. Compare טרם בוצע מופע with golden X.
    2. Compare each of "", nan, and error with golden X.

    Expected Result: Non-empty display text matches X. A blank, nan, or error value fails.
    """
    assert_matches("טרם בוצע מופע", "X", _CONTEXT)
    for blank in ("", "nan", "error"):
        with pytest.raises(AssertionError):
            assert_matches(blank, "X", _CONTEXT)


def test_integers_percents_and_quotes_fold():
    """Objective: Integer text, percent text, and Hebrew quotes fold to the golden value.

    Preconditions / Active Filters: None. Comparison uses the default sanity engine.

    Test Steps:
    1. Compare "27" with 27.
    2. Compare "100%" with 100.0.
    3. Compare מרס״ל written with a Hebrew gershayim with the same text and an ASCII quote.

    Expected Result: All three comparisons pass.
    """
    assert_matches("27", 27, _CONTEXT)
    assert_matches("100%", 100.0, _CONTEXT)
    assert_matches('מרס\u05f4ל', 'מרס"ל', _CONTEXT)


def test_legend_membership_ignores_extras():
    """Objective: Legend comparison requires every golden label and ignores extras.

    Preconditions / Active Filters: None. Comparison uses the default sanity engine.

    Test Steps:
    1. Compare a UI legend that includes every golden label plus an extra item.
    2. Compare a UI legend that omits the golden label חסר.

    Expected Result: Extra UI labels do not fail. A missing golden label raises AssertionError.
    """
    assert_matches(
        ["הכשרה", "ביקורת חטיבה", "אימון חטיבה/גדוד", "extra"],
        ["הכשרה", "ביקורת חטיבה", "אימון חטיבה/גדוד"],
        _CONTEXT,
    )
    with pytest.raises(AssertionError):
        assert_matches(["הכשרה"], ["הכשרה", "חסר"], _CONTEXT)


def test_representation_one_is_not_one_hundred_percent():
    """Objective: The representation 100% does not match the golden number 1.

    Preconditions / Active Filters: None. Comparison uses the default sanity engine.

    Test Steps:
    1. Compare the actual text 100% with the golden number 1.

    Expected Result: AssertionError. A percent reading is not treated as the integer 1.
    """
    with pytest.raises(AssertionError):
        assert_matches("100%", 1, _CONTEXT)


def test_composed_path_and_summary_override():
    """Objective: A composed path and a single-row total apply view overrides.

    Preconditions / Active Filters: Comparison context is screen_1_national_status
    with district מחוז דרום.

    Test Steps:
    1. Compare a drill-down row whose combined_path is the joined parts, and a
       סך הכל row copied from the single source row.
    2. Drop execution_status from the drill-down row and compare again.

    Expected Result: unit_size on both views matches because each override is the
    presence token X. The intact views pass. The missing drill-down field fails.
    """
    source = dict(_SOURCE)
    source["current_year_event"] = "טרם בוצע מופע"
    expected = {
        "rows": [source],
        "views": {
            "drilldown": {
                "kind": "composed_path",
                "path_field": "combined_path",
                "parts": [
                    "next_year_event",
                    "unit",
                    "authority",
                    "sub_district",
                    "district",
                ],
                "join": ", ",
                "overrides": {"unit_size": "X"},
            },
            "total": {
                "kind": "summary",
                "label": "סך הכל",
                "aggregate": "copy_when_single",
                "overrides": {"unit_size": "X"},
            },
        },
    }
    drilldown = {
        "combined_path": _PATH,
        "district": source["district"],
        "sub_district": source["sub_district"],
        "authority": source["authority"],
        "unit": source["unit"],
        "current_year_event": source["current_year_event"],
        "next_year_event": source["next_year_event"],
        "execution_status": "בוצע",
        "unit_size": "גודל",
    }
    total = {
        "label": "סך הכל",
        "district": source["district"],
        "sub_district": source["sub_district"],
        "authority": source["authority"],
        "unit": source["unit"],
        "current_year_event": source["current_year_event"],
        "next_year_event": source["next_year_event"],
        "execution_status": "בוצע",
        "unit_size": "אחר",
    }
    actual = {
        "rows": [dict(source)],
        "views": {"drilldown": drilldown, "total": total},
    }
    assert_matches(actual, expected, _CONTEXT)
    dropped = dict(drilldown)
    del dropped["execution_status"]
    with pytest.raises(AssertionError):
        assert_matches(
            {
                "rows": [dict(source)],
                "views": {"drilldown": dropped, "total": total},
            },
            expected,
            _CONTEXT,
        )


def test_missing_section_names_the_anchor():
    """Objective: A missing actual section fails and names the unread anchor.

    Preconditions / Active Filters: Comparison context is screen_1_national_status
    with district מחוז דרום.

    Test Steps:
    1. Compare a missing actual section with a golden mapping that contains note.

    Expected Result: AssertionError whose message includes actual=missing, the
    reason העוגן לא נמצא ולכן הבלוק לא נבדק, and the screen context.
    """
    with pytest.raises(AssertionError) as caught:
        assert_matches(None, {"note": "שלום"}, _CONTEXT)
    message = str(caught.value)
    assert "actual=missing" in message
    assert "reason=העוגן לא נמצא ולכן הבלוק לא נבדק" in message
    assert "context=screen=screen_1_national_status" in message
