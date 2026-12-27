"""Offline tests for the public inquiries grid paint wait. No browser."""

import inspect

from playwright.sync_api import Error

from core.base_page import BasePage

from pages.public_inquiries.page import PublicInquiriesPage
from reports.test_run_report import validation_step


class _Node:
    """Locator double. ``evaluate`` is the only wait surface."""

    def __init__(self, results: list) -> None:
        self._results = list(results)
        self.calls = 0

    def evaluate(self, _script: str):
        self.calls += 1
        value = self._results.pop(0)
        if isinstance(value, BaseException):
            raise value
        return value


def _page() -> PublicInquiriesPage:
    page = PublicInquiriesPage.__new__(PublicInquiriesPage)
    BasePage.__init__(page, None)
    return page


def test_painted_cell_returns_on_first_evaluate():
    """Objective: A painted data cell ends the wait on the first evaluate.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Evaluate a locator double that returns true.

    Expected Result: The wait returns and evaluate ran once.
    """
    node = _Node([True])
    with validation_step("The wait returns and evaluate ran once."):
        _page()._poll_grid_data(node, timeout_ms=4_000)
        assert node.calls == 1


def test_empty_budget_does_not_sleep(monkeypatch):
    """Objective: A due paint budget returns without sleeping.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Evaluate a locator double that returns false with a zero budget.

    Expected Result: The wait returns, evaluate runs at most once, and sleep is not called.
    """
    slept: list[float] = []
    monkeypatch.setattr(
        "pages.public_inquiries.page.time.sleep",
        lambda seconds: slept.append(seconds),
    )
    node = _Node([False])
    with validation_step("The wait returns without sleeping."):
        _page()._poll_grid_data(node, timeout_ms=0)
        assert slept == []
        assert node.calls <= 1


def test_replaced_node_is_evaluated_again():
    """Objective: A detached evaluate is followed by a new evaluate.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Raise a Playwright error on the first evaluate.
    2. Return true on the second evaluate.

    Expected Result: The wait returns after two evaluate calls.
    """
    node = _Node([Error("detached"), True])
    with validation_step("The wait returns after two evaluate calls."):
        _page()._poll_grid_data(node, timeout_ms=4_000)
        assert node.calls == 2


def test_source_evaluates_the_locator():
    """Objective: The grid wait evaluates the live locator.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Read the source of _poll_grid_data.

    Expected Result: The source calls evaluate and does not call wait_for_function.
    """
    source = inspect.getsource(PublicInquiriesPage._poll_grid_data)
    with validation_step("The source evaluates the locator."):
        assert "evaluate" in source
        assert "wait_for_function" not in source
