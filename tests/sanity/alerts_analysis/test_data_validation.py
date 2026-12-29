"""Population screen checks against the golden record."""

from datetime import datetime
from pathlib import Path

import pytest
import yaml

from reports.test_run_report import validation_step
from tests.ui.alerts_analysis.conftest import population_dashboard

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "alerts_analysis"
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


def read_population_cards(page) -> dict[str, int | float]:
    """Read the total, warned, and unprotected cards on the population page."""
    return {role: page.read_card(role) for role in ("total", "warned", "unprotected")}


@pytest.mark.sanity
def test_global_metrics_match_db(population_dashboard):
    """Objective: Cleared total and unprotected cards match the golden record.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Cleared filters. Golden screen_2_alerts_analysis metrics from
    data/alerts_analysis/db_sanity_am_kalavi.yaml.

    Test Steps:
    1. Clear filters and read the population KPI cards.
    2. Compare total and unprotected cards to the golden expected values.

    Expected Result: UI card values equal the golden record expected values.
    """
    data = load_sanity_data()
    metrics = data["dashboard_sanity_checks"]["screen_2_alerts_analysis"]["metrics"]
    with validation_step("Clear filters and read the population KPI cards"):
        population_dashboard.clear_filters()
        cards = read_population_cards(population_dashboard)
    with validation_step("Compare total and unprotected cards to the golden record"):
        assert cards["total"] == metrics["total_population_all_time"]["expected_value"]
        assert cards["unprotected"] == metrics["unprotected_population"]["expected_value"]


@pytest.mark.sanity
def test_filtered_population_matches_db(population_dashboard):
    """Objective: Warned population in the golden date range matches the golden record.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden screen_2_alerts_analysis date_range from data/alerts_analysis/db_sanity_am_kalavi.yaml.

    Test Steps:
    1. Apply the golden start and end dates on the population screen.
    2. Read the warned card and compare it to the golden expected value.

    Expected Result: The warned population card equals the golden
    alerted_population_selected_range expected value.
    """
    data = load_sanity_data()
    screen = data["dashboard_sanity_checks"]["screen_2_alerts_analysis"]
    start = to_page_date(screen["date_range"]["start"])
    end = to_page_date(screen["date_range"]["end"])
    with validation_step("Apply the golden date range on the population screen"):
        population_dashboard.set_date_range(start, end)
    with validation_step("Read the warned card and compare to the golden record"):
        cards = read_population_cards(population_dashboard)
        assert (
            cards["warned"]
            == screen["metrics"]["alerted_population_selected_range"]["expected_value"]
        )


def _screen_record() -> dict:
    """Return the Screen 2 block from the golden record."""
    data = load_sanity_data()
    return data["dashboard_sanity_checks"]["screen_2_alerts_analysis"]


def _apply_golden_range(page) -> dict:
    """Set the Screen 2 golden dates and return that screen block."""
    screen = _screen_record()
    page.set_date_range(
        to_page_date(screen["date_range"]["start"]),
        to_page_date(screen["date_range"]["end"]),
    )
    return screen


def _normalize_hierarchy_key(label: str) -> str:
    """Drop ASCII quotes so the same place matches with a different geresh."""
    return label.replace('"', "").replace("'", "")


def _normalize_date_key(label: str) -> str:
    """Return YYYY-MM-DD when the label is a calendar date."""
    text = label.strip()
    for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, pattern).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return text


def _assert_golden_keys(actual: dict, expected: dict, normalize=None) -> None:
    """Every golden key is present and equal. Extra UI keys are ignored."""
    def _fold(key: object) -> str:
        name = normalize(str(key)) if normalize is not None else str(key)
        # ASCII " and ' are the same character in keys.
        return name.replace('"', "'")

    normalized: dict = {}
    for key, value in actual.items():
        normalized[_fold(key)] = value
    for key, expected_value in expected.items():
        name = _fold(key)
        assert name in normalized, f"missing {key!r} in {sorted(normalized)}"
        assert normalized[name] == expected_value, (
            f"{key!r}: ui={normalized[name]!r} golden={expected_value!r}"
        )


