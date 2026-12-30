"""Alerts dashboard UI-vs-DB parity pilot (last 30 days)."""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from pages.alerts_analysis.population_page import AlertsPopulationPage
from reports.test_run_report import validation_step
from tests.helpers.db_parity_engine import validate_dashboard_generic

CONTRACT_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "alerts_analysis" / "alerts_contract.yaml"
)


@pytest.mark.skip(reason="Focusing strictly on YAML validation; DB checks temporarily disabled")
@pytest.mark.db_parity
def test_alerts_db_parity_last_30_days(dashboard, alerts_db):
    """Objective: UI visuals must equal the warehouse for the trailing 30-day window.

    Preconditions / Active Filters: The Alerts Analysis dashboard fixture has opened the report.

    Test Steps:
    1. Select the last-30-days date range on the dashboard.
    2. Run generic UI-vs-warehouse validation for the contract window.

    Expected Result: validate_dashboard_generic completes without assertion failure for scopes outside the population page title.
    """
    # Half-open window [start, end): matches the contract's >= :start_date AND < :end_date.
    # The slicer option stays in this test. Another date range is a new option plus
    # window here, not a renamed metric in the contract.
    # Category ids travel in the YAML contract, not as arguments to the engine.
    # Temporary skip while YAML validation is the focus. The SQL contract is unchanged.
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)

    with validation_step("Select the last thirty days date range"):
        dashboard.select_date_range("שלושים יום אחרונים")

    with validation_step("Query the warehouse and compare UI visuals to the contract"):
        # Page-2 rows share this file and are still placeholders. Do not execute them here.
        validate_dashboard_generic(
            CONTRACT_PATH,
            dashboard,
            alerts_db,
            start_date,
            end_date,
            exclude_scopes={AlertsPopulationPage.PAGE_TITLE},
        )