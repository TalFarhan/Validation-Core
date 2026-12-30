"""Authorities Status report — Screen 5."""

from __future__ import annotations

from playwright.sync_api import expect
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY

from pages.authorities_status.common import (
    AuthoritiesStatusCommon,
    canon_date,
    fold_quotes,
    load_script,
)


CLICK_TARGETS_BUTTON_JS = load_script("screen5/click_targets_button.js")



class AuthoritiesStatusScreen5(AuthoritiesStatusCommon):
    def _click_targets_button(self, caption: str = "לצפייה ביעדים") -> None:
        """Click the bookmark whose visible caption is ``caption``.

        The control is a bookmark link. Its accessible name is the tooltip,
        not the painted caption, and a date popup can sit in front of it.
        """
        try:
            self.dismiss_overlay(options=ESCAPE_OVERLAY)
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._click_targets_button: cleanup for caption={redact_read_error(caption)}")
        frame = self._report_frame()
        folded = fold_quotes(caption)
        groups = (
            frame.locator("a, [role='link'], button, [role='button']").filter(
                has_text=caption
            ),
            frame.get_by_text(caption, exact=True),
        )
        for group in groups:
            count = self.retry_with_backoff(
                lambda _retry_step: (group.count()),
                description=f"AuthoritiesStatusPage._click_targets_button: read for caption={redact_read_error(caption)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = group.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    shown = None
                def _read_attempt_E266(_retry_step):
                    nonlocal shown
                    if not node.is_visible():
                        return ("continue", None)
                    shown = fold_quotes(
                        node.get_attribute("aria-label")
                        or node.inner_text(timeout=500)
                        or ""
                    )
                _read_signal_E266 = self.retry_with_backoff(_read_attempt_E266, description=f"AuthoritiesStatusPage._click_targets_button: read for caption={redact_read_error(caption)}", retry_on=(PlaywrightError,))
                if _read_signal_E266 is not None:
                    if _read_signal_E266[0] == 'continue':
                        continue
                if shown and shown != folded and not shown.endswith(folded):
                    continue
                if shown and len(shown) > len(folded) + 24:
                    continue
                node.click(force=True, timeout=5000)
                return
        clicked = False
        try:
            clicked = bool(
                self._report_content_frame().evaluate(
                    CLICK_TARGETS_BUTTON_JS,
                    caption,
                )
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._click_targets_button: read for caption={redact_read_error(caption)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        if not clicked:
            raise AssertionError("Targets control 'לצפייה ביעדים' was not visible")

    def _caption_visible(self, caption: str) -> bool:
        """True when this bookmark caption is painted in the report."""
        nodes = self._report_frame().get_by_text(caption, exact=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 6)),
            description=f"AuthoritiesStatusPage._caption_visible: read for caption={redact_read_error(caption)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            if self.retry_with_backoff(lambda _retry_step: (nodes.nth(index).is_visible()), description=f"AuthoritiesStatusPage._caption_visible: read for caption={redact_read_error(caption)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _ensure_targets_page(self, block: dict) -> None:
        """Stay on the bookmark that shows the task slicer.

        The header caption is the page title on both bookmarks. The painted
        caption ``לצפייה ביעדים`` is the task bookmark. Clicking it opens the
        goals list, so it is used only to leave that list when the task
        slicer is missing and the return caption is showing.
        """
        role_name = self._filter_role_name("בחירת_משימות_מתוך_יעדים")
        host = self._task_slicer_host(role_name)
        if host is None and not self._caption_visible("לצפייה ביעדים"):
            self._click_targets_button("לצפייה במשימות")
            words = role_name.split()
            tail = " ".join(words[words.index("מתוך") :]) if "מתוך" in words else role_name
            expect(self._report_frame().get_by_text(tail, exact=False).first).to_be_visible(
                timeout=self.timeout
            )
            host = self._task_slicer_host(role_name)
        if host is None:
            raise AssertionError(
                "Slicer 'בחירת משימות מתוך יעדים' was not visible on the targets page"
            )
        expect(host).to_be_visible(timeout=self.timeout)
        report_date = block.get("date") if isinstance(block, dict) else None
        if isinstance(report_date, list):
            values = [str(item) for item in report_date if item is not None]
            if len(values) >= 2:
                wanted = {canon_date(values[0]), canon_date(values[1])}
                shown = {
                    canon_date(str(item.get("text") or ""))
                    for item in self._header_dates()
                }
                if not wanted <= shown:
                    self._select_date_range(values[0], values[1])

    def open_screen_5(self, title: str) -> None:
        """Open Screen 5 from the golden title."""
        self.open_screen_by_title(title)

    def read_screen_5_metrics(self, block: dict) -> dict:
        """Screen 5 metrics for the keys present on ``block``."""
        return self.read_block_metrics(block)
