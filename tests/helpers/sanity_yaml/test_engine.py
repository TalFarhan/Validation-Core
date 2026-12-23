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
    assert_matches({"score": 5}, {"score": None}, _CONTEXT)
    assert_matches({}, {"score": None}, _CONTEXT)


def test_zero_does_not_match_one():
    with pytest.raises(AssertionError):
        assert_matches(1, 0, _CONTEXT)


def test_empty_string_does_not_match_text():
    with pytest.raises(AssertionError):
        assert_matches("סער", "", _CONTEXT)


def test_presence_token_accepts_text_and_rejects_blanks():
    assert_matches("טרם בוצע מופע", "X", _CONTEXT)
    for blank in ("", "nan", "error"):
        with pytest.raises(AssertionError):
            assert_matches(blank, "X", _CONTEXT)


def test_integers_percents_and_quotes_fold():
    assert_matches("27", 27, _CONTEXT)
    assert_matches("100%", 100.0, _CONTEXT)
    assert_matches('מרס\u05f4ל', 'מרס"ל', _CONTEXT)


def test_legend_membership_ignores_extras():
    assert_matches(
        ["הכשרה", "ביקורת חטיבה", "אימון חטיבה/גדוד", "extra"],
        ["הכשרה", "ביקורת חטיבה", "אימון חטיבה/גדוד"],
        _CONTEXT,
    )
    with pytest.raises(AssertionError):
        assert_matches(["הכשרה"], ["הכשרה", "חסר"], _CONTEXT)


def test_representation_one_is_not_one_hundred_percent():
    with pytest.raises(AssertionError):
        assert_matches("100%", 1, _CONTEXT)


def test_composed_path_and_summary_override():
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
    with pytest.raises(AssertionError) as caught:
        assert_matches(None, {"note": "שלום"}, _CONTEXT)
    message = str(caught.value)
    assert "actual=missing" in message
    assert "reason=העוגן לא נמצא ולכן הבלוק לא נבדק" in message
    assert "context=screen=screen_1_national_status" in message
