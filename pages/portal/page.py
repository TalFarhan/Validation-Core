"""Portal shell: login, header tabs, catalog entry, and a rendered dashboard.

Login, catalog search, and the iframe wait stay on ReportShell.
This page does not read a username, a password, or a report widget.
"""

from __future__ import annotations

import re
import time
from urllib.parse import urlparse

from playwright.sync_api import Locator, Page, expect

from config.settings import settings
from core.portal.page import ReportShell
from pages.secondary_auth import arcgis_gate_visible
from reports.test_run_report import get_current_report
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY

_TAB_CATALOG = "קטלוג"
_TAB_TOOLS = "כלים נוספים"
_TAB_ABOUT = "אודות"
_FILTER_CAPTION = "סנן מוצרים לפי סביבה מבצעית"
_STATUS_TOKEN = re.compile(r"^(403|404|500)\b")
_BANNER_PHRASES = (
    "Forbidden",
    "Not Found",
    "Internal Server Error",
    "אירעה שגיאה בטעינת הפרופיל",
    "Failed to get user",
    "fetch failed",
    "אירעה שגיאה",
)
_BUSY = (
    "[class*='spinner'], [class*='skeleton'], [aria-busy='true'], "
    "img[alt*='טעינת Power BI'], img[alt*='Loading']"
)
_VISUAL = (
    "[class*='visualContainer'], [class*='visual-container'], "
    "[class*='visualWrapper'], [class*='visual'], canvas"
)
_OAUTH_CANCEL = re.compile(r"^\s*בטל\s*$")
_EXTERNAL_AUTH_REASON = "external ArcGIS Online authentication required"
_EXPERIENCE_LOGIN = "כניסה ל-ArcGIS"
_LIST_ROLES = {"combobox", "listbox", "menu"}


def _anchored(label: str) -> re.Pattern[str]:
    """Match the label as a whole name, not as a substring of a longer control."""
    return re.compile(rf"^\s*{re.escape(label)}\s*$")


