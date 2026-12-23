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

_ANCHOR = "העוגן לא נמצא ולכן הבלוק לא נבדק"
_MEASURES = ("value", "total", "percentage")
_ECHO = ("id", "title", "label", "chart_type", "type", "theme")
_SKIP_WALK = {"title", "direction", "theme", "table_columns", "chart_type", "type"}
_NUMBER = re.compile(r"-?\d[\d,.\u00a0\u202f]*\d%?|-?\d%?")
_DATE_VALUE = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")
_BIDI = ("\u200e", "\u200f", "\u202a", "\u202b", "\u202c")
_VISUAL_XPATH = (
    'xpath=ancestor::*[@data-testid="visual-container"][1]',
    'xpath=ancestor::*[contains(@class,"visual-container-component")][1]',
    'xpath=ancestor::div[contains(concat(" ", normalize-space(@class), " "), " visualContainer ")][1]',
    'xpath=ancestor::*[@role="group"][1]',
)
_ROW_JS = """(root, needle) => {
    const marks = /[\\u200e\\u200f\\u202a-\\u202c]/g;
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
}"""
_ROW_PAIR_JS = """(root, needle) => {
    const marks = /[\\u200e\\u200f\\u202a-\\u202c]/g;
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
}"""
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


_OMIT = _Omit()


def _plain(raw) -> str:
    text = "" if raw is None else str(raw)
    for mark in _BIDI:
        text = text.replace(mark, "")
    return text.strip()


