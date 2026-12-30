"""Opening Show as a table and returning to the report."""

from __future__ import annotations

import re
import time
from collections.abc import Sequence
from playwright.sync_api import Locator
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.errors import (
    LoadTimeoutError,
    ReadError,
    redact_read_error,
    restore_read_state,
    save_read_state,
    handle_cleanup_error,
)
from core.portal.page import OverlayOptions
from core.components.visual import (
    EXACT_VISUAL_ANCESTOR,
    VisualContainerOptions,
    find_visual_container,
)
from pages.authorities_status.helpers import (
    BACK_CONTROL_SCRIPT_JS,
    OPEN_SHOW_AS_TABLE_2_JS,
    OPEN_SHOW_AS_TABLE_JS,
    plain,
)


class AuthoritiesShowAsTable:
    """Opening Show as a table and returning to the report."""

    def _menu_items(self, labels: Sequence[str]) -> Locator:
        """Visible menu or button labels in the report frame and the outer page."""
        frame = self._report_frame()
        found: Locator | None = None
        for root in (frame, self.page):
            for label in labels:
                piece = root.get_by_role("menuitem", name=label, exact=True).or_(
                    root.get_by_role("button", name=label, exact=True)
                ).or_(root.get_by_text(label, exact=True))
                found = piece if found is None else found.or_(piece)
        if found is None:
            return frame.get_by_text("\u0000", exact=True)
        return found.filter(visible=True)

    def _back_button_pattern(self) -> re.Pattern[str]:
        """Hebrew and English labels for leaving Show as a table."""
        return re.compile(r"חזרה\s*לדוח|Back to report")

    def _export_search_roots(self) -> list:
        """Report iframe, then every other frame, then the host page."""
        roots: list = []
        content = None
        content = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame()),
            description='AuthoritiesStatusPage._export_search_roots: read for _export_search_roots',
            retry_on=(PlaywrightError,),
        )
        if content is not None:
            roots.append(content)
        for frame in self.page.frames:
            if frame is content:
                continue
            roots.append(frame)
        roots.append(self.page)
        return roots

    def _back_label_text(self, raw: str) -> str:
        """Leave-control label with bidi marks and one leading < removed."""
        text = plain(raw)
        if text.startswith("<"):
            text = text[1:].strip()
        return text

    def _compact_back_box(self) -> dict | None:
        """Smallest visible Back to report control, or None.

        A paragraph that merely contains the words is not the control.
        """
        pattern = self._back_button_pattern()
        best: tuple[float, dict] | None = None
        for root in self._export_search_roots():
            item = root.get_by_text(pattern)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(item.count(), 8)),
                description='AuthoritiesStatusPage._compact_back_box: read for item',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = item.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                def _read_attempt_E184(_retry_step):
                    nonlocal box
                    if not node.is_visible():
                        return ("continue", None)
                    text = self._back_label_text(node.inner_text(timeout=200) or "")
                    if len(text) > 32 or pattern.search(text) is None:
                        return ("continue", None)
                    box = node.bounding_box()
                _read_signal_E184 = self.retry_with_backoff(_read_attempt_E184, description='AuthoritiesStatusPage._compact_back_box: read for node', retry_on=(PlaywrightError,))
                if _read_signal_E184 is not None:
                    if _read_signal_E184[0] == 'continue':
                        continue
                if box is None or box["width"] < 8 or box["height"] < 8:
                    continue
                if box["width"] > 360 or box["height"] > 48:
                    continue
                area = box["width"] * box["height"]
                if best is None or area < best[0]:
                    best = (area, box)
        if best is None:
            return None
        return best[1]

    def _back_control_script(self, *, present: bool, point: bool = False) -> str:
        """Document script that reports a compact Back to report control."""
        if point:
            found = "{ x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 }"
            missing = "null"
        elif present:
            found = "true"
            missing = "false"
        else:
            found = "false"
            missing = "true"
        return BACK_CONTROL_SCRIPT_JS.replace("__AUTHORITIES_FOUND__", found).replace("__AUTHORITIES_MISSING__", missing)

    def _click_back_via_pointer(self) -> bool:
        """Pointer-click the smallest visible Back to report control."""
        box = self._compact_back_box()
        if box is None:
            return False
        try:
            self.page.mouse.click(
                box["x"] + box["width"] / 2,
                box["y"] + box["height"] / 2,
            )
            self._back_button_gone(timeout_ms=4000)
            return True
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_via_pointer: cleanup for self.page.mouse')
            return False

    def _click_back_to_report(self) -> bool:
        """Click Back to report in whichever frame painted it.

        The label is often ``< חזרה לדוח``, so an exact accessible-name match
        misses the control. A DOM ``click()`` is ignored; the pointer click
        is the one Power BI handles.
        """
        if self._click_back_via_pointer():
            return True
        pattern = self._back_button_pattern()
        for root in self._export_search_roots():
            item = root.get_by_text(pattern)
            try:
                count = min(item.count(), 6)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for item')
                continue
            for index in range(count):
                node = item.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    text = self._back_label_text(node.inner_text(timeout=200) or "")
                    if len(text) > 32 or pattern.search(text) is None:
                        continue
                    box = node.bounding_box()
                    if (
                        box is None
                        or box["width"] < 8
                        or box["height"] < 8
                        or box["width"] > 360
                        or box["height"] > 48
                    ):
                        continue
                    node.click(timeout=2000)
                    node.wait_for(state="hidden", timeout=2500)
                    return True
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for node')
                    continue
        script = self._back_control_script(present=True, point=True)
        for root in self._export_search_roots():
            try:
                point = root.evaluate(script)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for root')
                continue
            if not point:
                continue
            origin_x = 0.0
            origin_y = 0.0
            if root is not self.page:
                try:
                    origin = root.frame_element().bounding_box()
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for root.frame_element()')
                    origin = None
                if not origin:
                    continue
                origin_x = origin["x"]
                origin_y = origin["y"]
            try:
                self.page.mouse.click(origin_x + point["x"], origin_y + point["y"])
                self._back_button_gone(timeout_ms=2500)
                return True
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_back_to_report: cleanup for self.page.mouse')
                continue
        return False

    def _back_button_gone(self, timeout_ms: int | None = None) -> None:
        """Wait until no compact Back to report control remains in any frame."""
        limit = 4000 if timeout_ms is None else timeout_ms
        if self._compact_back_box() is None:
            return
        deadline = time.monotonic() + (limit / 1000)
        present = self._back_control_script(present=True)
        gone = self._back_control_script(present=False)
        while time.monotonic() < deadline:
            if self._compact_back_box() is None:
                return
            remaining = int((deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                break
            holder = None
            for root in self._export_search_roots():
                try:
                    if root.evaluate(present):
                        holder = root
                        break
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._back_button_gone: cleanup for timeout_ms={redact_read_error(timeout_ms)}")
                    continue
            if holder is None:
                if self._compact_back_box() is None:
                    return
                break
            started = time.monotonic()
            try:
                holder.wait_for_function(gone, timeout=remaining)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._back_button_gone: cleanup for timeout_ms={redact_read_error(timeout_ms)}")
                break
            if self._compact_back_box() is None:
                return
            if time.monotonic() - started < 0.05:
                break
        if self._compact_back_box() is not None:
            raise AssertionError("compact Back to report control stayed visible")

    def _menu_blocks_back(self) -> bool:
        """True when a context menu is up and the export view is not open."""
        if self._compact_back_box() is not None:
            return False
        if self._export_grid_open():
            return False
        for root in self._export_search_roots():
            menu = root.locator("[role='menu']").filter(visible=True)
            try:
                if menu.count() > 0:
                    return True
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._menu_blocks_back: cleanup for menu')
                continue
        return False

    def _dismiss_context_menu(self) -> None:
        """Close a leftover Power BI context menu without treating it as table view."""
        self.dismiss_overlay(
            options=OverlayOptions(
                escape_count=2,
                escape_wait_ms=150,
                click_backdrop=False,
                cleanup_errors=True,
                diagnostic="AuthoritiesStatusPage._dismiss_context_menu: cleanup for _dismiss_context_menu",
            )
        )

    def _hierarchy_only_menu(self) -> bool:
        """True when the open menu is drill commands and not Show as a table."""
        items = [item for item in self._open_menu_text() if item]
        if not items:
            return False
        pattern = self._show_table_pattern()
        if any(pattern.search(item) for item in items):
            return False
        return any("הרמה הבאה" in item for item in items)

    def _back_to_report(self, name: str) -> None:
        """Leave Show as a table so the next sub-tab can open.

        A missing control is a clean return when the export grid is already
        gone. The authority table is not that grid. A hierarchy menu left
        open after a missed Show as a table is dismissed and is not a
        table-view failure.
        """
        if self._hierarchy_only_menu():
            self._dismiss_context_menu()
        if self._compact_back_box() is None and not self._export_grid_open():
            return
        clicked = self._click_back_to_report()
        if not clicked and self._compact_back_visible(4000):
            clicked = self._click_back_to_report()
        if not clicked:
            if self._export_view_open():
                raise AssertionError(
                    f"{name}: 'חזרה לדוח' did not leave Show as a table "
                    f"(back_visible={self._compact_back_box() is not None}, "
                    f"export_grid={self._export_grid_open()})"
                )
            return
        try:
            self._back_button_gone(timeout_ms=4000)
        except (PlaywrightError, ReadError, LoadTimeoutError) as exc:
            # Cleanup: Already raises a chained, named assertion when returning from Show as a table fails.
            raise AssertionError(
                f"{name}: 'חזרה לדוח' stayed visible after Show as a table"
            ) from exc

    def _show_table_pattern(self) -> re.Pattern[str]:
        """Hebrew and English labels for Power BI's Show as a table command."""
        return re.compile(r"הצג\s*כ?\s*טבלה|Show as a table", re.IGNORECASE)

    def _click_show_table_in_any_frame(self) -> bool:
        """Click Show as a table in the report frame, the page, or a nested frame."""
        pattern = self._show_table_pattern()
        try:
            self._report_frame().get_by_text(pattern).filter(visible=True).first.wait_for(
                state="visible", timeout=800
            )
        except PlaywrightTimeoutError as timeout_error:
            # Optional UI: This gesture may not open a menu in the report frame.
            # Search the other frames; callers try other gestures and fail if no table opens.
            if self.page.is_closed():
                raise ReadError(
                    "AuthoritiesStatusPage._click_show_table_in_any_frame: page closed while waiting for the table menu"
                ) from timeout_error
        except PlaywrightError as read_error:
            raise ReadError(
                "AuthoritiesStatusPage._click_show_table_in_any_frame: read for table menu: "
                f"{type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error
        roots = list(self.page.frames) + [self.page]
        for frame in roots:
            item = frame.get_by_text(pattern).filter(visible=True)
            try:
                if item.count() == 0:
                    continue
                item.first.click(timeout=2000)
                return True
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._click_show_table_in_any_frame: read for item: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _open_menu_text(self) -> list[str]:
        """Visible context-menu labels, for the error when Show as a table is missing."""
        frame = self._report_frame()
        nodes = frame.locator("[role='menu'] [role='menuitem'], [role='menuitem']")
        found: list[str] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 16)),
            description='AuthoritiesStatusPage._open_menu_text: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            _read_state_E200 = {}
            def _read_attempt_E200(_retry_step):
                nonlocal found
                if _read_state_E200:
                    if 'found' in _read_state_E200:
                        found = restore_read_state(_read_state_E200['found'])
                else:
                    _read_state_E200['__saved__'] = True
                    try:
                        _read_state_E200['found'] = save_read_state(found)
                    except NameError:
                        pass  # The variable is initialized by this read.
                if not nodes.nth(index).is_visible():
                    return ("continue", None)
                found.append(plain(nodes.nth(index).inner_text(timeout=300) or ""))
            _read_signal_E200 = self.retry_with_backoff(_read_attempt_E200, description='AuthoritiesStatusPage._open_menu_text: read for nodes.nth(index)', retry_on=(PlaywrightError,))
            if _read_signal_E200 is not None:
                if _read_signal_E200[0] == 'continue':
                    continue
        return found

    def _open_show_as_table(self, visual: Locator, name: str) -> None:
        """Right-click the visual, then choose Show as a table.

        The plot rectangle selects a point instead of opening a menu, so the
        header strip and the keyboard context menu are tried as well.
        """
        self.retry_with_backoff(
            lambda _retry_step: (visual.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        box = visual.bounding_box()
        if box is None:
            raise AssertionError(f"{name}: chart plot has no box to right-click")
        try:
            hit = visual.evaluate(
                OPEN_SHOW_AS_TABLE_JS
            )
        except PlaywrightError:
            # Cleanup: Captures the element under the chart only for the eventual menu-opening error message.
            hit = {}
        gestures = (
            (box["x"] + box["width"] / 2, box["y"] + min(28, box["height"] * 0.08)),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.7),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.45),
        )
        for x, y in gestures:
            self.page.mouse.click(x, y, button="right")
            if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                return
            if self._hierarchy_only_menu():
                # The plot rectangle opened drill commands. Stop right-clicking it.
                self._dismiss_context_menu()
                break
            self._dismiss_context_menu()
        try:
            visual.click(
                position={
                    "x": max(8, box["width"] / 2),
                    "y": max(8, min(24, box["height"] * 0.08)),
                },
                force=True,
                timeout=3000,
            )
            self.page.keyboard.press("Shift+F10")
            if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                return
            self._dismiss_context_menu()
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        more = visual.get_by_role(
            "button", name=re.compile(r"אפשרויות|More options")
        )
        for x in (box["x"] + 18, box["x"] + box["width"] - 18):
            self.page.mouse.move(x, box["y"] + 14)
            try:
                if more.count() > 0:
                    more.first.click(force=True, timeout=2000)
                    if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                        return
                    if self._hierarchy_only_menu():
                        self._dismiss_context_menu()
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        try:
            target = find_visual_container(None, anchor=visual, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='anchor'))
            target.hover(timeout=2000)
            button = target.locator(
                "[class*='visualHeader'] button, [class*='vcHeader'] button, "
                "[class*='visualTitle'] button"
            ).filter(visible=True)
            if button.count() > 0:
                button.first.click(timeout=2000)
                if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                    return
                self._dismiss_context_menu()
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        try:
            self.page.mouse.move(box["x"] + 24, box["y"] + 12)
            point = visual.evaluate(
                OPEN_SHOW_AS_TABLE_2_JS
            )
            if point:
                origin = self._report_frame().frame_element().bounding_box() or {
                    "x": 0,
                    "y": 0,
                }
                self.page.mouse.click(origin["x"] + point["x"], origin["y"] + point["y"])
                if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                    return
                self._dismiss_context_menu()
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._open_show_as_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        raise AssertionError(
            f"{name}: 'הצג כטבלה' was not in the context menu "
            f"(items={self._open_menu_text()}, hit={hit})"
        )
