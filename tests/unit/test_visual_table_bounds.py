"""Unit tests for Show-as-a-table click bounds. No browser."""

from core.components.visual_table import format_read_failure, target_within_bounds
from reports.test_run_report import validation_step

_HOST = {"x": 0, "y": 0, "width": 200, "height": 160}


def test_inset_plot_is_inside_the_host():
    """Objective: A plot inset in the host is a valid right-click target.

    Preconditions / Active Filters: None

    Test Steps:
    1. Compare an inset box with the host box.

    Expected Result: target_within_bounds is true.
    """
    with validation_step("target_within_bounds(inset, host) is true."):
        inset = {"x": 10, "y": 10, "width": 100, "height": 80}
        assert target_within_bounds(inset, _HOST) is True


def test_plot_below_the_host_is_outside():
    """Objective: The next chart, sitting below the host, is not a target.

    Preconditions / Active Filters: None

    Test Steps:
    1. Compare a box below the host with the host box.

    Expected Result: target_within_bounds is false.
    """
    with validation_step("target_within_bounds(below, host) is false."):
        below = {"x": 10, "y": 170, "width": 100, "height": 80}
        assert target_within_bounds(below, _HOST) is False


def test_zero_width_box_is_outside():
    """Objective: A zero-width box is not a clickable plot.

    Preconditions / Active Filters: None

    Test Steps:
    1. Compare a zero-width box with the host box.

    Expected Result: target_within_bounds is false.
    """
    with validation_step("target_within_bounds(empty, host) is false."):
        empty = {"x": 10, "y": 10, "width": 0, "height": 40}
        assert target_within_bounds(empty, _HOST) is False


def test_edge_aligned_plot_is_inside_with_slack():
    """Objective: A plot flush with the host edge stays inside the 8px slack.

    Preconditions / Active Filters: None

    Test Steps:
    1. Compare a box that matches the host edges, using slack 8.

    Expected Result: target_within_bounds is true.
    """
    with validation_step("target_within_bounds(host, host, slack_px=8) is true."):
        aligned = {"x": 0, "y": 0, "width": 200, "height": 160}
        assert target_within_bounds(aligned, _HOST, slack_px=8) is True


def test_failure_text_names_the_step_and_the_target():
    """Objective: A read failure names the step, the caller, the target, and the cause.

    Preconditions / Active Filters: None

    Test Steps:
    1. Format a right_click_target failure.

    Expected Result: The text contains the step, the name, the target, and the cause.
    """
    with validation_step("format_read_failure names step, name, target, and cause."):
        text = format_read_failure(
            "final_resilience_score", "right_click_target", "svg", "outside"
        )
        assert "right_click_target" in text
        assert "final_resilience_score" in text
        assert "svg" in text
        assert "outside" in text
