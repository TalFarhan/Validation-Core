"""Unit tests for generic bar/column shape rules (Layer 2). No browser."""

from core.components.chart import (
    ChartCategory,
    align_categories,
    category_count,
    reading_state,
    series_is_descending,
)
from reports.test_run_report import validation_step


def test_descending_ties_pass_and_count_is_categories():
    """Objective: Descending ties pass and count is categories.

Preconditions / Active Filters: None

Test Steps:
1. Evaluate chart categories with the shape helpers.

Expected Result: Descending ties pass and count is categories.
"""
    with validation_step('Descending ties pass and count is categories.'):
        categories = (
            ChartCategory("A", (5, 1)),
            ChartCategory("B", (5, 4)),
            ChartCategory("C", (2, 0)),
        )
        assert series_is_descending(categories, 0) is True
        assert category_count(categories) == 3


def test_descending_fails_when_a_later_value_is_larger():
    """Objective: Descending fails when a later value is larger.

Preconditions / Active Filters: None

Test Steps:
1. Evaluate chart categories with the shape helpers.

Expected Result: Descending fails when a later value is larger.
"""
    with validation_step('Descending fails when a later value is larger.'):
        categories = (
            ChartCategory("A", (5,)),
            ChartCategory("B", (9,)),
        )
        assert series_is_descending(categories, 0) is False
        assert category_count(categories) == 2


def test_single_zero_category_passes():
    """Objective: Single zero category passes.

Preconditions / Active Filters: None

Test Steps:
1. Evaluate chart categories with the shape helpers.

Expected Result: Single zero category passes.
"""
    with validation_step('Single zero category passes.'):
        categories = (ChartCategory("A", (0,)),)
        assert series_is_descending(categories, 0) is True
        assert category_count(categories) == 1


def test_none_series_cell_fails_descending_and_stays_absent():
    """Objective: None series cell fails descending and stays absent.

Preconditions / Active Filters: None

Test Steps:
1. Evaluate chart categories with the shape helpers.

Expected Result: None series cell fails descending and stays absent.
"""
    with validation_step('None series cell fails descending and stays absent.'):
        categories = align_categories(
            ("A", "B"),
            ("left", "right"),
            ((4, None), (1, 2)),
        )
        assert categories[0].values == (4, None)
        assert categories[0].values[1] is None
        assert series_is_descending(categories, 1) is False


def test_two_series_keep_legend_order_and_count_categories_not_bars():
    """Objective: Two series keep legend order and count categories not bars.

Preconditions / Active Filters: None

Test Steps:
1. Evaluate chart categories with the shape helpers.

Expected Result: Two series keep legend order and count categories not bars.
"""
    with validation_step('Two series keep legend order and count categories not bars.'):
        categories = align_categories(
            ("A", "B"),
            ("left", "right"),
            ((5, 1), (2, 0)),
        )
        assert category_count(categories) == 2
        assert categories[0].values == (5, 1)
        assert categories[1].values == (2, 0)


def test_empty_chart_is_not_a_sorted_zero():
    """Objective: Empty chart is not a sorted zero.

Preconditions / Active Filters: None

Test Steps:
1. Evaluate chart categories with the shape helpers.

Expected Result: Empty chart is not a sorted zero.
"""
    with validation_step('Empty chart is not a sorted zero.'):
        assert category_count(()) == 0
        assert series_is_descending((), 0) is False
        assert reading_state((), 0) == "empty"
