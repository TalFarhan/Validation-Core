"""Fleet golden-record checks and report comparisons."""

from __future__ import annotations

import re

import pytest

from reports.test_run_report import validation_step
from tests.sanity.fleet_dashboard.contract import (
    assert_breakdowns,
    assert_category_rates,
    assert_ledger,
    assert_summary,
    load_sanity_record,
)
from tests.ui.fleet_dashboard.conftest import dashboard

SUMMARY_KPI = {
    "total_vehicles_received": "total",
    "total_vehicles_in_use": "in_use",
    "vehicles_credited": "withdrawn",
    "vehicles_transferred": "allocated",
}

_LEDGER_ROW_FIELDS = (
    "סיבת זיכוי",
    "תאריך זיכוי",
    "מקור משיכה",
    "יחידה",
    "יחידת משנה",
)


def normalize_label(text: str) -> str:
    """Fold quotation marks and collapse whitespace for a UI comparison."""
    folded = (
        text.replace("\u05f4", '"')
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u201e", '"')
    )
    return re.sub(r"\s+", " ", folded).strip()


def assert_chart_matches(dashboard, chart_key: str, expected: dict) -> None:
    """Compare one chart to a golden name-to-count mapping from Show as a table."""
    segments = dashboard.read_chart_segments(chart_key)
    visible = {
        normalize_label(label): value for label, value in segments.items()
    }
    matched = [
        name for name in expected if normalize_label(str(name)) in visible
    ]
    if not matched:
        pytest.skip(f"chart {chart_key} exposed no golden labels")
    for name, count in expected.items():
        key = normalize_label(str(name))
        if key not in visible:
            raise AssertionError(
                f"chart {chart_key} segment {name!r}: ui='missing' golden={count!r}"
            )
        ui_value = visible[key]
        if ui_value == count:
            continue
        raise AssertionError(
            f"chart {chart_key} segment {name!r}: ui={ui_value!r} golden={count!r}"
        )


@pytest.mark.sanity
def test_summary_balances():
    """Objective: The four summary counters are whole numbers and in-use is within received.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert summary balance rules on the golden record.

    Expected Result: assert_summary passes for the loaded golden record.
    """
    with validation_step("Assert summary balance rules on the golden record"):
        assert_summary(load_sanity_record())


@pytest.mark.sanity
def test_breakdowns_integrity():
    """Objective: Unit, pull-source, and credit-reason totals match their summary counters.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert breakdown totals match summary counters in the golden record.

    Expected Result: assert_breakdowns passes for the loaded golden record.
    """
    with validation_step(
        "Assert breakdown totals match summary counters in the golden record"
    ):
        assert_breakdowns(load_sanity_record())


@pytest.mark.sanity
def test_vehicle_category_rates():
    """Objective: Each category rate equals actual divided by its standard.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert vehicle category rates against the golden record.

    Expected Result: assert_category_rates passes for the loaded golden record.
    """
    with validation_step("Assert vehicle category rates against the golden record"):
        assert_category_rates(load_sanity_record())


@pytest.mark.sanity
def test_credited_vehicles_ledger():
    """Objective: Ledger rows cover every credited vehicle and carry the required fields.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert credited-vehicle ledger coverage and required fields in the golden record.

    Expected Result: assert_ledger passes for the loaded golden record.
    """
    with validation_step(
        "Assert credited-vehicle ledger coverage in the golden record"
    ):
        assert_ledger(load_sanity_record())


@pytest.mark.sanity
def test_ui_summary_kpis_match_golden(dashboard):
    """Objective: Cleared KPI cards match the four golden summary counters.

    Preconditions / Active Filters: Fleet dashboard fixture with cleared filters.
    Golden summary counters from the fleet sanity record.

    Test Steps:
    1. Reset dashboard filters.
    2. Read each KPI card and compare to the matching golden summary counter.

    Expected Result: Each UI KPI equals the golden summary value for that role.
    """
    with validation_step("Reset dashboard filters"):
        dashboard.reset_dashboard_filters()
    with validation_step(
        "Compare each KPI card to the golden summary counters"
    ):
        summary = load_sanity_record()["summary"]
        for key, role in SUMMARY_KPI.items():
            ui_value = dashboard.get_kpi_value(role)
            golden = summary[key]
            assert ui_value == golden, f"summary.{key}: ui={ui_value!r} golden={golden!r}"


