"""Shared constants, text helpers, and script loading for the Authorities Status report."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from core.text import TRIM_QUOTED_TEXT, TRIM_TEXT, normalize_text, render_bidi_patterns


@lru_cache(maxsize=None)
def load_script(relative_path: str) -> str:
    """Read a UTF-8 JavaScript asset relative to pages/authorities_status/js/."""
    script = (Path(__file__).resolve().parent / "js" / relative_path).read_text(encoding="utf-8")
    return render_bidi_patterns(script)


HEBREW = re.compile(r"[\u0590-\u05FF]")


FILTER_ROLES = (
    ("date", "בחירת תאריך"),
    ("district", "בחירת מחוז"),
    ("sub_district", "בחירת נפה"),
)


SKIP_CELL = {
    "פתוחים",
    "סגורים",
    "בחירת שורה",
    "בחר שורה",
    "רשות",
    "ציון",
    "גלול למעלה",
    "גלול למטה",
    "גלול שמאלה",
    "גלול ימינה",
}


DATE_CELL = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}")


_SHOW_TABLE_LABELS = ("הצג כטבלה", "הצג טבלה", "Show as a table")


_BACK_TO_REPORT_LABELS = ("חזרה לדוח", "Back to report")


ACTIVE_PAGE_CAPTION_JS = load_script("common/active_page_caption.js")


_LEFT_EXPORT_PAGE_JS = load_script("common/left_export_page.js")


def plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    return normalize_text(raw, rules=TRIM_TEXT)


def filter_chrome(text: str) -> bool:
    """True for a slicer prompt or the table row selector.

    ``בחר`` (bet, het, resh) and ``בחיר`` (bet, het, yod, resh) are different
    spellings. The row selector ``בחירת שורה`` matches only the second.
    """
    cleaned = plain(text)
    return (
        cleaned.startswith("בחר")
        or cleaned.startswith("בחיר")
        or cleaned.startswith("גלול")
    )


def fold_header(label: str) -> str:
    """Column key: quotes removed, then internal whitespace folded to ``_``."""
    text = fold_quotes(label).replace('"', "").replace("'", "")
    return re.sub(r"\s+", "_", text)


def join_cell(raw) -> str:
    """Every visible line of a cell, joined by a single space.

    Power BI appends the conditional-format control name on a colored cell.
    That name is not the cell value.
    """
    parts = []
    for line in str("" if raw is None else raw).splitlines():
        text = " ".join(plain(line).replace("עיצוב מותנה נוסף", " ").split())
        if text:
            parts.append(text)
    return " ".join(parts)


def measure_text(value: str) -> bool:
    """True when the cell is only a number, ignoring grouping spaces."""
    text = (
        plain(value)
        .replace(",", "")
        .replace(" ", "")
        .replace("\u00a0", "")
        .replace("\u202f", "")
    )
    return re.fullmatch(r"-?\d+(?:\.\d+)?", text) is not None


def _promote_total_label(row: dict) -> dict:
    """A short totals label beside one number is also a key for that number.

    Column headers stay as they were read. The label text is folded the same
    way as a header, so a visible totals caption becomes a summary key.
    """
    numbers = [value for value in row.values() if measure_text(value)]
    if len(numbers) != 1:
        return row
    promoted = dict(row)
    for value in row.values():
        text = plain(value)
        if not text or measure_text(text) or len(text) > 24:
            continue
        label = fold_header(text)
        if label and not measure_text(promoted.get(label, "")):
            promoted[label] = numbers[0]
    return promoted


def summary_mapping(rows: list) -> dict:
    """One Show-as-a-table row. A totals row has no ``רשות`` value."""
    folded: list[dict] = []
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        item: dict[str, str] = {}
        for key, value in raw.items():
            if str(key).startswith("_"):
                label = "_label" if str(key).startswith("_label") else fold_header(str(key))
            else:
                label = fold_header(str(key))
            if not label:
                continue
            item[label] = plain(value) if label == "selected" else join_cell(value)
        if any(str(cell).strip() for cell in item.values()):
            folded.append(item)
    if not folded:
        return {}
    if len(folded) == 1:
        return _promote_total_label(folded[0])
    bare = [row for row in folded if not plain(row.get("רשות", ""))]
    pool = bare or folded

    def _totals_caption(row: dict) -> bool:
        saw_label = False
        for value in row.values():
            text = plain(value)
            if not text or measure_text(text):
                continue
            if len(text) > 24:
                return False
            saw_label = True
        return saw_label

    captions = [row for row in pool if _totals_caption(row)]
    chosen = captions[-1] if captions else pool[-1]
    return _promote_total_label(chosen)


class VisualNotFoundError(AssertionError):
    """No visible visual was found for the requested title."""


def fold_quotes(text: str) -> str:
    """Treat ASCII quotes and Hebrew gershayim as the same character."""
    return normalize_text(text, rules=TRIM_QUOTED_TEXT)


def quote_spellings(text: str) -> list[str]:
    """Locator variants for one Hebrew string that may mix quote marks."""
    if not text:
        return []
    variants = {
        text,
        text.replace('"', "\u05f4").replace("'", "\u05f3"),
        text.replace("\u05f4", '"').replace("\u05f3", "'"),
        text.replace("״", '"').replace("׳", "'"),
        text.replace('"', "״").replace("'", "׳"),
    }
    return [item for item in variants if item]


def canon_date(raw: str) -> str:
    """``DD/MM/YYYY`` from a cell or header. Empty when the text has no date."""
    match = DATE_CELL.search(plain(raw))
    if match is None:
        return ""
    day, month, year = match.group(0).split("/")
    if len(year) == 2:
        year = "20" + year
    return f"{int(day):02d}/{int(month):02d}/{year}"


WAIT_FOR_DATE_ROWS_JS = load_script("common/wait_for_date_rows.js")
SCROLL_DATE_LIST_JS = load_script("common/scroll_date_list.js")
BUMP_SCROLL_TOP_JS = load_script("common/bump_scroll_top.js")
SANDBOX_OPTION_COUNT_JS = load_script("common/sandbox_option_count.js")
SANDBOX_PICK_NOW_JS = load_script("common/sandbox_pick_now.js")
SANDBOX_SELECTED_TOKENS_JS = load_script("common/sandbox_selected_tokens.js")
TOKENS_NEAR_LABEL_JS = load_script("common/tokens_near_label.js")
SANDBOX_TOKENS_JS = load_script("common/sandbox_tokens.js")
BACK_CONTROL_SCRIPT_JS = load_script("common/back_control_script.js")
OPEN_SHOW_AS_TABLE_JS = load_script("common/open_show_as_table.js")
OPEN_SHOW_AS_TABLE_2_JS = load_script("common/open_show_as_table_2.js")
SELECT_TITLED_CHECKBOX_JS = load_script("common/select_titled_checkbox.js")
HEADER_DATES_JS = load_script("common/header_dates.js")
CLEAR_BLOCK_FILTER_JS = load_script("common/clear_block_filter.js")
CHECKED_SLICER_LABELS_JS = load_script("common/checked_slicer_labels.js")
SANDBOX_CHIP_JS = load_script("common/sandbox_chip.js")
VALUE_FOR_FILTER_LABEL_JS = load_script("common/value_for_filter_label.js")
VALUE_FOR_FILTER_LABEL_2_JS = load_script("common/value_for_filter_label_2.js")
VALUE_FOR_FILTER_LABEL_3_JS = load_script("common/value_for_filter_label_3.js")
DONUT_MEASURE_BLOB_JS = load_script("common/donut_measure_blob.js")
DONUT_MEASURE_BLOB_2_JS = load_script("common/donut_measure_blob_2.js")
CAPTION_COLUMN_MEASURE_JS = load_script("common/caption_column_measure.js")
READ_PIVOT_ROWS_JS = load_script("common/read_pivot_rows.js")
PIVOT_MATRIX_JS = load_script("common/pivot_matrix.js")
ABSORB_EXPORT_BUCKET_JS = load_script("common/absorb_export_bucket.js")
