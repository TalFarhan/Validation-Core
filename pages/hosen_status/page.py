"""Hosen Status report — Screen 1 through Screen 4 readers."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect
from config.settings import settings
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.portal.page import ReportShell
from core.text import TRIM_TEXT, normalize_text
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from pages.hosen_status.helpers import (
    NAV_ROLES,
    PAGE_NAV,
    PAGE_QUOTED_TEXT,
    ROW_TEXT_JS,
    quote_variants,
)
from pages.hosen_status.filters import HosenFilters
from pages.hosen_status.screen1 import HosenStatusScreen1
from pages.hosen_status.screen2 import HosenStatusScreen2
from pages.hosen_status.screen3 import HosenStatusScreen3
from pages.hosen_status.screen4 import HosenStatusScreen4


class HosenStatusPage(
    HosenFilters,
    HosenStatusScreen1,
    HosenStatusScreen2,
    HosenStatusScreen3,
    HosenStatusScreen4,
    ReportShell,
):
    DASHBOARD_SEARCH_TERM = 'תמ"צ חוסן'

    # This dashboard labels its freshness timestamp "מועד רענון" instead of
    # the generic Layer 0 caption ("הדשבורד עודכן לאחרונה ב:").
    LAST_REFRESH_PHRASE = "מועד רענון"

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.PORTAL_CATALOG_URL
        self._screen_2_title = ""
        self._screen_3_title = ""
        self._screen_4_title = ""

    def _report_ready_locator(self):
        return self._report_frame().get_by_text(
            'תמ"צ ארצי - דיווחי קה"א יקל"ר',
            exact=True,
        )

    def _kpi(self) -> KPI:
        return KPI(self.page, self._report_frame(), timeout_ms=self.timeout)

    def _slicer(self, slicer_id: str, role_name: str) -> Slicer:
        return Slicer(
            page=self.page,
            frame=self._report_frame(),
            definitions=(
                SlicerDefinition(id=slicer_id, role_name=role_name, kind="dropdown"),
            ),
            timeout_ms=self.timeout, retry_page=self,
        )

    def _hide_visible_spinner(self) -> None:
        """Hide a visible report spinner. A spinner that is not showing is ignored."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        # Optional UI: Loading spinner may be absent; tolerate absence only, while a spinner that remains visible should fail.
        # The report may finish loading before this check; a zero count confirms absence.
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"HosenStatusPage._hide_visible_spinner: read for spinner: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def _visible_text(self, title: str) -> Locator | None:
        frame = self._report_frame()
        locator = frame.get_by_text(title, exact=False)
        for index in range(min(locator.count(), 6)):
            candidate = locator.nth(index)
            if candidate.is_visible():
                return candidate
        return None

    def _title_segments(self) -> list[str]:
        """Golden title split on ' - '. The last segment is the page name."""
        title = self._screen_2_title or ""
        if " - " not in title:
            return [title] if title else []
        return [part.strip() for part in title.split(" - ") if part.strip()]

    def _segment_locator(self, segment: str) -> Locator:
        """Exact text of one title segment, with either quote spelling."""
        frame = self._report_frame()
        locator: Locator | None = None
        for variant in quote_variants(segment):
            piece = frame.get_by_text(variant, exact=True)
            locator = piece if locator is None else locator.or_(piece)
        if locator is None:
            return frame.get_by_text("\u0000", exact=True)
        return locator

    def _node_visible(self, locator: Locator) -> bool:
        count = self.retry_with_backoff(
            lambda _retry_step: (locator.count()),
            description=f"HosenStatusPage._node_visible: read for locator={redact_read_error(locator)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 8)):
            if self.retry_with_backoff(lambda _retry_step: (locator.nth(index).is_visible()), description=f"HosenStatusPage._node_visible: read for locator={redact_read_error(locator)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _control_name_matches(self, actual: str, labels: list[str]) -> bool:
        """True when a page button's name is the title or ends with its page segment."""
        folded = " ".join(normalize_text(actual, rules=PAGE_QUOTED_TEXT).replace(".", " ").split())
        page_part = folded
        for prefix in ("ניווט בין עמודים", "Page navigation"):
            if prefix in folded:
                page_part = folded.split(prefix, 1)[-1].strip()
                break
        for label in labels:
            needle = " ".join(normalize_text(label, rules=PAGE_QUOTED_TEXT).split())
            if not needle:
                continue
            if folded == needle or folded.endswith(needle):
                return True
            # The rail can be shorter than the visual title: ייצוא נתונים vs ייצוא נתונים לאקסל.
            if len(page_part) >= 4 and needle.startswith(page_part):
                return True
        return False

    def _click_named_control(self, scope, labels: list[str]) -> bool:
        """Click the page button whose name equals a title or ends with its page segment.

        Power BI names the control ``ניווט בין עמודים . מסך תחקור``, not the
        visual title alone.
        """
        for role in NAV_ROLES:
            if False:  # Keep callback assignments local to the enclosing function.
                count = None
                nodes = None
            def _read_attempt_E436(_retry_step):
                nonlocal count, nodes
                nodes = scope.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 20)
            self.retry_with_backoff(_read_attempt_E436, description=f"HosenStatusPage._click_named_control: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,))
            for index in range(count):
                node = nodes.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    label = None
                def _read_attempt_E437(_retry_step):
                    nonlocal label
                    label = normalize_text(node.get_attribute("aria-label") or "", rules=TRIM_TEXT)
                    if not label:
                        label = normalize_text(node.inner_text(timeout=1000) or "", rules=TRIM_TEXT)
                self.retry_with_backoff(_read_attempt_E437, description=f"HosenStatusPage._click_named_control: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,))
                if not self._control_name_matches(label, labels):
                    continue
                node.click(force=True, timeout=5000)
                return True
        return False

    def _navigation_scopes(self) -> list:
        """Page-navigation groups in the report iframe, then the iframe itself."""
        frame = self._report_frame()
        scopes: list = []
        for name in PAGE_NAV:
            for finder in (
                frame.get_by_role("navigation", name=name),
                frame.get_by_role("group", name=name),
                frame.get_by_label(name),
            ):
                visible = finder.filter(visible=True)
                if self.retry_with_backoff(lambda _retry_step: (visible.count() > 0), description='HosenStatusPage._navigation_scopes: read for visible', retry_on=(PlaywrightError,)):
                    scopes.append(visible.first)
        scopes.append(frame)
        return scopes

    def _page_name_anchor(self, title: str) -> Locator:
        """Page-name paragraph for a stored golden title, either quote spelling."""
        page_name = title.rsplit(" - ", 1)[-1].strip() if " - " in title else title
        return self._segment_locator(page_name)

    def _wait_for_visuals(self) -> None:
        """Wait until Power BI finishes the 'loading visual' placeholders."""
        loading = self._report_frame().get_by_text(
            "מתבצעת טעינה של ערכים חזותיים"
        ).filter(visible=True)
        try:
            expect(loading).to_have_count(0, timeout=self.timeout)
        except (ReadError, LoadTimeoutError):
            raise
        except (PlaywrightError, AssertionError) as read_error:
            raise ReadError(
                f"HosenStatusPage._wait_for_visuals: wait failed for loading visual placeholders: "
                f"{type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error

    def _open_by_title(self, title: str, anchor: Locator, settle, missing: str) -> None:
        """Click the page-navigation control Screen 2 already uses, then settle."""
        labels = [title]
        if " - " in title:
            labels.append(title.rsplit(" - ", 1)[-1].strip())
        opened = False
        for scope in self._navigation_scopes():
            if self._click_named_control(scope, labels):
                opened = True
                break
        if not opened and not self._node_visible(anchor):
            raise AssertionError(missing)
        expect(anchor.first).to_be_visible(timeout=self.timeout)
        settle()

    def _read_split_title(self, title: str) -> str:
        """Join the visible title paragraphs in golden order."""
        if not title:
            return ""
        segments = (
            [part.strip() for part in title.split(" - ") if part.strip()]
            if " - " in title
            else [title]
        )
        parts: list[str] = []
        for segment in segments:
            locator = self._segment_locator(segment)
            text = ""
            count = self.retry_with_backoff(
                lambda _retry_step: (min(locator.count(), 4)),
                description=f"HosenStatusPage._read_split_title: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = locator.nth(index)
                def _read_attempt_E471(_retry_step):
                    nonlocal text
                    if not node.is_visible():
                        return ("continue", None)
                    text = normalize_text(node.inner_text(timeout=1000), rules=TRIM_TEXT).split("\n")[0].strip()
                _read_signal_E471 = self.retry_with_backoff(_read_attempt_E471, description=f"HosenStatusPage._read_split_title: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,))
                if _read_signal_E471 is not None:
                    if _read_signal_E471[0] == 'continue':
                        continue
                if text:
                    break
            if not text:
                return ""
            parts.append(text)
        return " - ".join(parts)

    def _smart_filter_shell_present(self) -> bool:
        """True when a smart-filter shell or any combobox is on the current screen."""
        if self._smart_filter_shell_visible():
            return True
        return self._node_visible(self._report_frame().get_by_role("combobox"))