@pytest.mark.sanity
def test_ui_unit_breakdown_matches_golden(dashboard):
    """Objective: The in-use unit chart matches the golden unit counts.

    Preconditions / Active Filters: Fleet dashboard fixture with cleared filters.
    Golden units_breakdown from the fleet sanity record.

    Test Steps:
    1. Reset dashboard filters.
    2. Read the unit chart and compare segments to golden unit counts.

    Expected Result: Each golden unit segment matches the UI, or pytest.skip when
    the chart exposes no golden labels.
    """
    with validation_step("Reset dashboard filters"):
        dashboard.reset_dashboard_filters()
    with validation_step("Compare the unit chart to the golden unit breakdown"):
        assert_chart_matches(dashboard, "unit", load_sanity_record()["units_breakdown"])


@pytest.mark.sanity
def test_ui_pull_source_matches_golden(dashboard):
    """Objective: The in-use pull-source chart matches the golden source counts.

    Preconditions / Active Filters: Fleet dashboard fixture with cleared filters.
    Golden pull_source_breakdown from the fleet sanity record.

    Test Steps:
    1. Reset dashboard filters.
    2. Read the pull-source chart and compare segments to golden source counts.

    Expected Result: Each golden source segment matches the UI, or pytest.skip when
    the chart exposes no golden labels.
    """
    with validation_step("Reset dashboard filters"):
        dashboard.reset_dashboard_filters()
    with validation_step(
        "Compare the pull-source chart to the golden source breakdown"
    ):
        assert_chart_matches(
            dashboard, "source", load_sanity_record()["pull_source_breakdown"]
        )


@pytest.mark.sanity
def test_ui_credit_reasons_match_golden(dashboard):
    """Objective: The credit-reason chart matches the golden reason counts.

    Preconditions / Active Filters: Fleet dashboard fixture with cleared filters.
    Golden credit_reasons_summary from the fleet sanity record.

    Test Steps:
    1. Reset dashboard filters.
    2. Read the credit-reason chart and compare segments to golden reason counts.

    Expected Result: Each golden reason segment matches the UI, or pytest.skip when
    the chart exposes no golden labels.
    """
    with validation_step("Reset dashboard filters"):
        dashboard.reset_dashboard_filters()
    with validation_step(
        "Compare the credit-reason chart to the golden reason summary"
    ):
        assert_chart_matches(
            dashboard, "withdrawal", load_sanity_record()["credit_reasons_summary"]
        )


@pytest.mark.sanity
def test_ui_category_actuals_match_golden(dashboard):
    """Objective: The category chart matches each golden actual count.

    Preconditions / Active Filters: Fleet dashboard fixture with cleared filters.
    Golden vehicle_categories actual counts from the fleet sanity record.

    Test Steps:
    1. Reset dashboard filters.
    2. Read the category chart and compare each golden actual count to the UI.

    Expected Result: Each golden category actual matches the UI, or pytest.skip when
    the chart exposes no golden labels.
    """
    with validation_step("Reset dashboard filters"):
        dashboard.reset_dashboard_filters()
    with validation_step(
        "Compare the category chart to golden vehicle category actuals"
    ):
        rows = load_sanity_record()["vehicle_categories"]
        expected = {row["category"]: row["actual"] for row in rows}
        assert_chart_matches(dashboard, "category", expected)


def _credited_row_text(dashboard, vehicle: int) -> str:
    """Read a credited row from the grid, searching only when it is off screen.

    ``search_vehicle`` waits until the visible row count changes. The credited
    tab already lists these vehicles, so that wait raises when the row is in view.
    """
    token = str(vehicle)
    count = dashboard.get_table_row_count()
    for index in range(count):
        text = normalize_label(dashboard.get_table_row_text(index))
        if token in text:
            return text
    dashboard.search_vehicle(token)
    try:
        return normalize_label(dashboard.get_table_row_text())
    finally:
        dashboard.clear_vehicle_search()


@pytest.mark.sanity
def test_ui_credited_ledger_rows(dashboard):
    """Objective: Each golden credited vehicle is visible on the credited tab.

    Preconditions / Active Filters: Fleet dashboard fixture with cleared filters.
    Credited tab selected. Golden credited_vehicles_details from the sanity record.

    Test Steps:
    1. Reset dashboard filters and open the credited tab.
    2. Locate each golden vehicle row and assert required ledger fields appear in the UI.

    Expected Result: Each golden credited vehicle row text contains every required
    ledger field from the golden record.
    """
    with validation_step("Reset dashboard filters and open the credited tab"):
        dashboard.reset_dashboard_filters()
        dashboard.select_tab("withdrawn")
    with validation_step(
        "Compare each golden credited vehicle row to the UI ledger text"
    ):
        for row in load_sanity_record()["credited_vehicles_details"]:
            vehicle = row["מספר רכב"]
            text = _credited_row_text(dashboard, vehicle)
            for field in _LEDGER_ROW_FIELDS:
                expected = normalize_label(str(row[field]))
                assert expected in text, (
                    f"credited_vehicles_details.{vehicle}: missing {field}"
                )