class PortalPage(ReportShell):
    """Shell around ReportShell. One catalog card is opened at a time."""

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.LOGIN_URL or settings.DASHBOARD_URL
        self._secondary_auth = False
        self._external_auth = False
        self._oauth_popup_dismissed = False
        self._external_auth_pending = False
        self._oauth_pages: list[Page] = []
        self._oauth_dismissed_at: float | None = None
        self._oauth_waited: set[int] = set()
        self._internal_title: str | None = None
        self._dashboard_open = False

    def _shell_tabs(self) -> tuple[str, ...]:
        return (
            _TAB_CATALOG,
            settings.PORTAL_PERSONAL_AREA_LABEL,
            _TAB_TOOLS,
            settings.PORTAL_FAQ_LABEL,
            _TAB_ABOUT,
        )

    def _require_shell_labels(self) -> None:
        if not settings.PORTAL_PERSONAL_AREA_LABEL:
            raise AssertionError("PORTAL_PERSONAL_AREA_LABEL is empty")
        if not settings.PORTAL_FAQ_LABEL:
            raise AssertionError("PORTAL_FAQ_LABEL is empty")

    def _first_visible(self, candidates: tuple[Locator, ...]) -> Locator:
        """Return the first candidate that is visible, probing roles in order."""
        last = candidates[-1].first
        for index, candidate in enumerate(candidates):
            locator = candidate.first
            last = locator
            probe = self.timeout if index == len(candidates) - 1 else 800
            if self.retry_with_backoff(lambda _retry_step: (locator.is_visible(timeout=probe)), description=f"PortalPage._first_visible: read for candidates={redact_read_error(candidates)}", retry_on=(PlaywrightError,)):
                return locator
        return last

    def _tab_locator(self, label: str) -> Locator:
        pattern = _anchored(label)
        return self._first_visible(
            (
                self.page.get_by_role("tab", name=pattern),
                self.page.get_by_role("link", name=pattern),
                self.page.get_by_role("button", name=pattern),
                self.page.get_by_text(label, exact=True),
            )
        )

    def _filter_locator(self) -> Locator:
        """The environment filter caption, or the live split label beside its combobox.

        The portal shows ``סנן מוצרים לפי`` as text and the selected
        environment as a separate combobox, so the full caption is not
        always one text node.
        """
        pattern = _anchored(_FILTER_CAPTION)
        for candidate in (
            self.page.get_by_role("combobox", name=pattern),
            self.page.get_by_role("button", name=pattern),
            self.page.get_by_label(pattern),
            self.page.get_by_text(_FILTER_CAPTION, exact=True),
        ):
            if self.retry_with_backoff(lambda _retry_step: (candidate.first.is_visible(timeout=400)), description='PortalPage._filter_locator: read for candidate.first', retry_on=(PlaywrightError,)):
                return candidate.first
        return self.page.get_by_text("סנן מוצרים לפי", exact=False).first

    def _report_ready_locator(self) -> Locator:
        if not self._dashboard_open:
            raise AssertionError(
                "PortalPage ready locator requested before a dashboard open was set."
            )
        if self._internal_title:
            return self._iframe_phrase_locator(self._internal_title)
        return self._report_frame().locator(_VISUAL).filter(visible=True).first

    def _portal_home(self) -> str:
        """Portal shell origin. The landing button is rendered there."""
        parsed = urlparse(self.url)
        return f"{parsed.scheme}://{parsed.netloc}/"

    def _wait_for_shell_or_login(self) -> None:
        """Wait until the shell landing button or the SSO button is visible."""
        sign_in = self.page.get_by_role("button", name=re.compile(r"^התחברות$"))
        try:
            expect(self._all_products_control().or_(sign_in).first).to_be_visible(
                timeout=self.timeout
            )
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError as read_error:
            # A saved session can open a report directly, without the landing or
            # login button. login() checks the resulting state and navigates home.
            if self.page.is_closed() is True:
                raise ReadError(
                    "PortalPage._wait_for_shell_or_login: wait failed for portal shell or login: "
                    f"browser closed: {redact_read_error(read_error)}"
                ) from read_error
            return

    def _landing_control_visible(self) -> bool:
        return self.retry_with_backoff(
            lambda _retry_step: (self._all_products_control().is_visible(timeout=1500)),
            description='PortalPage._landing_control_visible: read for self._all_products_control()',
            retry_on=(PlaywrightError,),
        )

    def login(self) -> None:
        """Land on the portal shell and leave the login page. Does not open a product."""
        try:
            # commit returns when the document starts. domcontentloaded can
            # hang while an embedded report keeps the application URL busy.
            self.page.goto(self.url, wait_until="commit", timeout=15000)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"PortalPage.login: read for login: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        # commit can return before the התחברות button is painted.
        # Layer 0 skips SSO when that button is not visible yet.
        self._wait_for_shell_or_login()
        self._ensure_authenticated()
        if self._is_login_page():
            raise AssertionError(
                "Portal login did not leave the login page. "
                f"{self._page_debug_summary()}"
            )
        # A later visit to LOGIN_URL can open a report directly. The landing
        # button and the five tabs live on the portal home.
        if not self._landing_control_visible():
            try:
                self.page.goto(
                    self._portal_home(), wait_until="commit", timeout=20000
                )
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"PortalPage.login: read for login: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            self._wait_for_shell_or_login()
            if self._is_login_page():
                self._ensure_authenticated()

    def assert_landing_catalog_button(self) -> None:
        """Require the post-login catalog button. Does not click it."""
        label = settings.PORTAL_ALL_PRODUCTS_LABEL
        try:
            expect(self._all_products_control()).to_be_visible(timeout=self.timeout)
        except AssertionError as exc:
            raise AssertionError(
                f"'{label}' was not visible after login. {self._page_debug_summary()}"
            ) from exc

    def assert_shell_header(self) -> None:
        """Require the five tabs and the operational-environment filter."""
        self._require_shell_labels()
        for label in (*self._shell_tabs(), _FILTER_CAPTION):
            locator = (
                self._filter_locator()
                if label == _FILTER_CAPTION
                else self._tab_locator(label)
            )
            try:
                expect(locator).to_be_visible(timeout=self.timeout)
            except AssertionError as exc:
                raise AssertionError(
                    f"{label!r} was not visible. {self._page_debug_summary()}"
                ) from exc

    def enter_catalog_from_landing(self) -> None:
        """Click the landing button and wait until the catalog search box is up."""
        self.assert_landing_catalog_button()
        label = settings.PORTAL_ALL_PRODUCTS_LABEL
        self._click_even_if_hidden(self._all_products_control())
        try:
            self._portal_search_box().wait_for(state="visible", timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"'{label}' did not open the catalog search. "
                f"{self._page_debug_summary()}"
            ) from exc
        self.assert_shell_header()
        self.assert_no_error_banner(label)

    def open_shell_section(self, label: str) -> None:
        """Open one header tab and require a rendered section without an iframe."""
        self._require_shell_labels()
        if label not in self._shell_tabs():
            raise AssertionError(f"Unknown shell section {label!r}.")
        tab = self._tab_locator(label)
        try:
            expect(tab).to_be_visible(timeout=self.timeout)
        except AssertionError as exc:
            raise AssertionError(
                f"{label!r} was not visible. {self._page_debug_summary()}"
            ) from exc
        url_before = self.page.url
        snippets_before = (
            self._visible_snippets() if label == _TAB_TOOLS else set()
        )
        tab.click()
        self._wait_section_rendered(label, url_before, snippets_before)
        self.assert_shell_header()
        self.assert_no_error_banner(label)

    def _wait_section_rendered(
        self,
        label: str,
        url_before: str,
        snippets_before: set[str],
    ) -> None:
        """A section rendered when the shell shows it, or the click navigated.

        The live header links do not use aria-selected, and the page
        heading is the user name rather than the tab label.
        """
        pattern = _anchored(label)
        signals = (
            self.page.locator("[aria-selected='true']").filter(has_text=pattern),
            self.page.locator("[aria-current='page']").filter(has_text=pattern),
            self.page.locator("[aria-expanded='true']").filter(has_text=pattern),
            self.page.get_by_role("heading", name=pattern),
            self.page.get_by_role("menu"),
            self.page.get_by_role("dialog"),
        )
        for signal in signals:
            if self.retry_with_backoff(lambda _retry_step: (signal.first.is_visible(timeout=400)), description=f"PortalPage._wait_section_rendered: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                return
        if label == _TAB_CATALOG:
            if self.retry_with_backoff(lambda _retry_step: (self._portal_search_box().is_visible(timeout=1500)), description=f"PortalPage._wait_section_rendered: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                return
        # "כלים נוספים" opens a menu card inside the header, so the
        # signal is new visible text rather than a route change.
        if label == _TAB_TOOLS and self._menu_text_appeared(snippets_before):
            return
        if self.page.url != url_before:
            try:
                expect(self.page.locator("main").first).to_be_visible(timeout=self.timeout)
                return
            except AssertionError as exc:
                raise AssertionError(
                    f"{label!r} did not render. {self._page_debug_summary()}"
                ) from exc
        raise AssertionError(
            f"{label!r} did not render. {self._page_debug_summary()}"
        )

    def _visible_snippets(self) -> set[str]:
        """Short visible labels, including open shadow roots."""
        found = self.retry_with_backoff(
            lambda _retry_step: (self.page.evaluate(
                """() => {
                  const out = [];
                  const visit = (root) => {
                    if (!root || !root.querySelectorAll) return;
                    for (const el of root.querySelectorAll('*')) {
                      if (el.shadowRoot) visit(el.shadowRoot);
                      const box = el.getBoundingClientRect();
                      if (box.width < 8 || box.height < 8) continue;
                      if (box.width > 700 || box.height > 400) continue;
                      const text = (el.innerText || '').trim();
                      if (text && text.length <= 60) out.push(text);
                    }
                  };
                  visit(document.body);
                  return out;
                }"""
            )),
            description='PortalPage._visible_snippets: read for self.page',
            retry_on=(PlaywrightError,),
        )
        return {text for text in found if isinstance(text, str)}

    def _menu_text_appeared(self, snippets_before: set[str]) -> bool:
        """True when a tools click reveals a short label that was hidden."""
        def _read_attempt_E686(_retry_step):
            self.page.wait_for_function(
                """(before) => {
                  const seen = new Set(before);
                  let found = false;
                  const visit = (root) => {
                    if (!root || !root.querySelectorAll || found) return;
                    for (const el of root.querySelectorAll('*')) {
                      if (el.shadowRoot) visit(el.shadowRoot);
                      const box = el.getBoundingClientRect();
                      if (box.width < 8 || box.height < 8) continue;
                      if (box.width > 700 || box.height > 400) continue;
                      const text = (el.innerText || '').trim();
                      if (text && text.length <= 60 && !seen.has(text)) {
                        found = true;
                        return;
                      }
                    }
                  };
                  visit(document.body);
                  return found;
                }""",
                arg=sorted(snippets_before),
                timeout=3000,
            )
            return ("return", (True))
        _read_signal_E686 = self.retry_with_backoff(_read_attempt_E686, description=f"PortalPage._menu_text_appeared: read for snippets_before={redact_read_error(snippets_before)}", retry_on=(PlaywrightError,))
        if _read_signal_E686 is not None:
            return _read_signal_E686[1]

    def operational_environment_options(self) -> list[str]:
        """Read option labels from the environment filter. Does not select one."""
        control = self._filter_locator()
        try:
            expect(control).to_be_visible(timeout=self.timeout)
        except AssertionError as exc:
            raise AssertionError(
                f"{_FILTER_CAPTION!r} was not visible. {self._page_debug_summary()}"
            ) from exc
        if self._exposes_option_list(control):
            role = self.retry_with_backoff(
                lambda _retry_step: ((control.get_attribute("role") or "").lower()),
                description='PortalPage.operational_environment_options: read for control',
                retry_on=(PlaywrightError,),
            )
            try:
                if role != "listbox":
                    control.click()
                return self._visible_option_labels()
            finally:
                self.dismiss_overlay(options=ESCAPE_OVERLAY)
        # Split header: the caption is text, and the choices live on a combobox.
        combos = self.page.get_by_role("banner").get_by_role("combobox")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(combos.count(), 2)),
            description='PortalPage.operational_environment_options: read for combos',
            retry_on=(PlaywrightError,),
        )
        labels: list[str] = []
        for index in range(count):
            combo = combos.nth(index)
            try:
                if not combo.is_visible():
                    continue
                self._open_environment_combobox(combo)
                labels = self._visible_option_labels()
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"PortalPage.operational_environment_options: read for combo: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            finally:
                self.dismiss_overlay(options=ESCAPE_OVERLAY)
            if labels:
                return labels
        return []

    def _open_environment_combobox(self, combo: Locator) -> None:
        """Open the environment list. The selected label can cover the combobox input."""
        try:
            combo.click(timeout=5000)
            return
        except PlaywrightTimeoutError:
            # The selected environment label covers the combobox input.
            selection = self.page.locator("span.ant-select-selection-item").filter(
                has_text="סביבה מבצעית"
            )
            if selection.count() > 0 and selection.first.is_visible():
                selection.first.click(timeout=5000)
                return
            combo.click(force=True, timeout=5000)

    def _exposes_option_list(self, control: Locator) -> bool:
        role, popup, tag = self.retry_with_backoff(lambda _retry_step: (((control.get_attribute("role") or "").lower()), ((control.get_attribute("aria-haspopup") or "").lower()), ((control.evaluate("el => el.tagName") or "").lower())), description=f"PortalPage._exposes_option_list: read for control={redact_read_error(control)}", retry_on=(PlaywrightError,))
        if role in _LIST_ROLES or tag == "select":
            return True
        return popup in {"listbox", "menu", "true"}

    def _visible_option_labels(self) -> list[str]:
        labels: list[str] = []
        for role in ("option", "menuitem"):
            nodes = self.page.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description='PortalPage._visible_option_labels: read for nodes',
                retry_on=(PlaywrightError,),
            )
            if count == 0:
                continue
            for index in range(count):
                node = nodes.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    text = None
                def _read_attempt_E692(_retry_step):
                    nonlocal text
                    if not node.is_visible():
                        return ("continue", None)
                    text = (node.inner_text(timeout=1000) or "").strip()
                _read_signal_E692 = self.retry_with_backoff(_read_attempt_E692, description='PortalPage._visible_option_labels: read for node', retry_on=(PlaywrightError,))
                if _read_signal_E692 is not None:
                    if _read_signal_E692[0] == 'continue':
                        continue
                if text:
                    labels.append(text)
            if labels:
                return labels
        return labels

    def select_operational_environment(self, label: str) -> None:
        """Select one label previously read from the environment filter."""
        options = self.operational_environment_options()
        if label not in options:
            raise AssertionError(
                f"Operational environment {label!r} was not listed. Saw {options!r}. "
                f"{self._page_debug_summary()}"
            )
        self._filter_locator().click()
        choice = (
            self.page.get_by_role("option", name=_anchored(label))
            .or_(self.page.get_by_role("menuitem", name=_anchored(label)))
            .first
        )
        try:
            expect(choice).to_be_visible(timeout=self.timeout)
            choice.click()
        except AssertionError as exc:
            raise AssertionError(
                f"Operational environment {label!r} was not listed. Saw {options!r}. "
                f"{self._page_debug_summary()}"
            ) from exc

    def _is_arcgis_oauth_url(self, url: str) -> bool:
        """True for the ArcGIS Online authorize page, not Microsoft SSO."""
        lower = (url or "").lower()
        if "login.microsoftonline.com" in lower:
            return False
        return "arcgis.com" in lower and "oauth2/authorize" in lower

    def _remember_oauth_popup(self, popup: Page) -> None:
        """Keep the new page. Dismissal waits until the authorize URL is known."""
        if popup is self.page:
            return
        if popup not in self._oauth_pages:
            self._oauth_pages.append(popup)

    def _dismiss_oauth_popup(self, popup: Page) -> None:
        """Click בטל, or close the page, then return to the portal tab."""
        try:
            if popup.is_closed() or popup is self.page:
                return
            if not self._is_arcgis_oauth_url(popup.url or ""):
                return
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            # Cleanup failure: preserve an active error; otherwise fail because restoration did not complete.
            handle_cleanup_error(cleanup_error, f"PortalPage._dismiss_oauth_popup: cleanup for popup={redact_read_error(popup)}")
            return
        self._oauth_popup_dismissed = True
        if self._oauth_dismissed_at is None:
            self._oauth_dismissed_at = time.monotonic()
        cancel = popup.get_by_role("button", name=_OAUTH_CANCEL).first
        try:
            if cancel.is_visible(timeout=1500):
                cancel.click()
            elif not popup.is_closed():
                popup.close()
        except PlaywrightError:
            # Cleanup: if cancelling the ArcGIS popup fails, close that popup directly.
            try:
                if not popup.is_closed():
                    popup.close()
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                # Cleanup failure: preserve an active error; otherwise fail because restoration did not complete.
                handle_cleanup_error(cleanup_error, f"PortalPage._dismiss_oauth_popup: cleanup for popup={redact_read_error(popup)}")
        try:
            self.page.bring_to_front()
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            # Cleanup failure: preserve an active error; otherwise fail because restoration did not complete.
            handle_cleanup_error(cleanup_error, f"PortalPage._dismiss_oauth_popup: cleanup for popup={redact_read_error(popup)}")

    def _sweep_oauth_popups(self) -> None:
        """Close an ArcGIS authorize page once its URL is available."""
        seen: list[Page] = []
        candidates = list(self._oauth_pages) + list(self.page.context.pages)
        for candidate in candidates:
            if candidate is self.page or candidate in seen:
                continue
            seen.append(candidate)
            try:
                if candidate.is_closed():
                    continue
                url = candidate.url or ""
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                # Cleanup failure: preserve an active error; otherwise fail because restoration did not complete.
                handle_cleanup_error(cleanup_error, 'PortalPage._sweep_oauth_popups: cleanup for _sweep_oauth_popups')
                continue
            if url in {"", "about:blank"}:
                if candidate not in self._oauth_pages or id(candidate) in self._oauth_waited:
                    continue
                self._oauth_waited.add(id(candidate))
                try:
                    candidate.wait_for_url(
                        re.compile(r"arcgis\.com/.*oauth2/authorize", re.I),
                        timeout=3000,
                    )
                except PlaywrightTimeoutError as cleanup_error:
                    # A popup that does not reach ArcGIS OAuth may be Microsoft SSO.
                    # Leave other popups open; the following check only dismisses ArcGIS.
                    if self.page.is_closed() is True:
                        handle_cleanup_error(
                            cleanup_error, "PortalPage._sweep_oauth_popups: cleanup for closed browser"
                        )
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    # Cleanup failure: preserve an active error; otherwise fail because restoration did not complete.
                    handle_cleanup_error(cleanup_error, 'PortalPage._sweep_oauth_popups: cleanup for _sweep_oauth_popups')
            self._dismiss_oauth_popup(candidate)

    def _oauth_settled_reason(self) -> str | None:
        """How a dismissed authorize popup left the main tab, if that is already known."""
        if self._report_content_visible():
            if self._internal_title:
                return "internal title visible"
            return "report rendered"
        if arcgis_gate_visible(self.page, retry_page=self):
            return "secondary auth screen visible"
        if self._is_arcgis_oauth_url(self.page.url or ""):
            return _EXTERNAL_AUTH_REASON
        if self.retry_with_backoff(lambda _retry_step: (self.page.get_by_text(_EXPERIENCE_LOGIN).first.is_visible(timeout=500)), description='PortalPage._oauth_settled_reason: read for self.page.get_by_text(_EXPERIENCE_LOGIN).first', retry_on=(PlaywrightError,)):
            return _EXTERNAL_AUTH_REASON
        return None

    def open_dashboard(
        self,
        title: str,
        *,
        secondary_auth: bool,
        internal_title: str | None = None,
        external_auth: bool = False,
    ) -> None:
        """Open the catalog card for this title. Does not require the report header to match."""
        self.DASHBOARD_SEARCH_TERM = title
        self._secondary_auth = secondary_auth
        self._external_auth = external_auth
        self._oauth_popup_dismissed = False
        self._external_auth_pending = False
        self._oauth_pages = []
        self._oauth_dismissed_at = None
        self._oauth_waited: set[int] = set()
        cleaned = internal_title.strip() if isinstance(internal_title, str) else ""
        self._internal_title = cleaned or None
        self._dashboard_open = True
        handler = None
        if external_auth:

            def _on_popup(popup: Page) -> None:
                self._remember_oauth_popup(popup)

            handler = _on_popup
            self.page.context.on("page", handler)
            self._sweep_oauth_popups()
        open_error: Exception | None = None
        try:
            self._open_catalog_card()
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, LoadTimeoutError) and exc.description == "report ready":
                # Configured external-auth products may stop at the ArcGIS login.
                if external_auth and self._oauth_popup_dismissed:
                    self._external_auth_pending = True
                    return
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            open_error = exc
        finally:
            if handler is not None:
                try:
                    self.page.context.remove_listener("page", handler)
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    # Cleanup failure: preserve an active error; otherwise fail because restoration did not complete.
                    handle_cleanup_error(cleanup_error, f"PortalPage.open_dashboard: cleanup for title={redact_read_error(title)}")
                self._sweep_oauth_popups()
        if open_error is None:
            return
        iframe_miss = "iframe" in str(open_error).lower()
        if external_auth and self._oauth_popup_dismissed and iframe_miss:
            self._external_auth_pending = True
            return
        reason = "iframe not visible" if iframe_miss else "catalog card not opened"
        self.record_dashboard_status(title, status="fail", reason=reason)
        raise AssertionError(
            f"catalog_name={title!r} url={self.page.url!r} reason={reason!r}"
        ) from open_error

    def _open_catalog_card(self) -> None:
        """Search the catalog. If the card is missing, try the archive segment.

        Layer 0 already attempts archive, but its locator can hit a hidden
        archive option and skip the visible radio. This retry clicks that radio.
        """
        try:
            self._open_dashboard_via_portal_search()
            return
        except (ReadError, LoadTimeoutError) as read_error:
            # The archive contains the same product when the default catalog
            # cannot find it. Browser read errors and iframe failures propagate.
            if (
                isinstance(read_error, LoadTimeoutError)
                and read_error.description == "catalog"
                and self.page.is_closed() is not True
                and self._select_archive_segment()
            ):
                self._open_dashboard_via_portal_search()
                return
            raise
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            raise ReadError(f"PortalPage._open_catalog_card: read for _open_catalog_card: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def _select_archive_segment(self) -> bool:
        """Select ארכיון. The radio is often hidden; the visible control is the option."""
        name = re.compile(r"^\s*ארכיון\s*$")
        radio = self.page.get_by_role("radio", name=name).first
        if self.retry_with_backoff(lambda _retry_step: (radio.count() > 0 and radio.is_checked()), description='PortalPage._select_archive_segment: read for radio', retry_on=(PlaywrightError,)):
            return True
        candidates = (
            self.page.get_by_role("option", name=name),
            self.page.get_by_role("tab", name=name),
            self.page.get_by_text(name),
            self.page.get_by_role("radio", name=name),
        )
        for candidate in candidates:
            target = candidate.first
            try:
                if target.count() == 0:
                    continue
                if target.is_visible():
                    target.click()
                else:
                    target.click(force=True)
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"PortalPage._select_archive_segment: read for target: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            def _read_attempt_E705(_retry_step):
                expect(radio).to_be_checked(timeout=3000)
                print("\n[nav] אין תוצאות ב'קטלוג' — עוברים ל'ארכיון'...\n")
                return ("return", (True))
            _read_signal_E705 = self.retry_with_backoff(_read_attempt_E705, description='PortalPage._select_archive_segment: read for _select_archive_segment', retry_on=(PlaywrightError, AssertionError,))
            if _read_signal_E705 is not None:
                return _read_signal_E705[1]
        return False

    def _banner_text(self, root) -> str | None:
        """Short alert or status text. A long visual is not a banner."""
        for role in ("alert", "status"):
            nodes = root.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 8)),
                description=f"PortalPage._banner_text: read for root={redact_read_error(root)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = nodes.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    text = None
                def _read_attempt_E707(_retry_step):
                    nonlocal text
                    if not node.is_visible():
                        return ("continue", None)
                    text = (node.inner_text(timeout=1000) or "").strip()
                _read_signal_E707 = self.retry_with_backoff(_read_attempt_E707, description=f"PortalPage._banner_text: read for root={redact_read_error(root)}", retry_on=(PlaywrightError,))
                if _read_signal_E707 is not None:
                    if _read_signal_E707[0] == 'continue':
                        continue
                if not text or len(text) > 240:
                    continue
                if _STATUS_TOKEN.search(text) or any(
                    phrase in text for phrase in _BANNER_PHRASES
                ):
                    return text
        return None

    def assert_no_error_banner(self, context: str) -> None:
        """Fail when a short alert or status shows an HTTP or portal error."""
        banner = self._banner_text(self.page)
        if banner is None and self._wait_for_dashboard_iframe(timeout=1000):
            banner = self._banner_text(self._report_frame())
        if banner is None:
            return
        if self._dashboard_open and context == getattr(self, "DASHBOARD_SEARCH_TERM", None):
            self.record_dashboard_status(context, status="fail", reason="error banner")
            raise AssertionError(
                f"catalog_name={context!r} url={self.page.url!r} "
                f"reason='error banner' banner={banner!r}"
            )
        raise AssertionError(
            f"Error banner while checking {context!r}: {banner!r}. "
            f"{self._page_debug_summary()}"
        )

    def assert_dashboard_loaded(
        self,
        title: str,
        *,
        internal_title: str | None = None,
    ) -> str:
        """Iframe up and the report rendered, or the ArcGIS sign-in screen shown.

        A secondary-auth product passes when its sign-in dialog is visible.
        This check does not click that dialog or enter credentials.
        """
        cleaned = internal_title.strip() if isinstance(internal_title, str) else ""
        if cleaned:
            self._internal_title = cleaned
        if self._external_auth:
            self._sweep_oauth_popups()
        if self._external_auth and self._oauth_popup_dismissed:
            settled = self._oauth_settled_reason()
            if settled is not None:
                return settled
            if self._external_auth_pending:
                return _EXTERNAL_AUTH_REASON
        if not self._wait_for_dashboard_iframe():
            if self._external_auth and self._oauth_popup_dismissed:
                return _EXTERNAL_AUTH_REASON
            self._fail_dashboard(title, "iframe not visible")
        self.assert_no_error_banner(title)
        render_timeout = settings.LOAD_TIMEOUT_MS
        if self._secondary_auth:
            return self._wait_for_gate_or_report(title, render_timeout)
        busy = self._report_frame().locator(_BUSY).filter(visible=True)
        try:
            expect(busy).to_have_count(0, timeout=render_timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            if self._external_auth and self._oauth_popup_dismissed:
                return _EXTERNAL_AUTH_REASON
            self._fail_dashboard(title, "spinner still visible", cause=exc)
        if self._internal_title:
            phrase = self._iframe_phrase_locator(self._internal_title)
            try:
                expect(phrase).to_be_visible(timeout=render_timeout)
            except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
                if isinstance(exc, (ReadError, LoadTimeoutError)):
                    raise
                self._fail_dashboard(title, "internal title not visible", cause=exc)
            return "internal title visible"
        visuals = self._report_frame().locator(_VISUAL).filter(visible=True)
        try:
            expect(visuals.first).to_be_visible(timeout=render_timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            if self._external_auth and self._oauth_popup_dismissed:
                return _EXTERNAL_AUTH_REASON
            self._fail_dashboard(title, "report visuals did not render", cause=exc)
        return "report rendered"

    def _wait_for_gate_or_report(self, title: str, render_timeout: int) -> str:
        """Pass when the ArcGIS sign-in screen or the report content is visible."""
        deadline = time.monotonic() + render_timeout / 1000
        while time.monotonic() < deadline:
            if self._external_auth:
                self._sweep_oauth_popups()
            if arcgis_gate_visible(self.page, retry_page=self):
                return "secondary auth screen visible"
            if self._report_content_visible():
                if self._internal_title:
                    return "internal title visible"
                return "report rendered"
            if (
                self._external_auth
                and self._oauth_popup_dismissed
                and self._oauth_dismissed_at is not None
                and time.monotonic() - self._oauth_dismissed_at >= 5
            ):
                return _EXTERNAL_AUTH_REASON
            self.page.wait_for_timeout(400)
        if self._external_auth and self._oauth_popup_dismissed:
            return _EXTERNAL_AUTH_REASON
        reason = (
            "internal title not visible"
            if self._internal_title
            else "report visuals did not render"
        )
        self._fail_dashboard(title, reason)
        return reason

    def _report_content_visible(self) -> bool:
        if self._internal_title:
            target = self._iframe_phrase_locator(self._internal_title)
        else:
            target = self._report_frame().locator(_VISUAL).filter(visible=True).first
        return self.retry_with_backoff(
            lambda _retry_step: (target.is_visible()),
            description='PortalPage._report_content_visible: read for target',
            retry_on=(PlaywrightError,),
        )

    def _fail_dashboard(
        self,
        title: str,
        reason: str,
        *,
        cause: BaseException | None = None,
    ) -> None:
        self.record_dashboard_status(title, status="fail", reason=reason)
        message = f"catalog_name={title!r} url={self.page.url!r} reason={reason!r}"
        if cause is None:
            raise AssertionError(message)
        raise AssertionError(message) from cause

    def record_dashboard_status(
        self,
        catalog_name: str,
        *,
        status: str,
        reason: str,
    ) -> None:
        """Write one catalog-row line to the run report when a report is active."""
        report = get_current_report()
        if report is None:
            return
        report.log_ui(
            f"catalog_name={catalog_name!r} url={self.page.url!r} "
            f"status={status} reason={reason}"
        )

    def back_to_catalog(self) -> None:
        """Return through the catalog tab. Does not use the landing button."""
        tab = self._tab_locator(_TAB_CATALOG)
        try:
            expect(tab).to_be_visible(timeout=self.timeout)
        except AssertionError as exc:
            raise AssertionError(
                f"'קטלוג' was not visible. {self._page_debug_summary()}"
            ) from exc
        tab.click()
        try:
            self._portal_search_box().wait_for(state="visible", timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"'קטלוג' was not visible. {self._page_debug_summary()}"
            ) from exc
        self.assert_no_error_banner(_TAB_CATALOG)
        self._dashboard_open = False
