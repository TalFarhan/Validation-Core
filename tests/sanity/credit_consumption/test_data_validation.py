"""Credit Consumption checks against the Purim 2026 golden record."""

from pathlib import Path

import pytest
import yaml

from reports.test_run_report import validation_step
from tests.sanity.credit_consumption.conftest import (
    credit_consumption_dashboard,
)

_GOLDEN_RECORD = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "credit_consumption"
    / "db_sanity_purim2026.yaml"
)


def load_sanity_data() -> dict:
    """Load the credit golden record from the repository data directory."""
    with _GOLDEN_RECORD.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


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


def _fold_compare(value):
    """Fold nbsp and repeated whitespace. Golden YAML values stay unchanged."""
    if not isinstance(value, str):
        return value
    return " ".join(value.replace("\u00a0", " ").split())


def _assert_nested(actual, expected, path: str = "") -> None:
    """Every golden key is present and equal. Extra UI keys are ignored."""
    if isinstance(expected, dict):
        if expected and not actual:
            raise AssertionError(
                f"empty reader result for {path or 'kpi_metrics'}"
            )
        for key, value in expected.items():
            child = f"{path}.{key}" if path else str(key)
            assert key in actual, f"missing {child} in {sorted(actual)}"
            _assert_nested(actual[key], value, child)
        return
    assert actual == expected, f"{path}: ui={actual!r} golden={expected!r}"


def _index_rows(rows: list[dict], key_fields: tuple[str, ...]) -> dict[tuple, dict]:
    """Index UI rows by the given fields so extra rows can be ignored."""
    indexed: dict[tuple, dict] = {}
    for row in rows:
        key = tuple(_fold_compare(row.get(field)) for field in key_fields)
        indexed[key] = row
    return indexed


def _assert_golden_rows(actual: list[dict], expected: list[dict], key_fields: tuple[str, ...], label: str) -> None:
    """Every golden row is present. Extra UI rows are ignored."""
    if expected and not actual:
        raise AssertionError(f"{label} returned no rows")
    indexed = _index_rows(actual, key_fields)
    for gold in expected:
        key = tuple(_fold_compare(gold[field]) for field in key_fields)
        assert key in indexed, f"missing {label} row {key!r} in {sorted(indexed)}"
        actual_row = indexed[key]
        for field, value in gold.items():
            actual_value = actual_row.get(field)
            if isinstance(value, str) or isinstance(actual_value, str):
                matched = _fold_compare(actual_value) == _fold_compare(value)
            else:
                matched = actual_value == value
            assert matched, (
                f"{label} {key!r} {field}: ui={actual_value!r} golden={value!r}"
            )


@pytest.mark.sanity
def test_export_page_opens(credit_consumption_dashboard):
    """Objective: Screen 2 opens through the bilingual page-rail without a load timeout.

    Preconditions / Active Filters: Credit consumption dashboard fixture.

    Test Steps:
    1. Open the export page and confirm Screen 2 is active.

    Expected Result: export_page_is_open returns true after open_export_page.
    """
    with validation_step("Open the export page and confirm Screen 2 is active"):
        credit_consumption_dashboard.open_export_page()
        assert credit_consumption_dashboard.export_page_is_open()


