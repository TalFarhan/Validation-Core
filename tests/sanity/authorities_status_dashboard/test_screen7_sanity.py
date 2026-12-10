"""Authorities Screen 7 checks against data/reshuyot/db_sanity.yaml."""

import pytest

from tests.sanity.authorities_status_dashboard.conftest import (
    authorities_status_dashboard,
)
from tests.sanity.authorities_status_dashboard.yaml_screen import (
    assert_screen_matches_golden,
)


@pytest.mark.sanity
def test_authorities_screen7_matches_golden(authorities_status_dashboard):
    """Objective: Screen 7 matches dashboard.screen_7_educational_institutions.

    Preconditions / Active Filters: Authorities status dashboard fixture. Golden
    block dashboard.screen_7_educational_institutions from data/reshuyot/db_sanity.yaml,
    including the date and the one non-null policy filter.

    Test Steps:
    1. Open Screen 7 from the golden title.
    2. Apply the date, then each non-null filter.
    3. Read the summary, institutions donut, compliance table, daily trend, and
       each bottom tab.

    Expected Result: Each bottom tab is selected. A tab-level time_range_filter
    is applied before that tab's table_data and total. secondary_tab and
    secondary_time_range confirm a control and do not invent rows. A row with
    both סיבות_לפערי_פתיחה and רשות matches on both.
    """
    assert_screen_matches_golden(
        authorities_status_dashboard,
        "screen_7_educational_institutions",
    )
