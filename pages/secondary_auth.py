"""Shared secondary-auth (ArcGIS entry) flow for gated portal reports.

A few portal reports — Mass Events, Life-Saving Guidelines, Maya System and
Public Shelters — show an extra ArcGIS Online sign-in step AFTER the catalog
click and BEFORE the report becomes ready. The manual flow is:

    1. A dialog "היכנס אל ArcGIS Online" appears → click אישור (OK).
    2. A new tab opens: "היכנס ל-ענף אגמים - מפעל המידע של פיקוד העורף".
    3. "בחר סוג חשבון" → choose "Agamimp Users / משתמשי @agamimp.net".
    4. Choose the account (Tal.Farhan@agamimp.net) → type the password.
    5. Click "אין לי אפשרות להתחבר" → then "שלח הודעת טקסט למספר הטלפון …".
    6. Enter the SMS one-time code.

This module drives that flow. It lives in ``pages/secondary_auth.py``, outside
``core/``, so Layer 0 stays report-agnostic. The four page objects call
``bypass_secondary_auth`` from their ``_bypass_secondary_auth`` override.

Design notes:
- Every screen is OPTIONAL. Each step is guarded by a short visibility probe so
  a report that is already authenticated (reused session / saved auth_state)
  or one that does not actually gate passes straight through as a no-op.
- Secrets are never stored in the repo. The account email/password come from
  the ``AGAMIM_SECONDARY_EMAIL`` / ``AGAMIM_SECONDARY_PASSWORD`` environment
  variables when present; otherwise the run pauses for manual entry.
- The SMS one-time code cannot be automated: after "send text message" the run
  pauses for the engineer to type the code and resume.
- Selectors are intentionally broad (role + text + attribute fallbacks) and may
  be tightened after a live run reveals the exact DOM.
"""

from __future__ import annotations

import os
import re
import time

from playwright.sync_api import Frame, Page
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from browser_session import ensure_single_tab, is_auth_url
from config.settings import settings
from core.base_page import BasePage
from core.errors import LoadTimeoutError, ReadError, handle_cleanup_error, redact_read_error

DEFAULT_ACCOUNT_EMAIL = "Tal.Farhan@agamimp.net"
ACCOUNT_TYPE_LABEL = "משתמשי @agamimp.net"

_ARCGIS_MARKER = re.compile(r"ArcGIS", re.IGNORECASE)
_AGAMIM_SIGNIN_MARKER = re.compile(r"ענף אגמים|בחר סוג חשבון")
_CONFIRM_TEXT = re.compile(r"^\s*(אישור|המשך|OK|Continue)\s*$", re.IGNORECASE)
_SEND_SMS_TEXT = re.compile(r"שלח הודעת טקסט|הודעת טקסט|text message", re.IGNORECASE)
_CANT_SIGNIN_TEXT = re.compile(r"אין לי אפשרות להתחבר|לא ניתן להתחבר|another way|can.?t")

# The extra screens either appear within a couple of seconds of the catalog
# click, or they do not appear at all. Keep probes short so no-op paths stay fast.
_PROBE_MS = 4000
_STEP_MS = 8000


def _env_email() -> str:
    return (os.getenv("AGAMIM_SECONDARY_EMAIL") or DEFAULT_ACCOUNT_EMAIL).strip()


def _env_password() -> str | None:
    value = os.getenv("AGAMIM_SECONDARY_PASSWORD")
    return value.strip() if value and value.strip() else None


def _retry_owner(target, retry_page: BasePage | None = None) -> BasePage:
    if retry_page is not None:
        return retry_page
    return BasePage(getattr(target, "page", target))


