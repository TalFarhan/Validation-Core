"""Text, integer, float, and percent normalization for sanity compares."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime

BIDI_MARKS = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
RLM = "\u200f"
BIDI_EMBEDDING_MARKS = BIDI_MARKS + ("\u202d", "\u202e")
BIDI_ISOLATE_MARKS = ("\u2066", "\u2067", "\u2068", "\u2069")
EXTENDED_BIDI_MARKS = BIDI_EMBEDDING_MARKS + BIDI_ISOLATE_MARKS
ZERO_WIDTH_CHARS = ("\u200b", "\u200c", "\u200d", "\ufeff")
FORMAT_CHARS = ("\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u00ad")
_BIDI_PLACEHOLDER = re.compile(r"\{\{bidi:(\w+)\}\}")
_WHITESPACE = re.compile(r"\s+")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_QUOTES = {
    "hebrew_double": (("\u05f4", '"'),),
    "hebrew_single": (("\u05f3", "'"),),
    "curly_double": (("\u201c", '"'), ("\u201d", '"')),
    "low_double": (("\u201e", '"'),),
    "any_as_double": tuple((mark, '"') for mark in ("''", "\u05f4", "\u201d", "\u201e", "'", "\u05f3")),
    "double_as_single": (('"', "'"),),
    "drop_ascii": (('"', ""), ("'", "")),
}


@dataclass(frozen=True)
class TextRules:
    """Immutable text normalization options. Defaults match ``plain``."""

    bidi: tuple[str, ...] = BIDI_MARKS
    quotes: tuple[str, ...] = ("hebrew_double", "hebrew_single")
    collapse_whitespace: bool = True
    trim: bool = True
    input: str = "stringify"
    dedupe_min_length: int = 0
    remove_after_trim: tuple[str, ...] = ()


DEFAULT_TEXT = TextRules()
TRIM_TEXT = TextRules(quotes=(), collapse_whitespace=False)
TRIM_QUOTED_TEXT = TextRules(collapse_whitespace=False)
TRIM_DOUBLE_QUOTED_TEXT = TextRules(quotes=("hebrew_double",), collapse_whitespace=False)
COLLAPSE_TEXT = TextRules(quotes=())
WHITESPACE_TEXT = TextRules(bidi=(), quotes=(), input="strings_only")


def strip_bidi(text: str, *, marks=BIDI_MARKS) -> str:
    """Remove only the selected directional characters."""
    if not marks and not isinstance(text, str):
        return text.replace("", "")
    for mark in marks:
        text = text.replace(mark, "")
    return text


def dedupe_doubled(text: str, *, min_length: int = 4) -> str:
    """Collapse a label that was painted twice in one text node."""
    if len(text) >= min_length and len(text) % 2 == 0:
        half = len(text) // 2
        if text[:half] == text[half:]:
            return text[:half]
    return text


def normalize_text(raw, *, rules: TextRules = DEFAULT_TEXT) -> str:
    """Normalize text according to the supplied rules.

    ``input`` selects the conversion: ``stringify`` maps None to empty text,
    ``falsy`` maps every falsy value to empty text, ``strict`` requires a
    string, and ``strings_only`` returns non-string values unchanged.
    """
    if rules.input == "stringify":
        text = "" if raw is None else str(raw)
    elif rules.input == "falsy":
        text = raw or ""
    elif rules.input == "strings_only":
        if not isinstance(raw, str):
            return raw
        text = raw
    elif rules.input == "strict":
        if not isinstance(raw, str):
            raise AttributeError(f"'{type(raw).__name__}' object has no attribute 'replace'")
        text = raw
    else:
        raise ValueError(f"unknown text input mode: {rules.input}")
    if rules.bidi or rules.quotes or not rules.collapse_whitespace:
        text = strip_bidi(text, marks=rules.bidi)
    for quote in rules.quotes:
        for source, target in _QUOTES[quote]:
            text = text.replace(source, target)
    if rules.collapse_whitespace:
        text = _WHITESPACE.sub(" ", text)
    if rules.trim:
        text = text.strip()
    for char in rules.remove_after_trim:
        text = text.replace(char, "")
    if rules.dedupe_min_length:
        text = dedupe_doubled(text, min_length=rules.dedupe_min_length)
    return text


def text_normalizer(rules: TextRules) -> Callable:
    """Return a one-argument normalizer bound to ``rules``."""
    return lambda raw: normalize_text(raw, rules=rules)


def bidi_pattern(*, marks=BIDI_MARKS, extra=()) -> str:
    """Escaped contents of a JavaScript character class for the selected characters."""
    codes = list(dict.fromkeys(ord(mark) for mark in (*marks, *extra)))
    parts = []
    index = 0
    while index < len(codes):
        end = index
        while end + 1 < len(codes) and codes[end + 1] == codes[end] + 1:
            end += 1
        if end - index >= 2:
            parts.append(f"\\u{codes[index]:04x}-\\u{codes[end]:04x}")
        else:
            parts.extend(f"\\u{code:04x}" for code in codes[index:end + 1])
        index = end + 1
    return "".join(parts)


BIDI_PATTERNS = {
    "standard": bidi_pattern(),
    "embedding": bidi_pattern(marks=BIDI_EMBEDDING_MARKS),
    "extended": bidi_pattern(marks=EXTENDED_BIDI_MARKS),
    "format": bidi_pattern(marks=FORMAT_CHARS),
    "extended_format": bidi_pattern(marks=EXTENDED_BIDI_MARKS, extra=FORMAT_CHARS),
    "extended_zero_width": bidi_pattern(marks=EXTENDED_BIDI_MARKS, extra=ZERO_WIDTH_CHARS),
}


def render_bidi_patterns(script: str, patterns: Mapping[str, str] = BIDI_PATTERNS) -> str:
    """Replace ``{{bidi:name}}`` placeholders with generated character classes."""

    def _pattern(match):
        name = match.group(1)
        if name not in patterns:
            raise ValueError(f"unknown bidi placeholder: {name}")
        return patterns[name]

    return _BIDI_PLACEHOLDER.sub(_pattern, script)


def plain(raw) -> str:
    """Trim, drop bidi marks, fold Hebrew quotes, and collapse whitespace.

    The logical character order is preserved.
    """
    return normalize_text(raw)


def numeric_text(raw, *, rules: TextRules = DEFAULT_TEXT) -> str:
    """Drop grouping characters and a trailing percent sign."""
    return (
        normalize_text(raw, rules=rules)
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


def to_page_date(iso_date: str) -> str:
    """Turn a YYYY-MM-DD date into the DD/MM/YYYY display format."""
    parsed = datetime.strptime(iso_date, "%Y-%m-%d")
    return parsed.strftime("%d/%m/%Y")


def normalize_date_key(label: str) -> str:
    """Return YYYY-MM-DD when the label is a calendar date."""
    text = label.strip()
    for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, pattern).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return text
