"""Offline tests for the public inquiries chart host decision. No browser."""

from pages.public_inquiries.page import chart_host_matches
from reports.test_run_report import validation_step

_ALIASES = ("פילוח פלטפורמות", "פלטפורמות")
_OTHERS = ("האם המידע שהתקבל סייע", "ערוצי פנייה מובילים")


def test_unreadable_host_is_skipped():
    """Objective: A host whose text could not be read is not the chart.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Ask chart_host_matches with text_known false.

    Expected Result: The host is rejected.
    """
    with validation_step("An unreadable host is rejected."):
        assert (
            chart_host_matches(
                "פילוח פלטפורמות",
                _ALIASES,
                "פילוח פלטפורמות",
                _OTHERS,
                text_known=False,
                geometric=False,
            )
            is False
        )


def test_parent_with_message_chart_is_rejected():
    """Objective: A parent that also holds the message chart is not the platform visual.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Ask chart_host_matches for a body that contains both titles.

    Expected Result: The host is rejected.
    """
    with validation_step("A parent that contains the message chart is rejected."):
        assert (
            chart_host_matches(
                "פילוח פלטפורמות",
                _ALIASES,
                "פילוח פלטפורמות\nהאם המידע שהתקבל סייע",
                _OTHERS,
                text_known=True,
                geometric=False,
            )
            is False
        )


def test_message_title_is_rejected():
    """Objective: The message-reception title is not the platform visual.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Ask chart_host_matches with the message question as the displayed title.
    2. Repeat when the body also contains the short platform alias.

    Expected Result: Both hosts are rejected.
    """
    with validation_step("The message chart title is rejected."):
        assert (
            chart_host_matches(
                "האם המידע שהתקבל סייע",
                _ALIASES,
                "האם המידע שהתקבל סייע",
                _OTHERS,
                text_known=True,
                geometric=False,
            )
            is False
        )
        assert (
            chart_host_matches(
                "האם המידע שהתקבל סייע",
                _ALIASES,
                "פלטפורמות",
                _OTHERS,
                text_known=True,
                geometric=False,
            )
            is False
        )


def test_platform_title_is_accepted():
    """Objective: A host titled פילוח פלטפורמות is the platform visual.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Ask chart_host_matches for that displayed title and the same body.

    Expected Result: The host is accepted.
    """
    with validation_step("The platform title is accepted."):
        assert (
            chart_host_matches(
                "פילוח פלטפורמות",
                _ALIASES,
                "פילוח פלטפורמות",
                _OTHERS,
                text_known=True,
                geometric=True,
            )
            is True
        )


def test_geometric_host_without_a_title_is_accepted():
    """Objective: The chart under a detached title is accepted when it has no other chart.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Ask chart_host_matches with an empty displayed title and geometric true.

    Expected Result: The host is accepted.
    """
    with validation_step("The chart under the title is accepted."):
        assert (
            chart_host_matches(
                "",
                _ALIASES,
                "מוקד טלפוני",
                _OTHERS,
                text_known=True,
                geometric=True,
            )
            is True
        )


def test_body_with_platform_title_is_accepted():
    """Objective: An untitled host whose body contains the platform title is accepted.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Ask chart_host_matches with an empty displayed title and the platform title in the body.

    Expected Result: The host is accepted.
    """
    with validation_step("A body that contains the platform title is accepted."):
        assert (
            chart_host_matches(
                "",
                _ALIASES,
                "פילוח פלטפורמות 129",
                _OTHERS,
                text_known=True,
                geometric=False,
            )
            is True
        )


def test_whitespace_in_the_title_still_matches():
    """Objective: Extra spaces in the displayed title still match the platform alias.

    Preconditions / Active Filters: None.

    Test Steps:
    1. Ask chart_host_matches with a doubled space in the displayed title.

    Expected Result: The host is accepted.
    """
    with validation_step("Collapsed whitespace still matches the platform title."):
        assert (
            chart_host_matches(
                "פילוח  פלטפורמות",
                _ALIASES,
                "פילוח פלטפורמות",
                _OTHERS,
                text_known=True,
                geometric=False,
            )
            is True
        )
