"""Investigation and feedback grid readers."""

from __future__ import annotations

import re
import time
from playwright.sync_api import Error, Locator, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.components.virtual_grid import collect_virtualized_rows
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.portal.page import OverlayOptions
from core.components.visual import (
    VISUAL_HOST_ANCESTORS,
    VisualContainerOptions,
    find_visual_container,
)
from core.text import normalize_text, render_bidi_patterns
from pages.public_inquiries.helpers import (
    CELL_TEXT,
    QUOTE_TEXT,
    RowKeyState,
    bind_viewport,
    map_bound_rows,
    match_header_field,
    project_bound_row,
)


_SHOW_TABLE_PATTERN = re.compile(r"הצג\s*כ?\s*טבלה|Show as a table", re.IGNORECASE)
_BACK_TO_REPORT_PATTERN = re.compile(r"חזרה\s*לדוח|Back to report")
_GRID_DATA_JS = render_bidi_patterns("""
(el) => {
  const textOf = (node) => (node.innerText || "")
    .replace(/[{{bidi:standard}}]/g, "")
    .replace(/\\s+/g, " ")
    .trim();
  const headers = el.querySelectorAll("[role='columnheader']").length;
  const scopes = [];
  const mid = el.querySelector(".mid-viewport");
  if (mid) scopes.push(mid);
  scopes.push(el);
  for (const scope of scopes) {
    for (const cell of scope.querySelectorAll("[role='gridcell'], [role='cell'], td")) {
      if (textOf(cell)) return {headers, data: true};
    }
    if (scope === mid) {
      for (const wrap of scope.querySelectorAll(".pivotTableCellWrap")) {
        if (textOf(wrap)) return {headers, data: true};
      }
    }
  }
  for (const row of el.querySelectorAll("[role='row']")) {
    if (row.querySelector("[role='columnheader']")) continue;
    if (textOf(row)) return {headers, data: true};
  }
  return {headers, data: false};
}
""")
_GRID_PAINT_JS = render_bidi_patterns("""
(el) => {
  const textOf = (node) => (node.innerText || "")
    .replace(/[{{bidi:standard}}]/g, "")
    .replace(/\\s+/g, " ")
    .trim();
  const mid = el.querySelector(".mid-viewport");
  const scopes = mid ? [mid, el] : [el];
  for (const scope of scopes) {
    for (const cell of scope.querySelectorAll("[role='gridcell'], [role='cell'], td")) {
      if (textOf(cell)) return true;
    }
    if (scope === mid) {
      for (const wrap of scope.querySelectorAll(".pivotTableCellWrap")) {
        if (textOf(wrap)) return true;
      }
    }
  }
  for (const row of el.querySelectorAll("[role='row']")) {
    if (row.querySelector("[role='columnheader']")) continue;
    if (textOf(row)) return true;
  }
  return false;
}
""")
_GRID_CELLS_JS = """
(el) => {
  const rawText = (node) => ((node.innerText || node.textContent || "").split("\\n")[0]);
  const attr = (node, name) => node.getAttribute(name) || "";
  const colAttr = (node) => attr(node, "column-index") || attr(node, "data-col-index");
  const visible = (node) => {
    const style = window.getComputedStyle(node);
    if (style.display === "none" || style.visibility === "hidden") return false;
    const rect = node.getBoundingClientRect();
    return rect.width >= 2 && rect.height >= 2;
  };
  const box = (node) => {
    const rect = node.getBoundingClientRect();
    return {left: rect.left, right: rect.right, top: rect.top, width: rect.width, height: rect.height};
  };
  const intersects = (rect, view) => (
    rect.right > view.left + 1 && rect.left < view.right - 1
    && (rect.top + rect.height) > view.top + 1 && rect.top < (view.top + view.height) - 1
  );
  const view = box(el);
  const extraY = (node) => node.scrollHeight - node.clientHeight;
  const scrollsY = (node) => {
    const value = window.getComputedStyle(node).overflowY;
    return value === "auto" || value === "scroll" || value === "overlay";
  };
  const family = [];
  const push = (node) => { if (node && family.indexOf(node) === -1) family.push(node); };
  const host = el.parentElement || el;
  push(host);
  host.querySelectorAll("*").forEach(push);
  let scroller = null;
  let room = 0;
  for (const node of family) {
    const gap = extraY(node);
    if (gap > 1 && scrollsY(node) && gap > room) {
      scroller = node;
      room = gap;
    }
  }
  if (!scroller) {
    for (const node of family) {
      const gap = extraY(node);
      if (gap > room) {
        scroller = node;
        room = gap;
      }
    }
  }
  const scrollTop = scroller ? scroller.scrollTop : 0;
  const cellOf = (node) => {
    const rect = box(node);
    return {
      text: rawText(node),
      queryRef: attr(node, "data-query-ref"),
      columnIndex: colAttr(node),
      ariaCol: attr(node, "aria-colindex"),
      centerX: (rect.left + rect.right) / 2
    };
  };
  const headers = [];
  for (const node of el.querySelectorAll("[role='columnheader']")) {
    if (!visible(node)) continue;
    const rect = box(node);
    if (!intersects(rect, view)) continue;
    headers.push({
      text: rawText(node),
      queryRef: attr(node, "data-query-ref"),
      columnIndex: colAttr(node),
      ariaCol: attr(node, "aria-colindex"),
      left: rect.left,
      right: rect.right
    });
  }
  const rows = [];
  const pushRow = (ariaRow, top, nodes) => {
    const cells = [];
    for (const node of nodes) {
      if (!visible(node)) continue;
      const rect = box(node);
      if (!intersects(rect, view)) continue;
      cells.push(cellOf(node));
    }
    if (!cells.length) return;
    rows.push({ariaRow: ariaRow || "", top: top, cells: cells});
  };
  let roleCount = 0;
  for (const row of el.querySelectorAll("[role='row']")) {
    if (!visible(row)) continue;
    if (row.querySelector("[role='columnheader']")) continue;
    const rect = box(row);
    if (!intersects(rect, view)) continue;
    let nodes = row.querySelectorAll("[role='rowheader'], [role='gridcell'], [role='cell'], td");
    if (!nodes.length) nodes = row.querySelectorAll(".pivotTableCellWrap");
    const before = rows.length;
    pushRow(attr(row, "aria-rowindex"), rect.top, nodes);
    if (rows.length > before) roleCount += 1;
  }
  if (!roleCount) {
    const mid = el.querySelector(".mid-viewport") || el;
    const groups = new Map();
    for (const node of mid.querySelectorAll(".pivotTableCellWrap")) {
      if (!visible(node)) continue;
      if (node.closest("[role='columnheader']")) continue;
      const rect = box(node);
      if (!intersects(rect, view)) continue;
      const band = Math.round((scrollTop + rect.top) / 8);
      if (!groups.has(band)) groups.set(band, {ariaRow: "", top: rect.top, cells: []});
      groups.get(band).cells.push(cellOf(node));
    }
    for (const group of groups.values()) {
      if (group.cells.length) rows.push(group);
    }
  }
  return {scrollTop: scrollTop, headers: headers, rows: rows};
}
"""
_FEEDBACK_HEADER = re.compile(r"שליחת הסקר")


