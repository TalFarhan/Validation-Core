"""Hosen Status Screen 2 readers."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, expect
from core.components.virtual_grid import collect_virtualized_rows
from core.components.visual_table import VisualTable
from core.text import TRIM_TEXT, normalize_text
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.components.visual import VisualContainerOptions, find_visual_container
from pages.hosen_status.helpers import (
    DATE_CELL,
    FILTER_ROLES,
    PAGE_QUOTED_TEXT,
    ROW_TEXT_JS,
    SCREEN2_HEADERS,
    SUMMARY_LABELS,
    is_summary_label,
    percent_token,
)


# Live chart title on the investigation screen.
_TRENDS_VISUAL_TITLE = "מגמות המרכיבים לפי תאריך"


def _field_for_header(label: str) -> str:
    """YAML field for a Hebrew column header. Empty when the header is unknown."""
    folded = normalize_text(label, rules=PAGE_QUOTED_TEXT)
    if not folded:
        return ""
    best = ""
    best_len = 0
    for field, header in SCREEN2_HEADERS:
        needle = normalize_text(header, rules=PAGE_QUOTED_TEXT)
        if needle and needle in folded and len(needle) > best_len:
            best = field
            best_len = len(needle)
    return best


class HosenStatusScreen2:
    """Hosen Status Screen 2 readers."""

    def _screen_2_anchor(self) -> Locator:
        """Page-name paragraph. The live title is two paragraphs, not one string."""
        segments = self._title_segments()
        page_name = segments[-1] if segments else ""
        return self._segment_locator(page_name)

    def _screen_2_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the investigation title.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self._hide_visible_spinner()
        expect(self._screen_2_anchor().first).to_be_visible(timeout=self.timeout)
        return False

    def wait_for_screen_2_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 2 is showing."""
        self._screen_2_settle()

    def open_investigation_screen(self, title: str) -> None:
        """Open the investigation screen named by the golden title."""
        self._screen_2_title = title
        labels = [title]
        if " - " in title:
            labels.append(title.rsplit(" - ", 1)[-1].strip())
        opened = False
        for scope in self._navigation_scopes():
            if self._click_named_control(scope, labels):
                opened = True
                break
        if not opened and not self._node_visible(self._screen_2_anchor()):
            raise AssertionError(
                f"Investigation screen control for {title!r} was not visible"
            )
        expect(self._screen_2_anchor().first).to_be_visible(timeout=self.timeout)
        self._screen_2_settle()

    def select_screen_2_filter(self, slicer_id: str, value: str) -> None:
        """Select one golden label on Screen 2, then wait for its title."""
        role_names = self._filter_role_names(slicer_id)
        if slicer_id in ("district", "subdistrict"):
            if self._select_smart_filter(role_names, value, settle=self._screen_2_settle):
                return
            trace = getattr(self, "_dropdown_trace", "")
            raise KeyError(
                f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
            )
        if slicer_id == "date":
            control, _names = self._filter_control(slicer_id, role_names)
            if control is None:
                trace = getattr(self, "_dropdown_trace", "")
                raise KeyError(
                    f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
                )
            self._select_date_combobox(control, value, settle=self._screen_2_settle)
            return
        known = ", ".join(known_id for known_id, _names in FILTER_ROLES)
        raise KeyError(f"Unknown slicer id {slicer_id!r}. Known: {known}")

    def _smart_filter_shell_visible(self) -> bool:
        scopes = [self._report_frame()]
        for frame in self.page.frames:
            if "Sandbox" in (frame.url or ""):
                scopes.append(frame)
        for scope in scopes:
            shells = scope.locator("ul.TokensContainer")
            count = self.retry_with_backoff(
                lambda _retry_step: (shells.count()),
                description='HosenStatusPage._smart_filter_shell_visible: read for shells',
                retry_on=(PlaywrightError,),
            )
            for index in range(min(count, 6)):
                if self.retry_with_backoff(lambda _retry_step: (shells.nth(index).is_visible()), description='HosenStatusPage._smart_filter_shell_visible: read for shells.nth(index)', retry_on=(PlaywrightError,)):
                    return True
        return False

    def _summary_label_visible(self) -> bool:
        """True when the breakdown grid or a sibling summary visual shows the totals row."""
        grid = self._breakdown_grid()
        if grid is not None:
            for row in self._visible_breakdown_rows(grid):
                label = row.get("authority", "")
                metrics = [
                    row.get(field, "")
                    for field, _header in SCREEN2_HEADERS
                    if field != "authority"
                ]
                # The live total row can paint with a blank authority cell.
                if is_summary_label(label) or (not label and any(metrics)):
                    return True
        frame = self._report_frame()
        for token in SUMMARY_LABELS:
            nodes = frame.get_by_text(token, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 8)),
                description="HosenStatusPage._summary_label_visible: read for token",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = nodes.nth(index)
                if self.retry_with_backoff(
                    lambda _retry_step: (not node.is_visible()),
                    description="HosenStatusPage._summary_label_visible: read for node",
                    retry_on=(PlaywrightError,),
                ):
                    continue
                text = self.retry_with_backoff(
                    lambda _retry_step: (node.inner_text(timeout=500) or ""),
                    description="HosenStatusPage._summary_label_visible: read for node text",
                    retry_on=(PlaywrightError,),
                )
                folded = normalize_text(text, rules=PAGE_QUOTED_TEXT)
                first_line = folded.split("\n")[0].strip()
                if is_summary_label(folded) or is_summary_label(first_line):
                    return True
        return False

    def screen_2_section_visible(self, section: str) -> bool:
        """True when that Screen 2 block is on the investigation screen."""
        frame = self._report_frame()
        def _read_attempt_E441(_retry_step):
            if section == "title":
                return ("return", (self._node_visible(self._screen_2_anchor())))
            if section == "date":
                control, _names = self._filter_control(
                    "date", self._filter_role_names("date")
                )
                return ("return", (control is not None and self._node_visible(control)))
            if section == "filters":
                return ("return", (self._smart_filter_shell_visible() or self._node_visible(
                    frame.get_by_role("combobox")
                )
                ))
            if section == "authorities_breakdown_table":
                authority = frame.get_by_role("columnheader", name=re.compile("רשות"))
                leadership = frame.get_by_role(
                    "columnheader", name=re.compile("מנהיגות")
                )
                return ("return", (self._node_visible(authority) and self._node_visible(leadership)))
            if section == "totals_row":
                return ("return", (self._summary_label_visible()))
            if section == "trends_by_date_table":
                return ("return", (self._trends_title_visible()))
        _read_signal_E441 = self.retry_with_backoff(_read_attempt_E441, description=f"HosenStatusPage.screen_2_section_visible: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,))
        if _read_signal_E441 is not None:
            return _read_signal_E441[1]
        return False

    def _read_screen_2_title(self) -> str:
        """Join the visible title paragraphs in golden order."""
        parts: list[str] = []
        for segment in self._title_segments():
            locator = self._segment_locator(segment)
            text = ""
            count = self.retry_with_backoff(
                lambda _retry_step: (min(locator.count(), 4)),
                description='HosenStatusPage._read_screen_2_title: read for locator',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = locator.nth(index)
                def _read_attempt_E443(_retry_step):
                    nonlocal text
                    if not node.is_visible():
                        return ("continue", None)
                    text = normalize_text(node.inner_text(timeout=1000), rules=TRIM_TEXT).split("\n")[0].strip()
                _read_signal_E443 = self.retry_with_backoff(_read_attempt_E443, description='HosenStatusPage._read_screen_2_title: read for node', retry_on=(PlaywrightError,))
                if _read_signal_E443 is not None:
                    if _read_signal_E443[0] == 'continue':
                        continue
                if text:
                    break
            if not text:
                return ""
            parts.append(text)
        return " - ".join(parts)

    def _header_fields(self, grid: Locator) -> list[str]:
        headers = grid.get_by_role("columnheader")
        fields: list[str] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (headers.count()),
            description=f"HosenStatusPage._header_fields: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            label = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(headers.nth(index).inner_text(timeout=500) or "", rules=TRIM_TEXT)),
                description=f"HosenStatusPage._header_fields: read for grid={redact_read_error(grid)}",
                retry_on=(PlaywrightError,),
            )
            fields.append(_field_for_header(label))
        return fields

    def _breakdown_grid(self) -> Locator | None:
        frame = self._report_frame()
        header = frame.get_by_role("columnheader", name=re.compile("מנהיגות"))
        count = self.retry_with_backoff(
            lambda _retry_step: (header.count()),
            description='HosenStatusPage._breakdown_grid: read for header',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            item = header.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (not item.is_visible()), description='HosenStatusPage._breakdown_grid: read for item', retry_on=(PlaywrightError,)):
                continue
            grid = item.locator(
                "xpath=ancestor::*[@role='grid' or @role='treegrid' or @role='table'][1]"
            )
            if self.retry_with_backoff(lambda _retry_step: (grid.count() > 0), description='HosenStatusPage._breakdown_grid: read for grid', retry_on=(PlaywrightError,)):
                return grid
        return None

    def _visible_breakdown_rows(self, grid: Locator) -> list[dict[str, str]]:
        fields = self._header_fields(grid)
        rows = grid.get_by_role("row")
        found: list[dict[str, str]] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (rows.count()),
            description=f"HosenStatusPage._visible_breakdown_rows: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            row = rows.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                cells = None
            def _read_attempt_E450(_retry_step):
                nonlocal cells
                if row.get_by_role("columnheader").count() > 0:
                    return ("continue", None)
                cells = row.evaluate(ROW_TEXT_JS)
            _read_signal_E450 = self.retry_with_backoff(_read_attempt_E450, description=f"HosenStatusPage._visible_breakdown_rows: read for grid={redact_read_error(grid)}", retry_on=(PlaywrightError,))
            if _read_signal_E450 is not None:
                if _read_signal_E450[0] == 'continue':
                    continue
            if not isinstance(cells, list) or not cells:
                continue
            record = {field: "" for field, _header in SCREEN2_HEADERS}
            for col, field in enumerate(fields):
                if not field or col >= len(cells):
                    continue
                raw = str(cells[col])
                if field == "authority":
                    record[field] = normalize_text(raw.split("\n")[0], rules=TRIM_TEXT)
                else:
                    record[field] = percent_token(raw)
            if not record.get("authority") and not any(
                record[field] for field, _header in SCREEN2_HEADERS if field != "authority"
            ):
                continue
            found.append(record)
        return found

    def _mark_visual_host(self, node: Locator, attr: str) -> Locator | None:
        """Mark ``vcGroupBody``, the node that wraps the title strip and the chart.

        The title text sits in a 38px ``visualContainer`` header
        (``visualHeaderAbove``). That header's menu has no show-as-table item.
        ``vcGroupBody`` is the wrapper whose menu does.
        """
        frame = self._report_frame()
        return find_visual_container(
            frame,
            anchor=node,
            options=VisualContainerOptions(
                selection="marked",
                max_depth=16,
                min_width=200,
                min_height=120,
                marker_attribute=attr,
                marker_class="vcGroupBody",
                retry=True,
                context=lambda: f"HosenStatusPage._mark_visual_host: read for node={redact_read_error(node)}, attr={redact_read_error(attr)}",
                missing="none",
            ),
            retry_page=self,
        )

    def _clear_mark(self, host: Locator, attr: str) -> None:
        try:
            host.evaluate("(el, attr) => el.removeAttribute(attr)", attr)
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"HosenStatusPage._clear_mark: cleanup for host={redact_read_error(host)}, attr={redact_read_error(attr)}")
            return

    def _metrics_near_label(self, text: str) -> dict[str, str]:
        """Percent that follows each Hebrew header inside one visual's text."""
        metrics = {field: "" for field, _header in SCREEN2_HEADERS if field != "authority"}
        plain = normalize_text(text, rules=TRIM_TEXT)
        for field, header in SCREEN2_HEADERS:
            if field == "authority":
                continue
            match = re.search(
                re.escape(header) + r".{0,48}?(\d+(?:[.,]\d+)?\s*%)",
                plain,
            )
            if match:
                metrics[field] = percent_token(match.group(1))
        return metrics

    def _read_totals_sibling(self) -> dict[str, str]:
        """Nine percents from a summary visual that is not an authority row."""
        frame = self._report_frame()
        for token in SUMMARY_LABELS:
            nodes = frame.get_by_text(token, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 4)),
                description='HosenStatusPage._read_totals_sibling: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not node.is_visible()), description='HosenStatusPage._read_totals_sibling: read for node', retry_on=(PlaywrightError,)):
                    continue
                host = self._mark_visual_host(node, "data-hosen-totals")
                if host is None:
                    continue
                try:
                    text = self.retry_with_backoff(
                        lambda _retry_step: (host.inner_text(timeout=self.timeout) or ""),
                        description='HosenStatusPage._read_totals_sibling: read for host',
                        retry_on=(PlaywrightError,),
                    )
                finally:
                    self._clear_mark(host, "data-hosen-totals")
                metrics = self._metrics_near_label(text)
                if any(metrics.values()):
                    return metrics
        return {}

    def _read_breakdown(self) -> tuple[list[dict[str, str]], dict[str, str]]:
        grid = self._breakdown_grid()
        if grid is None:
            return [], self._read_totals_sibling()
        expect(grid).to_be_visible(timeout=self.timeout)
        rows = collect_virtualized_rows(
            grid,
            self._visible_breakdown_rows,
            lambda row: row.get("authority")
            or "|".join(
                row.get(field, "")
                for field, _header in SCREEN2_HEADERS
                if field != "authority"
            ),
            timeout_ms=max(self.timeout, 120_000),
        )
        authorities: list[dict[str, str]] = []
        totals: dict[str, str] = {}
        for row in rows:
            label = row.get("authority", "")
            metrics = {
                field: row.get(field, "")
                for field, _header in SCREEN2_HEADERS
                if field != "authority"
            }
            if is_summary_label(label) or (not label and any(metrics.values())):
                if not totals and any(metrics.values()):
                    totals = metrics
                continue
            if label:
                authorities.append({"authority": label, **metrics})
        if not totals:
            totals = self._read_totals_sibling()
        return authorities, totals

    def _trends_title_visible(self) -> bool:
        frame = self._report_frame()
        for phrase in (_TRENDS_VISUAL_TITLE,):
            if self._node_visible(frame.get_by_text(phrase, exact=False)):
                return True
        return False

    def _trends_container(self) -> Locator | None:
        frame = self._report_frame()
        for phrase in (_TRENDS_VISUAL_TITLE,):
            nodes = frame.get_by_text(phrase, exact=False)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(nodes.count(), 6)),
                description='HosenStatusPage._trends_container: read for nodes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not node.is_visible()), description='HosenStatusPage._trends_container: read for node', retry_on=(PlaywrightError,)):
                    continue
                host = self._mark_visual_host(node, "data-hosen-trend")
                if host is not None:
                    return host
        return None

    def _map_trend_row(self, raw: dict) -> dict[str, str]:
        metrics = {field: "" for field, _header in SCREEN2_HEADERS if field != "authority"}
        creation = ""
        for header, value in raw.items():
            plain_value = normalize_text(str(value), rules=TRIM_TEXT)
            date_match = DATE_CELL.search(plain_value)
            if date_match and not creation:
                creation = date_match.group(0)
            field = _field_for_header(str(header))
            if field and field != "authority":
                metrics[field] = percent_token(plain_value)
        if not creation:
            return {}
        return {"creation_date": creation, **metrics}

    def _read_trends(self) -> list[dict[str, str]]:
        container = self._trends_container()
        if container is None:
            return []
        try:
            raw_rows = VisualTable(
                self.page,
                self._report_frame(),
                timeout_ms=self.timeout, retry_page=self,
            ).read_rows(container, name="trends_by_date")
        finally:
            self._clear_mark(container, "data-hosen-trend")
        parsed: list[dict[str, str]] = []
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            mapped = self._map_trend_row(raw)
            if mapped.get("creation_date"):
                parsed.append(mapped)
        return parsed

    def read_screen_2_metrics(self) -> dict:
        """Investigation-screen title, date, filters, and the three table blocks."""
        authorities, totals = self._read_breakdown()
        trends: list[dict[str, str]] = []
        if self.screen_2_section_visible("trends_by_date_table"):
            trends = self._read_trends()
        return {
            "title": self._read_screen_2_title(),
            "date": self._read_screen_1_date(),
            "filters": self._read_active_filters(),
            "tables": {
                "authorities_breakdown_table": authorities,
                "totals_row": totals,
                "trends_by_date_table": trends,
            },
        }
