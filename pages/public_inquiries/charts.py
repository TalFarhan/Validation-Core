"""Chart readers and chart host lookup."""

from __future__ import annotations

import re
import time
from playwright.sync_api import Error, Locator
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.components.visual import displayed_title_text
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.components.visual import (
    TITLED_VISUAL_CONTAINERS,
    VISUAL_HOST_ANCESTORS,
    VisualContainerOptions,
    find_visual_container,
)
from core.text import normalize_text
from pages.public_inquiries.helpers import CELL_TEXT, SPACE_TEXT, chart_host_matches


_HOUR_LABEL = re.compile(r"\d{1,2}:\d{2}")


_CANVAS_COUNT_PERCENT = re.compile(
    r"(\d[\d,]*)\s*\(\s*(\d+(?:[.,]\d+)?%)\s*\)"
)


class PublicInquiriesCharts:
    """Chart readers and chart host lookup."""

    def read_screen1_charts(self) -> dict:
        """Screen 1 charts. Counts stay display strings. Hourly entry has no Y values."""
        charts: dict = {}
        for key, label_field in self._CHART_LABEL_FIELD.items():
            if key in ("message_reception", "service_reception", "leading_contact_channels", "platforms_breakdown"):
                continue
            if key == "requests_by_hour_trend":
                continue
            charts[key] = self._read_category_chart(key, label_field)
        charts["requests_by_hour_trend"] = self._read_hourly_trend()
        return charts

    def _chart_title(self, chart_key: str) -> str | None:
        """Visible title for this chart.

        After a courtesy sub-tab click, the service question that belongs to
        that tab wins. A hidden copy of the other question does not.
        """
        titles = self._CHART_TITLES.get(chart_key, ())
        if chart_key == "service_reception":
            preferred = getattr(self, "_selected_satisfaction_question", None)
            if preferred:
                visible = self._visible_exact_title((preferred,))
                if visible is not None:
                    return visible
        return self._first_visible_title(titles)

    def _visible_exact_title(self, titles: tuple[str, ...]) -> str | None:
        """First title with a visible exact text node. Body text does not count."""
        frame = self._report_frame()
        for title in titles:
            locator = frame.get_by_text(title, exact=True).filter(visible=True)
            if self.retry_with_backoff(lambda _retry_step: (locator.count() == 0), description=f"PublicInquiriesPage._visible_exact_title: read for titles={redact_read_error(titles)}", retry_on=(PlaywrightError,)):
                continue
            if self._node_is_paintable(self._first_outside_tooltip(locator)):
                return title
        return None

    def _first_visible_title(self, titles: tuple[str, ...]) -> str | None:
        for title in titles:
            if self.phrase_is_visible(title, timeout_ms=800):
                return title
        return None

    def _read_category_chart(self, chart_key: str, label_field: str) -> list[dict]:
        title = self._chart_title(chart_key)
        if title is None:
            return []
        if chart_key == "platforms_breakdown":
            pointed = self._read_platform_below_title(title, label_field)
            if pointed:
                return pointed
        try:
            container = self._visual_container(title, charts_only=True)
            canvas = self.retry_with_backoff(
                lambda _retry_step: normalize_text(container.inner_text(timeout=2_000), rules=CELL_TEXT),
                description=f"PublicInquiriesPage._read_category_chart: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            rows = self._charts.read_rows(container, name=title)
        except (ReadError, LoadTimeoutError):
            raise
        except (Error, PlaywrightTimeoutError, AssertionError) as exc:
            raise ReadError(
                f"PublicInquiriesPage._read_category_chart: read failed for title={redact_read_error(title)}: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        mapped: list[dict] = []
        for row in rows:
            item = self._map_category_row(row, label_field)
            if item.get(label_field):
                mapped.append(item)
        self._fill_percentages_from_canvas(mapped, label_field, canvas)
        return mapped

    def _map_category_row(self, row: dict[str, str], label_field: str) -> dict:
        """Map one Show-as-a-table row onto label, count, and percentage."""
        label_aliases = {
            "platform": ("פלטפורמה", "מדיה", "ערוץ", "Platform"),
            "language": ("שפה", "Language"),
            "type": ("סוג", "Type"),
            "topic": ("נושא", "Topic", "ConversationLabels"),
            "level": ("רמה", "תשובה", "Level"),
            "channel": ("ערוץ", "ערוץ יצירת קשר", "Channel"),
        }
        header_map = {
            label_field: label_aliases.get(label_field, (label_field,)),
            "count": ("כמות", "מספר", "ספירה", "Count", "פניות", "#CountTicketLabelID"),
            "percentage": ("אחוז", "Percentage", "%"),
        }
        item = {label_field: "", "count": "", "percentage": ""}
        for header, value in row.items():
            field = self._field_for_header(header, header_map)
            if field and not item[field]:
                item[field] = normalize_text(value, rules=CELL_TEXT)
        cells = [normalize_text(value, rules=CELL_TEXT) for value in row.values() if normalize_text(value, rules=CELL_TEXT)]
        for cell in cells:
            combined = re.search(
                r"(\d[\d,]*)\s*\(\s*(\d+(?:[.,]\d+)?%)\s*\)",
                cell,
            )
            if combined:
                if not item["count"]:
                    item["count"] = combined.group(1)
                if not item["percentage"]:
                    item["percentage"] = combined.group(2)
            if not item["percentage"] and "%" in cell:
                item["percentage"] = cell.replace(" ", "")
            elif not item["count"] and re.fullmatch(r"-?\d[\d,]*", cell.replace(" ", "")):
                item["count"] = cell
            elif not item[label_field]:
                item[label_field] = cell
        if item["percentage"]:
            item["percentage"] = item["percentage"].replace(" ", "")
        if not item["percentage"]:
            item.pop("percentage")
        if not item["count"]:
            item.pop("count")
        return item

    def _fill_percentages_from_canvas(
        self, items: list[dict], label_field: str, canvas: str
    ) -> None:
        """Copy ``N (P%)`` from the visual when the data table has no percent column."""
        flat = re.sub(r"\s+", " ", canvas or "")
        if not flat:
            return
        pairs = [
            (match.group(1).replace(",", "").replace(" ", ""), match.group(2).replace(" ", ""))
            for match in _CANVAS_COUNT_PERCENT.finditer(flat)
        ]
        for item in items:
            if item.get("percentage"):
                continue
            digits = str(item.get("count", "")).replace(",", "").replace(" ", "")
            if not digits:
                continue
            for count, percentage in pairs:
                if count == digits:
                    item["percentage"] = percentage
                    break

    def _read_hourly_trend(self) -> dict:
        """Series names and hour labels. Point values are not part of the golden file."""
        title = self._first_visible_title(self._CHART_TITLES["requests_by_hour_trend"])
        if title is None:
            return {"series": [], "x_axis_labels": []}
        try:
            rows = self._charts.read_rows(
                self._visual_container(title, charts_only=True), name=title
            )
        except (ReadError, LoadTimeoutError):
            raise
        except (Error, PlaywrightTimeoutError, AssertionError) as exc:
            raise ReadError(
                f"PublicInquiriesPage._read_hourly_trend: read failed for title={redact_read_error(title)}: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        return self._hourly_from_rows(rows)

    def _hourly_from_rows(self, rows: list[dict[str, str]]) -> dict:
        headers: list[str] = []
        for row in rows:
            for key in row:
                if key not in headers:
                    headers.append(key)
        time_header = None
        for header in headers:
            hits = sum(
                1 for row in rows if _HOUR_LABEL.fullmatch(normalize_text(row.get(header, ""), rules=CELL_TEXT))
            )
            if hits and hits >= max(1, len(rows) // 2):
                time_header = header
                break
        labels: list[str] = []
        if time_header is not None:
            for row in rows:
                label = normalize_text(row.get(time_header, ""), rules=CELL_TEXT)
                if _HOUR_LABEL.fullmatch(label):
                    hour, minute = label.split(":", 1)
                    label = f"{int(hour):02d}:{minute}"
                if label and label not in labels and _HOUR_LABEL.fullmatch(label):
                    labels.append(label)
            series = [
                header
                for header in headers
                if header and header != time_header and not _HOUR_LABEL.fullmatch(normalize_text(header, rules=CELL_TEXT))
            ]
        else:
            series = []
        return {
            "series": [{"name": name} for name in series],
            "x_axis_labels": labels,
        }

    def _visual_container(self, title: str, *, charts_only: bool = False) -> Locator:
        """Smallest visual host that contains this title.

        Chart reads pass ``charts_only`` so a title chip under 160×80 and the
        report chrome are skipped. Courtesy tabs, survey-card spinners, and
        duration widgets keep the 40×40 host. Those widgets are smaller than
        a chart, and the duration reader already falls back to the report body
        when the host has no duration text.
        """
        if charts_only:
            return self._chart_visual_container(title)
        frame = self._report_frame()
        return find_visual_container(
            frame,
            title,
            options=VisualContainerOptions(
                selection="smallest",
                max_candidates=12,
                min_width=40,
                min_height=40,
                box_timeout_ms=500,
                accept=self._node_is_paintable,
                retry=True,
                context=lambda: f"PublicInquiriesPage._visual_container: read for title={redact_read_error(title)}",
                fallback=VisualContainerOptions(
                    lookup=("text", "group"),
                    ancestor_paths=VISUAL_HOST_ANCESTORS,
                    filter_anchor=self._first_outside_tooltip,
                    missing="anchor",
                ),
            ),
            retry_page=self,
        )

    def _chart_host_ok(self, host: Locator, title: str, *, geometric: bool) -> bool:
        """True when this host's own title is the requested chart.

        A parent whose body contains another chart title is skipped. A host
        whose text cannot be read is skipped.
        """
        requested: tuple[str, ...] = (title,)
        for aliases in self._CHART_TITLES.values():
            if title in aliases:
                requested = aliases
                break
        others: list[str] = []
        for aliases in self._CHART_TITLES.values():
            for alias in aliases:
                if alias in requested or len(alias) < 8:
                    continue
                others.append(alias)
        own_title = self.retry_with_backoff(
            lambda _retry_step: (displayed_title_text(host, retry_page=self)),
            description=f"PublicInquiriesPage._chart_host_ok: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        body_text, text_known = self.retry_with_backoff(lambda _retry_step: ((host.inner_text(timeout=1_000)), (True)), description=f"PublicInquiriesPage._chart_host_ok: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,))
        return chart_host_matches(
            own_title,
            requested,
            body_text,
            tuple(others),
            text_known=text_known,
            geometric=geometric,
        )

    def _chart_visual_container(self, title: str) -> Locator:
        """Chart body for a title. Skips a title chip and the report chrome.

        A host that already contains measure digits stays, even when it is
        smaller than 160×80, when its own title is this chart. That is the
        message and hourly charts. A parent that also contains another chart
        title is skipped. A title chip with no digits is replaced by the
        smallest 160×80 host that matches this chart, or by the chart just
        under a detached title.
        """
        if title in self._CHART_TITLES["platforms_breakdown"]:
            plot = self._platform_plot(title) or self._plot_near_title(title)
            if plot is not None:
                return plot
        legacy = self._visual_container(title, charts_only=False)
        box = self._paintable_box(legacy)
        chrome = self._report_chrome_box()
        covers = box is not None and self._covers_report(box, chrome)
        enclosed = self._chart_enclosing_title(title, chrome)
        if enclosed is not None:
            return enclosed
        tight = self._tight_title_ancestor(title, chrome)
        if tight is not None:
            return tight
        if (
            box is not None
            and not covers
            and not self._is_title_chip(legacy, title)
            and self._chart_host_ok(legacy, title, geometric=False)
        ):
            return legacy
        sibling = self._chart_below_title(title, chrome)
        if sibling is not None and self._chart_host_ok(sibling, title, geometric=True):
            return sibling
        frame = self._report_frame()
        hosts = (
            frame.locator(TITLED_VISUAL_CONTAINERS)
            .filter(has_text=title)
            .filter(visible=True)
        )
        chart = self._smallest_chart_host(hosts, chrome, title=title, limit=12)
        if chart is not None:
            return chart
        titled = self._smallest_titled_host(hosts, chrome, title=title, limit=12)
        if titled is not None:
            return titled
        # A parent card still receives the click when no tighter host matches.
        # That is the message chart. The platform visual is chosen earlier.
        loose = self._smallest_chart_host(
            hosts, chrome, title=title, limit=12, strict=False
        )
        if loose is not None:
            return loose
        return legacy

    def _hosts_another_chart(self, host: Locator, title: str) -> bool:
        """True when this host also contains a different chart title.

        A parent card that holds the message chart and the platform title is
        not the platform visual. Short aliases that sit inside ``title`` do
        not count.
        """
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(host.inner_text(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._hosts_another_chart: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        for titles in self._CHART_TITLES.values():
            for other in titles:
                if len(other) < 8:
                    continue
                if other == title or other in title or title in other:
                    continue
                if other in text:
                    return True
        return False

    def _is_title_chip(self, host: Locator, title: str) -> bool:
        """True when the host is a title with no measure digits."""
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(host.inner_text(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._is_title_chip: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        collapsed = re.sub(r"\s+", " ", text).strip()
        if any(character.isdigit() for character in collapsed):
            return False
        return len(collapsed) <= len(title) + 80

    def _displayed_title_is(self, host: Locator, title: str) -> bool:
        """True when the host's own title is this chart, after whitespace collapse."""
        requested = (title,)
        for aliases in self._CHART_TITLES.values():
            if title in aliases:
                requested = aliases
                break
        own = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(displayed_title_text(host, retry_page=self), rules=SPACE_TEXT)),
            description=f"PublicInquiriesPage._displayed_title_is: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if not own:
            return False
        for alias in requested:
            text = normalize_text(alias, rules=SPACE_TEXT)
            if not text:
                continue
            if own == text or (len(text) >= 8 and text in own):
                return True
            if len(own) >= 8 and own in text:
                return True
        return False

    def _smallest_titled_host(
        self, hosts: Locator, chrome: dict | None, *, title: str, limit: int
    ) -> Locator | None:
        """Smallest host whose displayed title is this chart.

        Body text may mention a neighbor. The displayed title is what the
        click target is. A parent whose first heading is a different chart
        does not match.
        """
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._smallest_titled_host: read for hosts={redact_read_error(hosts)}, chrome={redact_read_error(chrome)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, limit)):
            host = hosts.nth(index)
            if not self._displayed_title_is(host, title):
                continue
            if self._is_title_chip(host, title):
                continue
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 40 or box["height"] < 40:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        return best

    def _smallest_chart_host(
        self,
        hosts: Locator,
        chrome: dict | None,
        *,
        title: str,
        limit: int,
        strict: bool = True,
    ) -> Locator | None:
        """Smallest host at least 160×80 whose own title is this chart.

        ``strict`` false keeps the smallest chart-sized host that contains the
        title, including a parent card. That parent is the last resort.
        """
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._smallest_chart_host: read for hosts={redact_read_error(hosts)}, chrome={redact_read_error(chrome)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, limit)):
            host = hosts.nth(index)
            if strict and not self._chart_host_ok(host, title, geometric=False):
                continue
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 160 or box["height"] < 80:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        return best

    def _read_platform_below_title(self, title: str, label_field: str) -> list[dict]:
        """Right-click under the platform title and read that plot's table.

        The parent visual also contains the message chart. A click on the
        parent hits the message chart. The point just under this title is the
        donut.
        """
        box = self._smallest_title_box(title)
        if box is None:
            return []
        x = box["x"] + box["width"] / 2
        opened = False
        rows: list[dict[str, str]] = []
        try:
            for extra in (8, 36, 90):
                self.page.mouse.click(x, box["y"] + box["height"] + extra, button="right")
                if self._click_show_table():
                    opened = True
                    break
                self._dismiss_menu()
            if not opened:
                return []
            self._wait_for_back_button(title)
            export = None
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                export = self._export_grid()
                if export is not None and self._grid_state(export).get("data"):
                    break
                time.sleep(0.25)
            if export is None:
                return []
            self._poll_grid_data(export)
            export = self._export_grid() or export
            if self._grid_state(export)["data"]:
                rows = self._collect_grid_rows(export)
        except (Error, PlaywrightTimeoutError, AssertionError) as exc:
            if not opened:
                try:
                    self._dismiss_menu()
                except (Error, ReadError, LoadTimeoutError) as cleanup_error:
                    # Cleanup: keep the original platform-table error.
                    handle_cleanup_error(cleanup_error, f"PublicInquiriesPage._read_platform_below_title: cleanup for {title!r}")
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"PublicInquiriesPage._read_platform_below_title: read failed for {title!r}: "
                f"{type(exc).__name__}: {redact_read_error(exc)}"
            ) from exc
        finally:
            if opened:
                try:
                    self._back_to_report(title)
                except (Error, PlaywrightTimeoutError, AssertionError) as cleanup_error:
                    # Cleanup: return to the report and preserve any original read error.
                    handle_cleanup_error(cleanup_error, f"PublicInquiriesPage._read_platform_below_title: cleanup for {title!r}")
        mapped: list[dict] = []
        for row in rows:
            item = self._map_category_row(row, label_field)
            if item.get(label_field):
                mapped.append(item)
        try:
            canvas = self._report_frame().locator("body").evaluate(
                """el => {
                  const parts = [];
                  const take = (node) => {
                    const text = (node.textContent || "").replace(/\\s+/g, " ").trim();
                    if (text) parts.push(text);
                  };
                  el.querySelectorAll("svg text, svg tspan").forEach(take);
                  return parts.join("\\n");
                }"""
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"PublicInquiriesPage._read_platform_below_title: read for title={redact_read_error(title)}, label_field={redact_read_error(label_field)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        self._fill_percentages_from_canvas(mapped, label_field, normalize_text(str(canvas or ""), rules=CELL_TEXT))
        ratings = {"במידה רבה", "במידה בינונית", "במידה מועטה"}
        labels = {str(item.get(label_field)) for item in mapped}
        if not mapped or labels <= ratings:
            return []
        return mapped

    def _smallest_title_box(self, title: str) -> dict | None:
        """Smallest visible box that contains this title. A page-sized box is not a title."""
        visible = self._report_frame().get_by_text(title, exact=False).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (visible.count()),
            description=f"PublicInquiriesPage._smallest_title_box: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        best = None
        best_area: float | None = None
        for index in range(min(count, 12)):
            box = self._paintable_box(visible.nth(index))
            if box is None or box["width"] < 8 or box["height"] < 8:
                continue
            area = box["width"] * box["height"]
            if area > 400 * 80:
                continue
            if best_area is None or area < best_area:
                best = box
                best_area = area
        return best

    def _platform_plot(self, title: str) -> Locator | None:
        """Donut plot whose text names the platforms and not the message chart.

        The shared parent contains both visuals. The plot is the smallest
        ancestor of an svg that mentions Whatsapp and a platform label.
        """
        frame = self._report_frame()
        plots = frame.locator("svg, canvas").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (plots.count()),
            description=f"PublicInquiriesPage._platform_plot: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        best: Locator | None = None
        best_area: float | None = None
        for index in range(min(count, 30)):
            node = plots.nth(index)
            for _ in range(6):
                parent = node.locator("xpath=..")
                if self.retry_with_backoff(lambda _retry_step: (parent.count() == 0), description=f"PublicInquiriesPage._platform_plot: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                    break
                box = self._paintable_box(parent)
                if box is None:
                    node = parent
                    continue
                if box["width"] > 900 or box["height"] > 700:
                    break
                text = self.retry_with_backoff(
                    lambda _retry_step: (normalize_text(parent.inner_text(timeout=800), rules=CELL_TEXT)),
                    description=f"PublicInquiriesPage._platform_plot: read for title={redact_read_error(title)}",
                    retry_on=(PlaywrightError,),
                )
                if "האם המידע שהתקבל סייע" in text:
                    break
                if "Whatsapp" in text and ("מוקד טלפוני" in text or "SMS" in text):
                    area = box["width"] * box["height"]
                    if best_area is None or area < best_area:
                        best = parent
                        best_area = area
                node = parent
        return best

    def _plot_near_title(self, title: str) -> Locator | None:
        """Plot just under this title, excluding a card that holds another chart.

        The platform title and the message chart share a parent. The donut
        plot does not. The click target is that plot's parent when the parent
        stays on this chart, otherwise the plot itself.
        """
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (visible.count()),
            description=f"PublicInquiriesPage._plot_near_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_box = None
        title_area: float | None = None
        for index in range(min(count, 12)):
            node = visible.nth(index)
            box = self._paintable_box(node)
            if box is None or box["width"] < 8 or box["height"] < 8:
                continue
            area = box["width"] * box["height"]
            if title_area is None or area < title_area:
                title_box = box
                title_area = area
        if title_box is None or title_area is None or title_area > 400 * 80:
            return None
        plots = frame.locator("svg, canvas").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (plots.count()),
            description=f"PublicInquiriesPage._plot_near_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_left = title_box["x"]
        title_right = title_left + title_box["width"]
        title_bottom = title_box["y"] + title_box["height"]
        best: Locator | None = None
        best_key: tuple[float, float] | None = None
        for index in range(min(count, 30)):
            plot = plots.nth(index)
            box = self._paintable_box(plot)
            if box is None or box["width"] < 40 or box["height"] < 40:
                continue
            overlap = min(title_right, box["x"] + box["width"]) - max(title_left, box["x"])
            if overlap < min(title_box["width"], box["width"]) * 0.4:
                continue
            gap = box["y"] - title_bottom
            if gap < -title_box["height"] or gap > 160:
                continue
            key = (abs(gap), box["width"] * box["height"])
            if best_key is None or key < best_key:
                best = plot
                best_key = key
        if best is None:
            return None
        parent = best.locator("xpath=..")
        parent_box = self._paintable_box(parent)
        if (
            parent_box is not None
            and parent_box["width"] >= 40
            and parent_box["height"] >= 40
            and parent_box["width"] <= 900
            and parent_box["height"] <= 700
            and not self._hosts_another_chart(parent, title)
        ):
            return parent
        return best

    def _tight_title_ancestor(self, title: str, chrome: dict | None) -> Locator | None:
        """Smallest ancestor of the title that is one chart and not a title chip.

        The visual class is not required. Walking stops at the first ancestor
        whose text also contains a different chart title.
        """
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage._tight_title_ancestor: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return None
        node = self._first_outside_tooltip(visible)
        best: Locator | None = None
        best_area: float | None = None
        for _ in range(10):
            parent = node.locator("xpath=..")
            if self.retry_with_backoff(lambda _retry_step: (parent.count() == 0), description=f"PublicInquiriesPage._tight_title_ancestor: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                break
            box = self._paintable_box(parent)
            if box is not None and self._covers_report(box, chrome):
                break
            if self._hosts_another_chart(parent, title):
                break
            if (
                box is not None
                and box["width"] >= 160
                and box["height"] >= 80
                and not self._is_title_chip(parent, title)
            ):
                area = box["width"] * box["height"]
                if best_area is None or area < best_area:
                    best = parent
                    best_area = area
            node = parent
        return best

    def _chart_enclosing_title(self, title: str, chrome: dict | None) -> Locator | None:
        """Smallest chart-sized visual whose box contains this title.

        The title sits inside the visual, so a host that starts above the
        title is still the chart. A parent that also contains another chart
        title is skipped. A title chip is smaller than 160×80 and is skipped.
        """
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage._chart_enclosing_title: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return None
        title_node = self._first_outside_tooltip(visible)
        title_box = self.retry_with_backoff(
            lambda _retry_step: (title_node.bounding_box(timeout=500)),
            description=f"PublicInquiriesPage._chart_enclosing_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if title_box is None:
            return None
        hosts = frame.locator(
            "[class*='visualContainer'], [class*='visual-container']"
        ).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._chart_enclosing_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_left = title_box["x"]
        title_top = title_box["y"]
        title_right = title_left + title_box["width"]
        title_bottom = title_top + title_box["height"]
        best: Locator | None = None
        best_area: float | None = None
        for index in range(min(count, 40)):
            host = hosts.nth(index)
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 160 or box["height"] < 80:
                continue
            if box["x"] > title_left + 4 or box["y"] > title_top + 4:
                continue
            if box["x"] + box["width"] < title_right - 4:
                continue
            if box["y"] + box["height"] < title_bottom - 4:
                continue
            if self._hosts_another_chart(host, title):
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        return best

    def _chart_below_title(self, title: str, chrome: dict | None) -> Locator | None:
        """Chart-sized visual just under a detached title, overlapping it on x."""
        frame = self._report_frame()
        visible = frame.get_by_text(title, exact=False).filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage._chart_below_title: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return None
        title_node = self._first_outside_tooltip(visible)
        title_box = self.retry_with_backoff(
            lambda _retry_step: (title_node.bounding_box(timeout=500)),
            description=f"PublicInquiriesPage._chart_below_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if title_box is None:
            return None
        hosts = frame.locator(
            "[class*='visualContainer'], [class*='visual-container']"
        ).filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description=f"PublicInquiriesPage._chart_below_title: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        title_bottom = title_box["y"] + title_box["height"]
        title_left = title_box["x"]
        title_right = title_left + title_box["width"]
        best: Locator | None = None
        best_key: tuple[float, float] | None = None
        for index in range(min(count, 40)):
            host = hosts.nth(index)
            box = self._paintable_box(host)
            if box is None or self._covers_report(box, chrome):
                continue
            if box["width"] < 160 or box["height"] < 80:
                continue
            if self._hosts_another_chart(host, title):
                continue
            overlap = min(title_right, box["x"] + box["width"]) - max(title_left, box["x"])
            if overlap < min(title_box["width"], box["width"]) * 0.5:
                continue
            gap = box["y"] - title_bottom
            if gap < -8 or gap > 80:
                continue
            key = (abs(gap), box["width"] * box["height"])
            if best_key is None or key < best_key:
                best = host
                best_key = key
        return best

    def _paintable_box(self, host: Locator) -> dict | None:
        """Bounding box of a painted node, or None when it cannot be measured."""
        if not self._node_is_paintable(host):
            return None
        box = self.retry_with_backoff(
            lambda _retry_step: (host.bounding_box(timeout=500)),
            description=f"PublicInquiriesPage._paintable_box: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        if box is None or box["width"] < 1 or box["height"] < 1:
            return None
        return box

    def _report_chrome_box(self) -> dict | None:
        """Report iframe body box. Used to reject a host that wraps the page."""
        return self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").bounding_box(timeout=500)),
            description="PublicInquiriesPage._report_chrome_box: read for self._report_frame().locator('body')",
            retry_on=(PlaywrightError,),
        )

    def _covers_report(self, box: dict, chrome: dict | None) -> bool:
        """True when this host is the report chrome rather than one visual.

        A scrolled iframe body is taller than the visual, so a width-and-height
        floor is required. Chart bodies on this report stay under 1200px wide.
        """
        if box["width"] >= 1200 and box["height"] >= 600:
            return True
        if chrome and chrome.get("width") and chrome.get("height"):
            return (
                box["width"] >= chrome["width"] * 0.85
                and box["height"] >= chrome["height"] * 0.7
            )
        return False
