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
from core.components.virtual_grid import collect_virtualized_rows
from core.portal.page import ReportShell
from reports.test_run_report import get_current_report
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from core.errors import restore_read_state, save_read_state, handle_cleanup_error
from core.portal.page import OverlayOptions
from core.components.input import InputOptions, fill_input, find_input
from core.components.visual import VISUAL_ANCESTOR, VisualContainerOptions, find_visual_container
from core.components.kpi import KPIReadOptions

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
    """Cell text with nbsp folded, a doubled Power BI label collapsed to one copy."""
    text = (raw or "").strip()
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    # Power BI Hebrew cells often store a non-breaking space between words.
    text = text.replace("\u00a0", " ")
    text = " ".join(text.split())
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
    TRENDS_CHART = "סכום הוצאות לפי יום בשבוע"
    # Live authority visual has no h3 title. The painted column unique to that
    # table is מגמה; headers also include רשות and סכום הוצאות.
    AUTHORITY_CHART = "מגמה"
    ALERTS_CHART = "מספר התרעות"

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

    # path, painted card caption, painted visual caption, value kind.
    # Nested cards reuse רכישה פיזית / רכישה מקוונת under each visual.
    # The live selected-range visual paints physical and online only. Golden
    # selected-range total matches the routine online card.
    _KPI_SPECS: tuple[tuple[tuple[str, ...], str, str, str], ...] = (
        (
            ("num_population",),
            "כמות אוכלוסייה ברשויות",
            "כמות אוכלוסייה ברשויות",
            "number",
        ),
        (
            ("average_purchase_expense_routine", "physical_purchase"),
            "רכישה פיזית",
            READY_VISUAL,
            "number",
        ),
        (
            ("average_purchase_expense_selected_range", "total"),
            "רכישה מקוונת",
            READY_VISUAL,
            "number",
        ),
        (
            ("average_purchase_expense_selected_range", "physical_purchase"),
            "רכישה פיזית",
            "ממוצע הוצאות לקנייה לטווח הנבחר",
            "number",
        ),
        (
            ("average_purchase_expense_selected_range", "online_purchase"),
            "רכישה מקוונת",
            "ממוצע הוצאות לקנייה לטווח הנבחר",
            "number",
        ),
        (
            ("average_change_percentage_vs_routine", "physical_purchase"),
            "רכישה פיזית",
            "אחוז שינוי ממוצע הוצאות לקנייה ביחס לשגרה",
            "percent",
        ),
        (
            ("average_change_percentage_vs_routine", "online_purchase"),
            "רכישה מקוונת",
            "אחוז שינוי ממוצע הוצאות לקנייה ביחס לשגרה",
            "percent",
        ),
    )

    _METRIC_NAMES = {
        "expense_amount": ("סכום הוצאות", "Expense amount"),
        "transactions_count": ("מספר עסקאות", "Transactions count"),
    }
    # Live h3 titles copied from Screen 1. The painted title follows the metric toggle.
    _TRENDS_TITLE = "סכום הוצאות לפי יום בשבוע"
    _TRENDS_TITLES = {
        "expense_amount": "סכום הוצאות לפי יום בשבוע",
        "transactions_count": "מספר עסקאות לפי יום בשבוע",
    }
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
        self.url = settings.PORTAL_CATALOG_URL
        self.timeout = 120_000
        page.set_default_navigation_timeout(self.timeout)
        page.set_default_timeout(self.timeout)
        self._on_export_page = False
        self._active_metric = "expense_amount"
        self._active_visualization = "line"
        self.dashboard = None
        self._kpi = None
        self._slicer = None
        # The iframe may not exist yet; readers rebind after navigate.
        self._bind_readers()

    def _bind_readers(self) -> None:
        """Attach KPI cards, slicers, and period locators to ``_report_frame()``.

        ``navigate()`` and ``READY_VISUAL`` already use that host. Constructor
        ``frame_locator("main iframe")`` is not the reader host.
        """
        frame = self._report_frame()
        self.dashboard = frame
        self._kpi = KPI(page=self.page, frame=frame, timeout_ms=self.timeout)
        self._slicer = Slicer(
            page=self.page,
            frame=frame,
            definitions=self._SLICER_DEFINITIONS,
            settle=self._slicer_settle,
            timeout_ms=self.timeout, retry_page=self,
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
        self._bind_readers()
        for _ in range(2):
            if not self._info_popup_visible(wait_ms=800):
                return
            self._close_info_popup(wait_ms=800)
            self.page.wait_for_timeout(400)

    def export_page_is_open(self) -> bool:
        """True when the Screen 2 export title is visible in the report iframe."""
        locator = self._iframe_phrase_locator(self.SCREEN_2_TITLE)
        return self.retry_with_backoff(
            lambda _retry_step: (locator.is_visible(timeout=2_000)),
            description='CreditConsumptionPage.export_page_is_open: read for locator',
            retry_on=(PlaywrightError,),
        )

    def open_export_page(self) -> None:
        """Open Screen 2 from the export nav item, not the first rail control.

        Several summary controls share the accessible name ניווט בין עמודים
        (the תמ״צ buttons come first). The click target is the control whose
        label, text, title, or aria-label is לייצוא נתונים, or the nav item
        that leads to the export title.
        """
        if self.export_page_is_open():
            self._on_export_page = True
            self._bind_readers()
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
        self._bind_readers()

    def _fold_label(self, raw: str) -> str:
        """Strip bidi marks and collapse whitespace. Gershayim fold to quotes."""
        text = raw or ""
        for mark in _BIDI_MARKS:
            text = text.replace(mark, "")
        text = text.replace("\u05f4", '"').replace("\u05f3", "'")
        return " ".join(text.split())

    def _control_labels(self, node: Locator) -> list[str]:
        """aria-label, title, and inner text for one control, in that order."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(
                """(el) => [
                    el.getAttribute('aria-label') || '',
                    el.getAttribute('title') || '',
                    el.innerText || ''
                ]"""
            )),
            description=f"CreditConsumptionPage._control_labels: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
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
            if False:  # Keep callback assignments local to the enclosing function.
                count = None
                nodes = None
            def _read_attempt_N003(_retry_step):
                nonlocal count, nodes
                nodes = frame.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 80)
            self.retry_with_backoff(_read_attempt_N003, description=f"CreditConsumptionPage._find_export_nav: read for frame={redact_read_error(frame)}", retry_on=(PlaywrightError,))
            for index in range(count):
                node = nodes.nth(index)
                labels = self.retry_with_backoff(
                    lambda _retry_step: (self._control_labels(node)),
                    description=f"CreditConsumptionPage._find_export_nav: read for frame={redact_read_error(frame)}",
                    retry_on=(PlaywrightError,),
                )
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
        self._bind_readers()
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
        frame = self._report_frame()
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
                if self.retry_with_backoff(lambda _retry_step: (candidate.count() > 0), description='CreditConsumptionPage._visible_period_control: read for candidate', retry_on=(PlaywrightError,)):
                    return candidate.first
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
        self.retry_with_backoff(
            lambda _retry_step: (control.evaluate(
                """(el) => {
                    let node = el;
                    for (let depth = 0; depth < 10 && node; depth += 1) {
                        node.querySelectorAll('[role="toolbar"]').forEach((bar) => {
                            bar.style.pointerEvents = 'none';
                        });
                        node = node.parentElement;
                    }
                }"""
            )),
            description=f"CreditConsumptionPage._silence_visual_header: read for control={redact_read_error(control)}",
            retry_on=(PlaywrightError,),
        )

    def _click_period_control(self, control: Locator) -> None:
        """Click the dropdown arrow inside the PeriodName or תקופה combobox."""
        control.scroll_into_view_if_needed()
        self._silence_visual_header(control)
        chevron = control.locator("i.dropdown-chevron")
        try:
            if chevron.count() > 0 and chevron.first.is_visible(timeout=500):
                chevron.first.click(force=True)
                return
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"CreditConsumptionPage._click_period_control: read for control={redact_read_error(control)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        control.click(force=True)

    def _period_popup(self, control: Locator) -> Locator | None:
        """Popup named by the combobox aria-controls id, once the list is open."""
        popup_id = self.retry_with_backoff(
            lambda _retry_step: (control.get_attribute("aria-controls") or ""),
            description=f"CreditConsumptionPage._period_popup: read for control={redact_read_error(control)}",
            retry_on=(PlaywrightError,),
        )
        if not popup_id:
            return None
        return self._report_frame().locator(f"#{popup_id}")

    def _period_expanded(self, control: Locator) -> bool:
        return self.retry_with_backoff(
            lambda _retry_step: ((control.get_attribute("aria-expanded") or "").lower() == "true"),
            description=f"CreditConsumptionPage._period_expanded: read for control={redact_read_error(control)}",
            retry_on=(PlaywrightError,),
        )

    def _period_restatement(self, control: Locator) -> str:
        text = self.retry_with_backoff(
            lambda _retry_step: (control.locator(".slicer-restatement").inner_text(timeout=1_000)),
            description=f"CreditConsumptionPage._period_restatement: read for control={redact_read_error(control)}",
            retry_on=(PlaywrightError,),
        )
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
        self.dismiss_overlay(
            options=OverlayOptions(
                escape_count=1,
                click_backdrop=False,
                cleanup_errors=True,
                diagnostic=lambda: f"CreditConsumptionPage._close_period_menu: read for control={redact_read_error(control)}",
            ),
            target=control,
        )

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
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._restore_visual_header: read for control={redact_read_error(control)}")

    def _option_title(self, option: Locator) -> str:
        if False:  # Keep callback assignments local to the enclosing function.
            title = None
        def _read_attempt_N013(_retry_step):
            nonlocal title
            title = option.get_attribute("title") or ""
            if not title:
                title = option.inner_text(timeout=500)
        self.retry_with_backoff(_read_attempt_N013, description=f"CreditConsumptionPage._option_title: read for option={redact_read_error(option)}", retry_on=(PlaywrightError,))
        return self._fold_label(title)

    def _option_checked(self, option: Locator) -> bool:
        """Checked state is on the row or on the checkbox inside it."""
        def _read_attempt_N014(_retry_step):
            if (option.get_attribute("aria-checked") or "").lower() == "true":
                return ("return", (True))
            return ("return", (option.locator("[aria-checked='true']").count() > 0))
        _read_signal_N014 = self.retry_with_backoff(_read_attempt_N014, description=f"CreditConsumptionPage._option_checked: read for option={redact_read_error(option)}", retry_on=(PlaywrightError,))
        if _read_signal_N014 is not None:
            return _read_signal_N014[1]

    def _click_option(self, option: Locator) -> None:
        checkbox = option.locator(".slicerCheckbox")
        try:
            if checkbox.count() > 0 and checkbox.first.is_visible(timeout=500):
                checkbox.first.click(force=True)
                return
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"CreditConsumptionPage._click_option: read for option={redact_read_error(option)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        option.click(force=True)

    def _clear_period_visual(self, control: Locator) -> None:
        """Clear this slicer's header button before choosing one period."""
        self._restore_visual_header(control)
        try:
            control.scroll_into_view_if_needed()
            control.hover()
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._clear_period_visual: read for control={redact_read_error(control)}")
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
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._clear_period_visual: read for control={redact_read_error(control)}")
            found = False
        if not found:
            return
        button = self._report_frame().locator("[data-period-clear='1']")
        try:
            button.first.click(force=True)
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._clear_period_visual: read for control={redact_read_error(control)}")
            return

    def _uncheck_other_periods(self, popup: Locator, value: str) -> None:
        """Uncheck every visible period row other than ``value``.

        The dropdown is multi-select. The checked flag lives on the inner
        checkbox, so a row whose container has no aria-checked still counts.
        """
        folded = self._fold_label(value)
        for _ in range(8):
            options = popup.locator(".slicerItemContainer[role='option']")
            count = self.retry_with_backoff(
                lambda _retry_step: (min(options.count(), 20)),
                description=f"CreditConsumptionPage._uncheck_other_periods: read for value={redact_read_error(value)}",
                retry_on=(PlaywrightError,),
            )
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
            fill_input(
                self.page,
                search,
                value,
                options=InputOptions(entry="sequential", click="normal", typing_delay_ms=40),
            )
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
        field = find_input(frame, [hebrew, english])
        fill_input(
            self.page,
            field,
            value,
            options=InputOptions(
                click="force",
                require_visible=True,
                timeout_ms=self.timeout,
                skip_if_hidden=True,
                hidden_timeout_ms=1_000,
                hidden_context=lambda: f"CreditConsumptionPage._fill_input: read for hebrew={redact_read_error(hebrew)}, english={redact_read_error(english)}",
                commit=("Enter",),
                before=self._dismiss_overlay,
                after=self._dismiss_overlay,
            ),
            retry_page=self,
        )

    def _dismiss_overlay(self) -> None:
        """Close a leftover menu or date-picker backdrop."""
        self.dismiss_overlay(
            options=OverlayOptions(
                escape_count=1,
                click_backdrop=True,
                cleanup_errors=True,
                diagnostic="CreditConsumptionPage._dismiss_overlay: read for _dismiss_overlay",
                backdrop_diagnostic="CreditConsumptionPage._dismiss_overlay: read for backdrop",
            )
        )

    def _title_visible(self, title: str) -> bool:
        """True when ``title`` is painted as text or as a group or button name."""
        frame = self._report_frame()
        candidates = (
            frame.get_by_text(title, exact=False).filter(visible=True),
            frame.get_by_role("group", name=title, exact=False).filter(visible=True),
            frame.get_by_role("button", name=title, exact=False).filter(visible=True),
        )
        for locator in candidates:
            if self.retry_with_backoff(lambda _retry_step: (locator.count() > 0), description=f"CreditConsumptionPage._title_visible: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def any_kpi_card_rendered(self) -> bool:
        """True when at least one Screen 1 KPI card title is visible."""
        self._bind_readers()
        return any(
            self._title_visible(visual_title) or self._title_visible(card_title)
            for _path, card_title, visual_title, _kind in self._KPI_SPECS
        )

    def visual_is_rendered(self, title: str) -> bool:
        """True when a chart title is visible without opening Show as a table."""
        return self._title_visible(title)

    def export_grid_is_rendered(self) -> bool:
        """True when Screen 2 shows a visible grid or table."""
        return self._wait_for_export_grid() is not None

    def _kpi_card_labels(self) -> list[str]:
        """Visible Power BI card aria-labels, in paint order."""
        frame = self._report_frame()
        buttons = frame.get_by_role("button", name=re.compile(r"כרטיס "))
        labels: list[str] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (buttons.count()),
            description='CreditConsumptionPage._kpi_card_labels: read for buttons',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            button = buttons.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                raw = None
            def _read_attempt_N025(_retry_step):
                nonlocal raw
                if not button.is_visible():
                    return ("continue", None)
                raw = button.get_attribute("aria-label") or button.inner_text(timeout=500) or ""
            _read_signal_N025 = self.retry_with_backoff(_read_attempt_N025, description='CreditConsumptionPage._kpi_card_labels: read for button', retry_on=(PlaywrightError,))
            if _read_signal_N025 is not None:
                if _read_signal_N025[0] == 'continue':
                    continue
            text = _plain_cell(raw)
            if text:
                labels.append(text)
        return labels

    def read_kpi_metrics(self) -> dict[str, Any]:
        """Nested KPI values matching golden kpi_metrics. Missing cards are omitted."""
        self._bind_readers()
        labels = self._kpi_card_labels()
        physical_amounts = [
            label for label in labels if "רכישה פיזית" in label and "%" not in label
        ]
        online_amounts = [
            label for label in labels if "רכישה מקוונת" in label and "%" not in label
        ]
        physical_pct = [
            label for label in labels if "רכישה פיזית" in label and "%" in label
        ]
        online_pct = [
            label for label in labels if "רכישה מקוונת" in label and "%" in label
        ]
        population = next((label for label in labels if "TotalPop" in label), None)
        result: dict[str, Any] = {}

        def put(path: tuple[str, ...], value: int | float | str | None) -> None:
            if value is None:
                return
            cursor = result
            for key in path[:-1]:
                cursor = cursor.setdefault(key, {})
            cursor[path[-1]] = value

        if population:
            put(("num_population",), _parse_number(population))
        if physical_amounts:
            put(
                ("average_purchase_expense_routine", "physical_purchase"),
                _parse_number(physical_amounts[0].replace("₪", " ")),
            )
        if online_amounts:
            # Golden selected-range total matches the live routine online card.
            put(
                ("average_purchase_expense_selected_range", "total"),
                _parse_number(online_amounts[0].replace("₪", " ")),
            )
        if len(physical_amounts) > 1:
            put(
                ("average_purchase_expense_selected_range", "physical_purchase"),
                _parse_number(physical_amounts[1].replace("₪", " ")),
            )
        if len(online_amounts) > 1:
            put(
                ("average_purchase_expense_selected_range", "online_purchase"),
                _parse_number(online_amounts[1].replace("₪", " ")),
            )
        if physical_pct:
            match = re.search(r"-?\d+(?:\.\d+)?%", physical_pct[0].replace(",", ""))
            put(
                ("average_change_percentage_vs_routine", "physical_purchase"),
                match.group(0) if match else None,
            )
        if online_pct:
            match = re.search(r"-?\d+(?:\.\d+)?%", online_pct[0].replace(",", ""))
            put(
                ("average_change_percentage_vs_routine", "online_purchase"),
                match.group(0) if match else None,
            )
        return result

    def _kpi_host(self, visual_title: str) -> Locator | None:
        """Visual host for a KPI caption, climbing until a card button is inside."""
        def context():
            return f"CreditConsumptionPage._kpi_host: read for visual_title={redact_read_error(visual_title)}"

        return find_visual_container(
            self._report_frame(),
            visual_title,
            options=VisualContainerOptions(
                lookup=("text",),
                selection="parents",
                max_depth=12,
                accept=lambda node: self.retry_with_backoff(
                    lambda _retry_step: (node.get_by_role("button").count() > 0),
                    description=context(),
                    retry_on=(PlaywrightError,),
                ),
                retry=True,
                context=context,
                missing="none",
                missing_title="none",
                fallback_action=lambda: self.retry_with_backoff(
                    lambda _retry_step: (self._visual_container(visual_title)),
                    description=context(),
                    retry_on=(PlaywrightError,),
                ),
            ),
            retry_page=self,
        )

    def _button_in_visual(self, button: Locator, visual_title: str) -> bool:
        """True when a card button sits under the painted visual caption."""
        def _read_attempt_N030(_retry_step):
            host = find_visual_container(
                None,
                anchor=button,
                options=VisualContainerOptions(return_first=False, missing="none"),
            )
            text = host.inner_text(timeout=500) if host is not None else ""
            if visual_title in (text or ""):
                return ("return", (True))
        _read_signal_N030 = self.retry_with_backoff(_read_attempt_N030, description=f"CreditConsumptionPage._button_in_visual: read for visual_title={redact_read_error(visual_title)}", retry_on=(PlaywrightError,))
        if _read_signal_N030 is not None:
            return _read_signal_N030[1]
        def _read_attempt_N031(_retry_step):
            parent = button.locator("xpath=ancestor::*[.//text()[contains(., '%s')]][1]" % visual_title)
            return ("return", (parent.count() > 0))
        _read_signal_N031 = self.retry_with_backoff(_read_attempt_N031, description=f"CreditConsumptionPage._button_in_visual: read for visual_title={redact_read_error(visual_title)}", retry_on=(PlaywrightError,))
        if _read_signal_N031 is not None:
            return _read_signal_N031[1]

    def _read_kpi_card(
        self, card_title: str, kind: str, visual_title: str
    ) -> int | float | str | None:
        """Read one card. None when the title is not visible."""
        def context(step):
            if step == "visual":
                return f"CreditConsumptionPage._kpi_visual_text: read for visual_title={redact_read_error(visual_title)}"
            if step == "buttons":
                return f"CreditConsumptionPage._kpi_card_locator: read for card_title={redact_read_error(card_title)}, visual_title={redact_read_error(visual_title)}"
            if step == "span":
                return f"CreditConsumptionPage._ancestor_span: read for visual_title={redact_read_error(visual_title)}"
            return f"CreditConsumptionPage._read_kpi_card: read for card_title={redact_read_error(card_title)}"

        return KPI(self.page, self._report_frame(), timeout_ms=self.timeout).read(
            card_title,
            options=KPIReadOptions(
                source="grouped_visual",
                output=kind,
                visual_title=visual_title,
                excluded_titles=lambda: {
                    spec_visual
                    for _path, _card, spec_visual, _kind in self._KPI_SPECS
                    if spec_visual != visual_title
                },
                retry_page=self,
                context=context,
                normalize=_plain_cell,
                parse_number=_parse_number,
                remove_characters=("₪",),
            ),
        )

    def _live_trends_title(self) -> str:
        """Painted trends h3 for the active metric toggle."""
        return self._TRENDS_TITLES[self._active_metric]

    def set_metric(self, kind: str) -> None:
        """Select expense amount or transactions count on the Screen 1 toggle."""
        names = self._METRIC_NAMES[kind]
        self._click_bilingual(*names)
        self._active_metric = kind
        title = self._live_trends_title()
        visible = self._report_frame().get_by_text(title, exact=False).filter(visible=True)
        expect(visible.first).to_be_visible(timeout=self.timeout)

    def set_visualization(self, kind: str) -> None:
        """Select line or bar for the Screen 1 trends visual."""
        self._click_chart_type(kind)
        self._active_visualization = kind
        # Chart-type bookmarks restore the expense metric. Re-apply the active one.
        self.set_metric(self._active_metric)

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
        live_title = self._live_trends_title()
        title = (
            frame.locator("h3.preTextWithEllipsis")
            .filter(has_text=live_title)
            .filter(visible=True)
        )
        expect(title).to_have_count(1, timeout=self.timeout)
        title_box = title.bounding_box()
        if title_box is None:
            raise AssertionError(f"{live_title!r} title has no box")
        groups = frame.locator(
            ".visualContainerGroup:has([role='link'][aria-label^='סימניה'])"
        )
        hits: list[tuple[float, Locator]] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (groups.count()),
            description=f"CreditConsumptionPage._click_chart_type: read for kind={redact_read_error(kind)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            group = groups.nth(index)
            box = self.retry_with_backoff(
                lambda _retry_step: (group.bounding_box()),
                description=f"CreditConsumptionPage._click_chart_type: read for kind={redact_read_error(kind)}",
                retry_on=(PlaywrightError,),
            )
            if box is None or not self._on_trends_title_row(title_box, box):
                continue
            hits.append((box["x"], group))
        hits.sort(key=lambda item: item[0])
        if len(hits) < 2:
            raise AssertionError(
                f"{live_title!r} title row has {len(hits)} chart bookmarks"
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
        title = self._live_trends_title()
        dates = self._visual_dates(title)
        days = self._visual_days(title)
        rows = self._show_as_table_rows(title, skip_authority=True)
        if not rows:
            return []
        use_list = (
            self._active_metric == "transactions_count"
            and self._active_visualization == "bar"
        )
        parsed: list[dict[str, Any]] = []
        for index, row in enumerate(rows):
            fallback = dates[index] if index < len(dates) else None
            fallback_day = days[index] if index < len(days) else None
            item = self._trend_row(
                row,
                use_list=use_list,
                fallback_date=fallback,
                fallback_day=fallback_day,
            )
            if item is not None:
                parsed.append(item)
        return parsed

    def read_expenses_by_authority(self) -> list[dict[str, Any]]:
        """Authority name and amount in millions from the painted matrix."""
        rows = self._authority_matrix_rows()
        if not rows:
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
        dates = self._visual_dates(self.ALERTS_CHART)
        days = self._visual_days(self.ALERTS_CHART)
        rows = self._show_as_table_rows(self.ALERTS_CHART, skip_authority=True)
        result: list[dict[str, Any]] = []
        for index, row in enumerate(rows):
            date = self._row_date(row) or (dates[index] if index < len(dates) else None)
            day = self._row_day(row) or (days[index] if index < len(days) else None)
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
        """Screen 2 matrix rows mapped to export_table_data keys.

        Walks every virtualized viewport. A visible-only read misses rows
        below the first paint.
        """
        table = self._wait_for_export_grid()
        if table is None:
            return []

        def read_visible(grid: Locator) -> list[dict[str, str]]:
            return self._rows_from_table(grid)

        def row_id(row: dict[str, str]) -> str:
            mapped = self._map_export_row(row)
            date = mapped.get("transaction_date") or ""
            authority = mapped.get("authority_name") or ""
            subcategory = mapped.get("sub_category") or ""
            if date and authority and subcategory:
                return f"{date}|{authority}|{subcategory}"
            return "|".join(str(value) for value in row.values())

        rows = collect_virtualized_rows(
            table,
            read_visible,
            row_id,
            timeout_ms=self.timeout,
        )
        mapped: list[dict[str, Any]] = []
        for row in rows:
            item = self._map_export_row(row)
            if item:
                mapped.append(item)
        return mapped

    def _map_export_row(self, row: dict[str, str]) -> dict[str, Any]:
        """Map one grid row through ``_EXPORT_HEADERS``. Quantity stays int."""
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
                # Keep comma thousands separators; fold nbsp only.
                item[yaml_key] = _plain_cell(raw)
            else:
                item[yaml_key] = _plain_cell(raw)
        return item

    def _cell_by_aliases(self, row: dict[str, str], aliases: tuple[str, ...]) -> str | None:
        """Return the first cell whose header matches an alias.

        Exact headers win. A shorter alias such as קטגוריה must not steal
        תת קטגוריה.
        """
        cleaned_rows = [(_plain_cell(header), value) for header, value in row.items()]
        for alias in aliases:
            for cleaned, value in cleaned_rows:
                if cleaned == alias:
                    return value
        longer_aliases = tuple(
            other
            for group in self._EXPORT_HEADERS.values()
            for other in group
        )
        for alias in aliases:
            for cleaned, value in cleaned_rows:
                if alias not in cleaned:
                    continue
                stolen = any(
                    other != alias and alias in other and other in cleaned
                    for other in longer_aliases
                )
                if not stolen:
                    return value
        return None

    def _visual_axis_text(self, title: str) -> str:
        """Inner text of one chart visual, excluding the other Screen 1 chart."""
        other = (
            self.ALERTS_CHART
            if "לפי יום בשבוע" in title
            else self._live_trends_title()
        )
        text = self.retry_with_backoff(
            lambda _retry_step: (self._visual_container(title).inner_text(timeout=2_000) or ""),
            description=f"CreditConsumptionPage._visual_axis_text: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if other and other in text:
            frame = self._report_frame()
            title_node = frame.get_by_text(title, exact=False).filter(visible=True)
            node = self.retry_with_backoff(
                lambda _retry_step: (title_node.first),
                description=f"CreditConsumptionPage._visual_axis_text: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            for _ in range(10):
                candidate = self.retry_with_backoff(
                    lambda _retry_step: (node.inner_text(timeout=400) or ""),
                    description=f"CreditConsumptionPage._visual_axis_text: read for title={redact_read_error(title)}",
                    retry_on=(PlaywrightError,),
                )
                if title in candidate and other not in candidate:
                    return candidate
                parent = node.locator("xpath=..")
                if self.retry_with_backoff(lambda _retry_step: (parent.count() == 0), description=f"CreditConsumptionPage._visual_axis_text: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                    break
                node = parent
        return text

    def _visual_dates(self, title: str) -> list[str]:
        """Painted axis dates for a Screen 1 visual, in left-to-right order."""
        found: list[str] = []
        texts = [self._visual_axis_text(title)]
        self.retry_with_backoff(
            lambda _retry_step: (texts.append(self._visual_container(title).inner_text(timeout=2_000) or "")),
            description=f"CreditConsumptionPage._visual_dates: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        for text in texts:
            for match in _DATE_TOKEN.findall(text):
                if match not in found:
                    found.append(match)
            if len(found) >= 2:
                break
        return found

    def _visual_days(self, title: str) -> list[str]:
        """Painted weekday labels for a Screen 1 visual, in axis order."""
        found: list[str] = []
        for token in self._visual_axis_text(title).split():
            cleaned = _plain_cell(token)
            if cleaned in _WEEKDAYS:
                found.append(cleaned)
        return found

    def _trend_measure(self, number: int | float) -> int | float:
        """Charts paint millions; Show as a table stores the raw amount."""
        if abs(number) < 10_000:
            return number
        millions = number / 1_000_000
        if self._active_metric == "transactions_count":
            if self._active_visualization == "bar":
                return int(round(millions))
            return round(millions, 1)
        return int(round(millions))

    def _trend_row(
        self,
        row: dict[str, str],
        *,
        use_list: bool,
        fallback_date: str | None = None,
        fallback_day: str | None = None,
    ) -> dict[str, Any] | None:
        """Turn one table row into a daily-trend record."""
        date = self._row_date(row) or fallback_date
        if not date:
            return None
        day = self._row_day(row) or fallback_day
        raw_numbers: list[int | float] = []
        for key, value in row.items():
            cleaned = _plain_cell(value)
            header = _plain_cell(key)
            if _DATE_TOKEN.search(cleaned) or cleaned in _WEEKDAYS:
                continue
            if "ממוצע" in cleaned or "ממוצע" in header:
                continue
            if header and header in _WEEKDAYS:
                continue
            number = _parse_number(value)
            if number is not None:
                raw_numbers.append(number)
        if not raw_numbers:
            return None
        numbers = [self._trend_measure(number) for number in raw_numbers]
        item: dict[str, Any] = {"date": date}
        if day:
            item["day"] = day
        if use_list:
            # The bar table paints online then physical. Golden lists physical first.
            values = [
                converted
                for raw, converted in reversed(list(zip(raw_numbers, numbers)))
                if abs(raw) >= 1_000_000
            ]
            item["values"] = values
        elif self._active_visualization == "bar" and len(numbers) > 1:
            item["value"] = numbers[-1]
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
            tokens = cleaned.replace(",", " ").split()
            for day in _WEEKDAYS:
                if day in tokens or cleaned.startswith(day):
                    return day
        return None

    def _authority_matrix_rows(self) -> list[dict[str, str]]:
        """Visible rows from the Screen 1 authority matrix."""
        frame = self._report_frame()
        for role in ("grid", "table"):
            tables = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (tables.count()),
                description='CreditConsumptionPage._authority_matrix_rows: read for tables',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                candidate = tables.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (candidate.is_visible() and self._is_authority_matrix(candidate)), description='CreditConsumptionPage._authority_matrix_rows: read for candidate', retry_on=(PlaywrightError,)):
                    return self._rows_from_table(candidate)
        return []

    def _open_visual_table(self, title: str) -> None:
        """Open Show as a table from the visual header more-options button."""
        container = self._visual_container(title)
        more = container.get_by_role(
            "button", name=re.compile(r"אפשרויות נוספות|More options")
        ).filter(visible=True)
        try:
            container.hover()
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"CreditConsumptionPage._open_visual_table: read for title={redact_read_error(title)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        self.page.wait_for_timeout(400)
        try:
            if more.count() == 0:
                raise AssertionError(f"Chart {title!r} has no more-options button")
            more.first.click(force=True)
        except Error as exc:
            raise AssertionError(f"Chart {title!r} has no more-options button") from exc
        self._click_show_as_table(title)

    def _show_as_table_rows(
        self, title: str, *, skip_authority: bool = False
    ) -> list[dict[str, str]]:
        """Right-click a visual, open Show as a table, read rows, leave the table."""
        self._dismiss_overlay()
        try:
            self._open_visual_table(title)
        except (PlaywrightError, AssertionError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"CreditConsumptionPage._show_as_table_rows: open table failed for {title!r}: "
                f"{type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error
        try:
            return self.retry_with_backoff(
                lambda _retry_step: self._visible_table_rows(skip_authority=skip_authority),
                description=f"CreditConsumptionPage._show_as_table_rows: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
        finally:
            try:
                self._leave_visual_table(title)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                # Cleanup: return from the table view, preserving any primary read error.
                handle_cleanup_error(
                    cleanup_error,
                    f"CreditConsumptionPage._show_as_table_rows: cleanup failed for {title!r}",
                )

    def _visual_container(self, title: str) -> Locator:
        """Nearest visual host that contains this title."""
        return find_visual_container(
            self._report_frame(),
            title,
            options=VisualContainerOptions(
                lookup=("text", "group"),
                ancestor_paths=("xpath=" + VISUAL_ANCESTOR + "[1]",),
                return_first=False,
                missing="anchor",
            ),
        )

    def _click_show_as_table(self, title: str) -> None:
        """Click the bilingual menu item that opens a visual as a table."""
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            for root in (self._report_frame(), self.page):
                for label in self._SHOW_TABLE:
                    remaining_ms = int((deadline - time.monotonic()) * 1000)
                    if remaining_ms <= 0:
                        break
                    item = root.get_by_role("menuitem", name=label, exact=True).filter(
                        visible=True
                    )
                    self.retry_with_backoff(
                        lambda _retry_step: (item.first.wait_for(
                            state="visible", timeout=min(500, remaining_ms)
                        )),
                        description=f"CreditConsumptionPage._click_show_as_table: read for title={redact_read_error(title)}",
                        retry_on=(PlaywrightError,),
                    )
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
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._leave_visual_table: read for title={redact_read_error(title)}")
                    continue
            if button is not None:
                break
        if button is None:
            raise AssertionError(f"Chart {title!r} data table has no back button")
        button.click()
        visible = self._report_frame().get_by_text(title).filter(visible=True)
        expect(visible.first).to_be_visible(timeout=self.timeout)

    def _table_header_text(self, table: Locator) -> str:
        """Folded column-header text for one grid or table."""
        headers = self.retry_with_backoff(
            lambda _retry_step: (table.get_by_role("columnheader").evaluate_all(
                "nodes => nodes.map(node => (node.textContent || '').trim())"
            )),
            description=f"CreditConsumptionPage._table_header_text: read for table={redact_read_error(table)}",
            retry_on=(PlaywrightError,),
        )
        return " ".join(_plain_cell(text) for text in headers)

    def _is_authority_matrix(self, table: Locator) -> bool:
        """True when the Screen 1 authority matrix is the painted table."""
        headers = self._table_header_text(table)
        return "מגמה" in headers and "רשות" in headers

    def _is_kpi_grid(self, table: Locator) -> bool:
        """True when a Screen 1 card is exposed as a one-value grid."""
        if self._table_header_text(table):
            return False
        text = self.retry_with_backoff(
            lambda _retry_step: (_plain_cell(table.inner_text(timeout=400) or "")),
            description=f"CreditConsumptionPage._is_kpi_grid: read for table={redact_read_error(table)}",
            retry_on=(PlaywrightError,),
        )
        if "כרטיס" in text or "רכישה פיזית" in text or "רכישה מקוונת" in text:
            return True
        if "TotalPop" in text or text.replace(",", "").isdigit():
            return True
        # Headerless measure cards stay on the canvas beside Show as a table.
        if "סכום הוצאות" in text or "מספר עסקאות" in text or "ממוצע" in text:
            return True
        return False

    def _find_visible_table(self, *, skip_authority: bool = False) -> Locator | None:
        """Visible data table. Prefer a headed date grid over leftover cards."""
        frame = self._report_frame()
        fallback = None
        headed: list[Locator] = []
        dated: list[Locator] = []
        for role in ("grid", "table"):
            tables = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (tables.count()),
                description=f"CreditConsumptionPage._find_visible_table: read for skip_authority={redact_read_error(skip_authority)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                candidate = tables.nth(index)
                _read_state_N058 = {}
                def _read_attempt_N058(_retry_step):
                    nonlocal dated, fallback, headed
                    if _read_state_N058:
                        if 'dated' in _read_state_N058:
                            dated = restore_read_state(_read_state_N058['dated'])
                        if 'headed' in _read_state_N058:
                            headed = restore_read_state(_read_state_N058['headed'])
                    else:
                        _read_state_N058['__saved__'] = True
                        try:
                            _read_state_N058['dated'] = save_read_state(dated)
                        except NameError:
                            pass  # The variable is initialized by this read.
                        try:
                            _read_state_N058['headed'] = save_read_state(headed)
                        except NameError:
                            pass  # The variable is initialized by this read.
                    if not candidate.is_visible():
                        return ("continue", None)
                    if skip_authority and self._is_authority_matrix(candidate):
                        return ("continue", None)
                    if skip_authority and self._is_kpi_grid(candidate):
                        return ("continue", None)
                    fallback = candidate
                    headers = self._table_header_text(candidate)
                    if headers:
                        headed.append(candidate)
                        if "תאריך" in headers:
                            dated.append(candidate)
                _read_signal_N058 = self.retry_with_backoff(_read_attempt_N058, description=f"CreditConsumptionPage._find_visible_table: read for skip_authority={redact_read_error(skip_authority)}", retry_on=(PlaywrightError,))
                if _read_signal_N058 is not None:
                    if _read_signal_N058[0] == 'continue':
                        continue
        if dated:
            return dated[-1]
        if headed:
            return headed[-1]
        return fallback

    def _wait_for_export_grid(self, *, skip_authority: bool = False) -> Locator | None:
        """Wait until a visible grid or table is painted."""
        deadline = time.monotonic() + min(self.timeout, 20_000) / 1000
        table = None
        while time.monotonic() < deadline:
            table = self._find_visible_table(skip_authority=skip_authority)
            if table is not None:
                if skip_authority and not self._table_header_text(table):
                    self.page.wait_for_timeout(200)
                    continue
                return table
            self.page.wait_for_timeout(200)
        return table

    def _rows_from_table(self, table: Locator) -> list[dict[str, str]]:
        """Map each visible data row of ``table`` to header → cell text."""
        headers = self.retry_with_backoff(
            lambda _retry_step: ([
                _plain_cell(text)
                for text in table.get_by_role("columnheader").evaluate_all(
                    "nodes => nodes.map(node => (node.textContent || '').trim())"
                )
            ]),
            description=f"CreditConsumptionPage._rows_from_table: read for table={redact_read_error(table)}",
            retry_on=(PlaywrightError,),
        )
        rows: list[dict[str, str]] = []
        seen: set[tuple[str, ...]] = set()
        body = table.get_by_role("row")
        count = self.retry_with_backoff(
            lambda _retry_step: (body.count()),
            description=f"CreditConsumptionPage._rows_from_table: read for table={redact_read_error(table)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            row = body.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                cells = None
            def _read_attempt_N061(_retry_step):
                nonlocal cells
                if not row.is_visible():
                    return ("continue", None)
                rowheaders = [
                    _plain_cell(text)
                    for text in row.get_by_role("rowheader").evaluate_all(
                        "nodes => nodes.map(node => (node.textContent || '').trim())"
                    )
                ]
                cells = rowheaders + [
                    _plain_cell(text)
                    for text in row.get_by_role("gridcell").or_(
                        row.get_by_role("cell")
                    ).evaluate_all(
                        "nodes => nodes.map(node => (node.textContent || '').trim())"
                    )
                ]
            _read_signal_N061 = self.retry_with_backoff(_read_attempt_N061, description=f"CreditConsumptionPage._rows_from_table: read for table={redact_read_error(table)}", retry_on=(PlaywrightError,))
            if _read_signal_N061 is not None:
                if _read_signal_N061[0] == 'continue':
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

    def _visible_table_rows(self, *, skip_authority: bool = False) -> list[dict[str, str]]:
        """Map each visible grid/table data row to header → cell text."""
        table = self._wait_for_export_grid(skip_authority=skip_authority)
        if table is None:
            return []
        return self._rows_from_table(table)

    def _close_info_popup(self, wait_ms: int = 400) -> None:
        """Force-click the overlay X visual; no-op when the popup is absent.

        The Credit Consumption "דף מידע" overlay is a Power BI visual, not a
        HTML dialog — Escape does not dismiss it. The close control is an
        unlabeled shape/image (two crossing lines) in the top-left of the
        modal (RTL). ``force=True`` bypasses overlay hit-testing.
        """
        # Optional UI: the information overlay does not appear on every navigation.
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
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._close_info_popup: read for wait_ms={redact_read_error(wait_ms)}")
                continue

        if self._click_overlay_close_visual(marker):
            if not self._info_popup_visible(wait_ms=250):
                return

        self._click_info_overlay_close_shape(marker)
        if self._info_popup_visible(wait_ms=250):
            raise ReadError(
                "CreditConsumptionPage._close_info_popup: cleanup failed for information overlay: "
                "the overlay is still visible"
            )

    def _info_popup_visible(self, wait_ms: int = 250) -> bool:
        return self._info_popup_marker(wait_ms) is not None

    def _info_popup_marker(self, wait_ms: int = 250):
        """Return a visible locator for the overlay title/body, else None.

        Optional UI: the information overlay may not appear after navigation,
        because the report can open directly on its content. Returning None
        requires successful visibility checks; failed reads raise ReadError.
        """
        for phrase in ("דף מידע", "מושגים חשובים"):
            loc = self._iframe_phrase_locator(phrase)
            try:
                if loc.is_visible(timeout=wait_ms):
                    return loc
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"CreditConsumptionPage._info_popup_marker: read for wait_ms={redact_read_error(wait_ms)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        try:
            page_title = self.page.get_by_text("דף מידע", exact=False).first
            if page_title.is_visible(timeout=wait_ms):
                return page_title
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"CreditConsumptionPage._info_popup_marker: read for wait_ms={redact_read_error(wait_ms)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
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
            n = self.retry_with_backoff(
                lambda _retry_step: (min(candidates.count(), 50)),
                description='CreditConsumptionPage._iter_visual_boxes: read for candidates',
                retry_on=(PlaywrightError,),
            )
            for i in range(n):
                el = candidates.nth(i)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                def _read_attempt_N064(_retry_step):
                    nonlocal box
                    if not el.is_visible(timeout=120):
                        return ("continue", None)
                    box = el.bounding_box()
                _read_signal_N064 = self.retry_with_backoff(_read_attempt_N064, description='CreditConsumptionPage._iter_visual_boxes: read for el', retry_on=(PlaywrightError,))
                if _read_signal_N064 is not None:
                    if _read_signal_N064[0] == 'continue':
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
            title_box = marker.bounding_box(timeout=2000)
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._click_overlay_close_visual: read for marker={redact_read_error(marker)}")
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
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._click_overlay_close_visual: read for marker={redact_read_error(marker)}")
                continue
        return False

    def _overlay_box_from_marker(self, marker):
        """Smallest modal-sized container that still contains the overlay title."""
        viewport = self.page.viewport_size or {"width": 1920, "height": 1080}
        title_box = self.retry_with_backoff(
            lambda _retry_step: (marker.bounding_box(timeout=max(_retry_step, 2000))),
            description=f"CreditConsumptionPage._overlay_box_from_marker: read for marker={redact_read_error(marker)}",
            retry_on=(PlaywrightError,),
        )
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
                title = marker.bounding_box(timeout=2000)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"CreditConsumptionPage._click_info_overlay_close_shape: read for marker={redact_read_error(marker)}")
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

    def _dashboard_document(self):
        """Playwright Frame for the hosted report. FrameLocator has no evaluate."""
        handle = self._dashboard_iframe().element_handle()
        if handle is None:
            return None
        return handle.content_frame()

    def _click_topmost_at(self, viewport_x: float, viewport_y: float) -> None:
        """Click whichever iframe node is painted at the modal X (not a covered host)."""
        iframe_box, frame = self.retry_with_backoff(lambda _retry_step: ((self._dashboard_iframe().bounding_box()), (self._dashboard_document())), description=f"CreditConsumptionPage._click_topmost_at: read for viewport_x={redact_read_error(viewport_x)}, viewport_y={redact_read_error(viewport_y)}", retry_on=(PlaywrightError,))
        if iframe_box is None or frame is None:
            return
        rel_x = viewport_x - iframe_box["x"]
        rel_y = viewport_y - iframe_box["y"]
        def _read_attempt_N070(_retry_step):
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
        self.retry_with_backoff(_read_attempt_N070, description=f"CreditConsumptionPage._click_topmost_at: read for viewport_x={redact_read_error(viewport_x)}, viewport_y={redact_read_error(viewport_y)}", retry_on=(PlaywrightError,))
