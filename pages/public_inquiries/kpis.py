"""KPI and duration widget readers."""

from __future__ import annotations

import re
import time
from playwright.sync_api import Error, Locator, expect
from core.components.kpi import KPI
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from core.components.visual import (
    VISUAL_HOST_ANCESTORS,
    VisualContainerOptions,
    find_visual_container,
)
from core.components.kpi import KPIReadOptions
from core.text import normalize_text, render_bidi_patterns
from pages.public_inquiries.helpers import CELL_TEXT


_DURATION = re.compile(r"\d{2}:\d{2}:\d{2}:\d{2}")


_COUNT_TOKEN = re.compile(r"^\d[\d,]*$")


# Runs in the report iframe. Returns the visible total|open token only when
# two polls see the same numbers. Tooltips and hidden nodes are ignored.
_INQUIRY_SETTLED_JS = render_bidi_patterns("""() => {
    const norm = (value) => (value || "").replace(/[{{bidi:standard}}]/g, "").replace(/\\s+/g, " ").trim();
    const visible = (el) => {
        if (!el || el.getAttribute("aria-hidden") === "true") return false;
        if (el.getAttribute("role") === "tooltip" || (el.closest && el.closest("[role='tooltip']"))) return false;
        const style = window.getComputedStyle(el);
        if (style.display === "none" || style.visibility === "hidden") return false;
        const box = el.getBoundingClientRect();
        return box.width >= 1 && box.height >= 1;
    };
    const metricOf = (el) => {
        const label = norm(el.getAttribute && el.getAttribute("aria-label") || "");
        const labelled = label.match(/(\\d[\\d,]*)\\s*\\.?$/);
        if (labelled) return labelled[1];
        const text = norm(el.innerText || el.textContent || "");
        return /^\\d[\\d,]*$/.test(text) ? text : "";
    };
    const countNear = (aliases) => {
        const labels = Array.from(document.body.querySelectorAll("*")).filter((el) => {
            if (!visible(el) || (el.closest && el.closest("a"))) return false;
            const text = norm(el.innerText || el.textContent || "");
            if (!aliases.some((title) => text.includes(title))) return false;
            return text.length <= 40;
        });
        labels.sort((left, right) => {
            const a = left.getBoundingClientRect();
            const b = right.getBoundingClientRect();
            return (a.width * a.height) - (b.width * b.height);
        });
        const label = labels[0];
        if (!label) return "";
        const box = label.getBoundingClientRect();
        const labelCy = box.y + box.height / 2;
        const labelCx = box.x + box.width / 2;
        let best = "";
        let bestScore = 1e9;
        for (const node of document.body.querySelectorAll("*")) {
            if (!visible(node)) continue;
            const metric = metricOf(node);
            if (!metric) continue;
            const rect = node.getBoundingClientRect();
            const dx = Math.abs((rect.x + rect.width / 2) - labelCx);
            const dy = (rect.y + rect.height / 2) - labelCy;
            if (dx > 160 || dy < -40 || dy > 120) continue;
            const score = Math.abs(dy) + dx;
            if (score < bestScore) {
                bestScore = score;
                best = metric;
            }
        }
        return best;
    };
    const total = countNear(['סה"כ פניות', "סה״כ פניות"]);
    const opened = countNear(["פניות פתוחות"]);
    if (!/\\d/.test(total) || !/\\d/.test(opened)) {
        window.__vcInquiryToken = "";
        return false;
    }
    const token = total + "|" + opened;
    if (window.__vcInquiryToken === token) return true;
    window.__vcInquiryToken = token;
    return false;
}""")


_VISUAL_HOST_SELECTOR = (
    "[class*='visualContainerHost'], [class*='visual-container-host'], "
    "[class*='visualContainer'], [class*='visual-container']"
)


