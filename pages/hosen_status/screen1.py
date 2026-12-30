"""Hosen Status Screen 1 readers."""

from __future__ import annotations

import re
from functools import partial
from playwright.sync_api import Locator, expect
from core.components.kpi import KPI
from core.components.virtual_grid import collect_virtualized_rows
from core.text import TRIM_TEXT, normalize_text
from playwright.sync_api import Error as PlaywrightError
from core.errors import (
    LoadTimeoutError,
    ReadError,
    redact_read_error,
    restore_read_state,
    save_read_state,
    handle_cleanup_error,
)
from core.components.kpi import KPIReadOptions
from pages.hosen_status.helpers import (
    CATEGORY_TITLES,
    HEBREW,
    PERCENT,
    _DOWN,
    _FLAT,
    _UP,
    _blank_color,
    _channels,
    _paint_word,
)


# Live accessible name uses an ASCII quote. The gershayim form is accepted too.
_NATIONAL_TITLES = (
    'הערכת קה"א - ממוצע ארצי',
    "הערכת קה״א - ממוצע ארצי",
)
_RESILIENCE_TITLE = "ציון חוסן"


_AUTHORITY_HEADER = "רשות"


_MISSING_HEADER = "שלא הזינו"


_CARD_SIGNALS_JS = """
(el) => {
  const nodes = [...el.querySelectorAll('svg, path, i, img')];
  const out = [];
  for (const node of nodes) {
    if (node.tagName === 'CANVAS' || node.closest('canvas')) continue;
    const label = node.getAttribute('aria-label') || node.getAttribute('title') || '';
    const style = window.getComputedStyle(node);
    const fill = style.fill && style.fill !== 'none' ? style.fill : '';
    out.push({label, fill, color: style.color || ''});
    if (out.length >= 24) break;
  }
  return out;
}
"""


_ROW_COLORS_JS = """
(el) => {
  const colors = [];
  const push = (node) => {
    if (!node || node.tagName === 'CANVAS' || (node.closest && node.closest('canvas'))) return;
    const style = window.getComputedStyle(node);
    if (style.backgroundColor) colors.push(style.backgroundColor);
    if (node.tagName === 'RECT' || node.tagName === 'PATH') colors.push(style.fill || '');
  };
  push(el);
  let parent = el.parentElement;
  for (let depth = 0; depth < 4 && parent; depth += 1) {
    push(parent);
    parent = parent.parentElement;
  }
  for (const node of [...el.querySelectorAll('div, span, rect, path')].slice(0, 12)) push(node);
  return colors;
}
"""


def _trend_word(signals: list[dict]) -> str:
    """Arrow direction first, then green, red, or yellow on a non-canvas glyph."""
    for signal in signals:
        label = normalize_text(signal.get("label") or "", rules=TRIM_TEXT)
        if label in {"תמונה", "image", ""}:
            continue
        if _UP.search(label):
            return "up"
        if _DOWN.search(label):
            return "down"
        if _FLAT.search(label):
            return "flat"
    for signal in signals:
        label = normalize_text(signal.get("label") or "", rules=TRIM_TEXT)
        if "ממוצע" in label or "Grade" in label or "%" in label or "ריק" in label:
            continue
        for paint in (signal.get("fill") or "", signal.get("color") or ""):
            word = _paint_word(paint, green="up", yellow="flat")
            if word:
                return word
            channels = _channels(paint)
            if channels is None or _blank_color(paint):
                continue
            red, green_ch, blue = channels
            if red > green_ch + 15 and red > blue + 15 and red > 80:
                return "down"
    return ""


def _row_status(colors: list[str]) -> str:
    """green, yellow, or the first meaningful rgb() string."""
    raw = ""
    for color in colors:
        word = _paint_word(color, green="green", yellow="yellow")
        if word:
            return word
        if color and not _blank_color(color) and not raw:
            raw = color
    return raw