def _visible(locator, timeout_ms: int, *, retry_page: BasePage | None = None) -> bool:
    """Wait until the locator is visible. ``is_visible(timeout=)`` does not wait."""
    owner = None

    def probe(_step_ms):
        try:
            locator.first.wait_for(state="visible", timeout=timeout_ms)
            return True
        except PlaywrightTimeoutError as exc:
            # Optional UI: secondary-auth screens are absent when the session is
            # already authenticated. Only a visibility timeout on an open page
            # means the optional screen did not appear.
            browser = owner.page
            if browser is not None and browser.is_closed() is True:
                raise ReadError(
                    "secondary_auth._visible: read failed for secondary-auth screen: browser closed"
                ) from exc
            return False

    owner = _retry_owner(locator, retry_page)
    return owner.retry_with_backoff(
        probe,
        description="secondary_auth._visible: read for secondary-auth screen",
        retry_on=(PlaywrightError,),
    )


def _shown_now(root, *, retry_page: BasePage | None = None) -> bool:
    probes = (
        root.get_by_text(_ARCGIS_MARKER),
        root.get_by_role("dialog", name=re.compile(r"התחבר|ArcGIS", re.IGNORECASE)),
    )
    owner = _retry_owner(root, retry_page)
    for locator in probes:
        try:
            if owner.retry_with_backoff(
                lambda _step: locator.first.is_visible(),
                description="secondary_auth._shown_now: read for ArcGIS dialog",
                retry_on=(PlaywrightError,),
            ):
                return True
        except LoadTimeoutError as exc:
            if isinstance(root, Frame) and root.is_detached():
                # Optional UI: a detached frame can no longer display the ArcGIS dialog.
                return False
            raise
    # Optional UI: the ArcGIS dialog is absent when authentication is reused.
    return False


def _frame_detached(frame, page: Page, *, retry_page: BasePage | None = None) -> bool:
    owner = _retry_owner(page, retry_page)
    # Optional UI: detached frames are skipped because they cannot contain an active dialog.
    return owner.retry_with_backoff(
        lambda _step: frame.is_detached(),
        description="secondary_auth._frame_detached: read for authentication frame",
        retry_on=(PlaywrightError,),
    )


def _arcgis_root_now(page: Page, *, retry_page: BasePage | None = None):
    """Frame that currently shows the ArcGIS confirm dialog, including nested iframes."""
    owner = _retry_owner(page, retry_page)
    for frame in page.frames:
        if _frame_detached(frame, page, retry_page=owner):
            # Optional UI: navigation can remove a frame while searching for the
            # ArcGIS dialog. Skip only frames confirmed detached; search the rest.
            continue
        if _shown_now(frame, retry_page=owner):
            return frame
    return None


def _manual_ok() -> bool:
    """True when we may hand off to a human (headed + manual-login run)."""
    return settings.MANUAL_LOGIN and not settings.HEADLESS


def _agamim_auth_tab(context, fallback: Page, *, retry_page: BasePage | None = None) -> Page:
    """Return the most recently opened ArcGIS/agamim/Microsoft sign-in tab."""
    owner = _retry_owner(fallback, retry_page)
    for candidate in reversed(context.pages):
        def probe(_step):
            if candidate.is_closed() or candidate is fallback:
                # Optional UI: closed tabs and the portal tab are not separate sign-in tabs.
                return False
            url = (candidate.url or "").lower()
            return bool(is_auth_url(url) or "agamim" in url or "arcgis" in url)

        if owner.retry_with_backoff(
            probe,
            description="secondary_auth._agamim_auth_tab: read for authentication tab",
            retry_on=(PlaywrightError,),
        ):
            return candidate
    # Optional UI: sign-in may continue inside the report without a separate tab.
    return fallback


def _arcgis_root(page: Page, timeout_ms: int = _PROBE_MS, *, retry_page: BasePage | None = None):
    """Poll every frame until the ArcGIS dialog is up, or the probe window ends."""
    owner = _retry_owner(page, retry_page)
    deadline = time.monotonic() + max(timeout_ms, 0) / 1000
    while True:
        root = _arcgis_root_now(page, retry_page=owner)
        if root is not None:
            return root
        remaining_ms = int((deadline - time.monotonic()) * 1000)
        if remaining_ms <= 0:
            return None
        page.wait_for_timeout(min(250, remaining_ms))


