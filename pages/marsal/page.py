"""Marsal report page. Portal chrome stays on ReportShell."""

from __future__ import annotations

import re
import time

from playwright.sync_api import Locator, Page, expect

from config.settings import settings
from core.components.chart import Chart
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.components.visual_table import VisualTable
from core.portal.page import ReportShell
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from core.portal.page import ESCAPE_OVERLAY
from core.components.input import InputOptions, fill_input
from core.components.visual import TEST_ID_VISUAL_ANCESTORS, VisualContainerOptions, find_visual_container
from core.components.kpi import KPIReadOptions
from core.text import TRIM_DOUBLE_QUOTED_TEXT, TRIM_TEXT, normalize_text, render_bidi_patterns, text_normalizer

_ANCHOR = "העוגן לא נמצא ולכן הבלוק לא נבדק"
_MEASURES = ("value", "total", "percentage")
_ECHO = ("id", "title", "label", "chart_type", "type", "theme")
_SKIP_WALK = {"title", "direction", "theme", "table_columns", "chart_type", "type"}
_NUMBER = re.compile(r"-?\d[\d,.\u00a0\u202f]*\d%?|-?\d%?")


def node_text(node, timeout: int) -> str:
    """Read element text. SVG nodes reject inner_text and use text_content."""
    try:
        return node.inner_text(timeout=timeout) or ""
    except PlaywrightError as exc:
        if "Node is not an HTMLElement" not in str(exc):
            raise
        text = node.text_content(timeout=timeout)
        if text is None:
            raise ReadError(
                "MarsalPage text read failed: SVG text content is missing"
            ) from exc
        return text
_DATE_VALUE = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")
_ROW_JS = render_bidi_patterns("""(root, needle) => {
    const marks = /[{{bidi:standard}}]/g;
    const canon = (value) => (value || "")
        .replace(marks, "")
        .replace(/\\u05f4/g, '"')
        .replace(/״/g, '"')
        .trim();
    const want = canon(needle);
    if (!want || !root) return "";
    let best = "";
    const nodes = root.querySelectorAll("*");
    for (const el of nodes) {
        const text = canon(el.innerText || "");
        if (!text.includes(want) || !/\\d/.test(text)) continue;
        const rect = el.getBoundingClientRect();
        if (rect.width < 4 || rect.height < 4) continue;
        if (!best || text.length < best.length) best = text;
    }
    return best;
}""")
_ROW_PAIR_JS = render_bidi_patterns("""(root, needle) => {
    const marks = /[{{bidi:standard}}]/g;
    const canon = (value) => (value || "")
        .replace(marks, "")
        .replace(/\\u05f4/g, '"')
        .replace(/״/g, '"')
        .replace(/\\s+/g, " ")
        .trim();
    const dedupe = (value) => {
        const text = canon(value);
        if (text.length >= 2 && text.length % 2 === 0) {
            const half = text.length / 2;
            if (text.slice(0, half) === text.slice(half)) return text.slice(0, half);
        }
        return text;
    };
    const labelOf = (el) => {
        const aria = dedupe(el.getAttribute("aria-label") || "");
        if (aria) return aria;
        const title = el.querySelector(":scope > title");
        if (title) return dedupe(title.textContent || "");
        if (el.childElementCount === 0) return dedupe(el.textContent || "");
        return "";
    };
    const want = canon(needle);
    if (!want || !root) return "";
    for (const el of root.querySelectorAll("[aria-label]")) {
        const aria = canon(el.getAttribute("aria-label") || "");
        if (!aria.includes(want)) continue;
        const nums = aria.match(/-?\\d[\\d,.]*/g) || [];
        const value = [...nums].reverse().find((item) => item !== want);
        if (value) return want + " " + value;
    }
    const visible = (el) => {
        const rect = el.getBoundingClientRect();
        return rect.width >= 2 && rect.height >= 2;
    };
    const nodes = root.querySelectorAll("text, title, rect, tspan, span, div");
    let label = null;
    for (const el of nodes) {
        if (!visible(el) && el.tagName !== "TITLE") continue;
        const text = labelOf(el);
        if (text === want || text.includes(want)) {
            label = el.tagName === "TITLE" ? el.parentElement : el;
            if (text === want) break;
        }
    }
    if (!label) return "";
    const labelText = labelOf(label) || want;
    if (/\\d/.test(labelText) && labelText !== want && !/^-?\\d/.test(want)) {
        return labelText;
    }
    const hashNumber = (aria) => {
        const text = canon(aria || "");
        if (!text.startsWith("#")) return "";
        const pct = text.match(/-?\\d[\\d,.]*\\s*%/);
        if (pct) return pct[0].replace(/\\s+/g, "");
        const nums = text.match(/-?\\d[\\d,.]*/g) || [];
        return nums.length === 1 ? nums[0] : "";
    };
    const decorative = (aria) =>
        !aria ||
        aria.startsWith("#") ||
        /^\\d/.test(aria) ||
        /פריטים/.test(aria) ||
        /סימניה/.test(aria) ||
        aria === "תמונה";
    if (!/^-?\\d/.test(want)) {
        const labeled = Array.from(root.querySelectorAll("[aria-label]"));
        const labelIndex = labeled.findIndex(
            (el) => canon(el.getAttribute("aria-label") || "") === want
        );
        if (labelIndex >= 0) {
            const parts = [];
            for (let i = labelIndex + 1; i < labeled.length; i++) {
                const aria = canon(labeled[i].getAttribute("aria-label") || "");
                const hashed = hashNumber(aria);
                if (hashed) {
                    parts.push(hashed);
                    continue;
                }
                if (aria && aria !== want && !decorative(aria)) break;
            }
            if (parts.length) return want + " " + parts.join(" ");
        }
    }
    // A stacked icon card paints the number above the label. The ancestor
    // leftover walk never inspects this root, and the 36px Y gate drops it.
    const rootText = canon(root.innerText || "");
    if (rootText.includes(want)) {
        const rootNums = rootText
            .split(want)
            .join(" ")
            .replace(/\\d+\\s*פריטים/g, " ")
            .match(/-?\\d[\\d,.]*/g) || [];
        if (rootNums.length === 1) return want + " " + rootNums[0];
    }
    const labelBox = label.getBoundingClientRect();
    const labelMid = labelBox.y + labelBox.height / 2;
    const numeric = (el) => {
        const text = labelOf(el);
        if (/^-?\\d[\\d,.\\u00a0\\u202f]*%?$/.test(text) && text !== want) return text;
        const aria = canon(el.getAttribute("aria-label") || "");
        if (aria.startsWith("#") && aria !== want) {
            const nums = aria.match(/-?\\d[\\d,.]*/g) || [];
            if (nums.length === 1) return nums[0];
        }
        return "";
    };
    let host = label.parentElement;
    for (let depth = 0; depth < 5 && host && host !== root; depth++) {
        const hostText = canon(host.innerText || "");
        if (hostText.includes(want)) {
            const leftover = hostText
                .split(want)
                .join(" ")
                .replace(/\\d+\\s*פריטים/g, " ");
            const hostNums = leftover.match(/-?\\d[\\d,.]*/g) || [];
            if (hostNums.length === 1) return want + " " + hostNums[0];
        }
        const local = [];
        for (const el of host.querySelectorAll("[aria-label], rect, text, tspan")) {
            if (el === label) continue;
            const box = el.getBoundingClientRect();
            const aria = canon(el.getAttribute("aria-label") || "");
            if (!aria.startsWith("#") && box.height < 2 && box.width < 2) continue;
            const text = numeric(el);
            if (text) local.push(text);
        }
        if (local.length === 1) {
            let match = null;
            for (const el of host.querySelectorAll("[aria-label], rect, text, tspan")) {
                if (numeric(el) === local[0]) match = el;
            }
            if (match) {
                const box = match.getBoundingClientRect();
                const gap = Math.abs((box.y + box.height / 2) - labelMid);
                // Adjacent bars sit about 25px apart. Keep the pair on this row.
                if (gap <= 18) return want + " " + local[0];
            }
        }
        host = host.parentElement;
    }
    let best = "";
    let bestGap = 1e9;
    const labelMidX = labelBox.x + labelBox.width / 2;
    for (const el of root.querySelectorAll("[aria-label], rect, text, tspan")) {
        if (el === label) continue;
        const rect = el.getBoundingClientRect();
        const aria = canon(el.getAttribute("aria-label") || "");
        if (!aria.startsWith("#") && rect.height < 2 && rect.width < 2) continue;
        const text = numeric(el);
        if (!text) continue;
        const dy = Math.abs((rect.y + rect.height / 2) - labelMid);
        // Adjacent bars sit about 25px apart. Keep the pair on this row.
        if (dy > 18) continue;
        const dx = (rect.x + rect.width / 2) - labelMidX;
        const gap = Math.hypot(dx, dy);
        if (gap < bestGap) {
            bestGap = gap;
            best = text;
        }
    }
    if (!best) return labelText;
    return want + " " + best;
}""")
_CHART_IMAGE_JS = """el => {
    const host = el.closest("[class*='visualContainer']");
    if (!host) return false;
    const chart = host.querySelector("svg") !== null;
    const combo = host.querySelector("[role='combobox']") !== null;
    return chart && !combo;
}"""
_FILTER_POLL_MS = 200
_LOGO_WIDTH_JS = """el => {
    const width = () => el.naturalWidth || 0;
    if (width() > 0 || el.complete) return width();
    return new Promise((resolve) => {
        const finish = () => resolve(width());
        el.addEventListener("load", finish, { once: true });
        el.addEventListener("error", finish, { once: true });
    });
}"""


