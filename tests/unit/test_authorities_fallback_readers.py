"""Regression checks for Authorities Status navigation and selection fallbacks."""

from unittest.mock import MagicMock

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from core.errors import LoadTimeoutError, ReadError
from pages.authorities_status.common import VisualNotFoundError
from pages.authorities_status.page import AuthoritiesStatusPage


@pytest.fixture
def dashboard():
    page = AuthoritiesStatusPage.__new__(AuthoritiesStatusPage)
    page.page = MagicMock()
    page.page.is_closed.return_value = False
    page.timeout = 5000
    return page


def test_svg_navigation_control_uses_text_content(dashboard):
    """Objective: Navigation reads SVG controls and clicks the matching screen.

    Preconditions / Active Filters: A navigation control has no aria-label and does not support inner_text.
    Test Steps: Search for a screen whose label is stored in an SVG control.
    Expected Result: The matching control is clicked.
    """
    node = MagicMock()
    node.get_attribute.return_value = None
    node.inner_text.side_effect = PlaywrightError("Node is not an HTMLElement")
    node.text_content.return_value = "Target screen"
    nodes = MagicMock()
    nodes.filter.return_value = nodes
    nodes.count.return_value = 1
    nodes.nth.return_value = node
    frame = MagicMock()
    frame.get_by_role.return_value = nodes
    dashboard._report_frame = lambda: frame

    assert dashboard._click_page_nav(["Target screen"]) is True
    node.click.assert_called_once_with(force=True, timeout=5000)


@pytest.mark.parametrize("error", ["browser read failed", "Node is not an HTMLElement"])
def test_navigation_read_failure_still_fails(dashboard, error):
    """Objective: An unreadable navigation control fails the test.

    Preconditions / Active Filters: Reading the control text fails, including the SVG fallback.
    Test Steps: Search navigation controls with failing text reads.
    Expected Result: The search raises a failure and clicks nothing.
    """
    node = MagicMock()
    node.get_attribute.return_value = None
    node.inner_text.side_effect = PlaywrightError(error)
    node.text_content.side_effect = PlaywrightError("SVG read failed")
    nodes = MagicMock()
    nodes.filter.return_value = nodes
    nodes.count.return_value = 1
    nodes.nth.return_value = node
    frame = MagicMock()
    frame.get_by_role.return_value = nodes
    dashboard._report_frame = lambda: frame

    with pytest.raises((ReadError, LoadTimeoutError)):
        dashboard._click_page_nav(["Target screen"])
    node.click.assert_not_called()


@pytest.mark.parametrize(
    "after, expected",
    [("01/01/2026", False), ("02/01/2026", True), ("", None)],
)
def test_date_scroll_timeout_rereads_dates(dashboard, after, expected):
    """Objective: A date-list scroll timeout is resolved by rereading the visible dates.

    Preconditions / Active Filters: The date list was scrolled and the change wait timed out.
    Test Steps: Return unchanged, changed, or missing dates after the timeout.
    Expected Result: Scrolling stops, continues, or fails respectively.
    """
    container = MagicMock()
    container.bounding_box.return_value = None
    dashboard._last_visible_date_text = MagicMock(side_effect=["01/01/2026", after])
    dashboard._date_scroll_container = lambda: container
    dashboard._bump_scroll_top = lambda *_: True
    dashboard._visible_date_row = lambda: None
    frame = MagicMock()
    frame.wait_for_function.side_effect = PlaywrightTimeoutError("no change")
    dashboard._report_content_frame = lambda: frame

    if expected is None:
        with pytest.raises(ReadError):
            dashboard._scroll_date_list()
    else:
        assert dashboard._scroll_date_list() is expected


def test_date_scroll_browser_error_fails(dashboard):
    """Objective: A browser error while waiting for date scrolling fails the test.

    Preconditions / Active Filters: The date-list wait raises a non-timeout browser error.
    Test Steps: Scroll the date list.
    Expected Result: A contextual read error is raised.
    """
    dashboard._last_visible_date_text = lambda: "01/01/2026"
    dashboard._date_scroll_container = lambda: None
    dashboard._visible_date_row = lambda: None
    frame = MagicMock()
    frame.wait_for_function.side_effect = PlaywrightError("frame detached")
    dashboard._report_content_frame = lambda: frame

    with pytest.raises(ReadError, match="frame detached"):
        dashboard._scroll_date_list()