@pytest.mark.sanity
def test_alerted_population_by_settlement_matches_db(population_dashboard):
    """Objective: Each golden settlement matches the warned series after the date range.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden screen_2_alerts_analysis date_range applied via _apply_golden_range.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Read settlement warned values and compare each golden key to the UI.

    Expected Result: Each golden settlement count matches the UI. An empty chart
    fails the settlement population visual.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Read settlement warned values and compare to the golden record"
    ):
        actual = population_dashboard.read_settlement_warned()
        if not actual:
            raise AssertionError(
                "Settlement population visual returned no values (chart empty or not rendered)"
            )
        expected = screen["metrics"]["alerted_population_by_settlement"]["values"]
        _assert_golden_keys(actual, expected)


@pytest.mark.sanity
def test_hierarchy_mahoz_sum_matches_db(population_dashboard):
    """Objective: District names in Sum mode match the golden mahoz sums.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. District chart set to Sum aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Set Sum aggregation, read district labels, and compare to golden mahoz sums.

    Expected Result: Each golden district sum matches the UI. An empty district
    chart fails for התרעות לפי מחוז.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Read district labels in Sum mode and compare to the golden record"
    ):
        population_dashboard.set_district_aggregation("sum")
        actual = population_dashboard.read_district_labels()
        if not actual:
            raise AssertionError(
                "District chart 'התרעות לפי מחוז' returned no rows (chart empty or not rendered)"
            )
        expected = screen["metrics"]["alerts_by_hierarchy"]["mahoz"]["sum"]
        _assert_golden_keys(actual, expected)


@pytest.mark.sanity
def test_hierarchy_mahoz_daily_avg_matches_db(population_dashboard):
    """Objective: District names in daily-average mode match the golden mahoz averages.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. District chart set to daily-average aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Set daily-average aggregation, read district labels, and compare to golden values.

    Expected Result: Each golden district daily average matches the UI. An empty
    district chart fails for התרעות לפי מחוז.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Read district labels in daily-average mode and compare to the golden record"
    ):
        population_dashboard.set_district_aggregation("average")
        actual = population_dashboard.read_district_labels()
        if not actual:
            raise AssertionError(
                "District chart 'התרעות לפי מחוז' returned no rows (chart empty or not rendered)"
            )
        expected = screen["metrics"]["alerts_by_hierarchy"]["mahoz"]["daily_avg"]
        _assert_golden_keys(actual, expected)


@pytest.mark.sanity
def test_alerts_by_date_matches_db(population_dashboard):
    """Objective: Golden alert dates match the dates table after the screen date range.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden screen_2_alerts_analysis date_range applied via _apply_golden_range.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Read alerts-by-date counts and compare each golden date to the UI.

    Expected Result: Each golden date count matches the UI. An empty table
    fails for the alerts-by-date table.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Read alerts-by-date counts and compare to the golden record"
    ):
        actual = population_dashboard.read_date_counts()
        if not actual:
            raise AssertionError(
                "Alerts-by-date table returned no rows (table empty or not rendered)"
            )
        expected = screen["metrics"]["alerts_by_date"]["values"]
        _assert_golden_keys(actual, expected, normalize=_normalize_date_key)


@pytest.mark.sanity
def test_alerts_by_hour_sum_matches_db(population_dashboard):
    """Objective: Golden hour sums match the hour-chart SVG buckets.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden screen_2_alerts_analysis date_range applied via _apply_golden_range.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Read hour-chart sum buckets and compare to the golden record.

    Expected Result: Each golden hour sum matches the UI. An empty hour chart
    fails for sum buckets.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step("Read hour-chart sum buckets and compare to the golden record"):
        actual = population_dashboard.read_hour_buckets()
        if not actual:
            raise AssertionError(
                "Hour chart returned no sum buckets (chart empty or not rendered)"
            )
        expected = screen["metrics"]["alerts_by_hour"]["sum"]
        _assert_golden_keys(actual, expected)


@pytest.mark.sanity
def test_alerts_by_hour_daily_avg_matches_db(population_dashboard):
    """Objective: Golden hour daily averages match the hour-chart average series.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden screen_2_alerts_analysis date_range applied via _apply_golden_range.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Read hour-chart daily-average buckets and compare to the golden record.

    Expected Result: Each golden hour daily average matches the UI. An empty hour
    chart fails for daily-average buckets.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Read hour-chart daily-average buckets and compare to the golden record"
    ):
        actual = population_dashboard.read_hour_daily_avg()
        if not actual:
            raise AssertionError(
                "Hour chart returned no daily-average buckets (chart empty or not rendered)"
            )
        expected = screen["metrics"]["alerts_by_hour"]["daily_avg"]
        _assert_golden_keys(actual, expected)


def _assert_hierarchy_sum(page, level: str, expected: dict) -> None:
    """Compare one hierarchy level in Sum mode.

    A level that is not selected fails the test. An empty chart also fails.
    """
    assert page.set_hierarchy_level(level), f"Hierarchy level {level!r} was not selected"
    page.set_district_aggregation("sum")
    actual = page.read_district_labels()
    if not actual:
        raise AssertionError(
            f"District chart returned no rows for level {level!r} (chart empty or not rendered)"
        )
    _assert_golden_keys(actual, expected, normalize=_normalize_hierarchy_key)


