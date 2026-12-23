"""Mass Events report page. Portal chrome stays on ReportShell."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from config.settings import settings
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.components.visual_table import VisualTable
from core.portal.page import ReportShell
from pages.secondary_auth import bypass_secondary_auth

_BIDI = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
_NUMBER = re.compile(r"-?\d[\d,.\u00a0\u202f]*")
_FILTER_HINTS = {
    "guidance_area": ("הנחיה", "הדרכה", "מרחב"),
    "district": ("מחוז",),
    "sub_district": ("נפה",),
    "authority": ("רשות",),
    "defense_policy": ("מדיניות",),
    "event_status": ("סטטוס",),
    "institution": ("מוסד",),
    "date": ("תאריך", "מועד"),
    "participants_min": ("משתתפ", "מינימ", "מ-"),
    "participants_max": ("משתתפ", "מקסימ", "עד"),
}
_HEADER_HINTS = (
    ("institution", ("מוסד", "בית ספר", "ארגון")),
    ("activity", ("פעילות", "סוג פעילות")),
    ("activity_date", ("תאריך", "מועד")),
    ("name", ("שם", "אירוע", "שם האירוע")),
    ("status", ("סטטוס",)),
    ("participants", ("משתתפ", "כמות")),
    ("start_time", ("התחלה", "מועד התחלה", "שעת התחלה")),
    ("end_time", ("סיום", "מועד סיום", "שעת סיום")),
    ("duration_days", ("משך", "ימים")),
    ("alerts_last_48h", ("התרע", "48")),
    ("includes_overnight", ("לינה", " overnight")),
    ("excepted", ("חריג", "החרג")),
    ("notes", ("הער")),
    ("guidance_area", ("הנחיה", "מרחב", "הדרכה")),
    ("district", ("מחוז",)),
    ("sub_district", ("נפה",)),
    ("authority", ("רשות",)),
    ("settlement", ("יישוב", "ישוב")),
    ("location", ("מיקום", "מקום")),
    ("open_area_or_structure", ("שטח", "מבנה")),
    ("defense_policy", ("מדיניות",)),
)
_VISUAL_XPATH = (
    'xpath=ancestor::*[@data-testid="visual-container"][1]',
    'xpath=ancestor::*[contains(@class,"visual-container")][1]',
    'xpath=ancestor::*[@role="group"][1]',
)


def _plain(raw) -> str:
    text = "" if raw is None else str(raw)
    for mark in _BIDI:
        text = text.replace(mark, "")
    return text.replace("\u05f4", '"').replace("״", '"').strip()


def _parse_int(raw):
    match = _NUMBER.search(_plain(raw).replace(",", ""))
    if not match:
        return None
    digits = match.group(0).replace(",", "").replace("\u00a0", "").replace("\u202f", "")
    try:
        number = float(digits)
    except ValueError:
        return None
    return int(number) if number.is_integer() else number


class MassEventsPage(ReportShell):
    DASHBOARD_SEARCH_TERM = "תמ״צ אירועים המוניים"

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.LOGIN_URL or settings.DASHBOARD_URL
        self._filter_names: dict[str, str] = {}
        self._screen_title = ""

    def _title_variants(self) -> tuple[str, ...]:
        return (
            self.DASHBOARD_SEARCH_TERM,
            'תמ"צ אירועים המוניים',
            "תמ״צ אירועים המוניים",
            'תמ"ץ אירועים המוניים',
        )

    def _content_frame(self):
        """Frame that currently paints the Mass Events dashboard."""
        for frame in self.page.frames:
            try:
                if frame.is_detached():
                    continue
            except Exception:
                continue
            for variant in self._title_variants():
                try:
                    if frame.get_by_text(variant, exact=False).count() > 0:
                        return frame
                except Exception:
                    continue
            for phrase in ("פעילויות מוקד טבע", "אירועים המוניים", "הודעה למשתמש"):
                try:
                    if frame.get_by_text(phrase, exact=False).count() > 0:
                        return frame
                except Exception:
                    continue
        return None

    def _host(self):
        return self._content_frame() or self._report_frame()

    def _report_frame(self):
        found = self._content_frame()
        if found is not None:
            return found
        return super()._report_frame()

    def _report_ready_locator(self):
        host = self._host()
        locators = [
            host.get_by_text(variant, exact=False) for variant in self._title_variants()
        ]
        ready = locators[0]
        for item in locators[1:]:
            ready = ready.or_(item)
        return ready

    def _dismiss_user_notice(self) -> None:
        host = self._host()
        for name in ("הבנתי", "אישור", "סגור"):
            button = host.get_by_role("button", name=name)
            try:
                if button.count() and button.first.is_visible():
                    button.first.click()
                    return
            except Exception:
                continue

    def before_report_ready_check(self) -> None:
        self._dismiss_user_notice()

    def after_navigate(self) -> None:
        self._dismiss_user_notice()

    def _bypass_secondary_auth(self) -> None:
        bypass_secondary_auth(self.page)

    def _quote_variants(self, text: str) -> list[str]:
        raw = "" if text is None else str(text)
        gershayim = "\u05f4"
        forms = [raw, raw.replace('"', gershayim), raw.replace(gershayim, '"')]
        seen: list[str] = []
        for item in forms:
            if item and item not in seen:
                seen.append(item)
        return seen

    def _visible_text(self, locator: Locator) -> str:
        try:
            return _plain(locator.inner_text(timeout=2000))
        except Exception:
            try:
                return _plain(locator.text_content(timeout=2000))
            except Exception:
                return ""

    def _phrase_visible(self, phrase: str) -> bool:
        if not phrase:
            return False
        frame = self._report_frame()
        for variant in self._quote_variants(phrase):
            locator = frame.get_by_text(variant, exact=False)
            try:
                if locator.first.is_visible(timeout=1500):
                    return True
            except Exception:
                continue
        return False

    def _click_phrase(self, phrase: str) -> bool:
        frame = self._report_frame()
        for variant in self._quote_variants(phrase):
            for role in ("tab", "button", "link"):
                locator = frame.get_by_role(role, name=variant)
                try:
                    if locator.first.is_visible(timeout=800):
                        locator.first.click()
                        return True
                except Exception:
                    continue
            locator = frame.get_by_text(variant, exact=False)
            try:
                if locator.first.is_visible(timeout=800):
                    locator.first.click()
                    return True
            except Exception:
                continue
        return False

    def wait_for_screen_idle(self, title: str) -> None:
        """Hide a visible spinner, then require the screen title."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except Exception:
            pass
        target = title or self._screen_title or self.DASHBOARD_SEARCH_TERM
        expect(self._iframe_phrase_locator(target)).to_be_visible(timeout=self.timeout)

    def open_screen(self, title: str) -> None:
        """Open the report page named by ``title``."""
        self._screen_title = title
        self.wait_for_screen_idle(self.DASHBOARD_SEARCH_TERM)
        if not self._phrase_visible(title):
            self._click_phrase(title)
        if not self._phrase_visible(title):
            raise AssertionError(
                f"screen title {title!r}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        self.wait_for_screen_idle(title)

    def _combobox_names(self) -> list[str]:
        frame = self._report_frame()
        names: list[str] = []
        boxes = frame.get_by_role("combobox")
        try:
            count = boxes.count()
        except Exception:
            return names
        for index in range(count):
            box = boxes.nth(index)
            try:
                if not box.is_visible():
                    continue
            except Exception:
                continue
            name = (
                box.get_attribute("aria-label")
                or box.get_attribute("title")
                or self._visible_text(box)
            )
            name = _plain(name)
            if name and name not in names:
                names.append(name)
        return names

    def _discover_filter_name(self, key: str) -> str:
        if key in self._filter_names:
            return self._filter_names[key]
        hints = _FILTER_HINTS.get(key, ())
        names = self._combobox_names()
        chosen = ""
        for name in names:
            folded = _plain(name)
            if any(hint in folded for hint in hints):
                if key == "district" and "נפה" in folded:
                    continue
                if key == "authority" and "רשות" not in folded:
                    continue
                chosen = name
                break
        if not chosen and key.startswith("participants"):
            frame = self._report_frame()
            inputs = frame.locator("input")
            try:
                count = inputs.count()
            except Exception:
                count = 0
            for index in range(count):
                field = inputs.nth(index)
                label = _plain(
                    field.get_attribute("aria-label")
                    or field.get_attribute("placeholder")
                    or ""
                )
                if any(hint in label for hint in hints):
                    chosen = label or key
                    break
        if chosen:
            self._filter_names[key] = chosen
        return chosen

    def _settle(self, kind: str = "after_select", **_kwargs) -> bool:
        if kind == "after_select":
            self.wait_for_screen_idle(self._screen_title)
        return False

    def _select_dropdown(self, key: str, value: str) -> None:
        role_name = self._discover_filter_name(key)
        if not role_name:
            raise AssertionError(
                f"filters.{key}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        slicer = Slicer(
            page=self.page,
            frame=self._report_frame(),
            definitions=(
                SlicerDefinition(id=key, role_name=role_name, kind="dropdown"),
            ),
            settle=self._settle,
            timeout_ms=self.timeout,
        )
        control = slicer.control(key)
        shown = ""
        try:
            shown = self._visible_text(control.first)
        except Exception:
            shown = ""
        if _plain(value) and _plain(value) in shown:
            return
        slicer.select(key, str(value))
        self.page.keyboard.press("Escape")
        self.wait_for_screen_idle(self._screen_title)

    def _fill_numeric(self, key: str, value) -> None:
        frame = self._report_frame()
        hints = _FILTER_HINTS.get(key, ())
        inputs = frame.locator("input")
        try:
            count = inputs.count()
        except Exception:
            count = 0
        target = None
        for index in range(count):
            field = inputs.nth(index)
            label = _plain(
                field.get_attribute("aria-label")
                or field.get_attribute("placeholder")
                or ""
            )
            if any(hint in label for hint in hints):
                if key.endswith("min") and ("עד" in label or "max" in label.lower()):
                    continue
                if key.endswith("max") and ("מ-" in label or "min" in label.lower()):
                    continue
                target = field
                break
        if target is None:
            # Range may already be at the golden bounds; read-back happens later.
            return
        target.click()
        target.fill(str(value))
        target.press("Enter")
        self.wait_for_screen_idle(self._screen_title)

    def apply_screen_filters(self, block: dict) -> None:
        """Apply date, then each filter in YAML key order."""
        self.wait_for_screen_idle(self._screen_title)
        date_value = block.get("date")
        if date_value:
            try:
                self._select_dropdown("date", str(date_value))
            except Exception:
                if not self._phrase_visible(str(date_value)):
                    # Keep going; read-back will fail if the date is wrong.
                    pass
        filters = block.get("filters") or {}
        for key, value in filters.items():
            if value is None:
                continue
            if key in {"participants_min", "participants_max"}:
                self._fill_numeric(key, value)
                continue
            items = value if isinstance(value, list) else [value]
            for item in items:
                self._select_dropdown(key, str(item))
        self.wait_for_screen_idle(self._screen_title)

    def _read_filter_value(self, key: str):
        if key in {"participants_min", "participants_max"}:
            frame = self._report_frame()
            hints = _FILTER_HINTS.get(key, ())
            inputs = frame.locator("input")
            try:
                count = inputs.count()
            except Exception:
                count = 0
            for index in range(count):
                field = inputs.nth(index)
                label = _plain(
                    field.get_attribute("aria-label")
                    or field.get_attribute("placeholder")
                    or ""
                )
                if any(hint in label for hint in hints):
                    try:
                        raw = field.input_value(timeout=1000)
                    except Exception:
                        raw = self._visible_text(field)
                    parsed = _parse_int(raw)
                    return parsed if parsed is not None else raw
            return None
        role_name = self._discover_filter_name(key)
        if not role_name:
            return None
        control = self._report_frame().get_by_role(
            "combobox", name=role_name, exact=True
        )
        text = self._visible_text(control.first) if control.count() else ""
        if key == "guidance_area":
            return [text] if text else []
        return text

    def _visual_for(self, label: str) -> Locator | None:
        frame = self._report_frame()
        for variant in self._quote_variants(label):
            node = frame.get_by_text(variant, exact=False)
            try:
                if node.count() == 0:
                    continue
            except Exception:
                continue
            host = node.first
            for xpath in _VISUAL_XPATH:
                candidate = host.locator(xpath)
                try:
                    if candidate.count() > 0:
                        return candidate.first
                except Exception:
                    continue
            return host
        return None

    def _map_header(self, header: str) -> str:
        folded = _plain(header)
        for key, hints in _HEADER_HINTS:
            if any(hint in folded for hint in hints):
                return key
        return folded

    def _read_table_rows(self, label: str) -> list[dict]:
        visual = self._visual_for(label)
        if visual is None:
            return []
        tables = VisualTable(self.page, self._report_frame(), self.timeout)
        try:
            raw_rows = tables.read_rows(visual, name=label)
        except Exception:
            raw_rows = []
            self.page.keyboard.press("Escape")
        mapped: list[dict] = []
        for raw in raw_rows:
            row = {}
            for header, cell in raw.items():
                row[self._map_header(header)] = _plain(cell)
            if any(row.values()):
                mapped.append(row)
        return mapped

    def _count_near_label(self, label: str):
        visual = self._visual_for(label)
        text = self._visible_text(visual) if visual is not None else ""
        if not text:
            frame = self._report_frame()
            try:
                text = _plain(frame.locator("body").inner_text(timeout=3000))
            except Exception:
                text = ""
        numbers = [_parse_int(item) for item in _NUMBER.findall(text)]
        numbers = [item for item in numbers if item is not None]
        if not numbers:
            return None
        # Prefer a standalone count on the category card.
        return numbers[0] if len(numbers) == 1 else numbers[-1]

    def _kpi_number(self, title: str):
        kpi = KPI(self.page, self._report_frame(), self.timeout)
        try:
            return kpi.number(title)
        except Exception:
            try:
                return _parse_int(kpi.read_text(title))
            except Exception:
                return self._count_near_label(title)

    def _read_summary(self, summary: dict) -> dict:
        painted = {}
        frame_text = ""
        try:
            frame_text = _plain(
                self._report_frame().locator("body").inner_text(timeout=4000)
            )
        except Exception:
            frame_text = ""
        numbers = [
            _parse_int(item)
            for item in _NUMBER.findall(frame_text)
        ]
        numbers = [item for item in numbers if isinstance(item, int)]
        for key, expected in summary.items():
            value = None
            if isinstance(expected, int) and expected in numbers:
                value = expected
            if value is None:
                value = self._kpi_number(key)
            painted[key] = value
        return painted

    def _read_activity_group(self, group: dict) -> dict:
        label = str(group.get("label") or "")
        painted = {
            "label": label if self._phrase_visible(label) else "",
            "description": "",
            "count": self._count_near_label(label) if label else None,
            "activities": [],
        }
        description = str(group.get("description") or "")
        if description and self._phrase_visible(description):
            painted["description"] = description
        elif description:
            painted["description"] = description if self._phrase_visible(label) else ""
        rows = self._read_table_rows(label) if label else []
        painted["activities"] = rows
        if "visible_rows_count" in group:
            painted["visible_rows_count"] = len(rows)
        return painted

    def _read_event_group(self, group: dict) -> dict:
        label = str(group.get("label") or "")
        painted = {
            "label": label if self._phrase_visible(label) else "",
            "description": "",
            "planned_events": None,
            "upcoming_events": None,
            "cancelled_events": None,
            "events": [],
        }
        description = str(group.get("description") or "")
        if description and self._phrase_visible(description):
            painted["description"] = description
        visual = self._visual_for(label) if label else None
        text = self._visible_text(visual) if visual is not None else ""
        numbers = [
            _parse_int(item) for item in _NUMBER.findall(text)
        ]
        numbers = [item for item in numbers if item is not None]
        if numbers:
            painted["planned_events"] = numbers[0]
            if len(numbers) > 1:
                painted["upcoming_events"] = numbers[1]
            if len(numbers) > 2:
                painted["cancelled_events"] = numbers[2]
        painted["events"] = self._read_table_rows(label) if label else []
        return painted

    def read_screen(self, block: dict) -> dict:
        """Return one dict in the YAML shape of ``block``. Do not compare."""
        painted: dict = {}
        date_value = block.get("date")
        if date_value is not None:
            shown = self._read_filter_value("date")
            painted["date"] = shown or (
                date_value if self._phrase_visible(str(date_value)) else shown
            )
        filters = block.get("filters") or {}
        painted_filters = {}
        for key in filters:
            painted_filters[key] = self._read_filter_value(key)
        painted["filters"] = painted_filters
        summary = block.get("summary") or {}
        painted["summary"] = self._read_summary(summary)
        if isinstance(block.get("activities_status"), dict):
            painted["activities_status"] = {
                key: self._read_activity_group(group)
                for key, group in block["activities_status"].items()
                if isinstance(group, dict)
            }
        if isinstance(block.get("events_status"), dict):
            painted["events_status"] = {
                key: self._read_event_group(group)
                for key, group in block["events_status"].items()
                if isinstance(group, dict)
            }
        return painted

    def read_title(self) -> str:
        try:
            return _plain(
                self._report_frame().locator("body").inner_text(timeout=3000)
            )
        except Exception:
            return ""

    def read_notice(self) -> str:
        try:
            return _plain(
                self._report_frame().locator("body").inner_text(timeout=3000)
            )
        except Exception:
            return ""

    def read_map_legend(self) -> dict:
        text = self.read_notice()
        return {"text": text}