def arcgis_prompt_visible(page: Page, *, retry_page: BasePage | None = None) -> bool:
    """True when the ArcGIS confirm dialog is on screen right now."""
    return _arcgis_root_now(page, retry_page=retry_page) is not None


def arcgis_gate_visible(page: Page, *, retry_page: BasePage | None = None) -> bool:
    """True when the 'sign in to ArcGIS Online' dialog is up. Does not click it."""
    phrase = re.compile(r"היכנס אל ArcGIS", re.IGNORECASE)
    owner = _retry_owner(page, retry_page)
    for frame in page.frames:
        if _frame_detached(frame, page, retry_page=owner):
            continue
        try:
            if owner.retry_with_backoff(
                lambda _step: frame.get_by_text(phrase).first.is_visible(),
                description="secondary_auth.arcgis_gate_visible: read for ArcGIS sign-in dialog",
                retry_on=(PlaywrightError,),
            ):
                return True
        except LoadTimeoutError:
            if frame.is_detached() is True:
                # Optional UI: the frame detached while the dialog was being checked.
                continue
            raise
    return False


def bypass_secondary_auth(page: Page, *, retry_page: BasePage | None = None) -> None:
    """Drive the ArcGIS secondary-auth screens if they appear; else no-op.

    ``page`` is the shared portal tab (the report page object's ``self.page``).
    Safe to call on every navigation: it returns immediately when no ArcGIS
    sign-in prompt is present. The confirm dialog is often inside the report
    iframe, so the page-level text search is not enough.
    """
    owner = _retry_owner(page, retry_page)
    context = page.context
    root = _arcgis_root(page, retry_page=owner)
    if root is None:
        return

    new_tab = _confirm_arcgis_dialog(page, root, retry_page=owner)
    auth_tab = new_tab if new_tab is not None else _agamim_auth_tab(context, page, retry_page=owner)
    # No extra tab: the next ArcGIS step is still inside the report iframe.
    work = root if auth_tab is page else auth_tab
    try:
        # Frames have no bring_to_front method; focus their containing portal tab.
        focus_target = page if isinstance(work, Frame) else work
        focus_target.bring_to_front()
    except PlaywrightError as exc:
        raise ReadError(
            f"secondary_auth.bypass_secondary_auth: focus failed for authentication screen: "
            f"{type(exc).__name__}: {redact_read_error(exc)}"
        ) from exc

    _choose_account_type(work, retry_page=owner)
    _choose_account(work, retry_page=owner)
    _enter_password(work, page, retry_page=owner)
    _choose_sms_verification(work, retry_page=owner)
    _complete_otp(work, page, retry_page=owner)

    ensure_single_tab(context, page)
    try:
        page.bring_to_front()
    except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
        # Cleanup: restore focus to the portal tab after secondary authentication.
        handle_cleanup_error(
            cleanup_error, "secondary_auth.bypass_secondary_auth: cleanup for portal tab focus"
        )


def _confirm_arcgis_dialog(page: Page, root, *, retry_page: BasePage | None = None) -> Page | None:
    """Click OK on the 'Sign in to ArcGIS Online' dialog; return the new tab."""
    dialog = root.get_by_role("dialog", name=re.compile(r"התחבר|ArcGIS", re.IGNORECASE))
    confirm = (
        dialog.get_by_role("button", name=_CONFIRM_TEXT)
        .or_(root.get_by_role("button", name=_CONFIRM_TEXT))
        .or_(root.get_by_role("link", name=_CONFIRM_TEXT))
        .first
    )
    if not _visible(confirm, _STEP_MS, retry_page=retry_page):
        return None

    print("\n[secondary-auth] דיאלוג ArcGIS זוהה — לוחצים 'אישור'...\n")
    new_tab: Page | None = None
    clicked = False
    try:
        with page.context.expect_page(timeout=15000) as popup_info:
            confirm.click()
            clicked = True
        new_tab = popup_info.value
    except PlaywrightTimeoutError as exc:
        if clicked and page.is_closed() is not True:
            # Optional UI: no popup opened because sign-in continues on the same tab.
            return None
        raise ReadError(
            "secondary_auth._confirm_arcgis_dialog: confirm failed for ArcGIS dialog: "
            f"{type(exc).__name__}: {redact_read_error(exc)}"
        ) from exc
    except (PlaywrightError, ReadError, LoadTimeoutError) as exc:
        if isinstance(exc, (ReadError, LoadTimeoutError)):
            raise
        raise ReadError(
            "secondary_auth._confirm_arcgis_dialog: confirm failed for ArcGIS dialog: "
            f"{type(exc).__name__}: {redact_read_error(exc)}"
        ) from exc
    owner = _retry_owner(new_tab, retry_page)
    owner.retry_with_backoff(
        lambda _step: new_tab.wait_for_load_state("domcontentloaded", timeout=30000),
        description="secondary_auth._confirm_arcgis_dialog: wait for authentication tab",
        retry_on=(PlaywrightError,),
    )
    print("\n[secondary-auth] נפתחה כרטיסיית כניסה\n")
    return new_tab


