"""Population page mechanics. No warehouse comparison."""

from datetime import date

from core.components.chart import Chart
from reports.test_run_report import validation_step
from tests.ui.alerts_analysis_dashboard.population_snapshot import (
    same_snapshot,
    take_snapshot,
)


def test_population_suite_opens_second_page(population_dashboard):
    """Objective: The suite is on the population page before any later assertion.

    Preconditions / Active Filters: The population dashboard fixture has opened the population page.

    Test Steps:
    1. Assert the district chart title anchor is visible.

    Expected Result: The district chart title locator is visible in the report iframe.
    """
    with validation_step("Assert the population page district chart anchor is visible"):
        anchor = population_dashboard._iframe_phrase_locator(
            population_dashboard.district_chart_title()
        )
        assert anchor.is_visible()


def test_clear_restores_population_snapshot(population_dashboard):
    """Objective: Dates, day/night, and the 0-349 range clear back to the bounded window.

    Preconditions / Active Filters: The population dashboard fixture has opened the population page.

    Test Steps:
    1. Clear filters, set the baseline date range, and capture a snapshot.
    2. Apply between-dates, day/night, and value-range filters and confirm the snapshot changes.
    3. Clear filters, restore the baseline range, and confirm the snapshot matches again.

    Expected Result: The filtered snapshot differs from the baseline, then clearing filters restores the baseline snapshot.
    """
    page = population_dashboard
    with validation_step("Clear filters, set the baseline date range, and capture a snapshot"):
        page.clear_filters()
        page.set_date_range("01/09/2026", "15/10/2026")
        before = take_snapshot(page)
    with validation_step("Apply date, day/night, and value filters and confirm the snapshot changes"):
        page.set_between_dates("01/09/2026", "01/10/2026")
        page.set_day_night("day")
        page.set_day_night("night")
        page.set_value_range(0, 349)
        during = take_snapshot(page)
        assert not same_snapshot(before, during)
    with validation_step("Clear filters and confirm the snapshot matches the baseline"):
        page.clear_filters()
        page.set_date_range("01/09/2026", "15/10/2026")
        assert same_snapshot(before, take_snapshot(page))


def test_day_plus_night_equals_untoggled_sum(population_dashboard):
    """Objective: Day hours plus night hours equal the dates chart inside one date window.

    Preconditions / Active Filters: The population dashboard fixture has opened the population page.

    Test Steps:
    1. Clear filters, set the date range, and read the untoggled dates chart total.
    2. Read day and night totals from the dates chart.
    3. Assert day plus night equals the untoggled total.

    Expected Result: day + night == untoggled.
    """
    page = population_dashboard
    with validation_step("Clear filters, set the date range, and read the untoggled dates chart total"):
        page.clear_filters()
        page.set_date_range("01/09/2026", "15/10/2026")
        untoggled = page.chart_total(page.DATES_CHART)
    with validation_step("Read day and night totals from the dates chart"):
        page.set_day_night("day")
        day = page.chart_total(page.DATES_CHART)
        page.set_day_night("off")
        page.set_day_night("night")
        night = page.chart_total(page.DATES_CHART)
    with validation_step("Assert day plus night equals the untoggled total"):
        assert day + night == untoggled


def test_hour_date_and_district_sums_match(population_dashboard):
    """Objective: The 24-hour, dates, and district charts agree on one explicit date range.

    Preconditions / Active Filters: The population dashboard fixture has opened the population page.

    Test Steps:
    1. Clear filters, set the date range, and read totals from the hour, dates, and district charts.
    2. Assert all three chart totals are equal.

    Expected Result: hour_total == district_total == dates_total.
    """
    page = population_dashboard
    with validation_step("Clear filters, set the date range, and read hour, dates, and district chart totals"):
        page.clear_filters()
        # page.set_date_range("01/09/2026", date.today().strftime("%d/%m/%Y"))
        page.set_date_range("01/09/2026", "15/10/2026")

        page.set_district_aggregation("sum")
        hour_total = page.chart_total(page.HOUR_CHART)
        dates_total = page.chart_total(page.DATES_CHART)
        district_total = page.chart_total(page.district_chart_title())
    with validation_step("Assert hour, dates, and district chart totals match"):
        assert hour_total == district_total == dates_total, (
            f"hour={hour_total} district={district_total} dates={dates_total}"
        )


def test_population_cards_within_total(population_dashboard):
    """Objective: Warned and unprotected populations are each at most the total.

    Preconditions / Active Filters: The population dashboard fixture has opened the population page.

    Test Steps:
    1. Clear filters and read the total, warned, and unprotected card values.
    2. Assert warned and unprotected are each at most the total.

    Expected Result: read_card('warned') <= total and read_card('unprotected') <= total.
    """
    page = population_dashboard
    with validation_step("Clear filters and read population card values"):
        page.clear_filters()
        total = page.read_card("total")
    with validation_step("Assert warned and unprotected populations are at most the total"):
        assert page.read_card("warned") <= total
        assert page.read_card("unprotected") <= total


def test_settlement_series_match_legend(population_dashboard):
    """Objective: Legend order matches the contract indexes for the two settlement series.

    Preconditions / Active Filters: The population dashboard fixture has opened the population page.

    Test Steps:
    1. Read settlement chart series labels and compare to the warned and unwarned series constants.

    Expected Result: series[0] == page.WARNED_SERIES and series[1] == page.UNWARNED_SERIES.
    """
    page = population_dashboard
    with validation_step("Read settlement chart series and compare to legend contract indexes"):
        chart = Chart(page=page.page, frame=page._report_frame(), timeout_ms=page.timeout)
        series = chart.read(page.SETTLEMENT_CHART, scope=page.PAGE_TITLE).series
        assert series[0] == page.WARNED_SERIES
        assert series[1] == page.UNWARNED_SERIES