def _assert_hierarchy_daily_avg(page, level: str, expected: dict) -> None:
    """Compare one hierarchy level in daily-average mode.

    A level that is not selected fails the test. An empty chart also fails.
    """
    # A failed selection is a test failure. Playwright timeouts propagate.
    assert page.set_hierarchy_level(level), f"Hierarchy level {level!r} was not selected"
    # The district chart must be in per-day-average mode for these golden values.
    page.set_district_aggregation("average")
    actual = page.read_district_labels()
    if not actual:
        raise AssertionError(
            f"District chart returned no rows for level {level!r} (chart empty or not rendered)"
        )
    _assert_golden_keys(actual, expected, normalize=_normalize_hierarchy_key)


@pytest.mark.sanity
def test_hierarchy_nafa_matches_db(population_dashboard):
    """Objective: Nafa names in Sum mode match the golden nafa sums.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. Hierarchy level nafa with Sum aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Select nafa in Sum mode and compare district labels to golden nafa sums.

    Expected Result: Each golden nafa sum matches the UI, or a failure when the
    district chart returns no rows for the level.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Compare nafa hierarchy labels in Sum mode to the golden record"
    ):
        _assert_hierarchy_sum(
            population_dashboard,
            "nafa",
            screen["metrics"]["alerts_by_hierarchy"]["nafa"]["sum"],
        )


@pytest.mark.sanity
def test_hierarchy_rashut_matches_db(population_dashboard):
    """Objective: Rashut names in Sum mode match the golden rashut sums.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. Hierarchy level rashut with Sum aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Select rashut in Sum mode and compare district labels to golden rashut sums.

    Expected Result: Each golden rashut sum matches the UI, or a failure when the
    district chart returns no rows for the level.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Compare rashut hierarchy labels in Sum mode to the golden record"
    ):
        _assert_hierarchy_sum(
            population_dashboard,
            "rashut",
            screen["metrics"]["alerts_by_hierarchy"]["rashut"]["sum"],
        )


@pytest.mark.sanity
def test_hierarchy_yeshuv_matches_db(population_dashboard):
    """Objective: Yeshuv names in Sum mode match the golden yeshuv sums.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. Hierarchy level yeshuv with Sum aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Select yeshuv in Sum mode and compare district labels to golden yeshuv sums.

    Expected Result: Each golden yeshuv sum matches the UI, or a failure when the
    district chart returns no rows for the level.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Compare yeshuv hierarchy labels in Sum mode to the golden record"
    ):
        _assert_hierarchy_sum(
            population_dashboard,
            "yeshuv",
            screen["metrics"]["alerts_by_hierarchy"]["yeshuv"]["sum"],
        )


@pytest.mark.sanity
def test_hierarchy_nafa_daily_avg_matches_db(population_dashboard):
    """Objective: Nafa names in daily-average mode match the golden nafa averages.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. Hierarchy level nafa with daily-average aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Select nafa in daily-average mode and compare labels to golden nafa averages.

    Expected Result: Each golden nafa daily average matches the UI, or a failure
    when the district chart returns no rows for the level.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Compare nafa hierarchy labels in daily-average mode to the golden record"
    ):
        _assert_hierarchy_daily_avg(
            population_dashboard,
            "nafa",
            screen["metrics"]["alerts_by_hierarchy"]["nafa"]["daily_avg"],
        )


@pytest.mark.sanity
def test_hierarchy_rashut_daily_avg_matches_db(population_dashboard):
    """Objective: Rashut names in daily-average mode match the golden rashut averages.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. Hierarchy level rashut with daily-average aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Select rashut in daily-average mode and compare labels to golden rashut averages.

    Expected Result: Each golden rashut daily average matches the UI, or a failure
    when the district chart returns no rows for the level.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Compare rashut hierarchy labels in daily-average mode to the golden record"
    ):
        _assert_hierarchy_daily_avg(
            population_dashboard,
            "rashut",
            screen["metrics"]["alerts_by_hierarchy"]["rashut"]["daily_avg"],
        )


@pytest.mark.sanity
def test_hierarchy_yeshuv_daily_avg_matches_db(population_dashboard):
    """Objective: Yeshuv names in daily-average mode match the golden yeshuv averages.

    Preconditions / Active Filters: Population alerts analysis dashboard fixture.
    Golden date range applied. Hierarchy level yeshuv with daily-average aggregation.

    Test Steps:
    1. Apply the golden date range on the population screen.
    2. Select yeshuv in daily-average mode and compare labels to golden yeshuv averages.

    Expected Result: Each golden yeshuv daily average matches the UI, or a failure
    when the district chart returns no rows for the level.
    """
    with validation_step("Apply the golden date range on the population screen"):
        screen = _apply_golden_range(population_dashboard)
    with validation_step(
        "Compare yeshuv hierarchy labels in daily-average mode to the golden record"
    ):
        _assert_hierarchy_daily_avg(
            population_dashboard,
            "yeshuv",
            screen["metrics"]["alerts_by_hierarchy"]["yeshuv"]["daily_avg"],
        )
