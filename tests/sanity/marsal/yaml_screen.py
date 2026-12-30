"""Golden walk for the Marsal dashboard block."""

from pathlib import Path
from tests.helpers.sanity_yaml.loader import load_yaml
from tests.helpers.sanity_yaml.compare import (
    PERCENT_NUMERIC,
    ComparisonRules,
    RowRules,
    assert_matches,
)
from core.text import TRIM_DOUBLE_QUOTED_TEXT


_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3] / "data" / "marsal" / "db_sanity.yaml"
)
_SKIP = frozenset({
    "title",
    "label",
    "id",
    "chart_type",
    "type",
    "direction",
    "theme",
    "table_columns",
})
_MEASURES = frozenset({"value", "total", "percentage", "selected_value"})
_ANCHOR = "העוגן לא נמצא ולכן הבלוק לא נבדק"


COMPARISON_RULES = ComparisonRules(
    path="dashboard",
    text=TRIM_DOUBLE_QUOTED_TEXT,
    ignored_keys=_SKIP,
    null_mode="ignore",
    value_mode="exact_numbers",
    numeric=PERCENT_NUMERIC,
    masked_value="X",
    empty_mode="allow",
    strict_types=True,
    missing_reason=_ANCHOR,
    rows=RowRules(
        identity="inferred",
        key_mode="number",
        measures=_MEASURES,
        key_text=TRIM_DOUBLE_QUOTED_TEXT,
        text=TRIM_DOUBLE_QUOTED_TEXT,
        string_lists="first_string",
        fail_on_empty=False,
        skip_non_mapping_rows=True,
        require_fields=True,
    ),
)


def load_dashboard() -> dict:
    """The `dashboard` mapping from data/marsal/db_sanity.yaml."""
    loaded = load_yaml(_GOLDEN_RECORD) or {}
    block = loaded.get("dashboard")
    if not isinstance(block, dict):
        raise AssertionError("dashboard is not a mapping")
    return block


def assert_dashboard_matches(actual, expected: dict) -> None:
    """Compare one UI reading to the golden dashboard mapping."""
    if not isinstance(expected, dict):
        raise AssertionError("dashboard is not a mapping")
    assert_matches(actual, expected, {}, rules=COMPARISON_RULES)
