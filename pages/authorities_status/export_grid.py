"""Reading grids opened in the export view."""

from __future__ import annotations

import time
from playwright.sync_api import Locator
from playwright.sync_api import Error as PlaywrightError
from core.errors import (
    LoadTimeoutError,
    ReadError,
    redact_read_error,
    restore_read_state,
    save_read_state,
)
from pages.authorities_status.helpers import fold_header, join_cell


class AuthoritiesExportGrid:
    """Reading grids opened in the export view."""

    def _report_content_frame(self):
        """The Power BI document, so script waits can run inside the iframe."""
        iframe = self.page.locator("main iframe").or_(self.page.locator("iframe")).first
        try:
            handle = iframe.element_handle(timeout=self.timeout)
            frame = handle.content_frame() if handle is not None else None
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError("Screen 2 report frame is not available") from exc
        if frame is None:
            raise AssertionError("Screen 2 report frame is not available")
        return frame

    def _screen3_authority_grid(self) -> Locator | None:
        """Visible grid whose header identifies an authority row."""
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description='AuthoritiesStatusPage._screen3_authority_grid: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description='AuthoritiesStatusPage._screen3_authority_grid: read for grid', retry_on=(PlaywrightError,)):
                    continue
                if self._header_index(grid, "רשות") >= 0:
                    return grid
        return None

    def _cell_text(self, cell: Locator) -> str:
        """Cell value without the conditional-format control's accessible name."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (cell.inner_text(timeout=500) or ""),
            description=f"AuthoritiesStatusPage._cell_text: read for cell={redact_read_error(cell)}",
            retry_on=(PlaywrightError,),
        )
        return join_cell(raw)

    def _read_screen3_visible(self, current: Locator, *, matrix: bool = False) -> list[dict]:
        """Header-keyed rows. Cell text keeps every visible line.

        ``matrix`` keeps a single row header beside the measure cells. The
        authority grid keeps the default zip, so Screen 3 ``table_data`` and
        Screen 2's first-line reader stay unchanged.
        """
        header_nodes = current.get_by_role("columnheader")
        headers: list[str] = []
        header_count = self.retry_with_backoff(
            lambda _retry_step: (header_nodes.count()),
            description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(header_count):
            raw = self.retry_with_backoff(
                lambda _retry_step: (header_nodes.nth(index).inner_text(timeout=500) or ""),
                description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
                retry_on=(PlaywrightError,),
            )
            first = raw.splitlines()[0] if raw.splitlines() else raw
            label = fold_header(first)
            if label:
                headers.append(label)
        rows = current.get_by_role("row")
        found: list[dict] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (rows.count()),
            description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            row = rows.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                bucket = None
                item = None
            _read_state_E245 = {}
            def _read_attempt_E245(_retry_step):
                nonlocal bucket, found, item
                if _read_state_E245:
                    if 'bucket' in _read_state_E245:
                        bucket = restore_read_state(_read_state_E245['bucket'])
                    if 'found' in _read_state_E245:
                        found = restore_read_state(_read_state_E245['found'])
                    if 'item' in _read_state_E245:
                        item = restore_read_state(_read_state_E245['item'])
                else:
                    _read_state_E245['__saved__'] = True
                    try:
                        _read_state_E245['bucket'] = save_read_state(bucket)
                    except NameError:
                        pass  # The variable is initialized by this read.
                    try:
                        _read_state_E245['found'] = save_read_state(found)
                    except NameError:
                        pass  # The variable is initialized by this read.
                    try:
                        _read_state_E245['item'] = save_read_state(item)
                    except NameError:
                        pass  # The variable is initialized by this read.
                if not row.is_visible():
                    return ("continue", None)
                labels: list[str] = []
                cells: list[str] = []
                for role in ("rowheader", "gridcell", "cell"):
                    nodes = row.get_by_role(role)
                    cell_count = self.retry_with_backoff(
                        lambda _retry_step: (nodes.count()),
                        description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}",
                        retry_on=(PlaywrightError,),
                    )
                    bucket = labels if role == "rowheader" else cells
                    for cell_index in range(cell_count):
                        bucket.append(self._cell_text(nodes.nth(cell_index)))
                if (
                    matrix
                    and headers
                    and cells
                    and len(cells) == len(headers)
                ):
                    item = {}
                    for cell_index, text in enumerate(cells):
                        key = headers[cell_index] or str(cell_index)
                        if key in item:
                            key = f"{key}\x00{cell_index}"
                        item[key] = text
                    if len(labels) == 1 and labels[0]:
                        item["_label"] = labels[0]
                    if any(item.values()):
                        found.append(item)
                    return ("continue", None)
                texts = labels + cells
                if not texts or (headers and texts == headers):
                    return ("continue", None)
                item = {}
                for cell_index, text in enumerate(texts):
                    if headers and cell_index < len(headers) and headers[cell_index]:
                        key = headers[cell_index]
                    else:
                        key = str(cell_index)
                    if key in item:
                        key = f"{key}\x00{cell_index}"
                    item[key] = text
                if any(item.values()):
                    found.append(item)
            _read_signal_E245 = self.retry_with_backoff(_read_attempt_E245, description=f"AuthoritiesStatusPage._read_screen3_visible: read for current={redact_read_error(current)}, matrix={redact_read_error(matrix)}", retry_on=(PlaywrightError,))
            if _read_signal_E245 is not None:
                if _read_signal_E245[0] == 'continue':
                    continue
        return found

    def _screen3_map_plot(self) -> Locator | None:
        """Largest visible plot that is not the authority table."""
        frame = self._report_frame()
        best: Locator | None = None
        best_area = 0.0
        nodes = frame.locator("svg, canvas")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 12)),
            description='AuthoritiesStatusPage._screen3_map_plot: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E248(_retry_step):
                nonlocal box
                if not node.is_visible():
                    return ("continue", None)
                box = node.bounding_box()
            _read_signal_E248 = self.retry_with_backoff(_read_attempt_E248, description='AuthoritiesStatusPage._screen3_map_plot: read for node', retry_on=(PlaywrightError,))
            if _read_signal_E248 is not None:
                if _read_signal_E248[0] == 'continue':
                    continue
            if box is None or box["width"] < 140 or box["height"] < 140:
                continue
            area = box["width"] * box["height"]
            if area <= best_area:
                continue
            best_area = area
            best = node
        return best

    def _boxes_match(self, left: dict | None, right: dict | None) -> bool:
        """True when two boxes are the same painted rectangle."""
        if left is None or right is None:
            return False
        return (
            abs(left["x"] - right["x"]) < 2
            and abs(left["y"] - right["y"]) < 2
            and abs(left["width"] - right["width"]) < 2
            and abs(left["height"] - right["height"]) < 2
        )

    def _shares_authority_table(self, box: dict | None, authority_box: dict | None) -> bool:
        """True when ``box`` is the authority table or stacked on that table."""
        if box is None or authority_box is None:
            return False
        if self._boxes_match(box, authority_box):
            return True
        overlap_x = min(
            box["x"] + box["width"], authority_box["x"] + authority_box["width"]
        ) - max(box["x"], authority_box["x"])
        overlap_y = min(
            box["y"] + box["height"], authority_box["y"] + authority_box["height"]
        ) - max(box["y"], authority_box["y"])
        if overlap_x > 8 and overlap_y > 8:
            return True
        if overlap_x > 8:
            gap = max(box["y"], authority_box["y"]) - min(
                box["y"] + box["height"], authority_box["y"] + authority_box["height"]
            )
            if gap < 12:
                return True
        return False

    def _report_export_roots(self) -> list:
        """Report content frame and the frames nested inside it."""
        content = None
        content = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame()),
            description='AuthoritiesStatusPage._report_export_roots: read for _report_export_roots',
            retry_on=(PlaywrightError,),
        )
        roots: list = []
        for frame in self.page.frames:
            current = frame
            while current is not None:
                if content is not None and current == content:
                    roots.append(frame)
                    break
                current = current.parent_frame
        if not roots and content is not None:
            roots.append(content)
        return roots

    def _non_authority_export_grid(self) -> Locator | None:
        """Visible data grid from Show as a table, not the authority table.

        A nested header grid, a one-cell card, and a grid in the portal shell
        are part of the normal report. They are not the export.
        """
        authority = self._screen3_authority_grid()
        authority_box = None
        if authority is not None:
            authority_box = self.retry_with_backoff(
                lambda _retry_step: (authority.bounding_box()),
                description='AuthoritiesStatusPage._non_authority_export_grid: read for authority',
                retry_on=(PlaywrightError,),
            )
        for root in self._report_export_roots():
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(nodes.count(), 8)),
                    description='AuthoritiesStatusPage._non_authority_export_grid: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    if False:  # Keep callback assignments local to the enclosing function.
                        box = None
                    def _read_attempt_E256(_retry_step):
                        nonlocal box
                        if not candidate.is_visible():
                            return ("continue", None)
                        if self._header_index(candidate, "רשות") >= 0:
                            return ("continue", None)
                        cells = candidate.locator(
                            "[role='gridcell'], [role='cell'], td"
                        ).filter(visible=True)
                        if cells.count() < 2:
                            return ("continue", None)
                        box = candidate.bounding_box()
                    _read_signal_E256 = self.retry_with_backoff(_read_attempt_E256, description='AuthoritiesStatusPage._non_authority_export_grid: read for candidate', retry_on=(PlaywrightError,))
                    if _read_signal_E256 is not None:
                        if _read_signal_E256[0] == 'continue':
                            continue
                    if self._shares_authority_table(box, authority_box):
                        continue
                    return candidate
        return None

    def _export_grid_open(self) -> bool:
        """True when Show as a table has a data grid besides the authority table."""
        return self._non_authority_export_grid() is not None

    def _export_view_open(self) -> bool:
        """True when Show as a table is open.

        Compact Back to report is enough, including a grid that has a רשות
        column. A normal authority grid without that control stays closed.
        """
        if self._compact_back_box() is not None:
            return True
        return self._export_grid_open()

    def _compact_back_visible(self, timeout_ms: int) -> bool:
        """True once a compact Back to report control is visible in any frame."""
        if self._compact_back_box() is not None:
            return True
        if timeout_ms <= 0:
            return False
        deadline = time.monotonic() + (timeout_ms / 1000)
        script = self._back_control_script(present=True)
        roots = self._export_search_roots()
        index = 0
        while time.monotonic() < deadline:
            if self._compact_back_box() is not None:
                return True
            if not roots:
                break
            root = roots[index % len(roots)]
            index += 1
            remaining = int((deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                break
            self.retry_with_backoff(
                lambda _retry_step: (root.wait_for_function(script, timeout=min(200, remaining))),
                description=f"AuthoritiesStatusPage._compact_back_visible: read for timeout_ms={redact_read_error(timeout_ms)}",
                retry_on=(PlaywrightError,),
            )
        return self._compact_back_box() is not None

    def _export_back_visible(self, timeout_ms: int) -> bool:
        """True once a compact Back to report control is visible in any frame."""
        return self._compact_back_visible(timeout_ms)

    def _show_table_confirmed(self, timeout_ms: int) -> bool:
        """True when Back to report or a non-authority export grid is visible."""
        if self._export_grid_open():
            return True
        if self._export_back_visible(timeout_ms):
            return True
        return self._export_grid_open()

    def _read_open_export_rows(self) -> list[dict]:
        """Every visible export grid, including a totals matrix under the detail table."""
        found: list[dict] = []
        roots = (self._report_frame(), self.page)
        for root in roots:
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                count = self.retry_with_backoff(
                    lambda _retry_step: (nodes.count()),
                    description='AuthoritiesStatusPage._read_open_export_rows: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    if self.retry_with_backoff(lambda _retry_step: (not candidate.is_visible()), description='AuthoritiesStatusPage._read_open_export_rows: read for candidate', retry_on=(PlaywrightError,)):
                        continue
                    found.extend(self._read_screen3_visible(candidate, matrix=True))
        return found