def _same_frame(left, right) -> bool:
    """True when both wrappers point at one Playwright frame."""
    if left is right:
        return True
    left_impl = getattr(left, "_impl_obj", None)
    right_impl = getattr(right, "_impl_obj", None)
    return left_impl is not None and left_impl is right_impl


class _Omit:
    """Marker: the anchor was not on screen, so the key stays out of the reading."""


OMIT = _Omit()


def _anchor(path: str) -> AssertionError:
    return AssertionError(f"{path}: {_ANCHOR}")


class MarsalPage(ReportShell):
    DASHBOARD_SEARCH_TERM = 'מרס"ל'

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.PORTAL_CATALOG_URL
        self._filter_lookup_error: BaseException | None = None
    def _report_ready_locator(self):
        return self._iframe_phrase_locator(self.DASHBOARD_SEARCH_TERM)

    def _quote_variants(self, text: str) -> list[str]:
        """ASCII quotes and Hebrew gershayim, generated from the argument."""
        raw = "" if text is None else str(text)
        gershayim = "\u05f4"
        forms = [raw, raw.replace('"', gershayim), raw.replace(gershayim, '"')]
        seen: list[str] = []
        for item in forms:
            if item and item not in seen:
                seen.append(item)
        return seen

    def wait_for_dashboard_idle(self) -> None:
        """Hide a visible spinner, then require the report ready locator."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        # Optional UI: Spinner may be absent; tolerate only absence and fail if it remains visible.
        # The report may finish loading before this check; a zero count confirms absence.
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MarsalPage.wait_for_dashboard_idle: read for spinner: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)

    def _filter_deadline(self) -> float:
        """Monotonic deadline for one filter lookup, in seconds."""
        return time.monotonic() + (self.timeout / 1000)

    def _pause_until(self, deadline: float) -> bool:
        """Sleep a short poll slice. Return False when the deadline has passed."""
        remaining_ms = int((deadline - time.monotonic()) * 1000)
        if remaining_ms <= 0:
            return False
        self.page.wait_for_timeout(min(_FILTER_POLL_MS, remaining_ms))
        return time.monotonic() < deadline

    def _filter_dropdown_name(self, caption: str, *, deadline: float | None = None) -> str:
        """Accessible name of the dropdown owned by a ``span.textRun`` caption.

        The caption is a ``span.textRun``. The returned string is the dropdown
        ``aria-label`` that ``Slicer`` already matches on the combobox and the listbox.
        The walk repeats until that name is found or the page timeout ends.
        """
        end = self._filter_deadline() if deadline is None else deadline
        while True:
            live = self._lookup_filter_dropdown_once(caption)
            if live:
                self._filter_lookup_error = None
                return live
            if not self._pause_until(end):
                if self._filter_lookup_error is None:
                    self._filter_lookup_error = RuntimeError(
                        "filter dropdown name stayed empty"
                    )
                return ""

    def _lookup_filter_dropdown_once(self, caption: str) -> str:
        """One caption-to-dropdown pass. An empty result keeps the last miss."""
        miss: BaseException = RuntimeError("filter caption was not visible")
        script = """(node) => {
            const sel = "div.slicer-dropdown-menu[role='combobox'][data-testid='slicer-dropdown']";
            const visible = (el) => {
                const style = window.getComputedStyle(el);
                if (!style || style.visibility === 'hidden' || style.display === 'none') {
                    return false;
                }
                const rect = el.getBoundingClientRect();
                return rect.width > 0 && rect.height > 0;
            };
            let current = node.parentElement;
            while (current) {
                const drops = Array.from(current.querySelectorAll(sel)).filter((el) => {
                    if ((el.getAttribute('aria-label') || '') === 'SlicerDate') {
                        return false;
                    }
                    return visible(el);
                });
                if (drops.length === 1) {
                    return drops[0].getAttribute('aria-label') || '';
                }
                if (drops.length > 1) {
                    return null;
                }
                current = current.parentElement;
            }
            return null;
        }"""
        for frame in self.page.frames:
            for variant in self._quote_variants(caption):
                if False:  # Keep callback assignments local to the enclosing function.
                    count = None
                    spans = None
                def _read_attempt_E606(_retry_step):
                    nonlocal count, spans
                    spans = frame.locator("span.textRun").get_by_text(variant, exact=True)
                    count = spans.count()
                self.retry_with_backoff(_read_attempt_E606, description=f"MarsalPage._lookup_filter_dropdown_once: read for caption={redact_read_error(caption)}", retry_on=(PlaywrightError,))
                for index in range(count):
                    span = spans.nth(index)
                    if False:  # Keep callback assignments local to the enclosing function.
                        text = None
                    def _read_attempt_E607(_retry_step):
                        nonlocal text
                        if not span.is_visible():
                            return ("continue", None)
                        text = normalize_text(span.inner_text(timeout=1000), rules=TRIM_TEXT)
                    _read_signal_E607 = self.retry_with_backoff(_read_attempt_E607, description=f"MarsalPage._lookup_filter_dropdown_once: read for caption={redact_read_error(caption)}", retry_on=(PlaywrightError,))
                    if _read_signal_E607 is not None:
                        if _read_signal_E607[0] == 'continue':
                            continue
                    if normalize_text(text, rules=TRIM_DOUBLE_QUOTED_TEXT) != normalize_text(variant, rules=TRIM_DOUBLE_QUOTED_TEXT):
                        continue
                    found = self.retry_with_backoff(
                        lambda _retry_step: (span.evaluate(script)),
                        description=f"MarsalPage._lookup_filter_dropdown_once: read for caption={redact_read_error(caption)}",
                        retry_on=(PlaywrightError,),
                    )
                    if not found:
                        miss = RuntimeError(
                            "filter dropdown was not paired with the caption"
                        )
                        continue
                    live = normalize_text(found, rules=TRIM_TEXT)
                    if live:
                        self._filter_lookup_error = None
                        return live
        self._filter_lookup_error = miss
        return ""

    def _wait_for_filter_ready(self, slicer_id: str, label: str) -> None:
        """Wait until ``label`` has a visible, pairable dropdown.

        Dashboard idle still means the spinner is gone and the report title
        is visible. It does not mean this filter has settled.
        """
        path = f"dashboard.right_sidebar.filters[{slicer_id}]"
        deadline = self._filter_deadline()
        live = self._filter_dropdown_name(label, deadline=deadline)
        if live:
            return
        cause = getattr(self, "_filter_lookup_error", None)
        error = _anchor(path)
        if isinstance(cause, BaseException):
            raise error from cause
        raise error

    def _slicer_for(self, slicer_id: str, role_name: str) -> Slicer:
        def settle(kind: str = "after_select", **_kwargs) -> bool:
            if kind == "after_select":
                self.wait_for_dashboard_idle()
            return False

        path = f"dashboard.right_sidebar.filters[{slicer_id}]"
        deadline = self._filter_deadline()
        live_name = ""
        while True:
            live_name = self._filter_dropdown_name(role_name, deadline=deadline)
            if live_name:
                break
            if not self._pause_until(deadline):
                cause = getattr(self, "_filter_lookup_error", None)
                error = _anchor(path)
                if isinstance(cause, BaseException):
                    raise error from cause
                raise error
        return Slicer(
            page=self.page,
            frame=self._frame_for_role("combobox", live_name),
            definitions=(
                SlicerDefinition(id=slicer_id, role_name=live_name, kind="dropdown"),
            ),
            settle=settle,
            timeout_ms=self.timeout, retry_page=self,
        )

    def _select_filter_value(self, slicer: Slicer, slicer_id: str, selected: str) -> None:
        """Open the dropdown through Slicer and retry once if the option list misses."""
        self.page.mouse.move(8, 8, steps=6)
        try:
            slicer.select(slicer_id, selected)
            return
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MarsalPage._select_filter_value: read for slicer_id={redact_read_error(slicer_id)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        slicer.select(slicer_id, selected)

    def _combobox_name_for_caption(self, caption: str) -> str:
        """Accessible name of the dropdown on the same row as ``caption``.

        The Hebrew caption is a text visual. The combobox and its listbox
        share a field id, which is the name ``Slicer`` already matches.
        """
        for frame in self.page.frames:
            titles = self._caption_boxes(frame, caption)
            if not titles:
                continue
            if False:  # Keep callback assignments local to the enclosing function.
                combos = None
                count = None
            def _read_attempt_E610(_retry_step):
                nonlocal combos, count
                combos = frame.get_by_role("combobox")
                count = combos.count()
            self.retry_with_backoff(_read_attempt_E610, description=f"MarsalPage._combobox_name_for_caption: read for caption={redact_read_error(caption)}", retry_on=(PlaywrightError,))
            for title_box in titles:
                combo = self._row_combobox(combos, count, title_box)
                if combo is None:
                    continue
                live = self.retry_with_backoff(
                    lambda _retry_step: (normalize_text(combo.get_attribute("aria-label") or "", rules=TRIM_TEXT)),
                    description=f"MarsalPage._combobox_name_for_caption: read for caption={redact_read_error(caption)}",
                    retry_on=(PlaywrightError,),
                )
                if live:
                    return live
        return ""

    def _frame_for_role(self, role: str, name: str):
        """Report iframe, or the nested iframe that actually hosts the control."""
        report = self._report_frame()
        found = self._role_frame(report, role, name)
        if found is not None:
            return found
        return report

    def _role_frame(self, report, role: str, name: str):
        if False:  # Keep callback assignments local to the enclosing function.
            hit = None
        def _read_attempt_E612(_retry_step):
            nonlocal hit
            hit = report.get_by_role(role, name=name, exact=True)
            if hit.count() > 0 and hit.first.is_visible():
                return ("return", (report))
        _read_signal_E612 = self.retry_with_backoff(_read_attempt_E612, description=f"MarsalPage._role_frame: read for role={redact_read_error(role)}, name={redact_read_error(name)}", retry_on=(PlaywrightError,))
        if _read_signal_E612 is not None:
            return _read_signal_E612[1]
        for frame in self.page.frames:
            def _read_attempt_E613(_retry_step):
                nonlocal hit
                hit = frame.get_by_role(role, name=name, exact=True)
                if hit.count() == 0 or not hit.first.is_visible():
                    return ("continue", None)
                element = frame.frame_element()
                element.evaluate(
                    "node => node.setAttribute('data-marsal-frame', '1')"
                )
                return ("return", (report.frame_locator("iframe[data-marsal-frame='1']")))
            _read_signal_E613 = self.retry_with_backoff(_read_attempt_E613, description=f"MarsalPage._role_frame: read for role={redact_read_error(role)}, name={redact_read_error(name)}", retry_on=(PlaywrightError,))
            if _read_signal_E613 is not None:
                if _read_signal_E613[0] == 'return':
                    return _read_signal_E613[1]
                elif _read_signal_E613[0] == 'continue':
                    continue
        return None

    def _caption_boxes(self, frame, name: str) -> list[dict]:
        """Boxes of text visuals whose own text is ``name``."""
        boxes: list[dict] = []
        for variant in self._quote_variants(name):
            if False:  # Keep callback assignments local to the enclosing function.
                count = None
                titles = None
            def _read_attempt_E614(_retry_step):
                nonlocal count, titles
                titles = frame.locator(".visual-textbox").get_by_text(variant, exact=True)
                count = min(titles.count(), 6)
            self.retry_with_backoff(_read_attempt_E614, description=f"MarsalPage._caption_boxes: read for name={redact_read_error(name)}", retry_on=(PlaywrightError,))
            for index in range(count):
                title = titles.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                def _read_attempt_E615(_retry_step):
                    nonlocal box
                    if not title.is_visible():
                        return ("continue", None)
                    box = title.bounding_box()
                _read_signal_E615 = self.retry_with_backoff(_read_attempt_E615, description=f"MarsalPage._caption_boxes: read for name={redact_read_error(name)}", retry_on=(PlaywrightError,))
                if _read_signal_E615 is not None:
                    if _read_signal_E615[0] == 'continue':
                        continue
                if box is not None:
                    boxes.append(box)
        return boxes

    def _row_combobox(self, combos: Locator, count: int, title_box: dict) -> Locator | None:
        """Dropdown on the caption's row, sitting to its left."""
        title_mid = float(title_box["y"]) + float(title_box["height"]) / 2
        best: Locator | None = None
        best_gap = 10**9
        for index in range(count):
            combo = combos.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E616(_retry_step):
                nonlocal box
                if not combo.is_visible():
                    return ("continue", None)
                if (combo.get_attribute("aria-label") or "") == "SlicerDate":
                    return ("continue", None)
                box = combo.bounding_box()
            _read_signal_E616 = self.retry_with_backoff(_read_attempt_E616, description=f"MarsalPage._row_combobox: read for combos={redact_read_error(combos)}, count={redact_read_error(count)}", retry_on=(PlaywrightError,))
            if _read_signal_E616 is not None:
                if _read_signal_E616[0] == 'continue':
                    continue
            if box is None or float(box["height"]) < 8:
                continue
            combo_mid = float(box["y"]) + float(box["height"]) / 2
            if abs(combo_mid - title_mid) > 28:
                continue
            gap = float(title_box["x"]) - (float(box["x"]) + float(box["width"]))
            if gap < -8 or gap > 80 or gap >= best_gap:
                continue
            best = combo
            best_gap = gap
        return best

    def _matching_text(self, text: str, root: Locator | None = None) -> str | None:
        """First quote variant that is visible under root, or the report frame."""
        host = root if root is not None else self._report_frame()
        for exact in (True, False):
            for variant in self._quote_variants(text):
                locator = host.get_by_text(variant, exact=exact)
                if self.retry_with_backoff(lambda _retry_step: (locator.first.is_visible(timeout=1200)), description=f"MarsalPage._matching_text: read for text={redact_read_error(text)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,)):
                    return variant
        # Wrapped titles keep the same words with a line break between them.
        for variant in self._quote_variants(text):
            parts = [part for part in variant.split() if part]
            if len(parts) < 2:
                continue
            pattern = re.compile(r"\s+".join(re.escape(part) for part in parts))
            locator = host.get_by_text(pattern)
            if self.retry_with_backoff(lambda _retry_step: (locator.first.is_visible(timeout=1200)), description=f"MarsalPage._matching_text: read for text={redact_read_error(text)}, root={redact_read_error(root)}", retry_on=(PlaywrightError,)):
                return variant
        return None

    def _title_node(self, title: str) -> Locator | None:
        """Visible title node, including a title wrapped across lines."""
        frame = self._report_frame()
        shown = self._matching_text(title)
        if shown is None:
            return None
        exact = frame.get_by_text(shown, exact=True)
        if self.retry_with_backoff(lambda _retry_step: (exact.first.is_visible(timeout=800)), description=f"MarsalPage._title_node: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return exact.first
        parts = [part for part in shown.split() if part]
        if len(parts) >= 2:
            pattern = re.compile(r"\s+".join(re.escape(part) for part in parts))
            wrapped = frame.get_by_text(pattern)
            if self.retry_with_backoff(lambda _retry_step: (wrapped.first.is_visible(timeout=800)), description=f"MarsalPage._title_node: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                return wrapped.first
        loose = frame.get_by_text(shown, exact=False)
        if self.retry_with_backoff(lambda _retry_step: (loose.first.is_visible(timeout=800)), description=f"MarsalPage._title_node: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return loose.first
        return None

    def _items_scope(self, node: dict) -> Locator | None:
        """Smallest group that contains every item identity on an untitled card."""
        needles: list[str] = []
        for key in ("items", "breakdown", "metrics"):
            for child in node.get(key) or []:
                if not isinstance(child, dict):
                    continue
                pairs = self._identity_pairs(child)
                if pairs:
                    needles.append(str(pairs[0][1]))
        if not needles:
            return None
        frame = self._report_frame()
        groups = frame.get_by_role("group")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(groups.count(), 40)),
            description=f"MarsalPage._items_scope: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
        best = None
        best_len = 10**9
        folded_needles = [normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) for item in needles]
        for index in range(count):
            group = groups.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                text = None
            def _read_attempt_E623(_retry_step):
                nonlocal text
                if not group.is_visible():
                    return ("continue", None)
                text = normalize_text(node_text(group, 800), rules=TRIM_DOUBLE_QUOTED_TEXT)
            _read_signal_E623 = self.retry_with_backoff(_read_attempt_E623, description=f"MarsalPage._items_scope: read for node={redact_read_error(node)}", retry_on=(PlaywrightError,))
            if _read_signal_E623 is not None:
                if _read_signal_E623[0] == 'continue':
                    continue
            if not all(needle and needle in text for needle in folded_needles):
                continue
            if len(text) < best_len:
                best = group
                best_len = len(text)
        return best

    def _needle_scope(self, needle: str) -> Locator | None:
        """Smallest visible group that contains ``needle`` and a painted number."""
        frame = self._report_frame()
        groups = frame.get_by_role("group")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(groups.count(), 40)),
            description=f"MarsalPage._needle_scope: read for needle={redact_read_error(needle)}",
            retry_on=(PlaywrightError,),
        )
        best = None
        best_len = 10**9
        wants = [normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) for item in self._quote_variants(needle)]
        for index in range(count):
            group = groups.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                text = None
            def _read_attempt_E625(_retry_step):
                nonlocal text
                if not group.is_visible():
                    return ("continue", None)
                text = normalize_text(node_text(group, 800), rules=TRIM_TEXT)
            _read_signal_E625 = self.retry_with_backoff(_read_attempt_E625, description=f"MarsalPage._needle_scope: read for needle={redact_read_error(needle)}", retry_on=(PlaywrightError,))
            if _read_signal_E625 is not None:
                if _read_signal_E625[0] == 'continue':
                    continue
            folded = normalize_text(text, rules=TRIM_DOUBLE_QUOTED_TEXT)
            if not any(want and want in folded for want in wants):
                continue
            if not re.search(r"\d", text):
                continue
            if len(text) < best_len:
                best = group
                best_len = len(text)
        return best

    def _paired_scope(self, title: str) -> Locator | None:
        """Smallest group that holds this title together with its painted numbers."""
        node = self._title_node(title)
        if node is None:
            return self._visual_container(title)
        groups = node.locator("xpath=ancestor::*[@role='group']")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(groups.count(), 8)),
            description=f"MarsalPage._paired_scope: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        folded_titles = [normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) for item in self._quote_variants(title)]
        best = None
        best_len = 10**9
        for index in range(count):
            group = groups.nth(index)
            text = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(node_text(group, 1000), rules=TRIM_TEXT)),
                description=f"MarsalPage._paired_scope: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            folded = normalize_text(text, rules=TRIM_DOUBLE_QUOTED_TEXT)
            if not any(item and item in folded for item in folded_titles):
                # Wrapped titles split across lines still share the same words.
                words = [word for word in normalize_text(title, rules=TRIM_DOUBLE_QUOTED_TEXT).split() if word]
                if not words or not all(word in folded for word in words):
                    continue
            if not re.search(r"\d", text):
                continue
            if len(text) > 1200 or len(text) >= best_len:
                continue
            best = group
            best_len = len(text)
        return best if best is not None else self._visual_container(title)

    def _percent_scope(self, title: str, scope: Locator | None) -> Locator | None:
        """Widen a title group until the painted percent sits with the value."""
        if scope is None:
            return None
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(node_text(scope, 1000), rules=TRIM_TEXT)),
            description=f"MarsalPage._percent_scope: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if "%" in text:
            return scope
        if False:  # Keep callback assignments local to the enclosing function.
            count = None
            parents = None
        def _read_attempt_E629(_retry_step):
            nonlocal count, parents
            parents = scope.locator("xpath=ancestor::*[@role='group']")
            count = min(parents.count(), 8)
        self.retry_with_backoff(_read_attempt_E629, description=f"MarsalPage._percent_scope: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,))
        folded_titles = [normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) for item in self._quote_variants(title)]
        best = None
        best_len = 10**9
        for index in range(count):
            group = parents.nth(index)
            parent_text = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(node_text(group, 1000), rules=TRIM_TEXT)),
                description=f"MarsalPage._percent_scope: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            if "%" not in parent_text or len(parent_text) > 1200:
                continue
            folded = normalize_text(parent_text, rules=TRIM_DOUBLE_QUOTED_TEXT)
            if not any(item and item in folded for item in folded_titles):
                continue
            if len(parent_text) < best_len:
                best = group
                best_len = len(parent_text)
        return best if best is not None else scope

    def _visual_container(self, title: str) -> Locator | None:
        node = self._title_node(title)
        if node is None:
            named = self._named_kpi_variant(title)
            if named is None:
                return None
            return find_visual_container(
                self._report_frame(),
                named,
                options=VisualContainerOptions(
                    lookup=("named_button", "named_group"),
                    ancestor_paths=TEST_ID_VISUAL_ANCESTORS,
                    retry=True,
                    context=lambda: f"MarsalPage._visual_container: read for title={redact_read_error(title)}",
                    missing="anchor",
                    missing_title="none",
                ),
                retry_page=self,
            )
        return find_visual_container(
            None,
            anchor=node,
            options=VisualContainerOptions(
                ancestor_paths=TEST_ID_VISUAL_ANCESTORS,
                retry=True,
                context=lambda: f"MarsalPage._visual_container: read for title={redact_read_error(title)}",
                missing="anchor",
            ),
            retry_page=self,
        )

    def _date_fields(self, label: str) -> tuple[Locator, Locator]:
        """Start field then end field, in DOM order, on the row under ``label``."""
        for frame in self.page.frames:
            title_box = self._title_box(frame, label)
            if title_box is None:
                continue
            locator = frame.locator("input, textarea, [role='textbox']")
            count = self.retry_with_backoff(
                lambda _retry_step: (locator.count()),
                description=f"MarsalPage._date_fields: read for label={redact_read_error(label)}",
                retry_on=(PlaywrightError,),
            )
            slots: list[tuple[int, Locator]] = []
            for index in range(count):
                field = locator.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                    shown = None
                def _read_attempt_E634(_retry_step):
                    nonlocal box, shown
                    if not field.is_visible():
                        return ("continue", None)
                    shown = normalize_text(self._displayed(field), rules=TRIM_TEXT).strip()
                    box = field.bounding_box()
                _read_signal_E634 = self.retry_with_backoff(_read_attempt_E634, description=f"MarsalPage._date_fields: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,))
                if _read_signal_E634 is not None:
                    if _read_signal_E634[0] == 'continue':
                        continue
                if box is None or _DATE_VALUE.search(shown) is None:
                    continue
                dy = float(box["y"]) - float(title_box["y"])
                if dy < -20 or dy > 140:
                    continue
                slots.append((index, field))
            if len(slots) >= 2:
                slots.sort(key=lambda item: item[0])
                return slots[0][1], slots[1][1]
        raise _anchor("dashboard.right_sidebar.date_range")

    def _title_box(self, frame, label: str) -> dict | None:
        for variant in self._quote_variants(label):
            if False:  # Keep callback assignments local to the enclosing function.
                count = None
                titles = None
            def _read_attempt_E635(_retry_step):
                nonlocal count, titles
                titles = frame.get_by_text(variant, exact=True)
                count = min(titles.count(), 6)
            self.retry_with_backoff(_read_attempt_E635, description=f"MarsalPage._title_box: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,))
            for index in range(count):
                title = titles.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                def _read_attempt_E636(_retry_step):
                    nonlocal box
                    if not title.is_visible():
                        return ("continue", None)
                    box = title.bounding_box()
                _read_signal_E636 = self.retry_with_backoff(_read_attempt_E636, description=f"MarsalPage._title_box: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,))
                if _read_signal_E636 is not None:
                    if _read_signal_E636[0] == 'continue':
                        continue
                if box is not None:
                    return box
        return None

    def _write_input(self, field: Locator, value: str) -> None:
        """Type a date into the field. A click opens the calendar; Escape closes it."""
        fill_input(
            self.page,
            field,
            value,
            options=InputOptions(
                entry="keyboard",
                convert_to_text=True,
                skip_if_current=lambda target, token: bool(token) and normalize_text(token, rules=TRIM_DOUBLE_QUOTED_TEXT) in normalize_text(self._displayed(target), rules=TRIM_DOUBLE_QUOTED_TEXT),
                no_bounds=lambda: _anchor("dashboard.right_sidebar.date_range"),
                commit=("Enter", "Escape"),
                after=self.wait_for_dashboard_idle,
            ),
        )

    def _displayed(self, field: Locator) -> str:
        for reader in (
            lambda: field.input_value(timeout=2000),
            lambda: field.inner_text(timeout=2000),
            lambda: field.get_attribute("aria-label") or "",
        ):
            text = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(reader(), rules=TRIM_TEXT)),
                description=f"MarsalPage._displayed: read for field={redact_read_error(field)}",
                retry_on=(PlaywrightError,),
            )
            if text:
                return text
        return ""

    def _shown_token(self, displayed: str, token: str) -> str:
        folded = normalize_text(displayed, rules=TRIM_DOUBLE_QUOTED_TEXT)
        for variant in self._quote_variants(token):
            if normalize_text(variant, rules=TRIM_DOUBLE_QUOTED_TEXT) in folded:
                return str(token)
        return displayed

    def apply_dashboard_filters(self, block: dict) -> None:
        """Apply the sidebar date range, then each filter, without clearing."""
        self.wait_for_dashboard_idle()
        sidebar = block.get("right_sidebar") or {}
        date_range = sidebar.get("date_range") or {}
        label = str(date_range.get("label") or "")
        start_token = str(date_range.get("start_date") or "")
        end_token = str(date_range.get("end_date") or "")
        start_field, _end_field = self._date_fields(label)
        self._write_input(start_field, start_token)
        _start_field, end_field = self._date_fields(label)
        self._write_input(end_field, end_token)
        self.dismiss_overlay(options=ESCAPE_OVERLAY)
        # Date typing leaves the pointer on the date visual and its toolbar.
        self.page.mouse.move(8, 8, steps=6)
        self.wait_for_dashboard_idle()
        for item in sidebar.get("filters") or []:
            if not isinstance(item, dict):
                continue
            selected = item.get("selected_value")
            if selected is None:
                continue
            if not isinstance(selected, str):
                continue
            slicer_id = str(item.get("id") or "")
            role_name = str(item.get("label") or "")
            path = f"dashboard.right_sidebar.filters[{slicer_id}]"
            self._wait_for_filter_ready(slicer_id, role_name)
            slicer = self._slicer_for(slicer_id, role_name)
            control = slicer.control(slicer_id)
            visible = self.retry_with_backoff(
                lambda _retry_step: (control.first.is_visible(timeout=3000)),
                description=f"MarsalPage.apply_dashboard_filters: read for block={redact_read_error(block)}",
                retry_on=(PlaywrightError,),
            )
            if not visible:
                raise _anchor(path)
            shown = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(control.first.inner_text(timeout=2000), rules=TRIM_TEXT)),
                description=f"MarsalPage.apply_dashboard_filters: read for block={redact_read_error(block)}",
                retry_on=(PlaywrightError,),
            )
            if not any(normalize_text(variant, rules=TRIM_DOUBLE_QUOTED_TEXT) in normalize_text(shown, rules=TRIM_DOUBLE_QUOTED_TEXT) for variant in self._quote_variants(selected)):
                self._select_filter_value(slicer, slicer_id, selected)
                self.dismiss_overlay(options=ESCAPE_OVERLAY)
                self.page.mouse.move(8, 8, steps=6)
                self.wait_for_dashboard_idle()

    def _kpi(self) -> KPI:
        return KPI(self.page, self._report_frame(), self.timeout)

    def _chart(self) -> Chart:
        return Chart(self.page, self._report_frame(), self.timeout, retry_page=self)

    def _tables(self) -> VisualTable:
        return VisualTable(self.page, self._report_frame(), self.timeout, retry_page=self)

    def _echo(self, node: dict) -> dict:
        return {key: node[key] for key in _ECHO if key in node}

    def _control_visible(self, label: str) -> bool:
        frame = self._report_frame()
        for variant in self._quote_variants(label):
            for role in ("button", "link"):
                locator = frame.get_by_role(role, name=variant, exact=True)
                if self.retry_with_backoff(lambda _retry_step: (locator.first.is_visible(timeout=1500)), description=f"MarsalPage._control_visible: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                    return True
            locator = frame.get_by_text(variant, exact=True)
            if self.retry_with_backoff(lambda _retry_step: (locator.first.is_visible(timeout=800)), description=f"MarsalPage._control_visible: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _read_button(self, node: dict):
        label = str(node.get("label") or "")
        if not label or not self._control_visible(label):
            return OMIT
        echoed = self._echo(node)
        echoed["label"] = node.get("label")
        return echoed

    def _report_surface_frames(self):
        """Dashboard iframe and frames nested inside it, not the portal page."""
        dashboard = None
        def _read_attempt_E642(_retry_step):
            nonlocal dashboard
            element = self._dashboard_iframe().element_handle()
            if element is not None:
                dashboard = element.content_frame()
        self.retry_with_backoff(_read_attempt_E642, description='MarsalPage._report_surface_frames: read for _report_surface_frames', retry_on=(PlaywrightError,))
        if dashboard is None:
            return [self._report_frame()]
        roots = []
        for frame in self.page.frames:
            current = frame
            while current is not None:
                if _same_frame(current, dashboard):
                    roots.append(frame)
                    break
                current = current.parent_frame
        return roots or [self._report_frame()]

    def _image_inside_chart(self, image: Locator) -> bool:
        """A chart visual that also contains this image is not the sidebar logo."""
        return self.retry_with_backoff(
            lambda _retry_step: (bool(image.evaluate(_CHART_IMAGE_JS))),
            description=f"MarsalPage._image_inside_chart: read for image={redact_read_error(image)}",
            retry_on=(PlaywrightError,),
        )

    def _combobox_boxes(self) -> list[dict]:
        """Boxes of visible filter comboboxes in the report frame."""
        boxes: list[dict] = []
        locator = self._report_frame().get_by_role("combobox")
        count = self.retry_with_backoff(
            lambda _retry_step: (locator.count()),
            description='MarsalPage._combobox_boxes: read for locator',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            item = locator.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E645(_retry_step):
                nonlocal box
                if not item.is_visible():
                    return ("continue", None)
                box = item.bounding_box()
            _read_signal_E645 = self.retry_with_backoff(_read_attempt_E645, description='MarsalPage._combobox_boxes: read for item', retry_on=(PlaywrightError,))
            if _read_signal_E645 is not None:
                if _read_signal_E645[0] == 'continue':
                    continue
            if box:
                boxes.append(box)
        return boxes

    def _horizontal_gap(self, image: Locator, boxes: list[dict]) -> float:
        """Distance on X between an image center and the nearest combobox."""
        box = self.retry_with_backoff(
            lambda _retry_step: (image.bounding_box()),
            description=f"MarsalPage._horizontal_gap: read for image={redact_read_error(image)}, boxes={redact_read_error(boxes)}",
            retry_on=(PlaywrightError,),
        )
        if not box:
            return float("inf")
        center = box["x"] + box["width"] / 2
        return min(abs(center - (item["x"] + item["width"] / 2)) for item in boxes)

    def _sidebar_logo(self) -> Locator:
        """The sidebar ``div.imageContainer img``. Its text is not the brand."""
        visible: list[Locator] = []
        for root in self._report_surface_frames():
            locator = root.locator("div.imageContainer img")
            count = self.retry_with_backoff(
                lambda _retry_step: (locator.count()),
                description='MarsalPage._sidebar_logo: read for locator',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                item = locator.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (item.is_visible()), description='MarsalPage._sidebar_logo: read for item', retry_on=(PlaywrightError,)):
                    visible.append(item)
        fallback = self._report_frame().locator("div.imageContainer img").first
        if len(visible) == 0:
            return fallback
        if len(visible) == 1:
            return visible[0]
        kept = [item for item in visible if not self._image_inside_chart(item)]
        if not kept:
            # Every visible image sat inside a chart. An unmatched nth stays hidden.
            return self._report_frame().locator("div.imageContainer img").nth(10000)
        boxes = self._combobox_boxes()
        if not boxes:
            return kept[0]
        return min(kept, key=lambda item: self._horizontal_gap(item, boxes))

    def _logo_width(self, logo: Locator) -> int:
        """Pixel width after the raster loads, bounded by the page timeout."""
        def _read_attempt_E649(_retry_step):
            value = logo.evaluate(_LOGO_WIDTH_JS, timeout=self.timeout)
            return ("return", (int(value or 0)))
        _read_signal_E649 = self.retry_with_backoff(_read_attempt_E649, description=f"MarsalPage._logo_width: read for logo={redact_read_error(logo)}", retry_on=(PlaywrightError,))
        if _read_signal_E649 is not None:
            return _read_signal_E649[1]

    def _require_sidebar_logo(self) -> None:
        """Fail the brand read when the sidebar image is hidden or unloaded."""
        logo = self._sidebar_logo()
        visible = False
        def _read_attempt_E650(_retry_step):
            nonlocal visible
            expect(logo).to_be_visible(timeout=self.timeout)
            visible = True
        self.retry_with_backoff(_read_attempt_E650, description='MarsalPage._require_sidebar_logo: read for _require_sidebar_logo', retry_on=(PlaywrightError, AssertionError,))
        width = self._logo_width(logo) if visible else 0
        if not visible or width <= 0:
            raise AssertionError(
                "dashboard.right_sidebar.brand: sidebar logo image was not loaded "
                f"(visible={visible}, naturalWidth={width})"
            )

    def _brand_visible_slice(self, text: str) -> str | None:
        """On-screen slice of ``text`` in report visible text, quotes folded."""
        chunks: list[str] = []
        for root in self._report_surface_frames():
            self.retry_with_backoff(
                lambda _retry_step: (chunks.append(root.locator("body").inner_text(timeout=self.timeout))),
                description=f"MarsalPage._brand_visible_slice: read for text={redact_read_error(text)}",
                retry_on=(PlaywrightError,),
            )
        plain = normalize_text("\n".join(chunks), rules=TRIM_TEXT)
        folded = normalize_text(plain, rules=TRIM_DOUBLE_QUOTED_TEXT)
        needle = normalize_text(text, rules=TRIM_DOUBLE_QUOTED_TEXT)
        parts = [re.escape(part) for part in re.split(r"\s+", needle) if part]
        if not parts:
            return None
        match = re.search(r"\s+".join(parts), folded)
        if match is None:
            return None
        raw_slice = plain[match.start() : match.end()]
        return re.sub(r"\s+", " ", raw_slice).strip()

    def _read_brand(self, node: dict) -> dict:
        self._require_sidebar_logo()
        found: dict = {}
        for key, value in node.items():
            if not isinstance(value, str):
                continue
            shown = self._brand_visible_slice(value)
            if shown is None:
                continue
            found[key] = shown
        return found

    def _visible_phrase(self, text: str) -> str | None:
        """Visible text equal to ``text``, searching every report frame."""
        for frame in self.page.frames:
            for exact in (True, False):
                for variant in self._quote_variants(text):
                    locator = frame.get_by_text(variant, exact=exact)
                    count = self.retry_with_backoff(
                        lambda _retry_step: (min(locator.count(), 6)),
                        description=f"MarsalPage._visible_phrase: read for text={redact_read_error(text)}",
                        retry_on=(PlaywrightError,),
                    )
                    for index in range(count):
                        node = locator.nth(index)
                        if False:  # Keep callback assignments local to the enclosing function.
                            raw = None
                        def _read_attempt_E653(_retry_step):
                            nonlocal raw
                            if not node.is_visible():
                                return ("continue", None)
                            raw = normalize_text(node.inner_text(timeout=1500), rules=TRIM_TEXT)
                        _read_signal_E653 = self.retry_with_backoff(_read_attempt_E653, description=f"MarsalPage._visible_phrase: read for text={redact_read_error(text)}", retry_on=(PlaywrightError,))
                        if _read_signal_E653 is not None:
                            if _read_signal_E653[0] == 'continue':
                                continue
                        if normalize_text(raw, rules=TRIM_DOUBLE_QUOTED_TEXT) == normalize_text(variant, rules=TRIM_DOUBLE_QUOTED_TEXT):
                            return raw or variant
        return None

    def _read_date_values(self, node: dict) -> dict:
        label = str(node.get("label") or "")
        try:
            start_field, end_field = self._date_fields(label)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError as read_error:
            raise ReadError(
                f"MarsalPage._read_date_values: read date fields failed for {label!r}: "
                f"{type(read_error).__name__}: {redact_read_error(read_error)}"
            ) from read_error
        result = {}
        if "start_date" in node:
            shown = self._displayed(start_field)
            result["start_date"] = self._shown_token(shown, str(node.get("start_date") or ""))
        if "end_date" in node:
            shown = self._displayed(end_field)
            result["end_date"] = self._shown_token(shown, str(node.get("end_date") or ""))
        return result

    def _read_filter_values(self, items: list) -> list:
        rows = []
        for item in items:
            if not isinstance(item, dict) or item.get("selected_value") is None:
                continue
            slicer_id = str(item.get("id") or "")
            role_name = str(item.get("label") or "")
            token = str(item.get("selected_value"))
            displayed = ""
            def _read_attempt_E654(_retry_step):
                nonlocal displayed
                control = self._slicer_for(slicer_id, role_name).control(slicer_id)
                displayed = normalize_text(control.first.inner_text(timeout=2000), rules=TRIM_TEXT)
            self.retry_with_backoff(_read_attempt_E654, description=f"MarsalPage._read_filter_values: read for items={redact_read_error(items)}", retry_on=(PlaywrightError,))
            row = self._echo(item)
            row["label"] = item.get("label")
            row["selected_value"] = self._shown_token(displayed, token)
            rows.append(row)
        return rows

    def _row_hosts(self, scope: Locator | None) -> list[Locator]:
        hosts: list[Locator] = []
        if scope is None:
            return [self._report_frame().locator("body")]
        hosts.append(scope)
        if False:  # Keep callback assignments local to the enclosing function.
            count = None
            parents = None
        def _read_attempt_E655(_retry_step):
            nonlocal count, parents
            parents = scope.locator("xpath=ancestor::*[@role='group']")
            count = min(parents.count(), 5)
        self.retry_with_backoff(_read_attempt_E655, description=f"MarsalPage._row_hosts: read for scope={redact_read_error(scope)}", retry_on=(PlaywrightError,))
        for index in range(count):
            hosts.append(parents.nth(index))
        return hosts

    def _row_text(self, needle: str, scope: Locator | None) -> str:
        hosts = self._row_hosts(scope)
        for variant in self._quote_variants(needle):
            for index, host in enumerate(hosts):
                paired = ""
                paired = self.retry_with_backoff(
                    lambda _retry_step: (str(host.evaluate(_ROW_PAIR_JS, variant) or "")),
                    description=f"MarsalPage._row_text: read for needle={redact_read_error(needle)}, scope={redact_read_error(scope)}",
                    retry_on=(PlaywrightError,),
                )
                if paired and self._numbers_after(paired, [variant]):
                    return paired
                # A stacked card host paints one leftover number. A chart host
                # has many, so keep the ancestor pair walk for those visuals.
                if index == 0:
                    host_text = ""
                    host_text = self.retry_with_backoff(
                        lambda _retry_step: (normalize_text(host.inner_text(timeout=1500), rules=TRIM_TEXT)),
                        description=f"MarsalPage._row_text: read for needle={redact_read_error(needle)}, scope={redact_read_error(scope)}",
                        retry_on=(PlaywrightError,),
                    )
                    host_numbers = (
                        self._numbers_after(host_text, [variant]) if host_text else []
                    )
                    if len(host_numbers) == 1:
                        painted = self.retry_with_backoff(
                            lambda _retry_step: (str(host.evaluate(_ROW_JS, variant) or "")),
                            description=f"MarsalPage._row_text: read for needle={redact_read_error(needle)}, scope={redact_read_error(scope)}",
                            retry_on=(PlaywrightError,),
                        )
                        if painted and self._numbers_after(painted, [variant]):
                            return painted
            host = hosts[0]
            text = self.retry_with_backoff(
                lambda _retry_step: (host.evaluate(_ROW_JS, variant)),
                description=f"MarsalPage._row_text: read for needle={redact_read_error(needle)}, scope={redact_read_error(scope)}",
                retry_on=(PlaywrightError,),
            )
            if text:
                return str(text)
        return ""

    def _numbers_after(self, text: str, identities: list) -> list[str]:
        cleaned = text
        for ident in identities:
            for variant in self._quote_variants(str(ident)):
                cleaned = cleaned.replace(variant, " ")
        return [item.group(0).strip() for item in _NUMBER.finditer(cleaned)]

    def _assign_measures(self, numbers: list[str], keys: list[str]) -> dict:
        pool = list(numbers)
        assigned: dict = {}
        for key in keys:
            if not pool:
                assigned[key] = ""
                continue
            if key == "percentage":
                index = next((i for i, item in enumerate(pool) if "%" in item), 0)
            else:
                index = next((i for i, item in enumerate(pool) if "%" not in item), 0)
            assigned[key] = pool.pop(index)
        return assigned

    def _named_kpi_variant(self, title: str) -> str | None:
        """Quote variant whose KPI card is a named button or group, if any."""
        frame = self._report_frame()
        for variant in self._quote_variants(title):
            pattern = re.compile(re.escape(variant))
            def _read_attempt_E660(_retry_step):
                if frame.get_by_role("button", name=pattern).count() > 0:
                    return ("return", (variant))
                if frame.get_by_role("group", name=pattern).count() > 0:
                    return ("return", (variant))
            _read_signal_E660 = self.retry_with_backoff(_read_attempt_E660, description=f"MarsalPage._named_kpi_variant: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,))
            if _read_signal_E660 is not None:
                return _read_signal_E660[1]
        return None

    def _parse_metric_token(self, token: str):
        cleaned = token.replace(",", "").replace("%", "").strip()
        try:
            parsed = float(cleaned)
        except ValueError:
            return token
        if parsed.is_integer():
            return int(parsed)
        return parsed

    def _card_value_under_title(self, title: str):
        """Value from the nearest group that pairs this title with one card."""
        node = self._title_node(title)
        if node is None:
            return None
        return KPI(self.page, None, timeout_ms=self.timeout).read(
            title,
            container=node,
            options=KPIReadOptions(
                source="single_card_group",
                retry_page=self,
                context=lambda step: f"MarsalPage._card_value_under_title: read for title={redact_read_error(title)}",
                normalize=text_normalizer(TRIM_TEXT),
                extract_numbers=lambda text: self._numbers_after(text, [title]),
                parse_number=self._parse_metric_token,
            ),
        )

    def _metric_card_number(self, title: str):
        """Number painted on the metric visual. A shown 0 stays 0."""
        return KPI(self.page, None, timeout_ms=self.timeout).read(
            title,
            options=KPIReadOptions(
                source="metric_fallbacks",
                retry_page=self,
                context=lambda step: f"MarsalPage._metric_card_number: read for title={redact_read_error(title)}",
                container_provider=lambda: self._visual_container(title),
                normalize=text_normalizer(TRIM_TEXT),
                extract_numbers=lambda text: self._numbers_after(text, [title]),
                parse_number=self._parse_metric_token,
                read_rows=lambda node: self._row_text(title, node),
                read_group=lambda: self._card_value_under_title(title),
            ),
        )

    def _kpi_value(self, title: str):
        shown = self._matching_text(title)
        named = self._named_kpi_variant(title)
        if shown is None and named is None:
            return OMIT
        if named:
            kpi = self._kpi()
            return kpi.read(
                named,
                options=KPIReadOptions(
                    output="number",
                    retry_page=self,
                    context=lambda step: f"MarsalPage._kpi_value: read for title={redact_read_error(title)}",
                ),
            )
        # Some metric cards show the title and value without a KPI role name.
        number = self._metric_card_number(title)
        if number is not None:
            return number
        return ""

    def _info_visible(self, title: str) -> bool:
        container = self._paired_scope(title) or self._visual_container(title)
        if container is None:
            return False
        variants = {normalize_text(item, rules=TRIM_DOUBLE_QUOTED_TEXT) for item in self._quote_variants(title)}
        for role in ("button", "img"):
            locator = container.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(locator.count(), 12)),
                description=f"MarsalPage._info_visible: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                item = locator.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    name = None
                def _read_attempt_E668(_retry_step):
                    nonlocal name
                    if not item.is_visible(timeout=500):
                        return ("continue", None)
                    name = normalize_text(item.get_attribute("aria-label")
                        or item.get_attribute("title")
                        or "", rules=TRIM_DOUBLE_QUOTED_TEXT)
                _read_signal_E668 = self.retry_with_backoff(_read_attempt_E668, description=f"MarsalPage._info_visible: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,))
                if _read_signal_E668 is not None:
                    if _read_signal_E668[0] == 'continue':
                        continue
                if name and name not in variants:
                    return True
        return False

    def _nonempty_visual(self, title: str) -> bool:
        container = self._visual_container(title)
        if container is None:
            return False
        text = self.retry_with_backoff(
            lambda _retry_step: (normalize_text(container.inner_text(timeout=2000), rules=TRIM_TEXT)),
            description=f"MarsalPage._nonempty_visual: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        for variant in self._quote_variants(title):
            text = text.replace(variant, " ")
        if normalize_text(text, rules=TRIM_TEXT):
            return True
        if self.retry_with_backoff(lambda _retry_step: (container.locator("svg, img, canvas, path").count() > 0), description=f"MarsalPage._nonempty_visual: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
            return True
        # Title textboxes and chart marks are sometimes separate visuals.
        node = self._title_node(title)
        if node is None:
            return False
        return self.retry_with_backoff(
            lambda _retry_step: (bool(
                node.evaluate(
                    """el => {
                        let current = el.parentElement;
                        for (let depth = 0; depth < 20 && current; depth++) {
                            if (current.querySelector('svg, canvas, path')) {
                                return true;
                            }
                            current = current.parentElement;
                        }
                        return false;
                    }"""
                )
            )),
            description=f"MarsalPage._nonempty_visual: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )

    def _same_ident(self, actual, expected) -> bool:
        if isinstance(expected, bool):
            return actual is expected
        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
            digits = (
                normalize_text(actual, rules=TRIM_TEXT)
                .replace(",", "")
                .replace(" ", "")
                .replace("%", "")
                .replace("\u00a0", "")
                .replace("\u202f", "")
            )
            match = re.search(r"-?\d+(?:\.\d+)?", digits)
            if match is None:
                return False
            parsed = float(match.group(0))
            return parsed == expected
        return normalize_text(actual, rules=TRIM_DOUBLE_QUOTED_TEXT) == normalize_text(expected, rules=TRIM_DOUBLE_QUOTED_TEXT)

    def _identity_pairs(self, row: dict) -> list[tuple[str, object]]:
        pairs = []
        for key, value in row.items():
            if isinstance(value, (dict, list, bool)) or key in _MEASURES:
                continue
            pairs.append((key, value))
        return pairs

    def _measure_keys(self, row: dict) -> list[str]:
        return [key for key in _MEASURES if key in row]

    def _read_measure_row(self, gold: dict, scope: Locator | None):
        pairs = self._identity_pairs(gold)
        if not pairs:
            return OMIT
        needle = str(pairs[0][1])
        text = self._row_text(needle, scope)
        if not text:
            return OMIT
        result = self._echo(gold)
        for key, value in pairs:
            if key in _ECHO:
                result[key] = value
            else:
                result[key] = value if self._same_ident(text, value) or normalize_text(str(value), rules=TRIM_DOUBLE_QUOTED_TEXT) in normalize_text(text, rules=TRIM_DOUBLE_QUOTED_TEXT) else text
        numbers = self._numbers_after(text, [value for _key, value in pairs])
        result.update(self._assign_measures(numbers, self._measure_keys(gold)))
        if gold.get("has_info_icon") is True:
            title = str(gold.get("title") or "")
            result["has_info_icon"] = self._info_visible(title) if title else False
        return result

    def _table_rows(self, title: str, columns: list, sample: dict) -> list[dict]:
        container = self._visual_container(title)
        if container is None:
            return []
        shown = self._matching_text(title) or title
        raw_rows = self._tables().read_rows(container, name=shown)
        pairs = self._identity_pairs(sample)
        measures = self._measure_keys(sample)
        identity_key = next((key for key, _value in pairs if key not in _ECHO), "")
        measure_key = measures[0] if measures else "value"
        parsed: list[dict] = []
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            values = [normalize_text(value, rules=TRIM_TEXT) for value in raw.values()]
            ident_cell = self._cell(raw, columns[0]) if columns else ""
            measure_cell = self._cell(raw, columns[1]) if len(columns) > 1 else ""
            if ident_cell == "" and values:
                ident_cell = values[0]
            if measure_cell == "" and len(values) > 1:
                measure_cell = values[1]
            if ident_cell == "" and measure_cell == "":
                continue
            row = {}
            if identity_key:
                row[identity_key] = ident_cell
            row[measure_key] = measure_cell
            parsed.append(row)
        return parsed

    def _cell(self, raw: dict, header: str) -> str:
        if not header:
            return ""
        wanted = normalize_text(header, rules=TRIM_DOUBLE_QUOTED_TEXT)
        for key, value in raw.items():
            if normalize_text(key, rules=TRIM_DOUBLE_QUOTED_TEXT) == wanted:
                return normalize_text(value, rules=TRIM_TEXT)
        return ""

    def _chart_rows(self, title: str, golden_rows: list) -> list[dict] | None:
        shown = self._matching_text(title)
        if shown is None or not golden_rows or not isinstance(golden_rows[0], dict):
            return None
        reading = self.retry_with_backoff(
            lambda _retry_step: (self._chart().read(shown)),
            description=f"MarsalPage._chart_rows: read for title={redact_read_error(title)}",
            retry_on=(PlaywrightError,),
        )
        if reading.state == "empty" or not reading.categories:
            return None
        parsed: list[dict] = []
        for gold in golden_rows:
            pairs = self._identity_pairs(gold)
            measures = self._measure_keys(gold)
            if not pairs or not measures:
                return None
            identity_key, expected = next(
                (key, value) for key, value in pairs if key not in _ECHO
            )
            match = next(
                (
                    category
                    for category in reading.categories
                    if self._same_ident(category.label, expected)
                ),
                None,
            )
            if match is None or not match.values or match.values[0] is None:
                return None
            parsed.append(
                {
                    identity_key: match.label,
                    measures[0]: match.values[0],
                }
            )
        return parsed

    def _visible_rows(self, title: str, golden_rows: list) -> list[dict] | None:
        """Read golden identities from painted visual text. No table menu."""
        container = self._paired_scope(title) or self._visual_container(title)
        if container is None or not golden_rows:
            return None
        parsed: list[dict] = []
        identities = []
        for gold in golden_rows:
            if isinstance(gold, dict):
                identities.extend(str(value) for _key, value in self._identity_pairs(gold))
        for gold in golden_rows:
            if not isinstance(gold, dict):
                return None
            read = self._read_measure_row(gold, container)
            if read is OMIT:
                return None
            measures = self._measure_keys(gold)
            if any(read.get(key) in ("", None) for key in measures):
                return None
            own = {str(value) for _key, value in self._identity_pairs(gold)}
            for key in measures:
                token = str(read.get(key))
                if token in identities and token not in own:
                    return None
            parsed.append(read)
        return parsed

    def _read_data_visual(self, node: dict) -> dict:
        title = str(node.get("title") or "")
        rows = node.get("data") or []
        sample = next((row for row in rows if isinstance(row, dict)), {})
        columns = list(node.get("table_columns") or [])
        if columns:
            # Painted bars already show the table identities. The table menu
            # can be covered, so use it only when the visual text is incomplete.
            visible_rows = self._visible_rows(title, rows)
            if visible_rows is not None:
                data = visible_rows
            else:
                try:
                    data = self._table_rows(title, columns, sample)
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"MarsalPage._read_data_visual: read for node={redact_read_error(node)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        else:
            chart_rows = self._chart_rows(title, rows)
            if chart_rows is None:
                visible_rows = self._visible_rows(title, rows)
                if visible_rows is not None:
                    data = visible_rows
                else:
                    try:
                        data = self._table_rows(title, [], sample) if sample else []
                    except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                        if isinstance(read_error, (ReadError, LoadTimeoutError)):
                            raise
                        raise ReadError(f"MarsalPage._read_data_visual: read for node={redact_read_error(node)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            else:
                data = chart_rows
        result = self._echo(node)
        result["data"] = data
        return result

    def _read_shape(self, node: dict):
        if not isinstance(node, dict):
            return node
        chart_type = node.get("chart_type")
        has_value = "value" in node
        has_items = any(key in node for key in ("items", "breakdown", "metrics"))
        has_data = "data" in node
        title = str(node.get("title") or "")
        if (
            chart_type
            and not has_value
            and not has_items
            and not has_data
        ):
            if title and self._nonempty_visual(title):
                return self._echo(node)
            return OMIT
        if chart_type == "metric_card" and has_value:
            value = self._kpi_value(title)
            if value is OMIT:
                return OMIT
            result = self._echo(node)
            result["value"] = value
            if node.get("has_info_icon") is True:
                result["has_info_icon"] = self._info_visible(title)
            return result
        if has_data:
            if title and self._visual_container(title) is None:
                return OMIT
            return self._read_data_visual(node)
        if has_items or has_value or "total" in node or "percentage" in node:
            return self._read_card(node)
        walked = self._read_mapping(node, "")
        return walked

    def _read_card(self, node: dict) -> dict:
        title = str(node.get("title") or "")
        scope = self._paired_scope(title) if title else None
        if title and scope is None:
            return OMIT
        measure_keys = self._measure_keys(node)
        if title and "percentage" in measure_keys:
            scope = self._percent_scope(title, scope)
        result = self._echo(node)
        if measure_keys and title:
            text = ""
            text = self.retry_with_backoff(
                lambda _retry_step: (normalize_text(node_text(scope, 2000), rules=TRIM_TEXT) if scope is not None else ""),
                description=f"MarsalPage._read_card: read for node={redact_read_error(node)}",
                retry_on=(PlaywrightError,),
            )
            numbers = self._numbers_after(text, [title])
            if not numbers:
                paired = self._card_value_under_title(title)
                if paired is not None:
                    numbers = [str(paired)]
            if not numbers and measure_keys == ["value"]:
                value = self._kpi_value(title)
                if value is not OMIT and value != "":
                    numbers = [str(value)]
            result.update(self._assign_measures(numbers, measure_keys))
        elif measure_keys:
            result.update({key: "" for key in measure_keys})
        for key in ("items", "breakdown", "metrics"):
            if key not in node:
                continue
            children = []
            for child in node[key]:
                if not isinstance(child, dict):
                    continue
                child_scope = scope
                if child_scope is None:
                    pairs = self._identity_pairs(child)
                    if pairs:
                        child_scope = self._needle_scope(str(pairs[0][1]))
                read = self._read_measure_row(child, child_scope)
                if read is not OMIT:
                    children.append(read)
            result[key] = children
        if node.get("has_info_icon") is True:
            result["has_info_icon"] = self._info_visible(title) if title else False
        return result

    def _read_list(self, items: list) -> list:
        rows = []
        for item in items:
            if isinstance(item, dict):
                read = self._read_shape(item)
                if read is OMIT:
                    continue
                rows.append(read)
            else:
                rows.append(item)
        return rows

    def _read_mapping(self, node: dict, _path: str) -> dict:
        result = {}
        for key, value in node.items():
            if key in _SKIP_WALK:
                continue
            if key in {"reset_filters_button", "bottom_action"} and isinstance(value, dict):
                read = self._read_button(value)
            elif key == "navigation_buttons" and isinstance(value, list):
                read = [
                    button
                    for item in value
                    if isinstance(item, dict)
                    for button in [self._read_button(item)]
                    if button is not OMIT
                ]
            elif key == "brand" and isinstance(value, dict):
                read = self._read_brand(value)
            elif key == "date_range" and isinstance(value, dict):
                read = self._read_date_values(value)
            elif key == "filters" and isinstance(value, list):
                read = self._read_filter_values(value)
            elif isinstance(value, list):
                read = self._read_list(value)
            elif isinstance(value, dict):
                read = self._read_shape(value)
            else:
                continue
            if read is OMIT:
                continue
            result[key] = read
        return result

    def read_dashboard(self, block: dict) -> dict:
        """One reading in the shape of the dashboard block. Does not compare."""
        if not isinstance(block, dict):
            return {}
        return self._read_mapping(block, "dashboard")
