"""Authorities Status report — Screen 1 through Screen 7 readers."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence

from playwright.sync_api import Locator, Page, expect

from config.settings import settings
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.components.virtual_grid import _scroll, _wait_for_paint, collect_virtualized_rows
from core.components.visual_table import VisualTable
from core.portal.page import ReportShell

_BIDI = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
_HEBREW = re.compile(r"[\u0590-\u05FF]")
_FILTER_ROLES = (
    ("date", "בחירת תאריך"),
    ("district", "בחירת מחוז"),
    ("sub_district", "בחירת נפה"),
)
_STATUS_HEADINGS = (
    ("coping_well", "מתמודדות", True),
    ("may_struggle", "עלולות להתקשות", False),
    ("struggling", "מתקשות", True),
)
_FACILITY_HEADINGS = (
    ("operation_centers", "מרכזי הפעלה"),
    ("protection_facilities", "מתקני מיגון"),
    ("call_centers_106", "מוקדי 106"),
)
_SKIP_CELL = {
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
_VISUAL_XPATH = (
    "xpath=ancestor::*[contains(concat(' ', normalize-space(@class), ' '), "
    "' visualContainer ')][1]"
)
_DATE_CELL = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}")
_SCREEN_2_NAV_ROLES = ("tab", "button", "menuitem", "option", "link")
_SCREEN_2_PROFILE_LABELS = (
    ("average_final_score", ("ציון סופי ממוצע",)),
    ("national_average_score", ("ממוצע ארצי",)),
    ("number_of_residents", ("מספר תושבים",)),
    ("resilience_score_percentage", ("ציון חוסן",)),
    ("defense_policy", ("מדיניות התגוננות",)),
    (
        "total_alerts_last_24h",
        ('סה"כ התרעות', "סה״כ התרעות", "התרעות ב-24", "התרעות ב־24"),
    ),
)
_SCREEN_2_PROTECTION_LABELS = (
    ("mamad_mamak", ("ממד / ממ״ק", 'ממד / ממ"ק', "ממ״ק", 'ממ"ק')),
    ("shared_shelter", ("מיגון משותף", "מקלט משותף", "מקלטים משותפים")),
    ("public_shelters_capacity", ("קיבולת מקלטים ציבוריים",)),
    ("without_shelter", ("ללא מיגון",)),
)
_SCREEN_2_SECTION_LABELS = {
    "sector_profile": ("פרופיל גזרתי",),
    "protection_data": ("נתוני מיגון",),
    "service_targets": ("יעדי השירות",),
    "data": ("מגמת ציון מחוזי",),
    "final_grade_trend": ("מגמת ציון סופי",),
    "table_data": ("טבלת ציונים",),
}
_SCREEN_2_SUB_TABS = (
    "יעדי השירות",
    "מגמת ציון סופי",
    "מגמות ציונים",
    "טבלת ציונים",
)
_SUB_TAB_MARK = "data-authorities-s2-subtab"
_SHOW_TABLE_LABELS = ("הצג כטבלה", "הצג טבלה", "Show as a table")
_BACK_TO_REPORT_LABELS = ("חזרה לדוח", "Back to report")
_ACTIVE_PAGE_CAPTION_JS = """(title) => {
  const plain = (value) => (value || '')
    .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
    .replace(/\\s+/g, ' ')
    .trim();
  const fold = (value) => plain(value)
    .replace(/\\u05f4/g, '"')
    .replace(/״/g, '"')
    .replace(/\\u05f3/g, "'")
    .replace(/׳/g, "'");
  const pagePart = (name) => {
    const folded = fold(name).replace(/\\./g, ' ').replace(/\\s+/g, ' ').trim();
    for (const prefix of ['ניווט בין עמודים', 'Page navigation']) {
      if (folded.includes(prefix)) return folded.split(prefix).pop().trim();
    }
    return folded;
  };
  const nodes = document.querySelectorAll(
    'button, a, [role="tab"], [role="button"], [role="menuitem"], [role="option"], [role="link"]'
  );
  for (const el of nodes) {
    const selected = el.getAttribute('aria-selected') === 'true'
      || el.getAttribute('aria-current') === 'page'
      || el.getAttribute('aria-current') === 'true';
    if (!selected) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) continue;
    const name = plain(el.getAttribute('aria-label') || el.innerText || el.getAttribute('title') || '');
    if (name) return pagePart(name);
  }
  const wanted = fold(title);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node = walker.nextNode();
  while (node) {
    const text = plain(node.textContent || '');
    const parent = node.parentElement;
    node = walker.nextNode();
    if (!parent || !text) continue;
    const foldedText = fold(text);
    if (foldedText !== wanted && !foldedText.startsWith(wanted + ' ')) continue;
    const rect = parent.getBoundingClientRect();
    if (rect.top > 72 || rect.width < 8 || rect.height < 8 || rect.height > 48) continue;
    return text;
  }
  return '';
}"""
_LEFT_EXPORT_PAGE_JS = """(title) => {
  const plain = (value) => (value || '')
    .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
    .replace(/\\s+/g, ' ')
    .trim();
  const fold = (value) => plain(value)
    .replace(/\\u05f4/g, '"')
    .replace(/״/g, '"')
    .replace(/\\u05f3/g, "'")
    .replace(/׳/g, "'");
  const pagePart = (name) => {
    const folded = fold(name).replace(/\\./g, ' ').replace(/\\s+/g, ' ').trim();
    for (const prefix of ['ניווט בין עמודים', 'Page navigation']) {
      if (folded.includes(prefix)) return folded.split(prefix).pop().trim();
    }
    return folded;
  };
  const nodes = document.querySelectorAll(
    'button, a, [role="tab"], [role="button"], [role="menuitem"], [role="option"], [role="link"]'
  );
  let caption = '';
  for (const el of nodes) {
    const selected = el.getAttribute('aria-selected') === 'true'
      || el.getAttribute('aria-current') === 'page'
      || el.getAttribute('aria-current') === 'true';
    if (!selected) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) continue;
    const name = plain(el.getAttribute('aria-label') || el.innerText || el.getAttribute('title') || '');
    if (name) {
      caption = pagePart(name);
      break;
    }
  }
  if (!caption) {
    const wanted = fold(title);
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node = walker.nextNode();
    while (node) {
      const text = plain(node.textContent || '');
      const parent = node.parentElement;
      node = walker.nextNode();
      if (!parent || !text) continue;
    const foldedText = fold(text);
    if (foldedText !== wanted && !foldedText.startsWith(wanted + ' ')) continue;
      const rect = parent.getBoundingClientRect();
      if (rect.top > 72 || rect.width < 8 || rect.height < 8 || rect.height > 48) continue;
      caption = text;
      break;
    }
  }
  const foldedCaption = fold(caption);
  const foldedTitle = fold(title);
  if (caption && (foldedCaption === foldedTitle || foldedCaption.startsWith(foldedTitle + ' '))) return false;
  if (caption) return true;
  const button = [...document.querySelectorAll('button')].some((el) => {
    const rect = el.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) return false;
    return fold(el.innerText || el.getAttribute('aria-label') || '').endsWith(fold('לצפייה ביעדים'));
  });
  return !button;
}"""


def _plain(raw) -> str:
    """Trim display text and drop Power BI bidi marks."""
    text = "" if raw is None else str(raw)
    for mark in _BIDI:
        text = text.replace(mark, "")
    return text.strip()


def _filter_chrome(text: str) -> bool:
    """True for a slicer prompt or the table row selector.

    ``בחר`` (bet, het, resh) and ``בחיר`` (bet, het, yod, resh) are different
    spellings. The row selector ``בחירת שורה`` matches only the second.
    """
    cleaned = _plain(text)
    return (
        cleaned.startswith("בחר")
        or cleaned.startswith("בחיר")
        or cleaned.startswith("גלול")
    )


def _fold_header(label: str) -> str:
    """Column key: quotes removed, then internal whitespace folded to ``_``."""
    text = _fold_quotes(label).replace('"', "").replace("'", "")
    return re.sub(r"\s+", "_", text)


_FORMAT_CHARS = re.compile(
    "[\u200b\u200c\u200d\u2060\ufeff\u00ad\u2066-\u2069]"
)


def _header_key(label: str) -> str:
    """Fold a full header: every line, format characters removed, spaces to ``_``."""
    text = _FORMAT_CHARS.sub("", "" if label is None else str(label))
    return _fold_header(_join_cell(text))


def _loose_header(label: str) -> str:
    """Header key with parentheses and repeated underscores removed."""
    text = _fold_header(label)
    text = re.sub(r"[()\[\]{},،]", "", text)
    text = text.replace("-", "_").replace("/", "_")
    return re.sub(r"_+", "_", text).strip("_")


def _join_cell(raw) -> str:
    """Every visible line of a cell, joined by a single space.

    Power BI appends the conditional-format control name on a colored cell.
    That name is not the cell value.
    """
    parts = []
    for line in str("" if raw is None else raw).splitlines():
        text = " ".join(_plain(line).replace("עיצוב מותנה נוסף", " ").split())
        if text:
            parts.append(text)
    return " ".join(parts)


def _measure_text(value: str) -> bool:
    """True when the cell is only a number, ignoring grouping spaces."""
    text = (
        _plain(value)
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
    numbers = [value for value in row.values() if _measure_text(value)]
    if len(numbers) != 1:
        return row
    promoted = dict(row)
    for value in row.values():
        text = _plain(value)
        if not text or _measure_text(text) or len(text) > 24:
            continue
        label = _fold_header(text)
        if label and not _measure_text(promoted.get(label, "")):
            promoted[label] = numbers[0]
    return promoted


def _summary_mapping(rows: list) -> dict:
    """One Show-as-a-table row. A totals row has no ``רשות`` value."""
    folded: list[dict] = []
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        item: dict[str, str] = {}
        for key, value in raw.items():
            if str(key).startswith("_"):
                label = "_label" if str(key).startswith("_label") else _fold_header(str(key))
            else:
                label = _fold_header(str(key))
            if not label:
                continue
            item[label] = _plain(value) if label == "selected" else _join_cell(value)
        if any(str(cell).strip() for cell in item.values()):
            folded.append(item)
    if not folded:
        return {}
    if len(folded) == 1:
        return _promote_total_label(folded[0])
    bare = [row for row in folded if not _plain(row.get("רשות", ""))]
    pool = bare or folded

    def _totals_caption(row: dict) -> bool:
        saw_label = False
        for value in row.values():
            text = _plain(value)
            if not text or _measure_text(text):
                continue
            if len(text) > 24:
                return False
            saw_label = True
        return saw_label

    captions = [row for row in pool if _totals_caption(row)]
    chosen = captions[-1] if captions else pool[-1]
    return _promote_total_label(chosen)


def _fold_quotes(text: str) -> str:
    """Treat ASCII quotes and Hebrew gershayim as the same character."""
    return (
        _plain(text)
        .replace("\u05f4", '"')
        .replace("״", '"')
        .replace("\u05f3", "'")
        .replace("׳", "'")
    )


def _quote_spellings(text: str) -> list[str]:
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


def _canon_date(raw: str) -> str:
    """``DD/MM/YYYY`` from a cell or header. Empty when the text has no date."""
    match = _DATE_CELL.search(_plain(raw))
    if match is None:
        return ""
    day, month, year = match.group(0).split("/")
    if len(year) == 2:
        year = "20" + year
    return f"{int(day):02d}/{int(month):02d}/{year}"


def _authority_score_header(label: str) -> bool:
    """True when this export header is the authority score column."""
    compact = _fold_quotes(label).replace("_", "").replace(" ", "")
    return "ציון" in compact and "רשותי" in compact


def _final_grade_point(date: str, score: str, selected_date: str) -> dict:
    """One final-grade row. ``selected`` is set only for the live selected date."""
    row = {"English_Date": date, "ציון_רשותי": score}
    if selected_date and date == selected_date:
        row["selected"] = True
    return row


def _choose_selected_date(facts: dict) -> str:
    """One chart category that the live visual marks as selected. Empty otherwise.

    Axis labels are rotated, so a marker is paired by left-to-right index, not
    by the nearest label. A date is returned only when a single signal names it.
    """
    if not isinstance(facts, dict) or facts.get("error"):
        return ""
    axis = [item for item in facts.get("axis") or [] if isinstance(item, dict)]
    dates = [_canon_date(str(item.get("date", ""))) for item in axis]
    dates = [item for item in dates if item]
    on_chart = set(dates)

    def only(candidates: list[str]) -> str:
        chosen = {_canon_date(item) for item in candidates if _canon_date(item)}
        chosen &= on_chart or chosen
        if on_chart:
            chosen &= on_chart
        return next(iter(chosen)) if len(chosen) == 1 else ""

    aria = only([str(item) for item in facts.get("aria") or []])
    if aria:
        return aria
    tips: list[str] = []
    for text in facts.get("tooltips") or []:
        found = _canon_date(str(text))
        if found and ("ציון" in str(text) or "ללא" in str(text)):
            tips.append(found)
    tip = only(tips)
    if tip:
        return tip
    markers = [item for item in facts.get("markers") or [] if isinstance(item, dict)]
    emphasized = [
        index
        for index, item in enumerate(markers)
        if re.search(r"select|highlight|emphas", str(item.get("cls", "")), re.I)
    ]
    radii: dict[float, list[int]] = {}
    for index, item in enumerate(markers):
        radii.setdefault(round(float(item.get("r") or 0), 1), []).append(index)
    unique_radii = [indexes[0] for indexes in radii.values() if len(indexes) == 1]
    if len(radii) > 1 and len(unique_radii) == 1:
        emphasized.append(unique_radii[0])
    emphasized = list(dict.fromkeys(emphasized))
    if len(emphasized) == 1 and dates:
        index = emphasized[0]
        if len(markers) == len(dates) and index < len(dates):
            return dates[index]
        if index < len(dates):
            return dates[min(index, len(dates) - 1)]
    weights: dict[str, list[str]] = {}
    for item in axis:
        date = _canon_date(str(item.get("date", "")))
        if not date:
            continue
        weights.setdefault(str(item.get("weight") or ""), []).append(date)
    bold = [
        dates_for
        for weight, dates_for in weights.items()
        if weight.isdigit() and int(weight) >= 600 and len(dates_for) == 1
    ]
    if len(bold) == 1 and len(weights) > 1:
        return bold[0][0]
    lines = [item for item in facts.get("lines") or [] if isinstance(item, dict)]
    if len(lines) == 1 and dates:
        line_x = float(lines[0].get("x") or 0)
        if markers:
            nearest = min(
                range(len(markers)),
                key=lambda index: abs(float(markers[index].get("x") or 0) - line_x),
            )
            if abs(float(markers[nearest].get("x") or 0) - line_x) <= 14:
                if len(markers) == len(dates):
                    return dates[nearest]
                return dates[min(nearest, len(dates) - 1)]
        left = [
            date
            for item, date in zip(axis, dates)
            if float(item.get("x") or 0) <= line_x
        ]
        if left:
            return left[-1]
    return ""


def _map_final_grade_rows(raw_rows: list, selected_date: str) -> list[dict]:
    """Show-as-a-table dicts to ``{English_Date, ציון_רשותי}`` points."""
    points: list[dict] = []
    chosen = _canon_date(selected_date)
    for raw in raw_rows:
        if not isinstance(raw, dict):
            continue
        wide: list[tuple[str, str]] = []
        date_cell = ""
        score_cell = ""
        loose: list[str] = []
        for header, value in raw.items():
            label = _plain(str(header))
            cell = _plain(str(value))
            header_date = _canon_date(label)
            cell_date = _canon_date(cell)
            if header_date and cell and not cell_date:
                wide.append((header_date, cell))
                continue
            if cell_date and not date_cell:
                date_cell = cell_date
                continue
            if _authority_score_header(label):
                score_cell = cell
                continue
            if cell and not cell_date:
                loose.append(cell)
        if wide:
            points.extend(
                _final_grade_point(date, score, chosen) for date, score in wide
            )
            continue
        if not date_cell:
            continue
        if not score_cell and len(loose) == 1:
            score_cell = loose[0]
        points.append(_final_grade_point(date_cell, score_cell, chosen))
    return points


def _dedupe_doubled(text: str) -> str:
    """Collapse a Power BI label that was painted twice in one text node."""
    if len(text) >= 4 and len(text) % 2 == 0:
        half = len(text) // 2
        if half >= 2 and text[:half] == text[half:]:
            return text[:half]
    return text


def _doubled_tokens(blob: str) -> list[str]:
    """Split concatenated doubled chart text into dates, scores, and axis ticks."""
    pattern = re.compile(
        r"(\d{1,2}/\d{1,2}/\d{4})\1|(ללא ציון)\2|(\d+(?:[.,]\d+)?)\3"
    )
    tokens: list[str] = []
    for match in pattern.finditer(_plain(blob)):
        token = next(group for group in match.groups() if group)
        tokens.append(token)
    return tokens


def _label_date_score(label: str) -> tuple[str, str]:
    """Date and authority score from one chart option or tooltip label."""
    text = _plain(label)
    date = _canon_date(text)
    if not date:
        return "", ""
    if "ללא ציון" in text:
        return date, "ללא ציון"
    match = re.search(r"ציון\s*רשותי\s+([^\s.]+)", text)
    if match is None:
        return date, ""
    return date, _plain(match.group(1))


def _series_from_chart_blob(blob: str) -> list[dict]:
    """Zip dates and scores when the chart SVG text lists both in order.

    A leading run of axis ticks (0, 20, 40, …) is dropped when that leaves
    one score for each date. ``ללא ציון`` stays a score token.
    """
    tokens = _doubled_tokens(blob)
    axis = {"0", "20", "40", "50", "60", "80", "100"}
    dates: list[str] = []
    scores: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        date = _canon_date(token)
        if date and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", token):
            if date not in seen:
                seen.add(date)
                dates.append(date)
            continue
        if token == "ללא ציון" or re.fullmatch(r"-?\d+(?:[.,]\d+)?", token):
            scores.append(token)
    if len(dates) < 10:
        return []
    prefix = 0
    while prefix < len(scores) and scores[prefix] in axis:
        prefix += 1
    body = scores[prefix:] if prefix >= 2 else scores
    if len(body) < len(dates):
        return []
    return [
        {"English_Date": date, "ציון_רשותי": score}
        for date, score in zip(dates, body[: len(dates)])
    ]


def _map_district_rows(raw_rows: list) -> list[dict]:
    """Show-as-a-table dicts to district rows keyed by ``מחוז``."""
    found: list[dict] = []
    for raw in raw_rows:
        if not isinstance(raw, dict):
            continue
        row: dict[str, str] = {}
        for header, value in raw.items():
            label = _plain(str(header))
            cell = _plain(str(value))
            if not label and not cell:
                continue
            if "מחוז" in label or (not row.get("מחוז") and "מחוז" in cell):
                row["מחוז"] = cell or label
                continue
            if label:
                row[label] = cell
        if row.get("מחוז"):
            found.append(row)
    return found


def _trend_from_paint(css: str) -> str:
    """Red arrow paint is down. Green arrow paint is up. Gray and white are ignored."""
    match = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", css or "")
    if match is None:
        return ""
    red, green, blue = int(match.group(1)), int(match.group(2)), int(match.group(3))
    if abs(red - green) < 18 and abs(green - blue) < 18:
        return ""
    if red > green + 25 and red > blue + 25 and red > 120:
        return "down"
    if green > red + 25 and green > blue + 15 and green > 80:
        return "up"
    return ""


class AuthoritiesStatusPage(ReportShell):
    DASHBOARD_SEARCH_TERM = "הערכת מצב רשויות"

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.PORTAL_CATALOG_URL    
        self._screen_2_title = ""
        self._screen_3_title = ""
        self._block_title = ""
        self._block_export_cache: list[dict] | None = None
        self._last_nav_match = ""
        self._screen_1_selected: dict[str, list[str]] = {}

    def _report_ready_locator(self):
        return self._iframe_phrase_locator(self.DASHBOARD_SEARCH_TERM)

    def _role_name(self, slicer_id: str) -> str:
        """Hebrew accessible name for a golden slicer id."""
        for known_id, role_name in _FILTER_ROLES:
            if known_id == slicer_id:
                return role_name
        known = ", ".join(known_id for known_id, _name in _FILTER_ROLES)
        raise KeyError(f"Unknown slicer id {slicer_id!r}. Known: {known}")

    def _slicer(
        self,
        slicer_id: str,
        role_name: str,
        settle: Callable[..., bool | None] | None = None,
    ) -> Slicer:
        return Slicer(
            page=self.page,
            frame=self._report_frame(),
            definitions=(
                SlicerDefinition(
                    id=slicer_id,
                    role_name=role_name,
                    kind="dropdown",
                ),
            ),
            settle=settle or self._screen_1_settle,
            timeout_ms=self.timeout,
        )

    def _screen_1_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the Screen 1 ready locator.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_screen_1_idle()
        return False

    def wait_for_screen_1_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 1 is ready."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except Exception:
            pass
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)

    def select_screen_1_filter(self, slicer_id: str, value: str) -> None:
        """Select one label. A later call does not clear labels already chosen."""
        role_name = self._role_name(slicer_id)
        if slicer_id == "date":
            self._select_date(value)
            self.wait_for_screen_1_idle()
            # Date refresh can clear SmartFilter chips. Restore the labels that
            # were selected before the date apply.
            self._restore_screen_1_filters(
                list(self._screen_1_selected.get("district", [])),
                list(self._screen_1_selected.get("sub_district", [])),
            )
            return
        slicer = self._slicer(slicer_id, role_name)
        control = self._visible_slicer_control(slicer, slicer_id)
        sandbox_field, _sandbox_frame = self._sandbox_input(role_name)
        if sandbox_field is not None:
            # Screen 1 district and sub-district are SmartFilter token lists.
            self._select_sandbox(role_name, value)
        elif control is not None:
            # Open from the chevron or the text side so a clear icon is not hit.
            self._select_dropdown_label(control, role_name, value)
        else:
            self._select_sandbox(role_name, value)
        self.wait_for_screen_1_idle()
        self._require_filter_label(slicer_id, value)
        chosen = self._screen_1_selected.setdefault(slicer_id, [])
        if value not in chosen:
            chosen.append(value)
        if slicer_id == "sub_district":
            district = self._current_filter_labels("district")
            if district:
                self._require_filter_label("district", district[0])

    def _visible_slicer_control(self, slicer: Slicer, slicer_id: str) -> Locator | None:
        """Visible combobox for ``slicer_id``, skipping a hidden duplicate."""
        control = slicer.control(slicer_id)
        try:
            count = control.count()
        except Exception:
            return None
        for index in range(count):
            node = control.nth(index)
            try:
                if node.is_visible():
                    return node
            except Exception:
                continue
        return None

    def _open_dropdown_away_from_clear(self, control: Locator) -> None:
        """Open a slicer without clicking a clear or eraser icon."""
        host = control
        try:
            climbed = control.locator(_VISUAL_XPATH)
            if climbed.count() > 0:
                host = climbed.first
        except Exception:
            host = control
        chevron = host.locator(
            ".dropdown-chevron, [class*='dropdown-chevron'], "
            ".slicer-dropdown-menu i, [class*='chevron']"
        )
        try:
            chevron_count = min(chevron.count(), 6)
        except Exception:
            chevron_count = 0
        for index in range(chevron_count):
            icon = chevron.nth(index)
            try:
                if not icon.is_visible():
                    continue
                label = _plain(
                    (icon.get_attribute("aria-label") or "")
                    + " "
                    + (icon.get_attribute("title") or "")
                    + " "
                    + (icon.get_attribute("class") or "")
                ).casefold()
                if any(token in label for token in ("clear", "eraser", "נקה", "הסר")):
                    continue
                icon.click(force=True)
                return
            except Exception:
                continue
        try:
            box = control.bounding_box()
        except Exception:
            box = None
        if box is not None and box.get("width", 0) > 16:
            # Prefer the text side. Trailing icons sit at the far edge.
            control.click(
                force=True,
                position={
                    "x": max(12, min(box["width"] * 0.35, box["width"] - 28)),
                    "y": max(8, box["height"] / 2),
                },
            )
            return
        control.click(force=True)

    def _pick_open_filter_choice(self, value: str) -> bool:
        """Click a visible open-list row named ``value``. False when none is visible."""
        pattern = re.compile(re.escape(value))
        for frame in self.page.frames:
            candidates = (
                frame.get_by_role("option", name=value, exact=True),
                frame.get_by_role("radio", name=value, exact=True),
                frame.get_by_role("checkbox", name=value, exact=True),
                frame.get_by_role("treeitem", name=value, exact=True),
                frame.locator("[class*='slicerText'], [class*='slicerItem']").filter(
                    has_text=pattern
                ),
            )
            for candidate in candidates:
                try:
                    count = min(candidate.count(), 8)
                except Exception:
                    continue
                for index in range(count):
                    node = candidate.nth(index)
                    try:
                        if not node.is_visible():
                            continue
                        node.click(force=True)
                        return True
                    except Exception:
                        continue
        return False

    def _select_dropdown_label(
        self, control: Locator, role_name: str, value: str
    ) -> None:
        """Open ``control`` and choose ``value`` from the painted list."""
        expect(control).to_be_visible(timeout=self.timeout)
        self._open_dropdown_away_from_clear(control)
        if self._pick_open_filter_choice(value):
            self.page.keyboard.press("Escape")
            return
        try:
            self.page.keyboard.press("Escape")
        except Exception:
            pass
        field, _frame = self._sandbox_input(role_name)
        if field is not None:
            self._select_sandbox(role_name, value)

    def _chip_texts_match_placeholder(self, placeholder: str, chips: list[str]) -> bool:
        """True when chip text belongs to this SmartFilter prompt."""
        if placeholder == "בחירת מחוז":
            return any("מחוז" in item for item in chips)
        if placeholder == "בחירת נפה":
            return any("נפת" in item or "נפה" in item for item in chips)
        return True

    def _chips_match_slicer(self, slicer_id: str, chips: list[str]) -> bool:
        """True when sandbox chips belong to this Screen 1 slicer."""
        if slicer_id == "district":
            return self._chip_texts_match_placeholder("בחירת מחוז", chips)
        if slicer_id == "sub_district":
            return self._chip_texts_match_placeholder("בחירת נפה", chips)
        return True

    def _current_filter_labels(self, slicer_id: str) -> list[str]:
        """One live read of selected labels. Empty when the control is a placeholder."""
        role_name = self._role_name(slicer_id)
        chips = self._chips(role_name)
        if chips and self._chips_match_slicer(slicer_id, chips):
            return chips
        slicer = self._slicer(slicer_id, role_name)
        control = self._visible_slicer_control(slicer, slicer_id)
        if control is None:
            return []
        try:
            shown = _plain(control.inner_text(timeout=min(self.timeout, 2000)))
        except Exception:
            return []
        if not shown or shown == role_name:
            return []
        if slicer_id in {"district", "sub_district"} and not self._chips_match_slicer(
            slicer_id, [shown]
        ):
            return []
        return [shown]

    def _live_filter_labels(self, slicer_id: str) -> list[str]:
        """Selected labels from a sandbox chip, else the combobox text."""
        deadline = time.monotonic() + self.timeout / 1000
        labels: list[str] = []
        while True:
            labels = self._current_filter_labels(slicer_id)
            if labels:
                return labels
            if time.monotonic() >= deadline:
                break
            # Sandbox token lists can disappear for a few seconds after a pick.
            self.page.wait_for_timeout(250)
        return labels

    def _await_live_filter_labels(
        self, slicer_id: str, expected: list[str] | None = None
    ) -> list[str]:
        """Wait until live labels return. Raise when the painted selection stays empty."""
        shown = self._live_filter_labels(slicer_id)
        if expected:
            if any(
                want in item or item in want
                for want in expected
                for item in shown
            ):
                return shown
        elif shown:
            return shown
        role_name = self._role_name(slicer_id)
        raise AssertionError(
            f"Slicer {role_name!r} shows {shown!r} after waiting for {expected or 'a selected label'!r}"
        )

    def _restore_screen_1_filters(
        self, district: list[str], sub_district: list[str]
    ) -> None:
        """Put district and sub-district back when a date apply cleared them."""
        if district:
            for label in district:
                self._reselect_sandbox_after_date("בחירת מחוז", label)
            self._await_live_filter_labels("district", district)
        if sub_district:
            for label in sub_district:
                self._reselect_sandbox_after_date("בחירת נפה", label)
            self._await_live_filter_labels("sub_district", sub_district)

    def _reselect_sandbox_after_date(self, placeholder: str, value: str) -> None:
        """Re-pick a SmartFilter chip after a date change emptied the hidden select."""
        last_error = ""
        for _attempt in range(3):
            field, frame = self._wait_sandbox_input(placeholder)
            if field is None or frame is None:
                last_error = "no sandbox input"
                continue
            self._wait_sandbox_options(frame, placeholder, timeout_ms=self.timeout)
            picked = self._sandbox_pick_now(frame, placeholder, value)
            if not picked.get("ok"):
                self._open_sandbox_dropdown(field, frame)
                self._pick_sandbox_choice(field, value)
            deadline = time.monotonic() + self.timeout / 1000
            while time.monotonic() < deadline:
                if self._sandbox_has_value(placeholder, value):
                    self.wait_for_screen_1_idle()
                    if self._sandbox_has_value(placeholder, value):
                        return
                    break
                self.page.wait_for_timeout(250)
            last_error = str(self._chips(placeholder))
        raise AssertionError(
            f"Slicer {placeholder!r} shows {last_error!r} and does not contain {value!r}"
        )

    def wait_for_screen_1_filter_labels(self) -> None:
        """Wait until Screen 1 district and sub-district labels are live."""
        self.wait_for_screen_1_idle()
        remembered_district = list(self._screen_1_selected.get("district", []))
        remembered_sub = list(self._screen_1_selected.get("sub_district", []))
        if remembered_district or remembered_sub:
            self._restore_screen_1_filters(remembered_district, remembered_sub)
            return
        district = self._live_filter_labels("district")
        sub_district = self._live_filter_labels("sub_district")
        if not district and not sub_district:
            raise AssertionError(
                "Screen 1 district and sub-district labels were empty after settle"
            )

    def _require_filter_label(self, slicer_id: str, value: str) -> None:
        """Fail when the live district or sub-district control does not show ``value``."""
        shown = self._live_filter_labels(slicer_id)
        if any(value in item or item in value for item in shown):
            return
        role_name = self._role_name(slicer_id)
        raise AssertionError(
            f"Slicer {role_name!r} shows {shown!r} and does not contain {value!r}"
        )

    def _select_date(
        self,
        value: str,
        settle: Callable[..., bool | None] | None = None,
    ) -> None:
        """Open the date combobox and choose ``value``.

        A date that is already painted is clicked at once. A virtualized
        list that opened on another month is scrolled with ``_pick_open_date``.
        The shared slicer wait is not used, because that wait sits on a
        missing option for the full action timeout.
        """
        settle = settle or self._screen_1_settle
        role_name = self._role_name("date")
        control = self._visible_date_control()
        if control is None:
            raise KeyError(
                f"Slicer 'date' has no dropdown. Tried {role_name!r}."
            )
        expect(control).to_be_visible(timeout=self.timeout)
        shown = _plain(control.inner_text(timeout=self.timeout))
        if value in shown:
            settle("after_select")
            return
        for attempt in range(2):
            control = self._visible_date_control() or control
            expect(control).to_be_visible(timeout=self.timeout)
            self._ensure_date_dropdown_open(control)
            choice = self._visible_date_choice(value)
            if choice is not None:
                choice.click(force=True)
            else:
                self._ensure_date_dropdown_open(control)
                self._pick_open_date(control, value)
            settle("after_select")
            control = self._visible_date_control() or control
            shown = _plain(control.inner_text(timeout=self.timeout))
            if value in shown:
                try:
                    self.page.keyboard.press("Escape")
                except Exception:
                    pass
                return
            if attempt == 0:
                continue
        raise AssertionError(
            f"Slicer 'date' combobox {shown!r} does not contain {value!r}"
        )

    def _ensure_date_dropdown_open(self, control: Locator) -> None:
        """Open the date list when it is closed, then wait for a painted row."""
        if self._date_scroll_container() is None and self._visible_date_choice_row() is None:
            control.click(force=True)
        self._wait_for_date_rows()
        if self._date_scroll_container() is None and self._visible_date_choice_row() is None:
            control.click(force=True)
            self._wait_for_date_rows()

    def _visible_date_choice_row(self) -> Locator | None:
        """Any visible date row, used to tell whether the dropdown is open."""
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            try:
                count = min(rows.count(), 8)
            except Exception:
                continue
            for index in range(count):
                row = rows.nth(index)
                try:
                    if row.is_visible():
                        return row
                except Exception:
                    continue
        return None

    def _visible_date_control(self) -> Locator | None:
        """Visible ``בחירת תאריך`` combobox on the current screen."""
        role_name = self._role_name("date")
        return self._visible_slicer_control(
            self._slicer("date", role_name),
            "date",
        )

    def _date_listbox(self) -> tuple[str, object]:
        """Accessible name and frame of a visible open listbox, if one exists."""
        for frame in self.page.frames:
            boxes = frame.get_by_role("listbox")
            try:
                count = boxes.count()
            except Exception:
                continue
            for index in range(count):
                box = boxes.nth(index)
                try:
                    if not box.is_visible():
                        continue
                except Exception:
                    continue
                label = _plain(box.get_attribute("aria-label") or "")
                return label, frame
        return "", None

    def _pick_open_date(self, control: Locator, value: str) -> None:
        """Scroll the open date list until ``value`` is visible, then click it.

        The virtual list can open on an earlier month, so a miss scrolling
        down is followed by a shorter scroll back up. An empty panel is the
        list still loading, not a list that cannot move.
        """
        self._wait_for_date_rows()
        for delta in self._date_scroll_deltas(value):
            for _ in range(40):
                choice = self._visible_date_choice(value)
                if choice is not None:
                    choice.click(force=True)
                    return
                if not self._scroll_date_list(delta):
                    break
        self._raise_date_not_visible(control, value)

    def _date_scroll_deltas(self, value: str) -> tuple[int, int]:
        """Scroll toward ``value``. Newer dates sit above older ones."""
        target = self._date_ordinal(value)
        visible = [
            ordinal
            for text in self._visible_date_texts()
            if (ordinal := self._date_ordinal(text)) is not None
        ]
        if target is not None and visible and target > max(visible):
            return (-200, 480)
        return (480, -200)

    def _date_ordinal(self, text: str) -> int | None:
        """``DD/MM/YYYY`` as a comparable day number. ``None`` when absent."""
        match = re.search(r"(\d{1,2})\D+(\d{1,2})\D+(\d{4})", text or "")
        if match is None:
            return None
        day, month, year = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
        return year * 372 + month * 31 + day

    def _date_pattern(self, value: str) -> re.Pattern[str]:
        """Match the date even when the slash is a unicode divider."""
        parts = [re.escape(part) for part in re.split(r"\D+", value) if part]
        return re.compile(r"\D*".join(parts))

    def _visible_date_choice(self, value: str) -> Locator | None:
        """A visible radio, checkbox, option, or slicer row for ``value``."""
        pattern = self._date_pattern(value)
        for frame in self.page.frames:
            candidates = (
                frame.get_by_role("radio", name=pattern),
                frame.get_by_role("checkbox", name=pattern),
                frame.get_by_role("option", name=pattern),
                frame.locator("[class*='slicerText'], [class*='slicerItem']").filter(
                    has_text=pattern
                ),
            )
            for candidate in candidates:
                try:
                    count = min(candidate.count(), 8)
                except Exception:
                    continue
                for index in range(count):
                    node = candidate.nth(index)
                    try:
                        if node.is_visible():
                            return node
                    except Exception:
                        continue
        return None

    def _date_row_selector(self) -> str:
        """Date radios and slicer labels. Chart ``option`` nodes are excluded."""
        return "[role='radio'], [role='checkbox'], [class*='slicerText']"

    def _date_scroll_container(self) -> Locator | None:
        """Open date dropdown scroller. Chart listboxes are ignored."""
        row_selector = self._date_row_selector()
        selectors = (
            "[role='listbox'][aria-label='בחירת תאריך'] .scroll-content",
            "[role='listbox'][aria-label='SlicerDate'] .scroll-content",
            ".slicer-dropdown-popup .scroll-content",
            "[role='listbox'][aria-label='בחירת תאריך']",
            "[role='listbox'][aria-label='SlicerDate']",
            ".slicer-dropdown-popup .scroll-wrapper",
            ".slicer-dropdown-popup",
            "[class*='scroll-wrapper']",
            "[class*='scrollRegion']",
        )
        for frame in self.page.frames:
            for selector in selectors:
                regions = frame.locator(selector)
                try:
                    count = regions.count()
                except Exception:
                    continue
                for index in range(count):
                    region = regions.nth(index)
                    try:
                        if not region.is_visible():
                            continue
                        if region.locator(row_selector).count() == 0:
                            continue
                    except Exception:
                        continue
                    return region
        return None

    def _wait_for_date_rows(self) -> bool:
        """True once the open date dropdown has painted a row."""
        try:
            self._report_content_frame().wait_for_function(
                """() => {
                  const nodes = document.querySelectorAll(
                    "[role='radio'], [role='checkbox'], [class*='slicerText'], [class*='slicerItem']"
                  );
                  for (const node of nodes) {
                    const rect = node.getBoundingClientRect();
                    if (rect.width >= 4 && rect.height >= 4) return true;
                  }
                  return false;
                }""",
                timeout=self.timeout,
            )
        except Exception:
            return False
        return True

    def _visible_date_texts(self) -> list[str]:
        """Visible date-row labels, in paint order."""
        labels: list[str] = []
        date_like = re.compile(r"היום|\d{1,2}\D+\d{1,2}\D+\d{2,4}")
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            try:
                count = min(rows.count(), 40)
            except Exception:
                continue
            for index in range(count):
                row = rows.nth(index)
                try:
                    if not row.is_visible():
                        continue
                    text = " ".join((row.inner_text(timeout=300) or "").split())
                except Exception:
                    continue
                if text and date_like.search(text) and text not in labels:
                    labels.append(text)
        return labels

    def _last_visible_date_text(self) -> str:
        """Label of the last visible date row, to tell whether the list moved."""
        labels = self._visible_date_texts()
        return labels[-1] if labels else ""

    def _first_visible_date_text(self) -> str:
        """Label of the first visible date row, to tell whether the list moved."""
        row = self._visible_date_row()
        if row is None:
            return ""
        try:
            return " ".join((row.inner_text(timeout=500) or "").split())
        except Exception:
            return ""

    def _scroll_date_list(self, delta: int = 480) -> bool:
        """Scroll the open date list. False when the last visible row stays put."""
        before = self._last_visible_date_text()
        container = self._date_scroll_container()
        moved = False
        if container is not None:
            bumped = self._bump_scroll_top(container, delta)
            moved = bool(bumped)
            try:
                box = container.bounding_box()
            except Exception:
                box = None
            if box is not None:
                self.page.mouse.move(
                    box["x"] + min(24, box["width"] / 2),
                    box["y"] + min(24, box["height"] / 2),
                )
                self.page.mouse.wheel(0, delta)
        row = self._visible_date_row() or container
        if row is not None and container is None:
            try:
                box = row.bounding_box()
            except Exception:
                box = None
            if box is not None:
                self.page.mouse.move(
                    box["x"] + min(24, box["width"] / 2),
                    box["y"] + min(12, box["height"] / 2),
                )
                self.page.mouse.wheel(0, delta)
        if not before:
            return False
        try:
            self._report_content_frame().wait_for_function(
                """(prev) => {
                  const nodes = document.querySelectorAll(
                    "[role='radio'], [role='checkbox'], [class*='slicerText']"
                  );
                  const dateLike = /היום|\\d{1,2}\\D+\\d{1,2}\\D+\\d{2,4}/;
                  let last = '';
                  for (const node of nodes) {
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4) continue;
                    const text = (node.innerText || '').replace(/\\s+/g, ' ').trim();
                    if (text && dateLike.test(text)) last = text;
                  }
                  return !!last && last !== prev;
                }""",
                arg=before,
                timeout=800,
            )
        except Exception:
            return moved and self._last_visible_date_text() != before
        return True

    def _bump_scroll_top(self, node: Locator, delta: int = 150) -> bool | None:
        """Move the scrollable node by ``delta``. None when no scroller was found."""
        try:
            return node.evaluate(
                """(node, delta) => {
                    const canScroll = (el) =>
                        !!el && el.scrollHeight > el.clientHeight + 1;
                    let target = canScroll(node) ? node : null;
                    if (!target) {
                        for (const el of node.querySelectorAll("*")) {
                            if (canScroll(el)) {
                                target = el;
                                break;
                            }
                        }
                    }
                    if (!target) {
                        let parent = node.parentElement;
                        while (parent) {
                            if (canScroll(parent)) {
                                target = parent;
                                break;
                            }
                            parent = parent.parentElement;
                        }
                    }
                    if (!target) {
                        return null;
                    }
                    const before = target.scrollTop;
                    const next = Math.max(0, before + delta);
                    target.scrollTop = next;
                    return target.scrollTop !== before;
                }""",
                delta,
            )
        except Exception:
            return None

    def _visible_date_row(self) -> Locator | None:
        """Any visible date row, used to find the list when it has no scroll region."""
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            try:
                count = min(rows.count(), 8)
            except Exception:
                continue
            for index in range(count):
                row = rows.nth(index)
                try:
                    if row.is_visible():
                        return row
                except Exception:
                    continue
        return None

    def _raise_date_not_visible(self, control: Locator, value: str) -> None:
        """Fail with the rows on screen, same shape as the previous date error."""
        expanded = _plain(control.get_attribute("aria-expanded") or "")
        if expanded != "true":
            control.click(force=True)
        labels: list[str] = []
        for frame in self.page.frames:
            nodes = frame.locator(
                "[role='radio'], [role='checkbox'], [class*='slicerText']"
            )
            try:
                count = min(nodes.count(), 8)
            except Exception:
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    labels.append(_plain(node.inner_text(timeout=300))[:40])
                except Exception:
                    continue
        raise AssertionError(
            f"Open date option {value!r} was not visible. rows={labels or 'none'}"
        )

    def _sandbox_input(self, placeholder: str) -> tuple[Locator | None, object]:
        """Smart-filter input inside the visual sandbox.

        A chosen chip clears the prompt, so the input is also found from the
        combo whose token belongs to this placeholder.
        """
        for frame in self.page.frames:
            url = frame.url or ""
            if "sandbox" not in url.lower():
                continue
            field = frame.locator(f"input[placeholder='{placeholder}']")
            try:
                if field.count() > 0:
                    return field.first, frame
            except Exception:
                continue
            combo = self._sandbox_combo_for_placeholder(frame, placeholder)
            if combo is None:
                continue
            field = combo.locator("input").first
            try:
                if field.count() > 0:
                    return field, frame
            except Exception:
                continue
        return None, None

    def _sandbox_combo_for_placeholder(self, frame: object, placeholder: str) -> Locator | None:
        """Sandbox combo for ``placeholder``, including after the prompt is cleared."""
        combos = frame.locator("div.ssCombo")
        try:
            count = combos.count()
        except Exception:
            return None
        for index in range(count):
            combo = combos.nth(index)
            try:
                prompt = ""
                field = combo.locator("input")
                if field.count() > 0:
                    prompt = _plain(field.first.get_attribute("placeholder") or "")
                if prompt == placeholder:
                    return combo
                tokens = [
                    _plain(text)
                    for text in combo.locator("li.Token").all_inner_texts()
                    if _plain(text)
                ]
            except Exception:
                continue
            if self._chip_texts_match_placeholder(placeholder, tokens):
                if placeholder in {"בחירת מחוז", "בחירת נפה"}:
                    return combo
        return None

    def _wait_sandbox_input(
        self, placeholder: str, timeout_ms: int | None = None
    ) -> tuple[Locator | None, object]:
        """Wait until the sandbox input for ``placeholder`` is attached."""
        budget = self.timeout if timeout_ms is None else timeout_ms
        deadline = time.monotonic() + budget / 1000
        while True:
            field, frame = self._sandbox_input(placeholder)
            if field is not None:
                return field, frame
            if time.monotonic() >= deadline:
                return None, None
            self.page.wait_for_timeout(250)

    def _sandbox_has_value(self, placeholder: str, value: str) -> bool:
        """True when a sandbox chip already shows ``value``."""
        shown = self._chips(placeholder)
        return any(value in item or item in value for item in shown)

    def _sandbox_option_count(self, frame: object, placeholder: str) -> int:
        """Hidden SmartFilter option count for ``placeholder``. Zero while unbound."""
        try:
            count = frame.evaluate(
                """(placeholder) => {
                  const input = document.querySelector(
                    "input[placeholder='" + placeholder + "']"
                  );
                  if (!input) return 0;
                  const parent = input.closest('.ssParent') || input.parentElement;
                  const select = parent ? parent.querySelector('select') : null;
                  return select ? select.options.length : 0;
                }""",
                placeholder,
            )
        except Exception:
            return 0
        try:
            return int(count or 0)
        except Exception:
            return 0

    def _wait_sandbox_options(
        self, frame: object, placeholder: str, timeout_ms: int | None = None
    ) -> bool:
        """Wait until the hidden select for ``placeholder`` has options."""
        budget = self.timeout if timeout_ms is None else timeout_ms
        deadline = time.monotonic() + budget / 1000
        while True:
            if self._sandbox_option_count(frame, placeholder) > 0:
                return True
            if time.monotonic() >= deadline:
                return False
            self.page.wait_for_timeout(250)

    def _sandbox_dropdown_items(self, field: Locator) -> Locator:
        """Rows in this Tokenize list, not another sandbox dropdown."""
        host = field.locator("xpath=ancestor::div[contains(@class,'ssCombo')][1]")
        return host.locator("ul.Dropdown li")

    def _sandbox_arrow(self, field: Locator) -> Locator | None:
        """Show-all arrow for this token list. Skip the clear icon."""
        host = field.locator(
            "xpath=ancestor::*[.//span[contains(@class,'arrow') "
            "or @title='Show all entries']][1]"
        )
        try:
            if host.count() == 0:
                return None
        except Exception:
            return None
        arrows = host.locator("span.arrow, span[title='Show all entries']")
        try:
            count = min(arrows.count(), 6)
        except Exception:
            return None
        for index in range(count):
            icon = arrows.nth(index)
            try:
                label = _plain(
                    (icon.get_attribute("title") or "")
                    + " "
                    + (icon.get_attribute("class") or "")
                ).casefold()
                if any(token in label for token in ("clear", "eraser", "נקה")):
                    continue
                return icon
            except Exception:
                continue
        return None

    def _sandbox_dropdown_visible(self, field: Locator) -> bool:
        """True when this Tokenize list is already showing rows."""
        rows = self._sandbox_dropdown_items(field)
        try:
            return rows.count() > 0 and rows.first.is_visible()
        except Exception:
            return False

    def _open_sandbox_dropdown(self, field: Locator, frame: object) -> None:
        """Open the Tokenize list from Show all entries, not the clear icon."""
        if self._sandbox_dropdown_visible(field):
            return
        arrow = self._sandbox_arrow(field)
        if arrow is not None:
            try:
                # Native click fills ul.Dropdown. A second click closes it.
                arrow.evaluate("el => el.click()")
            except Exception:
                try:
                    arrow.click(force=True)
                except Exception:
                    field.click(force=True)
        else:
            field.click(force=True)
        try:
            self._sandbox_dropdown_items(field).first.wait_for(
                state="visible", timeout=min(self.timeout, 5000)
            )
        except Exception:
            pass

    def _pick_sandbox_choice(self, field: Locator, value: str) -> bool:
        """Click the open sandbox row named ``value``. False when it is absent."""
        rows = self._sandbox_dropdown_items(field)
        try:
            count = rows.count()
        except Exception:
            count = 0
        for index in range(count):
            row = rows.nth(index)
            try:
                data_value = _plain(row.get_attribute("data-value") or "")
                text = _plain(row.inner_text(timeout=1000))
            except Exception:
                continue
            if value not in {data_value, text} and value not in text:
                continue
            try:
                row.scroll_into_view_if_needed(timeout=2000)
            except Exception:
                pass
            try:
                row.evaluate("el => el.click()")
                return True
            except Exception:
                try:
                    row.click(force=True)
                    return True
                except Exception:
                    continue
        named = rows.get_by_text(value, exact=True)
        try:
            if named.count() > 0:
                named.first.evaluate("el => el.click()")
                return True
        except Exception:
            return False
        return False

    def _sandbox_pick_now(self, frame: object, placeholder: str, value: str) -> dict:
        """Open this Tokenize list and click ``value`` in the same turn.

        After a date change the hidden select is filled only briefly. Opening
        the list and clicking the row later misses that window.
        """
        try:
            result = frame.evaluate(
                """({placeholder, value}) => {
                  const input = document.querySelector(
                    "input[placeholder='" + placeholder + "']"
                  );
                  if (!input) return {ok: false, reason: 'no-input'};
                  const parent = input.closest('.ssParent') || input.parentElement;
                  const select = parent ? parent.querySelector('select') : null;
                  const optionCount = select ? select.options.length : 0;
                  const wrap = input.closest('div.ssCombo');
                  if (!wrap) return {ok: false, reason: 'no-wrap', optionCount};
                  const dropdown = wrap.querySelector('ul.Dropdown');
                  const arrow = wrap.querySelector('span.arrow');
                  const open = dropdown
                    && getComputedStyle(dropdown).display !== 'none'
                    && dropdown.children.length > 0;
                  if (!open && arrow && optionCount) arrow.click();
                  let items = dropdown
                    ? Array.from(dropdown.querySelectorAll('li'))
                    : [];
                  let hit = items.find((li) => {
                    const data = (li.getAttribute('data-value') || '').trim();
                    const text = (li.innerText || '').trim();
                    return data === value || text === value || text.includes(value);
                  });
                  if (!hit && dropdown) {
                    // After a date change SmartFilter empties the hidden select,
                    // but the Tokenize click handler still accepts a row.
                    hit = document.createElement('li');
                    hit.setAttribute('data-value', value);
                    hit.setAttribute('data-text', value);
                    hit.textContent = value;
                    dropdown.appendChild(hit);
                    dropdown.style.display = 'block';
                  }
                  if (!hit) {
                    return {
                      ok: false,
                      reason: 'no-row',
                      optionCount,
                      items: items.map((li) => (li.innerText || '').trim()).slice(0, 12),
                    };
                  }
                  hit.click();
                  const tokens = wrap.querySelector('ul.TokensContainer');
                  return {
                    ok: true,
                    optionCount,
                    tokens: tokens ? (tokens.innerText || '') : '',
                  };
                }""",
                {"placeholder": placeholder, "value": value},
            )
        except Exception as exc:
            return {"ok": False, "reason": str(exc)}
        return result if isinstance(result, dict) else {"ok": False, "reason": "bad-result"}

    def _select_sandbox(self, placeholder: str, value: str) -> None:
        """Add one chip in the sandbox multi-select. Do not clear existing chips."""
        if self._sandbox_has_value(placeholder, value):
            return
        field, frame = self._wait_sandbox_input(placeholder)
        if field is None or frame is None:
            raise KeyError(
                f"Slicer {placeholder!r} has no dropdown. Tried {placeholder!r}."
            )
        for _attempt in range(4):
            field, frame = self._wait_sandbox_input(placeholder, timeout_ms=5000)
            if field is None or frame is None:
                break
            # After a date change the hidden select is often empty. A short
            # wait is enough; the pick path can still add the requested row.
            self._wait_sandbox_options(frame, placeholder, timeout_ms=3000)
            picked = self._sandbox_pick_now(frame, placeholder, value)
            if not picked.get("ok"):
                self._open_sandbox_dropdown(field, frame)
                self._pick_sandbox_choice(field, value)
            deadline = time.monotonic() + min(self.timeout / 1000, 10)
            while time.monotonic() < deadline:
                if self._sandbox_has_value(placeholder, value):
                    return
                self.page.wait_for_timeout(250)
        if self._sandbox_has_value(placeholder, value):
            return
        shown = self._chips(placeholder)
        raise AssertionError(
            f"Slicer {placeholder!r} shows {shown!r} and does not contain {value!r}"
        )

    def _chips(self, placeholder: str) -> list[str]:
        """Selected labels in one sandbox box. The placeholder is not a chip."""
        field, _frame = self._sandbox_input(placeholder)
        if field is not None:
            shell = field.locator(
                "xpath=ancestor::ul[contains(@class, 'TokensContainer')][1]"
            )
            try:
                if shell.count() > 0:
                    raw = shell.inner_text(timeout=self.timeout) or ""
                    chips: list[str] = []
                    for line in raw.splitlines():
                        cleaned = (
                            _plain(line)
                            .replace("×", "")
                            .replace("✕", "")
                            .replace("✖", "")
                            .strip()
                        )
                        if (
                            not cleaned
                            or cleaned == placeholder
                            or _filter_chrome(cleaned)
                        ):
                            continue
                        chips.append(cleaned)
                    if chips and self._chip_texts_match_placeholder(placeholder, chips):
                        return chips
            except Exception:
                pass
        tokens = self._sandbox_selected_tokens(placeholder)
        if tokens and self._chip_texts_match_placeholder(placeholder, tokens):
            return tokens
        found, titles = self._sandbox_tokens(placeholder)
        if found and titles and self._chip_texts_match_placeholder(placeholder, titles):
            return titles
        return []

    def _sandbox_selected_tokens(self, placeholder: str) -> list[str]:
        """Chip titles for ``placeholder``, including after the prompt is cleared."""
        for frame in self.page.frames:
            if "sandbox" not in (frame.url or "").lower():
                continue
            try:
                titles = frame.evaluate(
                    """(placeholder) => {
                      const combos = Array.from(document.querySelectorAll('div.ssCombo'));
                      const promptOf = (wrap) => {
                        const input = wrap.querySelector('input');
                        return input ? (input.getAttribute('placeholder') || '') : '';
                      };
                      const tokenText = (combo) => Array.from(combo.querySelectorAll('li.Token')).map((token) =>
                        (token.getAttribute('title') || token.getAttribute('data-value') || token.innerText || '').trim()
                      ).filter(Boolean);
                      let wrap = combos.find((combo) => promptOf(combo) === placeholder);
                      if (!wrap && placeholder === 'בחירת מחוז') {
                        wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('מחוז')));
                      }
                      if (!wrap && placeholder === 'בחירת נפה') {
                        wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('נפת') || text.includes('נפה')));
                      }
                      if (!wrap && placeholder === 'בחירת מחוז') {
                        const policy = combos.findIndex((combo) => promptOf(combo) === 'מדיניות התגוננות');
                        if (policy >= 0) wrap = combos[policy + 1];
                      }
                      if (!wrap && placeholder === 'בחירת נפה') {
                        const authority = combos.findIndex((combo) => promptOf(combo) === 'בחירת רשות');
                        if (authority > 0) wrap = combos[authority - 1];
                      }
                      if (!wrap) return [];
                      return tokenText(wrap);
                    }""",
                    placeholder,
                )
            except Exception:
                continue
            if isinstance(titles, list) and titles:
                return [_plain(str(item)) for item in titles if _plain(str(item))]
        return []

    def _sandbox_combo_visible(self, placeholder: str) -> bool:
        """True when the SmartFilter combo for ``placeholder`` is on screen.

        A selected chip clears the input placeholder, so the prompt locator
        alone is not enough after district or sub-district is chosen.
        """
        field, _frame = self._sandbox_input(placeholder)
        if field is not None:
            try:
                if field.is_visible():
                    return True
            except Exception:
                pass
        for frame in self.page.frames:
            if "sandbox" not in (frame.url or "").lower():
                continue
            try:
                visible = frame.evaluate(
                    """(placeholder) => {
                      const combos = Array.from(document.querySelectorAll('div.ssCombo'));
                      const promptOf = (wrap) => {
                        const input = wrap.querySelector('input');
                        return input ? (input.getAttribute('placeholder') || '') : '';
                      };
                      const tokenText = (combo) => Array.from(combo.querySelectorAll('li.Token')).map((token) =>
                        (token.getAttribute('title') || token.getAttribute('data-value') || token.innerText || '').trim()
                      ).filter(Boolean);
                      let wrap = combos.find((combo) => promptOf(combo) === placeholder);
                      if (!wrap && placeholder === 'בחירת מחוז') {
                        wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('מחוז')));
                      }
                      if (!wrap && placeholder === 'בחירת נפה') {
                        wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('נפת') || text.includes('נפה')));
                      }
                      if (!wrap && placeholder === 'בחירת מחוז') {
                        const policy = combos.findIndex((combo) => promptOf(combo) === 'מדיניות התגוננות');
                        if (policy >= 0) wrap = combos[policy + 1];
                      }
                      if (!wrap && placeholder === 'בחירת נפה') {
                        const authority = combos.findIndex((combo) => promptOf(combo) === 'בחירת רשות');
                        if (authority > 0) wrap = combos[authority - 1];
                      }
                      if (!wrap) return false;
                      const rect = wrap.getBoundingClientRect();
                      return rect.width > 4 && rect.height > 4;
                    }""",
                    placeholder,
                )
            except Exception:
                continue
            if visible:
                return True
        return False

    def _tokens_near_label(self, role_name: str) -> list[str]:
        """Chip text in the token list closest to the filter label.

        A date chip and this filter can both be selected. The token that
        belongs to this label is the one beside the label, not the only
        selected token on the screen.
        """
        script = r"""(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const wanted = clean(roleName);
          const labels = [];
          for (const el of document.querySelectorAll('span, div, label, p, li')) {
            const direct = clean(
              [...(el.childNodes || [])]
                .filter((node) => node.nodeType === 3)
                .map((node) => node.textContent || '')
                .join(' ')
            );
            const text = direct || (el.childElementCount === 0 ? clean(el.innerText || '') : '');
            if (text !== wanted) continue;
            const rect = el.getBoundingClientRect();
            if (rect.width < 4 || rect.height < 4 || rect.width > 360) continue;
            labels.push(rect);
          }
          const boxes = [...document.querySelectorAll("ul[class*='TokensContainer']")];
          let best = null;
          let bestDist = 320;
          for (const rect of labels) {
            const lcx = rect.left + rect.width / 2;
            const lcy = rect.top + rect.height / 2;
            for (const box of boxes) {
              const boxRect = box.getBoundingClientRect();
              if (boxRect.width < 4 || boxRect.height < 4) continue;
              const dist = Math.hypot(
                (boxRect.left + boxRect.width / 2) - lcx,
                (boxRect.top + boxRect.height / 2) - lcy
              );
              if (dist >= bestDist) continue;
              bestDist = dist;
              const titles = [];
              for (const node of box.querySelectorAll('[title]')) {
                const title = clean(node.getAttribute('title'));
                if (title && !titles.includes(title)) titles.push(title);
              }
              const lines = (box.innerText || '').split(/\n+/).map(clean).filter(Boolean);
              best = { titles, lines };
            }
          }
          return best;
        }"""
        noise = {"clear", "נקה", "הסר", "מחק", "הסרה"}
        wanted = re.sub(r"\s+", " ", _plain(role_name)).strip()

        def _keep(raw: object) -> list[str]:
            kept: list[str] = []
            for item in raw or []:
                text = re.sub(
                    r"\s+",
                    " ",
                    _plain(item).replace("×", "").replace("✕", "").replace("✖", ""),
                ).strip()
                if not text or text == wanted or _filter_chrome(text):
                    continue
                if text.casefold() in noise:
                    continue
                if text not in kept:
                    kept.append(text)
            return kept

        frames = sorted(
            self.page.frames,
            key=lambda frame: "sandbox" not in (frame.url or "").lower(),
        )
        for frame in frames:
            try:
                payload = frame.evaluate(script, role_name) or {}
            except Exception:
                continue
            if not isinstance(payload, dict):
                continue
            titles = _keep(payload.get("titles"))
            if titles:
                return titles
            lines = _keep(payload.get("lines"))
            if lines:
                return lines
        return []

    def _sandbox_tokens(self, role_name: str) -> tuple[bool, list[str]]:
        """Chip titles inside the sandbox token list for ``role_name``.

        The flag is True when a ``TokensContainer`` belongs to this filter.
        The list is empty when that container has no selected chip. Titles
        outside the container are ignored. The selected label is whatever
        the chip title shows.
        """
        script = r"""(els) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const labelled = (node) => {
            const direct = clean(node.getAttribute('aria-label') || '');
            if (direct) return direct;
            const labelledBy = node.getAttribute('aria-labelledby') || '';
            const doc = node.ownerDocument || document;
            const parts = labelledBy.split(/\s+/).filter(Boolean).map((id) => {
              const target = doc.getElementById(id);
              return target ? (target.innerText || target.textContent || '') : '';
            });
            return clean(parts.join(' '));
          };
          const collectTitles = (node, titles) => {
            if (!node || !node.querySelectorAll) return;
            const own = clean(node.getAttribute && node.getAttribute('title') || '');
            const ownTag = ((node.tagName || '') + '').toLowerCase();
            if (own && ownTag !== 'button' && ownTag !== 'input' && !titles.includes(own)) {
              titles.push(own);
            }
            for (const child of node.querySelectorAll('[title]')) {
              const tag = ((child.tagName || '') + '').toLowerCase();
              if (tag === 'button' || tag === 'input' || tag === 'textarea') continue;
              if ((child.getAttribute('role') || '') === 'button') continue;
              if ((child.getAttribute('role') || '') === 'option') continue;
              const cls = typeof child.className === 'string' ? child.className : '';
              if (cls.includes('slicerItem')) continue;
              const rect = child.getBoundingClientRect();
              if (rect.width < 4 || rect.height < 4) continue;
              const text = clean(child.getAttribute('title'));
              if (text && !titles.includes(text)) titles.push(text);
            }
            for (const child of node.querySelectorAll('*')) {
              if (child.shadowRoot) collectTitles(child.shadowRoot, titles);
            }
          };
          return els.map((el) => {
            const input = el.querySelector ? el.querySelector('input, textarea') : null;
            const titles = [];
            collectTitles(el, titles);
            const cls = typeof el.className === 'string' ? el.className : '';
            const kind = ((el.tagName || '') + '').toLowerCase() === 'ul' && cls.includes('TokensContainer')
              ? 'tokens'
              : 'other';
            return {
              placeholder: clean((input && input.getAttribute('placeholder')) || ''),
              label: labelled(el),
              text: clean(el.innerText || el.textContent || '').slice(0, 80),
              titles,
              kind,
            };
          });
        }"""
        selector = (
            "ul[class*='TokensContainer'], [role='combobox'], "
            "[class*='slicer-restatement']"
        )
        sandbox_items: list[dict] = []
        other_items: list[dict] = []
        for frame in self.page.frames:
            try:
                payload = frame.locator(selector).evaluate_all(script) or []
            except Exception:
                continue
            target = (
                sandbox_items
                if "sandbox" in (frame.url or "").lower()
                else other_items
            )
            if isinstance(payload, list):
                target.extend(item for item in payload if isinstance(item, dict))
        described = sandbox_items or other_items
        wanted = re.sub(r"\s+", " ", _plain(role_name)).strip()

        def _field(item: dict, key: str) -> str:
            return re.sub(r"\s+", " ", _plain(item.get(key) or "")).strip()

        def _accepted(raw_titles: object) -> list[str]:
            noise = {"clear", "נקה", "הסר", "מחק", "הסרה"}
            accepted: list[str] = []
            for raw in raw_titles or []:
                text = re.sub(
                    r"\s+",
                    " ",
                    _plain(raw).replace("×", "").replace("✕", "").replace("✖", ""),
                ).strip()
                if not text or text == wanted:
                    continue
                if _filter_chrome(text):
                    continue
                if text.casefold() in noise:
                    continue
                if text not in accepted:
                    accepted.append(text)
            return accepted

        def _chip_values(item: dict) -> list[str]:
            titles = _accepted(item.get("titles"))
            if titles:
                return titles
            return _accepted([_field(item, "text")])

        def _is_prompt(item: dict) -> bool:
            for key in ("placeholder", "label", "text"):
                value = _field(item, key)
                if value.startswith("בחיר") or value.startswith("בחר"):
                    return True
            return False

        def _is_tokens(item: dict) -> bool:
            return item.get("kind") == "tokens"

        named_empty = False
        for item in described:
            placeholder_hit = _field(item, "placeholder") == wanted
            label_hit = _field(item, "label") == wanted and _is_tokens(item)
            if placeholder_hit or label_hit:
                values = _chip_values(item)
                if values:
                    return True, values
                named_empty = True
        if wanted.startswith("בחיר"):
            bare: list[list[str]] = []
            sibling_prompt = False
            for item in described:
                if _is_prompt(item):
                    sibling_prompt = True
                    continue
                titles = _chip_values(item)
                if titles:
                    bare.append(titles)
            unique_bare: list[list[str]] = []
            for titles in bare:
                if titles not in unique_bare:
                    unique_bare.append(titles)
            if sibling_prompt and len(unique_bare) == 1:
                return True, unique_bare[0]
        if not wanted.startswith("בחיר"):
            near = self._tokens_near_label(wanted)
            if near:
                return True, near
        if not wanted.startswith("בחיר") and not named_empty:
            bare_other: list[list[str]] = []
            sibling_prompt = False
            for item in described:
                if not _is_tokens(item):
                    continue
                if _is_prompt(item):
                    sibling_prompt = True
                    continue
                titles = _chip_values(item)
                if titles:
                    bare_other.append(titles)
            unique_other: list[list[str]] = []
            for titles in bare_other:
                if titles not in unique_other:
                    unique_other.append(titles)
            if sibling_prompt and len(unique_other) == 1:
                return True, unique_other[0]
        if named_empty:
            identity: list[str] = []
            for item in described:
                for title in _chip_values(item):
                    if title not in identity:
                        identity.append(title)
            matched = [
                title
                for title in identity
                if (
                    (wanted == "בחירת מחוז" and "מחוז" in title)
                    or (
                        wanted == "בחירת נפה"
                        and ("נפת" in title or "נפה" in title)
                    )
                )
            ]
            if matched:
                return True, matched
            return True, []
        return False, []

    def section_anchor_visible(self, section: str) -> bool:
        """True when that Screen 1 block is on the landing page."""
        try:
            if section == "date":
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת תאריך", exact=True
                )
                return control.count() > 0 and control.first.is_visible()
            if section == "filters":
                return self._sandbox_combo_visible("בחירת מחוז")
            if section == "survey_status":
                return self._document_visible("רשויות הזינו את הסקר")
            if section == "authorities_status":
                return self._document_visible("מתמודדות", exact=True)
            if section == "facilities":
                return self._document_visible("מרכזי הפעלה")
            if section == "missing_daily_report":
                return self._document_visible("לא הוזן")
        except Exception:
            return False
        return False

    def _document_visible(self, label: str, *, exact: bool = False) -> bool:
        node = self._report_frame().get_by_role("document", name=label, exact=exact)
        return node.count() > 0 and node.first.is_visible()

    def _section(self, label: str, *, exact: bool = False) -> Locator | None:
        """Smallest visual that holds this heading and its numbers or grid."""
        frame = self._report_frame()
        title = frame.get_by_role("document", name=label, exact=exact)
        try:
            if title.count() == 0:
                return None
        except Exception:
            return None
        node = title.first
        for _ in range(6):
            host = node.locator(_VISUAL_XPATH)
            try:
                if host.count() == 0:
                    return node
            except Exception:
                return node
            current = host.first
            try:
                if current.locator("svg[aria-label], [role='grid']").count() > 0:
                    return current
            except Exception:
                return current
            node = current
        return node

    def _svg_text(self, section: Locator, aria_prefix: str) -> str:
        """Displayed digit of the first SVG whose accessible name starts with ``aria_prefix``."""
        node = section.locator(f"svg[aria-label^='{aria_prefix}']")
        try:
            if node.count() == 0:
                return ""
        except Exception:
            return ""
        return self._digit_text(node)

    def _digit_text(self, svg: Locator) -> str:
        """Digit painted inside ``svg``. Empty when that text never appears."""
        digit = re.compile(r"\d")
        try:
            expect(svg.first).to_be_visible(timeout=self.timeout)
        except Exception:
            return ""
        try:
            label = _plain(svg.first.get_attribute("aria-label") or "")
        except Exception:
            label = ""
        numbers = re.findall(r"\d+", label)
        if numbers:
            return numbers[0]
        text = svg.first.locator("text, tspan").filter(has_text=digit)
        try:
            expect(text.first).to_be_visible(timeout=self.timeout)
            expect(text.first).to_have_text(digit, timeout=self.timeout)
            return _plain(text.first.text_content(timeout=self.timeout) or "")
        except Exception:
            pass
        try:
            expect(svg.first).to_have_text(digit, timeout=self.timeout)
            return _plain(svg.first.text_content(timeout=self.timeout) or "")
        except Exception:
            return ""

    def read_screen_1_metrics(self) -> dict:
        """Screen 1 date, filters, survey, status, facilities, and missing report."""
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)
        self.wait_for_screen_1_filter_labels()
        district = self._await_live_filter_labels("district")
        sub_district = self._await_live_filter_labels("sub_district")
        return {
            "filters": {
                "district": district[0] if district else "",
                "sub_district": sub_district,
            },
            "date": self._read_date(),
            "survey_status": self._read_survey_status(),
            "authorities_status": self._read_authorities_status(),
            "facilities": self._read_facilities(),
            "missing_daily_report": self._read_missing_daily_report(),
        }

    def _read_date(self) -> str:
        control = self._report_frame().get_by_role(
            "combobox", name="בחירת תאריך", exact=True
        )
        try:
            if control.count() == 0:
                return ""
            return _plain(control.first.inner_text(timeout=self.timeout))
        except Exception:
            return ""

    def _survey_measure_text(self, selector: str) -> str:
        """Digit painted inside one survey SVG. Empty when that text never appears."""
        return self._digit_text(self._report_frame().locator(selector))

    def _count_for_heading(self, label: str, *, exact: bool) -> str:
        """Status count nearest this heading. The column grid and the number sit apart."""
        frame = self._report_frame()
        heading = frame.get_by_role("document", name=label, exact=exact)
        try:
            if heading.count() == 0:
                return ""
            found = heading.first.evaluate(
                """(node) => {
                  const prefix = 'count_records';
                  const stale = node.ownerDocument.querySelector(
                    '[data-authorities-count="active"]'
                  );
                  if (stale) stale.removeAttribute('data-authorities-count');
                  const box = node.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.top + box.height / 2;
                  let best = null;
                  let bestDist = Infinity;
                  for (const svg of node.ownerDocument.querySelectorAll('svg[aria-label]')) {
                    const name = svg.getAttribute('aria-label') || '';
                    if (!name.startsWith(prefix)) continue;
                    const rect = svg.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    const dist = Math.hypot(
                      rect.left + rect.width / 2 - cx,
                      rect.top + rect.height / 2 - cy
                    );
                    if (dist < bestDist) {
                      bestDist = dist;
                      best = svg;
                    }
                  }
                  if (!best) return false;
                  best.setAttribute('data-authorities-count', 'active');
                  return true;
                }"""
            )
        except Exception:
            return ""
        if not found:
            return ""
        svg = frame.locator('svg[data-authorities-count="active"]')
        try:
            return self._digit_text(svg)
        finally:
            try:
                svg.first.evaluate(
                    "node => node.removeAttribute('data-authorities-count')"
                )
            except Exception:
                pass

    def _grid_near_heading(self, label: str, *, exact: bool) -> Locator | None:
        """Authority grid nearest this heading. The count visual does not contain it."""
        frame = self._report_frame()
        heading = frame.get_by_role("document", name=label, exact=exact)
        try:
            if heading.count() == 0:
                return None
            found = heading.first.evaluate(
                """(node) => {
                  const stale = node.ownerDocument.querySelector(
                    '[data-authorities-grid="active"]'
                  );
                  if (stale) stale.removeAttribute('data-authorities-grid');
                  const box = node.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.bottom;
                  let best = null;
                  let bestDist = Infinity;
                  for (const grid of node.ownerDocument.querySelectorAll('[role="grid"]')) {
                    const rect = grid.getBoundingClientRect();
                    if (rect.width < 20 || rect.height < 20) continue;
                    const dist = Math.hypot(
                      rect.left + rect.width / 2 - cx,
                      rect.top - cy
                    );
                    if (dist < bestDist) {
                      bestDist = dist;
                      best = grid;
                    }
                  }
                  if (!best) return false;
                  best.setAttribute('data-authorities-grid', 'active');
                  return true;
                }"""
            )
        except Exception:
            return None
        if not found:
            return None
        return frame.locator('[data-authorities-grid="active"]').first

    def _painted_svg_digit(self, svg: Locator) -> str:
        """Digit from SVG text or tspan. aria-label is used only as a fallback."""
        digit = re.compile(r"\d")
        try:
            if svg.count() == 0:
                return ""
            expect(svg.first).to_be_visible(timeout=self.timeout)
        except Exception:
            return ""
        text = svg.first.locator("text, tspan").filter(has_text=digit)
        try:
            expect(text.first).to_be_visible(timeout=self.timeout)
            painted = _plain(text.first.text_content(timeout=self.timeout) or "")
            numbers = re.findall(r"\d+", painted.replace(",", ""))
            if numbers:
                return numbers[0]
        except Exception:
            pass
        try:
            painted = _plain(svg.first.text_content(timeout=self.timeout) or "")
            numbers = re.findall(r"\d+", painted.replace(",", ""))
            if numbers:
                return numbers[0]
        except Exception:
            pass
        try:
            label = _plain(svg.first.get_attribute("aria-label") or "")
        except Exception:
            label = ""
        numbers = re.findall(r"\d+", label)
        return numbers[0] if numbers else ""

    def _survey_filled_digit(self) -> str:
        """Painted Screen 1 survey count beside רשויות הזינו את הסקר."""
        caption = "רשויות הזינו את הסקר"
        node = self._visible_text(caption)
        host = None
        if node is not None:
            climbed = node.locator(_VISUAL_XPATH)
            try:
                if climbed.count() > 0:
                    host = climbed.first
            except Exception:
                host = node
        if host is None:
            host = node
        svg = None
        if host is not None:
            named = host.locator("svg[aria-label^='GOALS_COUNT_MUNI']")
            try:
                if named.count() > 0:
                    svg = named
            except Exception:
                svg = None
            if svg is None:
                scoped = host.locator("svg")
                try:
                    if scoped.count() > 0:
                        svg = scoped
                except Exception:
                    svg = None
        if svg is None:
            svg = self._report_frame().locator("svg[aria-label^='GOALS_COUNT_MUNI']")
        painted = self._painted_svg_digit(svg)
        if painted:
            return painted
        return self._survey_measure_text("svg[aria-label^='GOALS_COUNT_MUNI']")

    def _read_survey_status(self) -> dict:
        """Filled count from the painted survey card, then the out-of total."""
        return {
            "filled": self._survey_filled_digit(),
            "out_of": self._survey_measure_text("svg[aria-label*='Muni_Code']"),
        }

    def _read_authorities_status(self) -> dict:
        found = {}
        for key, heading, exact in _STATUS_HEADINGS:
            section = self._section(heading, exact=exact)
            count = ""
            if section is not None:
                count = self._svg_text(section, "count_records")
            if not count:
                count = self._count_for_heading(heading, exact=exact)
            grid = self._grid_near_heading(heading, exact=exact)
            if grid is None and section is not None:
                nested = section.get_by_role("grid")
                try:
                    if nested.count() > 0:
                        grid = nested.first
                except Exception:
                    grid = None
            found[key] = {
                "count": count,
                "authorities": self._status_rows(grid) if grid is not None else [],
            }
        return found

    def _header_index(self, grid: Locator, name: str) -> int:
        headers = grid.get_by_role("columnheader")
        try:
            count = headers.count()
        except Exception:
            return -1
        for index in range(count):
            label = _plain(headers.nth(index).inner_text(timeout=500) or "")
            if name in label:
                return index
        return -1

    def _row_trend(self, row: Locator) -> str:
        """Arrow word from an accessible name, otherwise from the triangle fill."""
        try:
            signals = row.evaluate(
                """(node) => {
                  const labels = [];
                  for (const el of node.querySelectorAll('[aria-label], [title]')) {
                    labels.push(
                      el.getAttribute('aria-label') || el.getAttribute('title') || ''
                    );
                  }
                  const paints = [];
                  for (const shape of node.querySelectorAll('path, polygon, circle')) {
                    const style = window.getComputedStyle(shape);
                    paints.push(style.fill || '');
                    paints.push(shape.getAttribute('fill') || '');
                  }
                  return {labels, paints};
                }"""
            )
        except Exception:
            signals = {}
        if not isinstance(signals, dict):
            return ""
        for label in signals.get("labels") or []:
            word = _plain(label)
            folded = word.lower()
            if folded in {"up", "down", "flat"}:
                return folded
            if "כלפי מטה" in word:
                return "down"
            if "כלפי מעלה" in word:
                return "up"
        for paint in signals.get("paints") or []:
            trend = _trend_from_paint(paint)
            if trend:
                return trend
        return ""

    def _status_rows(self, grid: Locator) -> list[dict]:
        def read_visible(current: Locator) -> list[dict]:
            name_index = self._header_index(current, "רשות")
            score_index = self._header_index(current, "ציון")
            rows = current.get_by_role("row")
            found: list[dict] = []
            try:
                count = rows.count()
            except Exception:
                return found
            for index in range(count):
                row = rows.nth(index)
                try:
                    if row.get_by_role("columnheader").count() > 0:
                        continue
                    cells = row.get_by_role("gridcell")
                    texts = []
                    for cell_index in range(cells.count()):
                        raw = cells.nth(cell_index).inner_text(timeout=500) or ""
                        texts.append(_plain(raw.split("\n")[0]))
                    name = texts[name_index] if 0 <= name_index < len(texts) else ""
                    score = texts[score_index] if 0 <= score_index < len(texts) else ""
                    if not name:
                        for text in texts:
                            if text in _SKIP_CELL or not text:
                                continue
                            if _HEBREW.search(text):
                                name = text
                            elif re.search(r"\d", text) and not score:
                                score = text
                    if not name:
                        continue
                    item = {"name": name, "score": score}
                    trend = self._row_trend(row)
                    if trend:
                        item["trend"] = trend
                    found.append(item)
                except Exception:
                    continue
            return found

        return collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: row.get("name", ""),
            timeout_ms=self.timeout,
        )

    def _read_facilities(self) -> dict:
        found = {}
        for key, heading in _FACILITY_HEADINGS:
            section = self._section(heading)
            if section is None:
                sides = {
                    "open": {"count": "", "authorities": []},
                    "closed": {"count": "", "authorities": []},
                }
            else:
                sides = self._facility_sides(section)
            near = self._facility_near(heading)
            for side_name in ("open", "closed"):
                if not sides[side_name]["count"]:
                    sides[side_name]["count"] = near[side_name]["count"]
                if not sides[side_name]["authorities"]:
                    sides[side_name]["authorities"] = near[side_name]["authorities"]
                if (
                    not sides[side_name]["authorities"]
                    and sides[side_name]["count"] not in ("", "0")
                ):
                    word = "פתוחים" if side_name == "open" else "סגורים"
                    sides[side_name]["authorities"] = self._names_under(heading, word)
            block = {
                "open": sides["open"],
                "closed": sides["closed"],
            }
            if key == "operation_centers":
                block["unknown_in"] = self._survey_measure_text(
                    "svg[aria-label^='unknownCenter']"
                )
            if key == "protection_facilities":
                block["partially_open_count"] = self._survey_measure_text(
                    "svg[aria-label^='openPartMigun']"
                )
            found[key] = block
        return found

    def _names_under(self, heading: str, word: str) -> list[str]:
        """Hebrew names in the column under ``word``, nearest this facility heading."""
        frame = self._report_frame()
        try:
            names = frame.locator("body").evaluate(
                """(root, payload) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const hebrew = /[\\u0590-\\u05FF]/;
                  let title = null;
                  let titleLen = Infinity;
                  for (const el of root.querySelectorAll('[role="document"]')) {
                    const name = plain(el.getAttribute('aria-label') || el.textContent || '');
                    if (!name.includes(payload.heading) || name.length >= titleLen) continue;
                    titleLen = name.length;
                    title = el;
                  }
                  if (!title) return [];
                  const titleBox = title.getBoundingClientRect();
                  const tx = titleBox.left + titleBox.width / 2;
                  const ty = titleBox.bottom;
                  let label = null;
                  let labelDist = Infinity;
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount) continue;
                    if (plain(el.textContent) !== payload.word) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    const dist = Math.hypot(rect.left + rect.width / 2 - tx, rect.top - ty);
                    if (dist < labelDist) {
                      labelDist = dist;
                      label = rect;
                    }
                  }
                  if (!label) return [];
                  const labelX = label.left + label.width / 2;
                  const found = [];
                  const seen = new Set();
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount) continue;
                    const text = plain(el.textContent);
                    if (!text || !hebrew.test(text) || text === payload.word) continue;
                    if (text === 'פתוחים' || text === 'סגורים' || text === 'רשות') continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    const sameCol = Math.abs(rect.left + rect.width / 2 - labelX) < 140;
                    const below = rect.top >= label.top - 4 && rect.top < label.bottom + 260;
                    if (!sameCol || !below || seen.has(text)) continue;
                    seen.add(text);
                    found.push(text);
                  }
                  return found;
                }""",
                {"heading": heading, "word": word},
            )
        except Exception:
            return []
        if not isinstance(names, list):
            return []
        return [str(name) for name in names if name]

    def _facility_near(self, heading: str) -> dict:
        """Open and closed counts nearest this facility heading."""
        sides = {
            "open": {"count": "", "authorities": []},
            "closed": {"count": "", "authorities": []},
        }
        frame = self._report_frame()
        try:
            paired = frame.locator("body").evaluate(
                """(root, heading) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  let title = null;
                  let titleLen = Infinity;
                  for (const el of root.querySelectorAll('[role="document"]')) {
                    const name = plain(el.getAttribute('aria-label') || el.textContent || '');
                    if (!name.includes(heading) || name.length >= titleLen) continue;
                    titleLen = name.length;
                    title = el;
                  }
                  if (!title) return {open: '', closed: ''};
                  const box = title.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.bottom;
                  const svgs = [];
                  for (const svg of root.querySelectorAll('svg[aria-label]')) {
                    const label = svg.getAttribute('aria-label') || '';
                    if (!label.includes('ספירת רשומות')) continue;
                    const rect = svg.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    const matched = label.match(/\\d+/);
                    svgs.push({
                      dist: Math.hypot(
                        rect.left + rect.width / 2 - cx,
                        rect.top + rect.height / 2 - cy
                      ),
                      number: matched ? matched[0] : '',
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2,
                    });
                  }
                  svgs.sort((a, b) => a.dist - b.dist);
                  const labels = [];
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount) continue;
                    const text = plain(el.textContent);
                    if (text !== 'פתוחים' && text !== 'סגורים') continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    labels.push({
                      side: text === 'פתוחים' ? 'open' : 'closed',
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2,
                    });
                  }
                  const counts = {open: '', closed: ''};
                  for (const svg of svgs.slice(0, 2)) {
                    let best = null;
                    let bestDist = Infinity;
                    for (const label of labels) {
                      const dist = Math.hypot(label.x - svg.x, label.y - svg.y);
                      if (dist < bestDist) {
                        bestDist = dist;
                        best = label;
                      }
                    }
                    if (!best || counts[best.side]) continue;
                    counts[best.side] = svg.number;
                    let grid = null;
                    let gridDist = Infinity;
                    for (const candidate of root.querySelectorAll('[role="grid"]')) {
                      if (candidate.getAttribute('data-facility-side')) continue;
                      const rect = candidate.getBoundingClientRect();
                      if (rect.width < 20 || rect.height < 20) continue;
                      const dist = Math.hypot(
                        rect.left + rect.width / 2 - best.x,
                        rect.top - best.y
                      );
                      if (dist < gridDist) {
                        gridDist = dist;
                        grid = candidate;
                      }
                    }
                    if (grid) grid.setAttribute('data-facility-side', best.side);
                  }
                  return counts;
                }""",
                heading,
            )
        except Exception:
            paired = None
        if isinstance(paired, dict):
            sides["open"]["count"] = paired.get("open") or ""
            sides["closed"]["count"] = paired.get("closed") or ""
        for side_name in ("open", "closed"):
            grid = frame.locator(f'[data-facility-side="{side_name}"]')
            try:
                if grid.count() > 0:
                    sides[side_name]["authorities"] = self._name_rows(grid.first)
            except Exception:
                continue
        return sides

    def _facility_sides(self, section: Locator) -> dict:
        """Open and closed counts plus authority names, paired by the nearby label."""
        sides = {
            "open": {"count": "", "authorities": []},
            "closed": {"count": "", "authorities": []},
        }
        try:
            paired = section.evaluate(
                """(root) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  function side(node) {
                    let current = node;
                    for (let depth = 0; depth < 10 && current; depth += 1) {
                      const text = plain(current.innerText || '');
                      const open = text.includes('פתוחים');
                      const closed = text.includes('סגורים');
                      if (open !== closed) return open ? 'open' : 'closed';
                      if (current === root) break;
                      current = current.parentElement;
                    }
                    return '';
                  }
                  const counts = { open: '', closed: '' };
                  for (const svg of root.querySelectorAll('svg[aria-label]')) {
                    const label = svg.getAttribute('aria-label') || '';
                    if (!label.includes('ספירת רשומות')) continue;
                    const which = side(svg);
                    if (!which || counts[which]) continue;
                    const matched = label.match(/\d+/);
                    counts[which] = matched ? matched[0] : plain(svg.textContent);
                  }
                  return counts;
                }"""
            )
        except Exception:
            paired = {"open": "", "closed": ""}
        sides["open"]["count"] = paired.get("open", "") if isinstance(paired, dict) else ""
        sides["closed"]["count"] = paired.get("closed", "") if isinstance(paired, dict) else ""
        grids = section.get_by_role("grid")
        try:
            count = grids.count()
        except Exception:
            count = 0
        for index in range(count):
            grid = grids.nth(index)
            try:
                which = grid.evaluate(
                    """(node) => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                        .replace(/\\s+/g, ' ')
                        .trim();
                      let current = node;
                      for (let depth = 0; depth < 10 && current; depth += 1) {
                        const text = plain(current.innerText || '');
                        const open = text.includes('פתוחים');
                        const closed = text.includes('סגורים');
                        if (open !== closed) return open ? 'open' : 'closed';
                        current = current.parentElement;
                      }
                      return '';
                    }"""
                )
            except Exception:
                which = ""
            if which not in sides:
                continue
            sides[which]["authorities"] = self._name_rows(grid)
        return sides

    def _name_rows(self, grid: Locator) -> list[str]:
        def read_visible(current: Locator) -> list[dict[str, str]]:
            rows = current.get_by_role("row")
            found: list[dict[str, str]] = []
            try:
                count = rows.count()
            except Exception:
                return found
            for index in range(count):
                row = rows.nth(index)
                try:
                    if row.get_by_role("columnheader").count() > 0:
                        continue
                    cells = row.get_by_role("gridcell")
                    name = ""
                    for cell_index in range(cells.count()):
                        raw = cells.nth(cell_index).inner_text(timeout=500) or ""
                        text = _plain(raw.split("\n")[0])
                        if not text or text in _SKIP_CELL or not _HEBREW.search(text):
                            continue
                        name = text
                        break
                    if name:
                        found.append({"name": name})
                except Exception:
                    continue
            return found

        rows = collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: row.get("name", ""),
            timeout_ms=self.timeout,
        )
        return [row["name"] for row in rows if row.get("name")]

    def _read_missing_daily_report(self) -> dict:
        """Missing daily-report names from the list under that heading.

        Count is the number of names on that list. An empty list is 0.
        """
        names: list[str] = []
        grid = self._grid_near_heading("לא הוזן", exact=False)
        if grid is None:
            section = self._section("לא הוזן")
            if section is not None:
                grids = section.get_by_role("grid")
                try:
                    if grids.count() > 0:
                        grid = grids.first
                except Exception:
                    grid = None
        if grid is None:
            return {"count": "", "authorities": names}
        names = self._name_rows(grid)
        return {"count": str(len(names)), "authorities": names}

    def _screen_2_page_name(self) -> str:
        """Trailing segment of the stored Screen 2 title."""
        title = self._screen_2_title or ""
        if " - " in title:
            return title.rsplit(" - ", 1)[-1].strip()
        return title

    def _screen_2_ready_locator(self) -> Locator:
        """Exact page-name text, including quote variants."""
        frame = self._report_frame()
        locator: Locator | None = None
        for name in _quote_spellings(self._screen_2_page_name()):
            piece = frame.get_by_text(name, exact=True)
            locator = piece if locator is None else locator.or_(piece)
        if locator is None:
            return frame.get_by_text("\u0000", exact=True)
        return locator

    def _screen_2_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the Screen 2 page name.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_screen_2_idle()
        return False

    def wait_for_screen_2_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 2 is ready."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except Exception:
            pass
        expect(self._screen_2_ready_locator().first).to_be_visible(timeout=self.timeout)

    def _screen_3_page_name(self) -> str:
        """Trailing segment of the stored Screen 3 title."""
        title = self._screen_3_title or ""
        if " - " in title:
            return title.rsplit(" - ", 1)[-1].strip()
        return title

    def _screen_3_ready_locator(self) -> Locator:
        """Exact Screen 3 heading, including quote variants."""
        frame = self._report_frame()
        locator: Locator | None = None
        for name in _quote_spellings(self._screen_3_page_name()):
            piece = frame.get_by_role("document", name=name).or_(
                frame.get_by_text(name, exact=True)
            )
            locator = piece if locator is None else locator.or_(piece)
        if locator is None:
            return frame.get_by_text("\u0000", exact=True)
        return locator

    def _screen_3_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the Screen 3 page name.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_screen_3_idle()
        return False

    def wait_for_screen_3_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 3 is ready."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except Exception:
            pass
        expect(self._screen_3_ready_locator().first).to_be_visible(timeout=self.timeout)

    def _page_nav_labels(self, title: str) -> list[str]:
        """Full title and trailing page name, each quote spelling once."""
        labels: list[str] = []
        seen: set[str] = set()
        for variant in _quote_spellings(title):
            pieces = [variant]
            if " - " in variant:
                pieces.append(variant.rsplit(" - ", 1)[-1].strip())
            for piece in pieces:
                if piece and piece not in seen:
                    seen.add(piece)
                    labels.append(piece)
        return labels

    def _nav_name_matches(self, actual: str, labels: Sequence[str]) -> bool:
        """True when a control name equals a label or ends with the page name.

        The rail label is ``ניווט בין עמודים . <page>``. The golden title may
        be that page name, or the start of it when the rail adds a suffix.
        """
        folded = " ".join(_fold_quotes(actual).replace(".", " ").split())
        page_part = folded
        for prefix in ("ניווט בין עמודים", "Page navigation"):
            if prefix in folded:
                page_part = folded.split(prefix, 1)[-1].strip()
                break
        for label in labels:
            needle = " ".join(_fold_quotes(label).split())
            if not needle:
                continue
            if folded == needle or folded.endswith(needle) or page_part == needle:
                return True
            if page_part.startswith(needle + " ") or page_part.startswith(needle + "+"):
                return True
            if len(page_part) >= 4 and needle.startswith(page_part):
                return True
            if self._nav_suffix_matches(page_part, needle):
                return True
        return False

    def _nav_suffix_matches(self, page_part: str, needle: str) -> bool:
        """True when the rail abbreviates the start of the golden page name.

        A shared trailing word sequence matches. One shared word is enough
        when the rail's unmatched head is a single abbreviation token.
        """
        page_words = page_part.split()
        needle_words = needle.split()
        if not page_words or not needle_words:
            return False
        shared = 0
        for page_word, needle_word in zip(reversed(page_words), reversed(needle_words)):
            if page_word != needle_word:
                break
            shared += 1
        if shared == 0 or shared == len(page_words):
            return False
        if shared >= 2:
            return True
        head = page_words[:-shared]
        if len(head) != 1:
            return False
        token = head[0]
        return '"' in token or "'" in token or "״" in token or "׳" in token

    def _click_page_nav(self, labels: Sequence[str]) -> bool:
        """Click the first visible page-navigation control matching ``labels``."""
        frame = self._report_frame()
        for role in _SCREEN_2_NAV_ROLES:
            try:
                nodes = frame.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 80)
            except Exception:
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    name = _plain(node.get_attribute("aria-label") or "")
                    if not name:
                        name = _plain(node.inner_text(timeout=1000) or "")
                    if not name:
                        name = _plain(node.get_attribute("title") or "")
                except Exception:
                    continue
                if not self._nav_name_matches(name, labels):
                    continue
                folded = " ".join(_fold_quotes(name).replace(".", " ").split())
                page_part = folded
                for prefix in ("ניווט בין עמודים", "Page navigation"):
                    if prefix in folded:
                        page_part = folded.split(prefix, 1)[-1].strip()
                        break
                self._last_nav_match = page_part or name
                node.click(force=True, timeout=5000)
                return True
        return False

    def _visible_nav_names(self) -> list[str]:
        """Visible navigation-control names, for the error when a page is missing."""
        frame = self._report_frame()
        found: list[str] = []
        for role in _SCREEN_2_NAV_ROLES:
            try:
                nodes = frame.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 80)
            except Exception:
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    name = _plain(node.get_attribute("aria-label") or "")
                    if not name:
                        name = _plain(node.inner_text(timeout=300) or "")
                    if not name:
                        name = _plain(node.get_attribute("title") or "")
                except Exception:
                    continue
                if name and name not in found:
                    found.append(name)
        return found[:40]

    def _locator_visible(self, locator: Locator) -> bool:
        try:
            count = locator.count()
        except Exception:
            return False
        for index in range(min(count, 8)):
            try:
                if locator.nth(index).is_visible():
                    return True
            except Exception:
                continue
        return False

    def open_screen_2(self, title: str) -> None:
        """Open the Screen 2 page named by the golden title. Do not assert it."""
        self._screen_2_title = title
        labels = self._page_nav_labels(title)
        opened = self._click_page_nav(labels)
        if not opened and not self._locator_visible(self._screen_2_ready_locator()):
            raise AssertionError(
                f"Screen 2 navigation control for {title!r} was not visible"
            )
        self.wait_for_screen_2_idle()

    def select_screen_2_filter(self, slicer_id: str, value: str) -> None:
        """Select one label on Screen 2. A later call does not clear prior labels."""
        role_name = self._role_name(slicer_id)
        if slicer_id == "date":
            self._select_date(value, settle=self._screen_2_settle)
            return
        slicer = self._slicer(slicer_id, role_name, settle=self._screen_2_settle)
        control = slicer.control(slicer_id)
        try:
            has_combo = control.count() > 0
        except Exception:
            has_combo = False
        if has_combo:
            slicer.select(slicer_id, value)
            return
        self._select_sandbox(role_name, value)
        self.wait_for_screen_2_idle()

    def open_screen_3(self, title: str) -> None:
        """Open the Screen 3 page named by the golden title. Do not assert it."""
        self._screen_3_title = title
        labels = self._page_nav_labels(title)
        opened = self._click_page_nav(labels)
        if not opened and not self._locator_visible(self._screen_3_ready_locator()):
            raise AssertionError(
                f"Screen 3 navigation control for {title!r} was not visible "
                f"(controls={self._visible_nav_names()})"
            )
        self.wait_for_screen_3_idle()

    def select_screen_3_filter(self, slicer_id: str, value: str) -> None:
        """Select one label on Screen 3. A later call does not clear prior labels."""
        role_name = self._role_name(slicer_id)
        if slicer_id == "date":
            self._select_date(value, settle=self._screen_3_settle)
            return
        slicer = self._slicer(slicer_id, role_name, settle=self._screen_3_settle)
        control = slicer.control(slicer_id)
        try:
            has_combo = control.count() > 0
        except Exception:
            has_combo = False
        if has_combo:
            slicer.select(slicer_id, value)
            return
        self._select_sandbox(role_name, value)
        self.wait_for_screen_3_idle()

    def _first_visible_phrase(self, labels: Sequence[str]) -> Locator | None:
        """First visible heading, document, image, or text for these labels."""
        frame = self._report_frame()
        for label in labels:
            for variant in _quote_spellings(label):
                candidates = (
                    frame.get_by_role("document", name=variant),
                    frame.get_by_role("heading", name=variant),
                    frame.get_by_role("img", name=variant),
                    frame.get_by_text(variant, exact=True),
                    frame.get_by_text(variant, exact=False),
                )
                for candidate in candidates:
                    try:
                        if candidate.count() > 0 and candidate.first.is_visible():
                            return candidate.first
                    except Exception:
                        continue
        return None

    def _phrase_visible(self, labels: Sequence[str]) -> bool:
        """True when any locator candidate for these headings is on screen."""
        return self._first_visible_phrase(labels) is not None

    def screen_2_section_visible(self, section: str) -> bool:
        """True when that Screen 2 block is on the open page."""
        try:
            if section == "date":
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת תאריך", exact=True
                )
                return control.count() > 0 and control.first.is_visible()
            if section == "filters":
                field, _frame = self._sandbox_input("בחירת מחוז")
                if field is not None and field.is_visible():
                    return True
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת מחוז", exact=True
                )
                return control.count() > 0 and control.first.is_visible()
            if section == "sector_profile":
                return self._phrase_visible(_SCREEN_2_SECTION_LABELS["sector_profile"])
            if section == "protection_data":
                return self._phrase_visible(_SCREEN_2_SECTION_LABELS["protection_data"])
            if section == "service_targets":
                if self._service_targets_grid() is not None:
                    return True
                return self._phrase_visible(_SCREEN_2_SECTION_LABELS["service_targets"])
            if section == "data":
                return self._trends_heading() is not None
            if section == "final_grade_trend":
                return self._final_grade_node() is not None
            if section == "table_data":
                return self._district_table_node() is not None
        except Exception:
            return False
        return False

    def screen_3_section_visible(self, section: str) -> bool:
        """True when that Screen 3 block is on the open page. ``title`` is never a section."""
        try:
            if section == "date":
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת תאריך", exact=True
                )
                return control.count() > 0 and control.first.is_visible()
            if section == "filters":
                for slicer_id, role_name in _FILTER_ROLES:
                    if slicer_id == "date":
                        continue
                    field, _frame = self._sandbox_input(role_name)
                    if field is not None and field.is_visible():
                        return True
                    control = self._report_frame().get_by_role(
                        "combobox", name=role_name, exact=True
                    )
                    if control.count() > 0 and control.first.is_visible():
                        return True
                return False
            if section == "table_data":
                return self._screen3_authority_grid() is not None
            if section == "show_as_table_summary":
                return self._locator_visible(self._screen_3_ready_locator())
        except Exception:
            return False
        return False

    def _selected_filter_label(self, slicer_id: str) -> str:
        """One selected label for a Screen 2 filter. Empty when nothing is chosen."""
        role_name = self._role_name(slicer_id)
        chips = self._chips(role_name)
        if chips:
            return chips[0]
        try:
            control = self._slicer(slicer_id, role_name).control(slicer_id)
            if control.count() == 0:
                return ""
            return _plain(control.first.inner_text(timeout=self.timeout))
        except Exception:
            return ""

    def _visual_for_phrase(self, labels: Sequence[str]) -> Locator | None:
        """Smallest visual container that holds this heading."""
        node = self._first_visible_phrase(labels)
        if node is None:
            for label in labels:
                section = self._section(label)
                if section is not None:
                    return section
            return None
        host = node.locator(_VISUAL_XPATH)
        try:
            if host.count() > 0:
                return host.first
        except Exception:
            pass
        return node

    def _nearest_metric(self, labels: Sequence[str], kind: str) -> str:
        """Value painted nearest these headings. ``kind`` is digit, percent, or text."""
        heading = self._first_visible_phrase(labels)
        if heading is not None:
            try:
                expect(heading).to_be_visible(timeout=self.timeout)
            except Exception:
                pass
        try:
            result = self._report_frame().locator("body").evaluate(
                """(root, payload) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const fold = (value) => plain(value)
                    .replace(/\\u05f4/g, '"')
                    .replace(/״/g, '"');
                  const labels = (payload.labels || []).map(fold).filter(Boolean);
                  let title = null;
                  let titleLen = Infinity;
                  for (const el of root.querySelectorAll('*')) {
                    const aria = fold(el.getAttribute('aria-label') || '');
                    const text = fold(el.textContent || '');
                    for (const label of labels) {
                      const hit = aria.includes(label)
                        || text === label
                        || (text.includes(label) && text.length <= label.length + 40);
                      if (!hit) continue;
                      const len = Math.min(
                        aria.includes(label) ? aria.length : Infinity,
                        text.includes(label) ? text.length : Infinity
                      );
                      if (len >= titleLen) continue;
                      titleLen = len;
                      title = el;
                    }
                  }
                  if (!title) {
                    for (const el of root.querySelectorAll('*')) {
                      const text = fold(el.textContent || '');
                      for (const label of labels) {
                        if (!text.includes(label)) continue;
                        if (text.length >= titleLen) continue;
                        titleLen = text.length;
                        title = el;
                      }
                    }
                  }
                  if (!title) return '';
                  const box = title.getBoundingClientRect();
                  const cx = box.left + box.width / 2;
                  const cy = box.top + box.height / 2;
                  const kind = payload.kind;
                  let best = '';
                  let bestDist = Infinity;
                  const take = (text, rect) => {
                    if (!text || (rect.width === 0 && rect.height === 0)) return;
                    const dist = Math.hypot(
                      rect.left + rect.width / 2 - cx,
                      rect.top + rect.height / 2 - cy
                    );
                    if (dist >= bestDist) return;
                    bestDist = dist;
                    best = text;
                  };
                  for (const el of root.querySelectorAll('*')) {
                    if (el.childElementCount && el.tagName !== 'svg') continue;
                    const rect = el.getBoundingClientRect();
                    const text = plain(el.textContent || el.getAttribute('aria-label') || '');
                    if (kind === 'percent') {
                      const matched = text.match(/-?\\d[\\d,.\u00a0\u202f ]*%/);
                      if (matched) take(matched[0], rect);
                      continue;
                    }
                    if (kind === 'text') {
                      if (!/[\\u0590-\\u05FF]/.test(text)) continue;
                      if (labels.some((label) => fold(text).includes(label))) continue;
                      if (/\\d/.test(text)) continue;
                      take(text, rect);
                      continue;
                    }
                    if (/%/.test(text)) continue;
                    const matched = text.match(/-?\\d[\\d,.\u00a0\u202f ]+/);
                    if (!matched) continue;
                    take(matched[0], rect);
                  }
                  return best;
                }""",
                {"labels": list(labels), "kind": kind},
            )
        except Exception:
            return ""
        text = _plain(result)
        if kind == "text":
            text = text.strip("|").strip()
        if text:
            return text
        return self._metric_from_visual(labels, kind)

    def _metric_from_visual(self, labels: Sequence[str], kind: str) -> str:
        """Parse inner text of the heading visual when the nearest-node walk misses."""
        section = self._visual_for_phrase(labels)
        if section is None:
            return ""
        try:
            expect(section).to_be_visible(timeout=self.timeout)
            raw = _plain(section.inner_text(timeout=self.timeout) or "")
        except Exception:
            return ""
        if kind == "percent":
            match = re.search(r"-?\d[\d,.\u00a0\u202f ]*%", raw)
            return match.group(0) if match else ""
        if kind == "text":
            heading = _fold_quotes(labels[0]) if labels else ""
            for line in raw.splitlines():
                cleaned = _plain(line).strip("|").strip()
                if not cleaned or _fold_quotes(cleaned) == heading:
                    continue
                if re.search(r"\d", cleaned) or not _HEBREW.search(cleaned):
                    continue
                return cleaned
            return ""
        match = re.search(r"-?\d[\d,.\u00a0\u202f ]+", raw)
        return match.group(0) if match else ""

    def _read_sector_profile(self) -> dict:
        found: dict[str, str] = {}
        for key, labels in _SCREEN_2_PROFILE_LABELS:
            if key == "defense_policy":
                kind = "text"
            elif key.endswith("_percentage"):
                kind = "percent"
            else:
                kind = "digit"
            found[key] = self._nearest_metric(labels, kind)
        return found

    def _value_after_label(
        self, raw: str, labels: Sequence[str], kind: str
    ) -> str:
        """First number or percent after a card title in a text blob."""
        blob = _fold_quotes(raw)
        for label in labels:
            pattern = re.sub(r"\s+", r"\\s+", re.escape(_fold_quotes(label)))
            if not pattern:
                continue
            match = re.search(pattern, blob)
            if match is None:
                continue
            after = blob[match.end() :]
            if kind == "percent":
                found = re.search(r"-?\d[\d,.\u00a0\u202f ]*%", after)
            else:
                found = re.search(r"-?\d[\d,.\u00a0\u202f ]+", after)
            if found:
                return found.group(0)
        return ""

    def _protection_blob(self) -> str:
        """Visible text of the protection block, else the report body."""
        section = self._visual_for_phrase(_SCREEN_2_SECTION_LABELS["protection_data"])
        chunks: list[str] = []
        if section is not None:
            try:
                chunks.append(_plain(section.inner_text(timeout=self.timeout) or ""))
            except Exception:
                pass
        try:
            chunks.append(
                _plain(
                    self._report_frame().locator("body").inner_text(timeout=self.timeout)
                    or ""
                )
            )
        except Exception:
            pass
        return "\n".join(chunk for chunk in chunks if chunk)

    def _read_protection_data(self) -> dict:
        blob = self._protection_blob()
        found: dict[str, dict[str, str]] = {}
        for key, labels in _SCREEN_2_PROTECTION_LABELS:
            count = self._nearest_metric(labels, "digit")
            percent = self._nearest_metric(labels, "percent")
            if not count:
                count = self._value_after_label(blob, labels, "digit")
            if not percent:
                percent = self._value_after_label(blob, labels, "percent")
            found[key] = {"count": count, "population_percentage": percent}
        return found

    def _service_targets_grid(self) -> Locator | None:
        """Visible grid whose headers look like a name/score service table."""
        frame = self._report_frame()
        grids = frame.get_by_role("grid")
        try:
            count = grids.count()
        except Exception:
            return None
        for index in range(count):
            grid = grids.nth(index)
            try:
                if not grid.is_visible():
                    continue
            except Exception:
                continue
            if self._header_index(grid, "מחוז") >= 0:
                continue
            score_at = self._header_index(grid, "ציון")
            name_at = self._header_index(grid, "יעד")
            if name_at < 0:
                name_at = self._header_index(grid, "שם")
            if score_at >= 0 and self._header_index(grid, "ציון סופי") == score_at and name_at < 0:
                continue
            if score_at >= 0 or name_at >= 0:
                return grid
        heading = self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])
        if heading is None:
            return None
        section = heading.locator(_VISUAL_XPATH)
        try:
            host = section.first if section.count() > 0 else heading
            nested = host.get_by_role("grid")
            if nested.count() > 0:
                return nested.first
        except Exception:
            return None
        return None

    def _map_service_rows(self, raw_rows: list[dict]) -> list[dict[str, str]]:
        """Map Show-as-a-table dicts to ``{name, score}``."""
        found: list[dict[str, str]] = []
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            name = ""
            score = ""
            for header, value in raw.items():
                cell = _plain(str(value))
                header_text = _plain(str(header))
                if _HEBREW.search(cell) and not re.search(r"\d", cell.replace(".", "")):
                    name = cell
                elif re.search(r"\d", cell):
                    score = cell
                elif _HEBREW.search(header_text) and not name:
                    name = header_text
                    if re.search(r"\d", cell):
                        score = cell
            if name:
                found.append({"name": name, "score": score})
        return found

    def _chart_skip(self) -> set[str]:
        """Headings that are not service names on the bar chart."""
        extra = (
            "פריטים",
            "פריט",
            "המהווים",
            "מהאוכלוסייה",
            "פרופיל גזרתי",
            "ציון חוסן",
            "ציון סופי",
            "מגמת ציון סופי",
            "מגמות ציונים",
            "ציונים",
            "הערכת מצב רשויות",
            'תמ"צ יעדי השירות',
            "תמ״צ יעדי השירות",
            "ניווט לעזר חזותי",
            "ממוצע ארצי",
            "טבלת",
            "טבלה",
        )
        labels = [
            *extra,
            *[label for group in _SCREEN_2_SECTION_LABELS.values() for label in group],
            *[label for _key, group in _SCREEN_2_PROFILE_LABELS for label in group],
            *[label for _key, group in _SCREEN_2_PROTECTION_LABELS for label in group],
        ]
        return {_fold_quotes(label) for label in labels}

    def _painted_chart_nodes(self) -> list[dict]:
        """Visible leaf text in the report, with on-screen position."""
        groups = self._painted_chart_groups()
        found: list[dict] = []
        for group in groups:
            found.extend(group)
        return found

    def _painted_chart_groups(self) -> list[list[dict]]:
        """Leaf text grouped by visual container, including nested visual frames."""
        script = """(root) => {
          const plain = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
            .replace(/\\s+/g, ' ')
            .trim();
          const hostOf = (el) => {
            let current = el;
            while (current && current !== root) {
              const cls = (current.className && current.className.toString)
                ? current.className.toString() : '';
              if (cls.includes('visualContainer')) return current;
              current = current.parentElement;
            }
            return root;
          };
          const take = (el, text, buckets) => {
            const rect = el.getBoundingClientRect();
            if (rect.width === 0 && rect.height === 0) return;
            if (!text) return;
            const host = hostOf(el);
            if (!buckets.has(host)) buckets.set(host, []);
            buckets.get(host).push({
              text,
              x: rect.left + rect.width / 2,
              y: rect.top + rect.height / 2,
            });
          };
          const buckets = new Map();
          for (const el of root.querySelectorAll('*')) {
            const tag = (el.tagName || '').toLowerCase();
            if (tag === 'text' && el.querySelector('tspan')) {
              take(el, plain(el.textContent || ''), buckets);
              continue;
            }
            if (tag === 'tspan') continue;
            if (el.childElementCount) continue;
            take(
              el,
              plain(el.textContent || el.getAttribute('aria-label') || ''),
              buckets
            );
          }
          return [...buckets.values()];
        }"""
        found: list[list[dict]] = []
        frames = [self._report_frame()]
        for frame in self.page.frames:
            try:
                frames.append(frame)
            except Exception:
                continue
        seen = 0
        for frame in frames:
            try:
                groups = frame.locator("body").evaluate(script)
            except Exception:
                continue
            if not isinstance(groups, list):
                continue
            for group in groups:
                if isinstance(group, list) and group:
                    found.append(group)
                    seen += 1
            if seen > 80:
                break
        return found

    def _pair_paint_by_row(
        self, items: list[dict], *, max_gap: float = 800, value_side: str = ""
    ) -> list[dict[str, str]]:
        """Pair a Hebrew label with the nearest number on the same row."""
        skip = self._chart_skip()
        names: list[dict] = []
        scores: list[dict] = []
        mixed_name = re.compile(
            r"^(?P<name>[\u0590-\u05FF][\u0590-\u05FF\s,\"״'\-]+?)\s+"
            r"(?P<score>-?\d+(?:[.,]\d+)?)$"
        )
        mixed_score = re.compile(
            r"^(?P<score>-?\d+(?:[.,]\d+)?)\s+"
            r"(?P<name>[\u0590-\u05FF][\u0590-\u05FF\s,\"״'\-]+)$"
        )
        for item in items:
            text = _plain(item.get("text"))
            if not text:
                continue
            folded = _fold_quotes(text)
            if folded in skip:
                continue
            mixed = mixed_name.fullmatch(text) or mixed_score.fullmatch(text)
            if mixed:
                names.append({**item, "text": mixed.group("name")})
                scores.append({**item, "text": mixed.group("score")})
                continue
            number = re.fullmatch(r"-?\d+(?:[.,]\d+)?%?", text.replace(",", ""))
            if number:
                if "%" in text:
                    continue
                digits = text.replace(",", "").replace("%", "")
                if re.fullmatch(r"-?\d+", digits):
                    continue
                scores.append({**item, "text": text})
                continue
            if _HEBREW.search(text) and not re.search(r"\d", text.replace(".", "")):
                names.append({**item, "text": text})
        found: list[dict[str, str]] = []
        used: set[int] = set()
        if value_side == "left":
            pairs: list[tuple[float, float, int, int]] = []
            for name_index, name in enumerate(names):
                for score_index, score in enumerate(scores):
                    dx = float(name["x"]) - float(score["x"])
                    dy = abs(float(name["y"]) - float(score["y"]))
                    if dx < -40 or dy > 36 or dx > max_gap:
                        continue
                    pairs.append((max(dx, 0.0), dy, name_index, score_index))
            used_names: set[int] = set()
            for _gap, _dy, name_index, score_index in sorted(pairs):
                if name_index in used_names or score_index in used:
                    continue
                used_names.add(name_index)
                used.add(score_index)
                found.append(
                    {
                        "name": _plain(names[name_index]["text"]),
                        "score": _plain(scores[score_index]["text"]),
                    }
                )
            return found

        def pick(name: dict, max_dist: float) -> int:
            best_i = -1
            best_rank = (2, float("inf"))
            for index, score in enumerate(scores):
                if index in used:
                    continue
                dy = abs(float(name["y"]) - float(score["y"]))
                if dy > 40:
                    continue
                dist = abs(float(name["x"]) - float(score["x"]))
                if dist > max_dist:
                    continue
                raw = str(score["text"])
                whole = 0 if ("." in raw or "," in raw) else 1
                rank = (whole, dist)
                if rank >= best_rank:
                    continue
                best_rank = rank
                best_i = index
            return best_i

        for name in sorted(names, key=lambda item: -float(item["x"])):
            best_i = pick(name, 90)
            if best_i < 0 and max_gap > 90:
                best_i = pick(name, max_gap)
            if best_i < 0:
                continue
            used.add(best_i)
            found.append(
                {"name": _plain(name["text"]), "score": _plain(scores[best_i]["text"])}
            )
        return found

    def _service_targets_from_paint(self) -> list[dict[str, str]]:
        """Read bar-chart name/score pairs from painted SVG text."""
        needles = {
            _fold_quotes(label)
            for label in _SCREEN_2_SECTION_LABELS["service_targets"]
        }
        headed: list[dict[str, str]] = []
        crowded: list[dict[str, str]] = []
        for group in self._painted_chart_groups():
            texts = {
                _fold_quotes(_plain(item.get("text"))) for item in group
            }
            rows = [
                {
                    "name": self._trim_service_name(row["name"]),
                    "score": row["score"],
                }
                for row in self._pair_paint_by_row(group)
            ]
            rows = [row for row in rows if row["name"]]
            if texts & needles and len(rows) > len(headed):
                headed = rows
            if len(rows) > len(crowded):
                crowded = rows
        if len(headed) >= 5:
            return headed
        if len(crowded) >= 5:
            return crowded
        return headed or crowded

    def _pairs_from_chart_text(self, text: str) -> list[dict[str, str]]:
        """Hebrew service name plus a score, from painted bar-chart text."""
        skip = self._chart_skip()
        skip.update(
            _fold_quotes(label)
            for _key, labels in (
                *_SCREEN_2_PROFILE_LABELS,
                *_SCREEN_2_PROTECTION_LABELS,
            )
            for label in labels
        )
        blob = _plain(text).replace("\u00a0", " ")
        found: list[dict[str, str]] = []
        seen: set[str] = set()
        chunks = re.split(r"\n+|  +", blob)
        for chunk in chunks:
            for match in re.finditer(
                r"([\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]{1,40}?)\s+"
                r"(-?\d+(?:[.,]\d+)?)",
                chunk,
            ):
                name = _plain(match.group(1)).strip(" ,.|")
                folded = _fold_quotes(name)
                if not name or folded in skip or folded in seen:
                    continue
                seen.add(folded)
                found.append({"name": name, "score": match.group(2)})
        if found:
            return found
        found = []
        pending = ""
        for raw_line in (text or "").splitlines():
            line = _plain(raw_line)
            if not line or _fold_quotes(line) in skip:
                continue
            pair = re.search(
                r"([\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]+?)\s+"
                r"(-?\d+(?:[.,]\d+)?)$",
                line,
            )
            if pair is None:
                pair = re.search(
                    r"(-?\d+(?:[.,]\d+)?)\s+"
                    r"([\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]+)$",
                    line,
                )
                if pair is not None:
                    found.append({"name": _plain(pair.group(2)), "score": pair.group(1)})
                    pending = ""
                    continue
            if pair is not None:
                found.append({"name": _plain(pair.group(1)), "score": pair.group(2)})
                pending = ""
                continue
            if _HEBREW.search(line) and not re.search(r"\d", line.replace(".", "")):
                pending = line
                continue
            number = re.search(r"-?\d+(?:[.,]\d+)?", line)
            if pending and number:
                found.append({"name": pending, "score": number.group(0)})
                pending = ""
        return found

    def _service_visual_rows(self) -> list[dict[str, str]]:
        """Name/score pairs painted inside the service-targets visual only."""
        host = self._visual_for_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])
        if host is None:
            return []
        positioned = self._pair_paint_by_row(
            self._visible_text_nodes(host), max_gap=420, value_side="left"
        )
        positioned = [
            {"name": self._trim_service_name(row["name"]), "score": row["score"]}
            for row in positioned
            if row.get("name")
        ]
        if len(positioned) >= 8:
            return positioned
        try:
            painted = self._pairs_from_chart_text(host.inner_text(timeout=self.timeout) or "")
        except Exception:
            painted = []
        painted = [
            {"name": self._trim_service_name(row["name"]), "score": row["score"]}
            for row in painted
            if row.get("name")
        ]
        if len(painted) > len(positioned):
            return painted
        return positioned

    def _visible_text_nodes(self, host: Locator) -> list[dict]:
        """Leaf text and its center, from the card that holds ``host``."""
        attr = "data-authorities-s2-svc-read"
        try:
            marked = host.evaluate(
                """(node, attr) => {
                  const stale = node.ownerDocument.querySelector(
                    '[' + attr + '="active"]'
                  );
                  if (stale) stale.removeAttribute(attr);
                  let current = node;
                  while (current) {
                    const rect = current.getBoundingClientRect();
                    if (rect.width >= 300 && rect.height >= 160 && rect.height <= 950) {
                      current.setAttribute(attr, 'active');
                      return true;
                    }
                    current = current.parentElement;
                  }
                  return false;
                }""",
                attr,
            )
        except Exception:
            return []
        if not marked:
            return []
        try:
            raw = self._report_frame().locator(f'[{attr}="active"]').first.evaluate(
                """(node) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const found = [];
                  for (const el of node.querySelectorAll('*')) {
                    if (el.childElementCount && el.tagName.toLowerCase() !== 'text') continue;
                    const text = plain(el.textContent || el.getAttribute('aria-label') || '');
                    if (!text) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    found.push({
                      text,
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2,
                    });
                  }
                  return found;
                }"""
            )
        except Exception:
            raw = []
        finally:
            self._clear_marked(attr)
        return raw or []

    def _read_service_targets(self) -> list[dict[str, str]]:
        visual = self._service_visual_rows()
        if len(visual) >= 8:
            return visual
        grid = self._service_targets_grid()
        if grid is not None:

            def read_visible(current: Locator) -> list[dict[str, str]]:
                name_index = self._header_index(current, "יעד")
                if name_index < 0:
                    name_index = self._header_index(current, "שם")
                score_index = self._header_index(current, "ציון")
                rows = current.get_by_role("row")
                found: list[dict[str, str]] = []
                try:
                    count = rows.count()
                except Exception:
                    return found
                for index in range(count):
                    row = rows.nth(index)
                    try:
                        if row.get_by_role("columnheader").count() > 0:
                            continue
                        cells = row.get_by_role("gridcell")
                        texts = []
                        for cell_index in range(cells.count()):
                            raw = cells.nth(cell_index).inner_text(timeout=500) or ""
                            texts.append(_plain(raw.split("\n")[0]))
                        name = texts[name_index] if 0 <= name_index < len(texts) else ""
                        score = (
                            texts[score_index] if 0 <= score_index < len(texts) else ""
                        )
                        if not name:
                            for text in texts:
                                if text in _SKIP_CELL or not text:
                                    continue
                                if _HEBREW.search(text):
                                    name = text
                                elif re.search(r"\d", text) and not score:
                                    score = text
                        if not name:
                            continue
                        found.append({"name": name, "score": score})
                    except Exception:
                        continue
                return found

            rows = collect_virtualized_rows(
                grid,
                read_visible,
                lambda row: row.get("name", ""),
                timeout_ms=self.timeout,
            )
            if rows:
                return rows
        rows: list[dict[str, str]] = []
        hosts = [self._report_frame().locator("body")]
        hosts.extend(self._chart_candidates()[:3])
        for host in hosts:
            try:
                raw_rows = VisualTable(
                    self.page,
                    self._report_frame(),
                    timeout_ms=4000,
                ).read_rows(host, name="service_targets")
                mapped = self._map_service_rows(raw_rows)
            except Exception:
                mapped = []
            finally:
                try:
                    self.page.keyboard.press("Escape")
                except Exception:
                    pass
            if len(mapped) >= 5:
                return mapped
            if len(mapped) > len(rows):
                rows = mapped
        painted = self._service_targets_from_paint()
        if len(painted) >= 5:
            return painted
        located = self._service_targets_from_locators()
        if len(located) > len(rows):
            return located
        return rows or painted or located

    def _service_targets_from_locators(self) -> list[dict[str, str]]:
        """Pair visible Hebrew labels with scores across report frames."""
        skip = self._chart_skip()
        items: list[dict] = []
        best: list[dict[str, str]] = []
        pair_re = re.compile(
            r"[\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]{1,40}?\s+"
            r"-?\d+(?:[.,]\d+)?"
        )

        def absorb(root, locator: Locator, limit: int) -> None:
            try:
                count = min(locator.count(), limit)
            except Exception:
                return
            for index in range(count):
                node = locator.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    box = node.bounding_box()
                    text = _plain(node.inner_text(timeout=600) or "")
                except Exception:
                    continue
                line = text.split("\n")[0]
                if (
                    not box
                    or not line
                    or _fold_quotes(line) in skip
                    or len(line) > 42
                    or len(line.split()) > 5
                ):
                    continue
                items.append(
                    {
                        "text": line,
                        "x": box["x"] + box["width"] / 2,
                        "y": box["y"] + box["height"] / 2,
                    }
                )

        frames: list = [self._report_frame()]
        for frame in self.page.frames:
            frames.append(frame)
        for frame in frames[:12]:
            try:
                blob = _plain(frame.locator("body").inner_text(timeout=1500) or "")
            except Exception:
                blob = ""
            if blob:
                parsed = self._pairs_from_chart_text(blob)
                if len(parsed) > len(best):
                    best = parsed
            absorb(
                frame,
                frame.get_by_text(pair_re),
                40,
            )
            absorb(
                frame,
                frame.get_by_text(
                    re.compile(r"^[\u0590-\u05FF][\u0590-\u05FF\s,\"״'\-]{1,40}$")
                ),
                40,
            )
            absorb(
                frame,
                frame.get_by_text(re.compile(r"^-?\d{1,3}(?:[.,]\d{1,2})?$")),
                40,
            )
        for group in self._painted_chart_groups():
            for item in group:
                line = _plain(item.get("text"))
                if not line or _fold_quotes(line) in skip or len(line) > 42:
                    continue
                items.append(
                    {
                        "text": line.split("\n")[0],
                        "x": float(item.get("x") or 0),
                        "y": float(item.get("y") or 0),
                    }
                )
        paired = [
            {
                "name": self._trim_service_name(row["name"]),
                "score": row["score"],
            }
            for row in self._pair_paint_by_row(items)
        ]
        paired = [row for row in paired if row["name"]]
        cleaned = []
        seen: set[str] = set()
        for row in best:
            name = self._trim_service_name(row["name"])
            folded = _fold_quotes(name)
            if not name or folded in seen or "  " in name:
                continue
            seen.add(folded)
            cleaned.append({"name": name, "score": row["score"]})
        if len(paired) >= 5:
            return paired
        if len(cleaned) > len(paired):
            return cleaned
        return paired

    def _trim_service_name(self, name: str) -> str:
        """Drop chart/page headings that inner-text glued onto a service name."""
        text = _plain(name)
        for label in sorted(self._chart_skip(), key=len, reverse=True):
            if not label:
                continue
            text = re.sub(re.sub(r"\s+", r"\\s+", re.escape(label)), " ", text)
        text = re.sub(r"\s+", " ", text).strip(" -|,")
        words = text.split()
        if len(words) > 5:
            text = " ".join(words[-2:])
        return text

    def _aria_blob(self, host: Locator) -> str:
        """aria-label text on this visual, including zero-size access nodes."""
        try:
            labels = host.evaluate(
                """(root) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const found = [];
                  for (const el of [root, ...root.querySelectorAll('*')]) {
                    const text = plain(
                      (el.getAttribute && el.getAttribute('aria-label'))
                      || (el.getAttribute && el.getAttribute('title'))
                      || ''
                    );
                    if (text) found.push(text);
                  }
                  return found.join('\\n');
                }"""
            )
        except Exception:
            return ""
        return _plain(labels)

    def _service_targets_from_aria(self) -> list[dict[str, str]]:
        """Bar values exposed on img/visual aria-labels, including nested frames."""
        best: list[dict[str, str]] = []
        for frame in self.page.frames:
            try:
                blobs = frame.locator("body").evaluate(
                    """(root) => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                        .replace(/\\s+/g, ' ')
                        .trim();
                      const found = [];
                      for (const el of root.querySelectorAll('*')) {
                        const text = plain(
                          el.getAttribute('aria-label')
                          || el.getAttribute('title')
                          || ''
                        );
                        if (text.length > 8) found.push(text);
                      }
                      return found;
                    }"""
                )
            except Exception:
                continue
            for blob in blobs or []:
                rows = self._pairs_from_chart_text(str(blob))
                if len(rows) > len(best):
                    best = rows
        return best

    def _service_chart_heading(self) -> Locator | None:
        """Service-targets title, skipping a bar-chart column header."""
        frame = self._report_frame()
        for label in _SCREEN_2_SECTION_LABELS["service_targets"]:
            for variant in _quote_spellings(label):
                nodes = frame.get_by_text(variant, exact=False)
                try:
                    count = min(nodes.count(), 16)
                except Exception:
                    continue
                for index in range(count):
                    node = nodes.nth(index)
                    try:
                        if not node.is_visible():
                            continue
                        if (node.get_attribute("role") or "") == "columnheader":
                            continue
                    except Exception:
                        continue
                    return node
        return self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])

    def _nested_frame_text(self, host: Locator) -> str:
        """Visible text of iframes mounted inside this visual."""
        chunks: list[str] = []
        for frame in self.page.frames:
            try:
                element = frame.frame_element()
                inside = host.evaluate(
                    "(node, nested) => Boolean(nested && node.contains(nested))",
                    element,
                )
            except Exception:
                continue
            if not inside:
                continue
            try:
                chunks.append(_plain(frame.locator("body").inner_text(timeout=2000) or ""))
            except Exception:
                continue
        return "\n".join(chunk for chunk in chunks if chunk)

    def _trends_heading(self) -> Locator | None:
        """Trends heading when it is not the service-targets bar visual."""
        trends = self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["data"])
        if trends is None:
            return None
        services = self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])
        if services is None:
            return trends
        marked = False
        try:
            services.evaluate(
                """node => {
                  let current = node;
                  while (current) {
                    const cls = (current.className && current.className.toString)
                      ? current.className.toString() : '';
                    if (cls.includes('visualContainer')) {
                      current.setAttribute('data-authorities-s2-svc-ref', '1');
                      return;
                    }
                    current = current.parentElement;
                  }
                  node.setAttribute('data-authorities-s2-svc-ref', '1');
                }"""
            )
            marked = True
            same = trends.evaluate(
                """(node) => {
                  const hostOf = (el) => {
                    let current = el;
                    while (current) {
                      const cls = (current.className && current.className.toString)
                        ? current.className.toString() : '';
                      if (cls.includes('visualContainer')) return current;
                      current = current.parentElement;
                    }
                    return null;
                  };
                  const other = node.ownerDocument.querySelector(
                    '[data-authorities-s2-svc-ref="1"]'
                  );
                  return !!other && hostOf(node) === hostOf(other);
                }"""
            )
        except Exception:
            same = False
        finally:
            if marked:
                try:
                    self._report_frame().locator(
                        '[data-authorities-s2-svc-ref="1"]'
                    ).first.evaluate(
                        "node => node.removeAttribute('data-authorities-s2-svc-ref')"
                    )
                except Exception:
                    pass
        if same:
            return None
        return trends

    def _chart_host(self, node: Locator, attr: str) -> Locator | None:
        """Mark a visual body large enough to right-click, then return it."""
        try:
            found = node.evaluate(
                """(node, attr) => {
                  const stale = node.ownerDocument.querySelector(
                    '[' + attr + '="active"]'
                  );
                  if (stale) stale.removeAttribute(attr);
                  const plotOf = (host) => {
                    for (const child of host.querySelectorAll('svg, canvas')) {
                      const box = child.getBoundingClientRect();
                      if (box.width >= 120 && box.height >= 80) return child;
                    }
                    return null;
                  };
                  const usable = (host) => {
                    const rect = host.getBoundingClientRect();
                    if (rect.width < 220 || rect.width > 1100) return false;
                    if (rect.height < 140 || rect.height > 720) return false;
                    return !!plotOf(host);
                  };
                  const mark = (host) => {
                    host.setAttribute(attr, 'active');
                  };
                  let current = node;
                  for (let depth = 0; depth < 14 && current; depth += 1) {
                    if (usable(current)) {
                      mark(current);
                      return true;
                    }
                    current = current.parentElement;
                  }
                  const hb = node.getBoundingClientRect();
                  let best = null;
                  let bestArea = 0;
                  for (const el of node.ownerDocument.querySelectorAll('*')) {
                    if (!usable(el)) continue;
                    const rect = el.getBoundingClientRect();
                    const overlapX = Math.min(hb.right, rect.right)
                      - Math.max(hb.left, rect.left);
                    if (overlapX < 40) continue;
                    const area = rect.width * rect.height;
                    if (area <= bestArea) continue;
                    bestArea = area;
                    best = el;
                  }
                  if (!best) return false;
                  mark(best);
                  return true;
                }""",
                attr,
            )
        except Exception:
            return None
        if not found:
            return None
        return self._report_frame().locator(f'[{attr}="active"]').first

    def _largest_plot(self, attr: str) -> Locator | None:
        """Largest on-screen plot that is a visual, not the whole report canvas."""
        try:
            found = self._report_frame().locator("body").evaluate(
                """(root, attr) => {
                  const stale = root.querySelector('[' + attr + '="active"]');
                  if (stale) stale.removeAttribute(attr);
                  const plotOf = (host) => {
                    for (const child of host.querySelectorAll('svg, canvas')) {
                      const box = child.getBoundingClientRect();
                      if (box.width >= 120 && box.height >= 80) return child;
                    }
                    return null;
                  };
                  let best = null;
                  let bestArea = 0;
                  for (const el of root.querySelectorAll('[class*="visualContainer"]')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 220 || rect.width > 1100) continue;
                    if (rect.height < 140 || rect.height > 720) continue;
                    if (!plotOf(el)) continue;
                    const area = rect.width * rect.height;
                    if (area <= bestArea) continue;
                    bestArea = area;
                    best = el;
                  }
                  if (!best) return false;
                  best.setAttribute(attr, 'active');
                  return true;
                }""",
                attr,
            )
        except Exception:
            return None
        if not found:
            return None
        return self._report_frame().locator(f'[{attr}="active"]').first

    def _chart_candidates(self) -> list[Locator]:
        """Sized visual containers, largest first, for Show-as-a-table."""
        frame = self._report_frame()
        nodes = frame.locator("[class*='visualContainer']")
        found: list[tuple[float, Locator]] = []
        try:
            count = min(nodes.count(), 24)
        except Exception:
            return []
        for index in range(count):
            node = nodes.nth(index)
            try:
                if not node.is_visible():
                    continue
                box = node.bounding_box()
            except Exception:
                continue
            if box is None:
                continue
            if box["width"] < 220 or box["width"] > 1100:
                continue
            if box["height"] < 140 or box["height"] > 720:
                continue
            found.append((box["width"] * box["height"], node))
        found.sort(key=lambda item: item[0], reverse=True)
        return [node for _area, node in found]

    def _open_tab_chart(self) -> Locator:
        """Lowest visual in the open bottom tab that is not already a data grid.

        The alerts chart is a bar visual, not an ``svg`` the report frame
        can see, and it is wider than the Show-as-a-table candidate cap.
        A container that already holds a grid is the compliance table or
        the daily trend, not that chart.
        """
        frame = self._report_frame()
        nodes = frame.locator("[class*='visualContainer']")
        best: Locator | None = None
        best_y = -1.0
        try:
            count = min(nodes.count(), 40)
        except Exception:
            count = 0
        for index in range(count):
            node = nodes.nth(index)
            try:
                if not node.is_visible():
                    continue
                box = node.bounding_box()
            except Exception:
                continue
            if box is None or box["width"] < 280 or box["height"] < 160:
                continue
            grids = node.locator("[role='grid'], [role='table'], [role='treegrid']")
            try:
                grid_count = min(grids.count(), 6)
            except Exception:
                grid_count = 0
            has_grid = False
            for grid_index in range(grid_count):
                grid = grids.nth(grid_index)
                try:
                    if grid.is_visible():
                        has_grid = True
                        break
                except Exception:
                    continue
            if has_grid:
                continue
            if box["y"] > best_y:
                best_y = box["y"]
                best = node
        if best is None:
            raise AssertionError("alerts chart was not visible")
        return best

    def _map_trend_rows(self, raw_rows: list[dict]) -> list[dict]:
        """Turn Show-as-a-table dicts into ``{date, scores}`` rows."""
        if not raw_rows:
            return []
        first = raw_rows[0] if isinstance(raw_rows[0], dict) else {}
        headers = [_plain(header) for header in first.keys()]
        date_headers = [header for header in headers if _DATE_CELL.search(header)]
        if len(date_headers) >= 2:
            by_date: dict[str, dict[str, str]] = {}
            for raw in raw_rows:
                if not isinstance(raw, dict):
                    continue
                category = ""
                pending: list[tuple[str, str]] = []
                for header, value in raw.items():
                    label = _plain(header)
                    cell = _plain(str(value))
                    date_match = _DATE_CELL.search(label)
                    if date_match:
                        pending.append((date_match.group(0), cell))
                    elif (
                        not category
                        and cell
                        and not re.search(r"\d", cell.replace(".", ""))
                    ):
                        category = cell
                if not category:
                    continue
                for date, score in pending:
                    by_date.setdefault(date, {})[category] = score
            return [
                {"date": date, "scores": scores} for date, scores in by_date.items()
            ]
        parsed: list[dict] = []
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            date = ""
            scores: dict[str, str] = {}
            for header, value in raw.items():
                label = _plain(header)
                cell = _plain(str(value))
                date_match = _DATE_CELL.search(cell)
                if date_match and not date:
                    date = date_match.group(0)
                    continue
                if label and cell:
                    scores[label] = cell
            if date:
                parsed.append({"date": date, "scores": scores})
        return parsed

    def _read_grade_trends(self) -> list[dict]:
        heading = self._trends_heading()
        if heading is None:
            return []
        host = self._chart_host(heading, "data-authorities-s2-trend")
        if host is None:
            return []
        try:
            raw_rows = VisualTable(
                self.page,
                self._report_frame(),
                timeout_ms=self.timeout,
            ).read_rows(host, name="grade_trends")
        finally:
            try:
                host.evaluate(
                    "node => node.removeAttribute('data-authorities-s2-trend')"
                )
            except Exception:
                pass
        return self._map_trend_rows(raw_rows)

    def _view_label_visible(self, pattern: str) -> bool:
        """True when this text is showing inside the report."""
        nodes = self._report_frame().get_by_text(re.compile(pattern))
        try:
            count = min(nodes.count(), 6)
        except Exception:
            return False
        for index in range(count):
            try:
                if nodes.nth(index).is_visible():
                    return True
            except Exception:
                continue
        return False

    def _open_screen_2_view(
        self, label: str, *, ready: Callable[[], bool] | None = None
    ) -> None:
        """Show one visual tab on Screen 2. A selected tab is left as it is."""
        frame = self._report_frame()
        candidates: list[Locator] = []
        for variant in _quote_spellings(label):
            candidates.extend(
                (
                    frame.get_by_role("tab", name=variant, exact=True),
                    frame.get_by_role("button", name=variant, exact=True),
                    frame.get_by_role("option", name=variant, exact=True),
                    frame.locator(
                        "[class*='slicerItem'], [class*='slicerText'], [role='tab']"
                    ).filter(has_text=variant),
                    frame.get_by_text(variant, exact=True),
                )
            )
        for candidate in candidates:
            try:
                count = min(candidate.count(), 4)
            except Exception:
                continue
            for index in range(count):
                target = candidate.nth(index)
                try:
                    if not target.is_visible():
                        continue
                    selected = (
                        target.get_attribute("aria-selected")
                        or target.get_attribute("aria-pressed")
                        or ""
                    ).lower()
                    if selected == "true" and (ready is None or ready()):
                        return
                    target.click(timeout=5000)
                    try:
                        self.wait_for_screen_2_idle()
                    except Exception:
                        pass
                    if ready is None or ready():
                        return
                except Exception:
                    continue

    def _final_grade_node(self) -> Locator | None:
        """The final-grade tab, without opening it."""
        return self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["final_grade_trend"])

    def _district_score_grid(self) -> Locator | None:
        """Visible grid whose headers include a district and a final score."""
        frame = self._report_frame()
        grids = frame.get_by_role("grid")
        try:
            count = grids.count()
        except Exception:
            return None
        for index in range(count):
            grid = grids.nth(index)
            try:
                if not grid.is_visible():
                    continue
            except Exception:
                continue
            if (
                self._header_index(grid, "מחוז") >= 0
                and self._header_index(grid, "ציון סופי") >= 0
            ):
                return grid
        return None

    def _district_table_node(self) -> Locator | None:
        """The district-table tab, without opening it."""
        return self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["table_data"])

    def _selection_facts(self, host: Locator) -> dict:
        """Chart geometry used to find one selected category. Never raises."""
        try:
            facts = host.evaluate(
                """(node) => {
                  try {
                    const plain = (value) => (value || '')
                      .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                      .replace(/\\s+/g, ' ')
                      .trim();
                    const dedupe = (text) => {
                      if (text.length >= 2 && text.length % 2 === 0) {
                        const half = text.slice(0, text.length / 2);
                        if (half === text.slice(text.length / 2)) return half;
                      }
                      return text;
                    };
                    const dateIn = (value) => {
                      const matched = dedupe(plain(value)).match(
                        /\\d{1,2}\\/\\d{1,2}\\/\\d{2,4}/
                      );
                      return matched ? matched[0] : '';
                    };
                    const doc = node.ownerDocument;
                    const hostRect = node.getBoundingClientRect();
                    const axis = [];
                    const seenDates = new Set();
                    for (const el of node.querySelectorAll('text, tspan')) {
                      const date = dateIn(el.textContent || '');
                      if (!date || seenDates.has(date)) continue;
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 2 || rect.height < 2) continue;
                      seenDates.add(date);
                      const style = doc.defaultView.getComputedStyle(el);
                      axis.push({
                        date,
                        x: rect.left + rect.width / 2,
                        weight: style.fontWeight || '',
                        fill: String(el.getAttribute('fill') || style.fill || '').slice(0, 32)
                      });
                    }
                    axis.sort((a, b) => a.x - b.x);
                    const aria = [];
                    for (const el of doc.querySelectorAll(
                      '[aria-selected="true"], [aria-current="true"]'
                    )) {
                      const label = plain(
                        el.getAttribute('aria-label') || el.textContent || ''
                      ).slice(0, 80);
                      const date = dateIn(label);
                      if (!date) continue;
                      aria.push(date);
                      if (aria.length >= 12) break;
                    }
                    const lines = [];
                    for (const el of node.querySelectorAll('line, rect, path')) {
                      const rect = el.getBoundingClientRect();
                      if (rect.height < 36 || rect.width > 8) continue;
                      const x = rect.left + rect.width / 2;
                      if (x < hostRect.left + 24) continue;
                      lines.push({
                        x,
                        h: Math.round(rect.height),
                        w: Math.round(rect.width * 10) / 10
                      });
                      if (lines.length >= 8) break;
                    }
                    const tooltips = [];
                    for (const el of doc.querySelectorAll(
                      '[role="tooltip"], .tooltip, .callout'
                    )) {
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 4 || rect.height < 4) continue;
                      const text = plain(el.innerText || el.textContent || '').slice(0, 120);
                      if (!dateIn(text)) continue;
                      tooltips.push(text);
                      if (tooltips.length >= 4) break;
                    }
                    const markers = [];
                    for (const el of node.querySelectorAll('circle')) {
                      const rect = el.getBoundingClientRect();
                      if (rect.width < 2 || rect.height < 2) continue;
                      const opacity = Number(
                        el.getAttribute('fill-opacity')
                        || el.getAttribute('opacity')
                        || 1
                      );
                      markers.push({
                        x: rect.left + rect.width / 2,
                        r: Number(el.getAttribute('r') || 0),
                        opacity,
                        cls: String(el.getAttribute('class') || '').slice(0, 48)
                      });
                      if (markers.length >= 48) break;
                    }
                    markers.sort((a, b) => a.x - b.x);
                    return {
                      aria,
                      axis: axis.slice(0, 24).map((item) => ({
                        date: item.date,
                        x: Math.round(item.x),
                        weight: item.weight,
                        fill: item.fill
                      })),
                      lines: lines.map((item) => ({
                        x: Math.round(item.x),
                        h: item.h,
                        w: item.w
                      })),
                      tooltips,
                      markers: markers.map((item) => ({
                        x: Math.round(item.x),
                        r: item.r,
                        opacity: item.opacity,
                        cls: item.cls
                      }))
                    };
                  } catch (err) {
                    return { error: String(err) };
                  }
                }"""
            )
        except Exception as exc:
            return {"error": str(exc)}
        return facts if isinstance(facts, dict) else {}

    def _selected_point_date(self, host: Locator) -> str:
        """Date of the selected or emphasized point, read before Show-as-a-table."""
        return _choose_selected_date(self._selection_facts(host))

    def _clear_marked(self, attr: str) -> None:
        """Drop a host mark left for Show-as-a-table."""
        try:
            self._report_frame().locator(f'[{attr}="active"]').first.evaluate(
                "(node, name) => node.removeAttribute(name)",
                attr,
            )
        except Exception:
            pass

    def _mark_table_host(self, node: Locator, attr: str) -> Locator | None:
        """Mark a visual container that may be a table rather than a plot."""
        try:
            found = node.evaluate(
                """(node, attr) => {
                  const stale = node.ownerDocument.querySelector(
                    '[' + attr + '="active"]'
                  );
                  if (stale) stale.removeAttribute(attr);
                  let current = node;
                  for (let depth = 0; depth < 14 && current; depth += 1) {
                    const cls = (current.className && current.className.toString)
                      ? current.className.toString() : '';
                    const rect = current.getBoundingClientRect();
                    if (cls.includes('visualContainer') && rect.width >= 180 && rect.height >= 80) {
                      current.setAttribute(attr, 'active');
                      return true;
                    }
                    current = current.parentElement;
                  }
                  return false;
                }""",
                attr,
            )
        except Exception:
            return None
        if not found:
            return None
        return self._report_frame().locator(f'[{attr}="active"]').first

    def _read_marked_table(self, node: Locator, attr: str, name: str) -> list[dict]:
        """Show-as-a-table for this visual's own container. Empty when it has no menu."""
        try:
            node.scroll_into_view_if_needed(timeout=self.timeout)
        except Exception:
            pass
        host = self._mark_table_host(node, attr)
        if host is None:
            return []
        try:
            return VisualTable(
                self.page,
                self._report_frame(),
                timeout_ms=self.timeout,
            ).read_rows(host, name=name)
        except Exception:
            return []
        finally:
            self._clear_marked(attr)

    def _read_district_grid(self, grid: Locator) -> list[dict]:
        """Header-keyed rows from a district score grid."""

        def read_visible(current: Locator) -> list[dict]:
            # textContent keeps columns that are clipped or wrapped onto two
            # lines ("קבלת" / "החלטות"). inner_text drops those.
            try:
                snapshot = current.evaluate(
                    """(grid) => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                        .replace(/\\s+/g, ' ')
                        .trim();
                      const lines = (value) => (value || '')
                        .split(/\\n+/)
                        .map(plain)
                        .filter(Boolean);
                      const headers = [...grid.querySelectorAll('[role="columnheader"]')]
                        .map((el) => lines(el.textContent).join(' '));
                      const body = [];
                      for (const row of grid.querySelectorAll('[role="row"]')) {
                        if (row.querySelector('[role="columnheader"]')) continue;
                        const head = [...row.querySelectorAll('[role="rowheader"]')]
                          .map((el) => lines(el.textContent).join(' '))
                          .filter(Boolean);
                        const cells = [
                          ...row.querySelectorAll('[role="gridcell"], [role="cell"]')
                        ].map((el) => lines(el.textContent)[0] || '');
                        body.push({head, cells});
                      }
                      return {headers, body};
                    }"""
                )
            except Exception:
                return []
            if not isinstance(snapshot, dict):
                return []
            labels = [_plain(item) for item in (snapshot.get("headers") or [])]
            found: list[dict] = []
            for item in snapshot.get("body") or []:
                if not isinstance(item, dict):
                    continue
                row_heads = [
                    _plain(part) for part in (item.get("head") or []) if _plain(part)
                ]
                texts = [_plain(part) for part in (item.get("cells") or [])]
                # The district name is a row header. Its column header stays
                # pinned, so value cells line up with the headers after it.
                district = next((part for part in row_heads if "מחוז" in part), "")
                value_labels = labels
                if (
                    district
                    and labels
                    and "מחוז" in labels[0]
                    and (not texts or "מחוז" not in texts[0])
                ):
                    value_labels = labels[1:]
                paired: dict[str, str] = {}
                if district:
                    paired["מחוז"] = district
                for cell_index, text in enumerate(texts):
                    if not text or cell_index >= len(value_labels):
                        continue
                    label = value_labels[cell_index]
                    if not label:
                        continue
                    if "מחוז" in label and "מחוז" not in paired:
                        paired["מחוז"] = text
                        continue
                    paired[label] = text
                found.extend(_map_district_rows([paired]))
            return found

        collected = collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: row.get("מחוז", ""),
            timeout_ms=self.timeout,
        )
        found: dict[str, dict] = {}

        def absorb(batch: list) -> None:
            for row in batch:
                key = _plain(row.get("מחוז", ""))
                if not key:
                    continue
                current = found.setdefault(key, {})
                for name, value in row.items():
                    text = _plain(value)
                    if text and not _plain(current.get(name, "")):
                        current[name] = text

        absorb(collected)
        # Columns past the fold stay out of the first viewport. A real wheel
        # event is what this matrix scrolls on.
        try:
            box = grid.bounding_box()
        except Exception:
            box = None
        if box and box["width"] > 40:
            try:
                self.page.mouse.move(
                    box["x"] + box["width"] * 0.55,
                    box["y"] + min(70, box["height"] * 0.35),
                )
            except Exception:
                box = None
        if box:
            for delta in (480, -480):
                for _ in range(8):
                    try:
                        self.page.mouse.wheel(delta, 0)
                    except Exception:
                        break
                    try:
                        grid.evaluate(
                            "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
                        )
                    except Exception:
                        pass
                    absorb(read_visible(grid))
        return list(found.values()) or collected

    def _final_grade_ready(self) -> bool:
        """True once a large visual shows the authority-score dates."""
        nodes = self._report_frame().locator("visual-modern")
        try:
            count = min(nodes.count(), 30)
        except Exception:
            return False
        for index in range(count):
            node = nodes.nth(index)
            try:
                box = node.bounding_box()
                if box is None or box["width"] < 300 or box["height"] < 150:
                    continue
                text = node.inner_text(timeout=1000) or ""
            except Exception:
                continue
            if "ללא ציון" in text or re.search(r"\d{1,2}/\d{1,2}/2025", text):
                return True
        return False

    def select_sub_tab(self, tab_name: str) -> None:
        """Open one Screen 2 sub-tab and wait until its visual is showing."""
        if tab_name not in _SCREEN_2_SUB_TABS:
            known = ", ".join(_SCREEN_2_SUB_TABS)
            raise AssertionError(
                f"Screen 2 sub-tab {tab_name!r} is not one of: {known}"
            )
        try:
            self.page.keyboard.press("Escape")
        except Exception:
            pass
        self._leave_show_as_table()
        if self._locator_visible(self._sub_tab_signal(tab_name)):
            self.wait_for_screen_2_idle()
            return
        control = self._mark_sub_tab(tab_name)
        if control is None:
            raise AssertionError(f"Screen 2 sub-tab {tab_name!r} was not visible")
        try:
            try:
                control.scroll_into_view_if_needed(timeout=self.timeout)
            except Exception:
                pass
            control.click(force=True, timeout=self.timeout)
        finally:
            self._clear_sub_tab_mark()
        try:
            self.wait_for_screen_2_idle()
        except Exception:
            pass
        self._wait_sub_tab_ready(tab_name)
        self.wait_for_screen_2_idle()

    def _wait_sub_tab_ready(self, tab_name: str) -> None:
        """Wait until this sub-tab's visual has a laid-out box.

        Power BI paints chart dates in hidden SVG titles, so a text locator
        stays hidden after the bookmark has already switched.
        """
        iframe = self.page.locator("main iframe").or_(self.page.locator("iframe")).first
        try:
            handle = iframe.element_handle(timeout=self.timeout)
            frame = handle.content_frame() if handle is not None else None
        except Exception as exc:
            raise AssertionError("Screen 2 report frame is not available") from exc
        if frame is None:
            raise AssertionError("Screen 2 report frame is not available")
        try:
            frame.wait_for_function(
                """(tabName) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const shown = (el) => {
                    const style = window.getComputedStyle(el);
                    if (style.display === 'none' || style.visibility === 'hidden') return false;
                    if (Number(style.opacity) === 0) return false;
                    const rect = el.getBoundingClientRect();
                    return rect.width >= 8 && rect.height >= 8;
                  };
                  if (tabName === 'מגמת ציון סופי') {
                    for (const svg of document.querySelectorAll('svg, canvas')) {
                      if (!shown(svg)) continue;
                      const rect = svg.getBoundingClientRect();
                      if (rect.width < 400 || rect.height < 160) continue;
                      const text = svg.textContent || '';
                      if (!/2025/.test(text) && !text.includes('ללא ציון')) continue;
                      const hit = document.elementFromPoint(
                        rect.left + rect.width / 2,
                        rect.top + rect.height * 0.45
                      );
                      if (!hit || (hit !== svg && !svg.contains(hit) && !hit.contains(svg))) continue;
                      return true;
                    }
                    return false;
                  }
                  if (tabName === 'טבלת ציונים') {
                    for (const el of document.querySelectorAll('[role="columnheader"], [role="grid"]')) {
                      if (!shown(el)) continue;
                      const text = plain(el.innerText || el.textContent || '');
                      if (text.includes('English_Date')) continue;
                      if (
                        text.includes('ציון סופי')
                        || (text.includes('מחוז') && text.includes('ציון'))
                      ) return true;
                    }
                    return false;
                  }
                  if (tabName === 'מגמות ציונים') {
                    for (const el of document.querySelectorAll('[role="document"], span, div')) {
                      if (!shown(el)) continue;
                      if (plain(el.textContent || '') === 'מגמת ציון מחוזי') return true;
                    }
                    return false;
                  }
                  for (const el of document.querySelectorAll('span, div, p')) {
                    if (!shown(el)) continue;
                    if (plain(el.textContent || '') === 'כוח אדם') return true;
                  }
                  return false;
                }""",
                arg=tab_name,
                timeout=max(self.timeout, 30_000),
            )
        except Exception as exc:
            raise AssertionError(
                f"Screen 2 sub-tab {tab_name!r} did not activate"
            ) from exc

    def _sub_tab_signal(self, tab_name: str) -> Locator:
        """Pressed tab control, or the visual that only that tab paints."""
        frame = self._report_frame()
        named = (
            frame.get_by_role("button", name=tab_name, exact=True)
            .or_(frame.get_by_role("tab", name=tab_name, exact=True))
            .or_(frame.get_by_role("option", name=tab_name, exact=True))
        )
        pressed = named.and_(
            frame.locator("[aria-pressed='true'], [aria-selected='true']")
        )
        return pressed.or_(self._sub_tab_content(tab_name))

    def _sub_tab_content(self, tab_name: str) -> Locator:
        """Leaf text or header that belongs to this sub-tab's visual."""
        frame = self._report_frame()
        if tab_name == "יעדי השירות":
            return frame.get_by_text("כוח אדם", exact=True).filter(visible=True)
        if tab_name == "מגמת ציון סופי":
            # Axis labels are visible text. SVG <title> nodes carry the same
            # date but stay hidden, so the wait must ignore them.
            return frame.get_by_text(re.compile(r"\d{2}/\d{2}/2025")).filter(
                visible=True
            )
        if tab_name == "מגמות ציונים":
            return frame.get_by_text("מגמת ציון מחוזי", exact=False).filter(
                visible=True
            )
        return frame.get_by_role(
            "columnheader", name=re.compile(r"ציון סופי")
        ).filter(visible=True)

    def _mark_sub_tab(self, tab_name: str) -> Locator | None:
        """Mark the tab-strip label, not a chart title that reuses the same words."""
        frame = self._report_frame()
        try:
            found = frame.locator("body").evaluate(
                """(root, payload) => {
                  const attr = payload.attr;
                  const wanted = payload.wanted;
                  const names = payload.names;
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const fold = (value) => {
                    const text = plain(value);
                    if (text.length >= 4 && text.length % 2 === 0) {
                      const half = text.slice(0, text.length / 2);
                      if (half === text.slice(text.length / 2)) return half;
                    }
                    return text;
                  };
                  const stale = root.querySelector('[' + attr + '="1"]');
                  if (stale) stale.removeAttribute(attr);
                  const labels = [];
                  for (const el of root.querySelectorAll('span, div, button, a, p')) {
                    const label = fold(el.innerText || el.textContent || '');
                    if (!names.includes(label)) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 8 || rect.height < 8 || rect.height > 72) continue;
                    labels.push({el, label, top: rect.top});
                  }
                  const clusters = [];
                  for (const item of labels) {
                    let cluster = null;
                    for (const candidate of clusters) {
                      if (Math.abs(candidate.top - item.top) < 18) {
                        cluster = candidate;
                        break;
                      }
                    }
                    if (!cluster) {
                      cluster = {top: item.top, items: []};
                      clusters.push(cluster);
                    }
                    cluster.items.push(item);
                  }
                  let strip = null;
                  for (const cluster of clusters) {
                    const distinct = new Set(cluster.items.map((item) => item.label));
                    if (distinct.size < 3) continue;
                    if (!strip || distinct.size > strip.size) {
                      strip = {size: distinct.size, items: cluster.items};
                    }
                  }
                  if (!strip) return false;
                  let chosen = null;
                  let chosenArea = Infinity;
                  for (const item of strip.items) {
                    if (item.label !== wanted) continue;
                    const rect = item.el.getBoundingClientRect();
                    const area = rect.width * rect.height;
                    if (area >= chosenArea) continue;
                    chosenArea = area;
                    chosen = item.el;
                  }
                  if (!chosen) return false;
                  chosen.setAttribute(attr, '1');
                  return true;
                }""",
                {
                    "attr": _SUB_TAB_MARK,
                    "wanted": tab_name,
                    "names": list(_SCREEN_2_SUB_TABS),
                },
            )
        except Exception:
            return None
        if not found:
            return None
        return frame.locator(f'[{_SUB_TAB_MARK}="1"]').first

    def _clear_sub_tab_mark(self) -> None:
        """Drop the tab-strip mark after the click."""
        try:
            self._report_frame().locator(f'[{_SUB_TAB_MARK}="1"]').first.evaluate(
                "(node, name) => node.removeAttribute(name)",
                _SUB_TAB_MARK,
            )
        except Exception:
            pass

    def _mark_screen2_visual(self, attr: str, kind: str) -> Locator | None:
        """Mark the open sub-tab's chart or matrix, never the tab strip."""
        frame = self._report_frame()
        try:
            found = frame.locator("body").evaluate(
                """(root, payload) => {
                  const attr = payload.attr;
                  const kind = payload.kind;
                  const names = payload.names;
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const stale = root.querySelector('[' + attr + '="active"]');
                  if (stale) stale.removeAttribute(attr);
                  const tabHits = (el) => {
                    const text = plain(el.innerText || '');
                    let hits = 0;
                    for (const name of names) {
                      if (text.includes(name)) hits += 1;
                    }
                    return hits;
                  };
                  let best = null;
                  let bestScore = 0;
                  for (const el of root.querySelectorAll('[class*="visualContainer"]')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 280 || rect.height < 140) continue;
                    if (tabHits(el) >= 3) continue;
                    const text = plain(el.innerText || '');
                    let score = rect.width * rect.height;
                    if (kind === 'chart') {
                      if (rect.width < 400 || rect.height < 180) continue;
                      const plot = el.querySelector('svg, canvas');
                      if (!plot) continue;
                      if (/2025/.test(text) || text.includes('ללא ציון')) score += 1000000000;
                    } else if (el.querySelector('[role="grid"], [role="table"], [role="treegrid"]')) {
                      score += 1000000000;
                    }
                    if (score <= bestScore) continue;
                    bestScore = score;
                    best = el;
                  }
                  if (!best) return false;
                  best.setAttribute(attr, 'active');
                  return true;
                }""",
                {
                    "attr": attr,
                    "kind": kind,
                    "names": list(_SCREEN_2_SUB_TABS),
                },
            )
        except Exception:
            return None
        if not found:
            return None
        return frame.locator(f'[{attr}="active"]').first

    def _plot_target(self, visual: Locator) -> Locator:
        """Inner svg or canvas. The visual body is the fallback."""
        plots = visual.locator("svg, canvas")
        best: Locator | None = None
        best_area = 0.0
        try:
            count = min(plots.count(), 8)
        except Exception:
            count = 0
        for index in range(count):
            node = plots.nth(index)
            try:
                if not node.is_visible():
                    continue
                box = node.bounding_box()
            except Exception:
                continue
            if box is None or box["width"] < 80 or box["height"] < 48:
                continue
            area = box["width"] * box["height"]
            if area <= best_area:
                continue
            best_area = area
            best = node
        return best if best is not None else visual

    def _native_score_grid(self, visual: Locator) -> Locator | None:
        """A grid this visual already shows, so Show as a table is unnecessary."""
        for role in ("grid", "table", "treegrid"):
            nodes = visual.get_by_role(role)
            try:
                count = nodes.count()
            except Exception:
                continue
            for index in range(count):
                grid = nodes.nth(index)
                try:
                    if not grid.is_visible():
                        continue
                except Exception:
                    continue
                if self._header_index(grid, "מחוז") >= 0:
                    return grid
                headers = grid.get_by_role("columnheader")
                cells = grid.locator("[role='gridcell'], [role='cell'], td")
                try:
                    if headers.count() > 0 and cells.filter(visible=True).count() > 0:
                        return grid
                except Exception:
                    continue
        return None

    def _menu_items(self, labels: Sequence[str]) -> Locator:
        """Visible menu or button labels in the report frame and the outer page."""
        frame = self._report_frame()
        found: Locator | None = None
        for root in (frame, self.page):
            for label in labels:
                piece = root.get_by_role("menuitem", name=label, exact=True).or_(
                    root.get_by_role("button", name=label, exact=True)
                ).or_(root.get_by_text(label, exact=True))
                found = piece if found is None else found.or_(piece)
        if found is None:
            return frame.get_by_text("\u0000", exact=True)
        return found.filter(visible=True)

    def _read_plain_grid(self, grid: Locator) -> list[dict]:
        """Header-keyed rows. ``selected`` is kept when ARIA marks the row."""

        def read_visible(current: Locator) -> list[dict]:
            header_nodes = current.get_by_role("columnheader")
            headers: list[str] = []
            try:
                header_count = header_nodes.count()
            except Exception:
                header_count = 0
            for index in range(header_count):
                try:
                    raw = header_nodes.nth(index).inner_text(timeout=500) or ""
                except Exception:
                    raw = ""
                headers.append(_plain(raw.split("\n")[0]))
            rows = current.get_by_role("row")
            found: list[dict] = []
            try:
                count = rows.count()
            except Exception:
                return found
            for index in range(count):
                row = rows.nth(index)
                try:
                    if not row.is_visible():
                        continue
                    texts: list[str] = []
                    selected = (
                        row.get_attribute("aria-selected") or ""
                    ).lower() == "true"
                    for role in ("rowheader", "gridcell", "cell"):
                        nodes = row.get_by_role(role)
                        try:
                            cell_count = nodes.count()
                        except Exception:
                            cell_count = 0
                        for cell_index in range(cell_count):
                            cell = nodes.nth(cell_index)
                            raw = cell.inner_text(timeout=500) or ""
                            texts.append(_plain(raw.split("\n")[0]))
                            if not selected and (
                                cell.get_attribute("aria-selected") or ""
                            ).lower() == "true":
                                selected = True
                    if not texts or (headers and texts == headers):
                        continue
                    item: dict[str, str] = {}
                    for cell_index, text in enumerate(texts):
                        if headers and cell_index < len(headers) and headers[cell_index]:
                            key = headers[cell_index]
                        else:
                            key = str(cell_index)
                        if key in item:
                            key = f"{key}\x00{cell_index}"
                        item[key] = text
                    if selected:
                        item["selected"] = "true"
                    if any(item.values()):
                        found.append(item)
                except Exception:
                    continue
            return found

        return collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: "\x1f".join(str(value) for value in row.values()),
            timeout_ms=self.timeout,
        )

    def _back_button_pattern(self) -> re.Pattern[str]:
        """Hebrew and English labels for leaving Show as a table."""
        return re.compile(r"חזרה\s*לדוח|Back to report")

    def _export_search_roots(self) -> list:
        """Report iframe, then every other frame, then the host page."""
        roots: list = []
        content = None
        try:
            content = self._report_content_frame()
        except Exception:
            content = None
        if content is not None:
            roots.append(content)
        for frame in self.page.frames:
            if frame is content:
                continue
            roots.append(frame)
        roots.append(self.page)
        return roots

    def _back_label_text(self, raw: str) -> str:
        """Leave-control label with bidi marks and one leading < removed."""
        text = _plain(raw)
        if text.startswith("<"):
            text = text[1:].strip()
        return text

    def _compact_back_box(self) -> dict | None:
        """Smallest visible Back to report control, or None.

        A paragraph that merely contains the words is not the control.
        """
        pattern = self._back_button_pattern()
        best: tuple[float, dict] | None = None
        for root in self._export_search_roots():
            item = root.get_by_text(pattern)
            try:
                count = min(item.count(), 8)
            except Exception:
                continue
            for index in range(count):
                node = item.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    text = self._back_label_text(node.inner_text(timeout=200) or "")
                    if len(text) > 32 or pattern.search(text) is None:
                        continue
                    box = node.bounding_box()
                except Exception:
                    continue
                if box is None or box["width"] < 8 or box["height"] < 8:
                    continue
                if box["width"] > 360 or box["height"] > 48:
                    continue
                area = box["width"] * box["height"]
                if best is None or area < best[0]:
                    best = (area, box)
        if best is None:
            return None
        return best[1]

    def _back_control_script(self, *, present: bool, point: bool = False) -> str:
        """Document script that reports a compact Back to report control."""
        if point:
            found = "{ x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 }"
            missing = "null"
        elif present:
            found = "true"
            missing = "false"
        else:
            found = "false"
            missing = "true"
        return f"""() => {{
          const plain = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
            .replace(/^\\s*</, '')
            .replace(/\\s+/g, ' ')
            .trim();
          for (const el of document.querySelectorAll('button, a, span, div')) {{
            const text = plain(el.innerText || el.textContent || '');
            if (text.length > 32 || !/חזרה\\s*לדוח|Back to report/.test(text)) continue;
            const rect = el.getBoundingClientRect();
            if (rect.width < 8 || rect.height < 8) continue;
            if (rect.width > 360 || rect.height > 48) continue;
            return {found};
          }}
          return {missing};
        }}"""

    def _click_back_via_pointer(self) -> bool:
        """Pointer-click the smallest visible Back to report control."""
        box = self._compact_back_box()
        if box is None:
            return False
        try:
            self.page.mouse.click(
                box["x"] + box["width"] / 2,
                box["y"] + box["height"] / 2,
            )
            self._back_button_gone(timeout_ms=4000)
            return True
        except Exception:
            return False

    def _click_back_to_report(self) -> bool:
        """Click Back to report in whichever frame painted it.

        The label is often ``< חזרה לדוח``, so an exact accessible-name match
        misses the control. A DOM ``click()`` is ignored; the pointer click
        is the one Power BI handles.
        """
        if self._click_back_via_pointer():
            return True
        pattern = self._back_button_pattern()
        for root in self._export_search_roots():
            item = root.get_by_text(pattern)
            try:
                count = min(item.count(), 6)
            except Exception:
                continue
            for index in range(count):
                node = item.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    text = self._back_label_text(node.inner_text(timeout=200) or "")
                    if len(text) > 32 or pattern.search(text) is None:
                        continue
                    box = node.bounding_box()
                    if (
                        box is None
                        or box["width"] < 8
                        or box["height"] < 8
                        or box["width"] > 360
                        or box["height"] > 48
                    ):
                        continue
                    node.click(timeout=2000)
                    node.wait_for(state="hidden", timeout=2500)
                    return True
                except Exception:
                    continue
        script = self._back_control_script(present=True, point=True)
        for root in self._export_search_roots():
            try:
                point = root.evaluate(script)
            except Exception:
                continue
            if not point:
                continue
            origin_x = 0.0
            origin_y = 0.0
            if root is not self.page:
                try:
                    origin = root.frame_element().bounding_box()
                except Exception:
                    origin = None
                if not origin:
                    continue
                origin_x = origin["x"]
                origin_y = origin["y"]
            try:
                self.page.mouse.click(origin_x + point["x"], origin_y + point["y"])
                self._back_button_gone(timeout_ms=2500)
                return True
            except Exception:
                continue
        return False

    def _back_button_gone(self, timeout_ms: int | None = None) -> None:
        """Wait until no compact Back to report control remains in any frame."""
        limit = 4000 if timeout_ms is None else timeout_ms
        if self._compact_back_box() is None:
            return
        deadline = time.monotonic() + (limit / 1000)
        present = self._back_control_script(present=True)
        gone = self._back_control_script(present=False)
        while time.monotonic() < deadline:
            if self._compact_back_box() is None:
                return
            remaining = int((deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                break
            holder = None
            for root in self._export_search_roots():
                try:
                    if root.evaluate(present):
                        holder = root
                        break
                except Exception:
                    continue
            if holder is None:
                if self._compact_back_box() is None:
                    return
                break
            started = time.monotonic()
            try:
                holder.wait_for_function(gone, timeout=remaining)
            except Exception:
                break
            if self._compact_back_box() is None:
                return
            if time.monotonic() - started < 0.05:
                break
        if self._compact_back_box() is not None:
            raise AssertionError("compact Back to report control stayed visible")

    def _leave_show_as_table(self) -> None:
        """Close Show as a table when a previous visual left that view open."""
        if not self._click_back_to_report():
            return
        try:
            self._back_button_gone()
        except Exception:
            pass

    def _menu_blocks_back(self) -> bool:
        """True when a context menu is up and the export view is not open."""
        if self._compact_back_box() is not None:
            return False
        if self._export_grid_open():
            return False
        for root in self._export_search_roots():
            menu = root.locator("[role='menu']").filter(visible=True)
            try:
                if menu.count() > 0:
                    return True
            except Exception:
                continue
        return False

    def _dismiss_context_menu(self) -> None:
        """Close a leftover Power BI context menu without treating it as table view."""
        for _ in range(2):
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                return
            self.page.wait_for_timeout(150)

    def _hierarchy_only_menu(self) -> bool:
        """True when the open menu is drill commands and not Show as a table."""
        items = [item for item in self._open_menu_text() if item]
        if not items:
            return False
        pattern = self._show_table_pattern()
        if any(pattern.search(item) for item in items):
            return False
        return any("הרמה הבאה" in item for item in items)

    def _back_to_report(self, name: str) -> None:
        """Leave Show as a table so the next sub-tab can open.

        A missing control is a clean return when the export grid is already
        gone. The authority table is not that grid. A hierarchy menu left
        open after a missed Show as a table is dismissed and is not a
        table-view failure.
        """
        if self._hierarchy_only_menu():
            self._dismiss_context_menu()
        if self._compact_back_box() is None and not self._export_grid_open():
            return
        clicked = self._click_back_to_report()
        if not clicked and self._compact_back_visible(4000):
            clicked = self._click_back_to_report()
        if not clicked:
            if self._export_view_open():
                raise AssertionError(
                    f"{name}: 'חזרה לדוח' did not leave Show as a table "
                    f"(back_visible={self._compact_back_box() is not None}, "
                    f"export_grid={self._export_grid_open()})"
                )
            return
        try:
            self._back_button_gone(timeout_ms=4000)
        except Exception as exc:
            raise AssertionError(
                f"{name}: 'חזרה לדוח' stayed visible after Show as a table"
            ) from exc

    def _show_table_pattern(self) -> re.Pattern[str]:
        """Hebrew and English labels for Power BI's Show as a table command."""
        return re.compile(r"הצג\s*כ?\s*טבלה|Show as a table", re.IGNORECASE)

    def _click_show_table_in_any_frame(self) -> bool:
        """Click Show as a table in the report frame, the page, or a nested frame."""
        pattern = self._show_table_pattern()
        try:
            self._report_frame().get_by_text(pattern).filter(visible=True).first.wait_for(
                state="visible", timeout=800
            )
        except Exception:
            pass
        roots = list(self.page.frames) + [self.page]
        for frame in roots:
            item = frame.get_by_text(pattern).filter(visible=True)
            try:
                if item.count() == 0:
                    continue
                item.first.click(timeout=2000)
                return True
            except Exception:
                continue
        return False

    def _open_menu_text(self) -> list[str]:
        """Visible context-menu labels, for the error when Show as a table is missing."""
        frame = self._report_frame()
        nodes = frame.locator("[role='menu'] [role='menuitem'], [role='menuitem']")
        found: list[str] = []
        try:
            count = min(nodes.count(), 16)
        except Exception:
            return found
        for index in range(count):
            try:
                if not nodes.nth(index).is_visible():
                    continue
                found.append(_plain(nodes.nth(index).inner_text(timeout=300) or ""))
            except Exception:
                continue
        return found

    def _open_show_as_table(self, visual: Locator, name: str) -> None:
        """Right-click the visual, then choose Show as a table.

        The plot rectangle selects a point instead of opening a menu, so the
        header strip and the keyboard context menu are tried as well.
        """
        try:
            visual.scroll_into_view_if_needed(timeout=self.timeout)
        except Exception:
            pass
        box = visual.bounding_box()
        if box is None:
            raise AssertionError(f"{name}: chart plot has no box to right-click")
        try:
            hit = visual.evaluate(
                """(el) => {
                  const rect = el.getBoundingClientRect();
                  const x = rect.left + rect.width / 2;
                  const y = rect.top + rect.height * 0.7;
                  const node = document.elementFromPoint(x, y);
                  const cls = node && node.className ? String(node.className) : '';
                  return {
                    tag: node ? node.tagName : '',
                    cls: cls.slice(0, 80),
                    w: Math.round(rect.width),
                    h: Math.round(rect.height)
                  };
                }"""
            )
        except Exception:
            hit = {}
        gestures = (
            (box["x"] + box["width"] / 2, box["y"] + min(28, box["height"] * 0.08)),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.7),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.45),
        )
        for x, y in gestures:
            self.page.mouse.click(x, y, button="right")
            if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                return
            if self._hierarchy_only_menu():
                # The plot rectangle opened drill commands. Stop right-clicking it.
                self._dismiss_context_menu()
                break
            self._dismiss_context_menu()
        try:
            visual.click(
                position={
                    "x": max(8, box["width"] / 2),
                    "y": max(8, min(24, box["height"] * 0.08)),
                },
                force=True,
                timeout=3000,
            )
            self.page.keyboard.press("Shift+F10")
            if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                return
            self._dismiss_context_menu()
        except Exception:
            pass
        more = visual.get_by_role(
            "button", name=re.compile(r"אפשרויות|More options")
        )
        for x in (box["x"] + 18, box["x"] + box["width"] - 18):
            self.page.mouse.move(x, box["y"] + 14)
            try:
                if more.count() > 0:
                    more.first.click(force=True, timeout=2000)
                    if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                        return
                    if self._hierarchy_only_menu():
                        self._dismiss_context_menu()
            except Exception:
                pass
        try:
            host = visual.locator(_VISUAL_XPATH)
            target = host.first if host.count() > 0 else visual
            target.hover(timeout=2000)
            button = target.locator(
                "[class*='visualHeader'] button, [class*='vcHeader'] button, "
                "[class*='visualTitle'] button"
            ).filter(visible=True)
            if button.count() > 0:
                button.first.click(timeout=2000)
                if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                    return
                self._dismiss_context_menu()
        except Exception:
            pass
        try:
            self.page.mouse.move(box["x"] + 24, box["y"] + 12)
            point = visual.evaluate(
                """(el) => {
                  const root = el.closest('[class*="visualContainer"]') || el;
                  root.dispatchEvent(new MouseEvent('mouseover', {bubbles: true}));
                  const box = root.getBoundingClientRect();
                  const wanted = /אפשרויות|More options/i;
                  let best = null;
                  for (const button of document.querySelectorAll('button')) {
                    const label = button.getAttribute('aria-label') || button.innerText || '';
                    if (!wanted.test(label)) continue;
                    const rect = button.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4) continue;
                    const dist = Math.abs(rect.left - box.left) + Math.abs(rect.top - box.top);
                    if (best === null || dist < best.dist) {
                      best = {
                        dist,
                        x: rect.left + rect.width / 2,
                        y: rect.top + rect.height / 2
                      };
                    }
                  }
                  return best;
                }"""
            )
            if point:
                origin = self._report_frame().frame_element().bounding_box() or {
                    "x": 0,
                    "y": 0,
                }
                self.page.mouse.click(origin["x"] + point["x"], origin["y"] + point["y"])
                if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                    return
                self._dismiss_context_menu()
        except Exception:
            pass
        raise AssertionError(
            f"{name}: 'הצג כטבלה' was not in the context menu "
            f"(items={self._open_menu_text()}, hit={hit})"
        )

    def extract_visual_as_table(
        self,
        visual_locator_or_title: Locator | str,
        *,
        name: str = "visual",
        prefer_native: bool = True,
    ) -> list[dict]:
        """Read one Power BI visual as a table and return to the report.

        A visual that already shows a grid is parsed directly. A chart is
        right-clicked on its plot, then ``הצג כטבלה`` or ``הצג טבלה`` opens
        the data grid. ``חזרה לדוח`` always runs after that menu opens.
        """
        if isinstance(visual_locator_or_title, str):
            node = self._first_visible_phrase((visual_locator_or_title,))
            if node is None:
                raise AssertionError(
                    f"{name}: visual {visual_locator_or_title!r} was not visible"
                )
            visual = self._mark_table_host(node, "data-authorities-s2-extract") or node
        else:
            visual = visual_locator_or_title
        if prefer_native:
            native = self._native_score_grid(visual)
            if native is not None:
                rows = self._read_district_grid(native)
                if rows:
                    return rows
                plain = self._read_plain_grid(native)
                if plain:
                    return plain
        opened = False
        error: Exception | None = None
        rows: list[dict] = []
        try:
            self._open_show_as_table(visual, name)
            opened = True
            grid_cell = self._report_frame().locator(
                "[role='grid'] [role='gridcell'], [role='grid'] [role='cell'], "
                "[role='table'] td, table td"
            ).filter(visible=True)
            try:
                grid_cell.first.wait_for(state="visible", timeout=self.timeout)
            except Exception as exc:
                raise AssertionError(
                    f"{name}: Show as a table did not show a data grid"
                ) from exc
            grid = self._visible_export_grid()
            if grid is None:
                raise AssertionError(f"{name}: Show as a table grid was not visible")
            rows = self._read_plain_grid(grid)
        except Exception as exc:
            error = exc
            if not opened:
                try:
                    self.page.keyboard.press("Escape")
                except Exception:
                    pass
        finally:
            if opened:
                try:
                    self._back_to_report(name)
                except Exception as leave_exc:
                    if error is None and not rows:
                        error = leave_exc
                    else:
                        self._leave_show_as_table()
            if isinstance(visual_locator_or_title, str):
                self._clear_marked("data-authorities-s2-extract")
        if error is not None:
            if isinstance(error, AssertionError):
                raise error
            raise AssertionError(f"{name}: Show as a table failed ({error})") from error
        return rows

    def _visible_export_grid(self) -> Locator | None:
        """Visible grid or table that already has a data cell."""
        frame = self._report_frame()
        for root in (frame, self.page):
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                try:
                    count = nodes.count()
                except Exception:
                    continue
                for index in range(count):
                    candidate = nodes.nth(index)
                    try:
                        if not candidate.is_visible():
                            continue
                        cells = candidate.locator(
                            "[role='gridcell'], [role='cell'], td"
                        ).filter(visible=True)
                        if cells.count() > 0:
                            return candidate
                    except Exception:
                        continue
        return None

    def _selected_option_date(self) -> str:
        """Date of the chart category listbox option ARIA marks selected.

        Those options are often off-screen, so visibility is not required.
        A long list of dates is the chart axis. The page date slicer is not.
        """
        try:
            raw = self._report_content_frame().evaluate(
                """() => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const dateIn = (value) => {
                    const matched = plain(value).match(/\\d{1,2}\\/\\d{1,2}\\/\\d{2,4}/);
                    return matched ? matched[0] : '';
                  };
                  let fallback = '';
                  for (const box of document.querySelectorAll('[role="listbox"]')) {
                    const options = [...box.querySelectorAll('[role="option"]')];
                    let dateCount = 0;
                    for (const el of options) {
                      if (dateIn(el.getAttribute('aria-label') || el.textContent || '')) {
                        dateCount += 1;
                      }
                    }
                    if (dateCount < 8) continue;
                    const selected = options.find(
                      (el) => el.getAttribute('aria-selected') === 'true'
                    );
                    if (!selected) continue;
                    const label = plain(
                      selected.getAttribute('aria-label') || selected.textContent || ''
                    );
                    const date = dateIn(label);
                    if (!date) continue;
                    if (/ציון|ללא ציון/.test(label)) return date;
                    fallback = date;
                  }
                  return fallback;
                }"""
            )
        except Exception:
            return ""
        return _canon_date(raw or "")

    def _export_selected_date(self, raw_rows: list, chart_date: str) -> str:
        """Chart selection wins. Otherwise the exported row ARIA marked selected."""
        chosen = _canon_date(chart_date)
        if chosen:
            return chosen
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            if str(raw.get("selected", "")).lower() != "true":
                continue
            for value in raw.values():
                found = _canon_date(str(value))
                if found:
                    return found
        return ""

    def _report_content_frame(self):
        """The Power BI document, so script waits can run inside the iframe."""
        iframe = self.page.locator("main iframe").or_(self.page.locator("iframe")).first
        try:
            handle = iframe.element_handle(timeout=self.timeout)
            frame = handle.content_frame() if handle is not None else None
        except Exception as exc:
            raise AssertionError("Screen 2 report frame is not available") from exc
        if frame is None:
            raise AssertionError("Screen 2 report frame is not available")
        return frame

    def _chart_score_label(self) -> str:
        """Accessible name of the focused final-grade point, when Power BI exposes one."""
        try:
            label = self._report_content_frame().evaluate(
                """() => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  let best = '';
                  const nodes = document.querySelectorAll(
                    '[role="option"], [role="tooltip"]'
                  );
                  for (const el of nodes) {
                    const label = plain(
                      el.getAttribute('aria-label') || el.textContent || ''
                    );
                    if (!/\\d{1,2}\\/\\d{1,2}\\/\\d{4}/.test(label)) continue;
                    if (!/ציון\\s*רשותי|ללא ציון/.test(label)) continue;
                    if (label.length > best.length) best = label;
                  }
                  return best;
                }"""
            )
        except Exception:
            return ""
        return _plain(label or "")

    def _scores_for_axis_dates(
        self, dates: list[str], positioned: list | None = None
    ) -> list[dict]:
        """Focus each axis date and read the one score label Power BI exposes."""
        frame = self._report_content_frame()
        positions: dict[str, dict] = {}
        for item in positioned or []:
            key = str(item.get("date") or "")
            if key and key not in positions:
                positions[key] = item
        try:
            origin = self.page.locator("main iframe").first.bounding_box()
        except Exception:
            origin = None
        rows: list[dict] = []
        seen: set[str] = set()
        misses = 0
        for date in dates[:45]:
            if date in seen:
                continue
            try:
                marked = frame.evaluate(
                    """(date) => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                        .replace(/\\s+/g, ' ')
                        .trim();
                      const dedupe = (text) => {
                        if (text.length >= 2 && text.length % 2 === 0) {
                          const half = text.slice(0, text.length / 2);
                          if (half === text.slice(text.length / 2)) return half;
                        }
                        return text;
                      };
                      const stale = document.querySelector('[data-authorities-s2-date]');
                      if (stale) stale.removeAttribute('data-authorities-s2-date');
                      for (const el of document.querySelectorAll('[role="option"]')) {
                        const text = dedupe(plain(
                          el.getAttribute('aria-label') || el.textContent || ''
                        ));
                        if (text !== date) continue;
                        el.setAttribute('data-authorities-s2-date', '1');
                        return true;
                      }
                      return false;
                    }""",
                    date,
                )
            except Exception:
                marked = False
            if marked:
                try:
                    self._report_frame().locator(
                        "[data-authorities-s2-date='1']"
                    ).click(force=True, timeout=1500)
                except Exception:
                    marked = False
            if not marked and origin is not None and date in positions:
                item = positions[date]
                try:
                    self.page.mouse.click(
                        origin["x"] + float(item.get("x") or 0),
                        origin["y"] + float(item.get("y") or 0),
                    )
                    marked = True
                except Exception:
                    marked = False
            if not marked:
                misses += 1
                if misses >= 3 and not rows:
                    break
                continue
            try:
                frame.wait_for_function(
                    """(date) => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                        .replace(/\\s+/g, ' ')
                        .trim();
                      const nodes = document.querySelectorAll(
                        '[role="option"], [role="tooltip"]'
                      );
                      for (const el of nodes) {
                        const label = plain(
                          el.getAttribute('aria-label') || el.textContent || ''
                        );
                        if (!label.includes(date)) continue;
                        if (/ציון\\s*רשותי|ללא ציון/.test(label)) return true;
                      }
                      return false;
                    }""",
                    arg=date,
                    timeout=1200,
                )
            except Exception:
                misses += 1
                if misses >= 3 and not rows:
                    break
                continue
            misses = 0
            got, score = _label_date_score(self._chart_score_label())
            if got == date and score:
                seen.add(date)
                rows.append({"English_Date": date, "ציון_רשותי": score})
        try:
            frame.evaluate(
                """() => {
                  const stale = document.querySelector('[data-authorities-s2-date]');
                  if (stale) stale.removeAttribute('data-authorities-s2-date');
                }"""
            )
        except Exception:
            pass
        return rows

    def _walk_chart_scores(self, host: Locator) -> list[dict]:
        """Move across chart points and read each accessible score label.

        Show as a table is preferred. Arrow keys update the single data-point
        option Power BI keeps for the focused category.
        """
        try:
            box = host.bounding_box()
        except Exception:
            box = None
        if box:
            try:
                host.click(
                    position={
                        "x": max(8, box["width"] * 0.08),
                        "y": max(8, box["height"] * 0.4),
                    },
                    force=True,
                    timeout=3000,
                )
            except Exception:
                pass
        rows: list[dict] = []
        seen: set[str] = set()

        def absorb(label: str) -> None:
            date, score = _label_date_score(label)
            if not date or not score or date in seen:
                return
            seen.add(date)
            rows.append({"English_Date": date, "ציון_רשותי": score})

        absorb(self._chart_score_label())
        frame = self._report_content_frame()
        for key in ("ArrowRight", "ArrowLeft"):
            stale = 0
            for _ in range(40):
                previous = self._chart_score_label()
                try:
                    self.page.keyboard.press(key)
                except Exception:
                    break
                try:
                    frame.wait_for_function(
                        """(prev) => {
                          const plain = (value) => (value || '')
                            .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                            .replace(/\\s+/g, ' ')
                            .trim();
                          let best = '';
                          const nodes = document.querySelectorAll(
                            '[role="option"], [role="tooltip"]'
                          );
                          for (const el of nodes) {
                            const label = plain(
                              el.getAttribute('aria-label') || el.textContent || ''
                            );
                            if (!/\\d{1,2}\\/\\d{1,2}\\/\\d{4}/.test(label)) continue;
                            if (!/ציון\\s*רשותי|ללא ציון/.test(label)) continue;
                            if (label.length > best.length) best = label;
                          }
                          return !!best && best !== prev;
                        }""",
                        arg=previous,
                        timeout=900,
                    )
                except Exception:
                    stale += 1
                    if stale >= 2:
                        break
                    continue
                stale = 0
                absorb(self._chart_score_label())
            if len(rows) >= 10:
                break
        return rows

    def _final_grade_grid_rows(self) -> list[dict]:
        """Rows from an open Show-as-a-table grid, when that grid is the chart."""
        grid = self._visible_export_grid()
        if grid is None:
            return []
        try:
            preview = _plain(grid.inner_text(timeout=1000) or "")
        except Exception:
            return []
        if "ציון" not in preview or _DATE_CELL.search(preview) is None:
            return []
        raw = self._read_plain_grid(grid)
        mapped = _map_final_grade_rows(raw, "")
        if len(mapped) < 10:
            return []
        return raw

    def _final_grade_plot_rows(self, host: Locator) -> list[dict]:
        """Date and score labels painted on the final-grade chart.

        Show as a table is preferred. This reads the chart when that menu
        item is not offered: the open data grid, then SVG titles and the
        focused point's accessible name.
        """
        grid_rows = self._final_grade_grid_rows()
        if len(grid_rows) >= 10:
            return grid_rows
        try:
            payload = host.evaluate(
                """(root) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const dateRe = /\\d{1,2}\\/\\d{1,2}\\/\\d{4}/;
                  const hostRect = root.getBoundingClientRect();
                  const overlaps = (rect) => rect.width > 0
                    && rect.right > hostRect.left && rect.left < hostRect.right
                    && rect.bottom > hostRect.top && rect.top < hostRect.bottom;
                  const doc = root.ownerDocument;
                  let svg = null;
                  let bestScore = -1;
                  for (const el of doc.querySelectorAll('svg')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 400 || rect.height < 160 || !overlaps(rect)) continue;
                    const text = el.textContent || '';
                    const dated = dateRe.test(text) ? 1 : 0;
                    const score = dated * 1000000000 + rect.width * rect.height;
                    if (score <= bestScore) continue;
                    bestScore = score;
                    svg = el;
                  }
                  const scope = svg || root;
                  const detailed = [];
                  const seen = new Set();
                  const push = (date, score, selected) => {
                    if (!date || !score || seen.has(date)) return;
                    seen.add(date);
                    detailed.push({date, score, selected: !!selected});
                  };
                  for (const el of scope.querySelectorAll('title, [aria-label]')) {
                    const raw = plain(el.getAttribute('aria-label') || el.textContent || '');
                    const date = (raw.match(dateRe) || [])[0] || '';
                    if (!date) continue;
                    let score = '';
                    const named = raw.match(/ציון\\s*רשותי\\s+([^\\s.]+)/);
                    if (named) score = named[1];
                    else if (raw.includes('ללא ציון')) score = 'ללא ציון';
                    const selected = el.getAttribute('aria-selected') === 'true'
                      || !!el.closest('[aria-selected="true"]');
                    if (score) push(date, score, selected);
                  }
                  for (const el of doc.querySelectorAll('[role="option"], [role="tooltip"]')) {
                    const raw = plain(el.getAttribute('aria-label') || el.textContent || '');
                    const date = (raw.match(dateRe) || [])[0] || '';
                    if (!date) continue;
                    let score = '';
                    const named = raw.match(/ציון\\s*רשותי\\s+([^\\s.]+)/);
                    if (named) score = named[1];
                    else if (raw.includes('ללא ציון')) score = 'ללא ציון';
                    if (score) {
                      push(date, score, el.getAttribute('aria-selected') === 'true');
                    }
                  }
                  const labels = [];
                  for (const el of scope.querySelectorAll('text')) {
                    let text = plain(el.textContent || '');
                    if (text.length >= 4 && text.length % 2 === 0) {
                      const half = text.slice(0, text.length / 2);
                      if (half.length >= 2 && half === text.slice(text.length / 2)) text = half;
                    }
                    if (!text || text.length > 24) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 1 || rect.height < 1) continue;
                    labels.push({
                      text,
                      x: rect.left + rect.width / 2,
                      y: rect.top + rect.height / 2
                    });
                  }
                  const titles = [];
                  for (const el of scope.querySelectorAll('title')) {
                    const text = plain(el.textContent || '');
                    if (!text || titles.includes(text)) continue;
                    titles.push(text.slice(0, 80));
                    if (titles.length >= 12) break;
                  }
                  return {
                    detailed,
                    labels,
                    titles,
                    blob: plain(scope.textContent || '').slice(0, 2500)
                  };
                }"""
            )
        except Exception as exc:
            raise AssertionError(
                f"final_grade_trend: chart labels could not be read ({exc})"
            ) from exc
        detailed = payload.get("detailed") if isinstance(payload, dict) else []
        if len(detailed) >= 10:
            rows = []
            for item in detailed:
                row = {
                    "English_Date": _canon_date(item.get("date", "")),
                    "ציון_רשותי": item.get("score", ""),
                }
                if item.get("selected"):
                    row["selected"] = "true"
                if row["English_Date"] and row["ציון_רשותי"]:
                    rows.append(row)
            if len(rows) >= 10:
                return rows
        labels = payload.get("labels") if isinstance(payload, dict) else []
        dates = []
        scores = []
        for item in labels or []:
            text = _dedupe_doubled(_plain(item.get("text", "")))
            date = _canon_date(text)
            if date and text == date or (date and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", text)):
                dates.append({**item, "date": date, "text": text})
                continue
            if text == "ללא ציון" or re.fullmatch(r"-?\d+(?:[.,]\d+)?", text):
                scores.append({**item, "text": text})
        dates.sort(key=lambda item: (float(item.get("x") or 0), float(item.get("y") or 0)))
        unique_dates = []
        seen_dates: set[str] = set()
        for item in dates:
            if item["date"] in seen_dates:
                continue
            seen_dates.add(item["date"])
            unique_dates.append(item)
        axis_ticks = {"0", "20", "40", "50", "60", "80", "100"}
        left_edge = float(unique_dates[0].get("x") or 0) - 36 if unique_dates else 0
        plot_scores = []
        for item in sorted(scores, key=lambda item: float(item.get("x") or 0)):
            text = _dedupe_doubled(_plain(item.get("text", "")))
            if text in axis_ticks and float(item.get("x") or 0) < left_edge:
                continue
            plot_scores.append({**item, "text": text})
        deduped_scores = []
        for item in plot_scores:
            if deduped_scores and abs(
                float(item.get("x") or 0) - float(deduped_scores[-1].get("x") or 0)
            ) < 8:
                continue
            deduped_scores.append(item)
        plot_scores = deduped_scores
        rows = []
        # Point labels sit on the same x as the rotated date under them.
        if len(unique_dates) >= 10 and plot_scores:
            used: set[int] = set()
            for item in unique_dates:
                date_x = float(item.get("x") or 0)
                best_index = None
                best_dist = 12.0
                for index, score in enumerate(plot_scores):
                    if index in used:
                        continue
                    dist = abs(float(score.get("x") or 0) - date_x)
                    if dist < best_dist:
                        best_dist = dist
                        best_index = index
                if best_index is None:
                    rows.append(
                        {
                            "English_Date": item["date"],
                            "ציון_רשותי": "ללא ציון",
                        }
                    )
                    continue
                used.add(best_index)
                rows.append(
                    {
                        "English_Date": item["date"],
                        "ציון_רשותי": plot_scores[best_index]["text"],
                    }
                )
        if len(rows) >= 10:
            return rows
        blob = payload.get("blob", "") if isinstance(payload, dict) else ""
        blob_rows = _series_from_chart_blob(blob)
        if len(blob_rows) >= 10:
            return blob_rows
        axis_dates: list[str] = []
        seen_dates: set[str] = set()
        for token in _doubled_tokens(blob):
            date = _canon_date(token)
            if not date or date in seen_dates:
                continue
            if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", date):
                continue
            seen_dates.add(date)
            axis_dates.append(date)
        focused = self._scores_for_axis_dates(axis_dates, dates)
        if len(focused) >= 10:
            return focused
        walked = self._walk_chart_scores(host)
        if len(walked) >= 10:
            return walked
        sample = [item.get("text") for item in (labels or [])[:8]]
        titles = payload.get("titles") if isinstance(payload, dict) else []
        blob = payload.get("blob", "") if isinstance(payload, dict) else ""
        raise AssertionError(
            "final_grade_trend: chart did not expose date and score labels "
            f"(sample={sample}, titles={titles}, blob={blob[:240]!r}, "
            f"focused={len(focused)}, walked={len(walked)})"
        )

    def _read_final_grade_trend(self) -> dict:
        """``{"data": [...]}`` from the final-grade sub-tab. Raises when it cannot."""
        tab_name = _SCREEN_2_SECTION_LABELS["final_grade_trend"][0]
        self.select_sub_tab(tab_name)
        host = self._mark_screen2_visual("data-authorities-s2-final", "chart")
        if host is None:
            host = self._largest_chart_plot()
        if host is None:
            raise AssertionError(
                f"Screen 2 sub-tab {tab_name!r} has no chart visual to read"
            )
        try:
            selected = self._selected_point_date(host) or self._selected_option_date()
        except Exception:
            selected = ""
        try:
            try:
                raw_rows = self._final_grade_plot_rows(host)
            except AssertionError:
                raw_rows = []
            if len(raw_rows) < 10:
                try:
                    raw_rows = self.extract_visual_as_table(
                        host, name="final_grade_trend", prefer_native=False
                    )
                except AssertionError as menu_exc:
                    try:
                        raw_rows = self._final_grade_grid_rows()
                        if len(raw_rows) < 10:
                            raw_rows = self._final_grade_plot_rows(host)
                    except AssertionError as plot_exc:
                        raise AssertionError(f"{menu_exc}; {plot_exc}") from plot_exc
        finally:
            self._clear_marked("data-authorities-s2-final")
        mapped = _map_final_grade_rows(
            raw_rows, self._export_selected_date(raw_rows, selected)
        )
        if not mapped:
            headers = list(raw_rows[0]) if raw_rows else []
            raise AssertionError(
                "final_grade_trend: Show as a table returned no date rows "
                f"(headers={headers})"
            )
        return {"data": mapped}

    def _largest_chart_plot(self) -> Locator | None:
        """The biggest on-screen plot, which is the Screen 2 chart rather than the map."""
        plots = self._report_frame().locator("svg")
        best: Locator | None = None
        best_area = 0.0
        try:
            count = min(plots.count(), 24)
        except Exception:
            return None
        for index in range(count):
            plot = plots.nth(index)
            try:
                if not plot.is_visible():
                    continue
                box = plot.bounding_box()
            except Exception:
                continue
            if box is None or box["width"] < 300 or box["height"] < 120:
                continue
            area = box["width"] * box["height"]
            if area <= best_area:
                continue
            best_area = area
            best = plot
        return best

    def _final_grade_from_chart_text(self) -> list[dict]:
        """Date/score pairs painted on the authority-score chart."""
        nodes = self._report_frame().locator("visual-modern")
        best = ""
        try:
            count = min(nodes.count(), 40)
        except Exception:
            return []
        for index in range(count):
            node = nodes.nth(index)
            try:
                box = node.bounding_box()
                if box is None or box["width"] < 300 or box["height"] < 150:
                    continue
                text = _plain(node.inner_text(timeout=1000) or "")
            except Exception:
                continue
            if "ללא ציון" in text or re.search(r"\d{1,2}/\d{1,2}/2025", text):
                if len(text) > len(best):
                    best = text
        if not best:
            return []
        tokens = [part for part in re.split(r"\s+", best) if part]
        points: list[dict] = []
        index = 0
        while index < len(tokens):
            date = _canon_date(tokens[index])
            if not date:
                index += 1
                continue
            if index + 1 >= len(tokens):
                break
            nxt = tokens[index + 1]
            if nxt == "ללא" and index + 2 < len(tokens) and tokens[index + 2] == "ציון":
                score = "ללא ציון"
                index += 3
            elif re.fullmatch(r"-?\d+(?:[.,]\d+)?", nxt):
                score = nxt
                index += 2
            else:
                index += 1
                continue
            points.append(_final_grade_point(date, score, ""))
        return points

    def _read_plot_table(
        self, host: Locator | None, attr: str, name: str
    ) -> list[dict]:
        """Show-as-a-table from the plot inside an already marked visual."""
        if host is None:
            return []
        plot = host.locator("svg, canvas")
        try:
            if plot.count() == 0:
                return []
            target = plot.first
            box = target.bounding_box()
            if box is None or box["width"] < 120 or box["height"] < 80:
                return []
        except Exception:
            return []
        try:
            return VisualTable(
                self.page,
                self._report_frame(),
                timeout_ms=self.timeout,
            ).read_rows(target, name=name)
        except Exception:
            return []
        finally:
            self._clear_marked(attr)

    def _read_table_data(self, *, retry: bool = True) -> list[dict]:
        """District score rows from the grades-table sub-tab."""
        tab_name = _SCREEN_2_SECTION_LABELS["table_data"][0]
        self.select_sub_tab(tab_name)
        grid = self._district_score_grid()
        if grid is not None and self._header_index(grid, "סניטצ") >= 0:
            try:
                grid.scroll_into_view_if_needed(timeout=self.timeout)
            except Exception:
                pass
            rows = self._read_district_grid(grid)
            if rows:
                return rows
        host = self._mark_screen2_visual("data-authorities-s2-district", "grid")
        if host is None and grid is not None:
            host = self._mark_table_host(grid, "data-authorities-s2-district")
        if host is None:
            raise AssertionError(
                f"Screen 2 sub-tab {tab_name!r} has no grades table to read"
            )
        try:
            raw_rows = self.extract_visual_as_table(
                host, name="table_data", prefer_native=True
            )
        finally:
            self._clear_marked("data-authorities-s2-district")
        rows = _map_district_rows(raw_rows)
        if not rows:
            headers = list(raw_rows[0]) if raw_rows else []
            if retry and any("English_Date" in str(header) for header in headers):
                self._leave_show_as_table()
                return self._read_table_data(retry=False)
            raise AssertionError(
                f"table_data: grades table returned no district rows (headers={headers})"
            )
        return rows

    def read_screen_2_metrics(self) -> dict:
        """Screen 2 date, filters, profile, protection, services, and trends."""
        expect(self._screen_2_ready_locator().first).to_be_visible(timeout=self.timeout)
        return {
            "date": self._read_date(),
            "filters": {
                "district": self._selected_filter_label("district"),
                "sub_district": self._selected_filter_label("sub_district"),
            },
            "sector_profile": self._read_sector_profile(),
            "protection_data": self._read_protection_data(),
            "service_targets": self._read_service_targets(),
            "grade_trends": None,
            "data": self._read_grade_trends()
            if self.screen_2_section_visible("data")
            else [],
            "final_grade_trend": self._read_final_grade_trend(),
            "table_data": self._read_table_data(),
        }

    def _screen3_authority_grid(self) -> Locator | None:
        """Visible grid whose header identifies an authority row."""
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            try:
                count = nodes.count()
            except Exception:
                continue
            for index in range(count):
                grid = nodes.nth(index)
                try:
                    if not grid.is_visible():
                        continue
                except Exception:
                    continue
                if self._header_index(grid, "רשות") >= 0:
                    return grid
        return None

    def _mark_screen3_summary_hosts(self) -> list[Locator]:
        """Up to four visuals to export. Non-table visuals come first."""
        frame = self._report_frame()
        attr = "data-authorities-s3-sum"
        try:
            count = frame.evaluate(
                """(attr) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  document.querySelectorAll('[' + attr + ']').forEach((node) => {
                    node.removeAttribute(attr);
                  });
                  const nodes = [];
                  for (const el of document.querySelectorAll('[class*="visualContainer"]')) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 80 || rect.height < 80) continue;
                    const headers = [];
                    for (const header of el.querySelectorAll('[role="columnheader"]')) {
                      headers.push(plain(header.innerText || ''));
                    }
                    nodes.push({
                      el,
                      authority: headers.some((label) => label.includes('רשות')),
                      plot: !!el.querySelector('svg, canvas'),
                      area: rect.width * rect.height
                    });
                  }
                  const maps = nodes.filter((item) => !item.authority && item.plot);
                  const others = nodes.filter((item) => !item.authority);
                  const chosen = (maps.length ? maps : others.length ? others : nodes)
                    .sort((a, b) => a.area - b.area)
                    .slice(0, 4);
                  chosen.forEach((item, index) => {
                    item.el.setAttribute(attr, String(index));
                  });
                  return chosen.length;
                }""",
                attr,
            )
        except Exception:
            return []
        hosts: list[Locator] = []
        for index in range(int(count or 0)):
            hosts.append(frame.locator(f'[{attr}="{index}"]').first)
        return hosts

    def _clear_screen3_summary_hosts(self) -> None:
        """Drop Screen 3 summary marks."""
        try:
            self._report_frame().evaluate(
                """(attr) => {
                  document.querySelectorAll('[' + attr + ']').forEach((node) => {
                    node.removeAttribute(attr);
                  });
                }""",
                "data-authorities-s3-sum",
            )
        except Exception:
            pass

    def _cell_text(self, cell: Locator) -> str:
        """Cell value without the conditional-format control's accessible name."""
        try:
            raw = cell.inner_text(timeout=500) or ""
        except Exception:
            raw = ""
        return _join_cell(raw)

    def _read_screen3_visible(self, current: Locator, *, matrix: bool = False) -> list[dict]:
        """Header-keyed rows. Cell text keeps every visible line.

        ``matrix`` keeps a single row header beside the measure cells. The
        authority grid keeps the default zip, so Screen 3 ``table_data`` and
        Screen 2's first-line reader stay unchanged.
        """
        header_nodes = current.get_by_role("columnheader")
        headers: list[str] = []
        try:
            header_count = header_nodes.count()
        except Exception:
            header_count = 0
        for index in range(header_count):
            try:
                raw = header_nodes.nth(index).inner_text(timeout=500) or ""
            except Exception:
                raw = ""
            first = raw.splitlines()[0] if raw.splitlines() else raw
            label = _fold_header(first)
            if label:
                headers.append(label)
        rows = current.get_by_role("row")
        found: list[dict] = []
        try:
            count = rows.count()
        except Exception:
            return found
        for index in range(count):
            row = rows.nth(index)
            try:
                if not row.is_visible():
                    continue
                labels: list[str] = []
                cells: list[str] = []
                for role in ("rowheader", "gridcell", "cell"):
                    nodes = row.get_by_role(role)
                    try:
                        cell_count = nodes.count()
                    except Exception:
                        cell_count = 0
                    bucket = labels if role == "rowheader" else cells
                    for cell_index in range(cell_count):
                        bucket.append(self._cell_text(nodes.nth(cell_index)))
                if (
                    matrix
                    and headers
                    and cells
                    and len(cells) == len(headers)
                ):
                    item = {}
                    for cell_index, text in enumerate(cells):
                        key = headers[cell_index] or str(cell_index)
                        if key in item:
                            key = f"{key}\x00{cell_index}"
                        item[key] = text
                    if len(labels) == 1 and labels[0]:
                        item["_label"] = labels[0]
                    if any(item.values()):
                        found.append(item)
                    continue
                texts = labels + cells
                if not texts or (headers and texts == headers):
                    continue
                item: dict[str, str] = {}
                for cell_index, text in enumerate(texts):
                    if headers and cell_index < len(headers) and headers[cell_index]:
                        key = headers[cell_index]
                    else:
                        key = str(cell_index)
                    if key in item:
                        key = f"{key}\x00{cell_index}"
                    item[key] = text
                if any(item.values()):
                    found.append(item)
            except Exception:
                continue
        return found

    def _read_screen3_table(self) -> list[dict]:
        """Authority rows from the visible Screen 3 grid."""
        grid = self._screen3_authority_grid()
        if grid is None:
            return []
        try:
            grid.scroll_into_view_if_needed(timeout=self.timeout)
        except Exception:
            pass
        rows = collect_virtualized_rows(
            grid,
            self._read_screen3_visible,
            lambda row: _plain(row.get("רשות", ""))
            or "\x1f".join(str(value) for value in row.values()),
            timeout_ms=self.timeout,
        )
        if not rows:
            raise AssertionError("table_data: authority grid returned no rows")
        return rows

    def _screen3_map_plot(self) -> Locator | None:
        """Largest visible plot that is not the authority table."""
        frame = self._report_frame()
        best: Locator | None = None
        best_area = 0.0
        nodes = frame.locator("svg, canvas")
        try:
            count = min(nodes.count(), 12)
        except Exception:
            return None
        for index in range(count):
            node = nodes.nth(index)
            try:
                if not node.is_visible():
                    continue
                box = node.bounding_box()
            except Exception:
                continue
            if box is None or box["width"] < 140 or box["height"] < 140:
                continue
            area = box["width"] * box["height"]
            if area <= best_area:
                continue
            best_area = area
            best = node
        return best

    def _click_show_table_menuitem(self) -> bool:
        """Click the Show-as-a-table menu item already painted in a context menu."""
        frame = self._report_frame()
        nodes = frame.locator("[role='menu'] [role='menuitem'], [role='menuitem']")
        pattern = self._show_table_pattern()
        try:
            count = min(nodes.count(), 16)
        except Exception:
            return False
        for index in range(count):
            node = nodes.nth(index)
            try:
                if not node.is_visible():
                    continue
                text = _plain(node.inner_text(timeout=300) or "")
            except Exception:
                continue
            if pattern.search(text) is None:
                continue
            try:
                box = node.bounding_box()
                if box:
                    self.page.mouse.click(
                        box["x"] + box["width"] / 2,
                        box["y"] + box["height"] / 2,
                    )
                else:
                    node.click(force=True, timeout=2000)
            except Exception:
                continue
            if self._show_table_confirmed(8000):
                return True
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
        return False

    def _boxes_match(self, left: dict | None, right: dict | None) -> bool:
        """True when two boxes are the same painted rectangle."""
        if left is None or right is None:
            return False
        return (
            abs(left["x"] - right["x"]) < 2
            and abs(left["y"] - right["y"]) < 2
            and abs(left["width"] - right["width"]) < 2
            and abs(left["height"] - right["height"]) < 2
        )

    def _shares_authority_table(self, box: dict | None, authority_box: dict | None) -> bool:
        """True when ``box`` is the authority table or stacked on that table."""
        if box is None or authority_box is None:
            return False
        if self._boxes_match(box, authority_box):
            return True
        overlap_x = min(
            box["x"] + box["width"], authority_box["x"] + authority_box["width"]
        ) - max(box["x"], authority_box["x"])
        overlap_y = min(
            box["y"] + box["height"], authority_box["y"] + authority_box["height"]
        ) - max(box["y"], authority_box["y"])
        if overlap_x > 8 and overlap_y > 8:
            return True
        if overlap_x > 8:
            gap = max(box["y"], authority_box["y"]) - min(
                box["y"] + box["height"], authority_box["y"] + authority_box["height"]
            )
            if gap < 12:
                return True
        return False

    def _report_export_roots(self) -> list:
        """Report content frame and the frames nested inside it."""
        content = None
        try:
            content = self._report_content_frame()
        except Exception:
            content = None
        roots: list = []
        for frame in self.page.frames:
            current = frame
            while current is not None:
                if content is not None and current == content:
                    roots.append(frame)
                    break
                current = current.parent_frame
        if not roots and content is not None:
            roots.append(content)
        return roots

    def _non_authority_export_grid(self) -> Locator | None:
        """Visible data grid from Show as a table, not the authority table.

        A nested header grid, a one-cell card, and a grid in the portal shell
        are part of the normal report. They are not the export.
        """
        authority = self._screen3_authority_grid()
        authority_box = None
        if authority is not None:
            try:
                authority_box = authority.bounding_box()
            except Exception:
                authority_box = None
        for root in self._report_export_roots():
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                try:
                    count = min(nodes.count(), 8)
                except Exception:
                    continue
                for index in range(count):
                    candidate = nodes.nth(index)
                    try:
                        if not candidate.is_visible():
                            continue
                        if self._header_index(candidate, "רשות") >= 0:
                            continue
                        cells = candidate.locator(
                            "[role='gridcell'], [role='cell'], td"
                        ).filter(visible=True)
                        if cells.count() < 2:
                            continue
                        box = candidate.bounding_box()
                    except Exception:
                        continue
                    if self._shares_authority_table(box, authority_box):
                        continue
                    return candidate
        return None

    def _export_grid_open(self) -> bool:
        """True when Show as a table has a data grid besides the authority table."""
        return self._non_authority_export_grid() is not None

    def _export_view_open(self) -> bool:
        """True when Show as a table is open.

        Compact Back to report is enough, including a grid that has a רשות
        column. A normal authority grid without that control stays closed.
        """
        if self._compact_back_box() is not None:
            return True
        return self._export_grid_open()

    def _compact_back_visible(self, timeout_ms: int) -> bool:
        """True once a compact Back to report control is visible in any frame."""
        if self._compact_back_box() is not None:
            return True
        if timeout_ms <= 0:
            return False
        deadline = time.monotonic() + (timeout_ms / 1000)
        script = self._back_control_script(present=True)
        roots = self._export_search_roots()
        index = 0
        while time.monotonic() < deadline:
            if self._compact_back_box() is not None:
                return True
            if not roots:
                break
            root = roots[index % len(roots)]
            index += 1
            remaining = int((deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                break
            try:
                root.wait_for_function(script, timeout=min(200, remaining))
            except Exception:
                pass
        return self._compact_back_box() is not None

    def _export_back_visible(self, timeout_ms: int) -> bool:
        """True once a compact Back to report control is visible in any frame."""
        return self._compact_back_visible(timeout_ms)

    def _show_table_confirmed(self, timeout_ms: int) -> bool:
        """True when Back to report or a non-authority export grid is visible."""
        if self._export_grid_open():
            return True
        if self._export_back_visible(timeout_ms):
            return True
        return self._export_grid_open()

    def _read_open_export_rows(self) -> list[dict]:
        """Every visible export grid, including a totals matrix under the detail table."""
        found: list[dict] = []
        roots = (self._report_frame(), self.page)
        for root in roots:
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                try:
                    count = nodes.count()
                except Exception:
                    continue
                for index in range(count):
                    candidate = nodes.nth(index)
                    try:
                        if not candidate.is_visible():
                            continue
                    except Exception:
                        continue
                    found.extend(self._read_screen3_visible(candidate, matrix=True))
        return found

    def _probe_show_table(self, visual: Locator) -> bool:
        """Open Show as a table from the visual header or a plot right-click."""
        box = visual.bounding_box()
        if box is None:
            return False
        if self._export_grid_open():
            return True
        try:
            self.page.keyboard.press("Escape")
        except Exception:
            pass
        points = (
            (box["x"] - 24, box["y"] + 18, "left"),
            (box["x"] - 8, box["y"] - 16, "left"),
            (box["x"] + 10, box["y"] - 24, "left"),
            (box["x"] + 16, box["y"] + 10, "right"),
            (box["x"] + box["width"] / 2, box["y"] + 24, "right"),
        )
        seen: list[list[str]] = []
        for x, y, button in points:
            self.page.mouse.click(x, y, button=button)
            items = self._open_menu_text()
            if items and items not in seen:
                seen.append(items)
            if self._click_show_table_menuitem():
                return True
            if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                return True
            if self._export_grid_open():
                return True
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass
        self._screen3_menu_samples = seen
        return False

    def _summary_from_open_export(self) -> dict:
        """Read every Show-as-a-table grid that is already open, then return."""
        if not self._export_grid_open() and not self._compact_back_visible(4000) and not self._export_grid_open():
            samples = getattr(self, "_screen3_menu_samples", [])
            raise AssertionError(
                "show_as_table_summary: Show as a table view did not open "
                f"(menus={samples})"
            )
        rows = self._read_open_export_rows()
        summary = _summary_mapping(rows)
        self._back_to_report("show_as_table_summary")
        if not summary:
            raise AssertionError(
                "show_as_table_summary: Show as a table returned no summary row "
                f"(rows={rows})"
            )
        return summary

    def _read_show_as_table_summary(self) -> dict:
        """One summary mapping from Show as a table, then back to the report."""
        probed: list[Locator] = []
        plot = self._screen3_map_plot()
        if plot is not None:
            probed.append(plot)
        grid = self._screen3_authority_grid()
        if grid is not None:
            probed.append(grid)
        self._screen3_menu_samples = []
        error: Exception | None = None
        for host in probed:
            if not self._probe_show_table(host):
                continue
            try:
                return self._summary_from_open_export()
            except Exception as exc:
                error = exc
                self._leave_show_as_table()
                continue
        if error is not None:
            if isinstance(error, AssertionError):
                raise error
            raise AssertionError(
                f"show_as_table_summary: Show as a table failed ({error})"
            ) from error
        raise AssertionError(
            "show_as_table_summary: Show as a table was not opened "
            f"(menus={getattr(self, '_screen3_menu_samples', [])})"
        )

    def read_screen_3_metrics(self) -> dict:
        """Screen 3 date, filters, authority table, and Show-as-a-table summary."""
        expect(self._screen_3_ready_locator().first).to_be_visible(timeout=self.timeout)
        return {
            "date": self._read_date(),
            "filters": {
                "district": self._selected_filter_label("district"),
                "sub_district": self._selected_filter_label("sub_district"),
            },
            "table_data": self._read_screen3_table(),
            "show_as_table_summary": self._read_show_as_table_summary(),
        }

    def _block_page_name(self) -> str:
        """Trailing segment of the title passed to ``open_screen_by_title``."""
        title = self._block_title or ""
        if " - " in title:
            return title.rsplit(" - ", 1)[-1].strip()
        return title

    def _active_page_caption(self) -> str:
        """Current report page name, not a rail copy of the golden title.

        A selected navigation control wins. Otherwise a short text node in
        the top header band counts when it equals the opened block title.
        ``_block_ready_locator`` is not this caption.
        """
        title = _fold_quotes(self._block_title or "")
        if not title:
            return ""
        try:
            found = self._report_content_frame().evaluate(_ACTIVE_PAGE_CAPTION_JS, title)
        except Exception:
            return ""
        return _plain(found or "")

    def _click_targets_button(self, caption: str = "לצפייה ביעדים") -> None:
        """Click the bookmark whose visible caption is ``caption``.

        The control is a bookmark link. Its accessible name is the tooltip,
        not the painted caption, and a date popup can sit in front of it.
        """
        try:
            self.page.keyboard.press("Escape")
        except Exception:
            pass
        frame = self._report_frame()
        folded = _fold_quotes(caption)
        groups = (
            frame.locator("a, [role='link'], button, [role='button']").filter(
                has_text=caption
            ),
            frame.get_by_text(caption, exact=True),
        )
        for group in groups:
            try:
                count = group.count()
            except Exception:
                continue
            for index in range(count):
                node = group.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    shown = _fold_quotes(
                        node.get_attribute("aria-label")
                        or node.inner_text(timeout=500)
                        or ""
                    )
                except Exception:
                    continue
                if shown and shown != folded and not shown.endswith(folded):
                    continue
                if shown and len(shown) > len(folded) + 24:
                    continue
                node.click(force=True, timeout=5000)
                return
        clicked = False
        try:
            clicked = bool(
                self._report_content_frame().evaluate(
                    """(wanted) => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
                        .replace(/\\s+/g, ' ')
                        .trim();
                      const fold = (value) => plain(value)
                        .replace(/\\u05f4/g, '"')
                        .replace(/״/g, '"')
                        .replace(/\\u05f3/g, "'")
                        .replace(/׳/g, "'");
                      const needle = fold(wanted);
                      const visible = (el) => {
                        const rect = el.getBoundingClientRect();
                        return rect.width > 8 && rect.height > 8;
                      };
                      let best = null;
                      let bestArea = Infinity;
                      const nodes = document.querySelectorAll(
                        'button, [role="button"], [class*="actionButton"], text, tspan, span'
                      );
                      for (const el of nodes) {
                        if (!visible(el)) continue;
                        const name = fold(
                          el.getAttribute('aria-label') || el.textContent || ''
                        );
                        if (!name || (name !== needle && !name.endsWith(needle))) continue;
                        if (name.length > needle.length + 24) continue;
                        const rect = el.getBoundingClientRect();
                        const area = rect.width * rect.height;
                        if (area < bestArea) {
                          best = el;
                          bestArea = area;
                        }
                      }
                      if (!best) return false;
                      const host = best.closest(
                        'button, [role="button"], [class*="actionButton"], [class*="visualContainer"]'
                      ) || best;
                      host.click();
                      return true;
                    }""",
                    caption,
                )
            )
        except Exception:
            clicked = False
        if not clicked:
            raise AssertionError("Targets control 'לצפייה ביעדים' was not visible")

    def _task_slicer_host(self, role_name: str) -> Locator | None:
        """Visual for the task list.

        The painted heading is the tail of the YAML name. The goals bookmark
        uses a different heading and must not match.
        """
        host = self._filter_host(role_name)
        if host is not None:
            return host
        words = role_name.split()
        if "מתוך" not in words:
            return None
        tail = " ".join(words[words.index("מתוך") :])
        node = self._visible_text(tail)
        if node is None:
            return None
        climbed = node.locator(_VISUAL_XPATH)
        try:
            if climbed.count() > 0:
                return climbed.first
        except Exception:
            return node
        return node

    def _caption_visible(self, caption: str) -> bool:
        """True when this bookmark caption is painted in the report."""
        nodes = self._report_frame().get_by_text(caption, exact=True)
        try:
            count = min(nodes.count(), 6)
        except Exception:
            return False
        for index in range(count):
            try:
                if nodes.nth(index).is_visible():
                    return True
            except Exception:
                continue
        return False

    def _ensure_targets_page(self, block: dict) -> None:
        """Stay on the bookmark that shows the task slicer.

        The header caption is the page title on both bookmarks. The painted
        caption ``לצפייה ביעדים`` is the task bookmark. Clicking it opens the
        goals list, so it is used only to leave that list when the task
        slicer is missing and the return caption is showing.
        """
        role_name = self._filter_role_name("בחירת_משימות_מתוך_יעדים")
        host = self._task_slicer_host(role_name)
        if host is None and not self._caption_visible("לצפייה ביעדים"):
            self._click_targets_button("לצפייה במשימות")
            words = role_name.split()
            tail = " ".join(words[words.index("מתוך") :]) if "מתוך" in words else role_name
            expect(self._report_frame().get_by_text(tail, exact=False).first).to_be_visible(
                timeout=self.timeout
            )
            host = self._task_slicer_host(role_name)
        if host is None:
            raise AssertionError(
                "Slicer 'בחירת משימות מתוך יעדים' was not visible on the targets page"
            )
        expect(host).to_be_visible(timeout=self.timeout)
        report_date = block.get("date") if isinstance(block, dict) else None
        if isinstance(report_date, list):
            values = [str(item) for item in report_date if item is not None]
            if len(values) >= 2:
                wanted = {_canon_date(values[0]), _canon_date(values[1])}
                shown = {
                    _canon_date(str(item.get("text") or ""))
                    for item in self._header_dates()
                }
                if not wanted <= shown:
                    self._select_date_range(values[0], values[1])

    def _expect_task_row(self, role_name: str, value: str) -> None:
        """Wait until the task slicer shows a row for this golden label."""
        host = self._task_slicer_host(role_name)
        if host is None:
            raise AssertionError(f"Slicer {role_name!r} was not visible")
        probe = value if len(value) <= 12 else value[:12]
        row = host.locator("[class*='slicerItem'], [role='checkbox']").filter(
            has_text=probe
        )
        expect(row.first).to_be_visible(timeout=self.timeout)

    def _block_ready_locator(self) -> Locator:
        """Exact page-name text for the block that was just opened."""
        frame = self._report_frame()
        locator: Locator | None = None
        names: list[str] = []
        for raw in (self._block_page_name(), self._last_nav_match):
            for name in _quote_spellings(raw):
                if name and name not in names:
                    names.append(name)
        for name in names:
            piece = frame.get_by_role("document", name=name).or_(
                frame.get_by_text(name, exact=True)
            )
            locator = piece if locator is None else locator.or_(piece)
        if locator is None:
            return frame.get_by_text("\u0000", exact=True)
        return locator

    def _block_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the opened page name.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_block_idle()
        return False

    def wait_for_block_idle(self) -> None:
        """Wait until a visible spinner is gone and the opened title is visible."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except Exception:
            pass
        expect(self._block_ready_locator().first).to_be_visible(timeout=self.timeout)

    def open_screen_by_title(self, title: str) -> None:
        """Open the page named by ``title``. Do not assert the title as data."""
        self._block_title = title
        self._block_export_cache = None
        if self._compact_back_box() is not None:
            self._back_to_report(title)
        labels = self._page_nav_labels(title)
        opened = self._click_page_nav(labels)
        if not opened and not self._locator_visible(self._block_ready_locator()):
            raise AssertionError(
                f"Screen navigation control for {title!r} was not visible "
                f"(controls={self._visible_nav_names()})"
            )
        self.wait_for_block_idle()

    def open_screen_4(self, title: str) -> None:
        """Open Screen 4 from the golden title."""
        self.open_screen_by_title(title)

    def open_screen_5(self, title: str) -> None:
        """Open Screen 5 from the golden title."""
        self.open_screen_by_title(title)

    def open_screen_6(self, title: str) -> None:
        """Open Screen 6 from the golden title."""
        self.open_screen_by_title(title)

    def open_screen_7(self, title: str) -> None:
        """Open Screen 7 from the golden title."""
        self.open_screen_by_title(title)

    def _filter_role_name(self, key: str) -> str:
        """Accessible slicer name: the YAML key with underscores as spaces."""
        return str(key).replace("_", " ")

    def _select_block_label(self, key: str, value: str) -> str:
        """Select one label. A later call does not clear labels already chosen."""
        role_name = self._filter_role_name(key)
        slicer = self._slicer(key, role_name, settle=self._block_settle)
        control = slicer.control(key)
        try:
            has_combo = control.count() > 0
        except Exception:
            has_combo = False
        if has_combo:
            try:
                slicer.select(key, value)
                self.wait_for_block_idle()
                return "combo"
            except Exception:
                try:
                    self.page.keyboard.press("Escape")
                except Exception:
                    pass
        try:
            self._select_sandbox(role_name, value)
        except KeyError:
            host_only = key == "בחירת_משימות_מתוך_יעדים"
            if host_only:
                self._expect_task_row(role_name, value)
            if not self._select_titled_checkbox(role_name, value, host_only=host_only):
                raise AssertionError(
                    f"Slicer {role_name!r} had no option {value!r}"
                ) from None
            self.wait_for_block_idle()
            return "checkbox"
        self.wait_for_block_idle()
        return "sandbox"

    def _filter_host(self, role_name: str) -> Locator | None:
        """Visual that carries this filter title."""
        node = self._visible_text(role_name)
        if node is None:
            return None
        climbed = node.locator(_VISUAL_XPATH)
        try:
            if climbed.count() > 0:
                return climbed.first
        except Exception:
            return node
        return node

    def _checkbox_score(self, wanted: str, shown: str) -> int:
        """Higher when ``shown`` is the same filter option as ``wanted``."""
        text = (
            _fold_quotes(shown)
            .replace("…", "")
            .replace("...", "")
            .strip()
        )
        target = _fold_quotes(wanted)
        if not text or "בחר הכל" in text or text.casefold() == "select all":
            return -1
        if text == target:
            return 10000 + len(text)
        if len(text) >= 8 and (target.startswith(text) or text in target):
            return len(text)
        if text.startswith(target):
            return len(target) - 1
        return -1

    def _select_titled_checkbox(
        self, role_name: str, value: str, host_only: bool = False
    ) -> bool:
        """Check one option in a titled checkbox list. Search narrows the list.

        Power BI paints these rows as slicer items, not only ``role=checkbox``.
        ``host_only`` stays inside the filter visual and uses its search field.
        """
        host = (
            self._task_slicer_host(role_name)
            if host_only
            else self._filter_host(role_name)
        )
        roots: list[Locator] = []
        if host is not None:
            roots.append(host)
        frame = self._report_frame()
        if not host_only:
            roots.append(frame)
        search = None
        search_roots = (host,) if host_only else (host, frame)
        for root in search_roots:
            if root is None:
                continue
            field = root.locator("input[placeholder='חיפוש']")
            if root is host and not host_only:
                field = root.locator("input")
            try:
                if field.count() > 0 and field.first.is_visible():
                    search = field.first
                    break
            except Exception:
                continue
        if search is not None:
            try:
                search.click(force=True)
                search.fill(value)
            except Exception:
                search = None
        best_root = None
        best_index = -1
        best_score = -1
        for root in roots:
            rows = root.locator("[class*='slicerItem'], [role='checkbox']")
            try:
                info = rows.evaluate_all(
                    """(els) => els.slice(0, 40).map((el) => {
                      const rect = el.getBoundingClientRect();
                      return {
                        visible: rect.width > 4 && rect.height > 4,
                        text: (el.innerText || '').slice(0, 240),
                        title: el.getAttribute('title')
                          || el.getAttribute('aria-label') || ''
                      };
                    })"""
                )
            except Exception:
                continue
            for index, item in enumerate(info):
                if not item.get("visible"):
                    continue
                label = item.get("title") or item.get("text") or ""
                score = self._checkbox_score(value, label)
                if score > best_score:
                    best_root = rows
                    best_index = index
                    best_score = score
            if best_score >= 10000:
                break
        if best_root is None or best_index < 0:
            return False
        best_root.nth(best_index).evaluate("(el) => el.click()")
        if search is not None:
            try:
                search.fill("")
            except Exception:
                pass
        return True

    def _click_filter_button(self, key: str) -> None:
        """Click a button inside the filter visual, such as a view action."""
        host = self._filter_host(self._filter_role_name(key))
        if host is None:
            return
        buttons = host.get_by_role("button")
        try:
            count = min(buttons.count(), 6)
        except Exception:
            return
        role_name = _fold_quotes(self._filter_role_name(key))
        for index in range(count):
            button = buttons.nth(index)
            try:
                if not button.is_visible():
                    continue
                name = _fold_quotes(
                    button.get_attribute("aria-label")
                    or button.inner_text(timeout=500)
                    or ""
                )
            except Exception:
                continue
            if not name or name == role_name or "נקה" in name:
                continue
            button.click(force=True)
            self.wait_for_block_idle()
            return

    def _header_dates(self) -> list[dict]:
        """From and to dates painted in the report header, earliest first.

        The fields are inputs or split text, so a text search for the date
        string does not see them. Footer dates sit lower and are left out.
        """
        frame = self._report_content_frame()
        found: list[dict] = []
        for _ in range(8):
            try:
                found = frame.evaluate(
                    """() => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202e]/g, '')
                        .replace(/\\s+/g, '')
                        .trim();
                      const canon = (value) => {
                        const text = plain(value).replace(/[\\u2215\\u2044\\uff0f.\\-]/g, '/');
                        const match = text.match(/^(\\d{1,2})\\/(\\d{1,2})\\/(\\d{2,4})$/);
                        if (!match) return '';
                        let year = match[3];
                        if (year.length === 2) year = '20' + year;
                        const pad = (part) => String(part).padStart(2, '0');
                        return pad(match[1]) + '/' + pad(match[2]) + '/' + year;
                      };
                      const out = [];
                      const visit = (root) => {
                        const nodes = root.querySelectorAll(
                          'input, textarea, [contenteditable="true"], span, div, p, label'
                        );
                        for (const el of nodes) {
                          const rect = el.getBoundingClientRect();
                          if (rect.width < 24 || rect.height < 10) continue;
                          if (rect.width > 360 || rect.height > 64) continue;
                          let raw = '';
                          if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                            raw = el.value || '';
                          } else {
                            for (const child of el.childNodes) {
                              if (child.nodeType === Node.TEXT_NODE) {
                                raw += child.textContent || '';
                              }
                            }
                            if (!raw && rect.height <= 40) raw = el.innerText || '';
                          }
                          const text = canon(raw);
                          if (!text) continue;
                          out.push({
                            text,
                            x: rect.left + rect.width / 2,
                            y: rect.top + rect.height / 2,
                            top: rect.top,
                            area: rect.width * rect.height
                          });
                        }
                        for (const el of root.querySelectorAll('*')) {
                          if (el.shadowRoot) visit(el.shadowRoot);
                        }
                      };
                      visit(document);
                      return out;
                    }"""
                )
            except Exception:
                found = []
            texts = {item.get("text") for item in found or []}
            if len(texts) >= 2:
                break
            self.page.wait_for_timeout(400)
        best: dict[str, dict] = {}
        for item in found or []:
            text = str(item.get("text") or "")
            if not text:
                continue
            current = best.get(text)
            if current is None or float(item.get("area") or 0) < float(current.get("area") or 0):
                best[text] = item
        rows = list(best.values())
        if not rows:
            return []
        top = min(float(item.get("top") or 0) for item in rows)
        header = [item for item in rows if float(item.get("top") or 0) <= top + 40]
        header.sort(key=lambda item: tuple(int(part) for part in str(item["text"]).split("/")[::-1]))
        return header

    def _type_into_date(self, point: dict, value: str) -> None:
        """Replace the date painted at ``point``. The list behind it is not used."""
        origin = self._report_content_frame().frame_element().bounding_box()
        if origin is None:
            raise AssertionError("Date field is outside the report frame")
        self.page.mouse.click(
            origin["x"] + float(point["x"]),
            origin["y"] + float(point["y"]),
            click_count=3,
        )
        self.page.keyboard.press("Control+A")
        self.page.keyboard.type(value)
        self.page.keyboard.press("Enter")
        self.page.keyboard.press("Tab")
        self._block_settle("after_select")

    def _select_date_range(self, start: str, end: str) -> None:
        """Set the from-date and the to-date. The earlier field is the start."""
        wanted = (_canon_date(start), _canon_date(end))
        shown = self._header_dates()
        for _attempt in range(2):
            if len(shown) < 2:
                break
            if wanted[0] != shown[0]["text"]:
                self._type_into_date(shown[0], wanted[0])
                shown = self._header_dates()
            if len(shown) < 2:
                break
            if wanted[1] != shown[-1]["text"]:
                self._type_into_date(shown[-1], wanted[1])
                shown = self._header_dates()
            texts = [str(item.get("text") or "") for item in shown]
            if wanted[0] in texts and wanted[1] in texts:
                return
        raise AssertionError(
            f"Date range was not applied. rows={[item.get('text') for item in shown]!r}"
        )

    def apply_block_filters(self, block: dict) -> None:
        """Apply ``date``, then each non-null filter, in YAML key order."""
        report_date = block.get("date") if isinstance(block, dict) else None
        if isinstance(report_date, list):
            values = [str(item) for item in report_date if item is not None]
            if len(values) >= 2:
                self._select_date_range(values[0], values[1])
            elif values:
                self._select_date(values[0], settle=self._block_settle)
        elif report_date is not None:
            self._select_date(str(report_date), settle=self._block_settle)
        filters = block.get("filters") if isinstance(block, dict) else None
        if not isinstance(filters, dict):
            return
        for key, value in filters.items():
            if value is None:
                self._clear_block_filter(str(key))
                continue
            if key == "בחירת_משימות_מתוך_יעדים":
                self._ensure_targets_page(block)
            labels = value if isinstance(value, list) else [value]
            used_checkbox = False
            for label in labels:
                if label is None:
                    continue
                if self._select_block_label(str(key), str(label)) == "checkbox":
                    used_checkbox = True
            if used_checkbox:
                self._click_filter_button(str(key))

    def _clear_block_filter(self, key: str) -> None:
        """Clear a leftover slicer when the golden filter is null."""
        role_name = self._filter_role_name(key)
        chips = self._chips(role_name)
        if not chips:
            return
        cleared = False
        for frame in self.page.frames:
            if "sandbox" not in (frame.url or "").lower():
                continue
            try:
                cleared = bool(
                    frame.evaluate(
                        """(placeholder) => {
                          const combos = Array.from(document.querySelectorAll('div.ssCombo'));
                          const promptOf = (wrap) => {
                            const input = wrap.querySelector('input');
                            return input ? (input.getAttribute('placeholder') || '') : '';
                          };
                          const tokenText = (combo) => Array.from(combo.querySelectorAll('li.Token')).map((token) =>
                            (token.getAttribute('title') || token.getAttribute('data-value') || token.innerText || '').trim()
                          ).filter(Boolean);
                          let wrap = combos.find((combo) => promptOf(combo) === placeholder);
                          if (!wrap && placeholder === 'בחירת מחוז') {
                            wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('מחוז')));
                          }
                          if (!wrap && placeholder === 'בחירת נפה') {
                            wrap = combos.find((combo) => tokenText(combo).some((text) => text.includes('נפת') || text.includes('נפה')));
                          }
                          if (!wrap) return false;
                          const tokens = Array.from(wrap.querySelectorAll('li.Token'));
                          if (!tokens.length) return false;
                          for (const token of tokens) {
                            const closer = token.querySelector('.TokenClose, a, span, button') || token;
                            closer.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                          }
                          return true;
                        }""",
                        role_name,
                    )
                )
            except Exception:
                continue
            if cleared:
                break
        if cleared:
            self.wait_for_block_idle()

    def _checked_slicer_labels(self, role_name: str) -> list[str]:
        """Full titles of checked rows in a checkbox slicer."""
        host = self._filter_host(role_name)
        root = host if host is not None else self._report_frame()
        try:
            labels = root.locator("[class*='slicerItem'], [role='option']").evaluate_all(
                """(els) => {
                  const found = [];
                  for (const el of els) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4) continue;
                    const cls = String(el.className || '');
                    const checked = el.getAttribute('aria-checked') === 'true'
                      || el.getAttribute('aria-selected') === 'true'
                      || cls.includes('selected')
                      || !!el.querySelector('[aria-checked="true"], [aria-selected="true"]');
                    if (!checked) continue;
                    const titled = el.querySelector('[title]');
                    const label = (titled && titled.getAttribute('title'))
                      || el.getAttribute('title')
                      || (el.innerText || '').trim();
                    if (label) found.push(label);
                  }
                  return found;
                }"""
            )
        except Exception:
            return []
        cleaned: list[str] = []
        for label in labels or []:
            text = _plain(label)
            if not text or "בחר הכל" in text or text.casefold() == "select all":
                continue
            if text not in cleaned:
                cleaned.append(text)
        return cleaned

    def _sandbox_chip(self, role_name: str) -> str:
        """Selected token once its placeholder has been replaced by the chip.

        Empty sibling filters still show their ``בחירת …`` placeholder, so the
        one control with a token and no placeholder is this filter. A token
        container that belongs to this filter wins over a title elsewhere
        in the frame. An empty container stays empty.
        """
        found, titles = self._sandbox_tokens(role_name)
        if found:
            return titles[0] if titles else ""
        script = """(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069\\u200b\\u200c\\u200d\\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\\s+/g, ' ')
            .trim();
          const noise = /^(clear|נקה|הסר|מחק|הסרה)$/i;
          const chipText = (value) => {
            const text = clean(value);
            if (!text || noise.test(text) || text.startsWith('בחר') || text.startsWith('בחיר') || text.startsWith('גלול') || text.length > 40) return '';
            return text;
          };
          const wanted = clean(roleName);
          const inputs = [...document.querySelectorAll('input, textarea')];
          const placeholders = inputs
            .map((input) => clean(input.getAttribute('placeholder') || ''))
            .filter(Boolean);
          const titles = [];
          for (const node of document.querySelectorAll('[title]')) {
            const text = chipText(node.getAttribute('title'));
            if (!text || text === wanted) continue;
            const rect = node.getBoundingClientRect();
            if (rect.width < 4 || rect.height < 4) continue;
            titles.push({ text, node, top: rect.top, left: rect.left });
          }
          const anchor = inputs.find((input) => clean(input.getAttribute('placeholder') || '') === wanted);
          if (anchor) {
            const rect = anchor.getBoundingClientRect();
            const near = [];
            for (const item of titles) {
              const box = item.node.getBoundingClientRect();
              const dy = Math.abs((box.top + box.height / 2) - (rect.top + rect.height / 2));
              const dx = Math.abs((box.left + box.width / 2) - (rect.left + rect.width / 2));
              if (dy <= 120 && dx <= 360 && !near.includes(item.text)) near.push(item.text);
            }
            if (near.length === 1) return near[0];
            let current = anchor;
            for (let depth = 0; depth < 8 && current; depth += 1) {
              const nested = current.querySelectorAll
                ? [...current.querySelectorAll('input, textarea')].filter((el) => el !== anchor)
                : [];
              if (nested.length) break;
              const found = [];
              for (const line of (current.innerText || '').split(/\\n+/)) {
                const text = chipText(line);
                if (text && text !== wanted && !found.includes(text)) found.push(text);
              }
              if (found.length === 1) return found[0];
              current = current.parentElement;
            }
          }
          if (!placeholders.includes(wanted) && wanted.startsWith('בחר')) {
            const unique = [];
            for (const item of titles) {
              if (!unique.includes(item.text)) unique.push(item.text);
            }
            if (unique.length === 1) return unique[0];
            const lines = [];
            for (const line of ((document.body && document.body.innerText) || '').split(/\\n+/)) {
              const text = chipText(line);
              if (text && text !== wanted && !lines.includes(text)) lines.push(text);
            }
            if (lines.length === 1) return lines[0];
          }
          return '';
        }"""
        frames = sorted(
            self.page.frames,
            key=lambda frame: "sandbox" not in (frame.url or "").lower(),
        )
        for frame in frames:
            try:
                picked = _plain(frame.evaluate(script, role_name) or "")
            except Exception:
                continue
            if picked and picked != role_name and not _filter_chrome(picked):
                return picked
        return ""

    def _value_for_filter_label(self, role_name: str) -> str:
        """Selected chip beside a filter titled ``role_name``.

        Once a value is chosen, the title often survives only as the input
        placeholder, and the chip is a sibling inside a nested visual frame.
        """
        chip = self._sandbox_chip(role_name)
        if chip:
            return chip
        token_script = """(el) => {
          const clean = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069\\u200b\\u200c\\u200d\\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\\s+/g, ' ')
            .trim();
          const placeholder = clean(
            el.getAttribute('placeholder') || el.getAttribute('aria-label') || ''
          );
          let current = el;
          for (let depth = 0; depth < 10 && current; depth += 1) {
            const rect = current.getBoundingClientRect();
            if (depth > 0 && (rect.width > 480 || rect.height > 160)) break;
            const lines = (current.innerText || '')
              .split(/\\n+/)
              .map((line) => clean(line))
              .filter((line) => line && line !== placeholder && !line.startsWith('בחר') && !line.startsWith('בחיר') && !line.startsWith('גלול'));
            if (lines.length) return lines[0];
            current = current.parentElement;
          }
          return '';
        }"""
        climb_script = """(el, wanted) => {
          const norm = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069\\u200b\\u200c\\u200d\\ufeff]/g, '')
            .replace(/\\s+/g, ' ')
            .trim();
          const target = norm(wanted);
          let current = el;
          for (let depth = 0; depth < 10 && current; depth += 1) {
            const rect = current.getBoundingClientRect();
            if (depth > 0 && (rect.width > 520 || rect.height > 180)) break;
            const flat = norm(current.innerText || '');
            const at = flat.indexOf(target);
            if (at >= 0) {
              let rest = flat.slice(at + target.length).replace(/^[\\s:×✕✖-]+/, '').trim();
              rest = rest.split(/\\s+בחיר/)[0].trim();
              if (rest && !rest.startsWith('בחר') && !rest.startsWith('בחיר') && !rest.startsWith('גלול') && rest.length <= 40) {
                return rest.split(/\\s+/).slice(0, 2).join(' ');
              }
              if (rect.height <= 80) {
                let before = flat.slice(0, at).replace(/[×✕✖\\s]+$/g, '').trim();
                const chunks = before.split(/\\s+בחיר/);
                before = (chunks[chunks.length - 1] || '').trim();
                if (before && !before.startsWith('בחר') && !before.startsWith('בחיר') && before.length <= 40) {
                  const words = before.split(/\\s+/);
                  return words.slice(-2).join(' ');
                }
              }
            }
            current = current.parentElement;
          }
          return '';
        }"""
        shadow_script = """(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069\\u200b\\u200c\\u200d\\ufeff]/g, '')
            .replace(/[×✕✖]/g, '')
            .replace(/\\s+/g, ' ')
            .trim();
          const wanted = clean(roleName);
          const fromInput = (el) => {
            const placeholder = clean(el.getAttribute('placeholder') || '');
            if (!placeholder || (placeholder !== wanted && !placeholder.includes(wanted))) {
              return '';
            }
            let current = el;
            for (let depth = 0; depth < 10 && current; depth += 1) {
              const rect = current.getBoundingClientRect();
              if (depth > 0 && (rect.width > 480 || rect.height > 160)) break;
              const lines = (current.innerText || '')
                .split(/\\n+/)
                .map((line) => clean(line))
                .filter((line) => line && line !== placeholder && !line.startsWith('בחר') && !line.startsWith('בחיר') && !line.startsWith('גלול'));
              if (lines.length) return lines[0];
              current = current.parentElement;
            }
            return '';
          };
          const visit = (root) => {
            const inputs = root.querySelectorAll ? root.querySelectorAll('input, textarea') : [];
            for (const el of inputs) {
              const picked = fromInput(el);
              if (picked) return picked;
            }
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const el of all) {
              if (!el.shadowRoot) continue;
              const picked = visit(el.shadowRoot);
              if (picked) return picked;
            }
            return '';
          };
          return document.body ? visit(document) : '';
        }"""
        for frame in self.page.frames:
            for exact in (True, False):
                fields = frame.get_by_placeholder(role_name, exact=exact)
                try:
                    count = min(fields.count(), 4)
                except Exception:
                    count = 0
                ordered = []
                for index in range(count):
                    node = fields.nth(index)
                    try:
                        visible = node.is_visible()
                    except Exception:
                        visible = False
                    ordered.append((0 if visible else 1, node))
                for _rank, node in sorted(ordered, key=lambda item: item[0]):
                    try:
                        picked = _plain(node.evaluate(token_script) or "")
                    except Exception:
                        picked = ""
                    if picked and picked != role_name and not _filter_chrome(picked):
                        return picked
            controls = frame.get_by_role("combobox", name=role_name, exact=False)
            try:
                count = min(controls.count(), 4)
            except Exception:
                count = 0
            for index in range(count):
                node = controls.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    picked = _plain(node.evaluate(climb_script, role_name) or "")
                except Exception:
                    picked = ""
                if picked and picked != role_name and not _filter_chrome(picked):
                    return picked
            labels = frame.get_by_text(role_name, exact=False)
            try:
                count = min(labels.count(), 8)
            except Exception:
                count = 0
            best = None
            best_area = None
            for index in range(count):
                node = labels.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    box = node.bounding_box()
                except Exception:
                    continue
                if not box:
                    continue
                area = float(box["width"]) * float(box["height"])
                if best_area is None or area < best_area:
                    best = node
                    best_area = area
            if best is not None:
                try:
                    picked = _plain(best.evaluate(climb_script, role_name) or "")
                except Exception:
                    picked = ""
                if picked and picked != role_name and not _filter_chrome(picked):
                    return picked
            try:
                picked = _plain(frame.evaluate(shadow_script, role_name) or "")
            except Exception:
                picked = ""
            if picked and picked != role_name and not _filter_chrome(picked):
                return picked
        return ""

    def _read_block_filter(self, key: str, *, many: bool) -> str | list[str]:
        """Selected label or labels for one filter key."""
        role_name = self._filter_role_name(key)
        chips = [
            chip
            for chip in self._chips(role_name)
            if not _filter_chrome(str(chip))
        ]
        if chips and (many or chips[0]):
            return chips if many else chips[0]
        checked = [
            label
            for label in self._checked_slicer_labels(role_name)
            if not _filter_chrome(str(label))
        ]
        if checked and (many or checked[0]):
            return checked if many else checked[0]
        try:
            control = self._report_frame().get_by_role(
                "combobox", name=role_name, exact=True
            )
            if control.count() > 0:
                text = _plain(control.first.inner_text(timeout=self.timeout))
                if many:
                    parts = [
                        _plain(part)
                        for part in re.split(r"[\n,]", text)
                        if _plain(part)
                        and _plain(part) != role_name
                        and not _filter_chrome(_plain(part))
                    ]
                    if parts:
                        return parts
                if text and not _filter_chrome(text):
                    return text
        except Exception:
            pass
        host = self._filter_host(role_name)
        if host is not None:
            try:
                raw = host.inner_text(timeout=3000) or ""
            except Exception:
                raw = ""
            if "בחירת שורה" in raw or "בחר שורה" in raw:
                raw = ""
            lines = []
            for line in raw.splitlines():
                cleaned = (
                    _plain(line).replace("×", "").replace("✕", "").replace("✖", "").strip()
                )
                if not cleaned or cleaned == role_name:
                    continue
                if cleaned.startswith(role_name):
                    rest = cleaned[len(role_name):].strip(" :-")
                    if rest and not _filter_chrome(rest):
                        lines.append(rest)
                    continue
                if _filter_chrome(cleaned):
                    continue
                lines.append(cleaned)
            if lines:
                return lines if many else lines[0]
        picked = self._value_for_filter_label(role_name)
        if picked:
            return [picked] if many else picked
        return [] if many else ""

    def _click_named(self, label: str) -> None:
        """Click a visible tab, button, or text node named ``label``."""
        frame = self._report_frame()
        for variant in _quote_spellings(str(label)):
            for role in ("tab", "button", "option", "menuitem", "link"):
                node = frame.get_by_role(role, name=variant, exact=False)
                try:
                    if node.count() > 0 and node.first.is_visible():
                        node.first.click(force=True, timeout=self.timeout)
                        return
                except Exception:
                    continue
            node = frame.get_by_text(variant, exact=True)
            try:
                if node.count() > 0 and node.first.is_visible():
                    node.first.click(force=True, timeout=self.timeout)
                    return
            except Exception:
                continue
        raise AssertionError(f"Control {label!r} was not visible")

    def _confirm_label(self, label: str) -> str:
        """Return ``label`` once a quote-variant of it is visible."""
        node = self._visible_text(str(label))
        if node is None:
            node = self._first_visible_phrase(_quote_spellings(str(label)))
        if node is None:
            raise AssertionError(f"Control {label!r} was not visible")
        return _plain(str(label))

    def _visible_text(self, label: str) -> Locator | None:
        """First visible node whose text contains ``label``, across report frames.

        Words may be split by a newline inside one Power BI title. Hidden
        copies of the same string are skipped.
        """
        roots = list(self.page.frames)
        report = self._report_frame()
        for variant in _quote_spellings(label) or (label,):
            words = [re.escape(word) for word in variant.split() if word]
            if not words:
                continue
            pattern = re.compile(r"\s+".join(words))
            probes = (
                (report, variant, False),
                (report, variant, True),
            )
            for root, query, exact in probes:
                nodes = root.get_by_text(query, exact=exact)
                found = self._first_visible_node(nodes)
                if found is not None:
                    return found
            for root in roots:
                try:
                    nodes = root.get_by_text(pattern)
                except Exception:
                    continue
                found = self._first_visible_node(nodes)
                if found is not None:
                    return found
        return None

    def _first_visible_node(self, nodes: Locator) -> Locator | None:
        """First visible match, not the hidden duplicate Playwright returns first."""
        try:
            count = min(nodes.count(), 16)
        except Exception:
            return None
        for index in range(count):
            node = nodes.nth(index)
            try:
                if node.is_visible():
                    return node
            except Exception:
                continue
        return None

    def _visual_blob(self, title: str) -> str:
        """Visible text of the visual titled ``title``."""
        node = self._visible_text(title)
        host = None
        if node is not None:
            climbed = node.locator(_VISUAL_XPATH)
            try:
                if climbed.count() > 0:
                    host = climbed.first
            except Exception:
                host = None
            if host is None:
                host = node
        if host is None:
            host = self._visual_for_phrase(_quote_spellings(title) or (title,))
        if host is None:
            snippet = ""
            try:
                blob = self._report_frame().locator("body").inner_text(timeout=3000) or ""
            except Exception:
                blob = ""
            folded = _fold_quotes(blob)
            anchor = title.split()[0] if title.split() else title
            at = folded.find(anchor)
            if at >= 0:
                snippet = folded[at : at + 90]
            raise AssertionError(f"{title!r} was not visible (near={snippet!r})")
        try:
            host.scroll_into_view_if_needed(timeout=self.timeout)
        except Exception:
            pass
        try:
            return host.inner_text(timeout=self.timeout) or ""
        except Exception as exc:
            raise AssertionError(f"{title!r} was not visible") from exc

    def _metric_near(self, blob: str, label: str, kind: str) -> str:
        """Number or text nearest ``label``, before it or after it."""
        if kind == "text":
            return self._text_after(blob, label)
        wanted = _fold_quotes(label)
        paired = self._zipped_metrics(blob).get(wanted, "")
        if paired:
            return paired
        adjacent = self._adjacent_number(blob, wanted)
        if adjacent and kind != "percent":
            return adjacent
        found = self._value_after_label(blob, (label,), kind)
        if found and _plain(found)[:1].isdigit():
            window = _fold_quotes(blob)
            at = window.find(wanted)
            if at >= 0 and window.find(_fold_quotes(found.strip()), at, at + len(wanted) + 24) >= 0:
                return found
        return ""

    def _adjacent_number(self, blob: str, wanted: str) -> str:
        """Pure number on the line before a caption, or on the line after it."""
        lines = [_plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        for index, line in enumerate(lines):
            folded = _fold_quotes(line)
            if folded != wanted and wanted not in folded:
                continue
            if index > 0 and _measure_text(lines[index - 1]):
                return lines[index - 1]
            if index + 1 < len(lines) and _measure_text(lines[index + 1]):
                return lines[index + 1]
        return ""

    def _zipped_metrics(self, blob: str) -> dict[str, str]:
        """Pair caption lines with the number run sitting directly above them.

        Only as many captions as there are numbers are taken, so the next
        visual's title is left for its own run. A later copy does not replace
        the first pairing.
        """
        lines = [_plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        pairs: dict[str, str] = {}
        index = 0
        while index < len(lines):
            if _measure_text(lines[index]) or len(lines[index]) > 48:
                index += 1
                continue
            start = index
            begin = start
            while begin > 0 and _measure_text(lines[begin - 1]):
                begin -= 1
            numbers = lines[begin:start]
            if not numbers:
                while (
                    index < len(lines)
                    and not _measure_text(lines[index])
                    and len(lines[index]) <= 48
                ):
                    index += 1
                continue
            labels: list[str] = []
            while (
                index < len(lines)
                and len(labels) < len(numbers)
                and not _measure_text(lines[index])
                and len(lines[index]) <= 48
            ):
                labels.append(lines[index])
                index += 1
            if len(labels) != len(numbers):
                continue
            for number, caption in zip(numbers, labels):
                key = _fold_quotes(caption)
                if key not in pairs:
                    pairs[key] = number
        return pairs

    def _kpi(self) -> KPI:
        """Layer 2 card reader. Titles are supplied by the caller."""
        return KPI(self.page, self._report_frame(), timeout_ms=self.timeout)

    def _hebrew_label(self, key: str) -> str | None:
        """Spaced key when it contains Hebrew. English container names are not titles."""
        label = self._filter_role_name(key)
        if _HEBREW.search(label):
            return label
        return None

    def _blob_for_schema(self, key: str, expected: dict) -> str:
        """Text of the visual named by a Hebrew key, else by its first Hebrew leaf."""
        title = self._hebrew_label(key)
        if title:
            return self._visual_blob(title)
        for child in expected:
            if child in {"type", "title", "tab_name", "active_tab"}:
                continue
            label = self._hebrew_label(str(child))
            if label:
                return self._visual_blob(label)
        raise AssertionError(f"{key} was not visible")

    def _donut_measure_labels(self, expected: dict) -> list[str]:
        """Hebrew captions inside a donut mapping. The visual title is not one of them."""
        labels: list[str] = []
        if not isinstance(expected, dict):
            return labels
        for child, value in expected.items():
            if child in {"type", "title", "tab_name", "active_tab"}:
                continue
            if isinstance(value, dict):
                labels.extend(self._donut_measure_labels(value))
                continue
            label = self._hebrew_label(str(child))
            if label:
                labels.append(label)
        return labels

    def _donut_measure_blob(self, key: str, expected: dict) -> str:
        """Text of the visual container that holds this donut's measure labels."""
        labels = self._donut_measure_labels(expected)
        attr = "data-authorities-donut"
        script = """(payload) => {
          const attr = payload.attr;
          document.querySelectorAll('[' + attr + ']').forEach((node) => {
            node.removeAttribute(attr);
          });
          const plain = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
            .replace(/[\\u200b\\u200c\\u200d\\u2060\\ufeff\\u00ad]/g, '')
            .replace(/\\u00a0/g, ' ')
            .replace(/\\u05f4/g, '"')
            .replace(/״/g, '"')
            .replace(/\\u05f3/g, "'")
            .replace(/׳/g, "'")
            .replace(/\\s+/g, ' ')
            .trim();
          const labels = (payload.labels || []).map(plain).filter((label) => label.length >= 3);
          const scoreOf = (text) => {
            let score = 0;
            for (const label of labels) {
              if (text.includes(label)) score += label.length;
            }
            return score;
          };
          let best = null;
          let bestScore = 0;
          let bestLen = Infinity;
          const nodes = document.querySelectorAll('div, section, article, li');
          for (const el of nodes) {
            const rect = el.getBoundingClientRect();
            if (rect.width < 40 || rect.height < 40) continue;
            const text = plain(el.innerText || el.textContent || '');
            if (!text || text.length > 4000) continue;
            const score = scoreOf(text);
            if (score < 12) continue;
            const len = text.length;
            if (score > bestScore || (score === bestScore && len < bestLen)) {
              best = el;
              bestScore = score;
              bestLen = len;
            }
          }
          if (!best) return false;
          best.setAttribute(attr, 'active');
          return true;
        }"""
        host = None
        host_frame = None
        for frame in self.page.frames:
            try:
                found = frame.evaluate(script, {"labels": labels, "attr": attr})
            except Exception:
                continue
            if not found:
                continue
            host = frame.locator(f"[{attr}='active']").first
            host_frame = frame
            break
        if host is None or host_frame is None:
            raise AssertionError(f"{key} was not visible")
        try:
            host.scroll_into_view_if_needed(timeout=self.timeout)
        except Exception:
            pass
        try:
            return host.inner_text(timeout=self.timeout) or ""
        finally:
            try:
                host_frame.evaluate(
                    """(attr) => {
                      document.querySelectorAll('[' + attr + ']').forEach((node) => {
                        node.removeAttribute(attr);
                      });
                    }""",
                    attr,
                )
            except Exception:
                pass

    def _donut_callout_number(self, blob: str, labels: Sequence[str]) -> str:
        """Number beside a short totals token that is not itself a measure caption.

        A percent is not a count. The integer prefix of ``100.0%``, ``75.5%``,
        ``0%``, or ``0.0%`` does not match.
        """
        known = [
            _fold_quotes(label).replace(" ", "").replace('"', "").replace("'", "")
            for label in labels
        ]
        folded = _fold_quotes(blob)
        for match in re.finditer(
            r"([\u0590-\u05FF\"']{2,8})\s+(\d++(?:\.\d++)?+)(?!\s*%)",
            folded,
        ):
            token = match.group(1).replace('"', "").replace("'", "")
            if any(token and token in label for label in known):
                continue
            return match.group(2)
        return ""

    def _percent_near_label(self, blob: str, label: str) -> str:
        """Percent painted on or beside this caption, else the visual's percent."""
        wanted = _fold_quotes(label)
        window = _fold_quotes(blob)
        at = window.find(wanted)
        if at >= 0:
            snippet = window[max(0, at - 32) : at + len(wanted) + 32]
            match = re.search(r"-?\d+(?:\.\d+)?\s*%", snippet)
            if match:
                return match.group(0).strip()
        near = self._metric_near(blob, label, "digit")
        if near:
            return near
        match = re.search(r"-?\d+(?:\.\d+)?\s*%", window)
        return match.group(0).strip() if match else ""

    def _caption_column_measure(
        self,
        blob: str,
        caption: str,
        neighbors: Sequence[str] = (),
    ) -> str:
        """Measure painted above ``caption``, not a status count beside it.

        The host text keeps ``סה"כ`` on one line with the card title, so the
        line above that string is not this column. The number is the box
        directly above the caption, closer to it than to the status captions.
        A grid or table total is not this leaf. ``0`` is a real total. A
        grouped number is returned whole.
        """
        wanted = _fold_quotes(caption)
        if wanted not in _fold_quotes(blob):
            return ""
        script = """(payload) => {
          const markRe = /[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069\\u200b\\u200c\\u200d\\u2060\\ufeff\\u00ad]/;
          const normalize = (raw) => {
            let out = '';
            const map = [];
            const source = raw || '';
            for (let i = 0; i < source.length; i++) {
              const ch = source[i];
              if (markRe.test(ch)) continue;
              let next = ch;
              if (ch === '\\u05f4' || ch === '\\u201c' || ch === '\\u201d' || ch === '\\u201e') next = '"';
              else if (ch === '\\u05f3' || ch === '\\u2018' || ch === '\\u2019') next = "'";
              else if (ch === '\\u00a0' || ch === '\\u202f') next = ' ';
              map.push(i);
              out += next;
            }
            return { out, map };
          };
          const blocked = (node) => {
            let el = node.parentElement;
            while (el) {
              const role = ((el.getAttribute && el.getAttribute('role')) || '').toLowerCase();
              const tag = (el.tagName || '').toLowerCase();
              if (
                role === 'grid' || role === 'table' || role === 'columnheader' ||
                role === 'rowheader' || tag === 'table' || tag === 'th'
              ) return true;
              el = el.parentElement;
            }
            return false;
          };
          const root = document.body || document.documentElement;
          if (!root) return { ok: false };
          const wanted = normalize(payload.caption || '').out.trim();
          if (!wanted) return { ok: false };
          const rangesFor = (label) => {
            const rects = [];
            if (!label) return rects;
            const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
            let node;
            while ((node = walker.nextNode())) {
              if (blocked(node)) continue;
              const norm = normalize(node.nodeValue || '');
              let from = 0;
              while (from < norm.out.length) {
                const at = norm.out.indexOf(label, from);
                if (at < 0) break;
                const after = at + label.length;
                const beforeOk = at === 0 || !/[\\u0590-\\u05FF]/.test(norm.out[at - 1]);
                const afterOk = after >= norm.out.length || !/[\\u0590-\\u05FF]/.test(norm.out[after]);
                if (beforeOk && afterOk) {
                  try {
                    const range = document.createRange();
                    range.setStart(node, norm.map[at]);
                    range.setEnd(node, norm.map[after - 1] + 1);
                    const boxes = range.getClientRects();
                    for (const rect of boxes) {
                      if (rect.width < 2 || rect.height < 2 || rect.width > 96) continue;
                      if (rect.bottom <= 0 || rect.right <= 0) continue;
                      rects.push({
                        left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom,
                      });
                    }
                  } catch (err) {}
                }
                from = at + label.length;
              }
            }
            return rects;
          };
          const measureText = (value) => {
            const text = value.replace(/[ \\u00a0\\u202f,]/g, '');
            return /^-?\\d+(?:\\.\\d+)?$/.test(text);
          };
          const measures = [];
          const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
          let node;
          while ((node = walker.nextNode())) {
            if (blocked(node)) continue;
            const raw = node.nodeValue || '';
            if (raw.indexOf('%') >= 0) continue;
            const shown = normalize(raw).out.trim();
            if (!shown || !measureText(shown)) continue;
            try {
              const range = document.createRange();
              range.selectNodeContents(node);
              const rect = range.getBoundingClientRect();
              if (rect.width < 2 || rect.height < 2 || rect.width > 180) continue;
              if (rect.bottom <= 0 || rect.right <= 0) continue;
              measures.push({
                text: shown, left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom,
              });
            } catch (err) {}
          }
          const captions = rangesFor(wanted);
          if (!captions.length || !measures.length) return { ok: false };
          const neighborRects = [];
          for (const label of payload.neighbors || []) {
            const folded = normalize(label).out.trim();
            for (const rect of rangesFor(folded)) neighborRects.push(rect);
          }
          const mid = (rect) => ({
            x: (rect.left + rect.right) / 2,
            y: (rect.top + rect.bottom) / 2,
          });
          let best = null;
          for (const cap of captions) {
            for (const measure of measures) {
              const verticalOverlap = Math.min(measure.bottom, cap.bottom) - Math.max(measure.top, cap.top);
              const above = measure.bottom <= cap.top + 8 && cap.top - measure.bottom <= 48;
              const beside = verticalOverlap > 0;
              if (!above && !beside) continue;
              if (above) {
                const overlap = Math.min(measure.right, cap.right + 10) - Math.max(measure.left, cap.left - 10);
                if (overlap <= 0) continue;
              }
              const fromCap = Math.hypot(mid(measure).x - mid(cap).x, mid(measure).y - mid(cap).y);
              if (beside && Math.abs(mid(measure).x - mid(cap).x) > 120) continue;
              let closer = true;
              for (const neighbor of neighborRects) {
                if (Math.abs(mid(measure).y - mid(neighbor).y) > 40) continue;
                const fromNeighbor = Math.hypot(
                  mid(measure).x - mid(neighbor).x,
                  mid(measure).y - mid(neighbor).y,
                );
                if (fromNeighbor <= fromCap) {
                  closer = false;
                  break;
                }
              }
              if (!closer) continue;
              if (!best || fromCap < best.fromCap) best = { text: measure.text, fromCap };
            }
          }
          if (!best) return { ok: false };
          return { ok: true, text: best.text };
        }"""
        payload = {
            "caption": wanted,
            "neighbors": [str(label) for label in neighbors],
        }
        for frame in self.page.frames:
            try:
                found = frame.evaluate(script, payload)
            except Exception:
                continue
            if isinstance(found, dict) and found.get("ok"):
                text = found.get("text")
                return "" if text is None else str(text)
        return ""

    def _truncated_caption_measure(self, blob: str, label: str) -> str:
        """Measure above a caption the visual shortened with an ellipsis.

        ``נפתחו פיזית באופן מלא`` is painted as ``נפתחו מלא …``. The number
        on the line above that shortening is the column. ``0`` stays ``0``.
        """
        wanted = [word for word in _fold_quotes(label).split() if word]
        if len(wanted) < 2:
            return ""
        lines = [_plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        for index, line in enumerate(lines):
            folded = _fold_quotes(line).replace("…", " ").replace("...", " ")
            words = [word for word in folded.split() if word]
            if len(words) < 2 or words[0] != wanted[0]:
                continue
            if any(word not in wanted for word in words):
                continue
            if index > 0 and _measure_text(lines[index - 1]):
                return lines[index - 1]
        return ""

    def _read_donut_measures(self, expected: dict, blob: str) -> dict:
        """Leaves inside a donut whose YAML key is not the visual title."""
        labels = self._donut_measure_labels(expected)
        found: dict = {}
        if "status" in expected:
            status = ""
            for token in re.findall(
                r"[\u0590-\u05FF][\u0590-\u05FF\"'״׳]{0,16}",
                _fold_quotes(blob),
            ):
                status = token
                break
            found["status"] = status
        if "percentage" in expected:
            match = re.search(r"-?\d+(?:\.\d+)?\s*%", blob)
            found["percentage"] = match.group(0) if match else ""
        if "count" in expected:
            without = re.sub(r"-?\d+(?:\.\d+)?\s*%", " ", blob)
            match = re.search(r"-?\d[\d,.\u00a0\u202f ]*", without)
            found["count"] = match.group(0).strip() if match else ""
        for child, child_expected in expected.items():
            if child in {
                "type",
                "status",
                "count",
                "percentage",
                "title",
                "tab_name",
                "active_tab",
            }:
                continue
            if isinstance(child_expected, dict):
                nested = {}
                for leaf in child_expected:
                    if leaf in {"type", "tab_name", "active_tab", "title"}:
                        continue
                    label = self._filter_role_name(str(leaf))
                    near = self._metric_near(blob, label, "digit")
                    if not near:
                        near = self._truncated_caption_measure(blob, label)
                    nested[leaf] = near
                found[child] = nested
                continue
            label = self._filter_role_name(str(child))
            if "אחוז" in _fold_quotes(label):
                found[child] = self._percent_near_label(blob, label)
                continue
            if str(child) == "סך_הכל":
                # Column above the painted totals caption. Line pairing can take a status 0.
                found[child] = self._caption_column_measure(
                    blob,
                    'סה"כ',
                    (
                        "נפתחו פיזית באופן מלא",
                        "נפתחו מלא",
                        "מקוון",
                        "קפסולות",
                        "למידה בקפסולות",
                        "סגורים",
                        "סיום לימודים",
                    ),
                )
                continue
            near = self._metric_near(blob, label, "digit")
            found[child] = near or self._donut_callout_number(blob, labels)
        return found

    def _read_typed_visual(self, key: str, expected: dict) -> dict:
        """Donut, gauge, or card. A Hebrew key is the visual title."""
        title = self._hebrew_label(key)
        kind = expected.get("type")
        if kind == "gauge":
            scale = {"minimum": None, "value": None, "maximum": None}
            if title:
                try:
                    scale = self._kpi().scale(title)
                except Exception:
                    scale = {"minimum": None, "value": None, "maximum": None}
            blob = ""
            try:
                blob = self._blob_for_schema(key, expected)
            except Exception:
                blob = ""
            found: dict = {}
            line_numbers = self._numbers_after_title(title) if title else []
            mapping = (
                ("min", "minimum", 0),
                ("value", "value", 1),
                ("max", "maximum", 2),
            )
            for yaml_key, scale_key, slot in mapping:
                if yaml_key not in expected:
                    continue
                number = scale.get(scale_key)
                if slot < len(line_numbers):
                    number = line_numbers[slot]
                found[yaml_key] = "" if number is None else number
            return found
        if kind == "card":
            found = {}
            if "value" in expected:
                if title:
                    try:
                        found["value"] = self._kpi().number(title)
                        return found
                    except Exception:
                        pass
                if "value" not in found:
                    numbers = self._numbers_after_title(title or "")
                    found["value"] = numbers[0] if numbers else ""
            return found
        if kind == "donut" and not title:
            blob = self._donut_measure_blob(key, expected)
            return self._read_donut_measures(expected, blob)
        blob = self._blob_for_schema(key, expected)
        window = self._slice_after_title(blob, title or "")
        if title and not re.search(r"\d", window):
            try:
                body = self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""
            except Exception:
                body = blob
            window = self._slice_after_title(body, title)
        found = {}
        if "status" in expected:
            status = ""
            for token in re.findall(
                r"[\u0590-\u05FF][\u0590-\u05FF\"'״׳]{0,16}",
                _fold_quotes(window),
            ):
                if title and token in _fold_quotes(title):
                    continue
                status = token
                break
            found["status"] = status
        if "percentage" in expected:
            match = re.search(r"-?\d+(?:\.\d+)?\s*%", window)
            found["percentage"] = match.group(0) if match else ""
        if "count" in expected:
            without = re.sub(r"-?\d+(?:\.\d+)?\s*%", " ", window)
            match = re.search(r"-?\d[\d,.\u00a0\u202f ]*", without)
            found["count"] = match.group(0).strip() if match else ""
        for child, child_expected in expected.items():
            if child in {"type", "status", "count", "percentage"}:
                continue
            if isinstance(child_expected, dict):
                nested = {}
                for leaf in child_expected:
                    if leaf in {"type", "tab_name", "active_tab", "title"}:
                        continue
                    nested[leaf] = self._metric_near(
                        blob, self._filter_role_name(leaf), "digit"
                    )
                found[child] = nested
        return found

    def _text_lines(self, blob: str) -> list[str]:
        """Non-empty lines of a visual or report blob."""
        return [line for line in (_plain(item) for item in str(blob).splitlines()) if line]

    def _title_span(self, lines: list[str], index: int, title: str) -> int:
        """1 or 2 when ``title`` starts at ``index``. Wrapped titles use two lines."""
        wanted = _fold_quotes(title)
        if _fold_quotes(lines[index]) == wanted:
            return 1
        if index + 1 < len(lines):
            joined = _fold_quotes(f"{lines[index]} {lines[index + 1]}")
            if joined == wanted:
                return 2
        return 0

    def _slice_after_title(self, blob: str, title: str) -> str:
        """Lines that follow a title until the next multi-word title."""
        if not title:
            return blob
        lines = self._text_lines(blob)
        for index in range(len(lines)):
            span = self._title_span(lines, index, title)
            if not span:
                continue
            window: list[str] = []
            for line in lines[index + span :]:
                if not re.search(r"\d", line) and len(line.split()) >= 2:
                    break
                window.append(line)
                if len(window) >= 6:
                    break
            return "\n".join(window)
        return ""

    def _numbers_after_title(self, title: str) -> list[str]:
        """Numbers in the report lines that follow ``title``."""
        if not title:
            return []
        try:
            blob = self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""
        except Exception:
            return []
        window = self._slice_after_title(blob, title)
        numbers: list[str] = []
        for line in self._text_lines(window):
            cleaned = re.sub(r"-?\d+(?:\.\d+)?\s*%", " ", line)
            numbers.extend(re.findall(r"-?\d+(?:\.\d+)?", cleaned.replace(",", "")))
        return numbers

    def _read_name_list(self, key: str) -> list[str]:
        """Visible non-numeric lines for a string list such as authority names."""
        title = self._filter_role_name(key)
        node = self._visible_text(title)
        host = None
        if node is not None:
            climbed = node.locator(_VISUAL_XPATH)
            try:
                host = climbed.first if climbed.count() > 0 else node
            except Exception:
                host = node
        if host is None:
            raise AssertionError(f"{key}: list was not visible")
        names: list[str] = []
        grid = host.get_by_role("grid")
        try:
            has_grid = grid.count() > 0
        except Exception:
            has_grid = False
        if has_grid:
            rows = collect_virtualized_rows(
                grid.first,
                self._read_screen3_visible,
                lambda row: "\x1f".join(str(value) for value in row.values()),
                timeout_ms=self.timeout,
            )
            for row in rows:
                for value in row.values():
                    text = _plain(value)
                    if self._is_list_chrome(text):
                        continue
                    names.append(text)
            if names:
                return names
        try:
            blob = host.inner_text(timeout=self.timeout) or ""
        except Exception as exc:
            raise AssertionError(f"{key}: list was not visible") from exc
        folded_title = _fold_quotes(title)
        for line in blob.splitlines():
            text = _plain(line)
            if (
                not text
                or _fold_quotes(text) == folded_title
                or self._is_list_chrome(text)
            ):
                continue
            names.append(text)
        return names

    def _is_list_chrome(self, text: str) -> bool:
        """Row-select and scroll labels are not authority names."""
        folded = _fold_quotes(text).casefold()
        if not folded or _measure_text(text):
            return True
        return folded in {
            "בחר שורה",
            "בחירת שורה",
            "select row",
            "גלול למעלה",
            "גלול למטה",
            "גלול שמאלה",
            "גלול ימינה",
        }

    def _read_summary(self, key: str, expected: dict) -> dict:
        """Scalar leaves and nested groups. English keys are containers, not titles."""
        title = self._hebrew_label(key)
        if title:
            blob = self._visual_blob(title)
        else:
            try:
                blob = self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""
            except Exception as exc:
                raise AssertionError(f"{key} was not visible") from exc
        if not _plain(blob):
            raise AssertionError(f"{key} was not visible")
        return self._fill_summary(expected, blob)

    def _fill_fraction(self, key: str, expected: dict, blob: str) -> dict:
        """``מונה`` and ``מכנה`` are the numbers after the group label.

        The label is the group key. A ``258 / 259`` pair is used when the
        numbers are not on their own lines. Other leaves, including a name
        list, use the summary walk.
        """
        rest = {
            child: value
            for child, value in expected.items()
            if child not in {"מונה", "מכנה"}
        }
        found = self._fill_summary(rest, blob) if rest else {}
        label = _fold_quotes(self._filter_role_name(key))
        lines = [_plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        numbers: list[str] = []
        for index, line in enumerate(lines):
            if _fold_quotes(line) != label:
                continue
            cursor = index + 1
            while cursor < len(lines) and _measure_text(lines[cursor]):
                numbers.append(lines[cursor])
                cursor += 1
            break
        if len(numbers) < 2:
            slash = re.search(r"(\d+)\s*/\s*(\d+)", blob)
            if slash:
                numbers = [slash.group(1), slash.group(2)]
        if "מונה" in expected:
            found["מונה"] = numbers[0] if numbers else ""
        if "מכנה" in expected:
            found["מכנה"] = numbers[1] if len(numbers) > 1 else ""
        return found

    def _summary_scope(self, key: str, fallback: str) -> str:
        """Text of the visual named by a Hebrew key, else the parent blob."""
        if not self._hebrew_label(key):
            return fallback
        try:
            local = self._visual_blob(self._filter_role_name(key))
        except Exception:
            return fallback
        if not re.search(r"\d", local):
            return fallback
        return local

    def _holiday_authority_count(self, blob: str) -> str:
        """Count in the 'holiday or Sabbath' caption under the survey card.

        The caption is a sibling of the ``1/14`` line, so the card visual's
        own text often stops at that fraction.
        """
        script = r"""() => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const hits = [];
          const visit = (root) => {
            const nodes = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const el of nodes) {
              const bits = [
                el.getAttribute && el.getAttribute('title'),
                el.getAttribute && el.getAttribute('aria-label'),
                el.childElementCount === 0 ? (el.innerText || el.textContent || '') : '',
              ];
              for (const bit of bits) {
                const text = clean(bit);
                if (!text || text.length > 180) continue;
                if (text.includes('שבת') || text.includes('חג')) hits.push(text);
              }
              if (el.shadowRoot) visit(el.shadowRoot);
            }
          };
          visit(document);
          return hits.slice(0, 30);
        }"""
        texts = [re.sub(r"\s+", " ", _plain(blob))]
        for frame in self.page.frames:
            try:
                found = frame.evaluate(script) or []
            except Exception:
                continue
            if isinstance(found, list):
                texts.extend(str(item) for item in found)
        patterns = (
            r"מתוך\S*\s+(\d+)\s+רשויות",
            r"(\d+)\s+מתוך\S*\s+רשויות",
            r"מתוך\S*\s+(\d+)",
            r"(\d+)\s+מתוך",
        )
        ranked = sorted(
            texts,
            key=lambda text: ("שבת" in text or "חג" in text, "רשויות" in text),
            reverse=True,
        )
        for text in ranked:
            if "שבת" not in text and "חג" not in text:
                continue
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    return match.group(1)
            digit = re.search(r"\d+", text)
            if digit and "רשויות" in text:
                return digit.group(0)
        return ""

    def _fill_summary(self, expected: dict, blob: str) -> dict:
        """Walk a summary mapping. ``type`` and locator keys are omitted."""
        found: dict = {}
        slash = re.search(r"(\d+)\s*/\s*(\d+)", str(blob))
        if slash and "ערך" in expected:
            found["ערך"] = slash.group(1)
            for child in expected:
                plain_key = _plain(str(child))
                if plain_key.startswith("מתוך") and not plain_key.startswith("מתוכן"):
                    found[child] = slash.group(2)
            holiday_count = self._holiday_authority_count(blob)
            if holiday_count:
                for child in expected:
                    if _plain(str(child)).startswith("מתוכן"):
                        found[child] = holiday_count
        for child, child_expected in expected.items():
            if child in found:
                continue
            if child in {"type", "title", "tab_name", "active_tab"} or child_expected is None:
                continue
            label = self._filter_role_name(child)
            if isinstance(child_expected, dict) and child_expected.get("type") in {
                "donut",
                "gauge",
                "card",
            }:
                found[child] = self._read_typed_visual(child, child_expected)
            elif isinstance(child_expected, dict):
                local = self._summary_scope(child, blob)
                if "מונה" in child_expected or "מכנה" in child_expected:
                    found[child] = self._fill_fraction(child, child_expected, local)
                else:
                    found[child] = self._fill_summary(child_expected, local)
            elif isinstance(child_expected, list) and (
                not child_expected or isinstance(child_expected[0], str)
            ):
                found[child] = self._read_name_list(child)
            else:
                kind = "text" if isinstance(child_expected, str) else "digit"
                local = self._summary_scope(child, blob)
                if child in {"מונה", "מכנה"}:
                    slash = re.search(r"(\d+)\s*/\s*(\d+)", local)
                    if slash:
                        found[child] = slash.group(1 if child == "מונה" else 2)
                        continue
                if kind == "text":
                    picked = self._text_after(local, label)
                    if (
                        isinstance(child_expected, str)
                        and child_expected.startswith("[")
                        and not str(picked).startswith("[")
                    ):
                        wider = self._text_after(blob, label)
                        if str(wider).startswith("["):
                            picked = wider
                        else:
                            picked = self._bracket_near_label(label) or picked
                    found[child] = picked
                    continue
                if child == "רשויות_הזינו_את_הסקר":
                    found[child] = self._survey_filled_count(local or blob)
                    continue
                if child == "רשויות_מתוך":
                    found[child] = self._survey_out_of_count(local or blob)
                    continue
                found[child] = self._metric_near(local, label, kind)
        return found

    def _survey_filled_count(self, blob: str) -> str:
        """Painted Screen 4 survey count. Empty when the card has no digit."""
        caption = "רשויות הזינו את הסקר"
        texts = [_fold_quotes(blob)]
        try:
            visual = self._visual_blob(caption)
        except Exception:
            visual = ""
        if visual:
            texts.append(_fold_quotes(visual))
        try:
            body = self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""
        except Exception:
            body = ""
        if body:
            texts.append(_fold_quotes(body))
        for text in texts:
            match = re.search(r"(\d+)\s+רשויות מתוך", text)
            if match:
                return match.group(1)
            picked = self._metric_near(text, caption, "digit")
            if picked and re.search(r"\d", str(picked)):
                digits = re.search(r"-?\d+", str(picked).replace(",", ""))
                if digits:
                    return digits.group(0)
        node = self._visible_text(caption)
        host = None
        if node is not None:
            climbed = node.locator(_VISUAL_XPATH)
            try:
                if climbed.count() > 0:
                    host = climbed.first
            except Exception:
                host = node
        if host is None:
            host = node
        if host is not None:
            value_nodes = host.locator("text.value, text.value tspan, svg text, svg tspan")
            try:
                count = min(value_nodes.count(), 12)
            except Exception:
                count = 0
            for index in range(count):
                try:
                    raw = _plain(value_nodes.nth(index).text_content(timeout=500) or "")
                except Exception:
                    continue
                digits = re.search(r"-?\d+", raw.replace(",", ""))
                if digits:
                    return digits.group(0)
            svg = host.locator("svg")
            try:
                if svg.count() > 0:
                    painted = self._digit_text(svg)
                    if painted:
                        digits = re.search(r"-?\d+", painted.replace(",", ""))
                        if digits:
                            return digits.group(0)
            except Exception:
                pass
        return ""

    def _survey_out_of_count(self, blob: str) -> str:
        """Total beside רשויות מתוך on the Screen 4 survey card."""
        texts = [_fold_quotes(blob)]
        try:
            visual = self._visual_blob("רשויות הזינו את הסקר")
        except Exception:
            visual = ""
        if visual:
            texts.append(_fold_quotes(visual))
        try:
            body = self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""
        except Exception:
            body = ""
        if body:
            texts.append(_fold_quotes(body))
        for text in texts:
            match = re.search(r"רשויות מתוך\s+(\d+)", text)
            if match:
                return match.group(1)
        return self._metric_near(blob, "רשויות מתוך", "digit")

    def _bracket_near_label(self, label: str) -> str:
        """Bracketed caption closest to ``label``, such as a policy card."""
        script = r"""(roleName) => {
          const clean = (value) => (value || '')
            .replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u200c\u200d\ufeff]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
          const wanted = clean(roleName);
          const labels = [];
          const brackets = [];
          const visit = (root) => {
            const nodes = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const el of nodes) {
              const raw = el.textContent || '';
              const titled = (el.getAttribute && (el.getAttribute('title') || el.getAttribute('aria-label'))) || '';
              const text = clean(raw.length <= 80 ? raw : titled);
              if (!text || text.length > 80) {
                if (el.shadowRoot) visit(el.shadowRoot);
                continue;
              }
              const rect = el.getBoundingClientRect();
              if (rect.width < 2 || rect.height < 2) {
                if (el.shadowRoot) visit(el.shadowRoot);
                continue;
              }
              if (text === wanted) labels.push(rect);
              const bracket = text.match(/\[[^\]]+\]/);
              if (bracket) brackets.push({ text: bracket[0], rect });
              else if (text.includes('פעילות') && text.length <= 40) {
                const phrase = text.match(/פעילות[^\[\]|]{0,24}/);
                if (phrase) brackets.push({ text: '[' + phrase[0].trim() + ']', rect });
              }
              if (el.shadowRoot) visit(el.shadowRoot);
            }
          };
          visit(document);
          let best = '';
          let bestDist = 240;
          for (const rect of labels) {
            const lcx = rect.left + rect.width / 2;
            const lcy = rect.top + rect.height / 2;
            for (const item of brackets) {
              const box = item.rect;
              const dist = Math.hypot(
                (box.left + box.width / 2) - lcx,
                (box.top + box.height / 2) - lcy
              );
              if (dist < bestDist) {
                bestDist = dist;
                best = item.text;
              }
            }
          }
          return best;
        }"""
        frames = sorted(
            self.page.frames,
            key=lambda frame: "sandbox" not in (frame.url or "").lower(),
        )
        for frame in frames:
            try:
                picked = _plain(frame.evaluate(script, label) or "")
            except Exception:
                continue
            if picked.startswith("["):
                return picked
        return ""

    def _text_after(self, blob: str, label: str) -> str:
        """Short text token that follows ``label`` and is not only a number."""
        folded = _fold_quotes(blob).replace('"', "").replace("'", "")
        label_folded = _fold_quotes(label).replace('"', "").replace("'", "")
        first_after = ""
        first_start = -1
        for match in re.finditer(re.escape(label_folded), folded):
            after = folded[match.end() : match.end() + 120]
            if not first_after:
                first_after = after
                first_start = match.start()
            bracket = re.search(r"\[[^\]]+\]", after)
            if bracket:
                return _plain(bracket.group(0))
        if not first_after:
            return ""
        token = re.search(r"[\u0590-\u05FF]{2,12}", first_after)
        if token and len(token.group(0)) <= 6:
            return _plain(token.group(0))
        if first_start > 0:
            before = folded[max(0, first_start - 40) : first_start]
            prior = re.findall(r"[\u0590-\u05FF]{2,6}", before)
            if prior:
                return prior[-1]
        return _plain(token.group(0)) if token else ""

    def _view_mode_is_table(self, block: dict) -> bool:
        """True when the block's ``view_mode`` is Show as a table."""
        mode = block.get("view_mode") if isinstance(block, dict) else None
        if not isinstance(mode, str):
            return False
        return self._show_table_pattern().search(mode) is not None

    def _header_folds(self, raw: str) -> set[str]:
        """Folded forms of one header, including a wrapped label."""
        first = raw.splitlines()[0] if raw.splitlines() else raw
        found = {_fold_header(first), _loose_header(first)}
        joined = _fold_header(_join_cell(raw))
        if joined:
            found.add(joined)
            found.add(_loose_header(joined))
        found.discard("")
        return found

    def _named_control(self, label: str) -> Locator | None:
        """Visible tab, button, or text node named ``label``.

        The lookup order matches ``_click_named``. A selected tab wins
        when ``aria-selected`` is present.
        """
        frame = self._report_frame()
        fallback: Locator | None = None
        for variant in _quote_spellings(str(label)) or (str(label),):
            for role in ("tab", "button", "option", "menuitem", "link"):
                nodes = frame.get_by_role(role, name=variant, exact=False)
                try:
                    count = min(nodes.count(), 8)
                except Exception:
                    continue
                for index in range(count):
                    node = nodes.nth(index)
                    try:
                        if not node.is_visible():
                            continue
                        selected_attr = node.get_attribute("aria-selected")
                    except Exception:
                        continue
                    if selected_attr == "true":
                        return node
                    if fallback is None:
                        fallback = node
            if fallback is not None:
                return fallback
            text = frame.get_by_text(variant, exact=True)
            found = self._first_visible_node(text)
            if found is not None:
                return found
        return fallback

    def _required_header_keys(self, headers: Sequence[str] | None) -> list[str]:
        """Schema headers that must appear together. ``רשות`` is not enough."""
        skip = {"רשות", "type", "title", "tab_name", "active_tab"}
        required: list[str] = []
        for header in headers or []:
            key = str(header)
            if key in skip or key in required:
                continue
            required.append(key)
        return required

    def _header_key_folds(self, header: str) -> set[str]:
        """Folded forms of one schema header, including its spaced label."""
        folds = self._header_folds(str(header))
        folds.update(self._header_folds(self._filter_role_name(str(header))))
        folds.discard("")
        return folds

    def _header_line_pattern(self, header: str) -> re.Pattern[str]:
        """Line-anchored text of one schema header, spaced or underscored."""
        labels: list[str] = []
        for label in (str(header), self._filter_role_name(str(header))):
            cleaned = " ".join(label.split())
            if cleaned and cleaned not in labels:
                labels.append(cleaned)
        body = "|".join(re.escape(label) for label in labels)
        return re.compile(rf"(?:^|\n)\s*(?:{body})\s*(?:\n|$)")

    def _visible_header_folds(self, root: Locator) -> set[str]:
        """Folded visible column headers inside ``root``."""
        found: set[str] = set()
        nodes = root.get_by_role("columnheader")
        try:
            count = min(nodes.count(), 40)
        except Exception:
            return found
        for index in range(count):
            node = nodes.nth(index)
            try:
                if not node.is_visible():
                    continue
                raw = node.inner_text(timeout=500) or ""
            except Exception:
                continue
            found.update(self._header_folds(raw))
        found.discard("")
        return found

    def _folds_cover_headers(self, found: set[str], headers: Sequence[str] | None) -> bool:
        """True when ``found`` includes every schema header except ``רשות``."""
        required = self._required_header_keys(headers)
        if not required:
            return False
        for header in required:
            if not (self._header_key_folds(header) & found):
                return False
        return True

    def _visible_data_grids(self, root: Locator) -> list[Locator]:
        """Visible grid, table, and treegrid nodes inside ``root``."""
        found: list[Locator] = []
        nodes = root.locator("[role='grid'], [role='table'], [role='treegrid']")
        try:
            count = min(nodes.count(), 40)
        except Exception:
            return found
        for index in range(count):
            node = nodes.nth(index)
            try:
                if node.is_visible():
                    found.append(node)
            except Exception:
                continue
        return found

    def _box_covers_tab(self, region: dict, box: dict) -> bool:
        """True when ``region`` is a page-level ancestor of the tab."""
        tab_bottom = box["y"] + box["height"]
        return region["y"] < box["y"] - 120 and region["y"] + region["height"] > tab_bottom

    def _tab_box_and_scope(self, tab_name: str) -> tuple[dict | None, Locator | None]:
        """Selected tab box, and a panel scope that is not a page ancestor.

        The report frame is the scope when the tab has no tighter panel.
        """
        frame = self._report_frame()
        selected = self._named_control(tab_name)
        if selected is None:
            return None, None
        try:
            box = selected.bounding_box()
        except Exception:
            box = None
        if box is None:
            return None, None
        scope: Locator = frame
        try:
            controls = selected.get_attribute("aria-controls") or ""
        except Exception:
            controls = ""
        control_id = controls.split()[0] if controls.split() else ""
        if not control_id:
            return box, scope
        safe = control_id.replace("\\", "\\\\").replace("'", "\\'")
        panel = frame.locator(f"[id='{safe}']")
        try:
            if panel.count() > 0 and panel.first.is_visible():
                region = panel.first.bounding_box()
                if region is not None and not self._box_covers_tab(region, box):
                    scope = panel.first
        except Exception:
            pass
        return box, scope

    def _await_tab_measure_grid(
        self, tab_name: str, distinctive: set[str]
    ) -> Locator | None:
        """Visible tab grid whose headers include the golden measure.

        A grid that only shows ``סה\"כ אירועים`` is not a match. The wait
        stays inside the page timeout.
        """
        deadline = time.monotonic() + self.timeout / 1000
        while True:
            for visual in self._visuals_under_tab(tab_name):
                for role in ("grid", "table", "treegrid"):
                    nodes = visual.get_by_role(role)
                    try:
                        count = min(nodes.count(), 8)
                    except Exception:
                        continue
                    for index in range(count):
                        candidate = nodes.nth(index)
                        try:
                            if not candidate.is_visible():
                                continue
                        except Exception:
                            continue
                        if self._grid_matches_distinctive(candidate, distinctive):
                            return candidate
            if time.monotonic() >= deadline:
                return None
            self.page.wait_for_timeout(250)

    def _visuals_under_tab(self, tab_name: str) -> list[Locator]:
        """Visible visuals under the tab, closest first.

        A container whose box covers the tab from above is skipped. The
        report frame itself is not a visual.
        """
        box, scope = self._tab_box_and_scope(tab_name)
        if box is None or scope is None:
            return []
        containers = scope.locator("[class*='visualContainer']")
        try:
            count = min(containers.count(), 40)
        except Exception:
            return []
        tab_bottom = box["y"] + box["height"]
        tab_right = box["x"] + box["width"]
        ranked: list[tuple[float, int, Locator]] = []
        for index in range(count):
            node = containers.nth(index)
            try:
                if not node.is_visible():
                    continue
                region = node.bounding_box()
            except Exception:
                continue
            if region is None or self._box_covers_tab(region, box):
                continue
            below = region["y"] >= tab_bottom - 8
            overlaps_x = (
                region["x"] < tab_right + 8 and region["x"] + region["width"] > box["x"] - 8
            )
            if below:
                if not overlaps_x:
                    continue
            elif region["y"] + region["height"] < tab_bottom - 4 or not overlaps_x:
                continue
            ranked.append((max(0.0, region["y"] - tab_bottom), index, node))
        ranked.sort(key=lambda item: (item[0], item[1]))
        return [node for _, _, node in ranked]

    def _node_covers_headers(self, root: Locator, headers: Sequence[str] | None) -> bool:
        """True when visible column headers in ``root`` cover ``headers``."""
        return self._folds_cover_headers(self._visible_header_folds(root), headers)

    def _read_target_for_headers(
        self, root: Locator, headers: Sequence[str] | None
    ) -> Locator | None:
        """Grid to read inside a visual that covers ``headers``.

        A single child grid that covers the set is that grid. When several
        children cover it, the smallest one is the matrix and the wrapper
        is not. When the headers are split across children, the visual
        itself is the read target.
        """
        if not self._node_covers_headers(root, headers):
            return None
        covering = [
            grid
            for grid in self._visible_data_grids(root)
            if grid != root and self._node_covers_headers(grid, headers)
        ]
        best: Locator | None = None
        best_area: float | None = None
        for grid in covering:
            try:
                region = grid.bounding_box()
            except Exception:
                continue
            if region is None:
                continue
            area = float(region["width"] * region["height"])
            if best_area is None or area < best_area:
                best = grid
                best_area = area
        if best is not None:
            return best
        return root

    def _active_tab_root(
        self, tab_name: str, headers: Sequence[str] | None = None
    ) -> Locator | None:
        """Smallest visual under the tab that shows every schema header except ``רשות``.

        The report frame is not this region. A container whose top sits
        above the tab and whose box also covers the tab is a page-level
        ancestor and is skipped. A shared panel is not returned merely
        because it contains a grid. Headers may be split across child
        grids. Among visuals in the closest band under the tab, the
        smallest one wins.
        """
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return None
        tab_bottom = box["y"] + box["height"]
        ranked: list[tuple[float, float, Locator]] = []
        for node in self._visuals_under_tab(tab_name):
            if not self._node_covers_headers(node, headers):
                continue
            try:
                region = node.bounding_box()
            except Exception:
                continue
            if region is None:
                continue
            gap = max(0.0, region["y"] - tab_bottom)
            area = float(region["width"] * region["height"])
            ranked.append((gap, area, node))
        if not ranked:
            return None
        closest = min(item[0] for item in ranked)
        near = [item for item in ranked if item[0] <= closest + 24]
        near.sort(key=lambda item: item[1])
        return near[0][2]

    def _covering_grid_below_tab(
        self, tab_name: str, headers: Sequence[str] | None
    ) -> Locator | None:
        """Closest covering grid below the tab when no visual container qualifies.

        A grid elsewhere in the frame is not selected. The smallest grid
        in the closest band wins, so a page-level wrapper loses.
        """
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return None
        tab_bottom = box["y"] + box["height"]
        tab_right = box["x"] + box["width"]
        ranked: list[tuple[float, float, Locator]] = []
        for grid in self._visible_data_grids(self._report_frame()):
            if not self._node_covers_headers(grid, headers):
                continue
            try:
                region = grid.bounding_box()
            except Exception:
                continue
            if region is None or self._box_covers_tab(region, box):
                continue
            overlaps_x = (
                region["x"] < tab_right + 8 and region["x"] + region["width"] > box["x"] - 8
            )
            if not overlaps_x or region["y"] + region["height"] < tab_bottom - 4:
                continue
            gap = max(0.0, region["y"] - tab_bottom)
            area = float(region["width"] * region["height"])
            ranked.append((gap, area, grid))
        if not ranked:
            return None
        closest = min(item[0] for item in ranked)
        near = [item for item in ranked if item[0] <= closest + 24]
        near.sort(key=lambda item: item[1])
        return near[0][2]

    def _tab_has_visual(self, tab_name: str) -> bool:
        """True when a visual sits under the tab, before its grid has painted."""
        return bool(self._visuals_under_tab(tab_name))

    def _mark_tab_visuals(self, tab_name: str) -> Locator | None:
        """Mark visuals under the tab so a later wait stays inside them."""
        frame = self._report_frame()
        try:
            frame.locator("[data-authorities-tab-visual]").evaluate_all(
                "(els) => els.forEach((el) => el.removeAttribute('data-authorities-tab-visual'))"
            )
        except Exception:
            pass
        marked = 0
        for node in self._visuals_under_tab(tab_name):
            try:
                node.evaluate("(el) => el.setAttribute('data-authorities-tab-visual', '1')")
                marked += 1
            except Exception:
                continue
        if marked == 0:
            return None
        return frame.locator("[data-authorities-tab-visual]")

    def _await_active_tab_root(
        self, tab_name: str, headers: Sequence[str] | None
    ) -> Locator | None:
        """Wait inside the page timeout for one grid under ``tab_name``.

        The grid must show every schema header except ``רשות``. The report
        frame is not scanned. One matching header does not end the wait.
        """
        required = self._required_header_keys(headers)
        scope = self._mark_tab_visuals(tab_name)
        if scope is None or not required:
            return None
        grid = scope.locator("[role='grid'], [role='table'], [role='treegrid']")
        frame = self._report_frame()
        for header in required:
            grid = grid.filter(
                has=frame.get_by_role("columnheader").filter(
                    has_text=self._header_line_pattern(header)
                )
            )
        try:
            expect(grid.first).to_be_visible(timeout=self.timeout)
        except Exception:
            return None
        return self._active_tab_root(tab_name, headers)

    def _grid_containing_header(
        self, header: str, root: Locator | None = None
    ) -> Locator | None:
        """Nearest visible grid whose column header is this label."""
        wanted = self._header_folds(self._filter_role_name(str(header)))
        wanted.update(self._header_folds(str(header)))
        if not wanted:
            return None
        scope = root if root is not None else self._report_frame()
        nodes = scope.get_by_role("columnheader")
        try:
            count = nodes.count()
        except Exception:
            return None
        for index in range(min(count, 80)):
            node = nodes.nth(index)
            try:
                if not node.is_visible():
                    continue
                raw = node.inner_text(timeout=500) or ""
            except Exception:
                continue
            if not (wanted & self._header_folds(raw)):
                continue
            grid = node.locator(
                "xpath=ancestor::*[@role='grid' or @role='table' or @role='treegrid'][1]"
            )
            try:
                if grid.count() > 0 and grid.first.is_visible():
                    return grid.first
            except Exception:
                continue
        return None

    def _distinctive_headers(self, schema: dict) -> set[str]:
        """Folded headers that are not an identity field. A null leaf is skipped."""
        if not isinstance(schema, dict):
            return set()
        identity = set(self._identity_keys(schema))
        found: set[str] = set()
        for key, value in schema.items():
            if key in identity or value is None:
                continue
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            found.update(self._header_folds(str(key)))
            found.update(self._header_folds(self._filter_role_name(str(key))))
        found.discard("")
        return found

    def _header_candidate_texts(self, root: Locator) -> list[str]:
        """Header texts inside ``root``, including a group header above the body."""
        try:
            texts = root.evaluate(
                """(el) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const out = [];
                  const push = (value) => {
                    const text = plain(value).split('\\n')[0];
                    if (!text || text.length > 80 || out.includes(text)) return;
                    out.push(text);
                  };
                  const box = el.getBoundingClientRect();
                  const host = el.closest("[class*='visualContainer']") || el;
                  for (const node of host.querySelectorAll('*')) {
                    const role = node.getAttribute('role') || '';
                    if (role === 'gridcell' || role === 'cell' || role === 'rowheader') continue;
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 4 || rect.height < 4 || rect.height > 120) continue;
                    const above = rect.bottom >= box.top - 80 && rect.top <= box.top + 64;
                    const overlaps = rect.right >= box.left - 8 && rect.left <= box.right + 8;
                    if (!above || !overlaps) continue;
                    const labelled = node.hasAttribute('aria-label') || node.hasAttribute('title');
                    if (role !== 'columnheader' && !labelled && rect.top > box.top + 64) continue;
                    push(node.getAttribute('aria-label'));
                    push(node.getAttribute('title'));
                    if (role === 'columnheader' || rect.top <= box.top + 64) push(node.innerText);
                  }
                  return out.slice(0, 80);
                }"""
            )
        except Exception:
            return []
        if not isinstance(texts, list):
            return []
        return [str(item) for item in texts if item]

    def _grid_matches_distinctive(self, grid: Locator, wanted: set[str]) -> bool:
        """True when this grid shows one non-identity header."""
        for text in self._header_candidate_texts(grid):
            if wanted & self._header_folds(text):
                return True
        return False

    def _mark_header_visual(self, schema: dict) -> Locator | None:
        """Mark the visual that contains one distinctive header.

        The header may sit above the grid role. A container that holds
        several grids is skipped, so a page-level ancestor cannot select
        the compliance table.
        """
        frame = self._report_frame()
        try:
            frame.locator("[data-authorities-header-visual]").evaluate_all(
                "(els) => els.forEach((el) => el.removeAttribute('data-authorities-header-visual'))"
            )
        except Exception:
            pass
        identity = set(self._identity_keys(schema))
        labels: list[str] = []
        for key, value in schema.items():
            if key in identity or value is None:
                continue
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            label = self._filter_role_name(str(key))
            if label and label not in labels:
                labels.append(label)
        for label in labels:
            nodes = frame.get_by_text(label, exact=False)
            try:
                count = min(nodes.count(), 8)
            except Exception:
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    shown = _fold_quotes(node.inner_text(timeout=500) or "")
                except Exception:
                    continue
                if shown and len(shown) > len(label) + 24:
                    continue
                if shown and not (self._header_folds(shown) & self._header_folds(label)):
                    continue
                try:
                    marked = node.evaluate(
                        """(el) => {
                          document.querySelectorAll('[data-authorities-header-visual]').forEach((node) => {
                            node.removeAttribute('data-authorities-header-visual');
                          });
                          const mark = (target) => {
                            target.setAttribute('data-authorities-header-visual', '1');
                            return true;
                          };
                          const gridsOf = (host) => host.querySelectorAll(
                            "[role='grid'], [role='table'], [role='treegrid']"
                          );
                          let parent = el;
                          while (parent) {
                            const cls = parent.className ? String(parent.className) : '';
                            if (cls.includes('visualContainer')) {
                              const grids = gridsOf(parent);
                              if (grids.length === 1) return mark(grids[0]);
                            }
                            parent = parent.parentElement;
                          }
                          const grid = el.closest(
                            "[role='grid'], [role='table'], [role='treegrid']"
                          );
                          if (grid) return mark(grid);
                          parent = el;
                          while (parent) {
                            const cls = parent.className ? String(parent.className) : '';
                            if (cls.includes('visualContainer')) {
                              if (parent.querySelector("[class*='pivotTableCell'], [role='row']")) {
                                return mark(parent);
                              }
                            }
                            parent = parent.parentElement;
                          }
                          return false;
                        }"""
                    )
                except Exception:
                    marked = False
                if not marked:
                    continue
                chosen = frame.locator("[data-authorities-header-visual='1']")
                try:
                    if chosen.count() > 0 and chosen.first.is_visible():
                        return chosen.first
                except Exception:
                    continue
        return None

    def _visual_for_headers(self, schema: dict) -> Locator | None:
        """Grid whose headers include a non-identity schema column.

        A grid that only shares an identity field such as ``רשות`` is not
        eligible. One matching header is enough, including a group header
        in the top band that is not ``role=columnheader``.
        """
        wanted = self._distinctive_headers(schema)
        if not wanted:
            return None
        frame = self._report_frame()
        marked = self._mark_header_visual(schema)
        if marked is not None:
            return marked
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            try:
                count = min(nodes.count(), 40)
            except Exception:
                continue
            for index in range(count):
                grid = nodes.nth(index)
                try:
                    if not grid.is_visible():
                        continue
                except Exception:
                    continue
                if self._grid_matches_distinctive(grid, wanted):
                    return grid
        return None

    def _schema_key_for_header(self, label: str, schema: dict) -> str:
        """Schema key whose folded header equals ``label``."""
        folds = self._header_folds(label)
        if not folds or not isinstance(schema, dict):
            return ""
        for key, value in schema.items():
            if isinstance(value, (dict, list)):
                continue
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            key_folds = self._header_folds(str(key)) | self._header_folds(
                self._filter_role_name(str(key))
            )
            if folds & key_folds:
                return str(key)
        return ""

    def _read_header_viewport(self, visual: Locator, schema: dict) -> list[dict]:
        """One viewport. The row header is the identity, not the first measure."""
        try:
            payload = visual.evaluate(
                """(el) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const textOf = (node) => {
                    const bits = [
                      node.getAttribute('title'),
                      node.getAttribute('aria-label'),
                      node.innerText
                    ];
                    let best = '';
                    for (const bit of bits) {
                      const line = plain(bit).split('\\n')[0];
                      if (line.length > best.length && line.length <= 120) best = line;
                    }
                    return best;
                  };
                  const headers = [...el.querySelectorAll("[role='columnheader']")]
                    .filter((node) => {
                      const rect = node.getBoundingClientRect();
                      return rect.width > 4 && rect.height > 4;
                    })
                    .map(textOf);
                  const body = [];
                  for (const row of el.querySelectorAll("[role='row']")) {
                    if (row.querySelector("[role='columnheader']")) continue;
                    const rowHeaders = [...row.querySelectorAll("[role='rowheader']")]
                      .map(textOf)
                      .filter(Boolean);
                    const cells = [...row.querySelectorAll("[role='gridcell'], [role='cell']")]
                      .map(textOf);
                    if (rowHeaders.length || cells.some(Boolean)) {
                      body.push({ rowHeaders, cells, headers });
                    }
                  }
                  if (body.length) return body;
                  const pivot = [...el.querySelectorAll("[class*='pivotTableCell']")];
                  const bands = new Map();
                  for (const node of pivot) {
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 8 || rect.height < 8) continue;
                    const top = Math.round(rect.top / 4) * 4;
                    if (!bands.has(top)) bands.set(top, []);
                    bands.get(top).push({ x: rect.left, text: textOf(node) });
                  }
                  return [...bands.entries()]
                    .sort((a, b) => a[0] - b[0])
                    .map((entry) => entry[1].sort((a, b) => a.x - b.x).map((cell) => cell.text));
                }"""
            )
        except Exception:
            return []
        if not isinstance(payload, list) or not payload:
            return []
        id_keys = self._identity_keys(schema)
        id_key = id_keys[0] if id_keys else ""
        distinctive = [
            key
            for key, value in schema.items()
            if key not in set(id_keys)
            and value is not None
            and key not in {"type", "title", "tab_name", "active_tab"}
        ]
        found: list[dict] = []
        if payload and isinstance(payload[0], dict):
            for item in payload:
                built: dict[str, str] = {}
                row_headers = item.get("rowHeaders") or []
                cells = item.get("cells") or []
                headers = list(item.get("headers") or [])
                if row_headers and id_key:
                    built[id_key] = _plain(row_headers[0])
                if headers and id_key:
                    first_key = self._schema_key_for_header(str(headers[0]), schema)
                    if first_key == id_key:
                        headers = headers[1:]
                for index, cell in enumerate(cells):
                    label = headers[index] if index < len(headers) else ""
                    key = self._schema_key_for_header(str(label), schema)
                    if not key and len(cells) == 1 and len(distinctive) == 1:
                        key = distinctive[0]
                    if key and key != id_key and key not in built:
                        built[key] = _plain(cell)
                if any(_plain(value) for value in built.values()):
                    found.append(self._align_record(built, schema))
            return found
        header_index = None
        for index, line in enumerate(payload):
            if not isinstance(line, list):
                continue
            folded = set()
            for cell in line:
                folded.update(self._header_folds(str(cell)))
            if folded & self._distinctive_headers(schema):
                header_index = index
                break
        if header_index is None:
            return []
        headers = [str(cell) for cell in payload[header_index]]
        for line in payload[header_index + 1 :]:
            if not isinstance(line, list):
                continue
            built = {}
            offset = 0
            if line and id_key and not _measure_text(str(line[0])):
                built[id_key] = _plain(line[0])
                offset = 1
            values = line[offset:]
            measure_headers = headers[offset:] if offset else headers
            if headers and id_key and self._schema_key_for_header(headers[0], schema) == id_key:
                measure_headers = headers[1:]
            for index, cell in enumerate(values):
                label = measure_headers[index] if index < len(measure_headers) else ""
                key = self._schema_key_for_header(str(label), schema)
                if not key and len(values) == 1 and len(distinctive) == 1:
                    key = distinctive[0]
                if key and key != id_key and key not in built:
                    built[key] = _plain(cell)
            if any(_plain(value) for value in built.values()):
                found.append(self._align_record(built, schema))
        return found

    def _read_header_rows(self, visual: Locator, schema: dict) -> list[dict]:
        """Body rows of ``visual``. A single body row is kept."""
        id_keys = self._identity_keys(schema)
        id_key = id_keys[0] if id_keys else ""

        def read_view(current: Locator) -> list[dict]:
            return self._read_header_viewport(current, schema)

        try:
            visual.scroll_into_view_if_needed(timeout=self.timeout)
        except Exception:
            pass
        return collect_virtualized_rows(
            visual,
            read_view,
            lambda row: _plain(row.get(id_key, ""))
            or "\x1f".join(str(value) for value in row.values()),
            timeout_ms=self.timeout,
        )

    def _grid_for_headers(
        self, headers: Sequence[str], root: Locator | None = None
    ) -> Locator | None:
        """Visible grid that carries these folded headers.

        A label shared by several tables, such as ``רשות``, is not enough.
        A longer header picks its own grid first. ``root`` limits the
        search to one tab region. The report frame is used when it is absent.
        """
        for header in sorted(headers, key=lambda item: len(str(item)), reverse=True):
            if str(header) in {"רשות"}:
                continue
            grid = self._grid_containing_header(header, root=root)
            if grid is not None:
                return grid
        wanted = set()
        for header in headers:
            wanted.add(_fold_header(str(header)))
            wanted.add(_fold_header(self._filter_role_name(str(header))))
            wanted.add(_loose_header(str(header)))
        wanted.discard("")
        if not wanted:
            return None
        scope = root if root is not None else self._report_frame()
        best = None
        best_score = 0
        for role in ("grid", "table", "treegrid"):
            nodes = scope.get_by_role(role)
            try:
                count = nodes.count()
            except Exception:
                continue
            for index in range(min(count, 40)):
                grid = nodes.nth(index)
                try:
                    if not grid.is_visible():
                        continue
                except Exception:
                    continue
                header_nodes = grid.get_by_role("columnheader")
                try:
                    header_count = header_nodes.count()
                except Exception:
                    continue
                found = set()
                for header_index in range(header_count):
                    try:
                        raw = header_nodes.nth(header_index).inner_text(timeout=500) or ""
                    except Exception:
                        raw = ""
                    first = raw.splitlines()[0] if raw.splitlines() else raw
                    found.add(_fold_header(first))
                    found.add(_loose_header(first))
                    joined = _fold_header(_join_cell(raw))
                    if joined:
                        found.add(joined)
                        found.add(_loose_header(joined))
                score = len(wanted & found)
                if score > best_score:
                    best = grid
                    best_score = score
        return best

    def _menu_host(self) -> Locator:
        """A grid, else the largest plot, to open Show as a table."""
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            try:
                count = nodes.count()
            except Exception:
                continue
            for index in range(min(count, 8)):
                grid = nodes.nth(index)
                try:
                    if grid.is_visible():
                        return grid
                except Exception:
                    continue
        plot = self._screen3_map_plot()
        if plot is not None:
            return plot
        raise AssertionError("Show as a table host was not visible")

    def _read_menu_rows(self, visual: Locator, name: str) -> list[dict]:
        """Open Show as a table, keep every cell line, then return to the report.

        ``extract_visual_as_table`` stays unchanged because its grid read keeps
        only the first line. This path uses the same ``_open_show_as_table``
        and ``_back_to_report`` helpers and does not call ``VisualTable``.
        """
        self._open_show_as_table(visual, name)
        try:
            if not self._export_back_visible(self.timeout):
                raise AssertionError(
                    f"{name}: 'חזרה לדוח' was not visible after Show as a table"
                )
            return self._read_open_export_rows()
        finally:
            self._back_to_report(name)

    def _cached_menu_rows(self, name: str) -> list[dict]:
        """One screen-level Show-as-a-table export, reused by detail and totals."""
        if self._block_export_cache is None:
            self._block_export_cache = self._read_menu_rows(self._menu_host(), name)
        return self._block_export_cache

    def _align_record(self, ui_row: dict, schema: dict) -> dict:
        """Copy UI cells onto the scalar keys of one golden row."""
        index: dict[str, object] = {}
        for key, value in ui_row.items():
            for label in (
                _fold_header(str(key)),
                _fold_header(self._filter_role_name(str(key))),
                _loose_header(str(key)),
            ):
                if label and label not in index:
                    index[label] = value
        found: dict = {}
        for key, expected in schema.items():
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            if isinstance(expected, (dict, list)) or expected is None:
                continue
            folded = _fold_header(self._filter_role_name(str(key)))
            loose = _loose_header(str(key))
            if folded in index:
                found[key] = index[folded]
            elif _fold_header(str(key)) in index:
                found[key] = index[_fold_header(str(key))]
            elif loose in index:
                found[key] = index[loose]
            else:
                found[key] = ""
        return found

    def _identity_keys(self, schema: dict) -> list[str]:
        """Identity fields present on one golden row, in compare order."""
        ordered = (
            "רשות",
            "פער",
            "אזור_הנחייה",
            "role",
            "name",
            "date",
            "English_Date",
            "מחוז",
            "סיבות_לפערי_פתיחה",
            "תפקיד_נוסף",
        )
        return [key for key in ordered if key in schema]

    def _row_is_detail(self, row: dict, schema: dict) -> bool:
        """True when the row carries a detail identity rather than a totals line."""
        aligned = self._align_record(row, {key: "" for key in self._identity_keys(schema)})
        return any(_plain(aligned.get(key, "")) for key in self._identity_keys(schema))

    def _measure_keys(self, schema: dict) -> list[str]:
        """Schema columns that are neither identity nor a null leaf."""
        if not isinstance(schema, dict):
            return []
        identity = set(self._identity_keys(schema))
        return [
            str(key)
            for key, value in schema.items()
            if key not in identity
            and value is not None
            and key not in {"type", "title", "tab_name", "active_tab"}
        ]

    def _rows_carry_measure(self, rows: list, schema: dict) -> bool:
        """True when one row aligns onto a non-empty distinctive measure."""
        keys = self._measure_keys(schema)
        if not keys:
            return bool(rows)
        for row in rows:
            if not isinstance(row, dict):
                continue
            aligned = self._align_record(row, schema)
            if any(_plain(aligned.get(key, "")) for key in keys):
                return True
        return False

    def _rows_with_measure(self, rows: list, schema: dict) -> list[dict]:
        """Export rows that carry the distinctive measure.

        A row header kept as ``_label`` is copied onto the identity key.
        A grid that only shares ``רשות`` is dropped.
        """
        if not isinstance(schema, dict):
            return [row for row in rows if isinstance(row, dict)]
        identity = self._identity_keys(schema)
        identity_key = identity[0] if identity else ""
        promoted: list[dict] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            item = dict(row)
            label = _plain(item.get("_label", ""))
            if identity_key and label and not self._row_is_detail(item, schema):
                item[identity_key] = label
            promoted.append(item)
        return [row for row in promoted if self._rows_carry_measure([row], schema)]

    def _read_pivot_rows(self, schema: dict) -> list[dict]:
        """Rows of a Power BI table whose cells are not ``columnheader`` roles.

        The first painted row that shares a golden header is the header row.
        Later rows zip onto those headers. The virtual grid scroller walks the
        rest of the table.
        """
        frame = self._report_frame()
        host = None
        cell = frame.locator("[class*='pivotTableCell']")
        try:
            if cell.count() > 0:
                climbed = cell.first.locator(_VISUAL_XPATH)
                if climbed.count() > 0:
                    host = climbed.first
        except Exception:
            host = None
        if host is None:
            return []

        def read_visible(grid: Locator) -> list[dict]:
            try:
                matrix = grid.evaluate(
                    """(el) => {
                      const plain = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                        .trim();
                      let cells = [...el.querySelectorAll("[class*='pivotTableCell']")];
                      if (!cells.length) {
                        cells = [...el.querySelectorAll(
                          "[role='columnheader'], [role='gridcell'], [role='rowheader']"
                        )];
                      }
                      const bands = new Map();
                      for (const node of cells) {
                        const rect = node.getBoundingClientRect();
                        if (rect.width < 8 || rect.height < 8) continue;
                        const top = Math.round(rect.top / 4) * 4;
                        if (!bands.has(top)) bands.set(top, []);
                        const firstLine = (value) => plain(value).split('\\n')[0];
                        const candidates = [
                          firstLine(node.getAttribute('title')),
                          firstLine(node.getAttribute('aria-label')),
                          firstLine(node.innerText)
                        ];
                        const text = candidates.reduce(
                          (best, item) => (item.length > best.length ? item : best),
                          ''
                        );
                        bands.get(top).push({ x: rect.left, text });
                      }
                      return [...bands.entries()]
                        .sort((a, b) => a[0] - b[0])
                        .map((entry) => entry[1].sort((a, b) => a.x - b.x).map((cell) => cell.text));
                    }"""
                )
            except Exception:
                return []
            if not isinstance(matrix, list) or not matrix:
                return []
            header_index = None
            wanted = {_loose_header(str(key)) for key in schema}
            wanted.discard("")
            for index, line in enumerate(matrix):
                folded = {_loose_header(cell) for cell in line if _plain(cell)}
                if wanted & folded:
                    header_index = index
                    break
            if header_index is None:
                return []
            headers = [_loose_header(cell) for cell in matrix[header_index]]
            found: list[dict] = []
            for line in matrix[header_index + 1 :]:
                item: dict[str, str] = {}
                for cell_index, text in enumerate(line):
                    if cell_index >= len(headers) or not headers[cell_index]:
                        continue
                    key = headers[cell_index]
                    if key not in item:
                        item[key] = _plain(text)
                if any(item.values()):
                    found.append(item)
            return found

        found: dict[str, dict] = {}
        _scroll(host, "top")
        for _ in range(40):
            for row in read_visible(host):
                row_id = str(row.get("רשות") or "") or "\x1f".join(
                    str(value) for value in row.values()
                )
                if row_id:
                    found[row_id] = row
            try:
                host.evaluate(
                    """() => new Promise((resolve) => {
                      requestAnimationFrame(() => requestAnimationFrame(() => resolve(true)));
                    })"""
                )
            except Exception:
                pass
            if not _scroll(host, "down"):
                break
        return list(found.values())

    def _read_table_rows(
        self,
        key: str,
        golden_rows: list,
        block: dict,
        *,
        section_title: str | None = None,
        force_menu: bool = False,
    ) -> list[dict]:
        """Detail rows for ``table_data``, native grid first unless the menu is required."""
        if not golden_rows or not isinstance(golden_rows[0], dict):
            return []
        schema = golden_rows[0]
        grid = None
        if not force_menu and key != "show_as_table_summary":
            grid = self._grid_for_headers(list(schema.keys()))
        use_menu = grid is None
        raw: list[dict] = self._read_pivot_rows(schema)
        if not raw and grid is not None:
            try:
                grid.scroll_into_view_if_needed(timeout=self.timeout)
            except Exception:
                pass
            raw = collect_virtualized_rows(
                grid,
                self._read_screen3_visible,
                lambda row: "\x1f".join(str(value) for value in row.values()),
                timeout_ms=self.timeout,
            )
        if not raw:
            if section_title:
                host = self._visual_for_phrase(_quote_spellings(section_title))
                visual = host if host is not None else self._menu_host()
                raw = self._read_menu_rows(visual, key)
            elif use_menu or self._view_mode_is_table(block):
                raw = self._cached_menu_rows(key)
            else:
                raw = self._read_menu_rows(self._menu_host(), key)
        details = [row for row in raw if self._row_is_detail(row, schema)]
        if not details and raw and not self._identity_keys(schema):
            details = raw
        if golden_rows and not details:
            raise AssertionError(f"{key}: table returned no rows")
        return [self._align_record(row, schema) for row in details]

    def _pivot_host(self) -> Locator | None:
        """Visual that paints ``pivotTableCell`` nodes, when the table is native."""
        frame = self._report_frame()
        cell = frame.locator("[class*='pivotTableCell']")
        try:
            if cell.count() == 0:
                return None
            climbed = cell.first.locator(_VISUAL_XPATH)
            if climbed.count() > 0:
                return climbed.first
        except Exception:
            return None
        return None

    def _pivot_matrix(self, host: Locator) -> list[list[str]]:
        """Visible pivot bands, each cell using the longest painted text."""
        try:
            matrix = host.evaluate(
                """(el) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .trim();
                  const firstLine = (value) => plain(value).split('\\n')[0];
                  let cells = [...el.querySelectorAll("[class*='pivotTableCell']")];
                  if (!cells.length) {
                    cells = [...el.querySelectorAll(
                      "[role='columnheader'], [role='gridcell'], [role='rowheader']"
                    )];
                  }
                  const bands = new Map();
                  for (const node of cells) {
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 8 || rect.height < 8) continue;
                    const top = Math.round(rect.top / 4) * 4;
                    if (!bands.has(top)) bands.set(top, []);
                    const candidates = [
                      firstLine(node.getAttribute('title')),
                      firstLine(node.getAttribute('aria-label')),
                      firstLine(node.innerText)
                    ];
                    const text = candidates.reduce(
                      (best, item) => (item.length > best.length ? item : best),
                      ''
                    );
                    bands.get(top).push({ x: rect.left, text });
                  }
                  return [...bands.entries()]
                    .sort((a, b) => a[0] - b[0])
                    .map((entry) => entry[1].sort((a, b) => a.x - b.x).map((cell) => cell.text));
                }"""
            )
        except Exception:
            return []
        return matrix if isinstance(matrix, list) else []

    def _rows_from_pivot_matrix(self, matrix: list, schema: dict) -> list[dict]:
        """Zip body bands onto the header band that shares a golden column."""
        if not matrix:
            return []
        header_index = None
        wanted = {_loose_header(str(key)) for key in schema}
        wanted.discard("")
        for index, line in enumerate(matrix):
            folded = {_loose_header(cell) for cell in line if _plain(cell)}
            if wanted & folded:
                header_index = index
                break
        if header_index is None:
            return []
        headers = [_loose_header(cell) for cell in matrix[header_index]]
        found: list[dict] = []
        for line in matrix[header_index + 1 :]:
            item: dict[str, str] = {}
            for cell_index, text in enumerate(line):
                if cell_index >= len(headers) or not headers[cell_index]:
                    continue
                key = headers[cell_index]
                if key not in item:
                    item[key] = _plain(text)
            if any(item.values()):
                found.append(item)
        return found

    def _read_pivot_wide(self, schema: dict) -> list[dict]:
        """Pivot rows, including columns that sit outside the first viewport."""
        host = self._pivot_host()
        if host is None:
            return []
        found: dict[str, dict] = {}

        def absorb(rows: list[dict]) -> None:
            for row in rows:
                row_id = str(row.get("רשות") or "") or "\x1f".join(
                    str(value) for value in row.values()
                )
                if not row_id:
                    continue
                current = found.get(row_id)
                if current is None:
                    found[row_id] = row
                    continue
                for key, value in row.items():
                    if _plain(value) and not _plain(current.get(key, "")):
                        current[key] = value

        def walk_across() -> None:
            _scroll(host, "x-start")
            for _ in range(12):
                absorb(self._rows_from_pivot_matrix(self._pivot_matrix(host), schema))
                if not _scroll(host, "x"):
                    break

        _scroll(host, "top")
        walk_across()
        _scroll(host, "top")
        for _ in range(20):
            if not _scroll(host, "down"):
                break
            walk_across()
        return list(found.values())

    def _fill_summary_blanks(self, aligned: dict, schema: dict) -> dict:
        """Copy a missing summary cell from the wide pivot, same row when it matches."""
        if not any(not _plain(value) for value in aligned.values()):
            return aligned
        rows = self._read_pivot_wide(schema)
        best: dict | None = None
        best_score = -1
        for row in rows:
            if not any(
                not _plain(aligned.get(key, "")) and _plain(row.get(key, ""))
                for key in aligned
            ):
                continue
            score = 0
            for key, value in aligned.items():
                if _plain(value) and _fold_quotes(str(row.get(key, ""))) == _fold_quotes(str(value)):
                    score += 1
            if score > best_score:
                best = row
                best_score = score
        if best is None:
            return aligned
        filled = dict(aligned)
        for key, value in aligned.items():
            if not _plain(value) and _plain(best.get(key, "")):
                filled[key] = best[key]
        return filled

    def _visible_export_grids(self) -> list[Locator]:
        """Grids painted by the open Show-as-a-table view."""
        grids: list[Locator] = []
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            try:
                count = min(nodes.count(), 6)
            except Exception:
                continue
            for index in range(count):
                grid = nodes.nth(index)
                try:
                    if grid.is_visible():
                        grids.append(grid)
                except Exception:
                    continue
        return grids

    def _absorb_export_bucket(self, grid: Locator, bucket: dict) -> None:
        """Merge one viewport into ``bucket`` by ``aria-colindex`` and row index."""
        try:
            payload = grid.evaluate(
                """(el) => {
                  const format = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
                    .replace(/[\\u200b\\u200c\\u200d\\u2060\\ufeff\\u00ad]/g, '')
                    .replace(/\\u00a0/g, ' ')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const longest = (node) => {
                    const bits = [
                      format(node.getAttribute('title')),
                      format(node.getAttribute('aria-label')),
                      format(node.innerText)
                    ];
                    return bits.reduce(
                      (best, item) => (item.length > best.length ? item : best),
                      ''
                    );
                  };
                  const colOf = (node) => {
                    const raw = node.getAttribute('aria-colindex');
                    const col = raw ? Number(raw) : 0;
                    return Number.isFinite(col) && col > 0 ? String(col) : '';
                  };
                  const rowOf = (node) => {
                    const raw = node.getAttribute('aria-rowindex');
                    const row = raw ? Number(raw) : 0;
                    return Number.isFinite(row) && row > 0 ? String(row) : '';
                  };
                  const headers = [];
                  for (const node of el.querySelectorAll('[role="columnheader"]')) {
                    const col = colOf(node);
                    const text = longest(node);
                    if (col && text) headers.push([col, text]);
                  }
                  const body = [];
                  const seen = new Set();
                  for (const node of el.querySelectorAll(
                    '[role="gridcell"], [role="cell"], [role="rowheader"]'
                  )) {
                    const col = colOf(node);
                    const row = rowOf(node);
                    const text = longest(node);
                    if (!col || !row || !text) continue;
                    const key = row + ':' + col;
                    if (seen.has(key)) continue;
                    seen.add(key);
                    body.push([row, col, text]);
                  }
                  return { headers, body };
                }"""
            )
        except Exception:
            return
        if not isinstance(payload, dict):
            return
        headers = bucket.setdefault("headers", {})
        cells = bucket.setdefault("cells", {})
        for item in payload.get("headers") or []:
            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue
            col, text = str(item[0]), str(item[1])
            current = str(headers.get(col, ""))
            if text and len(text) > len(current):
                headers[col] = text
        for item in payload.get("body") or []:
            if not isinstance(item, (list, tuple)) or len(item) < 3:
                continue
            row, col, text = str(item[0]), str(item[1]), str(item[2])
            band = cells.setdefault(row, {})
            current = str(band.get(col, ""))
            if text and len(text) > len(current):
                band[col] = text
        if headers:
            bucket["indexed"] = True

    def _rows_from_export_bucket(self, bucket: dict) -> list[dict]:
        """One dict per row. Header text is folded from the full painted label."""
        headers = {
            col: _header_key(text)
            for col, text in (bucket.get("headers") or {}).items()
            if _header_key(text)
        }
        found: list[dict] = []
        for band in (bucket.get("cells") or {}).values():
            if not isinstance(band, dict):
                continue
            item: dict[str, str] = {}
            for col, text in band.items():
                key = headers.get(str(col), "")
                if not key:
                    continue
                cell = _join_cell(text)
                if cell and not _plain(item.get(key, "")):
                    item[key] = cell
            if item:
                found.append(item)
        return found

    def _read_wide_menu_rows(self, name: str) -> list[dict]:
        """Show-as-a-table rows, including columns past the first viewport.

        Cells stay on one row by ``aria-colindex`` while the grid scrolls
        sideways. ``_read_screen3_visible`` is not used.
        """
        try:
            if not self._export_view_open():
                self._open_show_as_table(self._menu_host(), name)
            if not self._export_back_visible(self.timeout):
                raise AssertionError(
                    f"{name}: 'חזרה לדוח' was not visible after Show as a table"
                )
            grids = self._visible_export_grids()
            for grid in grids:
                _scroll(grid, "x-start")
                _wait_for_paint(grid)
            buckets = [{"headers": {}, "cells": {}, "indexed": False} for _ in grids]

            def absorb() -> None:
                for grid, bucket in zip(grids, buckets):
                    self._absorb_export_bucket(grid, bucket)

            absorb()
            for _ in range(12):
                moved = False
                for grid in grids:
                    if _scroll(grid, "x"):
                        moved = True
                        _wait_for_paint(grid)
                if not moved:
                    break
                absorb()
            for grid in grids:
                _scroll(grid, "top")
                _scroll(grid, "x-start")
                _wait_for_paint(grid)
            for _ in range(20):
                moved = False
                for grid in grids:
                    if _scroll(grid, "down"):
                        moved = True
                        _wait_for_paint(grid)
                if not moved:
                    break
                absorb()
                for grid in grids:
                    if _scroll(grid, "x"):
                        _wait_for_paint(grid)
                        absorb()
            rows: list[dict] = []
            indexed = False
            for bucket in buckets:
                if bucket.get("indexed"):
                    indexed = True
                    rows.extend(self._rows_from_export_bucket(bucket))
            extra = self._read_open_export_rows()
            if extra:
                rows.extend(extra)
            if indexed and rows:
                return rows
            return rows or extra
        finally:
            self._back_to_report(name)

    def _collapsed_summary(self, rows: list) -> dict:
        """One totals mapping. Later horizontal slices fill blank columns."""
        base = _summary_mapping(rows)
        merged = dict(base) if isinstance(base, dict) else {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            if self._row_is_detail(row, {"רשות": ""}):
                continue
            for key, value in row.items():
                label = _header_key(str(key))
                if not label or label.startswith("_"):
                    continue
                text = value if isinstance(value, str) else _join_cell(value)
                if _plain(text) and not _plain(str(merged.get(label, ""))):
                    merged[label] = text
        return merged

    def _merge_blank_identity_rows(self, rows: list[dict]) -> list[dict]:
        """Join totals slices that have no רשות. Horizontal scroll changes their joined id."""
        detail: list[dict] = []
        totals: dict[str, str] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            if _plain(row.get("רשות", "")):
                detail.append(row)
                continue
            for key, value in row.items():
                if _plain(value) and not _plain(totals.get(key, "")):
                    totals[key] = value
        if totals:
            detail.append(totals)
        return detail

    def _read_visible_summary_rows(self, schema: dict) -> list[dict]:
        """Rows from the table or pivot already on screen. Does not open a menu."""
        rows: list[dict] = []
        rows.extend(self._read_pivot_wide(schema))
        rows.extend(self._read_pivot_rows(schema))
        rows.extend(self._read_open_export_rows())
        return self._merge_blank_identity_rows(rows)

    def _fill_summary_from_totals(self, aligned: dict, rows: list[dict], schema: dict) -> dict:
        """Copy blank summary cells from the totals row, not a רשות detail row."""
        totals = [
            row
            for row in rows
            if isinstance(row, dict) and not self._row_is_detail(row, {"רשות": ""})
        ]
        if not totals:
            return aligned
        extra = self._align_record(totals[-1], schema)
        filled = dict(aligned)
        for key, value in extra.items():
            if not _plain(filled.get(key, "")) and _plain(value):
                filled[key] = value
        return filled

    def _read_summary_record(self, key: str, schema: dict, block: dict) -> dict:
        """One totals mapping from the Show-as-a-table export."""
        already_open = self._export_view_open()
        table_mode = self._view_mode_is_table(block)
        try:
            if already_open:
                rows = self._read_visible_summary_rows(schema)
            elif table_mode:
                rows = self._read_wide_menu_rows(key)
            else:
                rows = self._read_menu_rows(self._menu_host(), key)
            summary = self._collapsed_summary(rows)
            aligned = self._align_record(summary, schema)
            if already_open or table_mode:
                aligned = self._fill_summary_from_totals(aligned, rows, schema)
            if any(_plain(value) for value in aligned.values()):
                if already_open or table_mode:
                    return aligned
                return self._fill_summary_blanks(aligned, schema)
            bare = [row for row in rows if not self._row_is_detail(row, {"רשות": ""})]
            if bare:
                filled = self._align_record(bare[-1], schema)
                if already_open or table_mode:
                    return filled
                return self._fill_summary_blanks(filled, schema)
            return aligned
        finally:
            if already_open:
                self._back_to_report(key)

    def _read_total(self, raw_rows: list[dict], schema: dict) -> dict:
        """Totals mapping beside a detail table."""
        summary = _summary_mapping(raw_rows)
        aligned = self._align_record(summary, schema)
        if any(_plain(value) for value in aligned.values()):
            return aligned
        if raw_rows:
            return self._align_record(raw_rows[-1], schema)
        return aligned

    def _indicator_from_text(self, text: str) -> bool:
        """True for a check indicator and false for a cross indicator."""
        raw = _plain(text)
        if re.search(r"✗|✘|✕|✖|×|cross|לא[\s_]*התייצב|לא נבחר", raw, re.IGNORECASE):
            return False
        if re.search(r"✓|✔|√|☑|check|התייצב|נבחר", raw, re.IGNORECASE):
            return True
        for match in re.finditer(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", text or ""):
            red, green, blue = (int(match.group(index)) for index in (1, 2, 3))
            if max(red, green, blue) < 70:
                continue
            if green >= red + 12 and green >= blue + 8:
                return True
            if red >= green + 12 and red >= blue:
                return False
        raise AssertionError(
            f"התייצב indicator was not a check or a cross ({raw[:160]!r})"
        )

    def _indicator_bool(self, node: Locator) -> bool:
        """True for a check indicator and false for a cross indicator."""
        try:
            raw = node.evaluate(
                """(el) => {
                  const bits = [];
                  const walk = (current, depth) => {
                    if (!current || depth > 4 || bits.length > 60) return;
                    if (current.getAttribute) {
                      bits.push(current.getAttribute('aria-label') || '');
                      bits.push(current.getAttribute('title') || '');
                      bits.push(current.getAttribute('alt') || '');
                      bits.push(current.getAttribute('class') || '');
                    }
                    bits.push((current.innerText || '').slice(0, 120));
                    for (const child of current.children || []) walk(child, depth + 1);
                  };
                  walk(el, 0);
                  const joined = bits.join('\\n');
                  if (/[✓✔√☑✗✘✕✖×]/.test(joined)) return joined;
                  const host = el.getBoundingClientRect();
                  const hy = host.top + host.height / 2;
                  const hx = host.left + host.width / 2;
                  let icon = null;
                  let iconDist = Infinity;
                  const scope = el.ownerDocument ? el.ownerDocument.querySelectorAll('svg, img, i, span, div') : [];
                  for (const node of scope) {
                    if (node === el || (el.contains && el.contains(node))) continue;
                    const rect = node.getBoundingClientRect();
                    if (rect.width < 8 || rect.height < 8 || rect.width > 36 || rect.height > 36) continue;
                    const cy = rect.top + rect.height / 2;
                    if (Math.abs(cy - hy) > 16) continue;
                    const cx = rect.left + rect.width / 2;
                    const dist = Math.abs(cx - hx);
                    if (dist < 10 || dist > 80 || dist >= iconDist) continue;
                    icon = node;
                    iconDist = dist;
                  }
                  if (icon) walk(icon, 0);
                  return bits.join('\\n');
                }"""
            )
        except Exception as exc:
            raise AssertionError("התייצב indicator was not readable") from exc
        text = _plain(raw if isinstance(raw, str) else "")
        if re.search(r"✗|✘|✕|✖|×|cross|לא[\s_]*התייצב|לא נבחר", text, re.IGNORECASE):
            return False
        if re.search(r"✓|✔|√|☑|check|התייצב|נבחר", text, re.IGNORECASE):
            return True
        raise AssertionError("התייצב indicator was not a check or a cross")

    def _mark_role_card(
        self,
        role: str,
        roles: Sequence[str] | None = None,
        anchor: str = "",
        municipalities: list | None = None,
        summary_labels: Sequence[str] | None = None,
    ) -> dict | None:
        """Card whose own header equals ``role``. A longer header stays a different card."""
        names = [str(item) for item in (roles or (role,))]
        frames = list(self.page.frames)
        last = ""
        for frame in frames:
            try:
                found = frame.evaluate(
                    """(payload) => {
                      const attr = payload.attr;
                      document.querySelectorAll('[' + attr + ']').forEach((node) => {
                        node.removeAttribute(attr);
                      });
                      const norm = (value) => (value || '')
                        .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
                        .replace(/[\\u200b\\u200c\\u200d\\u2060\\ufeff\\u00ad]/g, '')
                        .replace(/\\u00a0/g, ' ')
                        .replace(/\\u05f4/g, '"')
                        .replace(/״/g, '"')
                        .replace(/\\u05f3/g, "'")
                        .replace(/׳/g, "'")
                        .replace(/\\s+/g, ' ')
                        .trim();
                      const linesOf = (el) => (el.innerText || el.textContent || '')
                        .split('\\n')
                        .map(norm)
                        .filter(Boolean);
                      const ownHeading = (el) => {
                        const bits = [];
                        const push = (value) => {
                          const text = norm(value);
                          if (text) bits.push(text);
                        };
                        if (el.getAttribute) {
                          push(el.getAttribute('aria-label'));
                          push(el.getAttribute('title'));
                        }
                        let direct = '';
                        for (const node of el.childNodes || []) {
                          if (node.nodeType === 3) direct += node.nodeValue || '';
                        }
                        push(direct);
                        const lines = linesOf(el);
                        if (lines.length) bits.push(lines[0]);
                        return bits;
                      };
                      const visible = (el) => {
                        const rect = el.getBoundingClientRect();
                        if (rect.width < 8 || rect.height < 8) return false;
                        const style = window.getComputedStyle(el);
                        return style.visibility !== 'hidden' && style.display !== 'none';
                      };
                      const wanted = norm(payload.role);
                      const anchor = norm(payload.anchor || '');
                      const roles = (payload.roles || []).map(norm).filter(Boolean);
                      const ranked = new Map();
                      const pool = [];
                      for (const el of document.querySelectorAll('*')) {
                        if (!visible(el)) continue;
                        const text = norm(el.innerText || el.textContent || '');
                        if (!text || text.length > 80) continue;
                        const lines = linesOf(el);
                        const bits = ownHeading(el);
                        for (const role of roles) {
                          const exactText = text === role;
                          const lineText = lines.includes(role) || bits.includes(role);
                          if (!exactText && !lineText) continue;
                          let parent = el.parentElement;
                          let blocked = false;
                          while (parent) {
                            const parentText = norm(parent.innerText || parent.textContent || '');
                            if (roles.includes(parentText) && parentText !== role) {
                              blocked = true;
                              break;
                            }
                            for (const label of ownHeading(parent)) {
                              if (label !== role && roles.includes(label) && label.includes(role)) {
                                blocked = true;
                                break;
                              }
                            }
                            if (blocked) break;
                            parent = parent.parentElement;
                          }
                          if (blocked) continue;
                          const rect = el.getBoundingClientRect();
                          const area = rect.width * rect.height;
                          const current = ranked.get(role);
                          const betterExact = exactText && (!current || !current.exact || area < current.area);
                          const betterLine = !exactText && (!current || (!current.exact && text.length < current.len));
                          const firstLine = lines[0] || '';
                          if (
                            exactText
                            || (firstLine === role && rect.height < 52 && rect.width < 320)
                          ) {
                            pool.push({ role, el, area, top: rect.top });
                          }
                          if (betterExact || betterLine) {
                            ranked.set(role, { el, exact: exactText || !!(current && current.exact && !betterLine), area, len: text.length });
                          }
                        }
                      }
                      const headers = [];
                      for (const role of roles) {
                        const options = pool.filter((item) => item.role === role);
                        if (!options.length) {
                          const hit = ranked.get(role);
                          if (hit) headers.push({ role, el: hit.el });
                          continue;
                        }
                        const mates = (item) => pool.filter((other) => (
                          other.role !== role && Math.abs(other.top - item.top) < 36
                        )).length;
                        const score = (item) => mates(item) * 10 + (item.top < 100 ? -100 : 0);
                        options.sort((a, b) => (score(b) - score(a)) || (a.area - b.area));
                        headers.push({ role, el: options[0].el });
                      }
                      const header = headers.find((item) => item.role === wanted);
                      if (!header) {
                        return JSON.stringify({
                          error: 'no-header',
                          wanted,
                          headers: headers.map((item) => item.role),
                        });
                      }
                      const othersInside = (root) => headers.some(
                        (item) => item.el !== header.el && root.contains && root.contains(item.el)
                      );
                      const pointIn = (el, rect) => {
                        const box = el.getBoundingClientRect();
                        const cx = box.left + box.width / 2;
                        const cy = box.top + box.height / 2;
                        return cx >= rect.left && cx <= rect.right && cy >= rect.top && cy <= rect.bottom;
                      };
                      const namesAnotherRole = (value) => roles.some(
                        (role) => role !== wanted && value.includes(role)
                      );
                      let best = header.el;
                      let node = header.el.parentElement;
                      let depth = 0;
                      while (node && depth < 18) {
                        if (othersInside(node)) break;
                        const rect = node.getBoundingClientRect();
                        if (rect.width < 8 || rect.height < 8) break;
                        if (rect.width > 420 || rect.height > 560) break;
                        const text = norm(node.innerText || node.textContent || '');
                        if (namesAnotherRole(text)) break;
                        best = node;
                        node = node.parentElement;
                        depth += 1;
                      }
                      const bestText = norm(best.innerText || best.textContent || '');
                      const boxOf = (el) => {
                        const rect = el.getBoundingClientRect();
                        return {
                          top: rect.top,
                          left: rect.left,
                          right: rect.right,
                          bottom: rect.bottom,
                          width: rect.width,
                          height: rect.height,
                          cx: rect.left + rect.width / 2,
                          cy: rect.top + rect.height / 2,
                        };
                      };
                      const directText = (el) => {
                        let direct = '';
                        for (const child of el.childNodes || []) {
                          if (child.nodeType === 3) direct += child.nodeValue || '';
                        }
                        return norm(direct);
                      };
                      const describe = (el) => {
                        if (!el) return '';
                        const bits = [];
                        const walk = (current, depth) => {
                          if (!current || depth > 3 || bits.length > 40) return;
                          if (current.getAttribute) {
                            bits.push(current.getAttribute('aria-label') || '');
                            bits.push(current.getAttribute('title') || '');
                            bits.push(current.getAttribute('class') || '');
                          }
                          bits.push((current.innerText || '').slice(0, 80));
                          for (const child of current.children || []) walk(child, depth + 1);
                        };
                        walk(el, 0);
                        return bits.join('\\n');
                      };
                      const paint = (el) => {
                        if (!el) return '';
                        const bits = [];
                        let current = el;
                        for (let depth = 0; current && depth < 4; depth += 1) {
                          const style = window.getComputedStyle(current);
                          bits.push(style.backgroundColor || '');
                          bits.push(style.color || '');
                          bits.push(style.fill || '');
                          current = current.parentElement;
                        }
                        return bits.join('\\n');
                      };
                      const wantedRows = Array.isArray(payload.municipalities)
                        ? payload.municipalities : [];
                      const hints = wantedRows
                        .map((row) => norm(row.extra || ''))
                        .filter(Boolean);
                      const columnOk = (blob) => {
                        const text = norm(blob);
                        if (anchor && !text.includes(anchor)) return false;
                        if (hints.length && !hints.some((item) => text.includes(item))) return false;
                        if (!text.includes('התייצבו')) return false;
                        return true;
                      };
                      const enrich = (leaves) => {
                        if (!leaves.length) return leaves;
                        let top = Infinity;
                        let bottom = -Infinity;
                        let left = Infinity;
                        let right = -Infinity;
                        for (const leaf of leaves) {
                          top = Math.min(top, leaf.b.top);
                          bottom = Math.max(bottom, leaf.b.bottom);
                          left = Math.min(left, leaf.b.left);
                          right = Math.max(right, leaf.b.right);
                        }
                        const extra = [];
                        const nodes = document.querySelectorAll('text, tspan, title, [aria-label], [title]');
                        for (const el of nodes) {
                          const svg = el.namespaceURI && String(el.namespaceURI).includes('svg');
                          const raw = svg
                            ? (el.textContent || '')
                            : ((el.getAttribute && (el.getAttribute('aria-label') || el.getAttribute('title'))) || '');
                          const own = norm(raw);
                          if (!own || own.length > 48 || !/\\d/.test(own)) continue;
                          if (!visible(el) && !svg) continue;
                          const box = boxOf(el);
                          if (box.width < 1 || box.height < 1) continue;
                          if (box.cx < left - 80 || box.cx > right + 80) continue;
                          if (box.cy < top - 40 || box.cy > bottom + 24) continue;
                          extra.push({ own, b: box, el });
                        }
                        return leaves.concat(extra);
                      };
                      const summaryOf = (leaves) => {
                        const labels = (payload.summary || []).map(norm).filter(Boolean);
                        const isNumber = (value) => /^-?\\d+(?:\\.\\d+)?$/.test(
                          (value || '').replace(/,/g, '')
                        );
                        const summary = {};
                        const labelNodes = [];
                        for (const label of labels) {
                          let best = null;
                          let bestArea = Infinity;
                          for (const leaf of leaves) {
                            if (leaf.own !== label) continue;
                            const area = leaf.b.width * leaf.b.height;
                            if (!best || area < bestArea) {
                              best = leaf;
                              bestArea = area;
                            }
                          }
                          if (best) labelNodes.push(best);
                        }
                        if (labelNodes.length === labels.length) {
                          labelNodes.sort((a, b) => a.b.cy - b.b.cy);
                          const bandLeft = Math.min.apply(null, labelNodes.map((leaf) => leaf.b.left)) - 180;
                          const bandRight = Math.max.apply(null, labelNodes.map((leaf) => leaf.b.right)) + 48;
                          const top = labelNodes[0].b.cy - 28;
                          const bottom = labelNodes[labelNodes.length - 1].b.cy + 28;
                          const stacked = [];
                          for (const leaf of leaves) {
                            if (!isNumber(leaf.own)) continue;
                            if (leaf.b.height > 32 || leaf.b.width > 72) continue;
                            if (leaf.b.cx < bandLeft || leaf.b.cx > bandRight) continue;
                            if (leaf.b.cy < top || leaf.b.cy > bottom) continue;
                            stacked.push(leaf);
                          }
                          stacked.sort((a, b) => a.b.cy - b.b.cy);
                          const rows = [];
                          for (const leaf of stacked) {
                            const last = rows[rows.length - 1];
                            if (last && Math.abs(last.b.cy - leaf.b.cy) < 10) continue;
                            rows.push(leaf);
                          }
                          if (rows.length === labelNodes.length) {
                            labelNodes.forEach((leaf, index) => {
                              summary[leaf.own] = rows[index].own;
                            });
                            return summary;
                          }
                        }
                        const pairs = [];
                        for (const label of labels) {
                          for (const leaf of leaves) {
                            const own = leaf.own;
                            const inline = own.match(/^(-?\\d+(?:\\.\\d+)?)\\s+(.+)$/);
                            if (own.startsWith(label + ' ')) {
                              const rest = own.slice(label.length).trim();
                              if (isNumber(rest)) pairs.push({ label, value: rest, dist: -1, key: own });
                            }
                            if (inline && inline[2] === label) {
                              pairs.push({ label, value: inline[1], dist: -1, key: own });
                            }
                            if (own !== label) continue;
                            for (const other of leaves) {
                              if (!isNumber(other.own)) continue;
                              if (other.b.height > 32 || other.b.width > 72) continue;
                              const dy = Math.abs(other.b.cy - leaf.b.cy);
                              const dx = Math.abs(other.b.cx - leaf.b.cx);
                              if (dy > 22 || dx > 160) continue;
                              pairs.push({
                                label,
                                value: other.own,
                                dist: dy * 20 + dx,
                                key: Math.round(other.b.cx / 6) + ':' + Math.round(other.b.cy / 6),
                              });
                            }
                          }
                        }
                        pairs.sort((a, b) => a.dist - b.dist);
                        const usedLabels = new Set();
                        const usedNumbers = new Set();
                        for (const pair of pairs) {
                          const numberKey = pair.key + ':' + pair.value;
                          if (usedLabels.has(pair.label) || usedNumbers.has(numberKey)) continue;
                          usedLabels.add(pair.label);
                          usedNumbers.add(numberKey);
                          summary[pair.label] = pair.value;
                        }
                        return summary;
                      };
                      const finish = (blob, leaves) => {
                        leaves = enrich(leaves);
                        const rows = wantedRows.map((row) => {
                          const name = norm(row.name || '');
                          const extra = norm(row.extra || '');
                          let hit = null;
                          let hitLen = Infinity;
                          const nameLeaves = leaves.filter((leaf) => name && (
                            leaf.own === name || leaf.own.endsWith(' ' + name) || leaf.own.startsWith(name + ' ')
                          ));
                          const pool = nameLeaves.length ? nameLeaves : leaves.filter((leaf) => name && leaf.own.includes(name));
                          if (!extra) {
                            for (const leaf of pool) {
                              if (leaf.own.length >= hitLen) continue;
                              hit = leaf;
                              hitLen = leaf.own.length;
                            }
                          } else {
                            const foldSofit = (value) => (value || '')
                              .replace(/ץ/g, 'צ')
                              .replace(/ם/g, 'מ')
                              .replace(/ן/g, 'נ')
                              .replace(/ף/g, 'פ')
                              .replace(/ך/g, 'כ');
                            const parts = extra.split(' ').filter((part) => part && part !== name);
                            const markers = parts.slice().sort((a, b) => b.length - a.length);
                            markers.push(extra);
                            let markerLeaf = null;
                            for (const marker of markers) {
                              let markerLen = Infinity;
                              for (const leaf of leaves) {
                                if (!foldSofit(leaf.own).includes(foldSofit(marker))) continue;
                                if (leaf.own.length >= markerLen) continue;
                                markerLeaf = leaf;
                                markerLen = leaf.own.length;
                              }
                              if (markerLeaf) break;
                            }
                            if (markerLeaf) {
                              let bestDy = Infinity;
                              for (const leaf of pool) {
                                const dy = Math.abs(leaf.b.cy - markerLeaf.b.cy);
                                if (dy < bestDy) {
                                  bestDy = dy;
                                  hit = leaf.own.includes(marker) ? markerLeaf : leaf;
                                }
                              }
                              if (bestDy > 80) hit = markerLeaf;
                            }
                          }
                          let indicator = '';
                          if (hit) {
                            let icon = null;
                            let iconDist = Infinity;
                            for (const el of document.querySelectorAll('svg, img, i, span, div')) {
                              if (!visible(el)) continue;
                              const box = boxOf(el);
                              if (box.width < 8 || box.height < 8 || box.width > 40 || box.height > 40) continue;
                              if (Math.abs(box.cy - hit.b.cy) > 16) continue;
                              const dist = Math.abs(box.cx - hit.b.cx);
                              if (dist < 8 || dist > 100 || dist >= iconDist) continue;
                              const label = norm(el.innerText || '');
                              if (label && label.includes(name)) continue;
                              icon = el;
                              iconDist = dist;
                            }
                            indicator = [describe(icon), paint(icon), paint(hit.el)].join('\\n');
                          }
                          return { found: !!hit, indicator };
                        });
                        return { ok: true, blob, rows, summary: summaryOf(leaves) };
                      };
                      const leavesUnder = (root) => {
                        const leaves = [];
                        const nodes = root.querySelectorAll ? root.querySelectorAll('*') : [];
                        for (const el of nodes) {
                          const own = directText(el);
                          if (!own) continue;
                          leaves.push({ own, b: boxOf(el), el });
                        }
                        return leaves;
                      };
                      if (best !== header.el && columnOk(best.innerText || '')) {
                        return finish(best.innerText || '', leavesUnder(best));
                      }
                      const headerRect = header.el.getBoundingClientRect();
                      const headerX = headerRect.left + headerRect.width / 2;
                      const headerY = headerRect.top + headerRect.height / 2;
                      const surfaces = [];
                      for (const el of document.querySelectorAll('div, section, article, li')) {
                        if (!visible(el)) continue;
                        const rect = el.getBoundingClientRect();
                        if (rect.width < 120 || rect.width > 500) continue;
                        if (rect.height < 140 || rect.height > 640) continue;
                        if (headerX < rect.left || headerX > rect.right) continue;
                        if (headerY < rect.top || headerY > rect.bottom) continue;
                        if (headers.some((item) => item.el !== header.el && pointIn(item.el, rect))) continue;
                        const style = window.getComputedStyle(el);
                        const bg = style.backgroundColor || '';
                        const opaque = bg && bg !== 'transparent'
                          && !/^rgba\\(\\s*0\\s*,\\s*0\\s*,\\s*0\\s*,\\s*0/.test(bg);
                        if (!opaque && (!style.boxShadow || style.boxShadow === 'none')) continue;
                        const text = norm(el.innerText || el.textContent || '');
                        if (anchor && !text.includes(anchor)) continue;
                        surfaces.push({ el, area: rect.width * rect.height });
                      }
                      surfaces.sort((a, b) => a.area - b.area);
                      if (surfaces.length && columnOk(surfaces[0].el.innerText || '')) {
                        return finish(surfaces[0].el.innerText || '', leavesUnder(surfaces[0].el));
                      }
                      const headerBoxes = headers.map((item) => ({
                        role: item.role,
                        box: boxOf(item.el),
                      }));
                      const mine = headerBoxes.find((item) => item.role === wanted) || {
                        box: boxOf(header.el),
                      };
                      const seed = boxOf(best);
                      const row = headerBoxes.filter((item) => Math.abs(item.box.top - mine.box.top) < 40);
                      row.sort((a, b) => a.box.left - b.box.left);
                      const gaps = [];
                      for (let index = 1; index < row.length; index += 1) {
                        gaps.push(row[index].box.cx - row[index - 1].box.cx);
                      }
                      gaps.sort((a, b) => a - b);
                      const pitch = gaps.length ? gaps[Math.floor(gaps.length / 2)] : 230;
                      let regionRight = seed.width >= pitch * 0.55 ? seed.right + 6 : seed.right + 8;
                      let regionLeft = seed.width >= pitch * 0.55
                        ? seed.left - 6
                        : regionRight - Math.max(pitch - 16, 80);
                      const lower = headerBoxes
                        .filter((item) => (
                          item.box.top > seed.top + 170
                          && item.box.cx > regionLeft
                          && item.box.cx < regionRight
                        ))
                        .map((item) => item.box.top);
                      const bottom = lower.length
                        ? Math.min.apply(null, lower) - 6
                        : seed.top + Math.max(pitch * 1.6, 360);
                      const anchorBoxes = [];
                      for (const el of document.querySelectorAll('*')) {
                        const own = directText(el);
                        if (!own || !anchor || !own.includes(anchor)) continue;
                        const box = boxOf(el);
                        if (box.cy < seed.top - 8 || box.cy > bottom + 40) continue;
                        if (Math.abs(box.cx - seed.cx) > pitch * 0.85) continue;
                        anchorBoxes.push(box);
                      }
                      if (anchorBoxes.length) {
                        anchorBoxes.sort((a, b) => Math.abs(a.cx - seed.cx) - Math.abs(b.cx - seed.cx));
                        regionLeft = Math.min(regionLeft, anchorBoxes[0].left - 16);
                        regionRight = Math.max(regionRight, anchorBoxes[0].right + 16);
                      }
                      const leaves = [];
                      for (const el of document.querySelectorAll('*')) {
                        const own = directText(el);
                        if (!own || own.length > 48) continue;
                        if (!visible(el)) continue;
                        const box = boxOf(el);
                        if (box.cx < regionLeft || box.cx > regionRight) continue;
                        if (box.cy < seed.top - 8 || box.cy > bottom) continue;
                        leaves.push({ own, b: box, el });
                      }
                      leaves.sort((a, b) => (
                        Math.abs(a.b.top - b.b.top) > 8 ? a.b.top - b.b.top : b.b.right - a.b.right
                      ));
                      const blob = leaves.map((leaf) => leaf.own).join('\\n');
                      if (columnOk(blob)) {
                        return finish(blob, leaves);
                      }
                      if (hints.length) {
                        let hintEl = null;
                        let hintLen = Infinity;
                        for (const el of document.querySelectorAll('*')) {
                          const own = directText(el);
                          const full = norm(el.innerText || el.textContent || '');
                          const matched = hints.find((item) => (
                            (own && own.includes(item))
                            || full === item
                            || (full.includes(item) && full.length < item.length + 16)
                          ));
                          if (!matched || full.length >= hintLen) continue;
                          if (!visible(el)) continue;
                          hintEl = el;
                          hintLen = full.length;
                        }
                        if (hintEl) {
                          const hintBox = boxOf(hintEl);
                          const span = Math.max(210, Math.min((pitch || 230) - 8, 320));
                          let hintRight = hintBox.right + 36;
                          let hintLeft = hintRight - span;
                          for (const el of document.querySelectorAll('*')) {
                            const own = directText(el);
                            if (own !== wanted) continue;
                            const box = boxOf(el);
                            if (box.top > hintBox.top || hintBox.top - box.top > 320) continue;
                            if (Math.abs(box.cx - hintBox.cx) > span) continue;
                            hintRight = Math.max(hintRight, box.right + 12);
                            hintLeft = Math.min(hintLeft, box.left - 12, hintRight - span);
                          }
                          const hintTop = hintBox.top - Math.max(320, (pitch || 230) * 1.3);
                          const hintBottom = hintBox.bottom + 100;
                          const hintLeaves = [];
                          for (const el of document.querySelectorAll('*')) {
                            const own = directText(el);
                            if (!own || own.length > 60) continue;
                            if (!visible(el)) continue;
                            const box = boxOf(el);
                            if (box.cx < hintLeft || box.cx > hintRight) continue;
                            if (box.cy < hintTop || box.cy > hintBottom) continue;
                            hintLeaves.push({ own, b: box, el });
                          }
                          hintLeaves.sort((a, b) => (
                            Math.abs(a.b.top - b.b.top) > 8 ? a.b.top - b.b.top : b.b.right - a.b.right
                          ));
                          const hintBlob = hintLeaves.map((leaf) => leaf.own).join('\\n');
                          if (columnOk(hintBlob)) return finish(hintBlob, hintLeaves);
                        }
                      }
                      return JSON.stringify({
                        error: 'no-card',
                        wanted,
                        anchor,
                        headers: headers.map((item) => item.role),
                        climbDepth: depth,
                        climbText: bestText.slice(0, 120),
                        seed: { top: seed.top, left: seed.left, width: seed.width, height: seed.height },
                        region: { left: regionLeft, right: regionRight, bottom },
                        pitch,
                      });
                    }""",
                    {
                        "role": role,
                        "roles": names,
                        "anchor": anchor,
                        "attr": "data-authorities-role-card",
                        "municipalities": [
                            {
                                "name": str(row.get("רשות", "")),
                                "extra": str(row.get("תפקיד_נוסף", "") or ""),
                            }
                            for row in (municipalities or [])
                            if isinstance(row, dict)
                        ],
                        "summary": [str(label) for label in (summary_labels or [])],
                    },
                )
            except Exception as exc:
                if not last:
                    last = str(exc)
                continue
            if isinstance(found, dict) and found.get("ok"):
                return found
            if isinstance(found, str) and found and (not last or "no-header" in last):
                last = found
        if last:
            raise AssertionError(f"roles: card for {role!r} was not visible (near={last!r})")
        return None

    def _clear_role_card(self) -> None:
        """Drop the role-card mark."""
        try:
            self._report_frame().evaluate(
                """(attr) => {
                  document.querySelectorAll('[' + attr + ']').forEach((node) => {
                    node.removeAttribute(attr);
                  });
                }""",
                "data-authorities-role-card",
            )
        except Exception:
            pass

    def _municipality_node(self, card: Locator, name: str, extra: str | None) -> Locator:
        """Smallest card node that contains this authority and optional extra role."""
        try:
            handle = card.evaluate_handle(
                """(root, payload) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202c]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const name = plain(payload.name);
                  const extra = plain(payload.extra || '');
                  let best = null;
                  let bestLen = Infinity;
                  for (const el of root.querySelectorAll('*')) {
                    const text = plain(el.innerText || '');
                    if (!text.includes(name)) continue;
                    if (extra && !text.includes(extra)) continue;
                    if (text.length >= bestLen) continue;
                    best = el;
                    bestLen = text.length;
                  }
                  if (!best) return null;
                  let node = best;
                  while (node.parentElement && node.parentElement !== root) {
                    const rect = node.parentElement.getBoundingClientRect();
                    if (rect.height > 52 || rect.width > 480) break;
                    node = node.parentElement;
                  }
                  return node;
                }""",
                {"name": name, "extra": extra or ""},
            )
        except Exception as exc:
            raise AssertionError(f"roles: municipality {name!r} was not visible") from exc
        element = handle.as_element()
        if element is None:
            raise AssertionError(f"roles: municipality {name!r} was not visible")
        return element

    def _read_roles(self, golden_roles: list) -> list[dict]:
        """One attendance card per ``role`` in the golden list."""
        names = [
            str(item.get("role", ""))
            for item in golden_roles
            if isinstance(item, dict)
        ]
        found: list[dict] = []
        for item in golden_roles:
            if not isinstance(item, dict):
                continue
            role = str(item.get("role", ""))
            municipalities_in = item.get("municipalities") or []
            anchor = ""
            if municipalities_in and isinstance(municipalities_in[0], dict):
                anchor = str(municipalities_in[0].get("רשות", ""))
            summary_expected = item.get("summary") if isinstance(item.get("summary"), dict) else {}
            card = self._mark_role_card(
                role,
                names,
                anchor,
                municipalities_in,
                [self._filter_role_name(key) for key in summary_expected],
            )
            if not isinstance(card, dict):
                raise AssertionError(f"roles: card for {role!r} was not visible")
            blob = str(card.get("blob") or "")
            hits = card.get("rows") if isinstance(card.get("rows"), list) else []
            geometric = card.get("summary") if isinstance(card.get("summary"), dict) else {}
            summary = {}
            for key in summary_expected:
                label = self._filter_role_name(key)
                summary[key] = geometric.get(label) or self._metric_near(blob, label, "digit")
            municipalities = []
            hit_index = 0
            for gold_row in item.get("municipalities") or []:
                if not isinstance(gold_row, dict):
                    continue
                name = str(gold_row.get("רשות", ""))
                extra = gold_row.get("תפקיד_נוסף")
                hit = hits[hit_index] if hit_index < len(hits) else {}
                hit_index += 1
                if not isinstance(hit, dict) or not hit.get("found"):
                    raise AssertionError(
                        f"roles: municipality {name!r} {extra!r} was not visible on {role!r} ({blob[:500]!r})"
                    )
                row = {
                    "רשות": name,
                    "התייצב": self._indicator_from_text(str(hit.get("indicator") or "")),
                }
                if "תפקיד_נוסף" in gold_row:
                    row["תפקיד_נוסף"] = _plain(str(extra or ""))
                municipalities.append(row)
            found.append(
                {"role": role, "summary": summary, "municipalities": municipalities}
            )
        return found

    def _read_section(self, key: str, expected: dict, block: dict) -> dict:
        """A titled section, optional active tab, table, and totals."""
        found: dict = {}
        section_title = expected.get("title") if isinstance(expected.get("title"), str) else None
        if section_title:
            self._confirm_label(section_title)
        active = expected.get("active_tab")
        if isinstance(active, str) and active:
            self._click_named(active)
            self.wait_for_block_idle()
        secondary = expected.get("secondary_tab")
        if isinstance(secondary, str) and secondary:
            found["secondary_tab"] = self._confirm_label(secondary)
        raw_rows: list[dict] = []
        if isinstance(expected.get("table_data"), list):
            if section_title or active:
                grid = self._grid_for_headers(
                    list(expected["table_data"][0].keys())
                    if expected["table_data"] and isinstance(expected["table_data"][0], dict)
                    else []
                )
                if grid is not None:
                    raw_rows = collect_virtualized_rows(
                        grid,
                        self._read_screen3_visible,
                        lambda row: "\x1f".join(str(value) for value in row.values()),
                        timeout_ms=self.timeout,
                    )
            if not raw_rows:
                host = (
                    self._visual_for_phrase(_quote_spellings(section_title))
                    if section_title
                    else None
                )
                visual = host if host is not None else self._menu_host()
                if self._grid_for_headers(
                    list(expected["table_data"][0].keys())
                    if expected["table_data"] and isinstance(expected["table_data"][0], dict)
                    else []
                ) is None:
                    raw_rows = self._read_menu_rows(visual, key)
            schema = expected["table_data"][0] if expected["table_data"] else {}
            details = raw_rows
            if isinstance(schema, dict) and self._identity_keys(schema):
                details = [row for row in raw_rows if self._row_is_detail(row, schema)]
            if expected["table_data"] and not details:
                raise AssertionError(f"{key}.table_data: table returned no rows")
            found["table_data"] = [
                self._align_record(row, schema) for row in details if isinstance(schema, dict)
            ]
        if isinstance(expected.get("total"), dict):
            found["total"] = self._read_total(raw_rows, expected["total"])
        for child, child_expected in expected.items():
            if child in {"title", "active_tab", "secondary_tab", "table_data", "total", "type"}:
                continue
            if child_expected is None:
                continue
            found[child] = self._read_block_value(child, child_expected, block)
        return found

    def _read_labeled_bars(self, schema: dict) -> list[dict]:
        """Category and value pairs painted as columns when the tab has no grid.

        A column's accessible name is the category plus its value. An axis
        caption with no column is zero.
        """
        identities = self._identity_keys(schema)
        if len(identities) != 1:
            return []
        label_key = identities[0]
        value_key = next(
            (
                key
                for key in schema
                if key != label_key and key not in {"type", "title", "tab_name"}
            ),
            "",
        )
        if not value_key:
            return []
        script = """() => {
          const plain = (value) => (value || '')
            .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
            .replace(/[\\u200b\\u200c\\u200d\\u2060\\ufeff\\u00ad]/g, '')
            .replace(/\\s+/g, ' ')
            .trim();
          const out = [];
          const seen = new Set();
          const push = (raw) => {
            const text = plain(raw);
            if (!text || text.length > 80 || seen.has(text)) return;
            seen.add(text);
            out.push(text);
          };
          for (const el of document.querySelectorAll('[aria-label], [title], text, tspan')) {
            push(el.getAttribute && el.getAttribute('aria-label'));
            push(el.getAttribute && el.getAttribute('title'));
            if (el.namespaceURI && String(el.namespaceURI).includes('svg')) push(el.textContent);
          }
          return out.slice(0, 80);
        }"""
        texts: list[str] = []
        for frame in self.page.frames:
            try:
                found = frame.evaluate(script)
            except Exception:
                continue
            if isinstance(found, list):
                texts.extend(str(item) for item in found if item)
        rows: list[dict] = []
        seen: set[str] = set()
        valued = re.compile(r"^(?P<label>.+?)\s+(?P<num>-?\d+(?:\.\d+)?)$")
        for text in texts:
            cleaned = _plain(text).strip(" .:")
            match = valued.match(cleaned)
            if match is None or not _HEBREW.search(match.group("label")):
                continue
            label = match.group("label").strip(" .:")
            if label in seen or label.startswith("בחר"):
                continue
            seen.add(label)
            rows.append({label_key: label, value_key: match.group("num")})
        for text in texts:
            label = _plain(text).strip(" .:")
            if not label or not _HEBREW.search(label) or _measure_text(label):
                continue
            if label in seen or label.startswith("בחר") or len(label) < 3:
                continue
            if any(label in existing or existing in label for existing in seen):
                continue
            seen.add(label)
            rows.append({label_key: label, value_key: "0"})
        return rows

    def _describe_tab_visuals(self, tab_name: str) -> str:
        """Column headers and visuals under the tab when the header raise fires.

        The string is diagnostic only. It does not click or choose a grid.
        """
        parts: list[str] = []
        header_budget = 12
        for visual in self._visuals_under_tab(tab_name)[:8]:
            has_grid = False
            for role in ("grid", "table", "treegrid"):
                nodes = visual.get_by_role(role)
                try:
                    count = min(nodes.count(), 4)
                except Exception:
                    continue
                for index in range(count):
                    try:
                        if nodes.nth(index).is_visible():
                            has_grid = True
                            break
                    except Exception:
                        continue
                if has_grid:
                    break
            headers: list[str] = []
            if header_budget > 0:
                header_nodes = visual.get_by_role("columnheader")
                try:
                    header_count = min(header_nodes.count(), header_budget)
                except Exception:
                    header_count = 0
                for index in range(header_count):
                    try:
                        node = header_nodes.nth(index)
                        if not node.is_visible():
                            continue
                        raw = node.inner_text(timeout=300) or ""
                    except Exception:
                        continue
                    first = raw.splitlines()[0].strip() if raw.splitlines() else raw.strip()
                    if not first:
                        continue
                    headers.append(first)
                    header_budget -= 1
                    if header_budget <= 0:
                        break
            parts.append(f"grid={has_grid}, headers={headers}")
        return "; ".join(parts)

    def _schema_is_gap(self, schema: dict) -> bool:
        """True for the gap-reasons schema, which has both gap columns."""
        return (
            isinstance(schema, dict)
            and "פער" in schema
            and "פער_מופיע" in schema
        )

    def _column_header_labels(self, root: Locator, limit: int = 12) -> list[str]:
        """Visible column-header texts on ``root``, first line only."""
        labels: list[str] = []
        nodes = root.get_by_role("columnheader")
        try:
            count = min(nodes.count(), max(limit, 1))
        except Exception:
            return labels
        for index in range(count):
            try:
                node = nodes.nth(index)
                if not node.is_visible():
                    continue
                raw = node.inner_text(timeout=300) or ""
            except Exception:
                continue
            first = raw.splitlines()[0].strip() if raw.splitlines() else raw.strip()
            if not first or first in labels:
                continue
            labels.append(first)
            if len(labels) >= limit:
                break
        return labels

    def _split_grid_for_distinctive(self, wanted: set[str]) -> Locator | None:
        """Lower visible grid in the open report view that exposes ``wanted``.

        The search uses the same frames as the Back to report control.
        A visual under the tab title is not this grid.
        """
        if not wanted:
            return None
        best: Locator | None = None
        best_y = -1.0
        for root in self._export_search_roots():
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                try:
                    count = min(nodes.count(), 12)
                except Exception:
                    continue
                for index in range(count):
                    candidate = nodes.nth(index)
                    try:
                        if not candidate.is_visible():
                            continue
                        box = candidate.bounding_box()
                    except Exception:
                        continue
                    if box is None or not self._grid_matches_distinctive(candidate, wanted):
                        continue
                    if best is None or box["y"] > best_y:
                        best = candidate
                        best_y = box["y"]
        return best

    def _await_split_grid(self, wanted: set[str]) -> Locator | None:
        """Split grid once Show as a table has painted its column header."""
        found = self._split_grid_for_distinctive(wanted)
        if found is not None or not wanted:
            return found
        labels: list[str] = []
        for label in sorted(wanted):
            if not label:
                continue
            spaced = label.replace("_", " ")
            for text in (label, spaced):
                if text not in labels:
                    labels.append(text)
        pattern = re.compile("|".join(re.escape(label) for label in labels))
        deadline = time.monotonic() + (self.timeout / 1000)
        while time.monotonic() < deadline:
            found = self._split_grid_for_distinctive(wanted)
            if found is not None:
                return found
            remaining = int((deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                break
            for root in self._export_search_roots():
                slice_ms = min(remaining, 1000)
                try:
                    root.get_by_role("columnheader").filter(has_text=pattern).first.wait_for(
                        state="visible", timeout=slice_ms
                    )
                except Exception:
                    remaining = int((deadline - time.monotonic()) * 1000)
                    if remaining <= 0:
                        break
                    continue
                break
        return self._split_grid_for_distinctive(wanted)

    def _open_view_column_headers(self, limit: int = 12) -> list[str]:
        """Column headers visible while Show as a table is still open."""
        found: list[str] = []
        for root in self._export_search_roots():
            for label in self._column_header_labels(root, limit=limit):
                if label in found:
                    continue
                found.append(label)
                if len(found) >= limit:
                    return found
        return found

    def _frame_grid_covering_headers(self, headers: Sequence[str] | None) -> Locator | None:
        """Smallest visible frame grid that shows every required header.

        A grid with no column headers does not qualify. One shared header
        is not enough.
        """
        best: Locator | None = None
        best_area: float | None = None
        for grid in self._visible_data_grids(self._report_frame()):
            if not self._column_header_labels(grid):
                continue
            if not self._node_covers_headers(grid, headers):
                continue
            try:
                region = grid.bounding_box()
            except Exception:
                continue
            if region is None:
                continue
            area = float(region["width"] * region["height"])
            if best_area is None or area < best_area:
                best = grid
                best_area = area
        return best

    def _nearest_grid_under_tab(self, tab_name: str) -> Locator | None:
        """Closest visible grid under the tab, even when its headers do not match."""
        for visual in self._visuals_under_tab(tab_name):
            grids = self._visible_data_grids(visual)
            if grids:
                return grids[0]
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return None
        tab_bottom = box["y"] + box["height"]
        best: Locator | None = None
        best_gap: float | None = None
        for grid in self._visible_data_grids(self._report_frame()):
            try:
                region = grid.bounding_box()
            except Exception:
                continue
            if region is None or self._box_covers_tab(region, box):
                continue
            if region["y"] + region["height"] < tab_bottom - 4:
                continue
            gap = max(0.0, region["y"] - tab_bottom)
            if best_gap is None or gap < best_gap:
                best = grid
                best_gap = gap
        return best

    def _identity_row_text(self, grid: Locator, identity: str) -> str:
        """Cell text of the visible row that carries ``identity``."""
        rows = self._read_screen3_visible(grid, matrix=True)
        if not rows:
            rows = self._read_screen3_visible(grid, matrix=False)
        for row in rows:
            if not isinstance(row, dict):
                continue
            blob = " | ".join(f"{key}={value}" for key, value in row.items())
            if identity in blob:
                return blob
        return ""

    def _gap_mismatch_text(self, tab_name: str, grid: Locator | None) -> str:
        """Headers and the gap identity row when the chosen grid is not the gap matrix."""
        headers: list[str] = []
        sample = ""
        if grid is not None:
            headers = self._column_header_labels(grid)
            sample = self._identity_row_text(grid, "סיום לימודים")
        return (
            f"{tab_name}.table_data: gap grid mismatch "
            f"(headers={headers}, row={sample}, chart={getattr(self, '_gap_chart_debug', '')})"
        )

    def _visuals_opening_below_tab(self, tab_name: str) -> list[Locator]:
        """Visuals whose top sits at or below the tab, closest and smallest first.

        ``_visuals_under_tab`` can be empty when the tab panel does not
        contain the chart. Page-sized ancestors and visuals that start
        above the tab are skipped.
        """
        found = self._visuals_under_tab(tab_name)
        if found:
            return found
        box, _scope = self._tab_box_and_scope(tab_name)
        if box is None:
            return []
        containers = self._report_frame().locator(
            "[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']"
        )
        try:
            count = min(containers.count(), 40)
        except Exception:
            return []
        tab_bottom = box["y"] + box["height"]
        tab_right = box["x"] + box["width"]
        ranked: list[tuple[float, float, int, Locator]] = []
        for index in range(count):
            node = containers.nth(index)
            try:
                if not node.is_visible():
                    continue
                region = node.bounding_box()
            except Exception:
                continue
            if region is None or region["height"] > 640 or region["height"] < 40:
                continue
            if region["y"] + region["height"] < tab_bottom + 8:
                continue
            if region["y"] < box["y"] - 220:
                continue
            overlaps_x = (
                region["x"] < tab_right + 80 and region["x"] + region["width"] > box["x"] - 80
            )
            if not overlaps_x:
                continue
            gap = abs((region["y"] + region["height"] / 2) - (tab_bottom + 80))
            area = float(region["width"] * region["height"])
            ranked.append((gap, area, index, node))
        ranked.sort(key=lambda item: (item[0], item[1]))
        return [node for _, _, _, node in ranked]

    def _read_gap_column_chart(self, tab_name: str, schema: dict) -> list[dict]:
        """Category values painted as columns under the gap tab.

        The tab shows a column chart, not a matrix. The measure is the bar
        height against the axis on that visual. Summary cards and another
        tab's grid are not read. A missing number is not stored as zero.
        """
        identities = self._identity_keys(schema)
        if len(identities) != 1:
            return []
        label_key = identities[0]
        value_key = next(
            (
                key
                for key in schema
                if key != label_key and key not in {"type", "title", "tab_name"}
            ),
            "",
        )
        if not value_key:
            return []
        notes: list[str] = []
        visuals = self._visuals_opening_below_tab(tab_name)
        for visual in visuals:
            pairs = self._column_pairs_in_visual(visual)
            if not pairs:
                continue
            notes.append(", ".join(f"{label}={value}" for label, value in pairs[:12]))
            self._gap_chart_debug = "; ".join(notes)
            return [{label_key: label, value_key: value} for label, value in pairs]
        band = self._column_band_below_tab(tab_name)
        pairs = self._gap_pairs_from_band(band) if isinstance(band, dict) else []
        if not pairs:
            pairs = self._pairs_from_column_payload(band) if isinstance(band, dict) else []
        if pairs:
            self._gap_chart_debug = ", ".join(f"{label}={value}" for label, value in pairs[:12])
            return [{label_key: label, value_key: value} for label, value in pairs]
        sample = ""
        bar_count = 0
        if isinstance(band, dict):
            bar_count = len(band.get("bars") or [])
            bits = []
            for item in band.get("texts") or []:
                if isinstance(item, dict) and item.get("text"):
                    bits.append(str(item["text"]))
                if len(bits) >= 8:
                    break
            sample = "|".join(bits)
        self._gap_chart_debug = (
            self._describe_gap_chart(tab_name, visuals)
            + f" band_bars={bar_count} sample={sample}"
        )
        return []

    def _column_band_below_tab(self, tab_name: str) -> dict | None:
        """Texts and bars in the strip directly under the gap tab title."""
        try:
            payload = self._report_content_frame().evaluate(
                """(tabName) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
                    .replace(/[\\u200b\\u200c\\u200d\\u2060\\ufeff\\u00ad]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const wanted = plain(tabName);
                  let tab = null;
                  for (const el of document.querySelectorAll('button, [role="tab"], [role="button"], span, div')) {
                    if (el.childElementCount > 2) continue;
                    const text = plain(el.innerText || el.textContent || '');
                    if (text !== wanted) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width < 24 || rect.height < 8 || rect.height > 48) continue;
                    tab = rect;
                    break;
                  }
                  if (!tab) return null;
                  const top = tab.bottom + 4;
                  const bottom = tab.bottom + 360;
                  const left = Math.max(0, tab.left - 520);
                  const right = tab.right + 360;
                  const inside = (rect) => {
                    const x = rect.left + rect.width / 2;
                    const y = rect.top + rect.height / 2;
                    return x >= left && x <= right && y >= top && y <= bottom;
                  };
                  const texts = [];
                  const bars = [];
                  for (const node of document.querySelectorAll('text, tspan, span, div, [aria-label]')) {
                    const rect = node.getBoundingClientRect();
                    if (!inside(rect)) continue;
                    const aria = node.getAttribute && node.getAttribute('aria-label');
                    const text = plain(aria || (node.childElementCount ? '' : node.textContent)).split('\\n')[0];
                    if (!text || text.length > 80 || texts.length >= 200) continue;
                    texts.push({ text, x: rect.left + rect.width / 2, y: rect.top, bottom: rect.bottom });
                  }
                  for (const node of document.querySelectorAll('rect, path')) {
                    const rect = node.getBoundingClientRect();
                    if (!inside(rect)) continue;
                    if (rect.width < 6 || rect.width > 160 || rect.height < 1 || rect.height > 320) continue;
                    if (bars.length >= 80) break;
                    bars.push({
                      x: rect.left + rect.width / 2,
                      top: rect.top,
                      bottom: rect.bottom,
                      h: rect.height,
                      aria: plain((node.getAttribute('aria-label') || '') + ' ' + (node.getAttribute('title') || ''))
                    });
                  }
                  return { texts, bars, top, bottom, left, width: right - left, height: bottom - top };
                }""",
                tab_name,
            )
        except Exception:
            return None
        return payload if isinstance(payload, dict) else None

    def _column_pairs_in_visual(self, visual: Locator) -> list[tuple[str, str]]:
        """Hebrew category and bar value inside one visual."""
        try:
            payload = visual.evaluate(
                """(el) => {
                  const plain = (value) => (value || '')
                    .replace(/[\\u200e\\u200f\\u202a-\\u202e\\u2066-\\u2069]/g, '')
                    .replace(/[\\u200b\\u200c\\u200d\\u2060\\ufeff\\u00ad]/g, '')
                    .replace(/\\s+/g, ' ')
                    .trim();
                  const box = el.getBoundingClientRect();
                  if (box.width < 120 || box.height < 80) return null;
                  const texts = [];
                  const pushText = (text, rect) => {
                    if (texts.length >= 200) return;
                    if (!text || text.length > 80) return;
                    if (rect.width < 2 || rect.height < 2) return;
                    if (rect.bottom < box.top || rect.top > box.bottom) return;
                    texts.push({
                      text,
                      x: rect.left + rect.width / 2,
                      y: rect.top,
                      bottom: rect.bottom
                    });
                  };
                  for (const node of el.querySelectorAll('text, tspan, span, div, [aria-label], [title]')) {
                    const rect = node.getBoundingClientRect();
                    const aria = node.getAttribute && (node.getAttribute('aria-label') || node.getAttribute('title'));
                    if (aria) pushText(plain(aria).split('\\n')[0], rect);
                    if (node.childElementCount === 0) pushText(plain(node.textContent).split('\\n')[0], rect);
                  }
                  const pushBar = (rect, aria) => {
                    if (rect.width < 6 || rect.width > box.width * 0.45) return;
                    if (rect.height < 1 || rect.height > box.height * 0.92) return;
                    if (rect.bottom < box.top + 8 || rect.top > box.bottom - 8) return;
                    bars.push({
                      x: rect.left + rect.width / 2,
                      top: rect.top,
                      bottom: rect.bottom,
                      h: rect.height,
                      aria: plain(aria)
                    });
                  };
                  const bars = [];
                  for (const node of el.querySelectorAll('rect, path')) {
                    pushBar(
                      node.getBoundingClientRect(),
                      (node.getAttribute('aria-label') || '') + ' ' + (node.getAttribute('title') || '')
                    );
                  }
                  if (!bars.length) {
                    for (const node of el.querySelectorAll('div')) {
                      const style = window.getComputedStyle(node);
                      const bg = style.backgroundColor || '';
                      if (!bg || bg === 'transparent' || bg === 'rgba(0, 0, 0, 0)') continue;
                      pushBar(node.getBoundingClientRect(), node.getAttribute('aria-label') || '');
                    }
                  }
                  return {
                    texts,
                    bars,
                    top: box.top,
                    bottom: box.bottom,
                    left: box.left,
                    width: box.width,
                    height: box.height
                  };
                }"""
            )
        except Exception:
            return []
        if not isinstance(payload, dict):
            return []
        return self._pairs_from_column_payload(payload)

    def _describe_gap_chart(self, tab_name: str, visuals: list) -> str:
        """Short inventory when the gap chart did not yield rows."""
        box, _scope = self._tab_box_and_scope(tab_name)
        tab = "none"
        if box:
            tab = f"y={int(box['y'])},h={int(box['height'])},x={int(box['x'])}"
        samples: list[str] = []
        if not visuals:
            containers = self._report_frame().locator(
                "[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']"
            )
            try:
                count = min(containers.count(), 8)
            except Exception:
                count = 0
            samples.append(f"frame={count}")
            for index in range(count):
                node = containers.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    region = node.bounding_box()
                except Exception:
                    continue
                if not region:
                    continue
                samples.append(
                    f"y={int(region['y'])},h={int(region['height'])},w={int(region['width'])}"
                )
        for visual in visuals[:3]:
            try:
                sample = visual.evaluate(
                    """(el) => {
                      const plain = (value) => (value || '').replace(/\\s+/g, ' ').trim();
                      const bits = [];
                      for (const node of el.querySelectorAll('text, tspan, span, div, [aria-label]')) {
                        const aria = node.getAttribute && node.getAttribute('aria-label');
                        const text = plain(aria || (node.childElementCount ? '' : node.textContent)).split('\\n')[0];
                        if (!text || text.length > 40 || bits.includes(text)) continue;
                        bits.push(text);
                        if (bits.length >= 8) break;
                      }
                      return bits.join('|') + ' rects=' + el.querySelectorAll('rect').length;
                    }"""
                )
            except Exception as exc:
                sample = type(exc).__name__
            samples.append(str(sample)[:180])
        return f"under={len(visuals)} tab={tab} " + " || ".join(samples)

    def _gap_pairs_from_band(self, payload: dict) -> list[tuple[str, str]]:
        """Gap category and painted column value from the band under the tab."""
        texts = payload.get("texts") if isinstance(payload.get("texts"), list) else []
        bars = payload.get("bars") if isinstance(payload.get("bars"), list) else []
        skip = {
            "פער מופיע",
            "תמונה",
            "כל הרשויות",
            "ניתן למיון",
            "תוויות סידרה",
        }
        fragments: list[dict] = []
        for item in texts:
            if not isinstance(item, dict):
                continue
            text = _plain(item.get("text", "")).strip(" .:")
            if not text or text in skip or not _HEBREW.search(text):
                continue
            if (
                "מקור הנתונים" in text
                or "פריטים" in text
                or "ניתן למיון" in text
                or "תוויות" in text
                or "התוויית" in text
                or text.startswith("פותח")
            ):
                continue
            try:
                x = float(item.get("x"))
                y = float(item.get("y"))
            except (TypeError, ValueError):
                continue
            fragments.append({"text": text, "x": x, "y": y})
        groups: list[dict] = []
        for item in sorted(fragments, key=lambda part: (part["x"], part["y"])):
            placed = False
            for group in groups:
                if abs(group["x"] - item["x"]) <= 18:
                    group["parts"].append(item)
                    placed = True
                    break
            if not placed:
                groups.append({"x": item["x"], "parts": [item]})
        pairs: list[tuple[str, str]] = []
        seen: set[str] = set()
        for group in groups:
            parts = sorted(group["parts"], key=lambda part: part["y"])
            label = " ".join(dict.fromkeys(part["text"] for part in parts))
            label = " ".join(label.split())
            if len(label) < 3 or label in seen:
                continue
            value = "0"
            best = None
            for bar in bars:
                if not isinstance(bar, dict):
                    continue
                try:
                    distance = abs(float(bar.get("x")) - group["x"])
                except (TypeError, ValueError):
                    continue
                if distance > 42:
                    continue
                if best is None or distance < best:
                    best = distance
                    aria = _plain(str(bar.get("aria") or ""))
                    value = aria if re.fullmatch(r"-?\d+(?:\.\d+)?", aria) else "0"
            seen.add(label)
            pairs.append((label, value))
        return pairs if len(pairs) >= 2 else []

    def _pairs_from_column_payload(self, payload: dict) -> list[tuple[str, str]]:
        """Map axis labels to the column above them."""
        texts = payload.get("texts") if isinstance(payload.get("texts"), list) else []
        bars = payload.get("bars") if isinstance(payload.get("bars"), list) else []
        try:
            top = float(payload.get("top"))
            height = float(payload.get("height"))
            left = float(payload.get("left"))
            width = float(payload.get("width"))
        except (TypeError, ValueError):
            return []
        if height <= 0:
            return []
        valued = re.compile(r"^(?P<label>.+?)\s+(?P<num>-?\d+(?:\.\d+)?)$")
        named: list[tuple[str, str]] = []
        seen_named: set[str] = set()
        sources = list(bars)
        for item in texts:
            if isinstance(item, dict):
                sources.append({"aria": item.get("text", "")})
        for source in sources:
            if not isinstance(source, dict):
                continue
            match = valued.match(_plain(source.get("aria", source.get("text", ""))).strip(" .:"))
            if match is None or not _HEBREW.search(match.group("label")):
                continue
            label = match.group("label").strip(" .:")
            if label in {"כל הרשויות", "שינוי מגמה חיובי"} or label in seen_named:
                continue
            seen_named.add(label)
            named.append((label, match.group("num")))
        if len(named) >= 2:
            return named
        if not bars:
            return named
        axis: list[tuple[float, float]] = []
        for item in texts:
            if not isinstance(item, dict):
                continue
            text = _plain(item.get("text", ""))
            if not _measure_text(text):
                continue
            try:
                x = float(item.get("x"))
                y = float(item.get("y"))
                number = float(text.replace(",", ""))
            except (TypeError, ValueError):
                continue
            if x > left + width * 0.35:
                continue
            axis.append((y, number))
        if not axis:
            return []
        axis.sort(key=lambda item: item[0])
        max_y, max_value = axis[0]
        zero_y = next((y for y, number in axis if number == 0), top + height * 0.75)
        span = zero_y - max_y
        if span < 8:
            return []
        floor = top + height * 0.55
        fragments: list[dict] = []
        for item in texts:
            if not isinstance(item, dict):
                continue
            text = _plain(item.get("text", "")).strip(" .:")
            if not text or not _HEBREW.search(text) or _measure_text(text):
                continue
            if text in {"כל הרשויות", "שינוי מגמה חיובי"}:
                continue
            try:
                y = float(item.get("y"))
                x = float(item.get("x"))
            except (TypeError, ValueError):
                continue
            if y < floor:
                continue
            fragments.append({"text": text, "x": x, "y": y})
        groups: list[dict] = []
        for item in fragments:
            placed = False
            for group in groups:
                if abs(group["x"] - item["x"]) <= 16:
                    group["parts"].append(item)
                    placed = True
                    break
            if not placed:
                groups.append({"x": item["x"], "parts": [item]})
        pairs: list[tuple[str, str]] = []
        seen: set[str] = set()
        for group in groups:
            parts = sorted(group["parts"], key=lambda part: part["y"])
            label = " ".join(part["text"] for part in parts)
            label = " ".join(label.split())
            if len(label) < 3 or label in seen:
                continue
            bar = None
            best = None
            for candidate in bars:
                if not isinstance(candidate, dict):
                    continue
                try:
                    distance = abs(float(candidate.get("x")) - group["x"])
                    bar_h = float(candidate.get("h"))
                    bar_top = float(candidate.get("top"))
                except (TypeError, ValueError):
                    continue
                if distance > 42:
                    continue
                if best is None or distance < best:
                    best = distance
                    bar = (bar_h, bar_top)
            if bar is None:
                continue
            bar_h, bar_top = bar
            if bar_h < span * 0.12:
                shown = "0"
            else:
                ratio = (zero_y - bar_top) / span
                number = max(0.0, ratio) * max_value
                shown = str(int(round(number))) if abs(number - round(number)) < 0.2 else f"{number:.2f}"
            seen.add(label)
            pairs.append((label, shown))
        return pairs

    def _read_tab_section(self, expected: dict, block: dict) -> dict:
        """Each tab named in the block, then that tab's table and total."""
        found: dict = {}
        tabs = expected.get("available_tabs")
        if isinstance(tabs, list):
            found["available_tabs"] = [self._confirm_label(str(label)) for label in tabs]
        for child, spec in expected.items():
            if child == "available_tabs" or not isinstance(spec, dict):
                continue
            if "tab_name" not in spec:
                found[child] = self._read_block_value(child, spec, block)
                continue
            self._click_named(str(spec["tab_name"]))
            self.wait_for_block_idle()
            tab_out: dict = {}
            time_range = spec.get("time_range_filter")
            if isinstance(time_range, str) and time_range:
                self._click_named(time_range)
                self.wait_for_block_idle()
                tab_out["time_range_filter"] = self._confirm_label(time_range)
            secondary_range = spec.get("secondary_time_range")
            if isinstance(secondary_range, str) and secondary_range:
                tab_out["secondary_time_range"] = self._confirm_label(secondary_range)
            raw_rows: list[dict] = []
            if isinstance(spec.get("table_data"), list):
                schema = spec["table_data"][0] if spec["table_data"] and isinstance(spec["table_data"][0], dict) else {}
                headers = list(schema.keys()) if isinstance(schema, dict) else []
                distinctive = (
                    self._distinctive_headers(schema) if isinstance(schema, dict) else set()
                )
                use_header_visual = (
                    isinstance(time_range, str) and bool(time_range) and bool(distinctive)
                )
                gap_schema = self._schema_is_gap(schema) if isinstance(schema, dict) else False
                open_headers: list[str] = []
                rejected_grid: Locator | None = None
                gap_grid: Locator | None = None
                if use_header_visual:
                    # A grid already under this tab is the table. Show as a table
                    # runs only when that grid is absent. The split table lives in
                    # the open report view, so the tab title is not its locator.
                    tab_name = str(spec["tab_name"])
                    grid = self._await_tab_measure_grid(tab_name, distinctive)
                    if grid is not None:
                        raw_rows = self._read_header_rows(grid, schema)
                    else:
                        opened = False
                        try:
                            self._open_show_as_table(self._open_tab_chart(), tab_name)
                            opened = True
                            open_headers = self._open_view_column_headers()
                            if not self._export_back_visible(self.timeout):
                                raise AssertionError(
                                    f"{tab_name}: 'חזרה לדוח' was not visible after Show as a table"
                                )
                            split = self._await_split_grid(distinctive)
                            if split is not None:
                                raw_rows = self._rows_with_measure(
                                    self._read_header_rows(split, schema),
                                    schema,
                                )
                        finally:
                            if opened:
                                self._back_to_report(tab_name)
                            else:
                                # A menu miss must stay the original error.
                                self._dismiss_context_menu()
                else:
                    tab_name = str(spec["tab_name"])
                    # Stay inside the tab region until its own grid is painted.
                    root = self._active_tab_root(tab_name, headers)
                    if root is None and self._tab_has_visual(tab_name):
                        root = self._await_active_tab_root(tab_name, headers)
                    grid = (
                        self._read_target_for_headers(root, headers)
                        if root is not None
                        else None
                    )
                    if grid is None:
                        grid = self._covering_grid_below_tab(tab_name, headers)
                    if grid is None:
                        grid = self._frame_grid_covering_headers(headers)
                    if grid is not None and (
                        not self._column_header_labels(grid)
                        or not self._node_covers_headers(grid, headers)
                    ):
                        rejected_grid = grid
                        grid = None
                    if grid is not None:
                        gap_grid = grid
                        raw_rows = collect_virtualized_rows(
                            grid,
                            self._read_screen3_visible,
                            lambda row: "\x1f".join(str(value) for value in row.values()),
                            timeout_ms=self.timeout,
                        )
                    elif gap_schema:
                        rejected_grid = rejected_grid or self._nearest_grid_under_tab(tab_name)
                    elif not raw_rows:
                        raw_rows = self._read_menu_rows(
                            self._menu_host(), tab_name
                        )
                    if gap_schema and not raw_rows:
                        raw_rows = self._read_gap_column_chart(tab_name, schema)
                details = raw_rows
                if isinstance(schema, dict) and self._identity_keys(schema):
                    details = [row for row in raw_rows if self._row_is_detail(row, schema)]
                if (
                    spec["table_data"]
                    and not details
                    and isinstance(schema, dict)
                    and not use_header_visual
                    and not gap_schema
                ):
                    details = self._read_labeled_bars(schema)
                if use_header_visual and not details:
                    export_keys: list[str] = []
                    for row in raw_rows:
                        if not isinstance(row, dict):
                            continue
                        for key in row:
                            label = str(key)
                            if label in export_keys:
                                continue
                            export_keys.append(label)
                            if len(export_keys) >= 12:
                                break
                        if len(export_keys) >= 12:
                            break
                    raise AssertionError(
                        f"{spec['tab_name']}.table_data: header was not visible "
                        f"(export_keys={export_keys}, headers={open_headers})"
                    )
                if gap_schema and spec["table_data"] and not details:
                    logged = rejected_grid or gap_grid
                    if logged is None:
                        logged = self._nearest_grid_under_tab(str(spec["tab_name"]))
                    raise AssertionError(
                        self._gap_mismatch_text(str(spec["tab_name"]), logged)
                    )
                if spec["table_data"] and not details:
                    raise AssertionError(
                        f"{spec['tab_name']}.table_data: table returned no rows"
                    )
                tab_out["table_data"] = [
                    self._align_record(row, schema) for row in details if isinstance(schema, dict)
                ]
            if isinstance(spec.get("total"), dict):
                tab_out["total"] = self._read_total(raw_rows, spec["total"])
            found[child] = tab_out
        return found

    def _read_block_value(self, key: str, expected, block: dict):
        """Dispatch one YAML node by its shape."""
        if isinstance(expected, list):
            if not expected or isinstance(expected[0], str):
                return self._read_name_list(key)
            if isinstance(expected[0], dict) and "role" in expected[0]:
                return self._read_roles(expected)
            if isinstance(expected[0], dict):
                return self._read_table_rows(key, expected, block)
            return []
        if not isinstance(expected, dict):
            return self._metric_near("", self._filter_role_name(key), "text")
        if expected.get("type") in {"donut", "gauge", "card"}:
            return self._read_typed_visual(key, expected)
        if "available_tabs" in expected or any(
            isinstance(value, dict) and "tab_name" in value for value in expected.values()
        ):
            return self._read_tab_section(expected, block)
        if "table_data" in expected or "active_tab" in expected:
            return self._read_section(key, expected, block)
        if expected and all(
            isinstance(value, dict) and value.get("type") in {"donut", "gauge", "card"}
            for value in expected.values()
        ):
            return {
                child: self._read_typed_visual(child, spec)
                for child, spec in expected.items()
            }
        return self._read_summary(key, expected)

    def read_block_metrics(self, block: dict) -> dict:
        """Data keys of ``block``. Locator keys are not returned."""
        if not isinstance(block, dict):
            raise AssertionError("read_block_metrics expected a mapping")
        self._block_export_cache = None
        expect(self._block_ready_locator().first).to_be_visible(timeout=self.timeout)
        found: dict = {}
        if "date" in block:
            if isinstance(block.get("date"), list):
                found["date"] = [str(item.get("text") or "") for item in self._header_dates()]
            else:
                found["date"] = self._read_date()
        filters = block.get("filters")
        if isinstance(filters, dict):
            selected: dict = {}
            for key, value in filters.items():
                if value is None:
                    continue
                selected[key] = self._read_block_filter(key, many=isinstance(value, list))
            found["filters"] = selected
        for key, value in block.items():
            if key in {"title", "screen_number", "view_mode", "date", "filters"}:
                continue
            if key == "show_as_table_summary" and isinstance(value, dict):
                found[key] = self._read_summary_record(key, value, block)
                continue
            if key == "table_data" and isinstance(value, list):
                found[key] = self._read_table_rows(key, value, block)
                continue
            if key == "roles" and isinstance(value, list):
                found[key] = self._read_roles(value)
                continue
            found[key] = self._read_block_value(key, value, block)
        filters_again = block.get("filters")
        if isinstance(filters_again, dict) and isinstance(found.get("filters"), dict):
            for key, value in filters_again.items():
                if value is None or found["filters"].get(key):
                    continue
                found["filters"][key] = self._read_block_filter(
                    key, many=isinstance(value, list)
                )
        return found

    def read_screen_4_metrics(self, block: dict) -> dict:
        """Screen 4 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)

    def read_screen_5_metrics(self, block: dict) -> dict:
        """Screen 5 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)

    def read_screen_6_metrics(self, block: dict) -> dict:
        """Screen 6 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)

    def read_screen_7_metrics(self, block: dict) -> dict:
        """Screen 7 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)
