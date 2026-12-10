"""Authorities Screen 6 checks against data/reshuyot/db_sanity.yaml."""

import pytest

from tests.sanity.authorities_status_dashboard.conftest import (
    authorities_status_dashboard,
)
from tests.sanity.authorities_status_dashboard.yaml_screen import (
    assert_screen_matches_golden,
)


@pytest.mark.sanity
def test_authorities_screen6_matches_golden(authorities_status_dashboard):
    """Objective: Screen 6 matches dashboard.screen_6_yaklar_attendance.

    Preconditions / Active Filters: Authorities status dashboard fixture. Golden
    block dashboard.screen_6_yaklar_attendance from data/reshuyot/db_sanity.yaml,
    including the date and the one non-null district filter.

    Test Steps:
    1. Open Screen 6 from the golden title.
    2. Apply the date, then each non-null filter.
    3. Read each role card and compare it to the golden block.

    Expected Result: Each roles item matches on role. התייצב is a boolean from
    the check or cross indicator. Rows that share רשות still match when
    תפקיד_נוסף differs. Null filters are skipped.
    """
    assert_screen_matches_golden(
        authorities_status_dashboard,
        "screen_6_yaklar_attendance",
    )
