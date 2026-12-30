"""Unit tests for Show-as-a-table row mapping. No browser."""

from core.components.visual_table import rows_to_label_values
from reports.test_run_report import validation_step


def test_text_cell_and_integer_cell():
    """Objective: Text cell and integer cell.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows) == {"alpha": 12}.
"""
    with validation_step('rows_to_label_values(rows) == {"alpha": 12}.'):
        rows = [{"category": "alpha", "count": "12"}]
        assert rows_to_label_values(rows) == {"alpha": 12}


def test_zero_is_a_value():
    """Objective: Zero is a value.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows) == {"alpha": 0}.
"""
    with validation_step('rows_to_label_values(rows) == {"alpha": 0}.'):
        rows = [{"name": "alpha", "count": "0"}]
        assert rows_to_label_values(rows) == {"alpha": 0}


def test_thousands_separators_and_bidi_marks_are_stripped():
    """Objective: Thousands separators and bidi marks are stripped.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows) == {"unit": 1234}.
"""
    with validation_step('rows_to_label_values(rows) == {"unit": 1234}.'):
        rows = [{"name": "unit\u200f", "count": "1,234"}]
        assert rows_to_label_values(rows) == {"unit": 1234}


def test_skip_label_drops_total_rows():
    """Objective: Skip label drops total rows.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows, skip_labels=(token,)) == {"alpha": 4}.
"""
    with validation_step('rows_to_label_values(rows, skip_labels=(token,)) == {"alpha": 4}.'):
        token = 'סה"כ'
        rows = [
            {"name": "alpha", "count": "4"},
            {"name": token, "count": "9"},
            {"name": f"{token} אחר", "count": "1"},
        ]
        assert rows_to_label_values(rows, skip_labels=(token,)) == {"alpha": 4}


def test_pie_cell_keeps_the_name_and_the_leading_count():
    """Objective: Pie cell keeps the name and the leading count.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows) == {"name": 3}.
"""
    with validation_step('rows_to_label_values(rows) == {"name": 3}.'):
        rows = [{"slice": "name 3 (50.0%)"}]
        assert rows_to_label_values(rows) == {"name": 3}


def test_doubled_power_bi_label_collapses():
    """Objective: Doubled power bi label collapses.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows) == {"מחוז דן": 2}.
"""
    with validation_step('rows_to_label_values(rows) == {"מחוז דן": 2}.'):
        rows = [{"name": "מחוז דןמחוז דן", "count": "2"}]
        assert rows_to_label_values(rows) == {"מחוז דן": 2}


def test_first_value_wins_for_a_repeated_label():
    """Objective: First value wins for a repeated label.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows) == {"alpha": 1}.
"""
    with validation_step('rows_to_label_values(rows) == {"alpha": 1}.'):
        rows = [
            {"name": "alpha", "count": "1"},
            {"name": "alpha", "count": "9"},
        ]
        assert rows_to_label_values(rows) == {"alpha": 1}


def test_percent_only_cell_is_not_the_count():
    """Objective: Percent only cell is not the count.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values(rows) == {"alpha": 4}.
"""
    with validation_step('rows_to_label_values(rows) == {"alpha": 4}.'):
        rows = [{"name": "alpha", "share": "50%", "count": "4"}]
        assert rows_to_label_values(rows) == {"alpha": 4}


def test_row_without_an_integer_is_omitted():
    """Objective: Row without an integer is omitted.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: Row without an integer is omitted.
"""
    with validation_step('Row without an integer is omitted.'):
        assert rows_to_label_values([{"name": "only"}]) == {}
        assert rows_to_label_values([{"name": "alpha", "share": "50%"}]) == {}


def test_subunit_code_stays_when_the_count_is_a_separate_cell():
    """Objective: A SubUnit code stays on the label when the count is a separate cell.

    Preconditions / Active Filters: None. The row is a Show-as-a-table mapping.

    Test Steps:
    1. Convert a hierarchy label that ends with the SubUnit code, plus a count cell.

    Expected Result: The label keeps גלמ"ר דן 7721 and the count stays 5.
    """
    with validation_step("The SubUnit code stays on the label."):
        rows = [{"name": 'מחוז דן, גלמ"ר דן 7721', "count": "5"}]
        assert rows_to_label_values(rows) == {'מחוז דן, גלמ"ר דן 7721': 5}


def test_empty_rows_return_an_empty_mapping():
    """Objective: Empty rows return an empty mapping.

Preconditions / Active Filters: None

Test Steps:
1. Convert table rows through rows_to_label_values.

Expected Result: rows_to_label_values([]) == {}.
"""
    with validation_step('rows_to_label_values([]) == {}.'):
        assert rows_to_label_values([]) == {}
