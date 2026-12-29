"""Shared Authorities Status report behavior."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence
from playwright.sync_api import Locator, Page, expect
from config.settings import settings
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.components.virtual_grid import scroll_grid, wait_for_grid_paint, collect_virtualized_rows
from core.portal.page import ReportShell
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, restore_read_state, save_read_state, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY
from core.portal.page import OverlayOptions
from core.components.input import InputOptions, fill_input
from core.components.visual import EXACT_VISUAL_ANCESTOR, VisualContainerOptions, find_visual_container
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=None)
def load_script(relative_path: str) -> str:
    """Read a UTF-8 JavaScript asset relative to pages/authorities_status/js/."""
    return (Path(__file__).resolve().parent / "js" / relative_path).read_text(encoding="utf-8")


_BIDI = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")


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


_SCREEN_2_NAV_ROLES = ("tab", "button", "menuitem", "option", "link")


_SHOW_TABLE_LABELS = ("הצג כטבלה", "הצג טבלה", "Show as a table")


_BACK_TO_REPORT_LABELS = ("חזרה לדוח", "Back to report")


_ACTIVE_PAGE_CAPTION_JS = load_script("common/active_page_caption.js")


_LEFT_EXPORT_PAGE_JS = load_script("common/left_export_page.js")


def plain(raw) -> str:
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
    cleaned = plain(text)
    return (
        cleaned.startswith("בחר")
        or cleaned.startswith("בחיר")
        or cleaned.startswith("גלול")
    )


def _fold_header(label: str) -> str:
    """Column key: quotes removed, then internal whitespace folded to ``_``."""
    text = fold_quotes(label).replace('"', "").replace("'", "")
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
        label = _fold_header(text)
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
                label = "_label" if str(key).startswith("_label") else _fold_header(str(key))
            else:
                label = _fold_header(str(key))
            if not label:
                continue
            item[label] = plain(value) if label == "selected" else _join_cell(value)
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
    return (
        plain(text)
        .replace("\u05f4", '"')
        .replace("״", '"')
        .replace("\u05f3", "'")
        .replace("׳", "'")
    )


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



class AuthoritiesStatusCommon(ReportShell):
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
        for known_id, role_name in FILTER_ROLES:
            if known_id == slicer_id:
                return role_name
        known = ", ".join(known_id for known_id, _name in FILTER_ROLES)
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
            timeout_ms=self.timeout, retry_page=self,
        )

    def _visible_slicer_control(self, slicer: Slicer, slicer_id: str) -> Locator | None:
        """Visible combobox for ``slicer_id``, skipping a hidden duplicate."""
        control = slicer.control(slicer_id)
        count = self.retry_with_backoff(
            lambda _retry_step: (control.count()),
            description=f"AuthoritiesStatusPage._visible_slicer_control: read for slicer_id={redact_read_error(slicer_id)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = control.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"AuthoritiesStatusPage._visible_slicer_control: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,)):
                return node
        return None

    def _chip_texts_match_placeholder(self, placeholder: str, chips: list[str]) -> bool:
        """True when chip text belongs to this SmartFilter prompt."""
        if placeholder == "בחירת מחוז":
            return any("מחוז" in item for item in chips)
        if placeholder == "בחירת נפה":
            return any("נפת" in item or "נפה" in item for item in chips)
        return True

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
        shown = plain(control.inner_text(timeout=self.timeout))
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
            shown = plain(control.inner_text(timeout=self.timeout))
            if value in shown:
                try:
                    self.dismiss_overlay(options=ESCAPE_OVERLAY)
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._select_date: cleanup for value={redact_read_error(value)}")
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
            count = self.retry_with_backoff(
                lambda _retry_step: (min(rows.count(), 8)),
                description='AuthoritiesStatusPage._visible_date_choice_row: read for rows',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (row.is_visible()), description='AuthoritiesStatusPage._visible_date_choice_row: read for row', retry_on=(PlaywrightError,)):
                    return row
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
            count = self.retry_with_backoff(
                lambda _retry_step: (boxes.count()),
                description='AuthoritiesStatusPage._date_listbox: read for boxes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                box = boxes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not box.is_visible()), description='AuthoritiesStatusPage._date_listbox: read for box', retry_on=(PlaywrightError,)):
                    continue
                label = plain(box.get_attribute("aria-label") or "")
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
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(candidate.count(), 8)),
                    description=f"AuthoritiesStatusPage._visible_date_choice: read for value={redact_read_error(value)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    node = candidate.nth(index)
                    if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"AuthoritiesStatusPage._visible_date_choice: read for value={redact_read_error(value)}", retry_on=(PlaywrightError,)):
                        return node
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
                count = self.retry_with_backoff(
                    lambda _retry_step: (regions.count()),
                    description='AuthoritiesStatusPage._date_scroll_container: read for regions',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    region = regions.nth(index)
                    def _read_attempt_E020(_retry_step):
                        if not region.is_visible():
                            return ("continue", None)
                        if region.locator(row_selector).count() == 0:
                            return ("continue", None)
                    _read_signal_E020 = self.retry_with_backoff(_read_attempt_E020, description='AuthoritiesStatusPage._date_scroll_container: read for region', retry_on=(PlaywrightError,))
                    if _read_signal_E020 is not None:
                        if _read_signal_E020[0] == 'continue':
                            continue
                    return region
        return None

    def _wait_for_date_rows(self) -> bool:
        """True once the open date dropdown has painted a row."""
        self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame().wait_for_function(
                WAIT_FOR_DATE_ROWS_JS,
                timeout=self.timeout,
            )),
            description='AuthoritiesStatusPage._wait_for_date_rows: read for _wait_for_date_rows',
            retry_on=(PlaywrightError,),
        )
        return True

    def _visible_date_texts(self) -> list[str]:
        """Visible date-row labels, in paint order."""
        labels: list[str] = []
        date_like = re.compile(r"היום|\d{1,2}\D+\d{1,2}\D+\d{2,4}")
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            count = self.retry_with_backoff(
                lambda _retry_step: (min(rows.count(), 40)),
                description='AuthoritiesStatusPage._visible_date_texts: read for rows',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    text = None
                def _read_attempt_E023(_retry_step):
                    nonlocal text
                    if not row.is_visible():
                        return ("continue", None)
                    text = " ".join((row.inner_text(timeout=300) or "").split())
                _read_signal_E023 = self.retry_with_backoff(_read_attempt_E023, description='AuthoritiesStatusPage._visible_date_texts: read for row', retry_on=(PlaywrightError,))
                if _read_signal_E023 is not None:
                    if _read_signal_E023[0] == 'continue':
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
        return self.retry_with_backoff(
            lambda _retry_step: (" ".join((row.inner_text(timeout=500) or "").split())),
            description='AuthoritiesStatusPage._first_visible_date_text: read for row',
            retry_on=(PlaywrightError,),
        )

    def _scroll_date_list(self, delta: int = 480) -> bool:
        """Scroll the open date list. False when the last visible row stays put."""
        before = self._last_visible_date_text()
        container = self._date_scroll_container()
        moved = False
        if container is not None:
            bumped = self._bump_scroll_top(container, delta)
            moved = bool(bumped)
            box = self.retry_with_backoff(
                lambda _retry_step: (container.bounding_box()),
                description=f"AuthoritiesStatusPage._scroll_date_list: read for delta={redact_read_error(delta)}",
                retry_on=(PlaywrightError,),
            )
            if box is not None:
                self.page.mouse.move(
                    box["x"] + min(24, box["width"] / 2),
                    box["y"] + min(24, box["height"] / 2),
                )
                self.page.mouse.wheel(0, delta)
        row = self._visible_date_row() or container
        if row is not None and container is None:
            box = self.retry_with_backoff(
                lambda _retry_step: (row.bounding_box()),
                description=f"AuthoritiesStatusPage._scroll_date_list: read for delta={redact_read_error(delta)}",
                retry_on=(PlaywrightError,),
            )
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
                SCROLL_DATE_LIST_JS,
                arg=before,
                timeout=800,
            )
        except PlaywrightTimeoutError as timeout_error:
            # Optional UI: The date list does not change when scrolling reaches its end.
            # Re-read the list; the caller tries the opposite direction and fails if the date is missing.
            if self.page.is_closed():
                raise ReadError(
                    f"AuthoritiesStatusPage._scroll_date_list: page closed for delta={redact_read_error(delta)}"
                ) from timeout_error
            after = self._last_visible_date_text()
            if not after:
                raise ReadError(
                    f"AuthoritiesStatusPage._scroll_date_list: no visible dates after scrolling delta={redact_read_error(delta)}"
                ) from timeout_error
            return moved and after != before
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._scroll_date_list: read for delta={redact_read_error(delta)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return True

    def _bump_scroll_top(self, node: Locator, delta: int = 150) -> bool | None:
        """Move the scrollable node by ``delta``. None when no scroller was found."""
        try:
            return node.evaluate(
                BUMP_SCROLL_TOP_JS,
                delta,
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._bump_scroll_top: read for node={redact_read_error(node)}, delta={redact_read_error(delta)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def _visible_date_row(self) -> Locator | None:
        """Any visible date row, used to find the list when it has no scroll region."""
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            count = self.retry_with_backoff(
                lambda _retry_step: (min(rows.count(), 8)),
                description='AuthoritiesStatusPage._visible_date_row: read for rows',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (row.is_visible()), description='AuthoritiesStatusPage._visible_date_row: read for row', retry_on=(PlaywrightError,)):
                    return row
        return None

    def _raise_date_not_visible(self, control: Locator, value: str) -> None:
        """Fail with the rows on screen, same shape as the previous date error."""
        expanded = plain(control.get_attribute("aria-expanded") or "")
        if expanded != "true":
            control.click(force=True)
        labels: list[str] = []
        for frame in self.page.frames:
            nodes = frame.locator(
                "[role='radio'], [role='checkbox'], [class*='slicerText']"
            )
            try:
                count = min(nodes.count(), 8)
            except PlaywrightError:
                # Cleanup: Counts date rows only to describe an already determined missing-date failure.
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    labels.append(plain(node.inner_text(timeout=300))[:40])
                except PlaywrightError:
                    # Cleanup: Collects visible date labels only for the missing-date error message.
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
            if self.retry_with_backoff(lambda _retry_step: (field.count() > 0), description=f"AuthoritiesStatusPage._sandbox_input: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,)):
                return field.first, frame
            combo = self._sandbox_combo_for_placeholder(frame, placeholder)
            if combo is None:
                continue
            field = combo.locator("input").first
            if self.retry_with_backoff(lambda _retry_step: (field.count() > 0), description=f"AuthoritiesStatusPage._sandbox_input: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,)):
                return field, frame
        return None, None

    def _sandbox_combo_for_placeholder(self, frame: object, placeholder: str) -> Locator | None:
        """Sandbox combo for ``placeholder``, including after the prompt is cleared."""
        combos = frame.locator("div.ssCombo")
        count = self.retry_with_backoff(
            lambda _retry_step: (combos.count()),
            description=f"AuthoritiesStatusPage._sandbox_combo_for_placeholder: read for placeholder={redact_read_error(placeholder)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            combo = combos.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                tokens = None
            def _read_attempt_E036(_retry_step):
                nonlocal tokens
                prompt = ""
                field = combo.locator("input")
                if field.count() > 0:
                    prompt = plain(field.first.get_attribute("placeholder") or "")
                if prompt == placeholder:
                    return ("return", (combo))
                tokens = [
                    plain(text)
                    for text in combo.locator("li.Token").all_inner_texts()
                    if plain(text)
                ]
            _read_signal_E036 = self.retry_with_backoff(_read_attempt_E036, description=f"AuthoritiesStatusPage._sandbox_combo_for_placeholder: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,))
            if _read_signal_E036 is not None:
                return _read_signal_E036[1]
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
        count = self.retry_with_backoff(
            lambda _retry_step: (frame.evaluate(
                SANDBOX_OPTION_COUNT_JS,
                placeholder,
            )),
            description=f"AuthoritiesStatusPage._sandbox_option_count: read for placeholder={redact_read_error(placeholder)}",
            retry_on=(PlaywrightError,),
        )
        try:
            return int(count or 0)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._sandbox_option_count: read for placeholder={redact_read_error(placeholder)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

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
        if self.retry_with_backoff(lambda _retry_step: (host.count() == 0), description=f"AuthoritiesStatusPage._sandbox_arrow: read for field={redact_read_error(field)}", retry_on=(PlaywrightError,)):
            return None
        arrows = host.locator("span.arrow, span[title='Show all entries']")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(arrows.count(), 6)),
            description=f"AuthoritiesStatusPage._sandbox_arrow: read for field={redact_read_error(field)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            icon = arrows.nth(index)
            def _read_attempt_E041(_retry_step):
                label = plain(
                    (icon.get_attribute("title") or "")
                    + " "
                    + (icon.get_attribute("class") or "")
                ).casefold()
                if any(token in label for token in ("clear", "eraser", "נקה")):
                    return ("continue", None)
                return ("return", (icon))
            _read_signal_E041 = self.retry_with_backoff(_read_attempt_E041, description=f"AuthoritiesStatusPage._sandbox_arrow: read for field={redact_read_error(field)}", retry_on=(PlaywrightError,))
            if _read_signal_E041 is not None:
                if _read_signal_E041[0] == 'return':
                    return _read_signal_E041[1]
                elif _read_signal_E041[0] == 'continue':
                    continue
        return None

    def _sandbox_dropdown_visible(self, field: Locator) -> bool:
        """True when this Tokenize list is already showing rows."""
        rows = self._sandbox_dropdown_items(field)
        return self.retry_with_backoff(
            lambda _retry_step: (rows.count() > 0 and rows.first.is_visible()),
            description=f"AuthoritiesStatusPage._sandbox_dropdown_visible: read for field={redact_read_error(field)}",
            retry_on=(PlaywrightError,),
        )

    def _open_sandbox_dropdown(self, field: Locator, frame: object) -> None:
        """Open the Tokenize list from Show all entries, not the clear icon."""
        if self._sandbox_dropdown_visible(field):
            return
        arrow = self._sandbox_arrow(field)
        if arrow is not None:
            try:
                # Native click fills ul.Dropdown. A second click closes it.
                arrow.evaluate("el => el.click()")
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._open_sandbox_dropdown: read for field={redact_read_error(field)}, frame={redact_read_error(frame)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        else:
            field.click(force=True)
        try:
            self._sandbox_dropdown_items(field).first.wait_for(
                state="visible", timeout=min(self.timeout, 5000)
            )
        except PlaywrightTimeoutError as timeout_error:
            # Optional UI: After a date change the SmartFilter dropdown may render no rows.
            # Both callers verify the selected chip, retry the selection, and fail if it is missing.
            if self.page.is_closed():
                raise ReadError(
                    f"AuthoritiesStatusPage._open_sandbox_dropdown: page closed for field={redact_read_error(field)}"
                ) from timeout_error
            self._sandbox_dropdown_items(field).count()
        except PlaywrightError as read_error:
            raise ReadError(
                f"AuthoritiesStatusPage._open_sandbox_dropdown: read for field={redact_read_error(field)}, "
                f"frame={redact_read_error(frame)}: {type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error

    def _pick_sandbox_choice(self, field: Locator, value: str) -> bool:
        """Click the open sandbox row named ``value``. False when it is absent."""
        rows = self._sandbox_dropdown_items(field)
        count = self.retry_with_backoff(
            lambda _retry_step: (rows.count()),
            description=f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            row = rows.nth(index)
            data_value, text = self.retry_with_backoff(lambda _retry_step: ((plain(row.get_attribute("data-value") or "")), (plain(row.inner_text(timeout=1000)))), description=f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}", retry_on=(PlaywrightError,))
            if value not in {data_value, text} and value not in text:
                continue
            self.retry_with_backoff(
                lambda _retry_step: (row.scroll_into_view_if_needed(timeout=2000)),
                description=f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}",
                retry_on=(PlaywrightError,),
            )
            try:
                row.evaluate("el => el.click()")
                return True
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        named = rows.get_by_text(value, exact=True)
        try:
            if named.count() > 0:
                named.first.evaluate("el => el.click()")
                return True
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._pick_sandbox_choice: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _sandbox_pick_now(self, frame: object, placeholder: str, value: str) -> dict:
        """Open this Tokenize list and click ``value`` in the same turn.

        After a date change the hidden select is filled only briefly. Opening
        the list and clicking the row later misses that window.
        """
        try:
            result = frame.evaluate(
                SANDBOX_PICK_NOW_JS,
                {"placeholder": placeholder, "value": value},
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._sandbox_pick_now: read for placeholder={redact_read_error(placeholder)}, value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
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
            if self.retry_with_backoff(lambda _retry_step: (shell.count() > 0), description=f"AuthoritiesStatusPage._chips: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,)):
                raw = shell.inner_text(timeout=self.timeout) or ""
                chips: list[str] = []
                for line in raw.splitlines():
                    cleaned = (
                        plain(line)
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
            titles = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(
                    SANDBOX_SELECTED_TOKENS_JS,
                    placeholder,
                )),
                description=f"AuthoritiesStatusPage._sandbox_selected_tokens: read for placeholder={redact_read_error(placeholder)}",
                retry_on=(PlaywrightError,),
            )
            if isinstance(titles, list) and titles:
                return [plain(str(item)) for item in titles if plain(str(item))]
        return []

    def _tokens_near_label(self, role_name: str) -> list[str]:
        """Chip text in the token list closest to the filter label.

        A date chip and this filter can both be selected. The token that
        belongs to this label is the one beside the label, not the only
        selected token on the screen.
        """
        script = TOKENS_NEAR_LABEL_JS
        noise = {"clear", "נקה", "הסר", "מחק", "הסרה"}
        wanted = re.sub(r"\s+", " ", plain(role_name)).strip()

        def _keep(raw: object) -> list[str]:
            kept: list[str] = []
            for item in raw or []:
                text = re.sub(
                    r"\s+",
                    " ",
                    plain(item).replace("×", "").replace("✕", "").replace("✖", ""),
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
            payload = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script, role_name) or {}),
                description=f"AuthoritiesStatusPage._tokens_near_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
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
        script = SANDBOX_TOKENS_JS
        selector = (
            "ul[class*='TokensContainer'], [role='combobox'], "
            "[class*='slicer-restatement']"
        )
        sandbox_items: list[dict] = []
        other_items: list[dict] = []
        for frame in self.page.frames:
            payload = self.retry_with_backoff(
                lambda _retry_step: (frame.locator(selector).evaluate_all(script) or []),
                description=f"AuthoritiesStatusPage._sandbox_tokens: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            target = (
                sandbox_items
                if "sandbox" in (frame.url or "").lower()
                else other_items
            )
            if isinstance(payload, list):
                target.extend(item for item in payload if isinstance(item, dict))
        described = sandbox_items or other_items
        wanted = re.sub(r"\s+", " ", plain(role_name)).strip()

        def _field(item: dict, key: str) -> str:
            return re.sub(r"\s+", " ", plain(item.get(key) or "")).strip()

        def _accepted(raw_titles: object) -> list[str]:
            noise = {"clear", "נקה", "הסר", "מחק", "הסרה"}
            accepted: list[str] = []
            for raw in raw_titles or []:
                text = re.sub(
                    r"\s+",
                    " ",
                    plain(raw).replace("×", "").replace("✕", "").replace("✖", ""),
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

    def _section(self, label: str, *, exact: bool = False) -> Locator | None:
        """Smallest visual that holds this heading and its numbers or grid."""
        frame = self._report_frame()
        title = frame.get_by_role("document", name=label, exact=exact)
        if self.retry_with_backoff(lambda _retry_step: (title.count() == 0), description=f"AuthoritiesStatusPage._section: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
            return None
        node = title.first
        for _ in range(6):
            current = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._section: read for label={redact_read_error(label)}'), retry_page=self)
            if current is None:
                return node
            if self.retry_with_backoff(lambda _retry_step: (current.locator("svg[aria-label], [role='grid']").count() > 0), description=f"AuthoritiesStatusPage._section: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                return current
            node = current
        return node

    def _digit_text(self, svg: Locator) -> str:
        """Digit painted inside ``svg``. Empty when that text never appears."""
        digit = re.compile(r"\d")
        self.retry_with_backoff(
            lambda _retry_step: (expect(svg.first).to_be_visible(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}",
            retry_on=(PlaywrightError, AssertionError,),
        )
        label = self.retry_with_backoff(
            lambda _retry_step: (plain(svg.first.get_attribute("aria-label") or "")),
            description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}",
            retry_on=(PlaywrightError,),
        )
        numbers = re.findall(r"\d+", label)
        if numbers:
            return numbers[0]
        text = svg.first.locator("text, tspan").filter(has_text=digit)
        def _read_attempt_E066(_retry_step):
            expect(text.first).to_be_visible(timeout=self.timeout)
            expect(text.first).to_have_text(digit, timeout=self.timeout)
            return ("return", (plain(text.first.text_content(timeout=self.timeout) or "")))
        _read_signal_E066 = self.retry_with_backoff(_read_attempt_E066, description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}", retry_on=(PlaywrightError, AssertionError,))
        if _read_signal_E066 is not None:
            return _read_signal_E066[1]
        def _read_attempt_E067(_retry_step):
            expect(svg.first).to_have_text(digit, timeout=self.timeout)
            return ("return", (plain(svg.first.text_content(timeout=self.timeout) or "")))
        _read_signal_E067 = self.retry_with_backoff(_read_attempt_E067, description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}", retry_on=(PlaywrightError, AssertionError,))
        if _read_signal_E067 is not None:
            return _read_signal_E067[1]

    def _read_date(self) -> str:
        control = self._report_frame().get_by_role(
            "combobox", name="בחירת תאריך", exact=True
        )
        def _read_attempt_E068(_retry_step):
            if control.count() == 0:
                return ("return", (""))
            return ("return", (plain(control.first.inner_text(timeout=self.timeout))))
        _read_signal_E068 = self.retry_with_backoff(_read_attempt_E068, description='AuthoritiesStatusPage._read_date: read for control', retry_on=(PlaywrightError,))
        if _read_signal_E068 is not None:
            return _read_signal_E068[1]

    def _header_index(self, grid: Locator, name: str) -> int:
        headers = grid.get_by_role("columnheader")
        count = self.retry_with_backoff(
            lambda _retry_step: (headers.count()),
            description=f"AuthoritiesStatusPage._header_index: read for grid={redact_read_error(grid)}, name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            label = plain(
                self.retry_with_backoff(
                    lambda _retry_step, header=headers.nth(index): (
                        header.inner_text(timeout=500) or ""
                    ),
                    description=f"AuthoritiesStatusPage._header_index: read for grid={redact_read_error(grid)}, name={redact_read_error(name)}",
                    retry_on=(PlaywrightError,),
                )
            )
            if name in label:
                return index
        return -1

    def _page_nav_labels(self, title: str) -> list[str]:
        """Full title and trailing page name, each quote spelling once."""
        labels: list[str] = []
        seen: set[str] = set()
        for variant in quote_spellings(title):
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
        folded = " ".join(fold_quotes(actual).replace(".", " ").split())
        page_part = folded
        for prefix in ("ניווט בין עמודים", "Page navigation"):
            if prefix in folded:
                page_part = folded.split(prefix, 1)[-1].strip()
                break
        for label in labels:
            needle = " ".join(fold_quotes(label).split())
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
            if False:  # Keep callback assignments local to the enclosing function.
                count = None
                nodes = None
            def _read_attempt_E095(_retry_step):
                nonlocal count, nodes
                nodes = frame.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 80)
            self.retry_with_backoff(_read_attempt_E095, description=f"AuthoritiesStatusPage._click_page_nav: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,))
            for index in range(count):
                node = nodes.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    name = None
                def _read_attempt_E096(_retry_step):
                    nonlocal name
                    name = plain(node.get_attribute("aria-label") or "")
                    if not name:
                        try:
                            name = plain(node.inner_text(timeout=1000) or "")
                        except PlaywrightError as exc:
                            if "Node is not an HTMLElement" not in str(exc):
                                raise
                            # SVG controls do not support inner_text; read the same element's text.
                            text = node.text_content(timeout=1000)
                            if text is None:
                                raise ReadError(
                                    "AuthoritiesStatusPage._click_page_nav: navigation control text is missing"
                                ) from exc
                            name = plain(text)
                    if not name:
                        name = plain(node.get_attribute("title") or "")
                self.retry_with_backoff(_read_attempt_E096, description=f"AuthoritiesStatusPage._click_page_nav: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,))
                if not self._nav_name_matches(name, labels):
                    continue
                folded = " ".join(fold_quotes(name).replace(".", " ").split())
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
            except PlaywrightError:
                # Cleanup: Counts navigation controls only to build the missing-page error message.
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    name = plain(node.get_attribute("aria-label") or "")
                    if not name:
                        name = plain(node.inner_text(timeout=300) or "")
                    if not name:
                        name = plain(node.get_attribute("title") or "")
                except PlaywrightError:
                    # Cleanup: Reads navigation names only to include them in the missing-page error.
                    continue
                if name and name not in found:
                    found.append(name)
        return found[:40]

    def _locator_visible(self, locator: Locator) -> bool:
        count = self.retry_with_backoff(
            lambda _retry_step: (locator.count()),
            description=f"AuthoritiesStatusPage._locator_visible: read for locator={redact_read_error(locator)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 8)):
            if self.retry_with_backoff(lambda _retry_step: (locator.nth(index).is_visible()), description=f"AuthoritiesStatusPage._locator_visible: read for locator={redact_read_error(locator)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _first_visible_phrase(self, labels: Sequence[str]) -> Locator | None:
        """First visible heading, document, image, or text for these labels."""
        frame = self._report_frame()
        for label in labels:
            for variant in quote_spellings(label):
                candidates = (
                    frame.get_by_role("document", name=variant),
                    frame.get_by_role("heading", name=variant),
                    frame.get_by_role("img", name=variant),
                    frame.get_by_text(variant, exact=True),
                    frame.get_by_text(variant, exact=False),
                )
                for candidate in candidates:
                    if self.retry_with_backoff(lambda _retry_step: (candidate.count() > 0 and candidate.first.is_visible()), description=f"AuthoritiesStatusPage._first_visible_phrase: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,)):
                        return candidate.first
        return None

    def _selected_filter_label(self, slicer_id: str) -> str:
        """One selected label for a Screen 2 filter. Empty when nothing is chosen."""
        role_name = self._role_name(slicer_id)
        chips = self._chips(role_name)
        if chips:
            return chips[0]
        def _read_attempt_E106(_retry_step):
            control = self._slicer(slicer_id, role_name).control(slicer_id)
            if control.count() == 0:
                return ("return", (""))
            return ("return", (plain(control.first.inner_text(timeout=self.timeout))))
        _read_signal_E106 = self.retry_with_backoff(_read_attempt_E106, description=f"AuthoritiesStatusPage._selected_filter_label: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,))
        if _read_signal_E106 is not None:
            return _read_signal_E106[1]

    def _visual_for_phrase(self, labels: Sequence[str]) -> Locator | None:
        """Smallest visual container that holds this heading."""
        node = self._first_visible_phrase(labels)
        if node is None:
            for label in labels:
                section = self._section(label)
                if section is not None:
                    return section
            return None
        host = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._visual_for_phrase: read for labels={redact_read_error(labels)}'), retry_page=self)
        if host is not None:
            return host
        return node

    def _value_after_label(
        self, raw: str, labels: Sequence[str], kind: str
    ) -> str:
        """First number or percent after a card title in a text blob."""
        blob = fold_quotes(raw)
        for label in labels:
            pattern = re.sub(r"\s+", r"\\s+", re.escape(fold_quotes(label)))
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

    def _back_button_pattern(self) -> re.Pattern[str]:
        """Hebrew and English labels for leaving Show as a table."""
        return re.compile(r"חזרה\s*לדוח|Back to report")

    def _export_search_roots(self) -> list:
        """Report iframe, then every other frame, then the host page."""
        roots: list = []
        content = None
        content = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame()),
            description='AuthoritiesStatusPage._export_search_roots: read for _export_search_roots',
            retry_on=(PlaywrightError,),
        )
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
        text = plain(raw)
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
            count = self.retry_with_backoff(
                lambda _retry_step: (min(item.count(), 8)),
                description='AuthoritiesStatusPage._compact_back_box: read for item',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = item.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                def _read_attempt_E184(_retry_step):
                    nonlocal box
                    if not node.is_visible():
                        return ("continue", None)
                    text = self._back_label_text(node.inner_text(timeout=200) or "")
                    if len(text) > 32 or pattern.search(text) is None:
                        return ("continue", None)
                    box = node.bounding_box()
                _read_signal_E184 = self.retry_with_backoff(_read_attempt_E184, description='AuthoritiesStatusPage._compact_back_box: read for node', retry_on=(PlaywrightError,))
                if _read_signal_E184 is not None:
                    if _read_signal_E184[0] == 'continue':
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
        return BACK_CONTROL_SCRIPT_JS.replace("__AUTHORITIES_FOUND__", found).replace("__AUTHORITIES_MISSING__", missing)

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
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_via_pointer: cleanup for self.page.mouse')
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
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for item')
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
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for node')
                    continue
        script = self._back_control_script(present=True, point=True)
        for root in self._export_search_roots():
            try:
                point = root.evaluate(script)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for root')
                continue
            if not point:
                continue
            origin_x = 0.0
            origin_y = 0.0
            if root is not self.page:
                try:
                    origin = root.frame_element().bounding_box()
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for root.frame_element()')
                    origin = None
                if not origin:
                    continue
                origin_x = origin["x"]
                origin_y = origin["y"]
            try:
                self.page.mouse.click(origin_x + point["x"], origin_y + point["y"])
                self._back_button_gone(timeout_ms=2500)
                return True
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for self.page.mouse')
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
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._back_button_gone: cleanup for timeout_ms={redact_read_error(timeout_ms)}")
                    continue
            if holder is None:
                if self._compact_back_box() is None:
                    return
                break
            started = time.monotonic()
            try:
                holder.wait_for_function(gone, timeout=remaining)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._back_button_gone: cleanup for timeout_ms={redact_read_error(timeout_ms)}")
                break
            if self._compact_back_box() is None:
                return
            if time.monotonic() - started < 0.05:
                break
        if self._compact_back_box() is not None:
            raise AssertionError("compact Back to report control stayed visible")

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
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._menu_blocks_back: cleanup for menu')
                continue
        return False

    def _dismiss_context_menu(self) -> None:
        """Close a leftover Power BI context menu without treating it as table view."""
        self.dismiss_overlay(
            options=OverlayOptions(
                escape_count=2,
                escape_wait_ms=150,
                click_backdrop=False,
                cleanup_errors=True,
                diagnostic="AuthoritiesStatusPage._dismiss_context_menu: cleanup for _dismiss_context_menu",
            )
        )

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
        except (PlaywrightError, ReadError, LoadTimeoutError) as exc:
            # Cleanup: Already raises a chained, named assertion when returning from Show as a table fails.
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
        except PlaywrightTimeoutError as timeout_error:
            # Optional UI: This gesture may not open a menu in the report frame.
            # Search the other frames; callers try other gestures and fail if no table opens.
            if self.page.is_closed():
                raise ReadError(
                    "AuthoritiesStatusPage._click_show_table_in_any_frame: page closed while waiting for the table menu"
                ) from timeout_error
        except PlaywrightError as read_error:
            raise ReadError(
                "AuthoritiesStatusPage._click_show_table_in_any_frame: read for table menu: "
                f"{type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error
        roots = list(self.page.frames) + [self.page]
        for frame in roots:
            item = frame.get_by_text(pattern).filter(visible=True)
            try:
                if item.count() == 0:
                    continue
                item.first.click(timeout=2000)
                return True
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._click_show_table_in_any_frame: read for item: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _open_menu_text(self) -> list[str]:
        """Visible context-menu labels, for the error when Show as a table is missing."""
        frame = self._report_frame()
        nodes = frame.locator("[role='menu'] [role='menuitem'], [role='menuitem']")
        found: list[str] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 16)),
            description='AuthoritiesStatusPage._open_menu_text: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            _read_state_E200 = {}
            def _read_attempt_E200(_retry_step):
                nonlocal found
                if _read_state_E200:
                    if 'found' in _read_state_E200:
                        found = restore_read_state(_read_state_E200['found'])
                else:
                    _read_state_E200['__saved__'] = True
                    try:
                        _read_state_E200['found'] = save_read_state(found)
                    except NameError:
                        pass  # The variable is initialized by this read.
                if not nodes.nth(index).is_visible():
                    return ("continue", None)
                found.append(plain(nodes.nth(index).inner_text(timeout=300) or ""))
            _read_signal_E200 = self.retry_with_backoff(_read_attempt_E200, description='AuthoritiesStatusPage._open_menu_text: read for nodes.nth(index)', retry_on=(PlaywrightError,))
            if _read_signal_E200 is not None:
                if _read_signal_E200[0] == 'continue':
                    continue
        return found

    def _open_show_as_table(self, visual: Locator, name: str) -> None:
        """Right-click the visual, then choose Show as a table.

        The plot rectangle selects a point instead of opening a menu, so the
        header strip and the keyboard context menu are tried as well.
        """
        self.retry_with_backoff(
            lambda _retry_step: (visual.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        box = visual.bounding_box()
        if box is None:
            raise AssertionError(f"{name}: chart plot has no box to right-click")
        try:
            hit = visual.evaluate(
                OPEN_SHOW_AS_TABLE_JS
            )
        except PlaywrightError:
            # Cleanup: Captures the element under the chart only for the eventual menu-opening error message.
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
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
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
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        try:
            target = find_visual_container(None, anchor=visual, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='anchor'))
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
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        try:
            self.page.mouse.move(box["x"] + 24, box["y"] + 12)
            point = visual.evaluate(
                OPEN_SHOW_AS_TABLE_2_JS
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
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        raise AssertionError(
            f"{name}: 'הצג כטבלה' was not in the context menu "
            f"(items={self._open_menu_text()}, hit={hit})"
        )

    def _report_content_frame(self):
        """The Power BI document, so script waits can run inside the iframe."""
        iframe = self.page.locator("main iframe").or_(self.page.locator("iframe")).first
        try:
            handle = iframe.element_handle(timeout=self.timeout)
            frame = handle.content_frame() if handle is not None else None
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError("Screen 2 report frame is not available") from exc
        if frame is None:
            raise AssertionError("Screen 2 report frame is not available")
        return frame

    def _screen3_authority_grid(self) -> Locator | None:
        """Visible grid whose header identifies an authority row."""
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description='AuthoritiesStatusPage._screen3_authority_grid: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description='AuthoritiesStatusPage._screen3_authority_grid: read for grid', retry_on=(PlaywrightError,)):
                    continue
                if self._header_index(grid, "רשות") >= 0:
                    return grid
        return None

    def _cell_text(self, cell: Locator) -> str:
        """Cell value without the conditional-format control's accessible name."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (cell.inner_text(timeout=500) or ""),
            description=f"AuthoritiesStatusPage._cell_text: read for cell={redact_read_error(cell)}",
            retry_on=(PlaywrightError,),
        )
        return _join_cell(raw)

    def _read_screen3_visible(self, current: Locator, *, matrix: bool = False) -> list[dict]:
        """Header-keyed rows. Cell text keeps every visible line.

        ``matrix`` keeps a single row header beside the measure cells. The
        authority grid keeps the default zip, so Screen 3 ``table_data`` and
        Screen 2's first-line reader stay unchanged.
        """
        header_nodes = current.get_by_role("columnheader")
        headers: list[str] = []
        header_count = self.retry_with_backoff(
            lambda _retry_step: (header_nodes.count()),
            description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(header_count):
            raw = self.retry_with_backoff(
                lambda _retry_step: (header_nodes.nth(index).inner_text(timeout=500) or ""),
                description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
                retry_on=(PlaywrightError,),
            )
            first = raw.splitlines()[0] if raw.splitlines() else raw
            label = _fold_header(first)
            if label:
                headers.append(label)
        rows = current.get_by_role("row")
        found: list[dict] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (rows.count()),
            description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            row = rows.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                bucket = None
                item = None
            _read_state_E245 = {}
            def _read_attempt_E245(_retry_step):
                nonlocal bucket, found, item
                if _read_state_E245:
                    if 'bucket' in _read_state_E245:
                        bucket = restore_read_state(_read_state_E245['bucket'])
                    if 'found' in _read_state_E245:
                        found = restore_read_state(_read_state_E245['found'])
                    if 'item' in _read_state_E245:
                        item = restore_read_state(_read_state_E245['item'])
                else:
                    _read_state_E245['__saved__'] = True
                    try:
                        _read_state_E245['bucket'] = save_read_state(bucket)
                    except NameError:
                        pass  # The variable is initialized by this read.
                    try:
                        _read_state_E245['found'] = save_read_state(found)
                    except NameError:
                        pass  # The variable is initialized by this read.
                    try:
                        _read_state_E245['item'] = save_read_state(item)
                    except NameError:
                        pass  # The variable is initialized by this read.
                if not row.is_visible():
                    return ("continue", None)
                labels: list[str] = []
                cells: list[str] = []
                for role in ("rowheader", "gridcell", "cell"):
                    nodes = row.get_by_role(role)
                    cell_count = self.retry_with_backoff(
                        lambda _retry_step: (nodes.count()),
                        description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
                        retry_on=(PlaywrightError,),
                    )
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
                    return ("continue", None)
                texts = labels + cells
                if not texts or (headers and texts == headers):
                    return ("continue", None)
                item = {}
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
            _read_signal_E245 = self.retry_with_backoff(_read_attempt_E245, description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}", retry_on=(PlaywrightError,))
            if _read_signal_E245 is not None:
                if _read_signal_E245[0] == 'continue':
                    continue
        return found

    def _screen3_map_plot(self) -> Locator | None:
        """Largest visible plot that is not the authority table."""
        frame = self._report_frame()
        best: Locator | None = None
        best_area = 0.0
        nodes = frame.locator("svg, canvas")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 12)),
            description='AuthoritiesStatusPage._screen3_map_plot: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E248(_retry_step):
                nonlocal box
                if not node.is_visible():
                    return ("continue", None)
                box = node.bounding_box()
            _read_signal_E248 = self.retry_with_backoff(_read_attempt_E248, description='AuthoritiesStatusPage._screen3_map_plot: read for node', retry_on=(PlaywrightError,))
            if _read_signal_E248 is not None:
                if _read_signal_E248[0] == 'continue':
                    continue
            if box is None or box["width"] < 140 or box["height"] < 140:
                continue
            area = box["width"] * box["height"]
            if area <= best_area:
                continue
            best_area = area
            best = node
        return best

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
        content = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame()),
            description='AuthoritiesStatusPage._report_export_roots: read for _report_export_roots',
            retry_on=(PlaywrightError,),
        )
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
            authority_box = self.retry_with_backoff(
                lambda _retry_step: (authority.bounding_box()),
                description='AuthoritiesStatusPage._non_authority_export_grid: read for authority',
                retry_on=(PlaywrightError,),
            )
        for root in self._report_export_roots():
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(nodes.count(), 8)),
                    description='AuthoritiesStatusPage._non_authority_export_grid: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    if False:  # Keep callback assignments local to the enclosing function.
                        box = None
                    def _read_attempt_E256(_retry_step):
                        nonlocal box
                        if not candidate.is_visible():
                            return ("continue", None)
                        if self._header_index(candidate, "רשות") >= 0:
                            return ("continue", None)
                        cells = candidate.locator(
                            "[role='gridcell'], [role='cell'], td"
                        ).filter(visible=True)
                        if cells.count() < 2:
                            return ("continue", None)
                        box = candidate.bounding_box()
                    _read_signal_E256 = self.retry_with_backoff(_read_attempt_E256, description='AuthoritiesStatusPage._non_authority_export_grid: read for candidate', retry_on=(PlaywrightError,))
                    if _read_signal_E256 is not None:
                        if _read_signal_E256[0] == 'continue':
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
            self.retry_with_backoff(
                lambda _retry_step: (root.wait_for_function(script, timeout=min(200, remaining))),
                description=f"AuthoritiesStatusPage._compact_back_visible: read for timeout_ms={redact_read_error(timeout_ms)}",
                retry_on=(PlaywrightError,),
            )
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
                count = self.retry_with_backoff(
                    lambda _retry_step: (nodes.count()),
                    description='AuthoritiesStatusPage._read_open_export_rows: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    if self.retry_with_backoff(lambda _retry_step: (not candidate.is_visible()), description='AuthoritiesStatusPage._read_open_export_rows: read for candidate', retry_on=(PlaywrightError,)):
                        continue
                    found.extend(self._read_screen3_visible(candidate, matrix=True))
        return found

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
        title = fold_quotes(self._block_title or "")
        if not title:
            return ""
        found = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame().evaluate(_ACTIVE_PAGE_CAPTION_JS, title)),
            description='AuthoritiesStatusPage._active_page_caption: read for self._report_content_frame()',
            retry_on=(PlaywrightError,),
        )
        return plain(found or "")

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
        climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._task_slicer_host: read for role_name={redact_read_error(role_name)}'), retry_page=self)
        if climbed is not None:
            return climbed
        return node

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
            for name in quote_spellings(raw):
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
        # Optional UI: Block spinner may be absent; only absence is tolerable, while a stuck spinner must fail.
        # The report may finish loading before this check; a zero count confirms absence.
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage.wait_for_block_idle: read for spinner: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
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

    def _filter_role_name(self, key: str) -> str:
        """Accessible slicer name: the YAML key with underscores as spaces."""
        return str(key).replace("_", " ")

    def _select_block_label(self, key: str, value: str) -> str:
        """Select one label. A later call does not clear labels already chosen."""
        role_name = self._filter_role_name(key)
        slicer = self._slicer(key, role_name, settle=self._block_settle)
        control = slicer.control(key)
        has_combo = self.retry_with_backoff(
            lambda _retry_step: (control.count() > 0),
            description=f"AuthoritiesStatusPage._select_block_label: read for key={redact_read_error(key)}, value={redact_read_error(value)}",
            retry_on=(PlaywrightError,),
        )
        if has_combo:
            try:
                slicer.select(key, value)
                self.wait_for_block_idle()
                return "combo"
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._select_block_label: read for key={redact_read_error(key)}, value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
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
        climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._filter_host: read for role_name={redact_read_error(role_name)}'), retry_page=self)
        if climbed is not None:
            return climbed
        return node

    def _checkbox_score(self, wanted: str, shown: str) -> int:
        """Higher when ``shown`` is the same filter option as ``wanted``."""
        text = (
            fold_quotes(shown)
            .replace("…", "")
            .replace("...", "")
            .strip()
        )
        target = fold_quotes(wanted)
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
            if self.retry_with_backoff(lambda _retry_step: (field.count() > 0 and field.first.is_visible()), description=f"AuthoritiesStatusPage._select_titled_checkbox: read for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}", retry_on=(PlaywrightError,)):
                search = field.first
                break
        if search is not None:
            try:
                fill_input(self.page, search, value, options=InputOptions(click="force"))
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._select_titled_checkbox: read for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        best_root = None
        best_index = -1
        best_score = -1
        for root in roots:
            rows = root.locator("[class*='slicerItem'], [role='checkbox']")
            info = self.retry_with_backoff(
                lambda _retry_step: (rows.evaluate_all(
                    SELECT_TITLED_CHECKBOX_JS
                )),
                description=f"AuthoritiesStatusPage._select_titled_checkbox: read for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}",
                retry_on=(PlaywrightError,),
            )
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
                fill_input(self.page, search, "")
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._select_titled_checkbox: cleanup for role_name={redact_read_error(role_name)}, value={redact_read_error(value)}")
        return True

    def _click_filter_button(self, key: str) -> None:
        """Click a button inside the filter visual, such as a view action."""
        host = self._filter_host(self._filter_role_name(key))
        if host is None:
            return
        buttons = host.get_by_role("button")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(buttons.count(), 6)),
            description=f"AuthoritiesStatusPage._click_filter_button: read for key={redact_read_error(key)}",
            retry_on=(PlaywrightError,),
        )
        role_name = fold_quotes(self._filter_role_name(key))
        for index in range(count):
            button = buttons.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                name = None
            def _read_attempt_E281(_retry_step):
                nonlocal name
                if not button.is_visible():
                    return ("continue", None)
                name = fold_quotes(
                    button.get_attribute("aria-label")
                    or button.inner_text(timeout=500)
                    or ""
                )
            _read_signal_E281 = self.retry_with_backoff(_read_attempt_E281, description=f"AuthoritiesStatusPage._click_filter_button: read for key={redact_read_error(key)}", retry_on=(PlaywrightError,))
            if _read_signal_E281 is not None:
                if _read_signal_E281[0] == 'continue':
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
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(
                    HEADER_DATES_JS
                )),
                description='AuthoritiesStatusPage._header_dates: read for frame',
                retry_on=(PlaywrightError,),
            )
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
        fill_input(
            self.page,
            (origin["x"] + float(point["x"]), origin["y"] + float(point["y"])),
            value,
            options=InputOptions(
                entry="keyboard",
                commit=("Enter", "Tab"),
                after=lambda: self._block_settle("after_select"),
            ),
        )

    def _select_date_range(self, start: str, end: str) -> None:
        """Set the from-date and the to-date. The earlier field is the start."""
        wanted = (canon_date(start), canon_date(end))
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
                        CLEAR_BLOCK_FILTER_JS,
                        role_name,
                    )
                )
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._clear_block_filter: read for key={redact_read_error(key)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            if cleared:
                break
        if cleared:
            self.wait_for_block_idle()

    def _checked_slicer_labels(self, role_name: str) -> list[str]:
        """Full titles of checked rows in a checkbox slicer."""
        host = self._filter_host(role_name)
        root = host if host is not None else self._report_frame()
        labels = self.retry_with_backoff(
            lambda _retry_step: (root.locator("[class*='slicerItem'], [role='option']").evaluate_all(
                CHECKED_SLICER_LABELS_JS
            )),
            description=f"AuthoritiesStatusPage._checked_slicer_labels: read for role_name={redact_read_error(role_name)}",
            retry_on=(PlaywrightError,),
        )
        cleaned: list[str] = []
        for label in labels or []:
            text = plain(label)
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
        script = SANDBOX_CHIP_JS
        frames = sorted(
            self.page.frames,
            key=lambda frame: "sandbox" not in (frame.url or "").lower(),
        )
        for frame in frames:
            picked = self.retry_with_backoff(
                lambda _retry_step: (plain(frame.evaluate(script, role_name) or "")),
                description=f"AuthoritiesStatusPage._sandbox_chip: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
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
        token_script = VALUE_FOR_FILTER_LABEL_JS
        climb_script = VALUE_FOR_FILTER_LABEL_2_JS
        shadow_script = VALUE_FOR_FILTER_LABEL_3_JS
        for frame in self.page.frames:
            for exact in (True, False):
                fields = frame.get_by_placeholder(role_name, exact=exact)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(fields.count(), 4)),
                    description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                    retry_on=(PlaywrightError,),
                )
                ordered = []
                for index in range(count):
                    node = fields.nth(index)
                    visible = self.retry_with_backoff(
                        lambda _retry_step: (node.is_visible()),
                        description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                        retry_on=(PlaywrightError,),
                    )
                    ordered.append((0 if visible else 1, node))
                for _rank, node in sorted(ordered, key=lambda item: item[0]):
                    picked = self.retry_with_backoff(
                        lambda _retry_step: (plain(node.evaluate(token_script) or "")),
                        description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                        retry_on=(PlaywrightError,),
                    )
                    if picked and picked != role_name and not _filter_chrome(picked):
                        return picked
            controls = frame.get_by_role("combobox", name=role_name, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(controls.count(), 4)),
                description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = controls.nth(index)
                def _read_attempt_E290(_retry_step):
                    nonlocal picked
                    if not node.is_visible():
                        return ("continue", None)
                    picked = plain(node.evaluate(climb_script, role_name) or "")
                _read_signal_E290 = self.retry_with_backoff(_read_attempt_E290, description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}", retry_on=(PlaywrightError,))
                if _read_signal_E290 is not None:
                    if _read_signal_E290[0] == 'continue':
                        continue
                if picked and picked != role_name and not _filter_chrome(picked):
                    return picked
            labels = frame.get_by_text(role_name, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(labels.count(), 8)),
                description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
            best = None
            best_area = None
            for index in range(count):
                node = labels.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                def _read_attempt_E292(_retry_step):
                    nonlocal box
                    if not node.is_visible():
                        return ("continue", None)
                    box = node.bounding_box()
                _read_signal_E292 = self.retry_with_backoff(_read_attempt_E292, description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}", retry_on=(PlaywrightError,))
                if _read_signal_E292 is not None:
                    if _read_signal_E292[0] == 'continue':
                        continue
                if not box:
                    continue
                area = float(box["width"]) * float(box["height"])
                if best_area is None or area < best_area:
                    best = node
                    best_area = area
            if best is not None:
                picked = self.retry_with_backoff(
                    lambda _retry_step: (plain(best.evaluate(climb_script, role_name) or "")),
                    description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                    retry_on=(PlaywrightError,),
                )
                if picked and picked != role_name and not _filter_chrome(picked):
                    return picked
            picked = self.retry_with_backoff(
                lambda _retry_step: (plain(frame.evaluate(shadow_script, role_name) or "")),
                description=f"AuthoritiesStatusPage._value_for_filter_label: read for role_name={redact_read_error(role_name)}",
                retry_on=(PlaywrightError,),
            )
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
        def _read_attempt_E295(_retry_step):
            control = self._report_frame().get_by_role(
                "combobox", name=role_name, exact=True
            )
            if control.count() > 0:
                text = plain(control.first.inner_text(timeout=self.timeout))
                if many:
                    parts = [
                        plain(part)
                        for part in re.split(r"[\n,]", text)
                        if plain(part)
                        and plain(part) != role_name
                        and not _filter_chrome(plain(part))
                    ]
                    if parts:
                        return ("return", (parts))
                if text and not _filter_chrome(text):
                    return ("return", (text))
        _read_signal_E295 = self.retry_with_backoff(_read_attempt_E295, description=f"AuthoritiesStatusPage._read_block_filter: read for key={redact_read_error(key)}", retry_on=(PlaywrightError,))
        if _read_signal_E295 is not None:
            return _read_signal_E295[1]
        host = self._filter_host(role_name)
        if host is not None:
            raw = self.retry_with_backoff(
                lambda _retry_step: (host.inner_text(timeout=3000) or ""),
                description=f"AuthoritiesStatusPage._read_block_filter: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            if "בחירת שורה" in raw or "בחר שורה" in raw:
                raw = ""
            lines = []
            for line in raw.splitlines():
                cleaned = (
                    plain(line).replace("×", "").replace("✕", "").replace("✖", "").strip()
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

    def _visible_text(self, label: str) -> Locator | None:
        """First visible node whose text contains ``label``, across report frames.

        Words may be split by a newline inside one Power BI title. Hidden
        copies of the same string are skipped.
        """
        roots = list(self.page.frames)
        report = self._report_frame()
        for variant in quote_spellings(label) or (label,):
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
                nodes = self.retry_with_backoff(
                    lambda _retry_step: (root.get_by_text(pattern)),
                    description=f"AuthoritiesStatusPage._visible_text: read for label={redact_read_error(label)}",
                    retry_on=(PlaywrightError,),
                )
                found = self._first_visible_node(nodes)
                if found is not None:
                    return found
        return None

    def _first_visible_node(self, nodes: Locator) -> Locator | None:
        """First visible match, not the hidden duplicate Playwright returns first."""
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 16)),
            description=f"AuthoritiesStatusPage._first_visible_node: read for nodes={redact_read_error(nodes)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"AuthoritiesStatusPage._first_visible_node: read for nodes={redact_read_error(nodes)}", retry_on=(PlaywrightError,)):
                return node
        return None

    def _visual_blob(self, title: str) -> str:
        """Visible text of the visual titled ``title``."""
        node = self._visible_text(title)
        host = None
        if node is not None:
            climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._visual_blob: read for title={redact_read_error(title)}'), retry_page=self)
            if climbed is not None:
                host = climbed
            if host is None:
                host = node
        if host is None:
            host = self._visual_for_phrase(quote_spellings(title) or (title,))
        if host is None:
            snippet = ""
            try:
                blob = self._report_frame().locator("body").inner_text(timeout=3000) or ""
            except PlaywrightError:
                # Cleanup: Reads report text only to add a nearby snippet to a missing-visual error.
                blob = ""
            folded = fold_quotes(blob)
            anchor = title.split()[0] if title.split() else title
            at = folded.find(anchor)
            if at >= 0:
                snippet = folded[at : at + 90]
            raise VisualNotFoundError(f"{title!r} was not visible (near={snippet!r})")
        self.retry_with_backoff(
            lambda _retry_step: (host.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._visual_blob: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        try:
            return host.inner_text(timeout=self.timeout) or ""
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"{title!r} was not visible") from exc

    def _metric_near(self, blob: str, label: str, kind: str) -> str:
        """Number or text nearest ``label``, before it or after it."""
        if kind == "text":
            return self._text_after(blob, label)
        wanted = fold_quotes(label)
        paired = self._zipped_metrics(blob).get(wanted, "")
        if paired:
            return paired
        adjacent = self._adjacent_number(blob, wanted)
        if adjacent and kind != "percent":
            return adjacent
        found = self._value_after_label(blob, (label,), kind)
        if found and plain(found)[:1].isdigit():
            window = fold_quotes(blob)
            at = window.find(wanted)
            if at >= 0 and window.find(fold_quotes(found.strip()), at, at + len(wanted) + 24) >= 0:
                return found
        return ""

    def _adjacent_number(self, blob: str, wanted: str) -> str:
        """Pure number on the line before a caption, or on the line after it."""
        lines = [plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        for index, line in enumerate(lines):
            folded = fold_quotes(line)
            if folded != wanted and wanted not in folded:
                continue
            if index > 0 and measure_text(lines[index - 1]):
                return lines[index - 1]
            if index + 1 < len(lines) and measure_text(lines[index + 1]):
                return lines[index + 1]
        return ""

    def _zipped_metrics(self, blob: str) -> dict[str, str]:
        """Pair caption lines with the number run sitting directly above them.

        Only as many captions as there are numbers are taken, so the next
        visual's title is left for its own run. A later copy does not replace
        the first pairing.
        """
        lines = [plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        pairs: dict[str, str] = {}
        index = 0
        while index < len(lines):
            if measure_text(lines[index]) or len(lines[index]) > 48:
                index += 1
                continue
            start = index
            begin = start
            while begin > 0 and measure_text(lines[begin - 1]):
                begin -= 1
            numbers = lines[begin:start]
            if not numbers:
                while (
                    index < len(lines)
                    and not measure_text(lines[index])
                    and len(lines[index]) <= 48
                ):
                    index += 1
                continue
            labels: list[str] = []
            while (
                index < len(lines)
                and len(labels) < len(numbers)
                and not measure_text(lines[index])
                and len(lines[index]) <= 48
            ):
                labels.append(lines[index])
                index += 1
            if len(labels) != len(numbers):
                continue
            for number, caption in zip(numbers, labels):
                key = fold_quotes(caption)
                if key not in pairs:
                    pairs[key] = number
        return pairs

    def _kpi(self) -> KPI:
        """Layer 2 card reader. Titles are supplied by the caller."""
        return KPI(self.page, self._report_frame(), timeout_ms=self.timeout)

    def _hebrew_label(self, key: str) -> str | None:
        """Spaced key when it contains Hebrew. English container names are not titles."""
        label = self._filter_role_name(key)
        if HEBREW.search(label):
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
        script = DONUT_MEASURE_BLOB_JS
        host = None
        host_frame = None
        for frame in self.page.frames:
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script, {"labels": labels, "attr": attr})),
                description=f"AuthoritiesStatusPage._donut_measure_blob: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            if not found:
                continue
            host = frame.locator(f"[{attr}='active']").first
            host_frame = frame
            break
        if host is None or host_frame is None:
            raise AssertionError(f"{key} was not visible")
        self.retry_with_backoff(
            lambda _retry_step: (host.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._donut_measure_blob: read for key={redact_read_error(key)}",
            retry_on=(PlaywrightError,),
        )
        try:
            return host.inner_text(timeout=self.timeout) or ""
        finally:
            try:
                host_frame.evaluate(
                    DONUT_MEASURE_BLOB_2_JS,
                    attr,
                )
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._donut_measure_blob: cleanup for key={redact_read_error(key)}")

    def _donut_callout_number(self, blob: str, labels: Sequence[str]) -> str:
        """Number beside a short totals token that is not itself a measure caption.

        A percent is not a count. The integer prefix of ``100.0%``, ``75.5%``,
        ``0%``, or ``0.0%`` does not match.
        """
        known = [
            fold_quotes(label).replace(" ", "").replace('"', "").replace("'", "")
            for label in labels
        ]
        folded = fold_quotes(blob)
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
        wanted = fold_quotes(label)
        window = fold_quotes(blob)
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
        wanted = fold_quotes(caption)
        if wanted not in fold_quotes(blob):
            return ""
        script = CAPTION_COLUMN_MEASURE_JS
        payload = {
            "caption": wanted,
            "neighbors": [str(label) for label in neighbors],
        }
        for frame in self.page.frames:
            found = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(script, payload)),
                description=f"AuthoritiesStatusPage._caption_column_measure: read for blob={redact_read_error(blob)}, caption={redact_read_error(caption)}",
                retry_on=(PlaywrightError,),
            )
            if isinstance(found, dict) and found.get("ok"):
                text = found.get("text")
                return "" if text is None else str(text)
        return ""

    def _truncated_caption_measure(self, blob: str, label: str) -> str:
        """Measure above a caption the visual shortened with an ellipsis.

        ``נפתחו פיזית באופן מלא`` is painted as ``נפתחו מלא …``. The number
        on the line above that shortening is the column. ``0`` stays ``0``.
        """
        wanted = [word for word in fold_quotes(label).split() if word]
        if len(wanted) < 2:
            return ""
        lines = [plain(line) for line in str(blob).splitlines()]
        lines = [line for line in lines if line]
        for index, line in enumerate(lines):
            folded = fold_quotes(line).replace("…", " ").replace("...", " ")
            words = [word for word in folded.split() if word]
            if len(words) < 2 or words[0] != wanted[0]:
                continue
            if any(word not in wanted for word in words):
                continue
            if index > 0 and measure_text(lines[index - 1]):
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
                fold_quotes(blob),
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
            if "אחוז" in fold_quotes(label):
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
                scale = self.retry_with_backoff(
                    lambda _retry_step: (self._kpi().scale(title)),
                    description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}",
                    retry_on=(PlaywrightError,),
                )
            blob = ""
            blob = self.retry_with_backoff(
                lambda _retry_step: (self._blob_for_schema(key, expected)),
                description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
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
                    _read_state_E312 = {}
                    def _read_attempt_E312(_retry_step):
                        nonlocal found
                        if _read_state_E312:
                            if 'found' in _read_state_E312:
                                found = restore_read_state(_read_state_E312['found'])
                        else:
                            _read_state_E312['__saved__'] = True
                            try:
                                _read_state_E312['found'] = save_read_state(found)
                            except NameError:
                                pass  # The variable is initialized by this read.
                        found["value"] = self._kpi().number(title)
                        return ("return", (found))
                    _read_signal_E312 = self.retry_with_backoff(_read_attempt_E312, description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}", retry_on=(PlaywrightError,))
                    if _read_signal_E312 is not None:
                        return _read_signal_E312[1]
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
            body = self.retry_with_backoff(
                lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""),
                description=f"AuthoritiesStatusPage._read_typed_visual: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            window = self._slice_after_title(body, title)
        found = {}
        if "status" in expected:
            status = ""
            for token in re.findall(
                r"[\u0590-\u05FF][\u0590-\u05FF\"'״׳]{0,16}",
                fold_quotes(window),
            ):
                if title and token in fold_quotes(title):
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
        return [line for line in (plain(item) for item in str(blob).splitlines()) if line]

    def _title_span(self, lines: list[str], index: int, title: str) -> int:
        """1 or 2 when ``title`` starts at ``index``. Wrapped titles use two lines."""
        wanted = fold_quotes(title)
        if fold_quotes(lines[index]) == wanted:
            return 1
        if index + 1 < len(lines):
            joined = fold_quotes(f"{lines[index]} {lines[index + 1]}")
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
        blob = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=self.timeout) or ""),
            description=f"AuthoritiesStatusPage._numbers_after_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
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
            host = self.retry_with_backoff(
                lambda _retry_step: (find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='anchor'))),
                description=f"AuthoritiesStatusPage._read_name_list: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
        if host is None:
            raise AssertionError(f"{key}: list was not visible")
        names: list[str] = []
        grid = host.get_by_role("grid")
        has_grid = self.retry_with_backoff(
            lambda _retry_step: (grid.count() > 0),
            description=f"AuthoritiesStatusPage._read_name_list: read for key={redact_read_error(key)}",
            retry_on=(PlaywrightError,),
        )
        if has_grid:
            rows = collect_virtualized_rows(
                grid.first,
                self._read_screen3_visible,
                lambda row: "\x1f".join(str(value) for value in row.values()),
                timeout_ms=self.timeout,
            )
            for row in rows:
                for value in row.values():
                    text = plain(value)
                    if self._is_list_chrome(text):
                        continue
                    names.append(text)
            if names:
                return names
        try:
            blob = host.inner_text(timeout=self.timeout) or ""
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"{key}: list was not visible") from exc
        folded_title = fold_quotes(title)
        for line in blob.splitlines():
            text = plain(line)
            if (
                not text
                or fold_quotes(text) == folded_title
                or self._is_list_chrome(text)
            ):
                continue
            names.append(text)
        return names

    def _is_list_chrome(self, text: str) -> bool:
        """Row-select and scroll labels are not authority names."""
        folded = fold_quotes(text).casefold()
        if not folded or measure_text(text):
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
            except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
                if isinstance(exc, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"{key} was not visible") from exc
        if not plain(blob):
            raise AssertionError(f"{key} was not visible")
        return self._fill_summary(expected, blob)

    def _summary_scope(self, key: str, fallback: str) -> str:
        """Text of the visual named by a Hebrew key, else the parent blob."""
        if not self._hebrew_label(key):
            return fallback
        label = self._filter_role_name(key)
        try:
            local = self.retry_with_backoff(
                lambda _retry_step: (self._visual_blob(label)),
                description=f"AuthoritiesStatusPage._summary_scope: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
        except VisualNotFoundError:
            # A summary field can share its parent's visual, or differ only in quote marks
            # (for example פקער and פקע"ר). Use the already-read parent only if it contains the label.
            def normalized(text: str) -> str:
                return " ".join(fold_quotes(text).replace('"', "").replace("'", "").split())

            if self.page.is_closed() or not normalized(label) or normalized(label) not in normalized(fallback):
                raise
            return fallback
        if not re.search(r"\d", local):
            return fallback
        return local

    def _fill_summary(self, expected: dict, blob: str) -> dict:
        """Walk a summary mapping. ``type`` and locator keys are omitted."""
        found: dict = {}
        slash = re.search(r"(\d+)\s*/\s*(\d+)", str(blob))
        if slash and "ערך" in expected:
            found["ערך"] = slash.group(1)
            for child in expected:
                plain_key = plain(str(child))
                if plain_key.startswith("מתוך") and not plain_key.startswith("מתוכן"):
                    found[child] = slash.group(2)
            holiday_count = self._holiday_authority_count(blob)
            if holiday_count:
                for child in expected:
                    if plain(str(child)).startswith("מתוכן"):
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

    def _text_after(self, blob: str, label: str) -> str:
        """Short text token that follows ``label`` and is not only a number."""
        folded = fold_quotes(blob).replace('"', "").replace("'", "")
        label_folded = fold_quotes(label).replace('"', "").replace("'", "")
        first_after = ""
        first_start = -1
        for match in re.finditer(re.escape(label_folded), folded):
            after = folded[match.end() : match.end() + 120]
            if not first_after:
                first_after = after
                first_start = match.start()
            bracket = re.search(r"\[[^\]]+\]", after)
            if bracket:
                return plain(bracket.group(0))
        if not first_after:
            return ""
        token = re.search(r"[\u0590-\u05FF]{2,12}", first_after)
        if token and len(token.group(0)) <= 6:
            return plain(token.group(0))
        if first_start > 0:
            before = folded[max(0, first_start - 40) : first_start]
            prior = re.findall(r"[\u0590-\u05FF]{2,6}", before)
            if prior:
                return prior[-1]
        return plain(token.group(0)) if token else ""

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
        count = self.retry_with_backoff(
            lambda _retry_step: (nodes.count()),
            description=f"AuthoritiesStatusPage._grid_containing_header: read for header={redact_read_error(header)}, root={redact_read_error(root)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 80)):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                raw = None
            def _read_attempt_E350(_retry_step):
                nonlocal raw
                if not node.is_visible():
                    return ("continue", None)
                raw = node.inner_text(timeout=500) or ""
            _read_signal_E350 = self.retry_with_backoff(_read_attempt_E350, description=f"AuthoritiesStatusPage._grid_containing_header: read for header={redact_read_error(header)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,))
            if _read_signal_E350 is not None:
                if _read_signal_E350[0] == 'continue':
                    continue
            if not (wanted & self._header_folds(raw)):
                continue
            grid = node.locator(
                "xpath=ancestor::*[@role='grid' or @role='table' or @role='treegrid'][1]"
            )
            if self.retry_with_backoff(lambda _retry_step: (grid.count() > 0 and grid.first.is_visible()), description=f"AuthoritiesStatusPage._grid_containing_header: read for header={redact_read_error(header)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,)):
                return grid.first
        return None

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
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(min(count, 40)):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,)):
                    continue
                header_nodes = grid.get_by_role("columnheader")
                header_count = self.retry_with_backoff(
                    lambda _retry_step: (header_nodes.count()),
                    description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}",
                    retry_on=(PlaywrightError,),
                )
                found = set()
                for header_index in range(header_count):
                    raw = self.retry_with_backoff(
                        lambda _retry_step: (header_nodes.nth(header_index).inner_text(timeout=500) or ""),
                        description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}",
                        retry_on=(PlaywrightError,),
                    )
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
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description='AuthoritiesStatusPage._menu_host: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(min(count, 8)):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (grid.is_visible()), description='AuthoritiesStatusPage._menu_host: read for grid', retry_on=(PlaywrightError,)):
                    return grid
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
        return any(plain(aligned.get(key, "")) for key in self._identity_keys(schema))

    def _read_pivot_rows(self, schema: dict) -> list[dict]:
        """Rows of a Power BI table whose cells are not ``columnheader`` roles.

        The first painted row that shares a golden header is the header row.
        Later rows zip onto those headers. The virtual grid scroller walks the
        rest of the table.
        """
        frame = self._report_frame()
        host = None
        cell = frame.locator("[class*='pivotTableCell']")
        if self.retry_with_backoff(lambda _retry_step: (cell.count() > 0), description=f"AuthoritiesStatusPage._read_pivot_rows: read for schema={redact_read_error(schema)}", retry_on=(PlaywrightError,)):
            climbed = find_visual_container(None, anchor=cell.first, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none'))
            if climbed is not None:
                host = climbed
        if host is None:
            return []

        def read_visible(grid: Locator) -> list[dict]:
            matrix = self.retry_with_backoff(
                lambda _retry_step: (grid.evaluate(
                    READ_PIVOT_ROWS_JS
                )),
                description=f"AuthoritiesStatusPage.read_visible: read for grid={redact_read_error(grid)}",
                retry_on=(PlaywrightError,),
            )
            if not isinstance(matrix, list) or not matrix:
                return []
            header_index = None
            wanted = {_loose_header(str(key)) for key in schema}
            wanted.discard("")
            for index, line in enumerate(matrix):
                folded = {_loose_header(cell) for cell in line if plain(cell)}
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
                        item[key] = plain(text)
                if any(item.values()):
                    found.append(item)
            return found

        found: dict[str, dict] = {}
        scroll_grid(host, "top")
        for _ in range(40):
            for row in read_visible(host):
                row_id = str(row.get("רשות") or "") or "\x1f".join(
                    str(value) for value in row.values()
                )
                if row_id:
                    found[row_id] = row
            self.retry_with_backoff(
                lambda _retry_step: (host.evaluate(
                    """() => new Promise((resolve) => {
                      requestAnimationFrame(() => requestAnimationFrame(() => resolve(true)));
                    })"""
                )),
                description=f"AuthoritiesStatusPage._read_pivot_rows: read for schema={redact_read_error(schema)}",
                retry_on=(PlaywrightError,),
            )
            if not scroll_grid(host, "down"):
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
            self.retry_with_backoff(
                lambda _retry_step: (grid.scroll_into_view_if_needed(timeout=self.timeout)),
                description=f"AuthoritiesStatusPage._read_table_rows: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            raw = collect_virtualized_rows(
                grid,
                self._read_screen3_visible,
                lambda row: "\x1f".join(str(value) for value in row.values()),
                timeout_ms=self.timeout,
            )
        if not raw:
            if section_title:
                host = self._visual_for_phrase(quote_spellings(section_title))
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
        def _read_attempt_E372(_retry_step):
            if cell.count() == 0:
                return ("return", (None))
            climbed = find_visual_container(None, anchor=cell.first, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none'))
            if climbed is not None:
                return ("return", (climbed))
        _read_signal_E372 = self.retry_with_backoff(_read_attempt_E372, description='AuthoritiesStatusPage._pivot_host: read for cell', retry_on=(PlaywrightError,))
        if _read_signal_E372 is not None:
            return _read_signal_E372[1]
        return None

    def _pivot_matrix(self, host: Locator) -> list[list[str]]:
        """Visible pivot bands, each cell using the longest painted text."""
        matrix = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(
                PIVOT_MATRIX_JS
            )),
            description=f"AuthoritiesStatusPage._pivot_matrix: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        return matrix if isinstance(matrix, list) else []

    def _rows_from_pivot_matrix(self, matrix: list, schema: dict) -> list[dict]:
        """Zip body bands onto the header band that shares a golden column."""
        if not matrix:
            return []
        header_index = None
        wanted = {_loose_header(str(key)) for key in schema}
        wanted.discard("")
        for index, line in enumerate(matrix):
            folded = {_loose_header(cell) for cell in line if plain(cell)}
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
                    item[key] = plain(text)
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
                    if plain(value) and not plain(current.get(key, "")):
                        current[key] = value

        def walk_across() -> None:
            scroll_grid(host, "x-start")
            for _ in range(12):
                absorb(self._rows_from_pivot_matrix(self._pivot_matrix(host), schema))
                if not scroll_grid(host, "x"):
                    break

        scroll_grid(host, "top")
        walk_across()
        scroll_grid(host, "top")
        for _ in range(20):
            if not scroll_grid(host, "down"):
                break
            walk_across()
        return list(found.values())

    def _fill_summary_blanks(self, aligned: dict, schema: dict) -> dict:
        """Copy a missing summary cell from the wide pivot, same row when it matches."""
        if not any(not plain(value) for value in aligned.values()):
            return aligned
        rows = self._read_pivot_wide(schema)
        best: dict | None = None
        best_score = -1
        for row in rows:
            if not any(
                not plain(aligned.get(key, "")) and plain(row.get(key, ""))
                for key in aligned
            ):
                continue
            score = 0
            for key, value in aligned.items():
                if plain(value) and fold_quotes(str(row.get(key, ""))) == fold_quotes(str(value)):
                    score += 1
            if score > best_score:
                best = row
                best_score = score
        if best is None:
            return aligned
        filled = dict(aligned)
        for key, value in aligned.items():
            if not plain(value) and plain(best.get(key, "")):
                filled[key] = best[key]
        return filled

    def _visible_export_grids(self) -> list[Locator]:
        """Grids painted by the open Show-as-a-table view."""
        grids: list[Locator] = []
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 6)),
                description='AuthoritiesStatusPage._visible_export_grids: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (grid.is_visible()), description='AuthoritiesStatusPage._visible_export_grids: read for grid', retry_on=(PlaywrightError,)):
                    grids.append(grid)
        return grids

    def _absorb_export_bucket(self, grid: Locator, bucket: dict) -> None:
        """Merge one viewport into ``bucket`` by ``aria-colindex`` and row index."""
        payload = self.retry_with_backoff(
            lambda _retry_step: (grid.evaluate(
                ABSORB_EXPORT_BUCKET_JS
            )),
            description=f"AuthoritiesStatusPage._absorb_export_bucket: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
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
                if cell and not plain(item.get(key, "")):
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
                scroll_grid(grid, "x-start")
                wait_for_grid_paint(grid)
            buckets = [{"headers": {}, "cells": {}, "indexed": False} for _ in grids]

            def absorb() -> None:
                for grid, bucket in zip(grids, buckets):
                    self._absorb_export_bucket(grid, bucket)

            absorb()
            for _ in range(12):
                moved = False
                for grid in grids:
                    if scroll_grid(grid, "x"):
                        moved = True
                        wait_for_grid_paint(grid)
                if not moved:
                    break
                absorb()
            for grid in grids:
                scroll_grid(grid, "top")
                scroll_grid(grid, "x-start")
                wait_for_grid_paint(grid)
            for _ in range(20):
                moved = False
                for grid in grids:
                    if scroll_grid(grid, "down"):
                        moved = True
                        wait_for_grid_paint(grid)
                if not moved:
                    break
                absorb()
                for grid in grids:
                    if scroll_grid(grid, "x"):
                        wait_for_grid_paint(grid)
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
        base = summary_mapping(rows)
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
                if plain(text) and not plain(str(merged.get(label, ""))):
                    merged[label] = text
        return merged

    def _merge_blank_identity_rows(self, rows: list[dict]) -> list[dict]:
        """Join totals slices that have no רשות. Horizontal scroll changes their joined id."""
        detail: list[dict] = []
        totals: dict[str, str] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            if plain(row.get("רשות", "")):
                detail.append(row)
                continue
            for key, value in row.items():
                if plain(value) and not plain(totals.get(key, "")):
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
            if not plain(filled.get(key, "")) and plain(value):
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
            if any(plain(value) for value in aligned.values()):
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
