"""Credit Consumption report: Screen 1 summary and Screen 2 data export.

Layer 0 portal steps stay on ReportShell. Domain titles, bilingual locators,
toggles, Show-as-a-table reads, and the export grid live here.
"""

from __future__ import annotations

import re
import time
from typing import Any

from playwright.sync_api import Error, Locator, Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config.settings import settings
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.portal.page import ReportShell
from reports.test_run_report import get_current_report

_POPUP_CLOSE_NAME = re.compile(r"Close|סגור|סגירה|Dismiss|×|✕|^X$", re.I)
_VISUAL_CONTAINER = (
    ".visualContainerHost, .visual-container-host, "
    "[class*='visualContainerHost'], "
    ".visualContainer, .visual-container, "
    ".visual-container-component, "
    "[class*='visualContainer'], [class*='visual-container']"
)
_CLOSE_VISUAL_SELECTOR = (
    "div.visual-image, div.visual-shape, "
    "div[class*='visual-image'], div[class*='visual-shape'], "
    "div.visual:has(img), div.visual:has(svg), "
    f"{_VISUAL_CONTAINER}:has(img), {_VISUAL_CONTAINER}:has(svg), "
    "iframe.visual-sandbox"
)
_BIDI_MARKS = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
_WEEKDAYS = {"ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"}
_DATE_TOKEN = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")
_NUMBER_TOKEN = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_DEFAULT_FILTER = "הכל"
_EXPORT_NAV_LABEL = "לייצוא נתונים"
_EXPORT_NAV_ROLES = ("button", "tab", "link", "option", "menuitem")
_PERIOD_FILTER_IDS = frozenset({"time_range", "period"})
_PERIOD_ROLE_NAMES = ("PeriodName", "תקופה")
_SUMMARY_NAV_TOKEN = "תמ״צ"


