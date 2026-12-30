"""Hosen Status Screen 4 export readers."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, expect
from core.components.virtual_grid import collect_virtualized_rows
from core.text import TRIM_TEXT, normalize_text
from playwright.sync_api import Error as PlaywrightError
from core.errors import redact_read_error
from pages.hosen_status.helpers import (
    PAGE_QUOTED_TEXT,
    ROW_TEXT_JS,
    SCREEN4_HEADERS,
    is_summary_label,
    percent_token,
)


_SCREEN4_FILTERS = (
    ("sector", ("בחר מגזר", "בחירת מגזר", "מגזר", "סקטור")),
    ("district", ("בחר מחוז", "בחירת מחוז", "מחוז")),
    ("subdistrict", ("בחר נפה", "בחירת נפה", "נפה", "נפות")),
    ("authority", ("בחר רשות", "בחירת רשות", "רשות")),
)


def _field_for_screen4_header(label: str) -> str:
    """YAML field for an export-grid header. Empty when the header is unknown."""
    folded = " ".join(normalize_text(label, rules=PAGE_QUOTED_TEXT).split())
    if not folded:
        return ""
    best = ""
    best_len = 0
    for field, header in SCREEN4_HEADERS:
        needle = normalize_text(header, rules=PAGE_QUOTED_TEXT)
        if needle and needle in folded and len(needle) > best_len:
            best = field
            best_len = len(needle)
    return best


class HosenStatusScreen4:
    """Hosen Status Screen 4 export readers."""

    def _screen_4_anchor(self) -> Locator:
        """Export page name. The live title is split across paragraphs."""
        return self._page_name_anchor(self._screen_4_title)

    def _screen_4_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the export title."""
        if kind != "after_select":
            return False
        self._hide_visible_spinner()
        expect(self._screen_4_anchor().first).to_be_visible(timeout=self.timeout)
        return False

    def wait_for_screen_4_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 4 is showing."""
        self._screen_4_settle()

    def open_excel_export_screen(self, title: str) -> None:
        """Open the Excel export screen named by the golden title."""
        self._screen_4_title = title
        self._open_by_title(
            title,
            self._screen_4_anchor(),
            self._screen_4_settle,
            f"Excel export screen control for {title!r} was not visible",
        )

    def select_screen_4_filter(self, slicer_id: str, value: str) -> None:
        """Select one export-screen label, then wait for Screen 4."""
        if slicer_id == "date":
            role_names = self._filter_role_names("date")
            control, _names = self._filter_control("date", role_names)
            if control is None:
                trace = getattr(self, "_dropdown_trace", "")
                raise KeyError(
                    f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
                )
            self._select_date_combobox(control, value, settle=self._screen_4_settle)
            return
        role_names = self._roles_from(_SCREEN4_FILTERS, slicer_id)
        if self._select_smart_filter(role_names, value, settle=self._screen_4_settle):
            return
        trace = getattr(self, "_dropdown_trace", "")
        raise KeyError(
            f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
        )

    def screen_4_section_visible(self, section: str) -> bool:
        """True when that Screen 4 block is on the export screen."""
        frame = self._report_frame()
        def _read_attempt_E473(_retry_step):
            if section == "title":
                return ("return", (bool(self._screen_4_title) and self._node_visible(self._screen_4_anchor())))
            if section == "date":
                control, _names = self._filter_control(
                    "date", self._filter_role_names("date")
                )
                return ("return", (control is not None and self._node_visible(control)))
            if section == "filters":
                return ("return", (self._smart_filter_shell_present()))
            if section == "data_table":
                header = frame.get_by_role("columnheader", name=re.compile("רשות"))
                return ("return", (self._node_visible(header)))
        _read_signal_E473 = self.retry_with_backoff(_read_attempt_E473, description=f"HosenStatusPage.screen_4_section_visible: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,))
        if _read_signal_E473 is not None:
            return _read_signal_E473[1]
        return False

    def _blank_export_row(self) -> dict[str, str]:
        """One export row with every Screen 4 field, values still empty."""
        row: dict[str, str] = {}
        for field, _header in SCREEN4_HEADERS:
            row.setdefault(field, "")
        return row

    def _export_grid(self) -> Locator | None:
        """Grid on this screen whose header contains the authority column."""
        frame = self._report_frame()
        header = frame.get_by_role("columnheader", name=re.compile("רשות"))
        count = self.retry_with_backoff(
            lambda _retry_step: (header.count()),
            description='HosenStatusPage._export_grid: read for header',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            item = header.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (not item.is_visible()), description='HosenStatusPage._export_grid: read for item', retry_on=(PlaywrightError,)):
                continue
            grid = item.locator(
                "xpath=ancestor::*[@role='grid' or @role='treegrid' or @role='table'][1]"
            )
            if self.retry_with_backoff(lambda _retry_step: (grid.count() > 0), description='HosenStatusPage._export_grid: read for grid', retry_on=(PlaywrightError,)):
                return grid
        return None

    def _export_header_label(self, header: Locator) -> str:
        """Header text plus its accessible name. A wrapped header still matches."""
        parts: list[str] = []
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(header.inner_text(timeout=500) or "", rules=TRIM_TEXT)),
            description=f"HosenStatusPage._export_header_label: read for header={redact_read_error(header)}",
            retry_on=(PlaywrightError,),
        )
        if text:
            parts.append(text)
        for attr in ("aria-label", "title"):
            value = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(header.get_attribute(attr) or "", rules=TRIM_TEXT)),
                description=f"HosenStatusPage._export_header_label: read for header={redact_read_error(header)}",
                retry_on=(PlaywrightError,),
            )
            if value and value not in parts:
                parts.append(value)
        return " ".join(parts)

    def _visible_export_rows(self, grid: Locator) -> list[dict[str, str]]:
        """Authority rows currently painted. Metric cells stay percent text."""
        headers = grid.get_by_role("columnheader")
        fields: list[str] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (headers.count()),
            description=f"HosenStatusPage._visible_export_rows: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            fields.append(
                _field_for_screen4_header(self._export_header_label(headers.nth(index)))
            )
        rows = grid.get_by_role("row")
        found: list[dict[str, str]] = []
        row_count = self.retry_with_backoff(
            lambda _retry_step: (rows.count()),
            description=f"HosenStatusPage._visible_export_rows: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(row_count):
            row = rows.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                cells = None
            def _read_attempt_E504(_retry_step):
                nonlocal cells
                if row.get_by_role("columnheader").count() > 0:
                    return ("continue", None)
                cells = row.evaluate(ROW_TEXT_JS)
            _read_signal_E504 = self.retry_with_backoff(_read_attempt_E504, description=f"HosenStatusPage._visible_export_rows: read for grid={redact_read_error(grid)}", retry_on=(PlaywrightError,))
            if _read_signal_E504 is not None:
                if _read_signal_E504[0] == 'continue':
                    continue
            if not isinstance(cells, list) or not cells:
                continue
            record = self._blank_export_row()
            for col, field in enumerate(fields):
                if not field or col >= len(cells):
                    continue
                raw = str(cells[col])
                if field == "authority":
                    record[field] = normalize_text(raw.split("\n")[0], rules=TRIM_TEXT)
                else:
                    record[field] = percent_token(raw)
            label = record.get("authority", "")
            if is_summary_label(label):
                continue
            if not label and not any(
                record[field] for field in record if field != "authority"
            ):
                continue
            found.append(record)
        return found

    def _read_export_table(self) -> list[dict[str, str]]:
        """Authority grid already shown as a table. No workbook download."""
        grid = self._export_grid()
        if grid is None:
            return []
        expect(grid).to_be_visible(timeout=self.timeout)
        rows = collect_virtualized_rows(
            grid,
            self._visible_export_rows,
            lambda row: row.get("authority", ""),
            timeout_ms=max(self.timeout, 120_000),
        )
        return [row for row in rows if row.get("authority")]

    def read_screen_4_metrics(self) -> dict:
        """Export-screen title, date, filters, and the authority table."""
        table: list[dict[str, str]] = []
        if self.screen_4_section_visible("data_table"):
            table = self._read_export_table()
        return {
            "title": self._read_split_title(self._screen_4_title),
            "date": self._read_screen_1_date(),
            "filters": self._read_filter_map(_SCREEN4_FILTERS),
            "data_table": table,
        }
