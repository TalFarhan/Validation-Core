"""Objective: Rescue screen_1 matches data/rescue_capabilities/db_sanity.yaml.

Preconditions: The RescueCapabilitiesPage fixture opened the report.

Test Steps:
1. Open the report with navigate.
2. Apply the non-null golden filters.
3. Read the selected section.
4. Compare it to the golden section.

Expected Result: Null leaves are skipped. A mismatch names the YAML path,
expected, actual, and the screen, tab, and applied filters.
"""

from pathlib import Path

import pytest

from reports.test_run_report import validation_step
from tests.helpers.sanity_yaml.compare import assert_matches
from tests.helpers.sanity_yaml.loader import load_dashboard
from tests.sanity.rescue_capabilities.conftest import dashboard

_GOLDEN = Path(__file__).resolve().parents[3] / "data" / "rescue_capabilities" / "db_sanity.yaml"
_SCREEN_KEY = "screen_1_national_status"
_SCREEN = load_dashboard(_GOLDEN)[_SCREEN_KEY]


def _applied_filters(screen: dict) -> dict:
    applied = {}
    for key, item in (screen.get("filters") or {}).items():
        if isinstance(item, dict) and item.get("value") is not None:
            applied[key] = item.get("value")
    return applied


def _params(screen: dict) -> list:
    tags = list(screen.get("tags") or [])
    screen_id = "screen_1_national_status"
    cases = [
        pytest.param(
            "summary_cards",
            "",
            tags,
            id=f"{screen_id}-summary_cards",
        ),
    ]
    for tab_key, tab in (screen.get("tabs") or {}).items():
        tab_tags = tags + list((tab or {}).get("tags") or [])
        cases.append(
            pytest.param(
                f"tabs.{tab_key}",
                tab_key,
                tab_tags,
                id=f"{screen_id}-tabs-{tab_key}",
            )
        )
    for graph_key in screen.get("event_breakdown") or {}:
        cases.append(
            pytest.param(
                f"event_breakdown.{graph_key}",
                "",
                tags,
                id=f"{screen_id}-{graph_key}",
            )
        )
    return cases


def _expected(screen: dict, section: str):
    if section == "summary_cards":
        return screen.get("summary_cards")
    if section.startswith("tabs."):
        return (screen.get("tabs") or {}).get(section.split(".", 1)[1])
    if section.startswith("event_breakdown."):
        return (screen.get("event_breakdown") or {}).get(section.split(".", 1)[1])
    return None


@pytest.mark.sanity
@pytest.mark.parametrize("section,tab,tags", _params(_SCREEN))
def test_rescue_screen_matches_golden(dashboard, section, tab, tags):
    """Objective: Rescue screen_1 matches data/rescue_capabilities/db_sanity.yaml.

    Preconditions / Active Filters: The RescueCapabilitiesPage fixture opened the report. Null golden filters are not applied.

    Test Steps:
    1. Open the report with navigate.
    2. Apply the non-null golden filters.
    3. Read the selected section.
    4. Compare it to the golden section.

    Expected Result: Null leaves are skipped. A mismatch names the YAML path,
    expected, actual, and the screen, tab, and applied filters.
    """
    del tags
    screen = load_dashboard(_GOLDEN)[_SCREEN_KEY]
    context = {
        "screen": _SCREEN_KEY,
        "tab": tab,
        "filters": _applied_filters(screen),
    }
    with validation_step("Open the Rescue Capabilities report"):
        dashboard.navigate()
    with validation_step("Apply the golden filters"):
        dashboard.apply_screen_filters(screen)
        dashboard.wait_for_dashboard_idle()
    with validation_step(f"Read {section}"):
        actual = dashboard.read_screen(screen, section)
    with validation_step("Compare the reading to the golden section"):
        assert_matches(actual, _expected(screen, section), context)
