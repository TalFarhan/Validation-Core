"""Shared constants, text helpers, and scripts for the Hosen Status report."""

from __future__ import annotations

import re
from core.text import TRIM_TEXT, TextRules, normalize_text


PAGE_QUOTED_TEXT = TextRules(
    quotes=("hebrew_double", "hebrew_single", "curly_double"),
    collapse_whitespace=False,
)
PERCENT = re.compile(r"\d+(?:[.,]\d+)?\s*%")
HEBREW = re.compile(r"[\u0590-\u05FF]")


CATEGORY_TITLES = (
    "מנהיגות",
    "דאגה לרווחה",
    "התנהגות אפקטיבית",
    "שייכות וסולידריות",
    "רציפות תפקודית",
    "נרטיב",
    "מיצוי משאבי קהילה",
    "מידע ותקשורת",
)


FILTER_ROLES = (
    ("district", ("בחר מחוז", "בחירת מחוז", "מחוז")),
    ("subdistrict", ("בחר נפה", "בחירת נפה", "נפה", "נפות")),
    ("date", ("SlicerDate", "תאריך")),
)
PAGE_NAV = ("ניווט בין עמודים", "Page navigation")
SCREEN2_HEADERS = (
    ("authority", "רשות"),
    ("leadership", "מנהיגות"),
    ("welfare", "דאגה לרווחה"),
    ("effective_behavior", "התנהגות אפקטיבית"),
    ("belonging", "שייכות וסולידריות"),
    ("functional_continuity", "רציפות תפקודית"),
    ("narrative", "נרטיב"),
    ("community_resources", "מיצוי משאבי קהילה"),
    ("information", "מידע ותקשורת"),
    ("resilience_score", "ציון חוסן"),
)
SUMMARY_LABELS = ("ממוצע", "ממוצע ארצי", 'סה"כ', "סה״כ", "Total")
DATE_CELL = re.compile(r"\d{2}/\d{2}/\d{4}")


SCREEN4_HEADERS = (
    ("authority", "רשות"),
    ("care_for_welfare", "דאגה לרווחה"),
    ("effective_behavior", "התנהגות אפקטיבית"),
    ("belonging_and_solidarity", "שייכות וסולידאריות"),
    ("belonging_and_solidarity", "שייכות וסולידריות"),
    ("functional_continuity", "רציפות תפקודית"),
    ("narrative", "נרטיב"),
    ("community_resources", "מיצוי משאבי קהילה"),
    ("information_and_communication", "מידע ותקשורת"),
    ("leadership", "מנהיגות"),
    ("final_score", "ציון חוסן סופי"),
    ("final_score", "ציון סופי"),
    ("final_score", "ציון חוסן"),
)
NAV_ROLES = ("button", "tab", "link", "option")
_UP = re.compile(r"\bup\b|עלייה|עולה|increase|▲|⬆", re.I)
_DOWN = re.compile(r"\bdown\b|ירידה|יורד|decrease|▼|⬇", re.I)
_FLAT = re.compile(r"\bflat\b|ללא שינוי|יציב|unchanged|►|↔", re.I)


def quote_variants(label: str) -> tuple[str, ...]:
    """Spellings of one label with either quote character."""
    folded = normalize_text(label, rules=PAGE_QUOTED_TEXT)
    gershayim = folded.replace('"', "״")
    seen: list[str] = []
    for item in (label, folded, gershayim):
        if item and item not in seen:
            seen.append(item)
    return tuple(seen)


def percent_token(raw: str) -> str:
    """Compact percent display text. An empty or non-percent cell is ''."""
    match = PERCENT.search(normalize_text(raw, rules=TRIM_TEXT))
    if match is None:
        return ""
    return match.group(0).replace(" ", "")


def is_summary_label(label: str) -> bool:
    """True when the cell is the summary/average row, not an authority name."""
    folded = normalize_text(label, rules=PAGE_QUOTED_TEXT)
    if not folded:
        return False
    return any(folded == normalize_text(token, rules=PAGE_QUOTED_TEXT) for token in SUMMARY_LABELS)


ROW_TEXT_JS = """
(el) => {
  const nodes = el.querySelectorAll(
    '[role="rowheader"], [role="gridcell"], [role="cell"]'
  );
  return Array.from(nodes).map((node) => (node.innerText || node.textContent || ''));
}
"""


def _channels(css: str) -> tuple[int, int, int] | None:
    """Parse an rgb or rgba color. None when the string is not a color."""
    match = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", css or "")
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def _blank_color(css: str) -> bool:
    """White, black, and transparent paints are not a status."""
    channels = _channels(css)
    if channels is None:
        return True
    if "0, 0, 0, 0" in (css or "").replace(" ", ""):
        return True
    red, green, blue = channels
    if red > 245 and green > 245 and blue > 245:
        return True
    if red < 20 and green < 20 and blue < 20:
        return True
    return False


def _paint_word(css: str, *, green: str, yellow: str) -> str:
    """Map a computed color onto the caller's green and yellow words."""
    if _blank_color(css):
        return ""
    channels = _channels(css)
    if channels is None:
        return ""
    red, green_ch, blue = channels
    if red > 170 and green_ch > 140 and blue < 130 and green_ch > blue + 30:
        return yellow
    if green_ch > 80 and green_ch > red + 15 and green_ch > blue + 15:
        return green
    return ""
