"""Credit Consumption export page navigation."""

import pytest

from reports.test_run_report import validation_step
from tests.sanity.credit_consumption.conftest import (
    credit_consumption_dashboard,
)


@pytest.mark.sanity
def test_export_page_opens(credit_consumption_dashboard):
    """Objective: Screen 2 opens through the bilingual page-rail without a load timeout.

    Preconditions / Active Filters: Credit consumption dashboard fixture.

    Test Steps:
    1. Open the export page and confirm Screen 2 is active.

    Expected Result: export_page_is_open returns true after open_export_page.
    """
    with validation_step("Open the export page and confirm Screen 2 is active"):
        credit_consumption_dashboard.open_export_page()
        assert credit_consumption_dashboard.export_page_is_open()