def _fold(raw) -> str:
    return _plain(raw).replace("\u05f4", '"').replace("״", '"')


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
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except Exception:
            pass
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
                try:
                    spans = frame.locator("span.textRun").get_by_text(variant, exact=True)
                    count = spans.count()
                except Exception as exc:
                    miss = exc
                    continue
                for index in range(count):
                    span = spans.nth(index)
                    try:
                        if not span.is_visible():
                            continue
                        text = _plain(span.inner_text(timeout=1000))
                    except Exception as exc:
                        miss = exc
                        continue
                    if _fold(text) != _fold(variant):
                        continue
                    try:
                        found = span.evaluate(script)
                    except Exception as exc:
                        miss = exc
                        continue
                    if not found:
                        miss = RuntimeError(
                            "filter dropdown was not paired with the caption"
                        )
                        continue
                    live = _plain(found)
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
            timeout_ms=self.timeout,
        )

    def _select_filter_value(self, slicer: Slicer, slicer_id: str, selected: str) -> None:
        """Open the dropdown through Slicer and retry once if the option list misses."""
        self.page.mouse.move(8, 8, steps=6)
        try:
            slicer.select(slicer_id, selected)
            return
        except Exception:
            self.page.keyboard.press("Escape")
            self.page.mouse.move(8, 8, steps=6)
            self.wait_for_dashboard_idle()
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
            try:
                combos = frame.get_by_role("combobox")
                count = combos.count()
            except Exception:
                continue
            for title_box in titles:
                combo = self._row_combobox(combos, count, title_box)
                if combo is None:
                    continue
                try:
                    live = _plain(combo.get_attribute("aria-label") or "")
                except Exception:
                    live = ""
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
        try:
            hit = report.get_by_role(role, name=name, exact=True)
            if hit.count() > 0 and hit.first.is_visible():
                return report
        except Exception:
            pass
        for frame in self.page.frames:
            try:
                hit = frame.get_by_role(role, name=name, exact=True)
                if hit.count() == 0 or not hit.first.is_visible():
                    continue
                element = frame.frame_element()
                element.evaluate(
                    "node => node.setAttribute('data-marsal-frame', '1')"
                )
                return report.frame_locator("iframe[data-marsal-frame='1']")
            except Exception:
                continue
        return None

    def _caption_boxes(self, frame, name: str) -> list[dict]:
        """Boxes of text visuals whose own text is ``name``."""
        boxes: list[dict] = []
        for variant in self._quote_variants(name):
            try:
                titles = frame.locator(".visual-textbox").get_by_text(variant, exact=True)
                count = min(titles.count(), 6)
            except Exception:
                continue
            for index in range(count):
                title = titles.nth(index)
                try:
                    if not title.is_visible():
                        continue
                    box = title.bounding_box()
                except Exception:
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
            try:
                if not combo.is_visible():
                    continue
                if (combo.get_attribute("aria-label") or "") == "SlicerDate":
                    continue
                box = combo.bounding_box()
            except Exception:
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
                try:
                    if locator.first.is_visible(timeout=1200):
                        return variant
                except Exception:
                    continue
        # Wrapped titles keep the same words with a line break between them.
        for variant in self._quote_variants(text):
            parts = [part for part in variant.split() if part]
            if len(parts) < 2:
                continue
            pattern = re.compile(r"\s+".join(re.escape(part) for part in parts))
            locator = host.get_by_text(pattern)
            try:
                if locator.first.is_visible(timeout=1200):
                    return variant
            except Exception:
                continue
        return None

    def _title_node(self, title: str) -> Locator | None:
        """Visible title node, including a title wrapped across lines."""
        frame = self._report_frame()
        shown = self._matching_text(title)
        if shown is None:
            return None
        exact = frame.get_by_text(shown, exact=True)
        try:
            if exact.first.is_visible(timeout=800):
                return exact.first
        except Exception:
            pass
        parts = [part for part in shown.split() if part]
        if len(parts) >= 2:
            pattern = re.compile(r"\s+".join(re.escape(part) for part in parts))
            wrapped = frame.get_by_text(pattern)
            try:
                if wrapped.first.is_visible(timeout=800):
                    return wrapped.first
            except Exception:
                pass
        loose = frame.get_by_text(shown, exact=False)
        try:
            if loose.first.is_visible(timeout=800):
                return loose.first
        except Exception:
            pass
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
        try:
            count = min(groups.count(), 40)
        except Exception:
            return None
        best = None
        best_len = 10**9
        folded_needles = [_fold(item) for item in needles]
        for index in range(count):
            group = groups.nth(index)
            try:
                if not group.is_visible():
                    continue
                text = _fold(group.inner_text(timeout=800))
            except Exception:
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
        try:
            count = min(groups.count(), 40)
        except Exception:
            return None
        best = None
        best_len = 10**9
        wants = [_fold(item) for item in self._quote_variants(needle)]
        for index in range(count):
            group = groups.nth(index)
            try:
                if not group.is_visible():
                    continue
                text = _plain(group.inner_text(timeout=800))
            except Exception:
                continue
            folded = _fold(text)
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
        try:
            count = min(groups.count(), 8)
        except Exception:
            count = 0
        folded_titles = [_fold(item) for item in self._quote_variants(title)]
        best = None
        best_len = 10**9
        for index in range(count):
            group = groups.nth(index)
            try:
                text = _plain(group.inner_text(timeout=1000))
            except Exception:
                continue
            folded = _fold(text)
            if not any(item and item in folded for item in folded_titles):
                # Wrapped titles split across lines still share the same words.
                words = [word for word in _fold(title).split() if word]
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
        try:
            text = _plain(scope.inner_text(timeout=1000))
        except Exception:
            text = ""
        if "%" in text:
            return scope
        try:
            parents = scope.locator("xpath=ancestor::*[@role='group']")
            count = min(parents.count(), 8)
        except Exception:
            return scope
        folded_titles = [_fold(item) for item in self._quote_variants(title)]
        best = None
        best_len = 10**9
        for index in range(count):
            group = parents.nth(index)
            try:
                parent_text = _plain(group.inner_text(timeout=1000))
            except Exception:
                continue
            if "%" not in parent_text or len(parent_text) > 1200:
                continue
            folded = _fold(parent_text)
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
            pattern = re.compile(re.escape(named))
            frame = self._report_frame()
            group = frame.get_by_role("group", name=pattern)
            button = frame.get_by_role("button", name=pattern)
            try:
                if button.count() > 0:
                    node = button.first
                elif group.count() > 0:
                    node = group.first
            except Exception:
                return None
            if node is None:
                return None
        for xpath in _VISUAL_XPATH:
            try:
                found = node.locator(xpath)
                if found.count() > 0:
                    return found.first
            except Exception:
                continue
        return node

    def _date_fields(self, label: str) -> tuple[Locator, Locator]:
        """Start field then end field, in DOM order, on the row under ``label``."""
        for frame in self.page.frames:
            title_box = self._title_box(frame, label)
            if title_box is None:
                continue
            locator = frame.locator("input, textarea, [role='textbox']")
            try:
                count = locator.count()
            except Exception:
                continue
            slots: list[tuple[int, Locator]] = []
            for index in range(count):
                field = locator.nth(index)
                try:
                    if not field.is_visible():
                        continue
                    shown = _plain(self._displayed(field)).strip()
                    box = field.bounding_box()
                except Exception:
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
            try:
                titles = frame.get_by_text(variant, exact=True)
                count = min(titles.count(), 6)
            except Exception:
                continue
            for index in range(count):
                title = titles.nth(index)
                try:
                    if not title.is_visible():
                        continue
                    box = title.bounding_box()
                except Exception:
                    continue
                if box is not None:
                    return box
        return None

    def _write_input(self, field: Locator, value: str) -> None:
        """Type a date into the field. A click opens the calendar; Escape closes it."""
        token = str(value)
        if token and _fold(token) in _fold(self._displayed(field)):
            return
        box = field.bounding_box()
        if box is None:
            raise _anchor("dashboard.right_sidebar.date_range")
        self.page.mouse.click(
            box["x"] + box["width"] / 2,
            box["y"] + box["height"] / 2,
            click_count=3,
        )
        self.page.keyboard.press("Control+A")
        self.page.keyboard.type(token)
        self.page.keyboard.press("Enter")
        self.page.keyboard.press("Escape")
        self.wait_for_dashboard_idle()

    def _displayed(self, field: Locator) -> str:
        for reader in (
            lambda: field.input_value(timeout=2000),
            lambda: field.inner_text(timeout=2000),
            lambda: field.get_attribute("aria-label") or "",
        ):
            try:
                text = _plain(reader())
            except Exception:
                continue
            if text:
                return text
        return ""

    def _shown_token(self, displayed: str, token: str) -> str:
        folded = _fold(displayed)
        for variant in self._quote_variants(token):
            if _fold(variant) in folded:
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
        self.page.keyboard.press("Escape")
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
            try:
                visible = control.first.is_visible(timeout=3000)
            except Exception:
                visible = False
            if not visible:
                raise _anchor(path)
            try:
                shown = _plain(control.first.inner_text(timeout=2000))
            except Exception:
                shown = ""
            if not any(_fold(variant) in _fold(shown) for variant in self._quote_variants(selected)):
                self._select_filter_value(slicer, slicer_id, selected)
                self.page.keyboard.press("Escape")
                self.page.mouse.move(8, 8, steps=6)
                self.wait_for_dashboard_idle()

    def _kpi(self) -> KPI:
        return KPI(self.page, self._report_frame(), self.timeout)

    def _chart(self) -> Chart:
        return Chart(self.page, self._report_frame(), self.timeout)

    def _tables(self) -> VisualTable:
        return VisualTable(self.page, self._report_frame(), self.timeout)

    def _echo(self, node: dict) -> dict:
        return {key: node[key] for key in _ECHO if key in node}

    def _control_visible(self, label: str) -> bool:
        frame = self._report_frame()
        for variant in self._quote_variants(label):
            for role in ("button", "link"):
                locator = frame.get_by_role(role, name=variant, exact=True)
                try:
                    if locator.first.is_visible(timeout=1500):
                        return True
                except Exception:
                    continue
            locator = frame.get_by_text(variant, exact=True)
            try:
                if locator.first.is_visible(timeout=800):
                    return True
            except Exception:
                continue
        return False

    def _read_button(self, node: dict):
        label = str(node.get("label") or "")
        if not label or not self._control_visible(label):
            return _OMIT
        echoed = self._echo(node)
        echoed["label"] = node.get("label")
        return echoed

    def _report_surface_frames(self):
        """Dashboard iframe and frames nested inside it, not the portal page."""
        dashboard = None
        try:
            element = self._dashboard_iframe().element_handle()
            if element is not None:
                dashboard = element.content_frame()
        except Exception:
            dashboard = None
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
        try:
            return bool(image.evaluate(_CHART_IMAGE_JS))
        except Exception:
            return False

    def _combobox_boxes(self) -> list[dict]:
        """Boxes of visible filter comboboxes in the report frame."""
        boxes: list[dict] = []
        locator = self._report_frame().get_by_role("combobox")
        try:
            count = locator.count()
        except Exception:
            return boxes
        for index in range(count):
            item = locator.nth(index)
            try:
                if not item.is_visible():
                    continue
                box = item.bounding_box()
            except Exception:
                continue
            if box:
                boxes.append(box)
        return boxes

    def _horizontal_gap(self, image: Locator, boxes: list[dict]) -> float:
        """Distance on X between an image center and the nearest combobox."""
        try:
            box = image.bounding_box()
        except Exception:
            box = None
        if not box:
            return float("inf")
        center = box["x"] + box["width"] / 2
        return min(abs(center - (item["x"] + item["width"] / 2)) for item in boxes)

    def _sidebar_logo(self) -> Locator:
        """The sidebar ``div.imageContainer img``. Its text is not the brand."""
        visible: list[Locator] = []
        for root in self._report_surface_frames():
            locator = root.locator("div.imageContainer img")
            try:
                count = locator.count()
            except Exception:
                continue
            for index in range(count):
                item = locator.nth(index)
                try:
                    if item.is_visible():
                        visible.append(item)
                except Exception:
                    continue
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
        try:
            value = logo.evaluate(_LOGO_WIDTH_JS, timeout=self.timeout)
            return int(value or 0)
        except Exception:
            return 0

    def _require_sidebar_logo(self) -> None:
        """Fail the brand read when the sidebar image is hidden or unloaded."""
        logo = self._sidebar_logo()
        visible = False
        try:
            expect(logo).to_be_visible(timeout=self.timeout)
            visible = True
        except Exception:
            visible = False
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
            try:
                chunks.append(root.locator("body").inner_text(timeout=self.timeout))
            except Exception:
                continue
        plain = "\n".join(chunks)
        for mark in _BIDI:
            plain = plain.replace(mark, "")
        plain = plain.strip()
        folded = plain.replace("\u05f4", '"').replace("״", '"')
        needle = _fold(text)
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
                    try:
                        count = min(locator.count(), 6)
                    except Exception:
                        continue
                    for index in range(count):
                        node = locator.nth(index)
                        try:
                            if not node.is_visible():
                                continue
                            raw = _plain(node.inner_text(timeout=1500))
                        except Exception:
                            continue
                        if _fold(raw) == _fold(variant):
                            return raw or variant
        return None

    def _read_date_values(self, node: dict) -> dict:
        label = str(node.get("label") or "")
        try:
            start_field, end_field = self._date_fields(label)
        except AssertionError:
            return {}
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
            try:
                control = self._slicer_for(slicer_id, role_name).control(slicer_id)
                displayed = _plain(control.first.inner_text(timeout=2000))
            except Exception:
                displayed = ""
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
        try:
            parents = scope.locator("xpath=ancestor::*[@role='group']")
            count = min(parents.count(), 5)
        except Exception:
            count = 0
        for index in range(count):
            hosts.append(parents.nth(index))
        return hosts

    def _row_text(self, needle: str, scope: Locator | None) -> str:
        hosts = self._row_hosts(scope)
        for variant in self._quote_variants(needle):
            for index, host in enumerate(hosts):
                paired = ""
                try:
                    paired = str(host.evaluate(_ROW_PAIR_JS, variant) or "")
                except Exception:
                    paired = ""
                if paired and self._numbers_after(paired, [variant]):
                    return paired
                # A stacked card host paints one leftover number. A chart host
                # has many, so keep the ancestor pair walk for those visuals.
                if index == 0:
                    host_text = ""
                    try:
                        host_text = _plain(host.inner_text(timeout=1500))
                    except Exception:
                        host_text = ""
                    host_numbers = (
                        self._numbers_after(host_text, [variant]) if host_text else []
                    )
                    if len(host_numbers) == 1:
                        try:
                            painted = str(host.evaluate(_ROW_JS, variant) or "")
                        except Exception:
                            painted = ""
                        if painted and self._numbers_after(painted, [variant]):
                            return painted
            host = hosts[0]
            try:
                text = host.evaluate(_ROW_JS, variant)
            except Exception:
                text = ""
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
            try:
                if frame.get_by_role("button", name=pattern).count() > 0:
                    return variant
                if frame.get_by_role("group", name=pattern).count() > 0:
                    return variant
            except Exception:
                continue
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
        try:
            text = node.evaluate(
                """el => {
                    let current = el.parentElement;
                    while (current) {
                        const cards = current.querySelectorAll('.visual-card');
                        const body = current.innerText || '';
                        if (cards.length === 1 && /\\d/.test(body)) {
                            return body;
                        }
                        current = current.parentElement;
                    }
                    return '';
                }"""
            )
        except Exception:
            text = ""
        numbers = self._numbers_after(_plain(text), [title])
        if not numbers:
            return None
        return self._parse_metric_token(numbers[0])

    def _metric_card_number(self, title: str):
        """Number painted on the metric visual. A shown 0 stays 0."""
        container = self._visual_container(title)
        text = ""
        if container is not None:
            try:
                text = _plain(container.inner_text(timeout=2000))
            except Exception:
                text = ""
            if not text:
                text = self._row_text(title, container)
        numbers = self._numbers_after(text, [title]) if text else []
        if not numbers and container is not None:
            try:
                images = container.locator("img")
                count = min(images.count(), 8)
            except Exception:
                count = 0
            for index in range(count):
                try:
                    label = _plain(images.nth(index).get_attribute("aria-label") or "")
                except Exception:
                    continue
                numbers = self._numbers_after(label, [title])
                if numbers:
                    break
        if numbers:
            return self._parse_metric_token(numbers[0])
        # Title textboxes and value cards are sometimes separate visuals.
        return self._card_value_under_title(title)

    def _kpi_value(self, title: str):
        shown = self._matching_text(title)
        named = self._named_kpi_variant(title)
        if shown is None and named is None:
            return _OMIT
        if named:
            kpi = self._kpi()
            try:
                return kpi.number(named)
            except ValueError:
                try:
                    text = kpi.read_text(named)
                except Exception:
                    text = ""
                if text:
                    return text
            except Exception:
                pass
        # Some metric cards show the title and value without a KPI role name.
        number = self._metric_card_number(title)
        if number is not None:
            return number
        return ""

    def _info_visible(self, title: str) -> bool:
        container = self._paired_scope(title) or self._visual_container(title)
        if container is None:
            return False
        variants = {_fold(item) for item in self._quote_variants(title)}
        for role in ("button", "img"):
            locator = container.get_by_role(role)
            try:
                count = min(locator.count(), 12)
            except Exception:
                continue
            for index in range(count):
                item = locator.nth(index)
                try:
                    if not item.is_visible(timeout=500):
                        continue
                    name = _fold(
                        item.get_attribute("aria-label")
                        or item.get_attribute("title")
                        or ""
                    )
                except Exception:
                    continue
                if name and name not in variants:
                    return True
        return False

    def _nonempty_visual(self, title: str) -> bool:
        container = self._visual_container(title)
        if container is None:
            return False
        try:
            text = _plain(container.inner_text(timeout=2000))
        except Exception:
            text = ""
        for variant in self._quote_variants(title):
            text = text.replace(variant, " ")
        if _plain(text):
            return True
        try:
            if container.locator("svg, img, canvas, path").count() > 0:
                return True
        except Exception:
            pass
        # Title textboxes and chart marks are sometimes separate visuals.
        node = self._title_node(title)
        if node is None:
            return False
        try:
            return bool(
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
            )
        except Exception:
            return False

    def _same_ident(self, actual, expected) -> bool:
        if isinstance(expected, bool):
            return actual is expected
        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
            digits = (
                _plain(actual)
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
        return _fold(actual) == _fold(expected)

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
            return _OMIT
        needle = str(pairs[0][1])
        text = self._row_text(needle, scope)
        if not text:
            return _OMIT
        result = self._echo(gold)
        for key, value in pairs:
            if key in _ECHO:
                result[key] = value
            else:
                result[key] = value if self._same_ident(text, value) or _fold(str(value)) in _fold(text) else text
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
            values = [_plain(value) for value in raw.values()]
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
        wanted = _fold(header)
        for key, value in raw.items():
            if _fold(key) == wanted:
                return _plain(value)
        return ""

    def _chart_rows(self, title: str, golden_rows: list) -> list[dict] | None:
        shown = self._matching_text(title)
        if shown is None or not golden_rows or not isinstance(golden_rows[0], dict):
            return None
        try:
            reading = self._chart().read(shown)
        except Exception:
            return None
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
            if read is _OMIT:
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
                except Exception:
                    data = []
        else:
            chart_rows = self._chart_rows(title, rows)
            if chart_rows is None:
                visible_rows = self._visible_rows(title, rows)
                if visible_rows is not None:
                    data = visible_rows
                else:
                    try:
                        data = self._table_rows(title, [], sample) if sample else []
                    except Exception:
                        data = []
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
            return _OMIT
        if chart_type == "metric_card" and has_value:
            value = self._kpi_value(title)
            if value is _OMIT:
                return _OMIT
            result = self._echo(node)
            result["value"] = value
            if node.get("has_info_icon") is True:
                result["has_info_icon"] = self._info_visible(title)
            return result
        if has_data:
            if title and self._visual_container(title) is None:
                return _OMIT
            return self._read_data_visual(node)
        if has_items or has_value or "total" in node or "percentage" in node:
            return self._read_card(node)
        walked = self._read_mapping(node, "")
        return walked

    def _read_card(self, node: dict) -> dict:
        title = str(node.get("title") or "")
        scope = self._paired_scope(title) if title else None
        if title and scope is None:
            return _OMIT
        measure_keys = self._measure_keys(node)
        if title and "percentage" in measure_keys:
            scope = self._percent_scope(title, scope)
        result = self._echo(node)
        if measure_keys and title:
            text = ""
            try:
                text = _plain(scope.inner_text(timeout=2000)) if scope is not None else ""
            except Exception:
                text = ""
            numbers = self._numbers_after(text, [title])
            if not numbers:
                paired = self._card_value_under_title(title)
                if paired is not None:
                    numbers = [str(paired)]
            if not numbers and measure_keys == ["value"]:
                value = self._kpi_value(title)
                if value is not _OMIT and value != "":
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
                if read is not _OMIT:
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
                if read is _OMIT:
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
                    if button is not _OMIT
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
            if read is _OMIT:
                continue
            result[key] = read
        return result

    def read_dashboard(self, block: dict) -> dict:
        """One reading in the shape of the dashboard block. Does not compare."""
        if not isinstance(block, dict):
            return {}
        return self._read_mapping(block, "dashboard")
