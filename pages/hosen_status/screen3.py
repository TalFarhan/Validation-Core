"""Hosen Status Screen 3 chart readers."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, expect
from core.components.visual_table import VisualTable, target_within_bounds
from core.text import TRIM_TEXT, normalize_text
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.components.visual import VisualContainerOptions, find_visual_container
from pages.hosen_status.helpers import CATEGORY_TITLES, DATE_CELL, HEBREW, PERCENT, percent_token


_NUMBER = re.compile(r"\d")


# Final-score chart on the geographic screen. The full golden sentence stays in the YAML.
_FINAL_SCORE_HINT = "ציון חוסן סופי"


# Screen 3 and Screen 4 placeholder hints. Not part of _FILTER_ROLES, so Screen 1
# chip indexes stay district then subdistrict.
_SCREEN3_FILTERS = (
    ("level_selected", ("בחר רמה", "רמת תחקור", "בחירת רמה", "רמה")),
    ("district", ("בחר מחוז", "בחירת מחוז", "מחוז")),
    ("subdistrict", ("בחר נפה", "בחירת נפה", "נפה", "נפות")),
    ("authority", ("בחר רשות", "בחירת רשות", "רשות")),
)


class HosenStatusScreen3:
    """Hosen Status Screen 3 chart readers."""

    def _screen_3_anchor(self) -> Locator:
        """Geographic page name. The live title is split across paragraphs."""
        return self._page_name_anchor(self._screen_3_title)

    def _screen_3_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the geographic title."""
        if kind != "after_select":
            return False
        self._hide_visible_spinner()
        expect(self._screen_3_anchor().first).to_be_visible(timeout=self.timeout)
        self._wait_for_visuals()
        return False

    def wait_for_screen_3_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 3 is showing."""
        self._screen_3_settle()

    def open_geographic_screen(self, title: str) -> None:
        """Open the geographic screen named by the golden title."""
        self._screen_3_title = title
        self._open_by_title(
            title,
            self._screen_3_anchor(),
            self._screen_3_settle,
            f"Geographic screen control for {title!r} was not visible",
        )

    def select_screen_3_filter(self, slicer_id: str, value: str) -> None:
        """Select one non-null geographic filter, then wait for Screen 3."""
        if slicer_id == "level_selected":
            if self._press_level_button(value):
                return
            raise KeyError(f"Slicer {slicer_id!r} has no button {value!r}.")
        role_names = self._roles_from(_SCREEN3_FILTERS, slicer_id)
        if self._select_smart_filter(role_names, value, settle=self._screen_3_settle):
            return
        trace = getattr(self, "_dropdown_trace", "")
        raise KeyError(
            f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
        )

    def screen_3_section_visible(self, section: str) -> bool:
        """True when that Screen 3 block is on the geographic screen."""
        def _read_attempt_E472(_retry_step):
            if section == "title":
                return ("return", (bool(self._screen_3_title) and self._node_visible(self._screen_3_anchor())))
            if section == "date_range":
                return ("return", (self._date_textbox("תאריך התחלה") is not None
                    and self._date_textbox("תאריך סיום") is not None
                ))
            if section == "filters":
                return ("return", (self._smart_filter_shell_present()))
            if section == "final_resilience_score":
                return ("return", (self._chart_present(_FINAL_SCORE_HINT, exact=False)))
            if section == "categories":
                return ("return", (any(
                    self._chart_present(title, exact=True) for title in CATEGORY_TITLES
                )
                ))
        _read_signal_E472 = self.retry_with_backoff(_read_attempt_E472, description=f"HosenStatusPage.screen_3_section_visible: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,))
        if _read_signal_E472 is not None:
            return _read_signal_E472[1]
        return False

    def _host_has_plot(self, host: Locator) -> bool:
        """True when the marked body is one chart, not the page group.

        A page-level ``vcGroupBody`` is tall enough to pass the marker and its
        center is not the graph, so the context menu has no show-as-table item.
        """
        box = self.retry_with_backoff(
            lambda _retry_step: (host.bounding_box()),
            description=f"HosenStatusPage._host_has_plot: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        if box is None or box["width"] < 200 or box["height"] < 120:
            return False
        if box["height"] > 720 or box["width"] > 1200:
            return False
        if False:  # Keep callback assignments local to the enclosing function.
            count = None
            plots = None
        def _read_attempt_E475(_retry_step):
            nonlocal count, plots
            plots = host.locator("svg, canvas")
            count = min(plots.count(), 8)
        self.retry_with_backoff(_read_attempt_E475, description=f"HosenStatusPage._host_has_plot: read for host={redact_read_error(host)}", retry_on=(PlaywrightError,))
        for index in range(count):
            plot_box = self.retry_with_backoff(
                lambda _retry_step: (plots.nth(index).bounding_box()),
                description=f"HosenStatusPage._host_has_plot: read for host={redact_read_error(host)}",
                retry_on=(PlaywrightError,),
            )
            if plot_box and plot_box["width"] >= 120 and plot_box["height"] >= 80:
                return True
        return False

    def _chart_present(self, phrase: str, *, exact: bool) -> bool:
        """True when the phrase has a graph body. The probe mark is cleared."""
        found = self._chart_host(phrase, exact=exact)
        if found is None:
            return False
        _node, host = found
        self._clear_mark(host, "data-hosen-chart")
        return True

    def _ranked_chart_nodes(self, phrase: str, *, exact: bool) -> list[Locator]:
        """Visible title nodes for one phrase, chart titles before summary labels."""
        frame = self._report_frame()
        nodes = frame.get_by_text(phrase, exact=False)
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 24)),
            description=f"HosenStatusPage._ranked_chart_nodes: read for phrase={redact_read_error(phrase)}, exact={redact_read_error(exact)}",
            retry_on=(PlaywrightError,),
        )
        ranked: list[tuple[int, int, Locator]] = []
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                text = None
            def _read_attempt_E478(_retry_step):
                nonlocal text
                if not node.is_visible():
                    return ("continue", None)
                if (node.get_attribute("role") or "") == "columnheader":
                    return ("continue", None)
                if node.evaluate("el => Boolean(el.closest('svg, canvas'))"):
                    return ("continue", None)
                text = normalize_text(node.inner_text(timeout=500), rules=TRIM_TEXT)
            _read_signal_E478 = self.retry_with_backoff(_read_attempt_E478, description=f"HosenStatusPage._ranked_chart_nodes: read for phrase={redact_read_error(phrase)}, exact={redact_read_error(exact)}", retry_on=(PlaywrightError,))
            if _read_signal_E478 is not None:
                if _read_signal_E478[0] == 'continue':
                    continue
            first_line = text.splitlines()[0].strip() if text else ""
            if exact and first_line != phrase:
                continue
            score = 0
            if "שבועיים" in text:
                score += 10
            if len(text) <= 180:
                score += 4
            if len(text) <= 90:
                score += 2
            box = self.retry_with_backoff(
                lambda _retry_step: (node.bounding_box()),
                description=f"HosenStatusPage._ranked_chart_nodes: read for phrase={redact_read_error(phrase)}, exact={redact_read_error(exact)}",
                retry_on=(PlaywrightError,),
            )
            if box is not None:
                # The chart title sits lower than the same word in a summary strip.
                score += int(box["y"] // 120)
            ranked.append((score, -index, node))
        if exact:
            labeled = frame.locator(f"[aria-label='{phrase}'], [title='{phrase}']")
            extra = self.retry_with_backoff(
                lambda _retry_step: (min(labeled.count(), 4)),
                description=f"HosenStatusPage._ranked_chart_nodes: read for phrase={redact_read_error(phrase)}, exact={redact_read_error(exact)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(extra):
                ranked.append((40, -100 - index, labeled.nth(index)))
        ranked.sort(reverse=True)
        return [node for _score, _order, node in ranked]

    def _title_visual(self, node: Locator) -> Locator | None:
        """Smallest chart-sized ancestor of a title span. Not the page group."""
        frame = self._report_frame()
        return find_visual_container(
            frame,
            anchor=node,
            options=VisualContainerOptions(
                selection="marked",
                max_depth=14,
                min_width=220,
                max_width=1100,
                min_height=140,
                max_height=480,
                plot_min_width=120,
                plot_min_height=80,
                marker_attribute="data-hosen-chart",
                retry=True,
                context=lambda: f"HosenStatusPage._title_visual: read for node={redact_read_error(node)}",
                missing="none",
            ),
            retry_page=self,
        )

    def _chart_host(
        self, phrase: str, *, exact: bool
    ) -> tuple[Locator, Locator] | None:
        """Title node and its graph body. Skips a column header and the title strip."""
        frame = self._report_frame()
        try:
            stale = frame.locator("[data-hosen-chart='active']")
            for _attempt in range(8):
                if stale.count() == 0:
                    break
                self._clear_mark(stale.first, "data-hosen-chart")
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"HosenStatusPage._chart_host: cleanup for phrase={redact_read_error(phrase)}, exact={redact_read_error(exact)}")
        for node in self._ranked_chart_nodes(phrase, exact=exact):
            host = self._mark_visual_host(node, "data-hosen-chart")
            if host is None:
                continue
            if self._host_has_plot(host):
                return node, host
            self._clear_mark(host, "data-hosen-chart")
        return None

    def _chart_title_text(self, node: Locator, phrase: str) -> str:
        """Visible title line that contains ``phrase``."""
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(node.inner_text(timeout=1000), rules=TRIM_TEXT)),
            description=f"HosenStatusPage._chart_title_text: read for node={redact_read_error(node)}, phrase={redact_read_error(phrase)}",
            retry_on=(PlaywrightError,),
        )
        for line in text.splitlines():
            cleaned = line.strip()
            if phrase in cleaned and len(cleaned) <= 160:
                return cleaned
        first = text.split("\n")[0].strip()
        if first and len(first) <= 160:
            return first
        return phrase

    def _sandbox_text(self, host: Locator) -> str:
        """Text of visual sandboxes painted inside this graph body."""
        parts: list[str] = []
        for frame in self.page.frames:
            if frame == self.page.main_frame:
                # The main frame has no containing frame element.
                continue
            if False:  # Keep callback assignments local to the enclosing function.
                inside = None
            def _read_attempt_E485(_retry_step):
                nonlocal inside
                element = frame.frame_element()
                try:
                    inside = host.evaluate("(host, node) => Boolean(node && host.contains(node))", element)
                except PlaywrightError as exc:
                    if (
                        "Unable to adopt element handle from a different document" not in str(exc)
                        or self.page.is_closed() is True
                    ):
                        raise
                    host_element = host.element_handle()
                    owner = host_element.owner_frame()
                    parent = getattr(frame, "parent_frame", None)
                    if owner is None or parent is None or owner == parent:
                        raise
                    # Optional UI: an iframe element in another document cannot be
                    # contained by this host, so it does not contribute to its text.
                    inside = False
            self.retry_with_backoff(_read_attempt_E485, description=f"HosenStatusPage._sandbox_text: read for host={redact_read_error(host)}", retry_on=(PlaywrightError,))
            if not inside:
                continue
            self.retry_with_backoff(
                lambda _retry_step: (parts.append(frame.locator("body").inner_text(timeout=2_000))),
                description=f"HosenStatusPage._sandbox_text: read for host={redact_read_error(host)}",
                retry_on=(PlaywrightError,),
            )
        return " ".join(parts)

    def _legend_near(self, node: Locator) -> str:
        """Geography name painted next to the chart title, before the page text."""
        chunks = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(
                """el => {
                  const chunks = [];
                  let current = el;
                  for (let depth = 0; depth < 6 && current; depth += 1) {
                    chunks.push((current.innerText || '').slice(0, 500));
                    current = current.parentElement;
                  }
                  return chunks;
                }"""
            )),
            description=f"HosenStatusPage._legend_near: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(chunks, list):
            return ""
        for chunk in chunks:
            collapsed = " ".join(normalize_text(chunk, rules=TRIM_TEXT).split())
            if len(collapsed) > 400:
                continue
            match = re.search(r"מחוז\s+\S+|נפת\s+\S+", collapsed)
            if match:
                return match.group(0).strip(" ,.;")
        return ""

    def _legend_from_host(self, host: Locator, title: str) -> str:
        """Short Hebrew line inside the chart host that is not the title or a value."""
        text = self.retry_with_backoff(
            lambda _retry_step: (host.inner_text(timeout=self.timeout) or ""),
            description=f"HosenStatusPage._legend_from_host: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        labels = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(
                """el => {
                  const bits = [];
                  for (const node of el.querySelectorAll('[aria-label], [title]')) {
                    const value = node.getAttribute('aria-label') || node.getAttribute('title') || '';
                    if (value) bits.push(value);
                    if (bits.length >= 40) break;
                  }
                  return bits.join(' ');
                }"""
            ) or ""),
            description=f"HosenStatusPage._legend_from_host: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        collapsed = " ".join(
            normalize_text(f"{text} {labels} {self._sandbox_text(host)}", rules=TRIM_TEXT).split()
        )
        geography = re.search(r"מחוז\s+\S+|נפת\s+\S+", collapsed)
        if geography:
            return geography.group(0).strip(" ,.;")
        skipped = set(CATEGORY_TITLES)
        skipped.update({_FINAL_SCORE_HINT, "מחוז", "נפה", "רשות"})
        candidates: list[str] = []
        for line in text.splitlines():
            plain = normalize_text(line, rules=TRIM_TEXT)
            if not plain or plain in title or title in plain or plain in skipped:
                continue
            if plain.startswith("בחר"):
                continue
            if DATE_CELL.search(plain) or PERCENT.search(plain) or _NUMBER.search(plain):
                continue
            if HEBREW.search(plain) and len(plain) <= 40:
                candidates.append(plain)
        for plain in candidates:
            if plain.startswith(("מחוז", "נפת", "נפה", "רשות")):
                return plain
        return candidates[0] if candidates else ""

    def _map_chart_row(self, raw: dict) -> dict[str, str]:
        """One chart row: the first date cell and the first percent."""
        found_date = ""
        score = ""
        for _header, value in raw.items():
            plain_value = normalize_text(str(value), rules=TRIM_TEXT)
            date_match = DATE_CELL.search(plain_value)
            if date_match and not found_date:
                found_date = date_match.group(0)
            token = percent_token(plain_value)
            if token and not score:
                score = token
        if not found_date:
            return {}
        return {"date": found_date, "score": score}

    def _read_chart(self, phrase: str, *, exact: bool, name: str) -> dict | None:
        """Right-click the graph body and map date/score rows. Legend is read first."""
        nodes = self._ranked_chart_nodes(phrase, exact=exact)
        if not nodes:
            return None
        table = VisualTable(
            self.page,
            self._report_frame(),
            timeout_ms=self.timeout, retry_page=self,
        )
        saw_title = False
        cause = "no in-bounds svg or canvas"
        last_chart: dict | None = None
        for node in nodes[:4]:
            saw_title = True
            host = None
            if phrase == "נרטיב":
                host = self._title_visual(node)
            if host is None:
                host = self._mark_visual_host(node, "data-hosen-chart")
            if host is None or not self._host_has_plot(host):
                if host is not None:
                    self._clear_mark(host, "data-hosen-chart")
                    host = None
                if phrase != "נרטיב":
                    host = self._title_visual(node)
            if host is None:
                continue
            legend = self._legend_from_host(host, phrase) or self._legend_near(node)
            title = self._chart_title_text(node, phrase)
            def _read_attempt_E490(_retry_step):
                node.scroll_into_view_if_needed(timeout=self.timeout)
                host.scroll_into_view_if_needed(timeout=self.timeout)
            self.retry_with_backoff(_read_attempt_E490, description=f"HosenStatusPage._read_chart: read for phrase={redact_read_error(phrase)}, exact={redact_read_error(exact)}", retry_on=(PlaywrightError,))
            try:
                target = self._plot_click_target(host, node)
                raw_rows = table.read_rows(target, name=name, bounds=host)
            finally:
                self._clear_mark(host, "data-hosen-chart")
                self._clear_plot_mark()
            data: list[dict[str, str]] = []
            for raw in raw_rows:
                if not isinstance(raw, dict):
                    continue
                if not legend:
                    legend = self._legend_from_headers(raw)
                mapped = self._map_chart_row(raw)
                if mapped.get("date"):
                    data.append(mapped)
            chart = {"title": title, "legend": legend, "data": data}
            if data or not name.startswith("category_"):
                return chart
            last_chart = chart
        if last_chart is not None:
            return last_chart
        if saw_title:
            raise AssertionError(
                f"{phrase}: right_click_target failed; "
                f"target=chart host; cause={cause}"
            )
        return None

    def _legend_from_headers(self, raw: dict) -> str:
        """Series name exposed as a show-as-table column."""
        for header in raw:
            collapsed = " ".join(normalize_text(str(header), rules=TRIM_TEXT).split())
            match = re.search(r"מחוז\s+\S+|נפת\s+\S+", collapsed)
            if match:
                return match.group(0).strip(" ,.;")
        return ""

    def _read_final_score_chart(self) -> dict:
        """Final resilience chart. Empty only when its title is not on screen."""
        if not self.screen_3_section_visible("final_resilience_score"):
            return {"title": "", "legend": "", "data": []}
        chart = self._read_chart(
            _FINAL_SCORE_HINT, exact=False, name="final_resilience_score"
        )
        if chart is None:
            raise AssertionError(
                "final_resilience_score: right_click_target failed; "
                "target=chart host; cause=title is visible but no in-bounds plot was read"
            )
        return chart

    def _read_category_charts(self) -> list[dict]:
        """Category charts whose titles are already page constants. YAML stays the golden list."""
        charts: list[dict] = []
        for index, title in enumerate(CATEGORY_TITLES):
            chart = self._read_chart(title, exact=True, name=f"category_{index}")
            if chart is None:
                if self._chart_present(title, exact=True):
                    raise AssertionError(
                        f"{title}: right_click_target failed; "
                        "target=chart host; "
                        "cause=title is visible but no in-bounds plot was read"
                    )
                continue
            charts.append({"title": chart["title"], "data": chart["data"]})
        return charts

    def read_screen_3_metrics(self) -> dict:
        """Geographic title, date range, filters, and the chart blocks."""
        start, end = self._read_date_range_labels()
        final = {"title": "", "legend": "", "data": []}
        categories: list[dict] = []
        if self.screen_3_section_visible("final_resilience_score"):
            final = self._read_final_score_chart()
        if self.screen_3_section_visible("categories"):
            categories = self._read_category_charts()
        return {
            "title": self._read_split_title(self._screen_3_title),
            "date_range": {"start": start, "end": end},
            "filters": self._read_filter_map(_SCREEN3_FILTERS),
            "graphs": {
                "final_resilience_score": final,
                "categories": categories,
            },
        }

    def _plot_click_target(self, host: Locator, title_node: Locator) -> Locator:
        """Svg or canvas inside this host, directly under the title.

        A plot outside the host is not a candidate. A taller neighbor in the
        same host is not chosen unless its box overlaps the title by 40px.
        The closest plot below the title wins. The host body is used only
        when it is visible and already contains a plot.
        """
        try:
            host_box = host.bounding_box()
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"chart host has no box; target={host}; cause={exc}"
            ) from exc
        if not target_within_bounds(host_box, host_box):
            raise AssertionError(
                f"chart host has no box; target={host}; cause=box={host_box}"
            )
        title_box = self.retry_with_backoff(
            lambda _retry_step: (title_node.bounding_box()),
            description=f"HosenStatusPage._plot_click_target: read for title_node={redact_read_error(title_node)}",
            retry_on=(PlaywrightError,),
        )
        plots = host.locator("svg, canvas")
        try:
            count = min(plots.count(), 12)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                "chart plot is outside the host or missing; "
                f"target={host}; cause={exc}"
            ) from exc
        best: Locator | None = None
        best_key: tuple[float, float] | None = None
        for index in range(count):
            plot = plots.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E497(_retry_step):
                nonlocal box
                if not plot.is_visible():
                    return ("continue", None)
                box = plot.bounding_box()
            _read_signal_E497 = self.retry_with_backoff(_read_attempt_E497, description=f"HosenStatusPage._plot_click_target: read for title_node={redact_read_error(title_node)}", retry_on=(PlaywrightError,))
            if _read_signal_E497 is not None:
                if _read_signal_E497[0] == 'continue':
                    continue
            if not box or not target_within_bounds(box, host_box):
                continue
            if float(box["width"]) < 120 or float(box["height"]) < 80:
                continue
            if float(box["width"]) > 1200 or float(box["height"]) > 720:
                continue
            if title_box is None:
                continue
            overlap = min(
                float(title_box["x"]) + float(title_box["width"]),
                float(box["x"]) + float(box["width"]),
            ) - max(float(title_box["x"]), float(box["x"]))
            if overlap < 40:
                continue
            dy = float(box["y"]) - (
                float(title_box["y"]) + float(title_box["height"])
            )
            if dy < -30 or dy > 280:
                continue
            key = (dy, -float(box["height"]))
            if best_key is None or key < best_key:
                best = plot
                best_key = key
        if best is not None:
            return best
        host_visible = self.retry_with_backoff(
            lambda _retry_step: (host.is_visible()),
            description=f"HosenStatusPage._plot_click_target: read for title_node={redact_read_error(title_node)}",
            retry_on=(PlaywrightError,),
        )
        if host_visible and self._host_has_plot(host):
            return host
        raise AssertionError(
            "chart plot is outside the host or missing; "
            f"target={host}; cause=no in-bounds svg or canvas"
        )

    def _clear_plot_mark(self) -> None:
        try:
            marked = self._report_frame().locator("[data-hosen-plot='active']")
            if marked.count() == 0:
                return
            self._clear_mark(marked.first, "data-hosen-plot")
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'HosenStatusPage._clear_plot_mark: cleanup for marked')
            return
