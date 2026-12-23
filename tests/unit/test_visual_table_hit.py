"""Unit tests for a chart right-click hit. No browser."""

from core.components.visual_table import click_point_action
from reports.test_run_report import validation_step


def test_clear_point_is_a_click():
    """Objective: A clear point on the visual may be right-clicked.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify a clear svg hit.

    Expected Result: The action is click.
    """
    with validation_step("click_point_action(clear, svg) is click."):
        assert click_point_action("clear", "svg") == "click"


def test_in_bounds_tooltip_overlay_is_an_overlay():
    """Objective: A tooltip cover inside the visual is the overlay workaround.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify rect.tooltip-overlay.

    Expected Result: The action is overlay.
    """
    with validation_step("click_point_action(covered, rect.tooltip-overlay) is overlay."):
        assert click_point_action("covered", "rect.tooltip-overlay") == "overlay"


def test_tooltip_overlay_inside_the_target_is_an_overlay():
    """Objective: A tooltip rect inside the visual is still the overlay workaround.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify a child rect.tooltip-overlay.

    Expected Result: The action is overlay. A chart mark stays a reject.
    """
    with validation_step("click_point_action(child, rect.tooltip-overlay) is overlay."):
        assert click_point_action("child", "rect.tooltip-overlay") == "overlay"


def test_clear_catcher_inside_the_target_is_an_overlay():
    """Objective: A Power BI clear-catcher rect is a cover, not a chart mark.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify a child rect.clearCatcher.

    Expected Result: The action is overlay.
    """
    with validation_step("click_point_action(child, rect.clearCatcher) is overlay."):
        assert click_point_action("child", "rect.clearCatcher") == "overlay"


def test_chart_mark_is_rejected():
    """Objective: A chart mark is not a right-click.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify a child interactivity line.

    Expected Result: The action is reject.
    """
    with validation_step("click_point_action(child, path) is reject."):
        assert click_point_action("child", "path.interactivity-line") == "reject"


def test_outside_hit_is_rejected():
    """Objective: A node outside the visual is not a right-click.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify an outside div.

    Expected Result: The action is reject.
    """
    with validation_step("click_point_action(outside, div) is reject."):
        assert click_point_action("outside", "div") == "reject"


def test_empty_probe_is_rejected():
    """Objective: A probe that finds nothing is not a right-click.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify an empty probe.

    Expected Result: The action is reject.
    """
    with validation_step("click_point_action(none, empty) is reject."):
        assert click_point_action("none", "") == "reject"


def test_other_cover_is_rejected():
    """Objective: A cover that is not a tooltip overlay is not clicked.

    Preconditions / Active Filters: None

    Test Steps:
    1. Classify a covered div.other.

    Expected Result: The action is reject.
    """
    with validation_step("click_point_action(covered, div.other) is reject."):
        assert click_point_action("covered", "div.other") == "reject"
