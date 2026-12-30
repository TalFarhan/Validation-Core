"""Table and pivot readers for golden screen blocks."""

from __future__ import annotations

import re
from collections.abc import Sequence
from playwright.sync_api import Locator
from core.components.virtual_grid import scroll_grid, wait_for_grid_paint, collect_virtualized_rows
from playwright.sync_api import Error as PlaywrightError
from core.errors import redact_read_error
from core.components.visual import (
    EXACT_VISUAL_ANCESTOR,
    VisualContainerOptions,
    find_visual_container,
)
from core.text import BIDI_ISOLATE_MARKS, FORMAT_CHARS, strip_bidi
from pages.authorities_status.helpers import (
    ABSORB_EXPORT_BUCKET_JS,
    PIVOT_MATRIX_JS,
    READ_PIVOT_ROWS_JS,
    fold_header,
    fold_quotes,
    join_cell,
    plain,
    quote_spellings,
    summary_mapping,
)


def _header_key(label: str) -> str:
    """Fold a full header: every line, format characters removed, spaces to ``_``."""
    text = strip_bidi("" if label is None else str(label), marks=FORMAT_CHARS + BIDI_ISOLATE_MARKS)
    return fold_header(join_cell(text))


def _loose_header(label: str) -> str:
    """Header key with parentheses and repeated underscores removed."""
    text = fold_header(label)
    text = re.sub(r"[()\[\]{},،]", "", text)
    text = text.replace("-", "_").replace("/", "_")
    return re.sub(r"_+", "_", text).strip("_")


