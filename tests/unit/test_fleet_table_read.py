"""Offline checks for the Fleet vehicle-table read and FACT row-count assertion."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.base_page import BasePage
from core.errors import LoadTimeoutError
from tests.ui.fleet.test_table_ui import (
    test_tab_table_row_count_matches_kpi as check_tab_table_row_count,
)


class FakePage:
    def is_closed(self):
        return False


class RecordingLocator:
    def __init__(self, name="locator"):
        self.name = name
        self.filter_kwargs = None
        self.first_used = False
        self.text_queries = []

    @property
    def first(self):
        self.first_used = True
        return self

    def filter(self, **kwargs):
        self.filter_kwargs = kwargs
        return self

    def get_by_text(self, text, exact=False):
        self.text_queries.append((text, exact))
        return self

    def get_by_role(self, role):
        return self


class RecordingFrame:
    def __init__(self):
        self.selectors = []
        self.grid = RecordingLocator("grid")

    def locator(self, selector):
        self.selectors.append(selector)
        return self.grid


def _page():
    from pages.fleet.page import MainDashboardPage

    page = MainDashboardPage.__new__(MainDashboardPage)
    BasePage.__init__(page, FakePage())
    page.dashboard = RecordingFrame()
    page.vehicle_table = page._locate_vehicle_table()
    return page


def test_vehicle_table_locator_is_the_row_selection_grid():
    """Objective: The vehicle table locator selects the matrix, not the first grid.

    Preconditions / Active Filters: Offline fake dashboard frame.

    Test Steps:
    1. Build the vehicle-table locator from a recording frame.

    Expected Result: The locator uses role=grid filtered by בחירת שורה.
    """
    page = _page()
    assert page.dashboard.selectors == ['[role="grid"]']
    assert page.dashboard.grid.filter_kwargs == {"has_text": "בחירת שורה"}
    assert page.dashboard.grid.first_used is True


def test_positive_kpi_with_unread_table_fails_instead_of_skip():
    """Objective: A positive KPI with an unread vehicle table fails.

    Preconditions / Active Filters: Fake dashboard. allocated tab. KPI=1. Table rows=0.

    Test Steps:
    1. Run the tab row-count check with a zero table read.

    Expected Result: The check raises AssertionError and does not skip.
    """
    dashboard = SimpleNamespace(
        select_tab=Mock(),
        get_kpi_value=Mock(return_value=1),
        get_table_row_count=Mock(return_value=0),
    )
    with pytest.raises(AssertionError, match="could not be read"):
        check_tab_table_row_count(dashboard, "allocated")


def test_positive_kpi_with_table_read_timeout_fails():
    """Objective: A vehicle-table load timeout fails the FACT row-count check.

    Preconditions / Active Filters: Fake dashboard. withdrawn tab. KPI=6.

    Test Steps:
    1. Run the tab row-count check while the table reader raises LoadTimeoutError.

    Expected Result: The timeout propagates as a failure.
    """
    dashboard = SimpleNamespace(
        select_tab=Mock(),
        get_kpi_value=Mock(return_value=6),
        get_table_row_count=Mock(
            side_effect=LoadTimeoutError("vehicle table", steps_ms=[1000])
        ),
    )
    with pytest.raises(LoadTimeoutError, match="vehicle table"):
        check_tab_table_row_count(dashboard, "withdrawn")


def test_matching_fact_table_rows_pass():
    """Objective: Matching FACT table rows still pass the row-count check.

    Preconditions / Active Filters: Fake dashboard. allocated tab. KPI=1. Rows=1.

    Test Steps:
    1. Run the tab row-count check with matching KPI and rows.

    Expected Result: The check returns without skipping or failing.
    """
    dashboard = SimpleNamespace(
        select_tab=Mock(),
        get_kpi_value=Mock(return_value=1),
        get_table_row_count=Mock(return_value=1),
    )
    check_tab_table_row_count(dashboard, "allocated")
