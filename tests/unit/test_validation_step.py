"""Step wrapper records a row and re-raises without changing the error."""

import pytest

from reports.test_run_report import TestRunReport, validation_step


def test_validation_step_records_in_progress_row():
    """Objective: A finished phase stays an in-progress CSV row.

    Preconditions / Active Filters: None. A TestRunReport is the current report.

    Test Steps:
    1. Enter a validation step and return normally.

    Expected Result: The report has one row whose action is the step sentence and whose status is -.
    """
    report = TestRunReport.start("tests/unit/test_validation_step.py::test_ok")
    try:
        with validation_step("Expect the documented result"):
            pass
        assert len(report.rows) == 1
        assert report.rows[0].action == "Expect the documented result"
        assert report.rows[0].status == "-"
        assert report.rows[0].query == ""
        assert report.rows[0].output == ""
    finally:
        report.stop_context()


def test_validation_step_marks_assertion_and_reraises():
    """Objective: An assertion failure marks the step failed and keeps its message.

    Preconditions / Active Filters: None. A TestRunReport is the current report.

    Test Steps:
    1. Raise AssertionError inside a validation step.

    Expected Result: The same AssertionError propagates and the step status is נכשל.
    """
    report = TestRunReport.start("tests/unit/test_validation_step.py::test_fail")
    try:
        with pytest.raises(AssertionError, match="ui=1 golden=2"):
            with validation_step("Compare the UI to the golden block"):
                raise AssertionError("ui=1 golden=2")
        assert report.rows[0].status == "נכשל"
        assert report.rows[0].action == "Compare the UI to the golden block"
    finally:
        report.stop_context()


def test_validation_step_skip_is_not_a_failure():
    """Objective: pytest.skip inside a step does not mark the row failed.

    Preconditions / Active Filters: None. A TestRunReport is the current report.

    Test Steps:
    1. Call pytest.skip inside a validation step.

    Expected Result: The skip propagates and the step status stays -.
    """
    report = TestRunReport.start("tests/unit/test_validation_step.py::test_skip")
    try:
        with pytest.raises(pytest.skip.Exception):
            with validation_step("Trigger drilldown"):
                pytest.skip("control absent")
        assert report.rows[0].status == "-"
    finally:
        report.stop_context()


def test_validation_step_without_report_yields():
    """Objective: A step outside a test report does not raise.

    Preconditions / Active Filters: None. No current TestRunReport.

    Test Steps:
    1. Enter a validation step with no current report.

    Expected Result: The block runs and returns.
    """
    with validation_step("Expect the documented result"):
        value = 1
    assert value == 1