class PublicInquiriesKpis:
    """KPI and duration widget readers."""

    def read_kpi_metrics(self) -> dict:
        """Nested kpi_metrics. Counts and durations stay display strings.

        Inquiry counts are the visible text inside the inquiries widget, read
        after that widget has settled. Each duration widget is read inside its
        own visual. A caption that is not in that visual is omitted.
        """
        self._wait_for_inquiries_widget()
        container = self._inquiries_container()
        result: dict = {}
        for path, measure_id, titles in self._KPI_SPECS:
            value = self._read_kpi_value(container, measure_id, titles)
            if value is None:
                continue
            cursor = result
            for key in path[:-1]:
                cursor = cursor.setdefault(key, {})
            cursor[path[-1]] = value
        for key, titles in self._DURATION_WIDGETS:
            pair = self._read_duration_widget(titles)
            if pair:
                result[key] = pair
        return result

    def _any_kpi_visible(self) -> bool:
        """True when a painted inquiries image or card title is on screen.

        A hidden or tooltip image does not count. The ready check is not an
        iframe-wide match on the first measure image in DOM order.
        """
        frame = self._report_frame()
        images = frame.locator("img[aria-label*='CountTotalTickets']").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (images.count()),
            description='PublicInquiriesPage._any_kpi_visible: read for images',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            if self._node_is_paintable(images.nth(index)):
                return True
        return self._first_visible_title(('סה"כ פניות', "פניות פתוחות")) is not None

    def _read_duration_widget(self, titles: tuple[str, ...]) -> dict:
        """Average and maximum durations inside one metric-bar widget.

        The value is the DD:HH:MM:SS that follows each caption. A caption with
        no following duration is omitted. An absent title returns {}.
        """
        title = self._first_visible_title(titles)
        if title is None:
            return {}
        frame = self._report_frame()
        self.retry_with_backoff(
            lambda _retry_step: (expect(
                self._first_outside_tooltip(
                    frame.get_by_text(title, exact=False).filter(visible=True)
                )
            ).to_be_visible(timeout=self.timeout)),
            description=f"PublicInquiriesPage._read_duration_widget: read for titles={redact_read_error(titles)}",
            retry_on=(PlaywrightError, AssertionError,),
        )
        window = self._duration_window(self._duration_source_text(title, titles), title, titles)
        found: dict[str, str] = {}
        for key, caption in self._DURATION_CAPTIONS:
            # Do not treat a longer label such as "ממוצע פניות" as this caption.
            located = re.search(re.escape(caption) + r"(?![\u0590-\u05FF])", window)
            if located is None:
                continue
            duration = _DURATION.search(window, located.end())
            if duration is None:
                continue
            found[key] = duration.group(0)
        return found

    def _duration_source_text(self, title: str, titles: tuple[str, ...]) -> str:
        """Text that contains this widget's durations.

        The smallest visual host is sometimes only the title. The durations
        then sit in the report body immediately after that title.
        """
        try:
            container = self._visual_container(title)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # When the title has no visual host, the report body contains the same duration.
            hosted = ""
        else:
            hosted = self.retry_with_backoff(
                lambda _retry_step: normalize_text(container.inner_text(timeout=self.timeout), rules=CELL_TEXT),
                description=f"PublicInquiriesPage._duration_source_text: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
        if _DURATION.search(self._duration_window(hosted, title, titles)):
            return hosted
        return self.retry_with_backoff(
            lambda _retry_step: (normalize_text(self._report_frame().locator("body").inner_text(timeout=self.timeout), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._duration_source_text: read for title={redact_read_error(title)}, titles={redact_read_error(titles)}",
            retry_on=(PlaywrightError,),
        )

    def _duration_window(self, text: str, title: str, titles: tuple[str, ...]) -> str:
        """Slice from this title to the other duration widget, if that title follows."""
        collapsed = re.sub(r"\s+", " ", text or "")
        start = 0
        title_at = collapsed.find(title)
        if title_at >= 0:
            start = title_at + len(title)
        end = len(collapsed)
        for _block, other_titles in self._DURATION_WIDGETS:
            for other in other_titles:
                if other in titles:
                    continue
                other_at = collapsed.find(other, start)
                if other_at >= 0:
                    end = min(end, other_at)
        return collapsed[start:end]

    def _wait_for_inquiries_widget(self) -> None:
        """Wait until the inquiries widget has finished painting its visible counts.

        A visible spinner inside the widget must be hidden. The visible total
        and open counts must then be unchanged on two successive reads.
        """
        frame = self._report_frame()
        expect(
            self._first_outside_tooltip(
                frame.get_by_text("פניות פתוחות", exact=False).filter(visible=True)
            )
        ).to_be_visible(timeout=self.timeout)
        container = self.retry_with_backoff(
            lambda _retry_step: (self._inquiries_container()),
            description='PublicInquiriesPage._wait_for_inquiries_widget: read for _wait_for_inquiries_widget',
            retry_on=(PlaywrightError,),
        )
        if container is not None:
            spinner = container.locator("[class*='spinner'], [aria-busy='true']").filter(
                visible=True
            )
            if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description='PublicInquiriesPage._wait_for_inquiries_widget: read for spinner', retry_on=(PlaywrightError, AssertionError,)):
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        self._expect_inquiry_counts_settled()

    def _expect_inquiry_counts_settled(self) -> None:
        """Poll the iframe body until two reads of the visible counts match.

        ``FrameLocator`` has no ``evaluate`` or ``wait_for_function``. The token
        reset and the settle script both run on the report body.
        """
        self._poll_body_script(
            "() => { window.__vcInquiryToken = ''; }",
            _INQUIRY_SETTLED_JS,
            "Inquiries widget counts did not settle",
        )

    def _poll_body_script(self, reset_js: str, script: str, failure: str) -> None:
        """Evaluate a script on the iframe body until it returns true.

        The report frame is a FrameLocator, so this does not call evaluate or
        wait_for_function on that object. This Playwright build has no
        expect.poll. The script's true result is the ready signal. The short
        pause only paces those reads.
        """
        body = self._report_frame().locator("body")
        try:
            body.evaluate(reset_js)
        except Error as exc:
            raise AssertionError("Report frame is not available") from exc
        deadline = time.monotonic() + (self.timeout / 1000)
        while True:
            if self.retry_with_backoff(lambda _retry_step: (body.evaluate(script)), description=f"PublicInquiriesPage._poll_body_script: read for reset_js={redact_read_error(reset_js)}, script={redact_read_error(script)}", retry_on=(PlaywrightError,)):
                return
            if time.monotonic() >= deadline:
                raise AssertionError(failure)
            time.sleep(0.25)

    def _node_is_paintable(self, node: Locator) -> bool:
        """True when the node is on screen and not inside a tooltip.

        An ``aria-hidden`` node, a tooltip, and an empty box are not values.
        """
        if False:  # Keep callback assignments local to the enclosing function.
            hidden = None
        def _read_attempt_N018(_retry_step):
            nonlocal hidden
            if node.get_attribute("aria-hidden") == "true":
                return ("return", (False))
            box = node.bounding_box(timeout=300)
            if box is None or box["width"] < 1 or box["height"] < 1:
                return ("return", (False))
            hidden = node.evaluate(
                """el => {
                    if (el.closest("[role='tooltip']")) return true;
                    const style = window.getComputedStyle(el);
                    return style.display === "none" || style.visibility === "hidden";
                }"""
            )
        _read_signal_N018 = self.retry_with_backoff(_read_attempt_N018, description=f"PublicInquiriesPage._node_is_paintable: read for node={redact_read_error(node)}", retry_on=(PlaywrightError,))
        if _read_signal_N018 is not None:
            return _read_signal_N018[1]
        return not hidden

    def _first_outside_tooltip(self, locator: Locator) -> Locator:
        """First visible match that is not inside a tooltip."""
        count = self.retry_with_backoff(
            lambda _retry_step: (min(locator.count(), 20)),
            description=f"PublicInquiriesPage._first_outside_tooltip: read for locator={redact_read_error(locator)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = locator.nth(index)
            if self._node_is_paintable(node):
                return node
        return locator.first

    def _inquiries_container(self) -> Locator:
        """Smallest visual host that contains the total and open inquiry cards."""
        frame = self._report_frame()
        hosts = (
            frame.locator(_VISUAL_HOST_SELECTOR)
            .filter(has_text="פניות פתוחות")
            .filter(visible=True)
        )
        best: Locator | None = None
        best_area: float | None = None
        count = self.retry_with_backoff(
            lambda _retry_step: (hosts.count()),
            description='PublicInquiriesPage._inquiries_container: read for hosts',
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 40)):
            host = hosts.nth(index)
            if not self._node_is_paintable(host):
                continue
            text, box = self.retry_with_backoff(lambda _retry_step: ((normalize_text(host.inner_text(timeout=500), rules=CELL_TEXT)), (host.bounding_box(timeout=500))), description='PublicInquiriesPage._inquiries_container: read for host', retry_on=(PlaywrightError,))
            if not self._contains_inquiry_pair(text):
                continue
            if box is None or box["width"] < 40 or box["height"] < 40:
                continue
            area = box["width"] * box["height"]
            if best_area is None or area < best_area:
                best = host
                best_area = area
        if best is not None:
            return best
        for role in ("heading", "group"):
            named = frame.get_by_role(role, name="פניות", exact=True).filter(visible=True)
            def _read_attempt_N022(_retry_step):
                nonlocal box, host, text
                if named.count() == 0:
                    return ("continue", None)
                title_node = self._first_outside_tooltip(named)
                if not self._node_is_paintable(title_node):
                    return ("continue", None)
                host = self._ancestor_visual_host(title_node)
                if not self._node_is_paintable(host):
                    return ("continue", None)
                text = normalize_text(host.inner_text(timeout=500), rules=CELL_TEXT)
                box = host.bounding_box(timeout=500)
            _read_signal_N022 = self.retry_with_backoff(_read_attempt_N022, description='PublicInquiriesPage._inquiries_container: read for named', retry_on=(PlaywrightError,))
            if _read_signal_N022 is not None:
                if _read_signal_N022[0] == 'continue':
                    continue
            if not self._contains_inquiry_pair(text):
                continue
            if box is None or box["width"] < 40 or box["height"] < 40:
                continue
            return host
        raise AssertionError("Inquiries widget has no visual container")

    def _contains_inquiry_pair(self, text: str) -> bool:
        """True when this host shows both the total-requests and open-requests cards."""
        has_total = 'סה"כ פניות' in text or "סה״כ פניות" in text
        return has_total and "פניות פתוחות" in text

    def _ancestor_visual_host(self, title_node: Locator) -> Locator:
        """Visual container that wraps this title node."""
        return find_visual_container(
            None,
            anchor=title_node,
            options=VisualContainerOptions(
                ancestor_paths=VISUAL_HOST_ANCESTORS,
                retry=True,
                context=lambda: f"PublicInquiriesPage._ancestor_visual_host: read for title_node={redact_read_error(title_node)}",
                missing="anchor",
            ),
            retry_page=self,
        )

    def _read_kpi_value(
        self, container: Locator, measure_id: str, titles: tuple[str, ...]
    ) -> str | None:
        """Visible display text for one inquiry card inside the inquiries widget."""
        return KPI(self.page, None, timeout_ms=self.timeout).read(
            container=container,
            options=KPIReadOptions(
                source="text_with_image",
                retry_page=self,
                context=lambda step: f"PublicInquiriesPage._read_kpi_value: read for measure_id={redact_read_error(measure_id)}, titles={redact_read_error(titles)}",
                read_visible=lambda node: self._visible_card_count(node, titles),
                read_image=lambda node: self._visible_measure_text(node, measure_id),
            ),
        )

    def _visible_card_count(self, container: Locator, titles: tuple[str, ...]) -> str | None:
        """Number painted for this card, taken from visible text in the widget."""
        runs = self._visible_svg_runs(container)
        found = self._count_after_title(runs, titles) if runs else None
        if found:
            return found
        body = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(container.inner_text(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._visible_card_count: read for titles={redact_read_error(titles)}",
            retry_on=(PlaywrightError,),
        )
        lines = [line.strip() for line in re.split(r"[\r\n]+", body) if line.strip()]
        return self._count_after_title(lines, titles)

    def _visible_svg_runs(self, container: Locator) -> list[str]:
        """Visible SVG text runs inside the widget, in document order."""
        runs: list[str] = []
        nodes = container.locator("svg text").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (nodes.count()),
            description=f"PublicInquiriesPage._visible_svg_runs: read for container={redact_read_error(container)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 40)):
            node = nodes.nth(index)
            if not self._node_is_paintable(node):
                continue
            raw = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(node.text_content(timeout=300) or "", rules=CELL_TEXT)),
                description=f"PublicInquiriesPage._visible_svg_runs: read for container={redact_read_error(container)}",
                retry_on=(PlaywrightError,),
            )
            compact = raw.replace("\u00a0", "").replace("\u202f", "").strip()
            if compact:
                runs.append(compact)
        return runs

    def _count_after_title(self, runs: list[str], titles: tuple[str, ...]) -> str | None:
        """First grouped integer after this card title and before the next card."""
        others = [
            title
            for _path, _measure, card_titles in self._KPI_SPECS
            for title in card_titles
            if title not in titles
        ]
        for index, run in enumerate(runs):
            matched = next((title for title in titles if title in run), None)
            if matched is None:
                continue
            parts = [run.split(matched, 1)[1]]
            for later in runs[index + 1 :]:
                if any(other in later for other in others):
                    break
                parts.append(later)
            for part in parts:
                match = re.search(r"\d[\d,]*", part.replace(" ", ""))
                if match and _COUNT_TOKEN.fullmatch(match.group(0)):
                    return match.group(0)
        return None

    def _visible_measure_text(self, container: Locator, measure_id: str) -> str | None:
        """Trailing count on a visible measure image inside the widget."""
        images = container.locator(f"img[aria-label*='{measure_id}']").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (images.count()),
            description=f"PublicInquiriesPage._visible_measure_text: read for measure_id={redact_read_error(measure_id)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            image = images.nth(index)
            if not self._node_is_paintable(image):
                continue
            label = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(image.get_attribute("aria-label") or "", rules=CELL_TEXT)),
                description=f"PublicInquiriesPage._visible_measure_text: read for measure_id={redact_read_error(measure_id)}",
                retry_on=(PlaywrightError,),
            )
            match = re.search(r"(\d[\d,]*)\s*\.?$", label)
            if match:
                return match.group(1)
        return None
