"""Status-picture checks against the golden record."""

from datetime import datetime
from pathlib import Path

import pytest
import yaml

from reports.test_run_report import validation_step
from tests.sanity.status_picture_dashboard.conftest import status_picture_dashboard

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "alerts"
    / "db_sanity_am_kalavi.yaml"
)


def load_sanity_data() -> dict:
    """Load the alerts golden record from the repository data directory."""
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def to_page_date(iso_date: str) -> str:
    """Turn a golden YYYY-MM-DD date into the page's DD/MM/YYYY format."""
    parsed = datetime.strptime(iso_date, "%Y-%m-%d")
    return parsed.strftime("%d/%m/%Y")


def _screen_record() -> dict:
    """Return the Screen 1 block from the golden record."""
    data = load_sanity_data()
    return data["dashboard_sanity_checks"]["screen_1_status_picture"]


def _apply_golden_range(page) -> dict:
    """Select the Screen 1 golden operation by name and return that screen block."""
    screen = _screen_record()
    # Select the named operation directly on the slicer instead of passing dates.
    page.select_operation(screen["operation"])
    return screen


def _require_card(cards: dict, key: str):
    """Return one card, or fail when the page did not expose that title."""
    if key not in cards:
        raise AssertionError(f"StatusPicturePage.read_cards: read failed for card {key!r}: value is missing")
    return cards[key]


def _assert_golden_entries(actual: dict, expected: dict) -> None:
    """Every golden key is present and equal. Extra UI keys are ignored."""
    missing = [key for key in expected if key not in actual]
    assert not missing, f"missing golden keys: {missing}"
    for key, value in expected.items():
        assert actual[key] == value, f"{key}: ui={actual[key]} golden={value}"


def _tie_value(expected: dict) -> int:
    """The count shared by the lowest-ranked golden settlements (the tie)."""
    # The tie is the lowest golden count, and more than one settlement shares it.
    tie = min(expected.values())
    shared = [name for name, count in expected.items() if count == tie]
    assert len(shared) > 1, f"golden file has no tie to verify: {sorted(expected.items())}"
    return tie


def _stable_rankings(expected: dict, tie: int) -> dict:
    """Golden settlements whose count is above the tie value."""
    return {name: count for name, count in expected.items() if count > tie}


def _golden_tie_names(expected: dict, tie: int) -> set:
    """Golden settlement names that share the tie count."""
    return {name for name, count in expected.items() if count == tie}


@pytest.mark.sanity
def test_screen_1_global_metrics(status_picture_dashboard):
    """Objective: Cleared warning-zone and alerted-population cards match the golden record.

    Preconditions / Active Filters: Status picture dashboard fixture with cleared
    filters. Golden screen_1_status_picture metrics from data/alerts/db_sanity_am_kalavi.yaml.

    Test Steps:
    1. Clear filters and read the global warning-zone and population cards.
    2. Compare both cards to the golden all-time expected values.

    Expected Result: Card values equal the golden record, or pytest.skip when a
    Page Object reader is missing for a card key.
    """
    metrics = _screen_record()["metrics"]
    with validation_step("Clear filters and read global status picture cards"):
        status_picture_dashboard.clear_filters()
        cards = status_picture_dashboard.read_cards()
    with validation_step(
        "Compare global warning-zone and population cards to the golden record"
    ):
        assert _require_card(cards, "total_warning_zones") == (
            metrics["total_warning_zones_all_time"]["expected_value"]
        )
        assert _require_card(cards, "total_alerted_population") == (
            metrics["total_alerted_population_all_time"]["expected_value"]
        )


@pytest.mark.sanity
def test_screen_1_filtered_metrics(status_picture_dashboard):
    """Objective: Range warning-zone and alerted-population cards match the golden record.

    Preconditions / Active Filters: Status picture dashboard fixture. Golden
    screen_1_status_picture operation selected via _apply_golden_range.

    Test Steps:
    1. Select the golden operation on the status picture screen.
    2. Read filtered cards and compare to the golden range expected values.

    Expected Result: Filtered card values equal the golden record, or pytest.skip when
    a Page Object reader is missing for a card key.
    """
    with validation_step("Select the golden operation on the status picture screen"):
        screen = _apply_golden_range(status_picture_dashboard)
    with validation_step(
        "Compare filtered warning-zone and population cards to the golden record"
    ):
        metrics = screen["metrics"]
        cards = status_picture_dashboard.read_cards()
        assert _require_card(cards, "warning_zones_under_fire") == (
            metrics["warning_zones_under_fire"]["expected_value"]
        )
        assert _require_card(cards, "alerted_population") == (
            metrics["alerted_population_selected_range"]["expected_value"]
        )


@pytest.mark.sanity
def test_screen_1_alerts_by_category(status_picture_dashboard):
    """Objective: Threat totals in the golden range match the golden category map.

    Preconditions / Active Filters: Status picture dashboard fixture. Golden
    screen_1_status_picture operation selected via _apply_golden_range.

    Test Steps:
    1. Select the golden operation on the status picture screen.
    2. Read alerts by category and compare each golden entry to the UI.

    Expected Result: Each golden category total matches the UI, or pytest.skip when
    the alerts_by_category reader is missing.
    """
    with validation_step("Select the golden operation on the status picture screen"):
        screen = _apply_golden_range(status_picture_dashboard)
    with validation_step(
        "Read alerts by category and compare to the golden record"
    ):
        actual = status_picture_dashboard.read_alerts_by_category()
        if not actual:
            raise AssertionError("StatusPicturePage.read_alerts_by_category: read failed for alerts_by_category: no values")
        expected = screen["metrics"]["alerts_by_category"]["values"]
        _assert_golden_entries(actual, expected)


@pytest.mark.sanity
def test_screen_1_top_settlements(status_picture_dashboard):
    """Objective: Stable settlements match exactly. The tie slots match the golden tie names by name.

    Preconditions / Active Filters: Status picture dashboard fixture. Golden
    screen_1_status_picture operation selected via _apply_golden_range.

    Test Steps:
    1. Select the golden operation on the status picture screen.
    2. Read top settlements and compare stable ranks and tie slots to the golden map.

    Expected Result: Stable settlement counts match exactly and tie-slot names equal
    the golden tie set, or pytest.skip when the top_10_settlements reader is missing.
    """
    with validation_step("Select the golden operation on the status picture screen"):
        screen = _apply_golden_range(status_picture_dashboard)
    with validation_step(
        "Compare top settlements stable ranks and tie slots to the golden record"
    ):
        actual = status_picture_dashboard.read_top_10_settlements()
        if not actual:
            raise AssertionError("StatusPicturePage.read_top_10_settlements: read failed for top_10_settlements: no values")
        expected = screen["metrics"]["top_10_settlements"]["values"]
        tie = _tie_value(expected)
        # Settlements above the tie keep their exact names and counts.
        stable = _stable_rankings(expected, tie)
        for name, count in stable.items():
            assert name in actual, f"{name}: missing from ui"
            assert actual[name] == count, f"{name}: ui={actual[name]} golden={count}"
        # The remaining UI rows are the tie slots; verify their exact names as a set.
        remaining = {name: count for name, count in actual.items() if name not in stable}
        golden_tie_names = _golden_tie_names(expected, tie)
        assert set(remaining) == golden_tie_names, (
            f"tie names: ui={sorted(remaining)} golden={sorted(golden_tie_names)}"
        )
        for name, count in remaining.items():
            assert count == tie, f"{name}: ui={count} golden tie={tie}"
