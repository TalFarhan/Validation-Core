"""Authorities Screen 5 checks against data/reshuyot/db_sanity.yaml."""

import pytest

from tests.sanity.authorities_status_dashboard.conftest import (
    authorities_status_dashboard,
)
from tests.sanity.authorities_status_dashboard.yaml_screen import (
    assert_screen_matches_golden,
)


@pytest.mark.sanity
def test_authorities_screen5_matches_golden(authorities_status_dashboard):
    """Objective: Screen 5 matches dashboard.screen_5_tasks_and_targets.

    Preconditions / Active Filters: Authorities status dashboard fixture. Golden
    block dashboard.screen_5_tasks_and_targets from data/reshuyot/db_sanity.yaml,
    including view_mode and the task multi-select. Other filters are null.

    Test Steps:
    1. Open Screen 5 from the golden title.
    2. Apply each non-null filter. A list selects one label per item.
    3. Read the detail table and the show-as-a-table summary.

    Expected Result: view_mode is not compared. table_data rows match on רשות.
    show_as_table_summary includes סך_הכל. Show as a table uses the local helper,
    not VisualTable.read_rows.
    """
    assert_screen_matches_golden(
        authorities_status_dashboard,
        "screen_5_tasks_and_targets",
    )
