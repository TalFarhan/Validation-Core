"""Text, integer, float, and percent normalization for sanity compares."""

from __future__ import annotations

import re
from dataclasses import dataclass

BIDI_MARKS = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
RLM = "\u200f"
_WHITESPACE = re.compile(r"\s+")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_QUOTES = {
    "hebrew_double": (("\u05f4", '"'),),
    "hebrew_single": (("\u05f3", "'"),),
    "curly_double": (("\u201c", '"'), ("\u201d", '"')),
}


@dataclass(frozen=True)
class TextRules:
    """Immutable text normalization options. Defaults match ``plain``."""

    bidi: tuple[str, ...] = BIDI_MARKS
    quotes: tuple[str, ...] = ("hebrew_double", "hebrew_single")
    collapse_whitespace: bool = True
    trim: bool = True
    input: str = "stringify"


DEFAULT_TEXT = TextRules()
TRIM_TEXT = TextRules(quotes=(), collapse_whitespace=False)
TRIM_QUOTED_TEXT = TextRules(collapse_whitespace=False)


def strip_bidi(text: str, *, marks=BIDI_MARKS) -> str:
    """Remove only the selected directional characters."""
    if not marks and not isinstance(text, str):
        return text.replace("", "")
    for mark in marks:
        text = text.replace(mark, "")
    return text


def normalize_text(raw, *, rules: TextRules = DEFAULT_TEXT) -> str:
    """Normalize text according to the supplied rules."""
    if rules.input == "stringify":
        text = "" if raw is None else str(raw)
    elif rules.input == "strict":
        if not isinstance(raw, str):
            raise AttributeError(f"'{type(raw).__name__}' object has no attribute 'replace'")
        text = raw
    else:
        raise ValueError(f"unknown text input mode: {rules.input}")
    text = strip_bidi(text, marks=rules.bidi)
    for quote in rules.quotes:
        for source, target in _QUOTES[quote]:
            text = text.replace(source, target)
    if rules.collapse_whitespace:
        text = _WHITESPACE.sub(" ", text)
    if rules.trim:
        text = text.strip()
    return text


def plain(raw) -> str:
    """Trim, drop bidi marks, fold Hebrew quotes, and collapse whitespace.

    The logical character order is preserved.
    """
    return normalize_text(raw)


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