def _choose_account_type(page: Page, *, retry_page: BasePage | None = None) -> None:
    """On 'בחר סוג חשבון', choose the '@agamimp.net' account type."""
    if not _visible(page.get_by_text(_AGAMIM_SIGNIN_MARKER), _STEP_MS, retry_page=retry_page):
        return
    option = (
        page.get_by_role("button", name=re.compile(re.escape(ACCOUNT_TYPE_LABEL)))
        .or_(page.get_by_role("link", name=re.compile(re.escape(ACCOUNT_TYPE_LABEL))))
        .or_(page.get_by_text(re.compile(re.escape(ACCOUNT_TYPE_LABEL))))
        .first
    )
    if _visible(option, _STEP_MS, retry_page=retry_page):
        print(f"\n[secondary-auth] בוחרים סוג חשבון: '{ACCOUNT_TYPE_LABEL}'...\n")
        option.click()


def _choose_account(page: Page, *, retry_page: BasePage | None = None) -> None:
    """Pick the saved account tile, or type the email into the account field."""
    email = _env_email()
    tile = page.get_by_text(re.compile(re.escape(email), re.IGNORECASE)).first
    if _visible(tile, _STEP_MS, retry_page=retry_page):
        print(f"\n[secondary-auth] בוחרים חשבון: {email}\n")
        tile.click()
        return

    email_input = (
        page.get_by_role("textbox", name=re.compile(r"email|דוא|חשבון|מש", re.IGNORECASE))
        .or_(page.locator("input[type='email']"))
        .or_(page.locator("input[name='loginfmt']"))
        .first
    )
    if _visible(email_input, _STEP_MS, retry_page=retry_page):
        print(f"\n[secondary-auth] מקלידים חשבון: {email}\n")
        email_input.fill(email)
        _click_next(page, retry_page=retry_page)


def _pause_for_user(ui, portal_page: Page) -> None:
    """Pause the auth tab, or the portal tab when the prompt is inside an iframe."""
    target = ui if hasattr(ui, "pause") else portal_page
    try:
        target.pause()
    except PlaywrightError as exc:
        raise ReadError(
            "secondary_auth._pause_for_user: pause failed for manual authentication: "
            f"{type(exc).__name__}"
        ) from None


def _enter_password(page, portal_page: Page, *, retry_page: BasePage | None = None) -> None:
    """Fill the password from env when available, else pause for manual entry."""
    password_input = (
        page.locator("input[type='password']")
        .or_(page.get_by_role("textbox", name=re.compile(r"password|סיסמ", re.IGNORECASE)))
        .first
    )
    if not _visible(password_input, _STEP_MS, retry_page=retry_page):
        return

    password = _env_password()
    if password:
        print("\n[secondary-auth] מקלידים סיסמה מתוך משתנה סביבה...\n")
        try:
            password_input.fill(password)
        except PlaywrightError as exc:
            # Playwright call logs can contain the submitted password.
            raise ReadError(
                "secondary_auth._enter_password: input failed for secondary-auth password: "
                f"{type(exc).__name__}"
            ) from None
        _click_next(page, retry_page=retry_page)
        return

    if _manual_ok():
        print(
            "\n[secondary-auth] הקלידי את הסיסמה ידנית בחלון ArcGIS ואז המשיכי (Resume).\n"
            "  (אפשר להימנע מהשהיה ע\"י הגדרת AGAMIM_SECONDARY_PASSWORD.)\n"
        )
        _pause_for_user(page, portal_page)
        return

    raise AssertionError(
        "Secondary-auth password screen reached but AGAMIM_SECONDARY_PASSWORD is "
        "not set and MANUAL_LOGIN/headed mode is off. Set the env var or run "
        "headed with MANUAL_LOGIN=true."
    )


