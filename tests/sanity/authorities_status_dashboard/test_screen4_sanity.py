"""Authorities Screen 4 checks against data/reshuyot/db_sanity.yaml."""

import pytest

from tests.sanity.authorities_status_dashboard.conftest import (
    authorities_status_dashboard,
)
from tests.sanity.authorities_status_dashboard.yaml_screen import (
    assert_screen_matches_golden,
)


@pytest.mark.sanity
def test_authorities_screen4_matches_golden(authorities_status_dashboard):
    """Objective: Screen 4 matches dashboard.screen_4_protection_and_activation.

    Preconditions / Active Filters: Authorities status dashboard fixture. Golden
    block dashboard.screen_4_protection_and_activation from data/reshuyot/db_sanity.yaml.
    Every filter value in that block is null, and the block has no date.

    Test Steps:
    1. Open Screen 4 from the golden title.
    2. Apply filters from the block, skipping null values.
    3. Read metrics and compare each data section to the golden block.

    Expected Result: summary, kpis, and optimal_protection match the golden
    block. title and screen_number are not data fields. Null filters are not
    applied.
    """
    assert_screen_matches_golden(
        authorities_status_dashboard,
        "screen_4_protection_and_activation",
    )
