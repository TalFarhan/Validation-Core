"""Mass Events report page. Portal chrome stays on ReportShell."""

from __future__ import annotations

from datetime import datetime, timedelta
import re
import time

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Frame, Locator, Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config.settings import settings
from core.errors import LoadTimeoutError, ReadError, handle_cleanup_error, redact_read_error
from core.portal.page import ReportShell
import pages.secondary_auth as secondary_auth

_BIDI = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
_NUMBER = re.compile(r"-?\d[\d,.\u00a0\u202f]*")
_FILTER_NAMES = {
    "date": "בחר תאריך התחלה",
    "guidance_area": "בחר אזור הנחייה",
    "district": "בחר מחוז",
    "sub_district": "בחר נפה",
    "authority": "בחר רשות",
    "participants_min": "מספר משתתפים",
    "participants_max": "מספר משתתפים",
    "defense_policy": "בחר מדיניות התגוננות",
    "event_status": "סטטוס אירוע",
    "institution": "בחר מוסד",
}
_HEADER_KEYS = {
    "אזור הנחייה": "guidance_area",
    "מחוז": "district",
    "נפה": "sub_district",
    "רשות": "authority",
    "יישוב": "settlement",
    "מיקום": "location",
    "שטח פתוח או מבנה": "open_area_or_structure",
    "מדיניות התגוננות": "defense_policy",
    "מוסד": "institution",
    "פעילות": "activity",
    "תאריך פעילות": "activity_date",
    "שם אירוע": "name",
    "תחילת אירוע": "start_time",
    "סיום אירוע": "end_time",
    "כמות ימים": "duration_days",
    "מספר משתתפים": "participants",
    "התרעות 48 שעות אחרונות": "alerts_last_48h",
    "התרעות ב48 שעות אחרונות": "alerts_last_48h",
    "סטטוס": "status",
    "האם כולל לינה": "includes_overnight",
    "האם הוחרג?": "excepted",
    "הערות": "notes",
}
_INT_FIELDS = {
    "participants",
    "alerts_last_48h",
    "duration_days",
}
_HEBREW_MONTHS = (
    "",
    "ינואר",
    "פברואר",
    "מרץ",
    "אפריל",
    "מאי",
    "יוני",
    "יולי",
    "אוגוסט",
    "ספטמבר",
    "אוקטובר",
    "נובמבר",
    "דצמבר",
)
_HEBREW_WEEKDAYS = (
    "יום שני",
    "יום שלישי",
    "יום רביעי",
    "יום חמישי",
    "יום שישי",
    "יום שבת",
    "יום ראשון",
)
_DISPLAY_DATE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
_DEFAULT_DATE_TOKENS = {"", "today", "current", "default"}
_ARCGIS_UPDATE_PHRASES = (
    "הדשבורד עודכן לאחרונה ב:",
    "עודכן לאחרונה",
    "מועד רענון",
    "מועד עדכון",
    "Last updated",
    "Last Updated",
    "Data updated",
    "Updated:",
)
_UPDATE_DATETIME = re.compile(
    r"(\d{1,4}[./-]\d{1,2}[./-]\d{1,4}"
    r"(?:\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AaPp][Mm])?)?)"
)
_UPDATE_FORMATS = (
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %I:%M:%S %p",
    "%d/%m/%Y %I:%M %p",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M",
    "%d.%m.%Y %H:%M:%S",
    "%d.%m.%Y %H:%M",
    "%d.%m.%Y",
    "%d/%m/%Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d",
)


def _plain(raw) -> str:
    text = "" if raw is None else str(raw)
    for mark in _BIDI:
        text = text.replace(mark, "")
    return (
        text.replace("\u05f4", '"')
        .replace("״", '"')
        .replace('\\"', '"')
        .strip()
    )


def _compact(raw) -> str:
    return re.sub(r"\s+", "", _plain(raw))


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


def _first_half_if_doubled(text: str) -> str:
    plain = _plain(text)
    compact = _compact(plain)
    if len(compact) >= 2 and len(compact) % 2 == 0:
        half = len(compact) // 2
        if compact[:half] == compact[half:]:
            recovered = _painted_span(plain, compact[:half])
            if recovered:
                return recovered
    half = len(plain) // 2
    if half and _plain(plain[:half]) == _plain(plain[half:]):
        return _plain(plain[:half])
    return plain


