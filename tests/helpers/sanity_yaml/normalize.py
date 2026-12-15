"""Text, integer, float, and percent normalization for sanity compares."""

from __future__ import annotations

import re

_BIDI_MARKS = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
_WHITESPACE = re.compile(r"\s+")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def plain(raw) -> str:
    """Trim, drop bidi marks, fold Hebrew quotes, and collapse whitespace.

    The logical character order is preserved.
    """
    text = "" if raw is None else str(raw)
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    text = (
        text.replace("\u05f4", '"')
        .replace("״", '"')
        .replace("\u05f3", "'")
        .replace("׳", "'")
    )
    return _WHITESPACE.sub(" ", text).strip()


def numeric_text(raw) -> str:
    """Drop grouping characters and a trailing percent sign."""
    return (
        plain(raw)
        .replace(",", "")
        .replace(" ", "")
        .replace("%", "")
        .replace("\u00a0", "")
        .replace("\u202f", "")
    )


def parse_number(raw) -> int | float | None:
    """Parse one number from display text. Integers stay integers."""
    match = _NUMBER.search(numeric_text(raw))
    if match is None:
        return None
    token = match.group(0)
    if "." in token:
        return float(token)
    return int(token)


def numbers_equal(expected, actual) -> bool:
    """Exact integers. Fractional values allow an absolute tolerance of 0.01."""
    left = expected if isinstance(expected, (int, float)) and not isinstance(expected, bool) else parse_number(expected)
    right = actual if isinstance(actual, (int, float)) and not isinstance(actual, bool) else parse_number(actual)
    if left is None or right is None:
        return False
    if isinstance(left, float) or isinstance(right, float):
        return abs(float(left) - float(right)) <= 0.01
    return int(left) == int(right)
