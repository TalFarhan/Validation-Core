"""Unit tests for rendered-zero versus empty visual presence (Layer 2)."""

import pytest

from core.components.visual import classify_presence
from reports.test_run_report import validation_step


@pytest.mark.parametrize(
    ("numbers", "mark_count", "expected"),
    [
        ([0], 0, "value"),
        ([0], 2, "value"),
        ([None], 0, "empty"),
        ([], 0, "empty"),
        ([None, None], 3, "value"),
        ([4, None], 2, "value"),
    ],
)
def test_classify_presence(numbers, mark_count, expected):
    """Objective: Classify presence.

Preconditions / Active Filters: None

Test Steps:
1. Classify rendered presence from numbers and marks.

Expected Result: classify_presence(numbers, mark_count) == expected.
"""
    with validation_step('classify_presence(numbers, mark_count) == expected.'):
        assert classify_presence(numbers, mark_count) == expected


def test_none_cell_is_not_rewritten_to_zero():
    """Objective: None cell is not rewritten to zero.

Preconditions / Active Filters: None

Test Steps:
1. Classify rendered presence from numbers and marks.

Expected Result: None cell is not rewritten to zero.
"""
    with validation_step('None cell is not rewritten to zero.'):
        numbers = [4, None]
        assert classify_presence(numbers, 2) == "value"
        assert numbers[1] is None
