"""Credit Consumption checks against the Purim 2026 golden record."""

from dataclasses import replace
from pathlib import Path

import pytest

from reports.test_run_report import validation_step
from tests.sanity.credit_consumption.conftest import (
    credit_consumption_dashboard,
)
from tests.helpers.sanity_yaml.loader import load_yaml
from tests.helpers.sanity_yaml.compare import ComparisonRules, RowRules, assert_matches
from core.text import WHITESPACE_TEXT

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "credit_consumption"
    / "db_sanity_purim2026.yaml"
)


def load_sanity_data() -> dict:
    """Load the credit golden record from the repository data directory."""
    return load_yaml(_GOLDEN_RECORD)


def _dashboard_record() -> dict:
    """Return the credit_consumption_dashboard block from the golden file."""
    data = load_sanity_data()
    return data["credit_consumption_dashboard"]


def apply_screen_1_filters(page) -> dict:
    """Apply Screen 1 active_filters (skipping הכל) and return that screen block."""
    screen = _dashboard_record()["screen_1_summary"]
    page.apply_filters(screen["active_filters"])
    return screen


def apply_screen_2_filters(page) -> dict:
    """Apply merged Screen 2 top_bar + side_bar filters and return that screen block."""
    screen = _dashboard_record()["screen_2_data_export"]
    filters = {}
    filters.update(screen["active_filters"]["top_bar"])
    filters.update(screen["active_filters"]["side_bar"])
    page.apply_filters(filters)
    return screen


COMPARISON_RULES = ComparisonRules(
    path="kpi_metrics",
    value_mode="exact",
    mapping_access="direct",
    lists="scalar",
)
ROW_RULES = RowRules(
    identity="composite",
    key_text=WHITESPACE_TEXT,
    text=WHITESPACE_TEXT,
    nested=False,
    require_golden_key=True,
    require_mapping_rows=True,
    missing_value=None,
)
ROW_COMPARISON_RULES = ComparisonRules(
    text=WHITESPACE_TEXT,
    value_mode="exact_folded",
    root="rows",
    rows=ROW_RULES,
)


def row_comparison_rules(fields: tuple[str, ...], path: str) -> ComparisonRules:
    """Rules for matching rows by the given identity fields."""
    return replace(ROW_COMPARISON_RULES, path=path, rows=replace(ROW_RULES, fields=fields))


@pytest.mark.sanity
def test_kpi_metrics_match_golden(credit_consumption_dashboard):
    """Objective: Screen 1 KPI cards match nested kpi_metrics after golden filters.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. Read KPI metrics and compare nested values to the golden kpi_metrics block.

    Expected Result: Nested UI KPI values match the golden YAML. The test fails
    when no KPI card title is present.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step("Read KPI metrics and compare to the golden record"):
        if not credit_consumption_dashboard.any_kpi_card_rendered():
            raise AssertionError("KPI cards are not rendered")
        actual = credit_consumption_dashboard.read_kpi_metrics()
        assert_matches(actual, screen["kpi_metrics"], {}, rules=COMPARISON_RULES)


@pytest.mark.sanity
def test_daily_trends_match_golden(credit_consumption_dashboard):
    """Objective: Each toggle combination matches daily_trends_by_toggle via Show as a table.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. For each golden metric and visualization toggle, read daily trends and compare rows.

    Expected Result: Each daily_trends_by_toggle table matches the golden YAML.
    The test fails when the live trends title is absent.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step(
        "Compare each daily trends toggle combination to the golden record"
    ):
        expected_by_key = screen["daily_trends_by_toggle"]
        trends_title = credit_consumption_dashboard.TRENDS_CHART
        if not credit_consumption_dashboard.visual_is_rendered(trends_title):
            raise AssertionError(f"Chart {trends_title!r} is not rendered")
        for key, expected in expected_by_key.items():
            metric, visualization = key.rsplit("_", 1)
            credit_consumption_dashboard.set_metric(metric)
            credit_consumption_dashboard.set_visualization(visualization)
            actual = credit_consumption_dashboard.read_daily_trends()
            field = ("date",)
            assert_matches(
                actual,
                expected,
                {},
                rules=row_comparison_rules(field, f"daily_trends.{key}"),
            )


@pytest.mark.sanity
def test_expenses_by_authority_match_golden(credit_consumption_dashboard):
    """Objective: Authority amounts match expenses_by_authority_millions.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. Read expenses by authority and compare rows to the golden block.

    Expected Result: Each golden authority row matches the UI. The test fails when
    the live authority title is absent.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step(
        "Read expenses by authority and compare to the golden record"
    ):
        title = credit_consumption_dashboard.AUTHORITY_CHART
        if not credit_consumption_dashboard.visual_is_rendered(title):
            raise AssertionError(f"Chart {title!r} is not rendered")
        actual = credit_consumption_dashboard.read_expenses_by_authority()
        assert_matches(
            actual,
            screen["expenses_by_authority_millions"],
            {},
            rules=row_comparison_rules(("authority",), "expenses_by_authority_millions"),
        )


@pytest.mark.sanity
def test_daily_alerts_match_golden(credit_consumption_dashboard):
    """Objective: Daily alert counts match when the visual is readable.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. Read daily alerts and compare rows to the golden daily_alerts block.

    Expected Result: Each golden daily alert row matches the UI. The test fails
    when the live alerts title is absent.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step("Read daily alerts and compare to the golden record"):
        title = credit_consumption_dashboard.ALERTS_CHART
        if not credit_consumption_dashboard.visual_is_rendered(title):
            raise AssertionError(f"Chart {title!r} is not rendered")
        actual = credit_consumption_dashboard.read_daily_alerts()
        assert_matches(
            actual,
            screen["daily_alerts"],
            {},
            rules=row_comparison_rules(("date",), "daily_alerts"),
        )


@pytest.mark.sanity
def test_export_table_match_golden(credit_consumption_dashboard):
    """Objective: Screen 2 export rows match export_table_data after golden filters.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_2_data_export active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Open Screen 2 and apply golden top_bar and side_bar filters.
    2. Read the export table and compare rows to export_table_data.

    Expected Result: Each golden export row matches the UI. The test fails when
    the export grid is absent.
    """
    with validation_step("Open Screen 2 and apply golden export filters"):
        credit_consumption_dashboard.open_export_page()
        screen = apply_screen_2_filters(credit_consumption_dashboard)
    with validation_step("Read the export table and compare to the golden record"):
        if not credit_consumption_dashboard.export_grid_is_rendered():
            raise AssertionError("Export grid is not rendered")
        actual = credit_consumption_dashboard.read_export_table()
        assert_matches(
            actual,
            screen["export_table_data"],
            {},
            rules=row_comparison_rules(("transaction_date", "authority_name", "sub_category"), "export_table_data"),
        )