@pytest.mark.parametrize("error_type", [PlaywrightTimeoutError, PlaywrightError])
def test_dropdown_timeout_returns_to_selection_verification(dashboard, error_type):
    """Objective: Only a dropdown visibility timeout returns control to the selection caller.

    Preconditions / Active Filters: The dropdown is closed and its rows cannot be waited for.
    Test Steps: Open the dropdown with a timeout or another browser error.
    Expected Result: A timeout returns to the caller; another browser error fails.
    """
    rows = MagicMock()
    rows.first.wait_for.side_effect = error_type("dropdown unavailable")
    dashboard._sandbox_dropdown_visible = lambda _: False
    dashboard._sandbox_arrow = lambda _: MagicMock()
    dashboard._sandbox_dropdown_items = lambda _: rows

    if error_type is PlaywrightTimeoutError:
        assert dashboard._open_sandbox_dropdown(MagicMock(), MagicMock()) is None
    else:
        with pytest.raises(ReadError, match="dropdown unavailable"):
            dashboard._open_sandbox_dropdown(MagicMock(), MagicMock())


def test_missing_dropdown_selection_still_fails(dashboard):
    """Objective: A district that cannot be restored fails the test.

    Preconditions / Active Filters: The dropdown times out and the requested district never appears.
    Test Steps: Restore the district after a date change.
    Expected Result: An assertion reports the missing district.
    """
    rows = MagicMock()
    rows.first.wait_for.side_effect = PlaywrightTimeoutError("no rows")
    dashboard.timeout = 1
    dashboard._wait_sandbox_input = lambda *_, **___: (MagicMock(), MagicMock())
    dashboard._wait_sandbox_options = lambda *_, **___: False
    dashboard._sandbox_pick_now = lambda *_, **__: {"ok": False}
    dashboard._sandbox_dropdown_visible = lambda _: False
    dashboard._sandbox_arrow = lambda _: MagicMock()
    dashboard._sandbox_dropdown_items = lambda _: rows
    dashboard._pick_sandbox_choice = lambda *_: False
    dashboard._sandbox_has_value = lambda *_: False
    dashboard._chips = lambda _: []

    with pytest.raises(AssertionError, match="does not contain"):
        dashboard._reselect_sandbox_after_date("district", "Haifa")


@pytest.mark.parametrize("nested", [True, False])
def test_table_menu_timeout_checks_other_frames(dashboard, nested):
    """Objective: The table menu search continues in other frames after the initial wait.

    Preconditions / Active Filters: The report frame does not show the table menu.
    Test Steps: Search with and without the menu in a nested frame.
    Expected Result: A nested menu is clicked; otherwise the caller receives False and can try another gesture.
    """
    report = MagicMock()
    report.get_by_text.return_value.filter.return_value.first.wait_for.side_effect = (
        PlaywrightTimeoutError("menu absent")
    )
    other = MagicMock()
    absent = MagicMock()
    absent.filter.return_value = absent
    absent.count.return_value = 0
    report.get_by_text.return_value.filter.return_value.count.return_value = 0
    item = MagicMock()
    item.filter.return_value = item
    item.count.return_value = 1 if nested else 0
    other.get_by_text.return_value = item
    dashboard.page.get_by_text.return_value = absent
    dashboard.page.frames = [report, other]
    dashboard._report_frame = lambda: report

    assert dashboard._click_show_table_in_any_frame() is nested
    assert item.first.click.call_count == (1 if nested else 0)


def test_table_menu_closed_page_fails(dashboard):
    """Objective: Closing the browser during the table menu wait fails the test.

    Preconditions / Active Filters: The page is closed and waiting for the menu times out.
    Test Steps: Search for the table menu.
    Expected Result: A contextual read error is raised.
    """
    report = MagicMock()
    report.get_by_text.return_value.filter.return_value.first.wait_for.side_effect = (
        PlaywrightTimeoutError("menu absent")
    )
    dashboard._report_frame = lambda: report
    dashboard.page.is_closed.return_value = True

    with pytest.raises(ReadError, match="page closed"):
        dashboard._click_show_table_in_any_frame()


@pytest.mark.parametrize(
    "parent, error, succeeds",
    [
        ('רשויות שבהן הוחמרו הנחיות פקע"ר\nללא', "missing", True),
        ("unrelated parent text", "missing", False),
        ('רשויות שבהן הוחמרו הנחיות פקע"ר\nללא', "read", False),
    ],
)
def test_summary_scope_uses_parent_only_for_present_label(dashboard, parent, error, succeeds):
    """Objective: Summary fields share a parent visual only when that parent contains their label.

    Preconditions / Active Filters: No separate visual matches the field label.
    Test Steps: Read the summary scope with a matching parent, an unrelated parent, or a failed read.
    Expected Result: The matching parent supplies the value; otherwise the read fails.
    """
    key = "רשויות_שבהן_הוחמרו_הנחיות_פקער"
    failure = VisualNotFoundError("missing visual") if error == "missing" else ReadError("failed read")
    dashboard._visual_blob = MagicMock(side_effect=failure)

    if succeeds:
        local = dashboard._summary_scope(key, parent)
        assert local == parent
        assert dashboard._text_after(local, key.replace("_", " ")) == "ללא"
    else:
        with pytest.raises(type(failure)):
            dashboard._summary_scope(key, parent)
