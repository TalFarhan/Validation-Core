"""Objective: Rescue golden YAML matches the sanity schema.

Preconditions: data/rescue_capabilities/db_sanity.yaml is on disk. No browser session.

Test Steps:
1. Load the dashboard mapping.
2. Validate its shape and placeholders.
3. Reject an in-memory TODO leaf and a filter with no label.

Expected Result: score is unverified, execution_status and both view
unit_size overrides are presence-only, and the two in-memory documents
fail the schema.
"""

from pathlib import Path

import pytest

from tests.helpers.sanity_yaml.loader import load_dashboard
from tests.helpers.sanity_yaml.schema import validate_dashboard

_GOLDEN = Path(__file__).resolve().parents[2] / "data" / "rescue_capabilities" / "db_sanity.yaml"


@pytest.mark.sanity
def test_rescue_yaml_schema():
    """Objective: Rescue golden YAML matches the sanity schema.

    Preconditions / Active Filters: data/rescue_capabilities/db_sanity.yaml is on disk. No browser session.

    Test Steps:
    1. Load the dashboard mapping.
    2. Validate its shape and placeholders.
    3. Reject an in-memory TODO leaf and a filter with no label.

    Expected Result: score is unverified, execution_status and both view
    unit_size overrides are presence-only, and the two in-memory documents
    fail the schema.
    """
    document = load_dashboard(_GOLDEN)
    found = validate_dashboard(document)
    assert any(item["kind"] == "skip" and item["path"].endswith("score") for item in found)
    assert any(
        item["kind"] == "presence" and item["path"].endswith("execution_status")
        for item in found
    )
    assert any(
        item["kind"] == "presence" and item["path"].endswith("views.drilldown.overrides.unit_size")
        for item in found
    )
    assert any(
        item["kind"] == "presence" and item["path"].endswith("views.total.overrides.unit_size")
        for item in found
    )
    with pytest.raises(AssertionError, match="schema:"):
        validate_dashboard(
            {
                "sample": {
                    "title": "sample",
                    "filters": {"district": {"label": "מחוז", "value": "TODO"}},
                }
            }
        )
    with pytest.raises(AssertionError, match="schema:"):
        validate_dashboard(
            {
                "sample": {
                    "title": "sample",
                    "filters": {"district": {"value": "מחוז דרום"}},
                }
            }
        )
