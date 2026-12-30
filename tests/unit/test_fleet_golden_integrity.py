"""Offline integrity checks for the fleet golden record."""

from __future__ import annotations

import pytest

from reports.test_run_report import validation_step
from tests.sanity.fleet.contract import (
    assert_breakdowns,
    assert_category_rates,
    assert_ledger,
    assert_summary,
    load_sanity_record,
)


@pytest.mark.sanity
def test_summary_balances():
    """Objective: The four summary counters are whole numbers and in-use is within received.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert summary balance rules on the golden record.

    Expected Result: assert_summary passes for the loaded golden record.
    """
    with validation_step("Assert summary balance rules on the golden record"):
        assert_summary(load_sanity_record())


@pytest.mark.sanity
def test_breakdowns_integrity():
    """Objective: Unit, pull-source, and credit-reason totals match their summary counters.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert breakdown totals match summary counters in the golden record.

    Expected Result: assert_breakdowns passes for the loaded golden record.
    """
    with validation_step(
        "Assert breakdown totals match summary counters in the golden record"
    ):
        assert_breakdowns(load_sanity_record())


@pytest.mark.sanity
def test_vehicle_category_rates():
    """Objective: Each category rate equals actual divided by its standard.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert vehicle category rates against the golden record.

    Expected Result: assert_category_rates passes for the loaded golden record.
    """
    with validation_step("Assert vehicle category rates against the golden record"):
        assert_category_rates(load_sanity_record())


@pytest.mark.sanity
def test_credited_vehicles_ledger():
    """Objective: Ledger rows cover every credited vehicle and carry the required fields.

    Preconditions / Active Filters: Fleet golden record from the sanity contract.

    Test Steps:
    1. Assert credited-vehicle ledger coverage and required fields in the golden record.

    Expected Result: assert_ledger passes for the loaded golden record.
    """
    with validation_step(
        "Assert credited-vehicle ledger coverage in the golden record"
    ):
        assert_ledger(load_sanity_record())