@pytest.mark.sanity
def test_kpi_metrics_match_golden(credit_consumption_dashboard):
    """Objective: Screen 1 KPI cards match nested kpi_metrics after golden filters.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. Read KPI metrics and compare nested values to the golden kpi_metrics block.

    Expected Result: Nested UI KPI values match the golden YAML. Skip only when
    no KPI card title is present.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step("Read KPI metrics and compare to the golden record"):
        if not credit_consumption_dashboard.any_kpi_card_rendered():
            pytest.skip("KPI cards are not rendered")
        actual = credit_consumption_dashboard.read_kpi_metrics()
        _assert_nested(actual, screen["kpi_metrics"])


@pytest.mark.sanity
def test_daily_trends_match_golden(credit_consumption_dashboard):
    """Objective: Each toggle combination matches daily_trends_by_toggle via Show as a table.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. For each golden metric and visualization toggle, read daily trends and compare rows.

    Expected Result: Each daily_trends_by_toggle table matches the golden YAML.
    Skip only when the live trends title is absent.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step(
        "Compare each daily trends toggle combination to the golden record"
    ):
        expected_by_key = screen["daily_trends_by_toggle"]
        trends_title = credit_consumption_dashboard.TRENDS_CHART
        if not credit_consumption_dashboard.visual_is_rendered(trends_title):
            pytest.skip(f"Chart {trends_title!r} is not rendered")
        for key, expected in expected_by_key.items():
            metric, visualization = key.rsplit("_", 1)
            credit_consumption_dashboard.set_metric(metric)
            credit_consumption_dashboard.set_visualization(visualization)
            actual = credit_consumption_dashboard.read_daily_trends()
            field = ("date",)
            _assert_golden_rows(actual, expected, field, f"daily_trends.{key}")


@pytest.mark.sanity
def test_expenses_by_authority_match_golden(credit_consumption_dashboard):
    """Objective: Authority amounts match expenses_by_authority_millions.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. Read expenses by authority and compare rows to the golden block.

    Expected Result: Each golden authority row matches the UI. Skip only when the
    live authority title is absent.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step(
        "Read expenses by authority and compare to the golden record"
    ):
        title = credit_consumption_dashboard.AUTHORITY_CHART
        if not credit_consumption_dashboard.visual_is_rendered(title):
            pytest.skip(f"Chart {title!r} is not rendered")
        actual = credit_consumption_dashboard.read_expenses_by_authority()
        _assert_golden_rows(
            actual,
            screen["expenses_by_authority_millions"],
            ("authority",),
            "expenses_by_authority_millions",
        )


@pytest.mark.sanity
def test_daily_alerts_match_golden(credit_consumption_dashboard):
    """Objective: Daily alert counts match when the visual is readable.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_1_summary active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Apply Screen 1 golden active filters.
    2. Read daily alerts and compare rows to the golden daily_alerts block.

    Expected Result: Each golden daily alert row matches the UI. Skip only when
    the live alerts title is absent.
    """
    with validation_step("Apply Screen 1 golden active filters"):
        screen = apply_screen_1_filters(credit_consumption_dashboard)
    with validation_step("Read daily alerts and compare to the golden record"):
        title = credit_consumption_dashboard.ALERTS_CHART
        if not credit_consumption_dashboard.visual_is_rendered(title):
            pytest.skip(f"Chart {title!r} is not rendered")
        actual = credit_consumption_dashboard.read_daily_alerts()
        _assert_golden_rows(actual, screen["daily_alerts"], ("date",), "daily_alerts")


@pytest.mark.sanity
def test_export_table_match_golden(credit_consumption_dashboard):
    """Objective: Screen 2 export rows match export_table_data after golden filters.

    Preconditions / Active Filters: Credit consumption dashboard fixture. Golden
    screen_2_data_export active_filters from data/credit_consumption/db_sanity_purim2026.yaml.

    Test Steps:
    1. Open Screen 2 and apply golden top_bar and side_bar filters.
    2. Read the export table and compare rows to export_table_data.

    Expected Result: Each golden export row matches the UI. Skip only when the
    export grid is absent.
    """
    with validation_step("Open Screen 2 and apply golden export filters"):
        credit_consumption_dashboard.open_export_page()
        screen = apply_screen_2_filters(credit_consumption_dashboard)
    with validation_step("Read the export table and compare to the golden record"):
        if not credit_consumption_dashboard.export_grid_is_rendered():
            pytest.skip("Export grid is not rendered")
        actual = credit_consumption_dashboard.read_export_table()
        _assert_golden_rows(
            actual,
            screen["export_table_data"],
            ("transaction_date", "authority_name", "sub_category"),
            "export_table_data",
        )