class AuthoritiesTables:
    """Table and pivot readers for golden screen blocks."""

    def _view_mode_is_table(self, block: dict) -> bool:
        """True when the block's ``view_mode`` is Show as a table."""
        mode = block.get("view_mode") if isinstance(block, dict) else None
        if not isinstance(mode, str):
            return False
        return self._show_table_pattern().search(mode) is not None

    def _header_folds(self, raw: str) -> set[str]:
        """Folded forms of one header, including a wrapped label."""
        first = raw.splitlines()[0] if raw.splitlines() else raw
        found = {fold_header(first), _loose_header(first)}
        joined = fold_header(join_cell(raw))
        if joined:
            found.add(joined)
            found.add(_loose_header(joined))
        found.discard("")
        return found

    def _grid_containing_header(
        self, header: str, root: Locator | None = None
    ) -> Locator | None:
        """Nearest visible grid whose column header is this label."""
        wanted = self._header_folds(self._filter_role_name(str(header)))
        wanted.update(self._header_folds(str(header)))
        if not wanted:
            return None
        scope = root if root is not None else self._report_frame()
        nodes = scope.get_by_role("columnheader")
        count = self.retry_with_backoff(
            lambda _retry_step: (nodes.count()),
            description=f"AuthoritiesStatusPage._grid_containing_header: read for header={redact_read_error(header)}, root={redact_read_error(root)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 80)):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                raw = None
            def _read_attempt_E350(_retry_step):
                nonlocal raw
                if not node.is_visible():
                    return ("continue", None)
                raw = node.inner_text(timeout=500) or ""
            _read_signal_E350 = self.retry_with_backoff(_read_attempt_E350, description=f"AuthoritiesStatusPage._grid_containing_header: read for header={redact_read_error(header)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,))
            if _read_signal_E350 is not None:
                if _read_signal_E350[0] == 'continue':
                    continue
            if not (wanted & self._header_folds(raw)):
                continue
            grid = node.locator(
                "xpath=ancestor::*[@role='grid' or @role='table' or @role='treegrid'][1]"
            )
            if self.retry_with_backoff(lambda _retry_step: (grid.count() > 0 and grid.first.is_visible()), description=f"AuthoritiesStatusPage._grid_containing_header: read for header={redact_read_error(header)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,)):
                return grid.first
        return None

    def _grid_for_headers(
        self, headers: Sequence[str], root: Locator | None = None
    ) -> Locator | None:
        """Visible grid that carries these folded headers.

        A label shared by several tables, such as ``רשות``, is not enough.
        A longer header picks its own grid first. ``root`` limits the
        search to one tab region. The report frame is used when it is absent.
        """
        for header in sorted(headers, key=lambda item: len(str(item)), reverse=True):
            if str(header) in {"רשות"}:
                continue
            grid = self._grid_containing_header(header, root=root)
            if grid is not None:
                return grid
        wanted = set()
        for header in headers:
            wanted.add(fold_header(str(header)))
            wanted.add(fold_header(self._filter_role_name(str(header))))
            wanted.add(_loose_header(str(header)))
        wanted.discard("")
        if not wanted:
            return None
        scope = root if root is not None else self._report_frame()
        best = None
        best_score = 0
        for role in ("grid", "table", "treegrid"):
            nodes = scope.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(min(count, 40)):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,)):
                    continue
                header_nodes = grid.get_by_role("columnheader")
                header_count = self.retry_with_backoff(
                    lambda _retry_step: (header_nodes.count()),
                    description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}",
                    retry_on=(PlaywrightError,),
                )
                found = set()
                for header_index in range(header_count):
                    raw = self.retry_with_backoff(
                        lambda _retry_step: (header_nodes.nth(header_index).inner_text(timeout=500) or ""),
                        description=f"AuthoritiesStatusPage._grid_for_headers: read for headers={redact_read_error(headers)}, root={redact_read_error(root)}",
                        retry_on=(PlaywrightError,),
                    )
                    first = raw.splitlines()[0] if raw.splitlines() else raw
                    found.add(fold_header(first))
                    found.add(_loose_header(first))
                    joined = fold_header(join_cell(raw))
                    if joined:
                        found.add(joined)
                        found.add(_loose_header(joined))
                score = len(wanted & found)
                if score > best_score:
                    best = grid
                    best_score = score
        return best

    def _menu_host(self) -> Locator:
        """A grid, else the largest plot, to open Show as a table."""
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description='AuthoritiesStatusPage._menu_host: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(min(count, 8)):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (grid.is_visible()), description='AuthoritiesStatusPage._menu_host: read for grid', retry_on=(PlaywrightError,)):
                    return grid
        plot = self._screen3_map_plot()
        if plot is not None:
            return plot
        raise AssertionError("Show as a table host was not visible")

    def _read_menu_rows(self, visual: Locator, name: str) -> list[dict]:
        """Open Show as a table, keep every cell line, then return to the report.

        ``extract_visual_as_table`` stays unchanged because its grid read keeps
        only the first line. This path uses the same ``_open_show_as_table``
        and ``_back_to_report`` helpers and does not call ``VisualTable``.
        """
        self._open_show_as_table(visual, name)
        try:
            if not self._export_back_visible(self.timeout):
                raise AssertionError(
                    f"{name}: 'חזרה לדוח' was not visible after Show as a table"
                )
            return self._read_open_export_rows()
        finally:
            self._back_to_report(name)

    def _cached_menu_rows(self, name: str) -> list[dict]:
        """One screen-level Show-as-a-table export, reused by detail and totals."""
        if self._block_export_cache is None:
            self._block_export_cache = self._read_menu_rows(self._menu_host(), name)
        return self._block_export_cache

    def _align_record(self, ui_row: dict, schema: dict) -> dict:
        """Copy UI cells onto the scalar keys of one golden row."""
        index: dict[str, object] = {}
        for key, value in ui_row.items():
            for label in (
                fold_header(str(key)),
                fold_header(self._filter_role_name(str(key))),
                _loose_header(str(key)),
            ):
                if label and label not in index:
                    index[label] = value
        found: dict = {}
        for key, expected in schema.items():
            if key in {"type", "title", "tab_name", "active_tab"}:
                continue
            if isinstance(expected, (dict, list)) or expected is None:
                continue
            folded = fold_header(self._filter_role_name(str(key)))
            loose = _loose_header(str(key))
            if folded in index:
                found[key] = index[folded]
            elif fold_header(str(key)) in index:
                found[key] = index[fold_header(str(key))]
            elif loose in index:
                found[key] = index[loose]
            else:
                found[key] = ""
        return found

    def _identity_keys(self, schema: dict) -> list[str]:
        """Identity fields present on one golden row, in compare order."""
        ordered = (
            "רשות",
            "פער",
            "אזור_הנחייה",
            "role",
            "name",
            "date",
            "English_Date",
            "מחוז",
            "סיבות_לפערי_פתיחה",
            "תפקיד_נוסף",
        )
        return [key for key in ordered if key in schema]

    def _row_is_detail(self, row: dict, schema: dict) -> bool:
        """True when the row carries a detail identity rather than a totals line."""
        aligned = self._align_record(row, {key: "" for key in self._identity_keys(schema)})
        return any(plain(aligned.get(key, "")) for key in self._identity_keys(schema))

    def _read_pivot_rows(self, schema: dict) -> list[dict]:
        """Rows of a Power BI table whose cells are not ``columnheader`` roles.

        The first painted row that shares a golden header is the header row.
        Later rows zip onto those headers. The virtual grid scroller walks the
        rest of the table.
        """
        frame = self._report_frame()
        host = None
        cell = frame.locator("[class*='pivotTableCell']")
        if self.retry_with_backoff(lambda _retry_step: (cell.count() > 0), description=f"AuthoritiesStatusPage._read_pivot_rows: read for schema={redact_read_error(schema)}", retry_on=(PlaywrightError,)):
            climbed = find_visual_container(None, anchor=cell.first, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none'))
            if climbed is not None:
                host = climbed
        if host is None:
            return []

        def read_visible(grid: Locator) -> list[dict]:
            matrix = self.retry_with_backoff(
                lambda _retry_step: (grid.evaluate(
                    READ_PIVOT_ROWS_JS
                )),
                description=f"AuthoritiesStatusPage.read_visible: read for grid={redact_read_error(grid)}",
                retry_on=(PlaywrightError,),
            )
            if not isinstance(matrix, list) or not matrix:
                return []
            header_index = None
            wanted = {_loose_header(str(key)) for key in schema}
            wanted.discard("")
            for index, line in enumerate(matrix):
                folded = {_loose_header(cell) for cell in line if plain(cell)}
                if wanted & folded:
                    header_index = index
                    break
            if header_index is None:
                return []
            headers = [_loose_header(cell) for cell in matrix[header_index]]
            found: list[dict] = []
            for line in matrix[header_index + 1 :]:
                item: dict[str, str] = {}
                for cell_index, text in enumerate(line):
                    if cell_index >= len(headers) or not headers[cell_index]:
                        continue
                    key = headers[cell_index]
                    if key not in item:
                        item[key] = plain(text)
                if any(item.values()):
                    found.append(item)
            return found

        found: dict[str, dict] = {}
        scroll_grid(host, "top")
        for _ in range(40):
            for row in read_visible(host):
                row_id = str(row.get("רשות") or "") or "\x1f".join(
                    str(value) for value in row.values()
                )
                if row_id:
                    found[row_id] = row
            self.retry_with_backoff(
                lambda _retry_step: (host.evaluate(
                    """() => new Promise((resolve) => {
                      requestAnimationFrame(() => requestAnimationFrame(() => resolve(true)));
                    })"""
                )),
                description=f"AuthoritiesStatusPage._read_pivot_rows: read for schema={redact_read_error(schema)}",
                retry_on=(PlaywrightError,),
            )
            if not scroll_grid(host, "down"):
                break
        return list(found.values())

    def _read_table_rows(
        self,
        key: str,
        golden_rows: list,
        block: dict,
        *,
        section_title: str | None = None,
        force_menu: bool = False,
    ) -> list[dict]:
        """Detail rows for ``table_data``, native grid first unless the menu is required."""
        if not golden_rows or not isinstance(golden_rows[0], dict):
            return []
        schema = golden_rows[0]
        grid = None
        if not force_menu and key != "show_as_table_summary":
            grid = self._grid_for_headers(list(schema.keys()))
        use_menu = grid is None
        raw: list[dict] = self._read_pivot_rows(schema)
        if not raw and grid is not None:
            self.retry_with_backoff(
                lambda _retry_step: (grid.scroll_into_view_if_needed(timeout=self.timeout)),
                description=f"AuthoritiesStatusPage._read_table_rows: read for key={redact_read_error(key)}",
                retry_on=(PlaywrightError,),
            )
            raw = collect_virtualized_rows(
                grid,
                self._read_screen3_visible,
                lambda row: "\x1f".join(str(value) for value in row.values()),
                timeout_ms=self.timeout,
            )
        if not raw:
            if section_title:
                host = self._visual_for_phrase(quote_spellings(section_title))
                visual = host if host is not None else self._menu_host()
                raw = self._read_menu_rows(visual, key)
            elif use_menu or self._view_mode_is_table(block):
                raw = self._cached_menu_rows(key)
            else:
                raw = self._read_menu_rows(self._menu_host(), key)
        details = [row for row in raw if self._row_is_detail(row, schema)]
        if not details and raw and not self._identity_keys(schema):
            details = raw
        if golden_rows and not details:
            raise AssertionError(f"{key}: table returned no rows")
        return [self._align_record(row, schema) for row in details]

    def _pivot_host(self) -> Locator | None:
        """Visual that paints ``pivotTableCell`` nodes, when the table is native."""
        frame = self._report_frame()
        cell = frame.locator("[class*='pivotTableCell']")
        def _read_attempt_E372(_retry_step):
            if cell.count() == 0:
                return ("return", (None))
            climbed = find_visual_container(None, anchor=cell.first, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none'))
            if climbed is not None:
                return ("return", (climbed))
        _read_signal_E372 = self.retry_with_backoff(_read_attempt_E372, description='AuthoritiesStatusPage._pivot_host: read for cell', retry_on=(PlaywrightError,))
        if _read_signal_E372 is not None:
            return _read_signal_E372[1]
        return None

    def _pivot_matrix(self, host: Locator) -> list[list[str]]:
        """Visible pivot bands, each cell using the longest painted text."""
        matrix = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(
                PIVOT_MATRIX_JS
            )),
            description=f"AuthoritiesStatusPage._pivot_matrix: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        return matrix if isinstance(matrix, list) else []

    def _rows_from_pivot_matrix(self, matrix: list, schema: dict) -> list[dict]:
        """Zip body bands onto the header band that shares a golden column."""
        if not matrix:
            return []
        header_index = None
        wanted = {_loose_header(str(key)) for key in schema}
        wanted.discard("")
        for index, line in enumerate(matrix):
            folded = {_loose_header(cell) for cell in line if plain(cell)}
            if wanted & folded:
                header_index = index
                break
        if header_index is None:
            return []
        headers = [_loose_header(cell) for cell in matrix[header_index]]
        found: list[dict] = []
        for line in matrix[header_index + 1 :]:
            item: dict[str, str] = {}
            for cell_index, text in enumerate(line):
                if cell_index >= len(headers) or not headers[cell_index]:
                    continue
                key = headers[cell_index]
                if key not in item:
                    item[key] = plain(text)
            if any(item.values()):
                found.append(item)
        return found

    def _read_pivot_wide(self, schema: dict) -> list[dict]:
        """Pivot rows, including columns that sit outside the first viewport."""
        host = self._pivot_host()
        if host is None:
            return []
        found: dict[str, dict] = {}

        def absorb(rows: list[dict]) -> None:
            for row in rows:
                row_id = str(row.get("רשות") or "") or "\x1f".join(
                    str(value) for value in row.values()
                )
                if not row_id:
                    continue
                current = found.get(row_id)
                if current is None:
                    found[row_id] = row
                    continue
                for key, value in row.items():
                    if plain(value) and not plain(current.get(key, "")):
                        current[key] = value

        def walk_across() -> None:
            scroll_grid(host, "x-start")
            for _ in range(12):
                absorb(self._rows_from_pivot_matrix(self._pivot_matrix(host), schema))
                if not scroll_grid(host, "x"):
                    break

        scroll_grid(host, "top")
        walk_across()
        scroll_grid(host, "top")
        for _ in range(20):
            if not scroll_grid(host, "down"):
                break
            walk_across()
        return list(found.values())

    def _fill_summary_blanks(self, aligned: dict, schema: dict) -> dict:
        """Copy a missing summary cell from the wide pivot, same row when it matches."""
        if not any(not plain(value) for value in aligned.values()):
            return aligned
        rows = self._read_pivot_wide(schema)
        best: dict | None = None
        best_score = -1
        for row in rows:
            if not any(
                not plain(aligned.get(key, "")) and plain(row.get(key, ""))
                for key in aligned
            ):
                continue
            score = 0
            for key, value in aligned.items():
                if plain(value) and fold_quotes(str(row.get(key, ""))) == fold_quotes(str(value)):
                    score += 1
            if score > best_score:
                best = row
                best_score = score
        if best is None:
            return aligned
        filled = dict(aligned)
        for key, value in aligned.items():
            if not plain(value) and plain(best.get(key, "")):
                filled[key] = best[key]
        return filled

    def _visible_export_grids(self) -> list[Locator]:
        """Grids painted by the open Show-as-a-table view."""
        grids: list[Locator] = []
        frame = self._report_frame()
        for role in ("grid", "table", "treegrid"):
            nodes = frame.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 6)),
                description='AuthoritiesStatusPage._visible_export_grids: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (grid.is_visible()), description='AuthoritiesStatusPage._visible_export_grids: read for grid', retry_on=(PlaywrightError,)):
                    grids.append(grid)
        return grids

    def _absorb_export_bucket(self, grid: Locator, bucket: dict) -> None:
        """Merge one viewport into ``bucket`` by ``aria-colindex`` and row index."""
        payload = self.retry_with_backoff(
            lambda _retry_step: (grid.evaluate(
                ABSORB_EXPORT_BUCKET_JS
            )),
            description=f"AuthoritiesStatusPage._absorb_export_bucket: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(payload, dict):
            return
        headers = bucket.setdefault("headers", {})
        cells = bucket.setdefault("cells", {})
        for item in payload.get("headers") or []:
            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue
            col, text = str(item[0]), str(item[1])
            current = str(headers.get(col, ""))
            if text and len(text) > len(current):
                headers[col] = text
        for item in payload.get("body") or []:
            if not isinstance(item, (list, tuple)) or len(item) < 3:
                continue
            row, col, text = str(item[0]), str(item[1]), str(item[2])
            band = cells.setdefault(row, {})
            current = str(band.get(col, ""))
            if text and len(text) > len(current):
                band[col] = text
        if headers:
            bucket["indexed"] = True

    def _rows_from_export_bucket(self, bucket: dict) -> list[dict]:
        """One dict per row. Header text is folded from the full painted label."""
        headers = {
            col: _header_key(text)
            for col, text in (bucket.get("headers") or {}).items()
            if _header_key(text)
        }
        found: list[dict] = []
        for band in (bucket.get("cells") or {}).values():
            if not isinstance(band, dict):
                continue
            item: dict[str, str] = {}
            for col, text in band.items():
                key = headers.get(str(col), "")
                if not key:
                    continue
                cell = join_cell(text)
                if cell and not plain(item.get(key, "")):
                    item[key] = cell
            if item:
                found.append(item)
        return found

    def _read_wide_menu_rows(self, name: str) -> list[dict]:
        """Show-as-a-table rows, including columns past the first viewport.

        Cells stay on one row by ``aria-colindex`` while the grid scrolls
        sideways. ``_read_screen3_visible`` is not used.
        """
        try:
            if not self._export_view_open():
                self._open_show_as_table(self._menu_host(), name)
            if not self._export_back_visible(self.timeout):
                raise AssertionError(
                    f"{name}: 'חזרה לדוח' was not visible after Show as a table"
                )
            grids = self._visible_export_grids()
            for grid in grids:
                scroll_grid(grid, "x-start")
                wait_for_grid_paint(grid)
            buckets = [{"headers": {}, "cells": {}, "indexed": False} for _ in grids]

            def absorb() -> None:
                for grid, bucket in zip(grids, buckets):
                    self._absorb_export_bucket(grid, bucket)

            absorb()
            for _ in range(12):
                moved = False
                for grid in grids:
                    if scroll_grid(grid, "x"):
                        moved = True
                        wait_for_grid_paint(grid)
                if not moved:
                    break
                absorb()
            for grid in grids:
                scroll_grid(grid, "top")
                scroll_grid(grid, "x-start")
                wait_for_grid_paint(grid)
            for _ in range(20):
                moved = False
                for grid in grids:
                    if scroll_grid(grid, "down"):
                        moved = True
                        wait_for_grid_paint(grid)
                if not moved:
                    break
                absorb()
                for grid in grids:
                    if scroll_grid(grid, "x"):
                        wait_for_grid_paint(grid)
                        absorb()
            rows: list[dict] = []
            indexed = False
            for bucket in buckets:
                if bucket.get("indexed"):
                    indexed = True
                    rows.extend(self._rows_from_export_bucket(bucket))
            extra = self._read_open_export_rows()
            if extra:
                rows.extend(extra)
            if indexed and rows:
                return rows
            return rows or extra
        finally:
            self._back_to_report(name)

    def _collapsed_summary(self, rows: list) -> dict:
        """One totals mapping. Later horizontal slices fill blank columns."""
        base = summary_mapping(rows)
        merged = dict(base) if isinstance(base, dict) else {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            if self._row_is_detail(row, {"רשות": ""}):
                continue
            for key, value in row.items():
                label = _header_key(str(key))
                if not label or label.startswith("_"):
                    continue
                text = value if isinstance(value, str) else join_cell(value)
                if plain(text) and not plain(str(merged.get(label, ""))):
                    merged[label] = text
        return merged

    def _merge_blank_identity_rows(self, rows: list[dict]) -> list[dict]:
        """Join totals slices that have no רשות. Horizontal scroll changes their joined id."""
        detail: list[dict] = []
        totals: dict[str, str] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            if plain(row.get("רשות", "")):
                detail.append(row)
                continue
            for key, value in row.items():
                if plain(value) and not plain(totals.get(key, "")):
                    totals[key] = value
        if totals:
            detail.append(totals)
        return detail

    def _read_visible_summary_rows(self, schema: dict) -> list[dict]:
        """Rows from the table or pivot already on screen. Does not open a menu."""
        rows: list[dict] = []
        rows.extend(self._read_pivot_wide(schema))
        rows.extend(self._read_pivot_rows(schema))
        rows.extend(self._read_open_export_rows())
        return self._merge_blank_identity_rows(rows)

    def _fill_summary_from_totals(self, aligned: dict, rows: list[dict], schema: dict) -> dict:
        """Copy blank summary cells from the totals row, not a רשות detail row."""
        totals = [
            row
            for row in rows
            if isinstance(row, dict) and not self._row_is_detail(row, {"רשות": ""})
        ]
        if not totals:
            return aligned
        extra = self._align_record(totals[-1], schema)
        filled = dict(aligned)
        for key, value in extra.items():
            if not plain(filled.get(key, "")) and plain(value):
                filled[key] = value
        return filled

    def _read_summary_record(self, key: str, schema: dict, block: dict) -> dict:
        """One totals mapping from the Show-as-a-table export."""
        already_open = self._export_view_open()
        table_mode = self._view_mode_is_table(block)
        try:
            if already_open:
                rows = self._read_visible_summary_rows(schema)
            elif table_mode:
                rows = self._read_wide_menu_rows(key)
            else:
                rows = self._read_menu_rows(self._menu_host(), key)
            summary = self._collapsed_summary(rows)
            aligned = self._align_record(summary, schema)
            if already_open or table_mode:
                aligned = self._fill_summary_from_totals(aligned, rows, schema)
            if any(plain(value) for value in aligned.values()):
                if already_open or table_mode:
                    return aligned
                return self._fill_summary_blanks(aligned, schema)
            bare = [row for row in rows if not self._row_is_detail(row, {"רשות": ""})]
            if bare:
                filled = self._align_record(bare[-1], schema)
                if already_open or table_mode:
                    return filled
                return self._fill_summary_blanks(filled, schema)
            return aligned
        finally:
            if already_open:
                self._back_to_report(key)
