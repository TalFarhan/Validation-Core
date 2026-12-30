"""Browser tab helpers.

Important: Microsoft SSO login MUST be allowed to open a popup/tab.
Forcing everything into one tab breaks 'התחברות' into an endless loop.
"""

from __future__ import annotations

from playwright.sync_api import BrowserContext, Page
from playwright.sync_api import Error as PlaywrightError

from core.errors import ReadError, handle_cleanup_error, redact_read_error

_AUTH_URL_HINTS = (
    "login.microsoftonline.com",
    "login.live.com",
    "login.windows.net",
    "microsoftonline.com",
    "msauth",
    "oauth",
)

# Only force same-tab for normal portal links — NOT for Microsoft login.
_SAME_TAB_INIT_SCRIPT = """
(() => {
  const isAuthUrl = (url) => {
    if (typeof url !== "string") return false;
    const u = url.toLowerCase();
    return (
      u.includes("login.microsoftonline.com") ||
      u.includes("login.live.com") ||
      u.includes("login.windows.net") ||
      u.includes("microsoftonline.com") ||
      u.includes("oauth")
    );
  };
  const nativeOpen = window.open.bind(window);
  window.open = function (url, name, features) {
    if (isAuthUrl(String(url || ""))) {
      return nativeOpen(url, name, features);
    }
    if (typeof url === "string" && url && url !== "about:blank") {
      window.location.href = url;
      return window;
    }
    return nativeOpen(url, name, features);
  };
  document.addEventListener(
    "click",
    (event) => {
      const anchor = event.target && event.target.closest
        ? event.target.closest("a[target='_blank']")
        : null;
      if (!anchor) return;
      const href = anchor.href || "";
      if (isAuthUrl(href)) return; // keep popup behavior for SSO
      anchor.setAttribute("target", "_self");
    },
    true
  );
})();
"""


def is_auth_url(url: str) -> bool:
    lower = (url or "").lower()
    return any(hint in lower for hint in _AUTH_URL_HINTS)


def install_single_tab_policy(context: BrowserContext, main_page: Page) -> None:
    """
    Keep portal navigation on one tab, but NEVER kill Microsoft SSO popups.
    """
    context.add_init_script(_SAME_TAB_INIT_SCRIPT)
    try:
        main_page.add_init_script(_SAME_TAB_INIT_SCRIPT)
        main_page.evaluate(_SAME_TAB_INIT_SCRIPT)
    except PlaywrightError as exc:
        raise ReadError(
            "browser_session.install_single_tab_policy: install failed for main page: "
            f"{type(exc).__name__}: {redact_read_error(exc)}"
        ) from exc

    def _on_new_page(new_page: Page) -> None:
        if new_page == main_page:
            return
        try:
            new_page.wait_for_load_state("domcontentloaded", timeout=20000)
        except PlaywrightError as exc:
            try:
                closed = new_page.is_closed()
                pending_url = "" if closed else (new_page.url or "")
            except PlaywrightError as state_error:
                raise ReadError(
                    "browser_session.install_single_tab_policy: read failed for new tab state: "
                    f"{type(state_error).__name__}: {redact_read_error(state_error)}"
                ) from state_error
            if closed:
                # Optional UI: an SSO popup may close itself after completing login.
                return
            if not (is_auth_url(pending_url) or pending_url in {"", "about:blank"}):
                raise ReadError(
                    "browser_session.install_single_tab_policy: wait failed for new tab: "
                    f"{type(exc).__name__}: {redact_read_error(exc)}"
                ) from exc
            # Optional UI: leave a loading or authentication popup open so SSO can finish.

        try:
            url = new_page.url or ""
        except PlaywrightError as exc:
            # Leave the tab open when its state is unknown, so an SSO popup is never closed.
            raise ReadError(
                "browser_session.install_single_tab_policy: read failed for new tab URL: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc

        # Critical: let Microsoft login finish in its own window/tab.
        if is_auth_url(url) or url in {"", "about:blank"}:
            print(
                f"\n[browser] Auth popup/tab detected ({url or 'loading'}) — "
                "leaving it open for SSO.\n"
            )
            return

        print(
            f"\n[browser] Extra portal tab ({url}) — "
            "closing it and continuing on the main tab.\n"
        )
        try:
            new_page.close()
        except PlaywrightError as cleanup_error:
            # Cleanup: close an extra non-authentication tab.
            handle_cleanup_error(
                cleanup_error, "browser_session.install_single_tab_policy: cleanup for extra tab"
            )
        if url and url not in {"", "about:blank"}:
            try:
                if main_page.url != url:
                    main_page.bring_to_front()
                    main_page.goto(url, wait_until="domcontentloaded")
            except PlaywrightError as exc:
                raise ReadError(
                    "browser_session.install_single_tab_policy: navigation failed for main page: "
                    f"{type(exc).__name__}: {redact_read_error(exc)}"
                ) from exc

    context.on("page", _on_new_page)


def ensure_single_tab(context: BrowserContext, main_page: Page) -> Page:
    """Close non-auth extra tabs. Never close Microsoft SSO tabs."""
    for page in list(context.pages):
        if page is main_page:
            continue
        try:
            if page.is_closed():
                continue
            url = page.url or ""
            if is_auth_url(url) or url in {"", "about:blank"}:
                continue
            print(f"\n[browser] Closing extra portal tab: {url}\n")
            page.close()
        except PlaywrightError as cleanup_error:
            # Cleanup: close extra non-authentication tabs; preserve any primary error.
            handle_cleanup_error(
                cleanup_error, "browser_session.ensure_single_tab: cleanup for extra tab"
            )
    try:
        main_page.bring_to_front()
    except PlaywrightError as cleanup_error:
        # Cleanup: restore focus to the main page.
        handle_cleanup_error(
            cleanup_error, "browser_session.ensure_single_tab: cleanup for main page focus"
        )
    return main_page


def wait_for_auth_popups_to_finish(context: BrowserContext, *, timeout_ms: int = 120000) -> None:
    """Wait until Microsoft login tabs/popups are gone."""
    import time

    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        auth_pages = []
        for page in list(context.pages):
            try:
                if page.is_closed():
                    continue
                if is_auth_url(page.url or ""):
                    auth_pages.append(page)
            except PlaywrightError as exc:
                try:
                    closed = page.is_closed()
                except PlaywrightError:
                    closed = False
                if closed is True:
                    # Optional UI: the authentication popup closed between checks.
                    continue
                raise ReadError(
                    "browser_session.wait_for_auth_popups_to_finish: read failed for authentication popup: "
                    f"{type(exc).__name__}: {redact_read_error(exc)}"
                ) from exc
        if not auth_pages:
            return
        time.sleep(0.5)


def save_auth_state(context: BrowserContext) -> None:
    """Persist cookies and localStorage so the next pytest run stays logged in."""
    from pathlib import Path

    from config.settings import settings

    path = Path(settings.AUTH_FILE)
    try:
        context.storage_state(path=str(path))
        print(f"\n[auth] Session saved → {path.resolve()}\n")
    except (PlaywrightError, OSError) as exc:
        # Cleanup: saving the session is supplementary; warn without exposing session data.
        print(f"\n[auth] WARNING: could not save session: {type(exc).__name__}\n")
