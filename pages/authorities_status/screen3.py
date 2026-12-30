"""Authorities Status report — Screen 3."""

from __future__ import annotations

from playwright.sync_api import Locator, expect
from core.components.virtual_grid import collect_virtualized_rows
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY

from pages.authorities_status.common import (
    AuthoritiesStatusCommon,
    FILTER_ROLES,
    load_script,
    plain,
    quote_spellings,
    summary_mapping,
)


MARK_SCREEN3_SUMMARY_HOSTS_JS = load_script("screen3/mark_screen3_summary_hosts.js")
CLEAR_ATTRIBUTE_MARKS_JS = load_script("common/clear_attribute_marks.js")



class AuthoritiesStatusScreen3(AuthoritiesStatusCommon):
    def _screen_3_page_name(self) -> str:
        """Trailing segment of the stored Screen 3 title."""
        title = self._screen_3_title or ""
        if " - " in title:
            return title.rsplit(" - ", 1)[-1].strip()
        return title

    def _screen_3_ready_locator(self) -> Locator:
        """Exact Screen 3 heading, including quote variants."""
        frame = self._report_frame()
        locator: Locator | None = None
        for name in quote_spellings(self._screen_3_page_name()):
            piece = frame.get_by_role("document", name=name).or_(
                frame.get_by_text(name, exact=True)
            )
            locator = piece if locator is None else locator.or_(piece)
        if locator is None:
            return frame.get_by_text("\u0000", exact=True)
        return locator

    def _screen_3_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the Screen 3 page name.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_screen_3_idle()
        return False

    def wait_for_screen_3_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 3 is ready."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        # Optional UI: Screen 3 spinner may be absent; only absence is tolerable, while a stuck spinner must fail.
        # The report may finish loading before this check; a zero count confirms absence.
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage.wait_for_screen_3_idle: read for spinner: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        expect(self._screen_3_ready_locator().first).to_be_visible(timeout=self.timeout)

    def open_screen_3(self, title: str) -> None:
        """Open the Screen 3 page named by the golden title. Do not assert it."""
        self._screen_3_title = title
        labels = self._page_nav_labels(title)
        opened = self._click_page_nav(labels)
        if not opened and not self._locator_visible(self._screen_3_ready_locator()):
            raise AssertionError(
                f"Screen 3 navigation control for {title!r} was not visible "
                f"(controls={self._visible_nav_names()})"
            )
        self.wait_for_screen_3_idle()

    def select_screen_3_filter(self, slicer_id: str, value: str) -> None:
        """Select one label on Screen 3. A later call does not clear prior labels."""
        role_name = self._role_name(slicer_id)
        if slicer_id == "date":
            self._select_date(value, settle=self._screen_3_settle)
            return
        slicer = self._slicer(slicer_id, role_name, settle=self._screen_3_settle)
        control = slicer.control(slicer_id)
        has_combo = self.retry_with_backoff(
            lambda _retry_step: (control.count() > 0),
            description=f"AuthoritiesStatusPage.select_screen_3_filter: read for slicer_id={redact_read_error(slicer_id)}, value={redact_read_error(value)}",
            retry_on=(PlaywrightError,),
        )
        if has_combo:
            slicer.select(slicer_id, value)
            return
        self._select_sandbox(role_name, value)
        self.wait_for_screen_3_idle()

    def screen_3_section_visible(self, section: str) -> bool:
        """True when that Screen 3 block is on the open page. ``title`` is never a section."""
        def _read_attempt_E105(_retry_step):
            if section == "date":
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת תאריך", exact=True
                )
                return ("return", (control.count() > 0 and control.first.is_visible()))
            if section == "filters":
                for slicer_id, role_name in FILTER_ROLES:
                    if slicer_id == "date":
                        continue
                    field, _frame = self._sandbox_input(role_name)
                    if field is not None and field.is_visible():
                        return ("return", (True))
                    control = self._report_frame().get_by_role(
                        "combobox", name=role_name, exact=True
                    )
                    if control.count() > 0 and control.first.is_visible():
                        return ("return", (True))
                return ("return", (False))
            if section == "table_data":
                return ("return", (self._screen3_authority_grid() is not None))
            if section == "show_as_table_summary":
                return ("return", (self._locator_visible(self._screen_3_ready_locator())))
        _read_signal_E105 = self.retry_with_backoff(_read_attempt_E105, description=f"AuthoritiesStatusPage.screen_3_section_visible: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,))
        if _read_signal_E105 is not None:
            return _read_signal_E105[1]
        return False

    def _mark_screen3_summary_hosts(self) -> list[Locator]:
        """Up to four visuals to export. Non-table visuals come first."""
        frame = self._report_frame()
        attr = "data-authorities-s3-sum"
        count = self.retry_with_backoff(
            lambda _retry_step: (frame.evaluate(
                MARK_SCREEN3_SUMMARY_HOSTS_JS,
                attr,
            )),
            description='AuthoritiesStatusPage._mark_screen3_summary_hosts: read for frame',
            retry_on=(PlaywrightError,),
        )
        hosts: list[Locator] = []
        for index in range(int(count or 0)):
            hosts.append(frame.locator(f'[{attr}="{index}"]').first)
        return hosts

    def _clear_screen3_summary_hosts(self) -> None:
        """Drop Screen 3 summary marks."""
        try:
            self._report_frame().evaluate(
                CLEAR_ATTRIBUTE_MARKS_JS,
                "data-authorities-s3-sum",
            )
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._clear_screen3_summary_hosts: cleanup for self._report_frame()')

    def _read_screen3_table(self) -> list[dict]:
        """Authority rows from the visible Screen 3 grid."""
        grid = self._screen3_authority_grid()
        if grid is None:
            return []
        self.retry_with_backoff(
            lambda _retry_step: (grid.scroll_into_view_if_needed(timeout=self.timeout)),
            description='AuthoritiesStatusPage._read_screen3_table: read for _read_screen3_table',
            retry_on=(PlaywrightError,),
        )
        rows = collect_virtualized_rows(
            grid,
            self._read_screen3_visible,
            lambda row: plain(row.get("רשות", ""))
            or "\x1f".join(str(value) for value in row.values()),
            timeout_ms=self.timeout,
        )
        if not rows:
            raise AssertionError("table_data: authority grid returned no rows")
        return rows

    def _click_show_table_menuitem(self) -> bool:
        """Click the Show-as-a-table menu item already painted in a context menu."""
        frame = self._report_frame()
        nodes = frame.locator("[role='menu'] [role='menuitem'], [role='menuitem']")
        pattern = self._show_table_pattern()
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 16)),
            description='AuthoritiesStatusPage._click_show_table_menuitem: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                text = None
            def _read_attempt_E250(_retry_step):
                nonlocal text
                if not node.is_visible():
                    return ("continue", None)
                text = plain(node.inner_text(timeout=300) or "")
            _read_signal_E250 = self.retry_with_backoff(_read_attempt_E250, description='AuthoritiesStatusPage._click_show_table_menuitem: read for node', retry_on=(PlaywrightError,))
            if _read_signal_E250 is not None:
                if _read_signal_E250[0] == 'continue':
                    continue
            if pattern.search(text) is None:
                continue
            try:
                box = node.bounding_box()
                if box:
                    self.page.mouse.click(
                        box["x"] + box["width"] / 2,
                        box["y"] + box["height"] / 2,
                    )
                else:
                    node.click(force=True, timeout=2000)
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._click_show_table_menuitem: read for node: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            if self._show_table_confirmed(8000):
                return True
            try:
                self.dismiss_overlay(options=ESCAPE_OVERLAY)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._click_show_table_menuitem: cleanup for _click_show_table_menuitem')
        return False

    def _probe_show_table(self, visual: Locator) -> bool:
        """Open Show as a table from the visual header or a plot right-click."""
        box = visual.bounding_box()
        if box is None:
            return False
        if self._export_grid_open():
            return True
        try:
            self.dismiss_overlay(options=ESCAPE_OVERLAY)
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._probe_show_table: cleanup for visual={redact_read_error(visual)}")
        points = (
            (box["x"] - 24, box["y"] + 18, "left"),
            (box["x"] - 8, box["y"] - 16, "left"),
            (box["x"] + 10, box["y"] - 24, "left"),
            (box["x"] + 16, box["y"] + 10, "right"),
            (box["x"] + box["width"] / 2, box["y"] + 24, "right"),
        )
        seen: list[list[str]] = []
        for x, y, button in points:
            self.page.mouse.click(x, y, button=button)
            items = self._open_menu_text()
            if items and items not in seen:
                seen.append(items)
            if self._click_show_table_menuitem():
                return True
            if self._click_show_table_in_any_frame() and self._show_table_confirmed(4000):
                return True
            if self._export_grid_open():
                return True
            try:
                self.dismiss_overlay(options=ESCAPE_OVERLAY)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._probe_show_table: cleanup for visual={redact_read_error(visual)}")
        self._screen3_menu_samples = seen
        return False

    def _summary_from_open_export(self) -> dict:
        """Read every Show-as-a-table grid that is already open, then return."""
        if not self._export_grid_open() and not self._compact_back_visible(4000) and not self._export_grid_open():
            samples = getattr(self, "_screen3_menu_samples", [])
            raise AssertionError(
                "show_as_table_summary: Show as a table view did not open "
                f"(menus={samples})"
            )
        rows = self._read_open_export_rows()
        summary = summary_mapping(rows)
        self._back_to_report("show_as_table_summary")
        if not summary:
            raise AssertionError(
                "show_as_table_summary: Show as a table returned no summary row "
                f"(rows={rows})"
            )
        return summary

    def _read_show_as_table_summary(self) -> dict:
        """One summary mapping from Show as a table, then back to the report."""
        probed: list[Locator] = []
        plot = self._screen3_map_plot()
        if plot is not None:
            probed.append(plot)
        grid = self._screen3_authority_grid()
        if grid is not None:
            probed.append(grid)
        self._screen3_menu_samples = []
        error: Exception | None = None
        for host in probed:
            if not self._probe_show_table(host):
                continue
            try:
                return self._summary_from_open_export()
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._read_show_as_table_summary: read for _read_show_as_table_summary: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        if error is not None:
            if isinstance(error, AssertionError):
                raise error
            raise AssertionError(
                f"show_as_table_summary: Show as a table failed ({error})"
            ) from error
        raise AssertionError(
            "show_as_table_summary: Show as a table was not opened "
            f"(menus={getattr(self, '_screen3_menu_samples', [])})"
        )

    def _wait_for_screen3_authority_headers(self) -> None:
        """Wait until the authority grid headers can be read."""

        def _headers_ready(_retry_step):
            if self._screen3_authority_grid() is None:
                raise PlaywrightError(
                    "Screen 3 authority grid headers are not readable"
                )
            return True

        self.retry_with_backoff(
            _headers_ready,
            description="AuthoritiesStatusPage.read_screen_3_metrics: read for authority grid headers",
            retry_on=(PlaywrightError,),
        )

    def read_screen_3_metrics(self) -> dict:
        """Screen 3 date, filters, authority table, and Show-as-a-table summary."""
        expect(self._screen_3_ready_locator().first).to_be_visible(timeout=self.timeout)
        self._wait_for_screen3_authority_headers()
        return {
            "date": self._read_date(),
            "filters": {
                "district": self._selected_filter_label("district"),
                "sub_district": self._selected_filter_label("sub_district"),
            },
            "table_data": self._read_screen3_table(),
            "show_as_table_summary": self._read_show_as_table_summary(),
        }