def _plain_cell(raw: str) -> str:
    """Cell text with a doubled Power BI label collapsed to one copy."""
    text = (raw or "").strip()
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    text = text.strip()
    if len(text) >= 2 and len(text) % 2 == 0 and text[: len(text) // 2] == text[len(text) // 2 :]:
        return text[: len(text) // 2]
    return text


def _parse_number(raw: str) -> int | float | None:
    """Parse one numeric cell. None when the text has no number."""
    text = _plain_cell(raw).replace(",", "").replace("\u00a0", "").strip()
    if not text:
        return None
    match = _NUMBER_TOKEN.search(text)
    if match is None:
        return None
    token = match.group(0).replace(",", "")
    try:
        number = float(token)
    except ValueError:
        return None
    if number.is_integer():
        return int(number)
    return number


class CreditConsumptionPage(ReportShell):
    """Credit Consumption. Screen 1 is the default; Screen 2 is the export page."""

    DASHBOARD_SEARCH_TERM = "צריכת אשראי"
    READY_VISUAL = "ממוצע הוצאות לקנייה בשגרה"
    SCREEN_1_TITLE = "תמ״צ צריכת אשראי"
    SCREEN_2_TITLE = "צריכת אשראי - ייצוא נתונים"
    TRENDS_CHART = "מגמת הוצאות"
    AUTHORITY_CHART = "הוצאות לפי רשות"
    ALERTS_CHART = "התרעות לפי תאריך"

    _PAGE_NAV_HE = "ניווט בין עמודים"
    _PAGE_NAV_EN = "Page navigation"
    _SHOW_TABLE = ("הצג כטבלה", "Show as a table")
    _BACK_TO_REPORT = ("חזרה לדוח", "Back to report")

    # Live-copied Power BI labels for this report's slicers and cards.
    _SLICER_DEFINITIONS = (
        SlicerDefinition(id="guidelines_area", role_name="אזור הנחיות", kind="dropdown"),
        SlicerDefinition(id="district", role_name="מחוז", kind="dropdown"),
        SlicerDefinition(id="sub_district", role_name="נפה", kind="dropdown"),
        # Period slicers are resolved at select time: PeriodName or תקופה.
        SlicerDefinition(id="time_range", role_name="תקופה", kind="dropdown"),
        SlicerDefinition(id="period", role_name="תקופה", kind="dropdown"),
        SlicerDefinition(id="sector", role_name="מגזר", kind="dropdown"),
        SlicerDefinition(id="purchase_nature", role_name="אופי רכישה", kind="dropdown"),
        SlicerDefinition(id="vitality_status", role_name="חיוניות", kind="dropdown"),
        SlicerDefinition(id="category", role_name="קטגוריה", kind="dropdown"),
        SlicerDefinition(id="index", role_name="מדד", kind="dropdown"),
        SlicerDefinition(id="authority", role_name="רשות", kind="dropdown"),
        SlicerDefinition(id="date", role_name="תאריך", kind="dropdown"),
        SlicerDefinition(id="day_of_week", role_name="יום בשבוע", kind="dropdown"),
    )

    _KPI_SPECS: tuple[tuple[tuple[str, ...], str, str], ...] = (
        (("num_population",), "אוכלוסייה", "number"),
        (
            ("average_purchase_expense_routine", "physical_purchase"),
            READY_VISUAL,
            "number",
        ),
        (
            ("average_purchase_expense_selected_range", "total"),
            "ממוצע הוצאות לקנייה בטווח שנבחר",
            "number",
        ),
        (
            ("average_purchase_expense_selected_range", "physical_purchase"),
            "ממוצע הוצאה לקנייה פיזית",
            "number",
        ),
        (
            ("average_purchase_expense_selected_range", "online_purchase"),
            "ממוצע הוצאה לקנייה מקוונת",
            "number",
        ),
        (
            ("average_change_percentage_vs_routine", "physical_purchase"),
            "שינוי ממוצע מול שגרה פיזית",
            "percent",
        ),
        (
            ("average_change_percentage_vs_routine", "online_purchase"),
            "שינוי ממוצע מול שגרה מקוונת",
            "percent",
        ),
    )

    _METRIC_NAMES = {
        "expense_amount": ("סכום הוצאות", "Expense amount"),
        "transactions_count": ("מספר עסקאות", "Transactions count"),
    }
    _TRENDS_TITLE = "סכום הוצאות לפי יום בשבוע"
    _EXPORT_HEADERS = {
        "transaction_date": ("תאריך עסקה", "תאריך", "Transaction date"),
        "authority_name": ("שם רשות", "רשות", "Authority"),
        "vitality_status": ("חיוניות", "Vitality"),
        "category": ("קטגוריה", "Category"),
        "sub_category": ("תת קטגוריה", "תת-קטגוריה", "Sub category"),
        "quantity": ("כמות", "Quantity"),
        "amount": ("סכום", "Amount"),
        "purchase_nature": ("אופי רכישה", "Purchase nature"),
    }

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.LOGIN_URL or settings.DASHBOARD_URL
        self.timeout = 120_000
        page.set_default_navigation_timeout(self.timeout)
        page.set_default_timeout(self.timeout)
        self.dashboard = page.frame_locator("main iframe")
        self._on_export_page = False
        self._active_metric = "expense_amount"
        self._active_visualization = "line"
        self._kpi = KPI(page=page, frame=self.dashboard, timeout_ms=self.timeout)
        self._slicer = Slicer(
            page=page,
            frame=self.dashboard,
            definitions=self._SLICER_DEFINITIONS,
            settle=self._slicer_settle,
            timeout_ms=self.timeout,
        )

    def _slicer_settle(self, kind: str, **_kwargs) -> bool:
        """Wait until the current screen's ready phrase is visible again."""
        if kind not in ("after_select", "after_clear"):
            return False
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)
        return True

    def _report_ready_locator(self):
        if self._on_export_page:
            return self._iframe_phrase_locator(self.SCREEN_2_TITLE)
        return self._iframe_phrase_locator(self.READY_VISUAL)

    def before_report_ready_check(self) -> None:
        self._close_info_popup(wait_ms=200)

    def after_navigate(self) -> None:
        self._on_export_page = False
        for _ in range(2):
            if not self._info_popup_visible(wait_ms=800):
                return
            self._close_info_popup(wait_ms=800)
            self.page.wait_for_timeout(400)

    def export_page_is_open(self) -> bool:
        """True when the Screen 2 export title is visible in the report iframe."""
        locator = self._iframe_phrase_locator(self.SCREEN_2_TITLE)
        try:
            return locator.is_visible(timeout=2_000)
        except Error:
            return False

    def open_export_page(self) -> None:
        """Open Screen 2 from the export nav item, not the first rail control.

        Several summary controls share the accessible name ניווט בין עמודים
        (the תמ״צ buttons come first). The click target is the control whose
        label, text, title, or aria-label is לייצוא נתונים, or the nav item
        that leads to the export title.
        """
        if self.export_page_is_open():
            self._on_export_page = True
            return
        frame = self._report_frame()
        target = self._find_export_nav(frame)
        if target is None:
            target = self._export_nav_locator()
            expect(target.first).to_be_visible(timeout=self.timeout)
            target = self._find_export_nav(frame) or target.first
        else:
            expect(target).to_be_visible(timeout=self.timeout)
        target.click(force=True)
        expect(self._iframe_phrase_locator(self.SCREEN_2_TITLE)).to_be_visible(
            timeout=self.timeout
        )
        self._on_export_page = True

    def _fold_label(self, raw: str) -> str:
        """Strip bidi marks and collapse whitespace. Gershayim fold to quotes."""
        text = raw or ""
        for mark in _BIDI_MARKS:
            text = text.replace(mark, "")
        text = text.replace("\u05f4", '"').replace("\u05f3", "'")
        return " ".join(text.split())

    def _control_labels(self, node: Locator) -> list[str]:
        """aria-label, title, and inner text for one control, in that order."""
        try:
            raw = node.evaluate(
                """(el) => [
                    el.getAttribute('aria-label') || '',
                    el.getAttribute('title') || '',
                    el.innerText || ''
                ]"""
            )
        except Error:
            return []
        labels: list[str] = []
        for value in raw or []:
            folded = self._fold_label(value or "")
            if folded:
                labels.append(folded)
        return labels

    def _labels_are_export_nav(self, labels: list[str]) -> bool:
        """True when one of this control's own names is the export page.

        A rail container whose text lists תמ״צ and לייצוא נתונים together is
        not the export item. Each name is checked on its own.
        """
        export_needles = (
            self._fold_label(_EXPORT_NAV_LABEL),
            self._fold_label(self.SCREEN_2_TITLE),
        )
        summary = self._fold_label(_SUMMARY_NAV_TOKEN)
        export_short = export_needles[0]
        for label in labels:
            if not any(needle in label for needle in export_needles):
                continue
            if summary in label and export_short in label:
                continue
            return True
        return False

    def _find_export_nav(self, frame) -> Locator | None:
        """Visible button, tab, link, option, or menu item for the export page."""
        for role in _EXPORT_NAV_ROLES:
            try:
                nodes = frame.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 80)
            except Error:
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    labels = self._control_labels(node)
                except Error:
                    continue
                if self._labels_are_export_nav(labels):
                    return node
        return None

    def _export_nav_locator(self) -> Locator:
        """Export-page control by label, text, title, or aria-label.

        This locator does not match a control named only ניווט בין עמודים.
        """
        frame = self._report_frame()
        label = _EXPORT_NAV_LABEL
        title = self.SCREEN_2_TITLE
        named = frame.get_by_role("button", name=label)
        for role in ("tab", "link", "option", "menuitem"):
            named = named.or_(frame.get_by_role(role, name=label))
        for role in ("button", "tab", "link", "option"):
            named = named.or_(frame.get_by_role(role, name=title))
        return (
            named.or_(frame.get_by_label(label, exact=False))
            .or_(frame.get_by_label(title, exact=False))
            .or_(frame.get_by_title(label, exact=False))
            .or_(frame.get_by_title(title, exact=False))
            .or_(frame.get_by_text(label, exact=True))
            .or_(frame.get_by_text(title, exact=True))
            .or_(
                frame.locator(
                    "[aria-label*='לייצוא נתונים'], [title*='לייצוא נתונים'], "
                    "[aria-label*='צריכת אשראי - ייצוא נתונים'], "
                    "[title*='צריכת אשראי - ייצוא נתונים']"
                )
            )
            .filter(visible=True)
        )

    def apply_filters(self, filters: dict[str, str]) -> None:
        """Apply YAML active_filters. Values of הכל are the default and are skipped."""
        for slicer_id, value in filters.items():
            if value is None or str(value).strip() == _DEFAULT_FILTER:
                continue
            if slicer_id in ("start_date", "end_date"):
                continue
            if slicer_id not in {item.id for item in self._SLICER_DEFINITIONS}:
                continue
            if slicer_id in _PERIOD_FILTER_IDS:
                self._select_period(str(value))
                continue
            self._slicer.select(slicer_id, str(value))
        start = filters.get("start_date")
        end = filters.get("end_date")
        if start and end:
            self._fill_input("תאריך התחלה", "Start date", str(start))
            self._fill_input("תאריך סיום", "End date", str(end))
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)

    def _period_name_locator(self, name: str, *, kind: str) -> Locator:
        """Combobox or label for one period accessible name."""
        frame = self.dashboard
        if kind == "combobox":
            return frame.get_by_role("combobox", name=name, exact=True)
        return frame.get_by_label(name, exact=True)

    def _visible_period_control(self) -> Locator | None:
        """Visible period slicer named PeriodName, else the one named תקופה."""
        for kind in ("combobox", "label"):
            for name in _PERIOD_ROLE_NAMES:
                candidate = self._period_name_locator(name, kind=kind).filter(
                    visible=True
                )
                try:
                    if candidate.count() > 0:
                        return candidate.first
                except Error:
                    continue
        return None

    def _period_dropdown(self) -> Locator:
        """Union of PeriodName and תקופה comboboxes and labels."""
        locator = None
        for kind in ("combobox", "label"):
            for name in _PERIOD_ROLE_NAMES:
                candidate = self._period_name_locator(name, kind=kind)
                locator = candidate if locator is None else locator.or_(candidate)
        return locator.filter(visible=True)

    def _silence_visual_header(self, control: Locator) -> None:
        """Keep the visual header from taking the click meant for the dropdown."""
        try:
            control.evaluate(
                """(el) => {
                    let node = el;
                    for (let depth = 0; depth < 10 && node; depth += 1) {
                        node.querySelectorAll('[role="toolbar"]').forEach((bar) => {
                            bar.style.pointerEvents = 'none';
                        });
                        node = node.parentElement;
                    }
                }"""
            )
        except Error:
            pass

    def _click_period_control(self, control: Locator) -> None:
        """Click the dropdown arrow inside the PeriodName or תקופה combobox."""
        control.scroll_into_view_if_needed()
        self._silence_visual_header(control)
        chevron = control.locator("i.dropdown-chevron")
        try:
            if chevron.count() > 0 and chevron.first.is_visible(timeout=500):
                chevron.first.click(force=True)
                return
        except Error:
            pass
        control.click(force=True)

    def _period_popup(self, control: Locator) -> Locator | None:
        """Popup named by the combobox aria-controls id, once the list is open."""
        try:
            popup_id = control.get_attribute("aria-controls") or ""
        except Error:
            popup_id = ""
        if not popup_id:
            return None
        return self.dashboard.locator(f"#{popup_id}")

    def _period_expanded(self, control: Locator) -> bool:
        try:
            return (control.get_attribute("aria-expanded") or "").lower() == "true"
        except Error:
            return False

    def _period_restatement(self, control: Locator) -> str:
        try:
            text = control.locator(".slicer-restatement").inner_text(timeout=1_000)
        except Error:
            text = ""
        return self._fold_label(text)

    def _open_period_menu(self, control: Locator) -> Locator:
        """Open the period list once. A second click on the arrow closes it."""
        if not self._period_expanded(control):
            self._click_period_control(control)
        popup = self._period_popup(control)
        if popup is None:
            raise AssertionError("Period combobox has no dropdown popup")
        expect(popup).to_be_visible(timeout=self.timeout)
        return popup

    def _close_period_menu(self, control: Locator) -> None:
        """Close the list from the combobox. Page Escape does not reach it."""
        self._restore_visual_header(control)
        if self._period_expanded(control):
            self._click_period_control(control)
        try:
            control.press("Escape")
        except Error:
            pass

    def _restore_visual_header(self, control: Locator) -> None:
        """Undo the pointer-events block used while opening the dropdown."""
        try:
            control.evaluate(
                """(el) => {
                    let node = el;
                    for (let depth = 0; depth < 10 && node; depth += 1) {
                        node.querySelectorAll('[role="toolbar"]').forEach((bar) => {
                            bar.style.pointerEvents = '';
                        });
                        node = node.parentElement;
                    }
                }"""
            )
        except Error:
            pass

    def _option_title(self, option: Locator) -> str:
        try:
            title = option.get_attribute("title") or ""
            if not title:
                title = option.inner_text(timeout=500)
        except Error:
            title = ""
        return self._fold_label(title)

    def _option_checked(self, option: Locator) -> bool:
        """Checked state is on the row or on the checkbox inside it."""
        try:
            if (option.get_attribute("aria-checked") or "").lower() == "true":
                return True
            return option.locator("[aria-checked='true']").count() > 0
        except Error:
            return False

    def _click_option(self, option: Locator) -> None:
        checkbox = option.locator(".slicerCheckbox")
        try:
            if checkbox.count() > 0 and checkbox.first.is_visible(timeout=500):
                checkbox.first.click(force=True)
                return
        except Error:
            pass
        option.click(force=True)

    def _clear_period_visual(self, control: Locator) -> None:
        """Clear this slicer's header button before choosing one period."""
        self._restore_visual_header(control)
        try:
            control.scroll_into_view_if_needed()
            control.hover()
        except Error:
            pass
        try:
            found = control.evaluate(
                """(el) => {
                    let node = el;
                    for (let depth = 0; depth < 12 && node; depth += 1) {
                        const button = [...node.querySelectorAll('button')].find((item) => {
                            const name = (
                                item.getAttribute('aria-label')
                                || item.getAttribute('title')
                                || item.innerText
                                || ''
                            );
                            return name.includes('נקה בחירות');
                        });
                        if (button) {
                            button.setAttribute('data-period-clear', '1');
                            return true;
                        }
                        node = node.parentElement;
                    }
                    return false;
                }"""
            )
        except Error:
            found = False
        if not found:
            return
        button = self.dashboard.locator("[data-period-clear='1']")
        try:
            button.first.click(force=True)
        except Error:
            return

    def _uncheck_other_periods(self, popup: Locator, value: str) -> None:
        """Uncheck every visible period row other than ``value``.

        The dropdown is multi-select. The checked flag lives on the inner
        checkbox, so a row whose container has no aria-checked still counts.
        """
        folded = self._fold_label(value)
        for _ in range(8):
            options = popup.locator(".slicerItemContainer[role='option']")
            try:
                count = min(options.count(), 20)
            except Error:
                return
            pending: Locator | None = None
            for index in range(count):
                option = options.nth(index)
                title = self._option_title(option)
                if not title or title == folded or title.startswith("בחר"):
                    continue
                if self._option_checked(option):
                    pending = option
                    break
            if pending is None:
                return
            self._click_option(pending)

    def _period_row(self, popup: Locator, value: str) -> Locator:
        return popup.locator(f".slicerItemContainer[title='{value}']")

    def _period_shows(self, dropdown: Locator, value: str) -> bool:
        return self._period_restatement(dropdown) == self._fold_label(value)

    def _select_period(self, value: str) -> None:
        """Select one period on the slicer named PeriodName or תקופה.

        The open list is virtualized, so the row is reached through the
        popup search box. A different checked row is cleared first.
        """
        dropdown = self._period_dropdown()
        expect(dropdown.first).to_be_visible(timeout=self.timeout)
        control = self._visible_period_control() or dropdown.first
        if not self._period_shows(control, value):
            self._slicer_settle("before_select")
            self._clear_period_visual(control)
            popup = self._open_period_menu(control)
            self._uncheck_other_periods(popup, value)
            if not self._period_expanded(control):
                popup = self._open_period_menu(control)
            search = popup.locator("input.searchInput")
            expect(search).to_be_visible(timeout=self.timeout)
            search.click()
            search.fill("")
            search.press_sequentially(value, delay=40)
            row = self._period_row(popup, value).or_(
                popup.locator(".slicerItemContainer").filter(has_text=value)
            )
            try:
                expect(row.first).to_be_visible(timeout=8_000)
            except AssertionError:
                titles = popup.locator(".slicerItemContainer").evaluate_all(
                    "els => els.map((el) => el.getAttribute('title'))"
                )
                raise AssertionError(
                    f"Period {value!r} was not in the open list. visible={titles}"
                ) from None
            if not self._option_checked(row.first):
                self._click_option(row.first)
            self._close_period_menu(control)
            self._slicer_settle("after_select")
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if self._period_shows(control, value):
                    break
                self.page.wait_for_timeout(300)
            if not self._period_shows(control, value):
                actual = self._period_restatement(control)
                raise AssertionError(
                    f"Period restatement is {actual!r}, expected {value!r}"
                )
        report = get_current_report()
        if report is not None:
            report.log_filter("תקופה", value)

    def _fill_input(self, hebrew: str, english: str, value: str) -> None:
        """Fill a date field through a bilingual aria-label prefix."""
        frame = self._report_frame()
        field = frame.locator(f"input[aria-label^='{hebrew}']").or_(
            frame.locator(f"input[aria-label^='{english}']")
        ).first
        try:
            if not field.is_visible(timeout=1_000):
                return
        except Error:
            return
        self._dismiss_overlay()
        expect(field).to_be_visible(timeout=self.timeout)
        field.click(force=True)
        field.fill(value)
        field.press("Enter")
        self._dismiss_overlay()

    def _dismiss_overlay(self) -> None:
        """Close a leftover menu or date-picker backdrop."""
        try:
            self.page.keyboard.press("Escape")
        except Error:
            pass
        backdrop = self._report_frame().locator(".cdk-overlay-backdrop-showing")
        try:
            if backdrop.count() > 0:
                backdrop.first.click()
        except Error:
            pass

    def read_kpi_metrics(self) -> dict[str, Any]:
        """Nested KPI values matching golden kpi_metrics. Missing cards are omitted."""
        result: dict[str, Any] = {}
        for path, title, kind in self._KPI_SPECS:
            value = self._read_kpi_card(title, kind)
            if value is None:
                continue
            cursor = result
            for key in path[:-1]:
                cursor = cursor.setdefault(key, {})
            cursor[path[-1]] = value
        return result

    def _read_kpi_card(self, title: str, kind: str) -> int | float | str | None:
        """Read one card. None when the title is not visible."""
        card = self._kpi.card(title)
        try:
            if card.count() == 0 or not card.is_visible(timeout=1_500):
                return None
        except Error:
            return None
        try:
            if kind == "percent":
                raw = self._kpi.read_text(title) or ""
                text = _plain_cell(raw)
                if "%" not in text:
                    number = self._kpi.value(title)
                    return f"{number}%" if number else None
                match = re.search(r"-?\d+(?:\.\d+)?%", text.replace(",", ""))
                return match.group(0) if match else text
            return self._kpi.number(title)
        except (Error, ValueError, AssertionError):
            return None

    def set_metric(self, kind: str) -> None:
        """Select expense amount or transactions count on the Screen 1 toggle."""
        names = self._METRIC_NAMES[kind]
        self._click_bilingual(*names)
        self._active_metric = kind
        self.page.wait_for_timeout(400)

    def set_visualization(self, kind: str) -> None:
        """Select line or bar for the Screen 1 trends visual."""
        self._click_chart_type(kind)
        self._active_visualization = kind
        self.page.wait_for_timeout(400)

    def _click_chart_type(self, kind: str) -> None:
        """Click the line or bar bookmark on the trends visual title row.

        Those controls are image bookmarks in the report frame. The clickable
        node is a link named ``סימניה . לחץ כאן כדי מעקב`` inside a
        ``visualContainerGroup``. It has no accessible name ``גרף קו`` or
        ``גרף עמודות``. On the title row of ``סכום הוצאות לפי יום בשבוע``
        the right-hand group is the line chart and the group beside it is
        the bar chart.
        """
        if kind not in ("line", "bar"):
            raise KeyError(kind)
        frame = self._report_frame()
        title = (
            frame.locator("h3.preTextWithEllipsis")
            .filter(has_text=self._TRENDS_TITLE)
            .filter(visible=True)
        )
        expect(title).to_have_count(1, timeout=self.timeout)
        title_box = title.bounding_box()
        if title_box is None:
            raise AssertionError(f"{self._TRENDS_TITLE!r} title has no box")
        groups = frame.locator(
            ".visualContainerGroup:has([role='link'][aria-label^='סימניה'])"
        )
        hits: list[tuple[float, Locator]] = []
        try:
            count = groups.count()
        except Error:
            count = 0
        for index in range(count):
            group = groups.nth(index)
            try:
                box = group.bounding_box()
            except Error:
                box = None
            if box is None or not self._on_trends_title_row(title_box, box):
                continue
            hits.append((box["x"], group))
        hits.sort(key=lambda item: item[0])
        if len(hits) < 2:
            raise AssertionError(
                f"{self._TRENDS_TITLE!r} title row has {len(hits)} chart bookmarks"
            )
        chosen = hits[-1][1] if kind == "line" else hits[-2][1]
        link = chosen.locator(
            "[role='link'][aria-label^='סימניה']:has(img)"
        )
        expect(link).to_have_count(1, timeout=self.timeout)
        link.click(force=True)

    def _on_trends_title_row(self, title_box: dict, group_box: dict) -> bool:
        """True when a bookmark group sits on the trends visual title row."""
        if group_box["width"] > 120 or group_box["height"] > 80:
            return False
        on_row = (
            title_box["y"] - 16
            <= group_box["y"]
            <= title_box["y"] + title_box["height"] + 20
        )
        in_span = (
            title_box["x"] - 8
            <= group_box["x"]
            <= title_box["x"] + title_box["width"] + 8
        )
        return on_row and in_span

    def _click_bilingual(self, hebrew: str, english: str) -> None:
        """Click a button, tab, or labeled control under either language."""
        frame = self._report_frame()
        control = (
            frame.get_by_role("button", name=hebrew)
            .or_(frame.get_by_role("tab", name=hebrew))
            .or_(frame.get_by_label(hebrew, exact=False))
            .or_(frame.get_by_text(hebrew, exact=True))
            .or_(frame.get_by_role("button", name=english))
            .or_(frame.get_by_role("tab", name=english))
            .or_(frame.get_by_label(english, exact=False))
            .or_(frame.get_by_text(english, exact=True))
        )
        visible = control.filter(visible=True)
        expect(visible.first).to_be_visible(timeout=self.timeout)
        visible.first.click(force=True)

    def read_daily_trends(self) -> list[dict[str, Any]]:
        """Rows from the active trends chart via Show as a table."""
        rows = self._show_as_table_rows(self.TRENDS_CHART)
        if not rows:
            return []
        use_list = (
            self._active_metric == "transactions_count"
            and self._active_visualization == "bar"
        )
        parsed: list[dict[str, Any]] = []
        for row in rows:
            item = self._trend_row(row, use_list=use_list)
            if item is not None:
                parsed.append(item)
        return parsed

    def read_expenses_by_authority(self) -> list[dict[str, Any]]:
        """Authority name and amount in millions from Show as a table."""
        rows = self._show_as_table_rows(self.AUTHORITY_CHART)
        result: list[dict[str, Any]] = []
        for row in rows:
            authority = None
            amount = None
            for key, value in row.items():
                if _parse_number(value) is not None and amount is None:
                    amount = _parse_number(value)
                elif _plain_cell(value) and _parse_number(value) is None:
                    authority = _plain_cell(value)
            if authority and amount is not None:
                result.append({"authority": authority, "amount": amount})
        return result

    def read_daily_alerts(self) -> list[dict[str, Any]]:
        """Optional daily-alert series. Empty when the visual is not readable."""
        rows = self._show_as_table_rows(self.ALERTS_CHART)
        result: list[dict[str, Any]] = []
        for row in rows:
            date = self._row_date(row)
            day = self._row_day(row)
            count = None
            for value in row.values():
                number = _parse_number(value)
                if number is not None and _DATE_TOKEN.search(_plain_cell(value)) is None:
                    count = int(number) if isinstance(number, int) else number
            if date and count is not None:
                item: dict[str, Any] = {"date": date, "alerts_count": count}
                if day:
                    item["day"] = day
                result.append(item)
        return result

    def read_export_table(self) -> list[dict[str, Any]]:
        """Screen 2 matrix rows mapped to export_table_data keys."""
        rows = self._visible_table_rows()
        if not rows:
            return []
        mapped: list[dict[str, Any]] = []
        for row in rows:
            item: dict[str, Any] = {}
            for yaml_key, aliases in self._EXPORT_HEADERS.items():
                raw = self._cell_by_aliases(row, aliases)
                if raw is None:
                    continue
                if yaml_key == "quantity":
                    number = _parse_number(raw)
                    if number is None:
                        continue
                    item[yaml_key] = int(number)
                elif yaml_key == "amount":
                    item[yaml_key] = _plain_cell(raw)
                else:
                    item[yaml_key] = _plain_cell(raw)
            if item:
                mapped.append(item)
        return mapped

    def _cell_by_aliases(self, row: dict[str, str], aliases: tuple[str, ...]) -> str | None:
        """Return the first cell whose header matches an alias."""
        for header, value in row.items():
            cleaned = _plain_cell(header)
            for alias in aliases:
                if cleaned == alias or alias in cleaned:
                    return value
        return None

    def _trend_row(self, row: dict[str, str], *, use_list: bool) -> dict[str, Any] | None:
        """Turn one table row into a daily-trend record."""
        date = self._row_date(row)
        if not date:
            return None
        day = self._row_day(row)
        numbers: list[int | float] = []
        for key, value in row.items():
            cleaned = _plain_cell(value)
            if _DATE_TOKEN.fullmatch(cleaned) or cleaned in _WEEKDAYS:
                continue
            if key and _plain_cell(key) in _WEEKDAYS:
                continue
            number = _parse_number(value)
            if number is not None:
                numbers.append(number)
        if not numbers:
            return None
        item: dict[str, Any] = {"date": date}
        if day:
            item["day"] = day
        if use_list:
            item["values"] = numbers
        else:
            item["value"] = numbers[0]
        return item

    def _row_date(self, row: dict[str, str]) -> str | None:
        for value in row.values():
            match = _DATE_TOKEN.search(_plain_cell(value))
            if match:
                return match.group(0)
        return None

    def _row_day(self, row: dict[str, str]) -> str | None:
        for value in row.values():
            cleaned = _plain_cell(value)
            if cleaned in _WEEKDAYS:
                return cleaned
        return None

    def _show_as_table_rows(self, title: str) -> list[dict[str, str]]:
        """Right-click a visual, open Show as a table, read rows, leave the table."""
        self._dismiss_overlay()
        try:
            container = self._visual_container(title)
            container.click(button="right")
            self._click_show_as_table(title)
        except (AssertionError, Error):
            self._dismiss_overlay()
            return []
        opened = False
        try:
            rows = self._visible_table_rows()
            opened = True
            return rows
        except (AssertionError, Error):
            return []
        finally:
            if opened:
                try:
                    self._leave_visual_table(title)
                except (AssertionError, Error):
                    self._dismiss_overlay()

    def _visual_container(self, title: str) -> Locator:
        """Nearest visual host that contains this title."""
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        if visible.count() == 0:
            named = frame.get_by_role("group", name=title, exact=False).filter(
                visible=True
            )
            if named.count() == 0:
                raise AssertionError(f"Chart {title!r} has no visual container")
            title_node = named.first
        else:
            title_node = visible.first
        ancestor = (
            "ancestor::*[contains(@class,'visualContainer')"
            " or contains(@class,'visual-container')][1]"
        )
        node = title_node.locator(f"xpath={ancestor}")
        if node.count() > 0:
            return node
        return title_node

    def _click_show_as_table(self, title: str) -> None:
        """Click the bilingual menu item that opens a visual as a table."""
        deadline = time.monotonic() + self.timeout / 1000
        while time.monotonic() < deadline:
            for root in (self._report_frame(), self.page):
                for label in self._SHOW_TABLE:
                    remaining_ms = int((deadline - time.monotonic()) * 1000)
                    if remaining_ms <= 0:
                        break
                    item = root.get_by_role("menuitem", name=label, exact=True).filter(
                        visible=True
                    )
                    try:
                        item.first.wait_for(
                            state="visible", timeout=min(500, remaining_ms)
                        )
                    except PlaywrightTimeoutError:
                        continue
                    item.first.click()
                    return
        raise AssertionError(f"Chart {title!r} has no show-as-table menu item")

    def _leave_visual_table(self, title: str) -> None:
        """Close the data table so the named visual is on the canvas again."""
        button = None
        for root in (self._report_frame(), self.page):
            for name in self._BACK_TO_REPORT:
                candidate = root.get_by_role("button", name=name, exact=True).filter(
                    visible=True
                )
                try:
                    if candidate.count() > 0:
                        button = candidate.first
                        break
                except Error:
                    continue
            if button is not None:
                break
        if button is None:
            raise AssertionError(f"Chart {title!r} data table has no back button")
        button.click()
        visible = self._report_frame().get_by_text(title).filter(visible=True)
        expect(visible.first).to_be_visible(timeout=self.timeout)

    def _visible_table_rows(self) -> list[dict[str, str]]:
        """Map each visible grid/table data row to header → cell text."""
        frame = self._report_frame()
        deadline = time.monotonic() + min(self.timeout, 20_000) / 1000
        table = None
        while time.monotonic() < deadline:
            for role in ("grid", "table"):
                tables = frame.get_by_role(role)
                try:
                    tables.first.wait_for(state="visible", timeout=500)
                except PlaywrightTimeoutError:
                    continue
                try:
                    count = tables.count()
                except Error:
                    continue
                for index in range(count):
                    candidate = tables.nth(index)
                    try:
                        if candidate.is_visible():
                            table = candidate
                    except Error:
                        continue
            if table is not None:
                break
            self.page.wait_for_timeout(200)
        if table is None:
            return []
        try:
            headers = [
                _plain_cell(text)
                for text in table.get_by_role("columnheader").evaluate_all(
                    "nodes => nodes.map(node => (node.textContent || '').trim())"
                )
            ]
        except Error:
            headers = []
        rows: list[dict[str, str]] = []
        seen: set[tuple[str, ...]] = set()
        body = table.get_by_role("row")
        try:
            count = body.count()
        except Error:
            return []
        for index in range(count):
            row = body.nth(index)
            try:
                if not row.is_visible():
                    continue
                cells = [
                    _plain_cell(text)
                    for text in row.get_by_role("gridcell").or_(
                        row.get_by_role("cell")
                    ).evaluate_all(
                        "nodes => nodes.map(node => (node.textContent || '').trim())"
                    )
                ]
            except Error:
                continue
            if not cells:
                continue
            if headers and cells == headers:
                continue
            if any(cell.startswith('סה"כ') or cell == 'סה"כ' for cell in cells):
                continue
            key = tuple(cells)
            if key in seen:
                continue
            seen.add(key)
            if headers and len(headers) == len(cells):
                rows.append(dict(zip(headers, cells)))
            else:
                rows.append({str(i): cell for i, cell in enumerate(cells)})
        return rows

    def _close_info_popup(self, wait_ms: int = 400) -> None:
        """Force-click the overlay X visual; no-op when the popup is absent.

        The Credit Consumption "דף מידע" overlay is a Power BI visual, not a
        HTML dialog — Escape does not dismiss it. The close control is an
        unlabeled shape/image (two crossing lines) in the top-left of the
        modal (RTL). ``force=True`` bypasses overlay hit-testing.
        """
        marker = self._info_popup_marker(wait_ms)
        if marker is None:
            return

        print("\n[popup] Info overlay visible — force-clicking close X in iframe\n")

        for close in (self._info_popup_close_locator(), self._sandbox_close_locator()):
            try:
                if close.count() > 0 and close.first.is_visible(timeout=400):
                    close.first.click(force=True, timeout=1500)
                    if not self._info_popup_visible(wait_ms=250):
                        return
            except Exception:
                continue

        if self._click_overlay_close_visual(marker):
            if not self._info_popup_visible(wait_ms=250):
                return

        self._click_info_overlay_close_shape(marker)

    def _info_popup_visible(self, wait_ms: int = 250) -> bool:
        return self._info_popup_marker(wait_ms) is not None

    def _info_popup_marker(self, wait_ms: int = 250):
        """Return a visible locator for the overlay title/body, else None."""
        for phrase in ("דף מידע", "מושגים חשובים"):
            loc = self._iframe_phrase_locator(phrase)
            try:
                if loc.is_visible(timeout=wait_ms):
                    return loc
            except Exception:
                continue
        try:
            page_title = self.page.get_by_text("דף מידע", exact=False).first
            if page_title.is_visible(timeout=wait_ms):
                return page_title
        except Exception:
            pass
        return None

    def _info_popup_close_locator(self):
        frame = self._report_frame()
        return (
            frame.get_by_role("button", name=_POPUP_CLOSE_NAME)
            .or_(frame.get_by_label(_POPUP_CLOSE_NAME))
            .or_(
                frame.locator(
                    "[aria-label*='Close' i], [aria-label*='סגור'], "
                    "[title*='Close' i], [title*='סגור'], "
                    "[aria-label*='Dismiss' i], [title*='Dismiss' i]"
                )
            )
            .or_(frame.get_by_text("✕", exact=True))
            .or_(frame.get_by_text("×", exact=True))
            .or_(frame.get_by_text("X", exact=True))
            .first
        )

    def _sandbox_close_locator(self):
        sandbox = self._report_frame().frame_locator("iframe.visual-sandbox")
        return (
            sandbox.get_by_role("button", name=_POPUP_CLOSE_NAME)
            .or_(sandbox.get_by_label(_POPUP_CLOSE_NAME))
            .or_(sandbox.get_by_text("✕", exact=True))
            .or_(sandbox.get_by_text("×", exact=True))
            .or_(sandbox.get_by_text("X", exact=True))
            .first
        )

    def _iter_visual_boxes(self):
        """Visible iframe visuals/images/shapes with viewport bounding boxes."""
        frame = self._report_frame()
        scopes = [
            frame.locator(_CLOSE_VISUAL_SELECTOR),
            frame.locator(_VISUAL_CONTAINER),
            frame.locator("img, svg"),
        ]
        seen: set[tuple[int, int, int, int]] = set()
        for candidates in scopes:
            try:
                n = min(candidates.count(), 50)
            except Exception:
                continue
            for i in range(n):
                el = candidates.nth(i)
                try:
                    if not el.is_visible(timeout=120):
                        continue
                    box = el.bounding_box()
                except Exception:
                    continue
                if box is None or box["x"] < 0 or box["y"] < 0:
                    continue
                key = (
                    round(box["x"]),
                    round(box["y"]),
                    round(box["width"]),
                    round(box["height"]),
                )
                if key in seen:
                    continue
                seen.add(key)
                yield el, box

    def _click_overlay_close_visual(self, marker) -> bool:
        """Force-click the small X visual in the overlay header (RTL, top-left)."""
        try:
            title_box = marker.bounding_box(timeout=400)
        except Exception:
            title_box = None
        if title_box is None:
            return False

        print(
            "\n[popup] marker box "
            f"x={title_box['x']:.0f} y={title_box['y']:.0f} "
            f"{title_box['width']:.0f}x{title_box['height']:.0f}\n"
        )

        modal = self._overlay_box_from_marker(marker)
        hits: list[tuple[float, object, dict]] = []
        for el, box in self._iter_visual_boxes():
            if not (8 <= box["width"] <= 120 and 8 <= box["height"] <= 120):
                continue
            same_row = (title_box["y"] - 56) <= box["y"] <= (
                title_box["y"] + title_box["height"] + 40
            )
            left_of_title = (box["x"] + box["width"] / 2) < title_box["x"]
            in_modal_corner = False
            if modal is not None:
                in_modal_corner = (
                    modal["x"] - 8 <= box["x"] <= modal["x"] + min(140.0, modal["width"] * 0.25)
                    and modal["y"] - 8 <= box["y"] <= modal["y"] + 90
                )
            if not ((same_row and left_of_title) or in_modal_corner):
                continue
            hits.append((box["x"], el, box))

        hits.sort(key=lambda item: item[0])
        for _x, el, box in hits:
            try:
                el.click(force=True, timeout=1500)
                self.page.mouse.click(
                    box["x"] + box["width"] / 2,
                    box["y"] + box["height"] / 2,
                )
                print(
                    "\n[popup] force-clicked close visual "
                    f"{box['width']:.0f}x{box['height']:.0f} "
                    f"at ({box['x']:.0f},{box['y']:.0f})\n"
                )
                if not self._info_popup_visible(wait_ms=250):
                    return True
            except Exception:
                continue
        return False

    def _overlay_box_from_marker(self, marker):
        """Smallest modal-sized container that still contains the overlay title."""
        viewport = self.page.viewport_size or {"width": 1920, "height": 1080}
        try:
            title_box = marker.bounding_box(timeout=400)
        except Exception:
            title_box = None
        if title_box is None:
            return None

        cx = title_box["x"] + title_box["width"] / 2
        cy = title_box["y"] + title_box["height"] / 2
        best = None
        best_area = float("inf")
        for _el, box in self._iter_visual_boxes():
            if box["width"] < 400 or box["height"] < 220:
                continue
            if box["width"] > viewport["width"] * 0.92:
                continue
            if box["height"] > viewport["height"] * 0.88:
                continue
            if not (
                box["x"] <= cx <= box["x"] + box["width"]
                and box["y"] <= cy <= box["y"] + box["height"]
            ):
                continue
            area = box["width"] * box["height"]
            if area < best_area:
                best_area = area
                best = box
        return best

    def _click_info_overlay_close_shape(self, marker) -> None:
        """Mouse-click the top-left of the white modal so the X is the topmost hit."""
        box = self._overlay_box_from_marker(marker)
        if box is None:
            try:
                title = marker.bounding_box(timeout=400)
            except Exception:
                return
            if title is None:
                return
            # RTL header: X is left of the title, same row — estimate if no modal host.
            box = {
                "x": max(0.0, title["x"] - 420),
                "y": max(0.0, title["y"] - 24),
                "width": 80,
                "height": 80,
            }
        print(
            "\n[popup] modal box "
            f"x={box['x']:.0f} y={box['y']:.0f} "
            f"{box['width']:.0f}x{box['height']:.0f}\n"
        )
        self._click_topmost_at(box["x"] + 22, box["y"] + 22)
        if not self._info_popup_visible(wait_ms=200):
            return
        for dx, dy in ((18, 18), (28, 18), (18, 28), (40, 22), (22, 40)):
            self.page.mouse.click(box["x"] + dx, box["y"] + dy)
            if not self._info_popup_visible(wait_ms=200):
                print(f"\n[popup] mouse-clicked modal X at offset ({dx},{dy})\n")
                return
        print("\n[popup] mouse-clicked modal top-left; overlay still open\n")

    def _click_topmost_at(self, viewport_x: float, viewport_y: float) -> None:
        """Click whichever iframe node is painted at the modal X (not a covered host)."""
        try:
            iframe_box = self._dashboard_iframe().bounding_box()
            frame = self._dashboard_iframe().content_frame
        except Exception:
            return
        if iframe_box is None or frame is None:
            return
        rel_x = viewport_x - iframe_box["x"]
        rel_y = viewport_y - iframe_box["y"]
        try:
            hit = frame.evaluate(
                """([x, y]) => {
                    const el = document.elementFromPoint(x, y);
                    if (!el) return null;
                    el.dispatchEvent(new PointerEvent('pointerdown', {
                        bubbles: true, cancelable: true, view: window,
                        clientX: x, clientY: y
                    }));
                    el.dispatchEvent(new PointerEvent('pointerup', {
                        bubbles: true, cancelable: true, view: window,
                        clientX: x, clientY: y
                    }));
                    el.dispatchEvent(new MouseEvent('click', {
                        bubbles: true, cancelable: true, view: window,
                        clientX: x, clientY: y
                    }));
                    return (el.tagName || '') + ' ' + (el.className || '');
                }""",
                [rel_x, rel_y],
            )
            print(f"\n[popup] elementFromPoint click → {hit!r}\n")
        except Exception as exc:
            print(f"\n[popup] elementFromPoint click skipped: {exc}\n")