def _dedupe_repeat(text: str) -> str:
    """ArcGIS indicator cards often paint the same phrase twice."""
    plain = _first_half_if_doubled(text)
    # Cards may repeat the label, then repeat the description.
    parts = plain.split()
    if len(parts) >= 4:
        for size in range(1, len(parts) // 2 + 1):
            head = " ".join(parts[:size])
            rest = " ".join(parts[size:])
            if _compact(rest).startswith(_compact(head)):
                rest = rest[len(_painted_span(rest, head) or head):].strip()
                return _plain(f"{head} {_first_half_if_doubled(rest)}".strip())
    return plain


def _painted_span(haystack: str, needle: str) -> str:
    """Return the painted substring whose compacted form matches ``needle``."""
    source = _plain(haystack)
    compact_source = _compact(source)
    compact_needle = _compact(needle)
    if not compact_needle or compact_needle not in compact_source:
        return ""
    start_compact = compact_source.index(compact_needle)
    end_compact = start_compact + len(compact_needle)
    seen = 0
    start = None
    end = None
    for index, char in enumerate(source):
        if char.isspace():
            continue
        if seen == start_compact and start is None:
            start = index
        seen += 1
        if seen == end_compact:
            end = index + 1
            break
    if start is None or end is None:
        return ""
    return source[start:end].strip()


class MassEventsPage(ReportShell):
    DASHBOARD_SEARCH_TERM = "תמ״צ אירועים המוניים"

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.LOGIN_URL or settings.DASHBOARD_URL
        self._filter_names: dict[str, str] = {}
        self._screen_title = ""

    def _raise_read(self, reader: str, target: str, read_error: BaseException) -> None:
        if isinstance(read_error, (ReadError, LoadTimeoutError)):
            raise read_error
        raise ReadError(
            f"MassEventsPage.{reader}: read for {target}: "
            f"{type(read_error).__name__}: {redact_read_error(read_error)}"
        ) from read_error

    def _title_variants(self) -> tuple[str, ...]:
        return (
            self.DASHBOARD_SEARCH_TERM,
            'תמ"צ אירועים המוניים',
            "תמ״צ אירועים המוניים",
            'תמ"ץ אירועים המוניים',
        )

    def _content_frame(self):
        """Frame that currently paints the Mass Events dashboard."""
        ranked = []
        for frame in self.page.frames:
            try:
                if frame.is_detached():
                    continue
            except Exception:
                continue
            url = ""
            try:
                url = (frame.url or "").lower()
            except Exception:
                url = ""
            if "dashboards" in url:
                ranked.append((0, frame))
                continue
            if "maps.arcgis.com" in url:
                ranked.append((1, frame))
                continue
            for phrase in (
                *self._title_variants(),
                "פעילויות מוקד טבע",
                "אירועים המוניים",
            ):
                try:
                    if frame.get_by_text(phrase, exact=False).count() > 0:
                        ranked.append((1, frame))
                        break
                except Exception:
                    continue
        if not ranked:
            return None
        ranked.sort(key=lambda item: item[0])
        return ranked[0][1]

    def _host(self):
        return self._content_frame() or self._report_frame()

    def _report_frame(self):
        found = self._content_frame()
        if found is not None:
            return found
        return super()._report_frame()

    def _report_ready_locator(self):
        # Playwright rejects FrameLocator.or_(nested FrameLocator). Bind to
        # the portal iframe; nested ArcGIS text is resolved after ready.
        host = super()._report_frame()
        phrases = (
            *self._title_variants(),
            "פעילויות מוקד טבע",
            "אירועים המוניים",
        )
        ready = host.get_by_text(phrases[0], exact=False)
        for phrase in phrases[1:]:
            ready = ready.or_(host.get_by_text(phrase, exact=False))
        ready = ready.or_(host.get_by_role("tab", name="פעילויות מוקד טבע"))
        ready = ready.or_(host.get_by_role("tab", name="אירועים המוניים"))
        return ready

    def _dismiss_user_notice(self) -> None:
        hosts = []
        found = self._content_frame()
        if found is not None:
            hosts.append(found)
        hosts.append(super()._report_frame())
        names = (
            "מסכים, כניסה לדשבורד",
            "הבנתי",
            "אישור",
            "סגור",
            "Close",
            "OK",
        )
        for host in hosts:
            for name in names:
                button = host.get_by_role("button", name=name)
                try:
                    if button.count() and button.first.is_visible():
                        button.first.click(timeout=1500)
                        return
                except Exception:
                    continue

    def before_report_ready_check(self) -> None:
        self._dismiss_user_notice()

    def after_navigate(self) -> None:
        self._dismiss_user_notice()

    def _bypass_secondary_auth(self) -> None:
        """Keep the ArcGIS popup alive. The shared tab policy otherwise closes
        postSignIn and navigates the portal tab onto that blank callback page.
        """
        root = secondary_auth.arcgis_root(
            self.page,
            timeout_ms=settings.LOAD_TIMEOUT_MS,
            retry_page=self,
        )
        if root is None:
            # The shared flow is a no-op when the ArcGIS dialog is absent, and
            # it keeps the gated-dashboard unit dispatch on this public helper.
            secondary_auth.bypass_secondary_auth(self.page, retry_page=self)
            return

        page = self.page
        original_goto = page.goto
        original_close = Page.close

        def guarded_goto(url, *args, **kwargs):
            text = str(url or "")
            if "arcgis.com" in text or "postSignIn" in text:
                return None
            return original_goto(url, *args, **kwargs)

        def guarded_close(target, *args, **kwargs):
            try:
                url = target.url or ""
            except Exception:
                url = ""
            if target is not page and (
                "arcgis.com" in url
                or "postSignIn" in url
                or url in {"", "about:blank"}
            ):
                return None
            return original_close(target, *args, **kwargs)

        page.goto = guarded_goto
        Page.close = guarded_close
        try:
            try:
                popup = secondary_auth.confirm_arcgis_dialog(page, root, retry_page=self)
            except LoadTimeoutError:
                # PR #7 continued when the ArcGIS popup never reached
                # domcontentloaded. A reused session can finish on postSignIn
                # and paint the dashboard while that wait is still failing.
                popup = self._opened_secondary_auth_tab(page)
                if self._mass_events_ready():
                    return
                if popup is None:
                    raise
            auth_tab = popup if popup is not None else secondary_auth.agamim_auth_tab(
                page.context, page, retry_page=self
            )
            work = root if auth_tab is page else auth_tab
            try:
                focus_target = page if isinstance(work, Frame) else work
                focus_target.bring_to_front()
            except PlaywrightError as read_error:
                raise ReadError(
                    "MassEventsPage._bypass_secondary_auth: read for authentication screen: "
                    f"{type(read_error).__name__}: {redact_read_error(read_error)}"
                ) from read_error
            secondary_auth.choose_account_type(work, retry_page=self)
            work = self._choose_visible_secondary_account(page, work)
            secondary_auth.choose_account(work, retry_page=self)
            secondary_auth.enter_password(work, page, retry_page=self)
            secondary_auth.choose_sms_verification(work, retry_page=self)
            secondary_auth.complete_otp(work, page, retry_page=self)
            try:
                page.bring_to_front()
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(
                    cleanup_error,
                    "MassEventsPage._bypass_secondary_auth: cleanup for portal tab focus",
                )
        finally:
            page.goto = original_goto
            Page.close = original_close
            for extra in list(page.context.pages):
                if extra is page:
                    continue
                try:
                    url = extra.url or ""
                except Exception:
                    url = ""
                if extra.is_closed():
                    continue
                if "postSignIn" in url or url in {"", "about:blank"}:
                    try:
                        extra.close()
                    except Exception:
                        pass

    def _opened_secondary_auth_tab(self, page: Page):
        """Return the extra ArcGIS/Microsoft tab left open after confirm."""
        for candidate in reversed(page.context.pages):
            if candidate is page:
                continue
            try:
                if candidate.is_closed():
                    continue
                url = (candidate.url or "").lower()
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read(
                    "_opened_secondary_auth_tab",
                    "authentication tab",
                    read_error,
                )
            if (
                url in {"", "about:blank"}
                or "arcgis" in url
                or "agamim" in url
                or "postsignin" in url
                or "microsoftonline" in url
                or "login.live.com" in url
            ):
                return candidate
        return None

    def _secondary_auth_targets(self, page: Page, work) -> list:
        """Open ArcGIS/Microsoft surfaces that may paint the account picker."""
        targets = []
        seen = set()
        candidates = [work, *page.context.pages]
        for candidate in candidates:
            host = page if isinstance(candidate, Frame) else candidate
            if host is None or id(host) in seen:
                continue
            seen.add(id(host))
            try:
                if getattr(host, "is_closed", lambda: False)():
                    continue
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read(
                    "_secondary_auth_targets",
                    "authentication tab",
                    read_error,
                )
            targets.append(host)
        return targets

    def _choose_visible_secondary_account(self, page: Page, work):
        """Select the live Microsoft account tile when it paints go.agamimp.net.

        The shared helper looks for the configured mailbox. After the account-type
        click the newest sign-in tab can still be empty while an earlier tab
        already paints ``בחר חשבון`` and ``go.agamimp.net``.
        """
        deadline = time.monotonic() + settings.LOAD_TIMEOUT_MS / 1000
        while time.monotonic() < deadline:
            for target in self._secondary_auth_targets(page, work):
                tile = target.get_by_text("go.agamimp.net", exact=False)
                password = target.locator("input[type='password']")
                try:
                    if tile.count() and tile.first.is_visible():
                        tile.first.click()
                        return target
                    if password.count() and password.first.is_visible():
                        return target
                except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                    self._raise_read(
                        "_choose_visible_secondary_account",
                        "secondary-auth account tile",
                        read_error,
                    )
            if self._mass_events_ready():
                return work
            page.wait_for_timeout(250)
        return work

    def _ensure_authenticated(self) -> None:
        """Portal MSAL tokens live in sessionStorage, so a new context shows login.

        Layer 0 clicks התחברות once and then pauses on the Microsoft account
        picker. This report completes that picker with the already signed-in
        go.agamimp.net account, then falls back to the Layer 0 path.
        """
        if self._dashboard_ready() or not self._is_login_page():
            return
        if self._complete_portal_account_picker():
            return
        super()._ensure_authenticated()

    def _complete_portal_account_picker(self) -> bool:
        button = self._hitachbrut_button()
        try:
            with self.page.context.expect_page(
                timeout=settings.LOAD_TIMEOUT_MS
            ) as popup_info:
                button.click()
            popup = popup_info.value
        except Exception:
            return False
        account = popup.get_by_text("go.agamimp.net", exact=False)
        try:
            account.first.wait_for(state="visible", timeout=settings.LOAD_TIMEOUT_MS)
            account.first.click()
        except Exception:
            return False
        stay = popup.get_by_role("button", name=re.compile(r"^(Yes|כן)$"))
        try:
            if stay.count() and stay.first.is_visible():
                stay.first.click()
        except Exception:
            pass
        try:
            expect(self._hitachbrut_button()).to_be_hidden(
                timeout=settings.LOAD_TIMEOUT_MS
            )
        except Exception:
            return not self._is_login_page()
        try:
            self.page.context.storage_state(path=settings.AUTH_FILE)
        except Exception:
            pass
        return True

    def _mass_events_ready(self) -> bool:
        frame = self._content_frame()
        hosts = [frame] if frame is not None else []
        hosts.append(self.page)
        for host in hosts:
            for phrase in ("אירועים המוניים", "פעילויות מוקד טבע"):
                try:
                    if host.get_by_text(phrase, exact=False).count() > 0:
                        return True
                except Exception:
                    continue
        return False

    def _dashboard_ready(self) -> bool:
        return self._mass_events_ready()

    def _wait_until_mass_events_ready(self) -> None:
        deadline = time.monotonic() + settings.LOAD_TIMEOUT_MS / 1000
        while time.monotonic() < deadline:
            self.before_report_ready_check()
            if self._mass_events_ready():
                return
            frame = self._content_frame()
            host = frame if frame is not None else self.page
            try:
                host.get_by_text("אירועים המוניים", exact=False).first.wait_for(
                    state="visible", timeout=1000
                )
            except Exception:
                continue
        raise LoadTimeoutError(
            "report ready",
            steps_ms=[settings.LOAD_TIMEOUT_MS],
            cause=AssertionError(self._page_debug_summary()),
        )

    def navigate(self, *, force_reload: bool = False) -> None:
        """Open the ArcGIS dashboard. Ready means a Mass Events tab is painted."""
        if not force_reload and self._mass_events_ready():
            self.after_navigate()
            return
        try:
            self.page.goto(self.url, wait_until="domcontentloaded")
        except PlaywrightTimeoutError as exc:
            raise LoadTimeoutError(
                "portal navigation",
                steps_ms=[settings.LOAD_TIMEOUT_MS],
                cause=exc,
            ) from exc
        login_button = self._hitachbrut_button()
        try:
            login_button.wait_for(state="visible", timeout=8000)
            on_login = True
        except Exception:
            on_login = self._is_login_page()
        if on_login:
            if not self._complete_portal_account_picker():
                self._ensure_authenticated()
        if not self._mass_events_ready():
            self._open_dashboard_via_portal_search()
        self._bypass_secondary_auth()
        try:
            self._wait_until_mass_events_ready()
        except LoadTimeoutError:
            # The shared tab policy can close the ArcGIS postSignIn tab
            # before the dashboard paints. Re-open once the ArcGIS cookies exist.
            self._reopen_mass_events_report()
            self._bypass_secondary_auth()
            self._wait_until_mass_events_ready()
        self.after_navigate()

    def _reopen_mass_events_report(self) -> None:
        try:
            self.page.goto(self.url, wait_until="domcontentloaded")
        except PlaywrightTimeoutError as exc:
            raise LoadTimeoutError(
                "portal navigation",
                steps_ms=[settings.LOAD_TIMEOUT_MS],
                cause=exc,
            ) from exc
        login_button = self._hitachbrut_button()
        try:
            login_button.wait_for(state="visible", timeout=5000)
            on_login = True
        except Exception:
            on_login = self._is_login_page()
        if on_login:
            if not self._complete_portal_account_picker():
                self._ensure_authenticated()
        if not self._mass_events_ready():
            self._open_dashboard_via_portal_search()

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
        last_error = None
        try:
            text = _plain(locator.text_content(timeout=2000))
            if text:
                return text
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            last_error = read_error
        try:
            text = _plain(locator.inner_text(timeout=2000))
            if text:
                return text
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            last_error = read_error
        try:
            snapshot = locator.aria_snapshot(timeout=2000)
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_visible_text", "locator text", last_error or read_error)
        if not isinstance(snapshot, str) or not snapshot.strip():
            return ""
        pieces = []
        for line in snapshot.splitlines():
            stripped = line.strip()
            if stripped.startswith("- "):
                stripped = stripped[2:].strip()
            if re.match(r"^[A-Za-z][\w-]*:\s*", stripped):
                stripped = stripped.split(":", 1)[1].strip()
            elif " " in stripped:
                role, rest = stripped.split(" ", 1)
                if role.replace("-", "").replace("_", "").isalnum():
                    stripped = rest.strip()
            stripped = re.sub(r"\[level=\d+\]", "", stripped)
            stripped = stripped.replace('\\"', '"').replace("\\'", "'")
            stripped = stripped.strip().strip('"')
            if stripped:
                pieces.append(stripped)
        return _plain(" ".join(pieces))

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
        self._dismiss_user_notice()
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, PlaywrightTimeoutError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("wait_for_screen_idle", "spinner", read_error)
        loading = frame.get_by_role("progressbar", name="טוען...")
        try:
            if loading.count() > 0:
                expect(loading.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, PlaywrightTimeoutError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("wait_for_screen_idle", "progressbar", read_error)
        target = title or self._screen_title or self.DASHBOARD_SEARCH_TERM
        for variant in (*self._quote_variants(target), *self._title_variants()):
            tab = frame.get_by_role("tab", name=variant)
            try:
                if tab.count() > 0:
                    expect(tab.first).to_be_visible(timeout=self.timeout)
                    return
            except Exception:
                continue
        last_error = None
        for variant in (*self._quote_variants(target), *self._title_variants()):
            try:
                expect(frame.get_by_text(variant, exact=False).first).to_be_visible(
                    timeout=self.timeout
                )
                return
            except (PlaywrightError, PlaywrightTimeoutError, AssertionError) as exc:
                last_error = exc
        raise LoadTimeoutError(
            f"screen title {target}",
            steps_ms=[self.timeout],
            cause=last_error,
        )

    def open_screen(self, title: str) -> None:
        """Open the report page named by ``title``."""
        self._screen_title = title
        self.wait_for_screen_idle(self.DASHBOARD_SEARCH_TERM)
        frame = self._report_frame()
        opened = False
        for variant in self._quote_variants(title):
            tab = frame.get_by_role("tab", name=variant)
            try:
                if tab.count() > 0:
                    tab.first.click()
                    opened = True
                    break
            except Exception:
                continue
        if not opened and not self._click_phrase(title):
            raise AssertionError(
                f"screen title {title!r}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        self.wait_for_screen_idle(title)

    def _filter_article(self, key: str):
        name = _FILTER_NAMES.get(key)
        if not name:
            return None
        frame = self._report_frame()
        article = frame.get_by_role("article", name=name)
        try:
            if article.count() > 0:
                return article.first
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_filter_article", name, read_error)
        return None

    def _filter_painted_value(self, key: str) -> str:
        article = self._filter_article(key)
        if article is None:
            return ""
        text = self._visible_text(article)
        prefix = _FILTER_NAMES.get(key, "")
        if prefix and _plain(text).startswith(_plain(prefix)):
            text = _plain(text)[len(_plain(prefix)):].strip()
        elif prefix:
            span = _painted_span(text, prefix)
            if span:
                text = _plain(text).replace(span, "", 1).strip()
        return text

    def _option_locator(self, value: str):
        frame = self._report_frame()
        option = None
        for variant in self._quote_variants(value):
            candidate = (
                frame.get_by_role("listitem", name=variant, exact=True)
                .or_(frame.get_by_role("gridcell", name=variant, exact=True))
                .or_(frame.get_by_role("row", name=variant, exact=True))
                .or_(frame.get_by_text(variant, exact=True))
            )
            option = candidate if option is None else option.or_(candidate)
        return option

    def _is_all_items_value(self, value: str) -> bool:
        return _plain(value).startswith("כלל ")

    def _filter_has_no_choices(self, current: str) -> bool:
        painted = _plain(current)
        return (not painted) or painted == "אין נתונים" or "אין נתונים" in painted

    def clear_guidance_area(self) -> None:
        """Clear the region filter so the unfiltered all-areas count can be read."""
        article = self._filter_article("guidance_area")
        if article is None:
            raise AssertionError(
                "filters.guidance_area: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        current = _plain(self._filter_painted_value("guidance_area"))
        if not current or self._is_all_items_value(current) or "כלל" in current:
            return
        clear = article.get_by_role("button", name="נקה בחירה")
        try:
            if clear.count() > 0 and clear.first.is_visible():
                clear.first.click()
                self.wait_for_screen_idle(self._screen_title)
                return
        except Exception:
            pass
        article.click()
        option = self._option_locator("כלל אזורי ההנחייה")
        try:
            if option.count() > 0 and option.first.is_visible():
                option.first.click()
        except Exception:
            pass
        self.page.keyboard.press("Escape")
        self.wait_for_screen_idle(self._screen_title)

    def _select_dropdown(self, key: str, value: str) -> None:
        current = self._filter_painted_value(key)
        if _plain(value) and (
            _plain(value) == _plain(current) or _plain(value) in _plain(current)
        ):
            return
        if self._is_all_items_value(value) and (
            self._filter_has_no_choices(current) or self._is_all_items_value(current)
        ):
            return
        article = self._filter_article(key)
        if article is None:
            raise AssertionError(
                f"filters.{key}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        article.click()
        option = self._option_locator(str(value))
        try:
            expect(option.first).to_be_visible(timeout=self.timeout)
        except Exception:
            self.page.keyboard.press("Escape")
            current = self._filter_painted_value(key)
            if self._is_all_items_value(value) and self._filter_has_no_choices(current):
                return
            raise
        option.first.click()
        self.page.keyboard.press("Escape")
        self.wait_for_screen_idle(self._screen_title)

    def _apply_participants_range(self, minimum, maximum) -> None:
        painted_min = self._read_filter_value("participants_min")
        painted_max = self._read_filter_value("participants_max")
        if painted_min == minimum and painted_max == maximum:
            return
        article = self._filter_article("participants_min")
        if article is None:
            raise AssertionError(
                "filters.participants_min: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        article.click()
        frame = self._report_frame()
        inputs = frame.locator("input")
        try:
            count = inputs.count()
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_apply_participants_range", "participant inputs", read_error)
        filled = 0
        targets = (minimum, maximum)
        for index in range(count):
            field = inputs.nth(index)
            try:
                if not field.is_visible():
                    continue
            except Exception:
                continue
            if filled >= 2:
                break
            field.click()
            field.fill(str(targets[filled]))
            field.press("Enter")
            filled += 1
        self.page.keyboard.press("Escape")
        self.wait_for_screen_idle(self._screen_title)

    def _parse_display_date(self, raw) -> datetime | None:
        match = _DISPLAY_DATE.search(_plain(raw))
        if not match:
            return None
        day, month, year = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
        try:
            return datetime(year, month, day)
        except ValueError:
            return None

    def _parse_requested_date(self, raw) -> datetime | None:
        text = _plain(raw).replace("ומעלה", "").strip()
        if text.lower() in _DEFAULT_DATE_TOKENS:
            return None
        parsed = self._parse_display_date(text)
        if parsed is not None:
            return parsed
        for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        return None

    def calendar_day_label(self, value) -> str:
        """Map a day to the ArcGIS calendar cell label."""
        parsed = value if isinstance(value, datetime) else self._parse_requested_date(value)
        if parsed is None:
            raise AssertionError(f"date {value!r}: העוגן לא נמצא ולכן הבלוק לא נבדק")
        weekday = _HEBREW_WEEKDAYS[parsed.weekday()]
        month = _HEBREW_MONTHS[parsed.month]
        return f"{weekday}, {parsed.day} ב{month} {parsed.year}"

    def _date_matches(self, painted, requested) -> bool:
        left = self._parse_display_date(painted)
        right = requested if isinstance(requested, datetime) else self._parse_requested_date(requested)
        return left is not None and right is not None and left.date() == right.date()

    def _calendar_root(self):
        frame = self._report_frame()
        candidates = (
            frame.get_by_role("dialog"),
            frame.locator("[class*='calendar'], [class*='Calendar']"),
            frame.get_by_role("grid"),
        )
        for candidate in candidates:
            try:
                if candidate.count() > 0 and candidate.first.is_visible():
                    return candidate.first
            except Exception:
                continue
        return frame

    def _calendar_is_open(self) -> bool:
        frame = self._report_frame()
        probes = (
            frame.get_by_role("dialog"),
            frame.locator("[class*='calendar'], [class*='Calendar']"),
        )
        for probe in probes:
            try:
                if probe.count() > 0 and probe.first.is_visible():
                    return True
            except Exception:
                continue
        for month in _HEBREW_MONTHS:
            if not month:
                continue
            try:
                heading = frame.get_by_text(month, exact=False)
                if heading.count() > 0 and heading.first.is_visible():
                    day = frame.get_by_text("יום ", exact=False)
                    if day.count() > 0 and day.first.is_visible():
                        return True
            except Exception:
                continue
        return False

    def _day_cell(self, label: str):
        frame = self._report_frame()
        for variant in self._quote_variants(label):
            candidate = (
                frame.get_by_role("gridcell", name=variant, exact=False)
                .or_(frame.get_by_role("button", name=variant, exact=False))
                .or_(frame.get_by_role("option", name=variant, exact=False))
                .or_(frame.get_by_text(variant, exact=False))
            )
            try:
                if candidate.count() > 0 and candidate.first.is_visible():
                    return candidate.first
            except Exception:
                continue
        return None

    def _calendar_month_text(self) -> str:
        root = self._calendar_root()
        try:
            return _plain(self._visible_text(root))
        except (PlaywrightError, PlaywrightTimeoutError, ReadError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_calendar_month_text", "calendar month", read_error)

    def _click_calendar_nav(self, direction: str) -> bool:
        frame = self._report_frame()
        names = (
            ("Next month", "Next", "חודש הבא", "הבא", ">")
            if direction == "next"
            else ("Previous month", "Previous", "חודש קודם", "הקודם", "<")
        )
        for name in names:
            button = frame.get_by_role("button", name=name, exact=False)
            try:
                if button.count() > 0 and button.first.is_visible():
                    button.first.click()
                    return True
            except Exception:
                continue
        root = self._calendar_root()
        buttons = root.get_by_role("button")
        try:
            count = buttons.count()
        except Exception:
            count = 0
        if count >= 2:
            target = buttons.last if direction == "next" else buttons.first
            try:
                target.click()
                return True
            except Exception:
                return False
        return False

    def _navigate_calendar_to(self, target: datetime, label: str) -> None:
        if self._day_cell(label) is not None:
            return
        for _ in range(24):
            header = self._calendar_month_text()
            month_name = _HEBREW_MONTHS[target.month]
            year_text = str(target.year)
            if month_name in header and year_text in header and self._day_cell(label) is not None:
                return
            direction = "next"
            visible_month = None
            visible_year = None
            for index, name in enumerate(_HEBREW_MONTHS):
                if name and name in header:
                    visible_month = index
                    break
            year_match = re.search(r"(20\d{2})", header)
            if year_match:
                visible_year = int(year_match.group(1))
            if visible_month and visible_year:
                if (visible_year, visible_month) > (target.year, target.month):
                    direction = "prev"
            if not self._click_calendar_nav(direction):
                break
            self.wait_for_screen_idle(self._screen_title)
            if self._day_cell(label) is not None:
                return
        if self._day_cell(label) is None:
            raise AssertionError(
                f"date {label!r}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )

    def select_screen_date(self, value) -> str:
        """Select one calendar day and confirm the control updated."""
        target = value if isinstance(value, datetime) else self._parse_requested_date(value)
        if target is None:
            raise AssertionError(f"date {value!r}: העוגן לא נמצא ולכן הבלוק לא נבדק")
        painted = self._read_filter_value("date")
        if self._date_matches(painted, target):
            return painted
        article = self._filter_article("date")
        if article is None:
            raise AssertionError("date: העוגן לא נמצא ולכן הבלוק לא נבדק")
        article.click()
        label = self.calendar_day_label(target)
        deadline = time.monotonic() + self.timeout / 1000
        while time.monotonic() < deadline and not self._calendar_is_open():
            try:
                article.click()
            except Exception:
                pass
            if self._calendar_is_open():
                break
        self._navigate_calendar_to(target, label)
        cell = self._day_cell(label)
        if cell is None:
            raise AssertionError(
                f"date {label!r}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        cell.click()
        close_deadline = time.monotonic() + min(self.timeout, 15000) / 1000
        while time.monotonic() < close_deadline and self._calendar_is_open():
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                break
        if self._calendar_is_open():
            raise AssertionError("date: calendar stayed open after day selection")
        self.wait_for_screen_idle(self._screen_title)
        updated = self._read_filter_value("date")
        if not self._date_matches(updated, target):
            raise AssertionError(
                f"date: ui={updated!r} golden={target.strftime('%d.%m.%Y')!r}"
            )
        return updated

    def settle_screen_date(self, block: dict) -> str:
        """Keep the dashboard current start date unless a specific day is named."""
        self.wait_for_screen_idle(self._screen_title)
        requested = None if not isinstance(block, dict) else block.get("date")
        painted = self._read_filter_value("date")
        token = _plain(requested).lower()
        if requested is None or token in _DEFAULT_DATE_TOKENS:
            if not _plain(painted):
                raise AssertionError("date: העוגן לא נמצא ולכן הבלוק לא נבדק")
            return painted
        if self._date_matches(painted, requested):
            return painted
        return self.select_screen_date(requested)

    def apply_screen_filters(self, block: dict, *, include_date: bool = True) -> None:
        """Apply date when requested, then each filter in YAML key order."""
        self.wait_for_screen_idle(self._screen_title)
        if include_date:
            self.settle_screen_date(block)
        filters = block.get("filters") or {}
        pending_min = None
        pending_max = None
        for key, value in filters.items():
            if value is None:
                continue
            if key == "participants_min":
                pending_min = value
                continue
            if key == "participants_max":
                pending_max = value
                if pending_min is not None:
                    self._apply_participants_range(pending_min, pending_max)
                continue
            items = value if isinstance(value, list) else [value]
            for item in items:
                self._select_dropdown(key, str(item))
        if pending_min is not None and pending_max is None:
            self._apply_participants_range(pending_min, pending_min)
        self.wait_for_screen_idle(self._screen_title)
        areas = filters.get("guidance_area")
        if areas:
            painted_area = _plain(self._read_filter_value("guidance_area"))
            expected = areas if isinstance(areas, list) else [areas]
            if not any(_plain(item) and _plain(item) in painted_area for item in expected):
                raise AssertionError(
                    f"filters.guidance_area: ui={painted_area!r} golden={expected!r}"
                )

    def _read_filter_value(self, key: str):
        painted = self._filter_painted_value(key)
        if key in {"participants_min", "participants_max"}:
            numbers = [_parse_int(item) for item in _NUMBER.findall(painted)]
            numbers = [item for item in numbers if item is not None]
            if key.endswith("min"):
                return numbers[0] if numbers else None
            return numbers[-1] if numbers else None
        if key == "guidance_area":
            return [painted] if painted else []
        return painted

    def _indicator_texts(self) -> list[str]:
        frame = self._report_frame()
        texts: list[str] = []
        regions = frame.get_by_role("region", name="אינדיקטור")
        try:
            count = regions.count()
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_indicator_texts", "indicator regions", read_error)
        for index in range(count):
            article = regions.nth(index).get_by_role("article")
            try:
                text = self._visible_text(article.first) if article.count() else ""
            except (PlaywrightError, PlaywrightTimeoutError, ReadError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read("_indicator_texts", f"indicator {index}", read_error)
            if text:
                texts.append(text)
        return texts

    def _first_number(self, text: str):
        return _parse_int(text)

    def _read_summary(self, summary: dict) -> dict:
        texts = self._indicator_texts()
        painted = {key: None for key in summary}
        if "total_planned_activities" in summary:
            for text in texts:
                if "פעילויות שתוכננו" in text:
                    painted["total_planned_activities"] = self._first_number(text)
                    break
        if "planned_events" in summary:
            for text in texts:
                if "אירועים תוכננו" in text:
                    painted["planned_events"] = self._first_number(text)
                    break
        if "upcoming_events" in summary:
            for text in texts:
                if "עתידים להתקיים" in text:
                    painted["upcoming_events"] = self._first_number(text)
                    break
        if "cancelled_events" in summary:
            for text in texts:
                if "בוטלו" in text:
                    painted["cancelled_events"] = self._first_number(text)
                    break
        return painted

    def _visible_grid_row_count(self) -> int:
        frame = self._report_frame()
        rows = frame.get_by_role("row").filter(visible=True)
        try:
            count = rows.count()
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_visible_grid_row_count", "visible rows", read_error)
        visible = 0
        grid = frame.get_by_role("grid")
        grid_box = None
        try:
            if grid.count() > 0:
                grid_box = grid.first.bounding_box()
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_visible_grid_row_count", "grid box", read_error)
        for index in range(count):
            row = rows.nth(index)
            cells = row.get_by_role("gridcell")
            try:
                if cells.count() == 0:
                    continue
            except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read("_visible_grid_row_count", f"row {index} cells", read_error)
            if grid_box is None:
                visible += 1
                continue
            try:
                box = row.bounding_box()
            except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read("_visible_grid_row_count", f"row {index} box", read_error)
            if not box:
                continue
            row_bottom = box["y"] + box["height"]
            grid_bottom = grid_box["y"] + grid_box["height"]
            if box["y"] >= grid_box["y"] - 1 and row_bottom <= grid_bottom + 1:
                visible += 1
        return visible

    def _scroll_grid_to_top(self, grid: Locator) -> None:
        """Return a virtualized grid to its first row before collecting."""
        try:
            grid.evaluate(
                """el => {
                    const nodes = [el, ...el.querySelectorAll('*')];
                    for (const node of nodes) {
                        if (node.scrollHeight > node.clientHeight + 5) {
                            node.scrollTop = 0;
                        }
                    }
                }"""
            )
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_scroll_grid_to_top", "grid scroll", read_error)
        try:
            rows = grid.get_by_role("row")
            if rows.count() > 0:
                rows.first.scroll_into_view_if_needed(timeout=2000)
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_scroll_grid_to_top", "first row", read_error)
        self.page.wait_for_timeout(400)

    def _read_grid_rows(self) -> list[dict]:
        frame = self._report_frame()
        grids = frame.get_by_role("grid")
        try:
            grid_count = grids.count()
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_read_grid_rows", "grids", read_error)
        grid = None
        for index in range(grid_count):
            candidate = grids.nth(index)
            headers_probe = candidate.get_by_role("columnheader")
            try:
                if headers_probe.count() > 0:
                    grid = candidate
                    break
            except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read("_read_grid_rows", f"grid {index} headers", read_error)
        if grid is None:
            return []
        self._scroll_grid_to_top(grid)
        headers = []
        header_cells = grid.get_by_role("columnheader")
        try:
            header_count = header_cells.count()
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("_read_grid_rows", "column headers", read_error)
        for index in range(header_count):
            headers.append(_plain(self._visible_text(header_cells.nth(index))))
        rows = []
        seen = set()
        stagnant = 0
        passes = 0
        while stagnant < 2 and passes < 16:
            passes += 1
            before = len(rows)
            row_nodes = grid.get_by_role("row")
            try:
                row_count = row_nodes.count()
            except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read("_read_grid_rows", "rows", read_error)
            for row_index in range(row_count):
                row_node = row_nodes.nth(row_index)
                cells = row_node.get_by_role("gridcell")
                try:
                    cell_count = cells.count()
                except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                    self._raise_read("_read_grid_rows", f"row {row_index} cells", read_error)
                if cell_count == 0:
                    continue
                mapped = {}
                for cell_index in range(min(cell_count, len(headers) or cell_count)):
                    header = headers[cell_index] if cell_index < len(headers) else ""
                    key = _HEADER_KEYS.get(header, header)
                    raw = self._visible_text(cells.nth(cell_index))
                    if key in _INT_FIELDS:
                        parsed = _parse_int(raw)
                        mapped[key] = parsed if parsed is not None else raw
                    else:
                        mapped[key] = raw
                identity = tuple(sorted((key, str(value)) for key, value in mapped.items()))
                if any(mapped.values()) and identity not in seen:
                    seen.add(identity)
                    rows.append(mapped)
            if len(rows) == before:
                stagnant += 1
            else:
                stagnant = 0
            try:
                last = row_nodes.nth(max(row_count - 1, 0))
                last.scroll_into_view_if_needed(timeout=2000)
            except Exception:
                try:
                    grid.hover(timeout=2000)
                    self.page.mouse.wheel(0, 900)
                except Exception:
                    break
        return rows

    def _group_from_indicators(self, label: str, texts: list[str]) -> dict:
        painted = {"label": "", "description": "", "_index": None}
        compact_label = _compact(label)
        if not compact_label:
            return painted
        for index, text in enumerate(texts):
            deduped = _dedupe_repeat(text)
            if compact_label not in _compact(deduped) and compact_label not in _compact(text):
                continue
            painted_label = _painted_span(deduped, label) or _painted_span(text, label)
            if not painted_label:
                painted_label = deduped.split("  ")[0].strip()
            painted["label"] = painted_label
            remainder = _dedupe_repeat(deduped)
            for _ in range(3):
                span = _painted_span(remainder, painted_label or label)
                if not span:
                    break
                if remainder.startswith(span):
                    remainder = remainder[len(span):].strip()
                else:
                    remainder = remainder.split(span, 1)[-1].strip()
            painted["description"] = _first_half_if_doubled(remainder)
            painted["_index"] = index
            break
        return painted

    def _rows_for_group(self, label: str, rows: list[dict]) -> list[dict]:
        if not label:
            return list(rows)
        compact_label = _compact(label)
        policy_head = _compact(_plain(label).split("/")[0])
        matched = []
        for row in rows:
            policy = _compact(row.get("defense_policy"))
            if not policy:
                continue
            if policy == compact_label or policy in compact_label or policy_head == policy:
                matched.append(row)
        return matched

    def _read_activity_group(self, group: dict, texts: list[str], rows: list[dict]) -> dict:
        label = str(group.get("label") or "")
        found = self._group_from_indicators(label, texts)
        painted = {
            "label": found.get("label") or "",
            "description": found.get("description") or "",
            "count": None,
            "activities": [],
        }
        index = found.get("_index")
        if isinstance(index, int) and index > 0:
            painted["count"] = self._first_number(texts[index - 1])
        group_rows = self._rows_for_group(painted["label"] or label, rows)
        if painted["count"] == 0:
            painted["activities"] = []
        else:
            painted["activities"] = group_rows
        if "visible_rows_count" in group:
            painted["visible_rows_count"] = self._visible_grid_row_count()
        return painted

    def _read_event_group(self, group: dict, texts: list[str], rows: list[dict]) -> dict:
        label = str(group.get("label") or "")
        found = self._group_from_indicators(label, texts)
        painted = {
            "label": found.get("label") or "",
            "description": found.get("description") or "",
            "planned_events": None,
            "upcoming_events": None,
            "cancelled_events": None,
            "events": [],
        }
        index = found.get("_index")
        if isinstance(index, int):
            window = texts[max(0, index - 3):index]
            for text in window:
                if "אירועים תוכננו" in text:
                    painted["planned_events"] = self._first_number(text)
                elif "עתידים להתקיים" in text:
                    painted["upcoming_events"] = self._first_number(text)
                elif "בוטלו" in text:
                    painted["cancelled_events"] = self._first_number(text)
        group_rows = self._rows_for_group(painted["label"] or label, rows)
        if painted.get("planned_events") == 0:
            painted["events"] = []
        else:
            painted["events"] = group_rows
        return painted

    def read_screen(self, block: dict) -> dict:
        """Return one dict in the YAML shape of ``block``. Do not compare."""
        painted: dict = {}
        if block.get("date") is not None:
            painted["date"] = self._read_filter_value("date")
        filters = block.get("filters") or {}
        painted["filters"] = {key: self._read_filter_value(key) for key in filters}
        painted["summary"] = self._read_summary(block.get("summary") or {})
        texts = self._indicator_texts()
        rows = self._read_grid_rows()
        if isinstance(block.get("activities_status"), dict):
            painted["activities_status"] = {
                key: self._read_activity_group(group, texts, rows)
                for key, group in block["activities_status"].items()
                if isinstance(group, dict)
            }
        if isinstance(block.get("events_status"), dict):
            painted["events_status"] = {
                key: self._read_event_group(group, texts, rows)
                for key, group in block["events_status"].items()
                if isinstance(group, dict)
            }
        return painted

    def read_title(self) -> str:
        frame = self._report_frame()
        heading = frame.get_by_role("heading", level=1)
        try:
            if heading.count() > 0:
                return self._visible_text(heading.first)
        except (PlaywrightError, PlaywrightTimeoutError, ReadError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("read_title", "heading", read_error)
        return ""

    def read_notice(self) -> str:
        frame = self._report_frame()
        region = frame.get_by_role("region", name="טקסט עשיר")
        try:
            if region.count() > 0:
                return self._visible_text(region.first)
        except (PlaywrightError, PlaywrightTimeoutError, ReadError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("read_notice", "notice", read_error)
        return ""

    def _legend_text(self) -> str:
        frame = self._report_frame()
        region = frame.get_by_role("region", name="מקרא מפה")
        text = ""
        deadline = time.monotonic() + min(self.timeout, 15000) / 1000
        while time.monotonic() < deadline:
            try:
                if region.count() > 0:
                    text = self._visible_text(region.first)
            except (PlaywrightError, PlaywrightTimeoutError, ReadError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read("_legend_text", "map legend", read_error)
            if text and "אין מקרא" not in text:
                return text
            try:
                region.first.wait_for(state="visible", timeout=1000)
            except Exception:
                continue
        return text

    def read_map_legend(self) -> dict:
        texts = [self._legend_text()]
        frame = self._report_frame()
        tabs = frame.get_by_role("tab")
        try:
            tab_count = tabs.count()
        except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
            self._raise_read("read_map_legend", "tabs", read_error)
        current = self._screen_title
        for index in range(tab_count):
            tab = tabs.nth(index)
            try:
                name = self._visible_text(tab)
                tab.click()
            except (PlaywrightError, PlaywrightTimeoutError, ReadError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read("read_map_legend", f"tab {index}", read_error)
            self.wait_for_screen_idle(name or current or self.DASHBOARD_SEARCH_TERM)
            texts.append(self._legend_text())
        if current:
            self.open_screen(current)
        return {"text": " ".join(item for item in texts if item)}

    def _require_visible(self, locator: Locator, target: str) -> None:
        try:
            expect(locator.first).to_be_visible(timeout=self.timeout)
        except (PlaywrightError, PlaywrightTimeoutError, AssertionError) as exc:
            raise AssertionError(
                f"{target}: העוגן לא נמצא ולכן הבלוק לא נבדק"
            ) from exc

    def _assert_key_content_visible(self) -> None:
        """Fail unless the loaded ArcGIS dashboard paints its key content."""
        frame = self._content_frame()
        if frame is None:
            raise LoadTimeoutError(
                "report ready",
                steps_ms=[settings.LOAD_TIMEOUT_MS],
                cause=AssertionError(self._page_debug_summary()),
            )
        title = self.read_title()
        if not any(variant in title for variant in self._title_variants()):
            raise AssertionError(
                f"dashboard.title: ui={title!r} golden={self.DASHBOARD_SEARCH_TERM!r}"
            )
        for tab_name in ("אירועים המוניים", "פעילויות מוקד טבע"):
            self._require_visible(
                frame.get_by_role("tab", name=tab_name),
                f"tab {tab_name}",
            )
        notice = self.read_notice()
        if not _plain(notice):
            raise AssertionError("dashboard.notice: העוגן לא נמצא ולכן הבלוק לא נבדק")
        self._require_visible(
            frame.get_by_role("article", name="בחר תאריך התחלה"),
            "date",
        )
        painted_date = self._read_filter_value("date")
        if not _plain(painted_date):
            raise AssertionError("date: העוגן לא נמצא ולכן הבלוק לא נבדק")
        texts = self._indicator_texts()
        if not any(
            marker in text
            for text in texts
            for marker in ("אירועים תוכננו", "פעילויות שתוכננו", "אירועים המוניים")
        ):
            raise AssertionError(
                "dashboard.summary: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        legend = frame.get_by_role("region", name="מקרא מפה")
        self._require_visible(legend, "dashboard.map_legend")
        legend_text = self._legend_text()
        if not _plain(legend_text) or "אין מקרא" in legend_text:
            raise AssertionError(
                "dashboard.map_legend: העוגן לא נמצא ולכן הבלוק לא נבדק"
            )
        self._require_visible(
            frame.get_by_role("region", name="מפה"),
            "dashboard.map",
        )

    def _parse_update_datetime(self, raw: str) -> datetime | None:
        candidate = re.sub(r"\s+", " ", _plain(raw))
        if not candidate:
            return None
        token_match = _UPDATE_DATETIME.search(candidate)
        snippets = [candidate]
        if token_match:
            snippets.insert(0, token_match.group(1))
        for snippet in snippets:
            text = snippet.strip(" .,-;")
            for fmt in _UPDATE_FORMATS:
                try:
                    return datetime.strptime(text, fmt)
                except ValueError:
                    continue
        return None

    def _caption_window(self, snapshot: str, phrase: str) -> str:
        lines = [line.strip() for line in (snapshot or "").splitlines() if line.strip()]
        needle = phrase.lower()
        for index, line in enumerate(lines):
            if needle in line.lower():
                return " ".join(lines[index:index + 3])
        return ""

    def _arcgis_last_update_caption(self) -> str:
        """Return ArcGIS last-update text when the dashboard paints it."""
        frame = self._content_frame()
        hosts = [host for host in (frame, self.page) if host is not None]
        for host in hosts:
            snapshot = ""
            try:
                snapshot = host.locator("body").aria_snapshot(timeout=2000)
            except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                self._raise_read(
                    "_arcgis_last_update_caption",
                    "last-update caption",
                    read_error,
                )
            for phrase in _ARCGIS_UPDATE_PHRASES:
                locator = host.get_by_text(phrase, exact=False)
                try:
                    visible = locator.count() > 0 and locator.first.is_visible()
                except (PlaywrightError, PlaywrightTimeoutError, ValueError, TypeError, KeyError) as read_error:
                    self._raise_read(
                        "_arcgis_last_update_caption",
                        phrase,
                        read_error,
                    )
                if not visible:
                    continue
                painted = self._visible_text(locator.first)
                window = self._caption_window(snapshot, phrase)
                caption = " ".join(part for part in (painted, window) if part)
                if caption:
                    return caption
        return ""

    def verify_freshness(self, max_hours: int = 24) -> None:
        """Assert the ArcGIS Mass Events report loaded and key content is visible.

        ArcGIS does not paint the Power BI last-refresh caption. When the
        dashboard paints its own last-update text, that timestamp must be
        within ``max_hours``. A missing report still fails.
        """
        if not self._mass_events_ready():
            self._wait_until_mass_events_ready()
        self.wait_for_screen_idle(self.DASHBOARD_SEARCH_TERM)
        self._assert_key_content_visible()
        caption = self._arcgis_last_update_caption()
        if not caption:
            return
        parsed = self._parse_update_datetime(caption)
        if parsed is None:
            raise AssertionError(
                "Last-update timestamp could not be parsed from ArcGIS caption "
                f"{caption!r}"
            )
        age = datetime.now() - parsed
        print(f"\n---> EXTRACTED DASHBOARD DATE: {caption} <---\n")
        assert age <= timedelta(hours=max_hours), (
            f"Report last-update is older than {max_hours} hours: "
            f"parsed={parsed.isoformat()}, age={age}, now={datetime.now().isoformat()}."
        )