def _main_percentage(text: str) -> str:
    """Grade shown on the card, ignoring the previous-day percent."""
    before, separator, _after = text.partition("יממה")
    source = before if separator else text
    if "ריק" in source:
        return "(ריק)"
    match = PERCENT.search(source)
    if match is None:
        return ""
    return match.group(0).replace(" ", "")


def _display_value(label: str) -> str:
    """Visible grade token from an image label. Empty grades stay '(ריק)'."""
    text = normalize_text(label, rules=TRIM_TEXT).rstrip(".")
    if "ריק" in text:
        return "(ריק)"
    match = PERCENT.search(text)
    if match is not None:
        return match.group(0).replace(" ", "")
    return ""


class HosenStatusScreen1:
    """Hosen Status Screen 1 readers."""

    def section_anchor_visible(self, section: str) -> bool:
        """True when that Screen 1 block is on the landing page."""
        frame = self._report_frame()
        def _read_attempt_E400(_retry_step):
            if section == "survey_status":
                locator = frame.get_by_text("הזינו את הסקר", exact=False)
                return ("return", (locator.count() > 0 and locator.first.is_visible()))
            if section == "kpis":
                return ("return", (self._national_title() != ""))
            if section == "resilience_scores":
                header = frame.get_by_role("columnheader", name=_RESILIENCE_TITLE)
                return ("return", (header.count() > 0 and header.first.is_visible()))
            if section in ("active_filters", "filters"):
                return ("return", (frame.get_by_role("combobox").count() > 0))
            if section == "date":
                control, _names = self._filter_control(
                    "date", self._filter_role_names("date")
                )
                if control is None:
                    return ("return", (False))
                return ("return", (control.count() > 0 and control.first.is_visible()))
        _read_signal_E400 = self.retry_with_backoff(_read_attempt_E400, description=f"HosenStatusPage.section_anchor_visible: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,))
        if _read_signal_E400 is not None:
            return _read_signal_E400[1]
        return False

    def _screen_1_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the Screen 1 ready locator.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self._wait_for_screen_1_settled()
        return False

    def wait_for_screen_1_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 1 is ready."""
        self._wait_for_screen_1_settled()

    def _wait_for_screen_1_settled(self) -> None:
        """Expect a visible loading spinner to hide, then the ready locator."""
        self._hide_visible_spinner()
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)

    def read_screen_1_metrics(self) -> dict:
        """Landing-screen survey, KPIs, resilience rows, filters, and the date."""
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)
        return {
            "survey_status": self._read_survey_status(),
            "kpis": self._read_kpis(),
            "resilience_scores": self._read_resilience_scores(),
            "filters": self._read_active_filters(),
            "date": self._read_screen_1_date(),
        }

    def _read_screen_1_date(self) -> str:
        """Selected date label. The golden date stays in the YAML."""
        (control, names) = self.retry_with_backoff(
            lambda _retry_step: (self._filter_control(
                "date", self._filter_role_names("date")
            )),
            description='HosenStatusPage._read_screen_1_date: read for _read_screen_1_date',
            retry_on=(PlaywrightError,),
        )
        if control is None:
            return ""
        if self.retry_with_backoff(lambda _retry_step: (control.count() == 0 or not control.first.is_visible()), description='HosenStatusPage._read_screen_1_date: read for control', retry_on=(PlaywrightError,)):
            return ""
        return self._selected_label(control, names)

    def _national_title(self) -> str:
        frame = self._report_frame()
        for title in _NATIONAL_TITLES:
            locator = frame.get_by_text(title, exact=False)
            for index in range(min(locator.count(), 6)):
                if locator.nth(index).is_visible():
                    return title
        return ""

    def _mark_card(self, title: str) -> Locator | None:
        """Mark the smallest parent that contains this title and an image."""
        frame = self._report_frame()
        node = self._visible_text(title)
        if node is None:
            locator = frame.get_by_text(title, exact=False)
            if locator.count() == 0:
                return None
            node = locator.first
        marked = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(
                """(el) => {
                  const needle = (el.textContent || '').trim().slice(0, 24);
                  let current = el.parentElement;
                  for (let depth = 0; depth < 14 && current; depth += 1) {
                    const text = current.innerText || '';
                    if (text.length > 900) break;
                    const hasVisual = current.querySelector('[role="img"], img, svg');
                    if (hasVisual && needle && text.includes(needle)) {
                      current.setAttribute('data-hosen-card', 'active');
                      return true;
                    }
                    current = current.parentElement;
                  }
                  return false;
                }"""
            )),
            description=f"HosenStatusPage._mark_card: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if not marked:
            return None
        return frame.locator("[data-hosen-card='active']")

    def _clear_card_mark(self, host: Locator) -> None:
        try:
            host.evaluate("el => el.removeAttribute('data-hosen-card')")
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"HosenStatusPage._clear_card_mark: cleanup for host={redact_read_error(host)}")
            return

    def _read_card(self, title: str) -> dict | None:
        """One assessment card. KPI is used when the title is the card name."""
        return KPI(self.page, None, timeout_ms=self.timeout).read(
            title,
            options=KPIReadOptions(
                source="svg_grade",
                output="card_record",
                retry_page=self,
                context=lambda step: f"HosenStatusPage._read_card: read for title={redact_read_error(title)}",
                kpi_provider=self._kpi,
                normalize=partial(normalize_text, rules=TRIM_TEXT),
                extract_percentage=_main_percentage,
                extract_display=_display_value,
                ignored_snapshot_text="yesterday",
                fallback_container=lambda: self._mark_card(title),
                clear_fallback=self._clear_card_mark,
                signals_script=_CARD_SIGNALS_JS,
                interpret_signals=_trend_word,
            ),
        )

    def _read_kpis(self) -> dict:
        empty = {
            "national_average": {"title": "", "percentage": "", "trend": ""},
            "categories": [],
        }
        national = self._national_title()
        if not national:
            return empty
        national_card = self._read_card(national) or {
            "title": national,
            "percentage": "",
            "trend": "",
        }
        categories = []
        for title in CATEGORY_TITLES:
            record = self._read_card(title)
            if record is None:
                continue
            categories.append({
                "title": record["title"],
                "score": record["percentage"],
                "trend_direction": record["trend"],
            })
        return {"national_average": national_card, "categories": categories}

    def _card_paragraph(self, name_pattern: re.Pattern[str]) -> str:
        frame = self._report_frame()
        button = frame.get_by_role("button", name=name_pattern).first
        expect(button).to_be_visible(timeout=self.timeout)
        paragraph = button.locator("p").last
        return normalize_text(paragraph.inner_text(timeout=self.timeout), rules=TRIM_TEXT)

    def _missing_grid(self) -> Locator | None:
        frame = self._report_frame()
        header = frame.get_by_role("columnheader", name=re.compile(_MISSING_HEADER)).first
        expect(header).to_be_visible(timeout=self.timeout)
        return header.locator("xpath=ancestor::*[@role='grid'][1]")

    def _visible_missing_rows(self, grid: Locator) -> list[dict[str, str]]:
        rows = grid.get_by_role("row")
        found: list[dict[str, str]] = []
        for index in range(rows.count()):
            row = rows.nth(index)
            _read_state_E432 = {}
            def _read_attempt_E432(_retry_step):
                nonlocal found
                if _read_state_E432:
                    if 'found' in _read_state_E432:
                        found = restore_read_state(_read_state_E432['found'])
                else:
                    _read_state_E432['__saved__'] = True
                    try:
                        _read_state_E432['found'] = save_read_state(found)
                    except NameError:
                        pass  # The variable is initialized by this read.
                if row.get_by_role("columnheader").count() > 0:
                    return ("continue", None)
                cells = row.get_by_role("gridcell")
                authority = ""
                for cell_index in range(cells.count()):
                    text = normalize_text(cells.nth(cell_index).inner_text(timeout=500) or "", rules=TRIM_TEXT)
                    if text and text not in {"בחר שורה", "בחירת שורה"} and HEBREW.search(text):
                        authority = text
                if authority:
                    found.append({"authority": authority})
            _read_signal_E432 = self.retry_with_backoff(_read_attempt_E432, description=f"HosenStatusPage._visible_missing_rows: read for grid={redact_read_error(grid)}", retry_on=(PlaywrightError,))
            if _read_signal_E432 is not None:
                if _read_signal_E432[0] == 'continue':
                    continue
        return found

    def _read_survey_status(self) -> dict:
        """Submitted count, authority total, and authorities that have not submitted."""
        submitted = self._card_paragraph(re.compile(r"CountMuniSendSelectedDate"))
        total = self._card_paragraph(re.compile(r"Muni_Code"))
        missing: list[str] = []
        grid = self._missing_grid()
        if grid is not None:
            expect(grid).to_be_visible(timeout=self.timeout)
            rows = collect_virtualized_rows(
                grid,
                self._visible_missing_rows,
                lambda row: row.get("authority", ""),
                timeout_ms=max(self.timeout, 120_000),
            )
            missing = [row["authority"] for row in rows if row.get("authority")]
        return {
            "submitted": submitted,
            "total": total,
            "missing_authorities": missing,
        }

    def _resilience_grid(self) -> Locator | None:
        frame = self._report_frame()
        header = frame.get_by_role("columnheader", name=_RESILIENCE_TITLE)
        if header.count() == 0 or not header.first.is_visible():
            return None
        return header.first.locator("xpath=ancestor::*[@role='grid'][1]")

    def _column_index(self, grid: Locator, name: str) -> int:
        headers = grid.get_by_role("columnheader")
        for index in range(headers.count()):
            label = normalize_text(headers.nth(index).inner_text(timeout=500) or "", rules=TRIM_TEXT)
            if name in label:
                return index
        return -1

    def _visible_resilience_rows(self, grid: Locator) -> list[dict[str, str]]:
        score_index = self._column_index(grid, _RESILIENCE_TITLE)
        authority_index = self._column_index(grid, _AUTHORITY_HEADER)
        rows = grid.get_by_role("row")
        found: list[dict[str, str]] = []
        for index in range(rows.count()):
            row = rows.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                authority = None
                colors = None
                score = None
            def _read_attempt_E433(_retry_step):
                nonlocal authority, colors, score
                if row.get_by_role("columnheader").count() > 0:
                    return ("continue", None)
                cells = row.get_by_role("gridcell")
                if cells.count() == 0:
                    return ("continue", None)
                if authority_index < 0 or authority_index >= cells.count():
                    return ("continue", None)
                extracted_text = cells.nth(authority_index).inner_text(timeout=500) or ""
                authority = normalize_text(extracted_text.split("\n")[0], rules=TRIM_TEXT)
                if not authority or not HEBREW.search(authority):
                    return ("continue", None)
                score = ""
                if 0 <= score_index < cells.count():
                    score = normalize_text(cells.nth(score_index).inner_text(timeout=500) or "", rules=TRIM_TEXT)
                    colors = cells.nth(score_index).evaluate(_ROW_COLORS_JS)
                else:
                    colors = []
            _read_signal_E433 = self.retry_with_backoff(_read_attempt_E433, description=f"HosenStatusPage._visible_resilience_rows: read for grid={redact_read_error(grid)}", retry_on=(PlaywrightError,))
            if _read_signal_E433 is not None:
                if _read_signal_E433[0] == 'continue':
                    continue
            status = _row_status(colors if isinstance(colors, list) else [])
            found.append(
                {"authority": authority, "score": score, "status": status}
            )
        return found

    def _read_resilience_scores(self) -> list[dict[str, str]]:
        grid = self._resilience_grid()
        if grid is None:
            return []
        expect(grid).to_be_visible(timeout=self.timeout)
        return collect_virtualized_rows(
            grid,
            self._visible_resilience_rows,
            lambda row: row.get("authority", ""),
            timeout_ms=max(self.timeout, 120_000),
        )