def _choose_sms_verification(page: Page, *, retry_page: BasePage | None = None) -> None:
    """Click 'אין לי אפשרות להתחבר', then 'שלח הודעת טקסט...' (SMS OTP)."""
    cant = (
        page.get_by_role("button", name=_CANT_SIGNIN_TEXT)
        .or_(page.get_by_role("link", name=_CANT_SIGNIN_TEXT))
        .or_(page.get_by_text(_CANT_SIGNIN_TEXT))
        .first
    )
    if _visible(cant, _STEP_MS, retry_page=retry_page):
        print("\n[secondary-auth] לוחצים 'אין לי אפשרות להתחבר'...\n")
        cant.click()

    send_sms = (
        page.get_by_role("button", name=_SEND_SMS_TEXT)
        .or_(page.get_by_role("link", name=_SEND_SMS_TEXT))
        .or_(page.get_by_text(_SEND_SMS_TEXT))
        .first
    )
    if _visible(send_sms, _STEP_MS, retry_page=retry_page):
        print("\n[secondary-auth] לוחצים 'שלח הודעת טקסט' לקבלת קוד חד-פעמי...\n")
        send_sms.click()


def _complete_otp(auth_tab: Page, main_page: Page, *, retry_page: BasePage | None = None) -> None:
    """Wait for the SMS code to be entered manually and the auth tab to close."""
    otp_input = (
        auth_tab.locator("input[type='tel']")
        .or_(auth_tab.get_by_role("textbox", name=re.compile(r"code|קוד|otp", re.IGNORECASE)))
        .or_(auth_tab.locator("input[name*='otc' i]"))
        .first
    )
    if not _visible(otp_input, _STEP_MS, retry_page=retry_page):
        return

    if _manual_ok():
        print(
            "\n[secondary-auth] הזיני את הקוד שהתקבל ב-SMS בחלון ArcGIS ואז המשיכי "
            "(Resume). הכניסה תישמר להרצות הבאות.\n"
        )
        _pause_for_user(auth_tab, main_page)
    else:
        raise AssertionError(
            "Secondary-auth SMS one-time code screen reached but the run is not "
            "headed/manual, so the code cannot be entered. Run headed with "
            "MANUAL_LOGIN=true to complete the SMS step."
        )

    _wait_for_auth_tab_to_close(auth_tab, main_page, retry_page=retry_page)


def _wait_for_auth_tab_to_close(auth_tab: Page, main_page: Page, timeout_ms: int = 120000, *, retry_page: BasePage | None = None) -> None:
    """Block until the ArcGIS auth tab closes (login done) or a timeout hits."""
    if auth_tab is main_page:
        return
    owner = _retry_owner(main_page, retry_page)
    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        if owner.retry_with_backoff(
            lambda _step: auth_tab.is_closed(),
            description="secondary_auth._wait_for_auth_tab_to_close: read for authentication tab",
            retry_on=(PlaywrightError,),
        ):
            return
        time.sleep(0.5)


def _click_next(page: Page, *, retry_page: BasePage | None = None) -> None:
    nxt = (
        page.get_by_role("button", name=re.compile(r"^\s*(הבא|כניסה|התחבר|Next|Sign in)\s*$", re.IGNORECASE))
        .or_(page.locator("input[type='submit']"))
        .first
    )
    if _visible(nxt, _STEP_MS, retry_page=retry_page):
        nxt.click()