class PublicInquiriesGrids:
    """Investigation and feedback grid readers."""

    def read_investigation_rows(self) -> list[dict]:
        """Investigation grid rows keyed by the YAML field names. Blank cells are ''."""
        return self._read_grid(self.INVESTIGATION_HEADERS)

    def read_feedback_rows(self) -> list[dict]:
        """Feedback grid rows, including comments. Blank cells are ''.

        After the YAML range is active, wait until the survey-sent visual
        paints a data cell. A header-only body raises with the step, host,
        active range, and cause. It is not returned as ``[]``.
        """
        host = self._feedback_table_host()
        self._settle_grid_host(host)
        host = self._feedback_table_host()
        self._poll_grid_data(host, timeout_ms=self.timeout)
        rows = self._read_grid(self.FEEDBACK_HEADERS)
        if rows:
            return [self._normalize_feedback_row(row) for row in rows]
        host = self._feedback_table_host()
        painted = False
        painted = self.retry_with_backoff(
            lambda _retry_step: (bool(host.evaluate(_GRID_PAINT_JS))),
            description='PublicInquiriesPage.read_feedback_rows: read for host',
            retry_on=(PlaywrightError,),
        )
        grid = self._on_canvas_grid(host, self.FEEDBACK_HEADERS)
        state = (
            self._grid_state(grid)
            if grid is not None
            else self._grid_state(host)
        )
        if painted or int(state["headers"]) > 0 or self._comments_header_visible():
            raise AssertionError(
                "read_feedback_rows: selector=visual-tableEx containing "
                f"שליחת הסקר; range={self.read_date_range()!r}; "
                "cause=header-only body"
            )
        return rows

    def _normalize_feedback_row(self, row: dict) -> dict:
        """Keep feedback display text comparable with the golden strings.

        Show as a table returns the full comment. Hebrew gershayim and a
        trailing sentence period are display variants of the same comment.
        """
        item = dict(row)
        comments = normalize_text(item.get("comments", ""), rules=CELL_TEXT)
        comments = normalize_text(comments, rules=QUOTE_TEXT)
        if comments.endswith("."):
            comments = comments[:-1].rstrip()
        item["comments"] = comments
        return item

    def _read_grid(self, header_map: dict[str, tuple[str, ...]]) -> list[dict]:
        """Read the on-canvas grid, or open Show as a table when that grid has no rows.

        Column headers plus data cells are read in place, so the cell context
        menu is never opened on a table that is already visible. Show as a
        table is the fallback. After it opens, Back to report always runs.
        Headers with zero data cells are an empty table. A visual with no
        headers and no table raises.
        """
        name = "feedback grid" if "survey_sent_time" in header_map else "investigation grid"
        host = self._grid_read_host(header_map, name)
        self._settle_grid_host(host)
        self._poll_grid_data(host)
        grid = self._on_canvas_grid(host, header_map)
        state = self._grid_state(grid) if grid is not None else {"headers": 0, "data": False}
        # A body that paints fewer cells than column headers, or that still
        # scrolls sideways, is not the full table. Show as a table is that read.
        if (
            grid is not None
            and state["data"]
            and self._canvas_rows_complete(grid)
            and not self._horizontally_virtualized(grid)
        ):
            rows = self._collect_grid_rows(grid)
        elif int(state["headers"]) > 0:
            rows = self._read_via_show_as_table(host, name)
        else:
            rows = self._read_via_show_as_table(host, name)
        mapped = self._map_table_rows(rows, header_map)
        if not mapped:
            pivot = self._map_table_rows(self._read_pivot_body(host), header_map)
            if pivot:
                mapped = pivot
        self._wait_until_ready(self._current_screen_id)
        return mapped

    def _grid_read_host(self, header_map: dict[str, tuple[str, ...]], name: str) -> Locator:
        """Visual that owns this grid. Screen 4 is the survey-sent tableEx."""
        if "survey_sent_time" in header_map:
            return self._feedback_table_host()
        grid = self._visible_grid()
        if grid is None:
            raise AssertionError(f"{name!r} has no accessible table")
        return self._grid_visual_host(grid)

    def _settle_grid_host(self, host: Locator) -> None:
        """Scroll the visual into view and wait until its spinner is gone."""
        self.retry_with_backoff(
            lambda _retry_step: (host.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"PublicInquiriesPage._settle_grid_host: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        for scope in (host, self._report_frame()):
            spinner = scope.locator("[class*='spinner'], [aria-busy='true']").filter(
                visible=True
            )
            if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description=f"PublicInquiriesPage._settle_grid_host: read for host={redact_read_error(host)}", retry_on=(PlaywrightError, AssertionError,)):
                expect(spinner.first).to_be_hidden(timeout=self.timeout)

    def _poll_grid_data(self, node: Locator, timeout_ms: int = 4000) -> None:
        """Wait until a data cell is painted. A header-only body stays header-only.

        Each pass evaluates the live locator, so a grid Power BI replaces is
        the node inspected next. The wait is the next paint, bounded by a few
        seconds. ``.mid-viewport`` box height is not treated as a row. When
        the budget ends, return and leave a header-only body header-only.
        """
        deadline = time.monotonic() + (timeout_ms / 1000)
        while True:
            if self.retry_with_backoff(lambda _retry_step: (node.evaluate(_GRID_PAINT_JS)), description=f"PublicInquiriesPage._poll_grid_data: read for node={redact_read_error(node)}, timeout_ms={redact_read_error(timeout_ms)}", retry_on=(PlaywrightError,)):
                return
            if time.monotonic() >= deadline:
                return
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(0.25, remaining))

    def _grid_state(self, node: Locator) -> dict:
        """Header count and whether a non-header cell has text."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(_GRID_DATA_JS)),
            description=f"PublicInquiriesPage._grid_state: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(raw, dict):
            return {"headers": 0, "data": False}
        return {"headers": int(raw.get("headers") or 0), "data": bool(raw.get("data"))}

    def _on_canvas_grid(
        self, host: Locator, header_map: dict[str, tuple[str, ...]]
    ) -> Locator | None:
        """Visible grid inside this visual whose headers match header_map."""
        best: Locator | None = None
        best_score = 0
        for role in ("grid", "table", "treegrid"):
            nodes = host.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description=f"PublicInquiriesPage._on_canvas_grid: read for host={redact_read_error(host)}, header_map={redact_read_error(header_map)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                candidate = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not candidate.is_visible()), description=f"PublicInquiriesPage._on_canvas_grid: read for host={redact_read_error(host)}, header_map={redact_read_error(header_map)}", retry_on=(PlaywrightError,)):
                    continue
                score = self._header_overlap(candidate, header_map)
                if score > best_score:
                    best = candidate
                    best_score = score
        if best is not None:
            return best
        if self._header_overlap(host, header_map) > 0:
            return host
        return None

    def _header_overlap(
        self, node: Locator, header_map: dict[str, tuple[str, ...]]
    ) -> int:
        """How many column headers map onto header_map."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (node.get_by_role("columnheader").evaluate_all(
                "nodes => nodes.map(node => (node.innerText || '').trim())"
            )),
            description=f"PublicInquiriesPage._header_overlap: read for node={redact_read_error(node)}, header_map={redact_read_error(header_map)}",
            retry_on=(PlaywrightError,),
        )
        count = 0
        for text in raw:
            if self._field_for_header(normalize_text(str(text).split("\n", 1)[0], rules=CELL_TEXT), header_map):
                count += 1
        return count

    def _canvas_rows_complete(self, grid: Locator) -> bool:
        """True when a visible data row has a cell for every column header."""
        return self.retry_with_backoff(
            lambda _retry_step: (bool(
                grid.evaluate(
                    """(el) => {
                      const headers = el.querySelectorAll("[role='columnheader']").length;
                      if (!headers) return false;
                      let maxCells = 0;
                      for (const row of el.querySelectorAll("[role='row']")) {
                        const cells = row.querySelectorAll(
                          "[role='rowheader'], [role='gridcell'], [role='cell'], td"
                        ).length;
                        if (cells > maxCells) maxCells = cells;
                      }
                      return maxCells >= headers;
                    }"""
                )
            )),
            description=f"PublicInquiriesPage._canvas_rows_complete: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )

    def _horizontally_virtualized(self, grid: Locator) -> bool:
        """True when a column is outside the painted viewport."""
        return self.retry_with_backoff(
            lambda _retry_step: (bool(
                grid.evaluate(
                    """(el) => {
                      const nodes = [el, ...el.querySelectorAll("*")];
                      return nodes.some((node) => node.scrollWidth - node.clientWidth > 8);
                    }"""
                )
            )),
            description=f"PublicInquiriesPage._horizontally_virtualized: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )

    def _collect_grid_rows(self, grid: Locator) -> list[dict[str, str]]:
        """Virtualized rows. Each cell stays on its own row band and column."""
        self._row_key_state = RowKeyState()
        rows = collect_virtualized_rows(
            grid,
            self._visible_grid_rows,
            self._grid_row_id,
            timeout_ms=self.timeout,
        )
        if rows:
            return [project_bound_row(row) for row in rows]
        return self._read_pivot_body(grid)

    def _visible_grid_rows(self, grid: Locator) -> list[dict[str, str]]:
        """One viewport. In-view empty cells are locked so a later pass cannot fill them."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (grid.evaluate(_GRID_CELLS_JS)),
            description=f"PublicInquiriesPage._visible_grid_rows: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(raw, dict):
            return []
        return bind_viewport(raw, self._row_key_state)

    def _grid_row_id(self, row: dict[str, str]) -> str:
        """Content-Y band, or aria-rowindex while that index stays on one band.

        A repeated aria-rowindex, chat id, or other cell text is not a row id.
        An empty id is skipped by the collector instead of joining another row.
        """
        return normalize_text(str(row.get("\x00row") or ""), rules=CELL_TEXT)

    def _read_via_show_as_table(self, host: Locator, name: str) -> list[dict[str, str]]:
        """Open Show as a table, read it, and always return to the report."""
        opened = False
        error: Exception | None = None
        rows: list[dict[str, str]] = []
        try:
            self._open_show_as_table(host, name)
            opened = True
            self._wait_for_back_button(name)
            export = self._export_grid() or host
            self._poll_grid_data(export)
            export = self._export_grid() or export
            state = self._grid_state(export)
            if state["data"]:
                rows = self._collect_grid_rows(export)
            elif int(state["headers"]) > 0:
                rows = []
            else:
                raise AssertionError(f"{name!r} has no accessible table")
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            error = exc
            if not opened:
                try:
                    self._dismiss_menu()
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    # Cleanup: dismissing the menu must not replace the original read failure.
                    handle_cleanup_error(cleanup_error, f"PublicInquiriesPage._read_via_show_as_table: cleanup for {name!r}")
        finally:
            if opened:
                try:
                    self._back_to_report(name)
                except (PlaywrightError, AssertionError) as leave_exc:
                    # Cleanup: return to the report while preserving any original read error.
                    if error is None:
                        error = ReadError(
                            f"PublicInquiriesPage._read_via_show_as_table: cleanup failed for {name!r}: "
                            f"{type(leave_exc).__name__}: {redact_read_error(leave_exc)}"
                        )
                        error.__cause__ = leave_exc
                    else:
                        error.add_note(
                            f"PublicInquiriesPage._read_via_show_as_table: cleanup failed for {name!r}: "
                            f"{type(leave_exc).__name__}: {redact_read_error(leave_exc)}"
                        )
        if error is not None:
            if isinstance(error, AssertionError):
                raise error
            raise AssertionError(f"{name!r} has no accessible table") from error
        return rows

    def _open_show_as_table(self, visual: Locator, name: str) -> None:
        """Open Show as a table without a single center-cell right-click.

        Order: header strip, 70% height, center, Shift+F10, then the visual
        header More options button. Labels are ``הצג כטבלה``, ``הצג טבלה``,
        and ``Show as a table``.
        """
        self.retry_with_backoff(
            lambda _retry_step: (visual.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"PublicInquiriesPage._open_show_as_table: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        box = self.retry_with_backoff(
            lambda _retry_step: (visual.bounding_box()),
            description=f"PublicInquiriesPage._open_show_as_table: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        if box is None:
            raise AssertionError(f"{name!r} has no box to right-click")
        gestures = (
            (box["x"] + box["width"] / 2, box["y"] + min(28, box["height"] * 0.08)),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.7),
            (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2),
        )
        for x, y in gestures:
            self.page.mouse.click(x, y, button="right")
            if self._click_show_table():
                return
            self._dismiss_menu()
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
            if self._click_show_table():
                return
            self._dismiss_menu()
        except Error as menu_error:
            # Alternative menu gestures open the same table; the caller fails if none succeeds.
            if self.page.is_closed() is True:
                raise ReadError(f'PublicInquiriesPage._open_show_as_table: open failed for {name!r}: browser closed') from menu_error
            pass
        more = visual.get_by_role("button", name=re.compile(r"אפשרויות|More options"))
        for x in (box["x"] + 18, box["x"] + max(18, box["width"] - 18)):
            self.page.mouse.move(x, box["y"] + 14)
            try:
                if more.count() > 0:
                    more.first.click(force=True, timeout=2000)
                    if self._click_show_table():
                        return
            except Error as menu_error:
                # Alternative menu gestures open the same table; the caller fails if none succeeds.
                if self.page.is_closed() is True:
                    raise ReadError(f'PublicInquiriesPage._open_show_as_table: open failed for {name!r}: browser closed') from menu_error
                pass
        try:
            visual.hover(timeout=2000)
            button = visual.locator(
                "[class*='visualHeader'] button, [class*='vcHeader'] button, "
                "[class*='visualTitle'] button"
            ).filter(visible=True)
            if button.count() > 0:
                button.first.click(timeout=2000)
                if self._click_show_table():
                    return
                self._dismiss_menu()
        except Error as menu_error:
            # Alternative menu gestures open the same table; the caller fails if none succeeds.
            if self.page.is_closed() is True:
                raise ReadError(f'PublicInquiriesPage._open_show_as_table: open failed for {name!r}: browser closed') from menu_error
            pass
        raise AssertionError(f"{name!r} has no show-as-table menu item")

    def _click_show_table(self) -> bool:
        """Click whichever frame painted Show as a table."""
        try:
            self._report_frame().get_by_text(_SHOW_TABLE_PATTERN).filter(
                visible=True
            ).first.wait_for(state="visible", timeout=800)
        except PlaywrightTimeoutError as exc:
            # The menu item may be absent in this frame or appear in another frame.
            # The following scan checks every frame and the main page.
            if self.page.is_closed() is True:
                raise ReadError(
                    "PublicInquiriesPage._click_show_table: wait failed for Show as a table: browser closed"
                ) from exc
        except Error as exc:
            raise ReadError(
                f"PublicInquiriesPage._click_show_table: wait failed for Show as a table: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        for root in list(self.page.frames) + [self.page]:
            finders = (
                root.get_by_role("menuitem", name=_SHOW_TABLE_PATTERN),
                root.get_by_role("button", name=_SHOW_TABLE_PATTERN),
                root.get_by_text(_SHOW_TABLE_PATTERN),
            )
            for finder in finders:
                item = finder.filter(visible=True)
                try:
                    if item.count() == 0:
                        continue
                    item.first.click(timeout=2000)
                    return True
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"PublicInquiriesPage._click_show_table: read for item: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _dismiss_menu(self) -> None:
        """Close a context menu that did not offer Show as a table."""
        self.dismiss_overlay(
            options=OverlayOptions(
                escape_count=1,
                click_backdrop=False,
                cleanup_errors=True,
                diagnostic="PublicInquiriesPage._dismiss_menu: read for _dismiss_menu",
            )
        )

    def _export_grid(self) -> Locator | None:
        """Visible grid in the Show as a table view. A data grid wins."""
        best: Locator | None = None
        best_headers = 0
        best_data = False
        for root in (self._report_frame(), self.page):
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                count = self.retry_with_backoff(
                    lambda _retry_step: (nodes.count()),
                    description='PublicInquiriesPage._export_grid: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    if self.retry_with_backoff(lambda _retry_step: (not candidate.is_visible()), description='PublicInquiriesPage._export_grid: read for candidate', retry_on=(PlaywrightError,)):
                        continue
                    state = self._grid_state(candidate)
                    headers = int(state["headers"])
                    if headers <= 0:
                        continue
                    if state["data"] and not best_data:
                        best = candidate
                        best_headers = headers
                        best_data = True
                        continue
                    if best_data:
                        continue
                    if headers > best_headers:
                        best = candidate
                        best_headers = headers
        return best

    def _wait_for_back_button(self, name: str) -> None:
        """Wait until Back to report is visible. That means the data view is open."""
        deadline = time.monotonic() + (self.timeout / 1000)
        while time.monotonic() < deadline:
            if self._find_back_button() is not None:
                return
            self.retry_with_backoff(
                lambda _retry_step: (self._report_frame().locator("body").evaluate(
                    "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
                )),
                description=f"PublicInquiriesPage._wait_for_back_button: read for name={redact_read_error(name)}",
                retry_on=(PlaywrightError,),
            )
        raise AssertionError(
            f"{name}: 'חזרה לדוח' was not visible after Show as a table"
        )

    def _find_back_button(self) -> Locator | None:
        """Smallest visible Back to report control. A long paragraph is not it."""
        for root in list(self.page.frames) + [self.page]:
            for finder in (
                root.get_by_role("button", name=_BACK_TO_REPORT_PATTERN),
                root.get_by_text(_BACK_TO_REPORT_PATTERN),
            ):
                nodes = finder.filter(visible=True)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(nodes.count(), 6)),
                    description='PublicInquiriesPage._find_back_button: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    node = nodes.nth(index)
                    box = self.retry_with_backoff(
                        lambda _retry_step: (node.bounding_box()),
                        description='PublicInquiriesPage._find_back_button: read for node',
                        retry_on=(PlaywrightError,),
                    )
                    if box is None or box["width"] < 8 or box["height"] < 8:
                        continue
                    if box["width"] > 360 or box["height"] > 48:
                        continue
                    return node
        return None

    def _back_to_report(self, name: str) -> None:
        """Click Back to report and wait until that control is gone."""
        button = self._find_back_button()
        if button is None:
            return
        box = self.retry_with_backoff(
            lambda _retry_step: (button.bounding_box()),
            description=f"PublicInquiriesPage._back_to_report: read for name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        if box is not None:
            self.page.mouse.click(
                box["x"] + box["width"] / 2,
                box["y"] + box["height"] / 2,
            )
        else:
            button.click(timeout=2000)
        deadline = time.monotonic() + min(self.timeout, 8000) / 1000
        while time.monotonic() < deadline:
            if self._find_back_button() is None:
                return
            self.retry_with_backoff(
                lambda _retry_step: (self._report_frame().locator("body").evaluate(
                    "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
                )),
                description=f"PublicInquiriesPage._back_to_report: read for name={redact_read_error(name)}",
                retry_on=(PlaywrightError,),
            )
        if self._find_back_button() is not None:
            raise AssertionError(
                f"{name}: 'חזרה לדוח' stayed visible after Show as a table"
            )

    def _grid_visual_host(self, grid: Locator) -> Locator:
        """Smallest visual container around this grid, so the right-click hits it."""
        return find_visual_container(
            None,
            anchor=grid,
            options=VisualContainerOptions(
                selection="smallest",
                ancestor_paths=VISUAL_HOST_ANCESTORS,
                min_width=40,
                min_height=40,
                box_timeout_ms=500,
                accept=self._node_is_paintable,
                retry=True,
                context=lambda: f"PublicInquiriesPage._grid_visual_host: read for grid={redact_read_error(grid)}",
                missing="anchor",
            ),
            retry_page=self,
        )

    def _map_table_rows(
        self,
        rows: list[dict[str, str]],
        header_map: dict[str, tuple[str, ...]],
    ) -> list[dict]:
        """Map headers onto header_map. Identical scroll copies collapse. Distinct rows stay."""
        return map_bound_rows(rows, header_map)

    def _feedback_comments_header(self) -> Locator:
        """Visible survey-sent header. The live grid shows this column, not הערות."""
        frame = self._report_frame()
        by_name = frame.get_by_role("columnheader", name=_FEEDBACK_HEADER)
        by_text = frame.get_by_text("שליחת הסקר", exact=False)
        return by_name.or_(by_text).filter(visible=True).first

    def _comments_header_visible(self) -> bool:
        """True when the screen 4 comments header is on screen."""
        return self.retry_with_backoff(
            lambda _retry_step: (self._feedback_comments_header().is_visible(timeout=2_000)),
            description='PublicInquiriesPage._comments_header_visible: read for self._feedback_comments_header()',
            retry_on=(PlaywrightError,),
        )

    def _feedback_table_host(self) -> Locator:
        """visual-tableEx that contains the survey-sent header."""
        frame = self._report_frame()
        hosts = (
            frame.locator("[class*='visual-tableEx']")
            .filter(has_text="שליחת הסקר")
            .filter(visible=True)
        )
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description='PublicInquiriesPage._feedback_table_host: read for hosts',
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 6)):
            host = hosts.nth(index)
            box = self._paintable_box(host)
            if box is None or box["width"] < 160 or box["height"] < 80:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        if best is not None:
            return best
        return self._grid_visual_host(self._feedback_comments_header())

    def _read_pivot_body(self, host: Locator) -> list[dict[str, str]]:
        """Same row and column binding when the body has no role rows for the collector."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(_GRID_CELLS_JS)),
            description=f"PublicInquiriesPage._read_pivot_body: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(raw, dict):
            return []
        return [
            project_bound_row(row)
            for row in bind_viewport(raw, RowKeyState())
        ]

    def _field_for_header(
        self, header: str, header_map: dict[str, tuple[str, ...]]
    ) -> str | None:
        return match_header_field(header, header_map)

    def _visible_grid(self) -> Locator | None:
        frame = self._report_frame()
        for role in ("grid", "table"):
            tables = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (tables.count()),
                description='PublicInquiriesPage._visible_grid: read for tables',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                candidate = tables.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (candidate.is_visible()), description='PublicInquiriesPage._visible_grid: read for candidate', retry_on=(PlaywrightError,)):
                    return candidate
        return None
