"""Fail a sanity check when a golden section is missing from the UI."""

from __future__ import annotations

from collections.abc import Callable, Iterable


def missing_expected_sections(
    expected: dict,
    recognized: Iterable[str],
    visible: Callable[[str], bool],
) -> list[str]:
    """Return golden sections the page reports as absent.

    Keys the golden record does not contain are ignored. A visibility read
    that raises stays a failure.
    """
    missing: list[str] = []
    for key in recognized:
        if key not in expected:
            continue
        if not visible(key):
            missing.append(key)
    return missing


def require_expected_sections(path: str, missing: list[str]) -> None:
    """Fail when any expected section is missing. The message lists every one."""
    if missing:
        raise AssertionError(
            f"{path}: missing expected sections: {', '.join(missing)}"
        )
