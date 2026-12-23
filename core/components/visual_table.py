"""Generic Power BI Show-as-a-table reader (Layer 2).

Right-clicks a caller-supplied visual, reads the grid as header-to-cell text,
and returns to the canvas. Titles, measure names, and total-row tokens are
opaque caller data. Hover and drill-down stay on the domain page.
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Mapping, Sequence
from typing import NoReturn

from playwright.sync_api import Error, FrameLocator, Locator, Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config.settings import settings
from core.components.virtual_grid import collect_virtualized_rows

logger = logging.getLogger(__name__)

_SHOW_TABLE = ("הצג כטבלה", "Show as a table")
_BACK_TO_REPORT = ("חזרה לדוח", "Back to report")
_SCROLL_DOWN = ("גלול למטה", "Scroll down")
_BIDI_MARKS = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
_PURE_NUMBER = re.compile(r"-?\d[\d.,\u00a0\u202f ]*%?")
_PERCENT_ONLY = re.compile(r"-?\d[\d.,\s]*%")
_TRAILING_COUNT = re.compile(
    r"\s+-?\d[\d,.]*\s*(?:\(\s*\d+(?:[.,]\d+)?\s*%\s*\))?$"
)
_PAREN_PERCENT = re.compile(
    r"(-?\d[\d,.]*)\s*\(\s*\d+(?:[.,]\d+)?\s*%\s*\)\s*$"
)
_ROW_CELLS_JS = """el => {
    const nodes = el.querySelectorAll(
        '[role="rowheader"], [role="gridcell"], [role="cell"]'
    );
    return Array.from(nodes).map(node => (node.textContent || '').trim());
}"""
_HIT_PROBE_JS = """el => {
    const box = el.getBoundingClientRect();
    if (box.width < 1 || box.height < 1) return {kind: "none", hit: ""};
    const label = (hit) => {
        if (!hit) return "";
        const raw = hit.className && hit.className.baseVal ? hit.className.baseVal : hit.className;
        const cls = String(raw || "").trim().split(/\\s+/).filter(Boolean).slice(0, 3).join(".");
        return (hit.tagName || "node") + (cls ? "." + cls : "");
    };
    const cover = (tagged) => tagged.indexOf("tooltip-overlay") >= 0
        || tagged.indexOf("clearCatcher") >= 0;
    const samples = [[0.5, 0.5], [0.5, 0.82], [0.5, 0.18], [0.28, 0.62], [0.72, 0.62]];
    let blocked = null;
    for (const pair of samples) {
        const x = box.left + box.width * pair[0];
        const y = box.top + box.height * pair[1];
        const hit = el.ownerDocument.elementFromPoint(x, y);
        if (hit === el) {
            return {kind: "clear", x: box.width * pair[0], y: box.height * pair[1], hit: label(hit)};
        }
        if (hit && el.contains(hit)) {
            const tagged = label(hit);
            const point = {
                hit: tagged,
                x: box.width * pair[0],
                y: box.height * pair[1]
            };
            if (cover(tagged)) {
                blocked = {kind: "covered", ...point};
            } else if (!blocked || blocked.kind !== "covered") {
                blocked = {kind: "child", ...point};
            }
            continue;
        }
        if (!hit) {
            blocked = blocked || {kind: "none", hit: ""};
            continue;
        }
        const hitBox = hit.getBoundingClientRect();
        const inside = hitBox.width > 0 && hitBox.height > 0
            && hitBox.left >= box.left - 8 && hitBox.top >= box.top - 8
            && hitBox.right <= box.right + 8 && hitBox.bottom <= box.bottom + 8;
        if (inside) {
            const tagged = label(hit);
            if (cover(tagged) || !blocked || blocked.kind !== "covered") {
                blocked = {
                    kind: "covered",
                    hit: tagged,
                    x: box.width * pair[0],
                    y: box.height * pair[1]
                };
            }
        }
        else if (!blocked) blocked = {kind: "outside", hit: label(hit)};
    }
    return blocked || {kind: "none", hit: ""};
}"""
_SHARES_HOST_JS = """(button, grid) => {
    if (!button || !grid) return false;
    const rootish = (node) => !node
        || node === node.ownerDocument.body
        || node === node.ownerDocument.documentElement;
    const chain = (node) => {
        const nodes = [];
        let current = node;
        while (current && !rootish(current)) {
            nodes.push(current);
            current = current.parentElement;
        }
        return nodes;
    };
    const hosts = new Set(chain(button));
    for (const node of chain(grid)) {
        if (hosts.has(node)) return true;
    }
    return button.contains(grid) || grid.contains(button);
}"""


def _cell_tuple_key(row: Mapping[str, str]) -> str:
    """Identity for one Show-as-a-table row: the full cell tuple, in dict order."""
    return "\x1f".join(str(value) for value in row.values())


def _clean(raw: str) -> str:
    """Trim one cell and drop the bidi marks Power BI inserts."""
    text = raw or ""
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text.strip()


def _dedupe_doubled(text: str) -> str:
    """Collapse a label Power BI painted twice in one text node."""
    if len(text) >= 4 and len(text) % 2 == 0:
        half = len(text) // 2
        if text[:half] == text[half:]:
            return text[:half]
    return text


def _is_pure_number(text: str) -> bool:
    """True when the whole string is one numeric token, optionally with %."""
    return _PURE_NUMBER.fullmatch(text) is not None


def _is_percent_only(text: str) -> bool:
    """True when the cell is only a percent, such as ``50%``."""
    return _PERCENT_ONLY.fullmatch(text) is not None


def _pure_int(text: str) -> int | None:
    """Parse a cell that is only an integer. ``0`` is a value. Percents are not."""
    cleaned = (
        _clean(text)
        .replace(",", "")
        .replace("\u00a0", "")
        .replace("\u202f", "")
        .replace(" ", "")
    )
    if re.fullmatch(r"-?\d+", cleaned):
        return int(cleaned)
    return None


def _paren_percent_int(text: str) -> int | None:
    """Leading integer of a trailing ``N (P%)`` suffix, when the cell has one."""
    match = _PAREN_PERCENT.search(text)
    if match is None:
        return None
    return _pure_int(match.group(1))


def _category_label(cells: Sequence[str]) -> str:
    """First non-numeric cell, with a trailing count or percent stripped."""
    for cell in cells:
        if not cell or _is_pure_number(cell) or _is_percent_only(cell):
            continue
        name = _dedupe_doubled(_TRAILING_COUNT.sub("", cell).strip())
        if name and not _is_pure_number(name) and not _is_percent_only(name):
            return name
    return ""


def _measure(cells: Sequence[str]) -> int | None:
    """First integer cell, else the count inside a trailing ``N (P%)`` cell."""
    for cell in cells:
        number = _pure_int(cell)
        if number is not None:
            return number
    for cell in cells:
        number = _paren_percent_int(cell)
        if number is not None:
            return number
    return None


def _skipped(cells: Sequence[str], skip_labels: Sequence[str]) -> bool:
    """True when any cell equals or starts with a caller-supplied token."""
    for cell in cells:
        for token in skip_labels:
            if token and (cell == token or cell.startswith(token)):
                return True
    return False


def target_within_bounds(
    target_box: Mapping[str, float] | None,
    bounds_box: Mapping[str, float] | None,
    slack_px: float = 8,
) -> bool:
    """True when the target box sits inside the bounds, with a small edge slack.

    A missing box or a non-positive width or height is outside. Slack expands
    the bounds so a plot flush with the visual border still counts.
    """
    if not target_box or not bounds_box:
        return False
    try:
        width = float(target_box["width"])
        height = float(target_box["height"])
        if width <= 0 or height <= 0:
            return False
        left = float(target_box["x"])
        top = float(target_box["y"])
        bounds_left = float(bounds_box["x"]) - slack_px
        bounds_top = float(bounds_box["y"]) - slack_px
        bounds_right = float(bounds_box["x"]) + float(bounds_box["width"]) + slack_px
        bounds_bottom = float(bounds_box["y"]) + float(bounds_box["height"]) + slack_px
    except (KeyError, TypeError, ValueError):
        return False
    return (
        left >= bounds_left
        and top >= bounds_top
        and left + width <= bounds_right
        and top + height <= bounds_bottom
    )


def format_read_failure(name: str, step: str, target: str, cause: object) -> str:
    """One failure line: caller name, step, target or selector, and the cause."""
    return f"{name}: {step} failed; target={target}; cause={cause}"


def click_point_action(kind: str, hit: str) -> str:
    """Decide whether one probed point may be right-clicked.

    ``click`` is a clear point on the target. ``overlay`` is an in-bounds
    tooltip cover such as ``rect.tooltip-overlay``. A chart mark, an outside
    hit, and any other cover are ``reject`` and must not be clicked.
    """
    label = hit or ""
    if kind in ("covered", "child") and (
        "tooltip-overlay" in label or "clearCatcher" in label
    ):
        return "overlay"
    if kind == "clear":
        return "click"
    return "reject"


def _node_detached(cause: BaseException) -> bool:
    """True when Playwright says the node was replaced or is no longer attached."""
    text = str(cause).lower()
    return "detach" in text or "not attached" in text


def rows_to_label_values(
    rows: Sequence[Mapping[str, str]],
    *,
    skip_labels: Sequence[str] = (),
) -> dict[str, int]:
    """Map Show-as-a-table rows to label → integer. The first label wins.

    ``skip_labels`` is caller data. This function does not choose a measure
    column and does not know which report it is reading.
    """
    found: dict[str, int] = {}
    for row in rows:
        cells = [_clean(str(value)) for value in row.values()]
        if _skipped(cells, skip_labels):
            continue
        label = _category_label(cells)
        value = _measure(cells)
        if not label or value is None or label in found:
            continue
        found[label] = value
    return found


class VisualTable:
    """Composed by a caller with the report iframe. The visual locator is opaque."""

    def __init__(
        self,
        page: Page,
        frame: FrameLocator,
        timeout_ms: int | None = None,
    ) -> None:
        self._page = page
        self._frame = frame
        self._timeout = (
            timeout_ms if timeout_ms is not None else settings.DEFAULT_TIMEOUT
        )
        self._last_hit = ""

    def read_rows(
        self,
        container: Locator,
        *,
        name: str = "visual",
        bounds: Locator | None = None,
    ) -> list[dict[str, str]]:
        """Right-click ``container``, read the grid, and return to the canvas.

        ``name`` is opaque text for error messages. ``bounds`` is the intended
        visual. When it is omitted, ``container`` is its own bounds. Rows are
        header → cell strings. Integers are not parsed here. A failed target
        check, menu click, or grid read is logged and raised. An empty list is
        returned only after the grid was present and had no data rows.
        """
        opened = False
        rows: list[dict[str, str]] | None = None
        error: Exception | None = None
        try:
            self._require_click_target(container, bounds, name)
            self._right_click(container, bounds, name)
            item = self._click_show_as_table(name)
            self._confirm_menu_click(item, name)
            opened = True
            try:
                self._wait_for_back_button(name)
                rows = self._collect_live_grid(name)
            except Exception as exc:
                self._raise_read_failure(
                    name, "read_grid", "role=grid|table|treegrid", exc
                )
        except Exception as exc:
            error = exc
            if not opened:
                self._dismiss_menu()
        finally:
            if opened:
                try:
                    self._leave_table(name)
                except Exception as leave_exc:
                    if error is None:
                        error = leave_exc
        if error is not None:
            raise error
        return rows or []

    def _raise_read_failure(
        self, name: str, step: str, target: str, cause: BaseException | str
    ) -> NoReturn:
        """Log the failed step and raise. Cleanup must not replace this error."""
        logger.error(
            "step=%s name=%s target=%s cause=%s",
            step,
            name,
            target,
            cause,
        )
        message = format_read_failure(name, step, target, cause)
        if isinstance(cause, BaseException):
            raise AssertionError(message) from cause
        raise AssertionError(message)

    def _require_click_target(
        self, container: Locator, bounds: Locator | None, name: str
    ) -> None:
        """Visible target whose box lies inside the intended visual. No click."""
        limit = container if bounds is None else bounds
        box = None
        try:
            container.scroll_into_view_if_needed(timeout=self._timeout)
            if not container.is_visible():
                raise AssertionError("target is not visible")
            box = container.bounding_box()
            bounds_box = limit.bounding_box()
            if not target_within_bounds(box, bounds_box):
                raise AssertionError(f"box={box} bounds={bounds_box}")
        except Exception as exc:
            self._raise_read_failure(
                name, "right_click_target", f"{container} box={box}", exc
            )

    def _right_click(
        self, container: Locator, bounds: Locator | None, name: str
    ) -> None:
        """Right-click a clear point, or an in-bounds tooltip overlay.

        A chart mark and a node outside the target are not clicked. An overlay
        is dismissed once and probed again. ``force`` is used only when that
        cover is still the hit, at the probed point inside the target.
        """
        last_hit = ""
        for target in self._click_candidates(container, bounds):
            try:
                probe = target.evaluate(_HIT_PROBE_JS)
            except Error as exc:
                self._raise_read_failure(name, "right_click_target", str(target), exc)
            if self._click_probed_point(target, probe, name):
                return
            last_hit = self._last_hit
        self._raise_read_failure(
            name,
            "right_click_target",
            str(container),
            f"no point on the target receives the click; hit={last_hit}",
        )

    def _click_probed_point(self, target: Locator, probe: object, name: str) -> bool:
        """Click one probe result. False means this candidate is rejected."""
        if not isinstance(probe, dict):
            self._last_hit = "probe returned nothing"
            return False
        kind = str(probe.get("kind") or "none")
        hit = str(probe.get("hit") or kind)
        self._last_hit = hit
        action = click_point_action(kind, hit)
        if action == "reject":
            return False
        if action == "overlay":
            logger.warning(
                "step=right_click_target name=%s target=%s covered_by=%s",
                name,
                target,
                hit,
            )
            try:
                self._page.keyboard.press("Escape")
            except Error:
                pass
            try:
                probe = target.evaluate(_HIT_PROBE_JS)
            except Error as exc:
                self._raise_read_failure(name, "right_click_target", str(target), exc)
            if not isinstance(probe, dict):
                self._last_hit = hit
                return False
            kind = str(probe.get("kind") or "none")
            hit = str(probe.get("hit") or kind)
            self._last_hit = hit
            action = click_point_action(kind, hit)
            if action == "reject":
                return False
            if action == "overlay":
                self._click_overlay(target, probe, name, hit)
                return True
        self._click_at(target, probe, name, hit)
        return True

    def _position(self, target: Locator, probe: dict, name: str, hit: str) -> dict[str, float]:
        """Probed point inside the target. A missing point is not clicked."""
        if "x" not in probe or "y" not in probe:
            self._raise_read_failure(
                name,
                "right_click_target",
                f"{target} hit={hit}",
                "probe has no point",
            )
        return {"x": float(probe["x"]), "y": float(probe["y"])}

    def _click_at(self, target: Locator, probe: dict, name: str, hit: str) -> None:
        """Unforced right-click at a clear probed point."""
        try:
            target.click(
                button="right",
                position=self._position(target, probe, name, hit),
                timeout=self._timeout,
            )
        except Exception as exc:
            self._raise_read_failure(
                name,
                "right_click_target",
                f"{target} hit={hit}",
                exc,
            )

    def _click_overlay(self, target: Locator, probe: dict, name: str, hit: str) -> None:
        """Right-click an in-bounds tooltip overlay or clear-catcher cover."""
        try:
            target.click(
                button="right",
                force=True,
                position=self._position(target, probe, name, hit),
                timeout=self._timeout,
            )
        except Exception as exc:
            self._raise_read_failure(
                name,
                "right_click_target",
                f"{target} hit={hit}",
                exc,
            )

    def _click_candidates(
        self, container: Locator, bounds: Locator | None
    ) -> tuple[Locator, ...]:
        """Plot first, then the visual body when it is a different node."""
        if bounds is None:
            return (container,)
        try:
            same = container.evaluate(
                "(el, other) => el === other",
                bounds.element_handle(timeout=1_000),
            )
        except Error:
            same = False
        if same:
            return (container,)
        return (container, bounds)

    def _confirm_menu_click(self, item: Locator, name: str) -> None:
        """The show-as-table click counts only after the table starts to open."""
        deadline = time.monotonic() + self._timeout / 1000
        while time.monotonic() < deadline:
            try:
                if not item.is_visible():
                    return
            except Error:
                return
            if self._back_button_ready() or self._data_grids():
                return
            remaining_ms = int((deadline - time.monotonic()) * 1000)
            if remaining_ms <= 0:
                break
            try:
                item.wait_for(state="hidden", timeout=min(300, remaining_ms))
                return
            except PlaywrightTimeoutError:
                continue
        self._raise_read_failure(
            name,
            "show_as_table_click",
            "הצג כטבלה | Show as a table",
            "menu click did not open a grid",
        )

    def _back_button_ready(self) -> bool:
        """True when Back to report is already painted. Does not spend the full timeout."""
        for root in self._roots():
            for label in _BACK_TO_REPORT:
                candidate = root.get_by_role("button", name=label, exact=True).filter(
                    visible=True
                )
                try:
                    if candidate.count() > 0:
                        return True
                except Error:
                    continue
        return False

    def _roots(self) -> tuple[FrameLocator | Page, Page]:
        """Report iframe first, then the outer page. Menus mount in either."""
        return (self._frame, self._page)

    def _click_show_as_table(self, name: str) -> Locator:
        """Click the bilingual menu item once it is visible and enabled.

        A visible context menu without that item is not a click. The item is
        not clicked until it is visible and enabled.
        """
        deadline = time.monotonic() + self._timeout / 1000
        while time.monotonic() < deadline:
            for root in self._roots():
                menu = root.get_by_role("menu").filter(visible=True)
                try:
                    # A visible menu without the show-as-table item keeps the loop going.
                    menu.count()
                except Error:
                    pass
                for label in _SHOW_TABLE:
                    remaining_ms = int((deadline - time.monotonic()) * 1000)
                    if remaining_ms <= 0:
                        break
                    for item in (
                        root.get_by_role("menuitem", name=label, exact=True),
                        root.get_by_text(label, exact=True),
                    ):
                        visible = item.filter(visible=True)
                        try:
                            visible.first.wait_for(
                                state="visible", timeout=min(400, remaining_ms)
                            )
                        except PlaywrightTimeoutError:
                            continue
                        candidate = visible.first
                        try:
                            expect(candidate).to_be_visible(
                                timeout=min(400, remaining_ms)
                            )
                            expect(candidate).to_be_enabled(
                                timeout=min(400, remaining_ms)
                            )
                        except (AssertionError, PlaywrightTimeoutError):
                            continue
                        try:
                            candidate.click()
                        except Exception as exc:
                            self._raise_read_failure(
                                name,
                                "show_as_table_click",
                                "הצג כטבלה | Show as a table",
                                exc,
                            )
                        return candidate
        self._raise_read_failure(
            name,
            "context_menu",
            "menuitem הצג כטבלה | Show as a table",
            f"menu item not visible; hit={self._last_hit}",
        )

    def _collect_live_grid(self, name: str) -> list[dict[str, str]]:
        """Read rows from an attached grid. One detach is resolved again."""
        table = self._visible_table(name)
        expect(table).to_be_visible(timeout=self._timeout)
        try:
            self._expect_data_cell(table)
            return self._collect_rows(table)
        except Error as exc:
            if not _node_detached(exc):
                raise
            table = self._visible_table(name)
            expect(table).to_be_visible(timeout=self._timeout)
            self._expect_data_cell(table)
            return self._collect_rows(table)

    def _visible_table(self, name: str) -> Locator:
        """Visible grid that already has a data cell.

        One grid is returned as-is, which is the chart path. When several
        grids have a data cell, the grid that shares a host with Back to
        report wins, then the one with the most column headers. The document
        body is not that host. A header strip with no data cell is not a
        candidate. Power BI mounts those cells after Scroll down is clicked.
        """
        deadline = time.monotonic() + self._timeout / 1000
        while time.monotonic() < deadline:
            candidates = self._data_grids()
            if len(candidates) == 1:
                return candidates[0]
            if len(candidates) > 1:
                return self._expanded_grid(candidates, name)
            self._click_scroll_down()
        raise AssertionError(f"{name!r} has no accessible table")

    def _data_grids(self) -> list[Locator]:
        """Visible grids and tables that already show a data cell.

        The first DOM cell may be hidden. Any visible gridcell, cell, or td
        qualifies. A header-only grid does not.
        """
        found: list[Locator] = []
        data_cell = "[role='gridcell'], [role='cell'], td"
        for root in self._roots():
            for role in ("grid", "table", "treegrid"):
                tables = root.get_by_role(role)
                try:
                    count = tables.count()
                except Error:
                    continue
                for index in range(count):
                    candidate = tables.nth(index)
                    try:
                        if not candidate.is_visible():
                            continue
                        if candidate.locator(data_cell).filter(visible=True).count() > 0:
                            found.append(candidate)
                    except Error:
                        continue
        return found

    def _expanded_grid(self, candidates: list[Locator], name: str) -> Locator:
        """Grid tied to Back to report, or the one with the most headers."""
        button = self._wait_for_back_button(name)
        sharing = [
            candidate
            for candidate in candidates
            if self._shares_host(button, candidate)
        ]
        pool = sharing or candidates
        best = pool[0]
        best_count = -1
        for candidate in pool:
            count = self._header_count(candidate)
            if count > best_count:
                best = candidate
                best_count = count
        return best

    def _shares_host(self, button: Locator, grid: Locator) -> bool:
        """True when the button and the grid sit in the same host, not the body."""
        try:
            handle = grid.element_handle(timeout=500)
        except Error:
            return False
        if handle is None:
            return False
        try:
            return bool(button.evaluate(_SHARES_HOST_JS, handle))
        except Error:
            return False

    def _header_count(self, table: Locator) -> int:
        """How many column headers this grid exposes."""
        try:
            return table.get_by_role("columnheader").count()
        except Error:
            return 0

    def _headers(self, table: Locator) -> list[str]:
        """Column header texts in visual order."""
        try:
            raw = table.get_by_role("columnheader").evaluate_all(
                "nodes => nodes.map(node => (node.textContent || '').trim())"
            )
        except Error:
            return []
        return [_clean(text) for text in raw]

    def _row_cells(self, row: Locator) -> list[str]:
        """Cell texts in DOM order. A row header is the category column."""
        try:
            raw = row.evaluate(_ROW_CELLS_JS)
        except Error:
            return []
        if not isinstance(raw, list):
            return []
        return [_clean(str(text)) for text in raw]

    def _visible_rows(self, table: Locator) -> list[dict[str, str]]:
        """Header-to-cell rows currently painted. Skips hidden rows and the header row."""
        headers = self._headers(table)
        rows = table.get_by_role("row")
        try:
            count = rows.count()
        except Error:
            return []
        visible: list[dict[str, str]] = []
        for index in range(count):
            row = rows.nth(index)
            try:
                if not row.is_visible():
                    continue
            except Error:
                continue
            cells = self._row_cells(row)
            if not cells or (headers and cells == headers):
                continue
            visible.append(self._row_mapping(headers, cells))
        return visible

    def _row_mapping(self, headers: list[str], cells: list[str]) -> dict[str, str]:
        """Header → cell. A repeated header keeps the later cell in the value scan."""
        item: dict[str, str] = {}
        for index, cell in enumerate(cells):
            if headers and index < len(headers) and headers[index]:
                key = headers[index]
            else:
                key = str(index)
            if key in item:
                key = f"{key}\x00{index}"
            item[key] = cell
        return item

    def _expect_data_cell(self, table: Locator) -> None:
        """Wait until the table body has a visible data cell before collecting."""
        cell = table.locator(
            "tr td, tr [role='gridcell'], tr [role='cell'], "
            "[role='row'] td, [role='row'] [role='gridcell'], [role='row'] [role='cell']"
        )
        expect(cell.first).to_be_visible(timeout=self._timeout)

    def _click_scroll_down(self) -> bool:
        """Click every visible Scroll down button so a virtualized body can paint."""
        clicked = False
        for root in self._roots():
            for label in _SCROLL_DOWN:
                buttons = root.get_by_role("button", name=label, exact=True).filter(
                    visible=True
                )
                try:
                    count = buttons.count()
                except Error:
                    continue
                for index in range(count):
                    try:
                        buttons.nth(index).click(timeout=1_000)
                        clicked = True
                    except Error:
                        continue
        if clicked:
            try:
                self._frame.locator("body").evaluate(
                    "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
                )
            except Error:
                return clicked
        return clicked

    def _collect_rows(self, table: Locator) -> list[dict[str, str]]:
        """Scroll from the top and store each visible data row once."""
        return collect_virtualized_rows(
            table,
            self._visible_rows,
            _cell_tuple_key,
            timeout_ms=self._timeout,
        )

    def _wait_for_back_button(self, name: str) -> Locator:
        """Visible Back to report button. Its presence means the data table is open."""
        deadline = time.monotonic() + self._timeout / 1000
        while time.monotonic() < deadline:
            for root in self._roots():
                for label in _BACK_TO_REPORT:
                    remaining_ms = int((deadline - time.monotonic()) * 1000)
                    if remaining_ms <= 0:
                        break
                    candidate = root.get_by_role(
                        "button", name=label, exact=True
                    ).filter(visible=True)
                    try:
                        candidate.first.wait_for(
                            state="visible", timeout=min(500, remaining_ms)
                        )
                    except PlaywrightTimeoutError:
                        continue
                    return candidate.first
        raise AssertionError(f"{name!r} data table has no back button")

    def _leave_table(self, name: str) -> None:
        """Click Back to report and wait until that button is gone."""
        button = self._wait_for_back_button(name)
        button.click()
        expect(button).to_be_hidden(timeout=self._timeout)

    def _dismiss_menu(self) -> None:
        """Close a context menu that never offered Show as a table."""
        try:
            self._page.keyboard.press("Escape")
        except Error:
            return
