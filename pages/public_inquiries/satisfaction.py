"""Satisfaction tab controls and survey readers."""

from __future__ import annotations

import re
import time
from playwright.sync_api import FrameLocator, Locator, expect
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from core.text import normalize_text, render_bidi_patterns
from pages.public_inquiries.helpers import CELL_TEXT


# Runs in the report iframe. Returns one state per survey section. A spinner
# counts only inside the card that does not also contain another section title.
_SURVEY_REGION_JS = render_bidi_patterns("""() => {
    const norm = (value) => (value || "").replace(/[{{bidi:standard}}]/g, "").replace(/\\s+/g, " ").trim();
    const visible = (el) => {
        if (!el || el.getAttribute("aria-hidden") === "true") return false;
        if (el.getAttribute("role") === "tooltip" || el.closest("[role='tooltip']")) return false;
        const style = window.getComputedStyle(el);
        if (style.display === "none" || style.visibility === "hidden") return false;
        const box = el.getBoundingClientRect();
        return box.width >= 1 && box.height >= 1;
    };
    const groups = [
        ["phone_center", ["מוקד טלפוני"]],
        ["written_response", ["מענה כתוב"]],
        ["quality_control", ["בקרת איכות", "אחוז תקינות", "שיחות שנבדקו"]],
    ];
    const metricOf = (el) => {
        const label = norm(el.getAttribute && el.getAttribute("aria-label") || "");
        const labelled = label.match(/(\\d[\\d,]*(?:\\.\\d+)?%?|לא ידוע|אין מידע)\\s*\\.?$/);
        if (labelled) return labelled[1];
        const text = norm(el.innerText || el.textContent || "");
        return /^(?:\\d[\\d,]*(?:\\.\\d+)?%?|לא ידוע|אין מידע)$/.test(text) ? text : "";
    };
    const findTitle = (aliases) => {
        const headingSelector = "h1,h2,h3,h4,h5,h6,[role='heading']";
        for (const title of aliases) {
            const headings = Array.from(document.body.querySelectorAll(headingSelector)).filter((el) => {
                if (!visible(el) || (el.closest && el.closest("a"))) return false;
                const text = norm(el.innerText || el.textContent || "");
                return text === title || text.includes(title);
            });
            headings.sort((left, right) => {
                const a = left.getBoundingClientRect();
                const b = right.getBoundingClientRect();
                return (a.width * a.height) - (b.width * b.height);
            });
            if (headings.length) return headings[0];
            const exact = Array.from(document.body.querySelectorAll("div,span,p,text")).filter((el) => {
                if (!visible(el) || (el.closest && el.closest("a"))) return false;
                const text = norm(el.innerText || el.textContent || "");
                return text === title;
            });
            exact.sort((left, right) => {
                const a = left.getBoundingClientRect();
                const b = right.getBoundingClientRect();
                return (a.width * a.height) - (b.width * b.height);
            });
            if (exact.length) return exact[0];
        }
        return null;
    };
    const cardOf = (titleNode, foreign) => {
        let chosen = titleNode;
        let node = titleNode.parentElement;
        while (node && node !== document.body) {
            const text = norm(node.innerText || node.textContent || "");
            if (foreign.some((title) => text.includes(title))) break;
            chosen = node;
            node = node.parentElement;
        }
        return chosen;
    };
    const metricUnder = (titleNode) => {
        const label = titleNode.getBoundingClientRect();
        const labelCenter = label.x + label.width / 2;
        const labelCy = label.y + label.height / 2;
        let best = "";
        let bestScore = 1e9;
        for (const node of document.body.querySelectorAll("*")) {
            if (!visible(node)) continue;
            const text = metricOf(node);
            if (!text) continue;
            const rect = node.getBoundingClientRect();
            const dx = Math.abs((rect.x + rect.width / 2) - labelCenter);
            const dy = (rect.y + rect.height / 2) - labelCy;
            if (dx > 180 || dy < -40 || dy > 140) continue;
            const score = Math.abs(dy) + dx;
            if (score < bestScore) {
                bestScore = score;
                best = text;
            }
        }
        return best;
    };
    const result = {};
    for (const [key, aliases] of groups) {
        const foreign = groups
            .filter(([other]) => other !== key)
            .map(([, otherAliases]) => otherAliases[0]);
        const titleNode = findTitle(aliases);
        if (!titleNode) {
            result[key] = "absent";
            continue;
        }
        const card = cardOf(titleNode, foreign);
        const spinning = Array.from(card.querySelectorAll("[class*='spinner'], [aria-busy='true']")).some(visible);
        if (spinning) {
            result[key] = "loading";
            continue;
        }
        const metric = metricUnder(titleNode);
        result[key] = metric ? ("settled:" + metric) : "empty";
    }
    return result;
}""")


def _looks_like_metric(line: str) -> bool:
    """True when a survey line is a number or a known empty-state phrase."""
    text = line.strip()
    if text in ("לא ידוע", "אין מידע"):
        return True
    return bool(re.search(r"\d", text))


class _SatisfactionView(dict):
    """Lazy satisfaction map. Chart keys do not classify survey cards."""

    def __init__(self, page: "PublicInquiriesPage"):
        super().__init__()
        self._page = page

    def __getitem__(self, key: str):
        if key not in self:
            dict.__setitem__(self, key, self._page._satisfaction_section(key))
        return dict.__getitem__(self, key)


class PublicInquiriesSatisfaction:
    """Satisfaction tab controls and survey readers."""

    def select_satisfaction_tab(self, label: str) -> None:
        """Select a courtesy-question tab such as the YAML active_tab. Does not load YAML."""
        locator = self._satisfaction_tab_locator(label)
        expect(locator).to_be_visible(timeout=self.timeout)
        self._click_satisfaction_control(locator)
        self._selected_satisfaction_question = self._SATISFACTION_TAB_QUESTIONS.get(label)
        self._hide_satisfaction_spinner()
        expect(self._iframe_phrase_locator(label)).to_be_visible(timeout=self.timeout)

    def _satisfaction_tab_locator(self, label: str) -> Locator:
        """Exact visible courtesy sub-tab in the report frame.

        Search order is tab, button, link, then exact text. Each candidate
        must be visible. A host that contains the service-reception section
        is preferred. Hidden nodes and tooltips are not candidates. This is
        not the page-rail control.
        """

        def match_in(scope: Locator | FrameLocator) -> Locator | None:
            candidates = (
                scope.get_by_role("tab", name=label, exact=True),
                scope.get_by_role("button", name=label, exact=True),
                scope.get_by_role("link", name=label, exact=True),
                scope.get_by_text(label, exact=True),
            )
            for candidate in candidates:
                visible = candidate.filter(visible=True)
                if self.retry_with_backoff(lambda _retry_step: (visible.count() == 0), description=f"PublicInquiriesPage.match_in: read for scope={redact_read_error(scope)}", retry_on=(PlaywrightError,)):
                    continue
                return self._first_outside_tooltip(visible)
            return None

        frame = self._report_frame()
        host: Locator | None
        try:
            host = self._visual_container(self._SATISFACTION_SECTION_TITLE)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # The satisfaction section may have no dedicated host; search the report frame.
            host = None
        if host is not None:
            found = match_in(host)
            if found is not None:
                return found
        found = match_in(frame)
        if found is not None:
            return found
        return self._first_outside_tooltip(
            frame.get_by_text(label, exact=True).filter(visible=True)
        )

    def _click_satisfaction_control(self, label_node: Locator) -> None:
        """Click the button surface that covers this visible label.

        The text run is visible, and a transparent path over it receives the
        pointer. The fill whose box contains the label center is the control.
        A label with no covering fill is clicked directly.
        """
        box = None
        box = self.retry_with_backoff(
            lambda _retry_step: (label_node.bounding_box(timeout=1_000)),
            description=f"PublicInquiriesPage._click_satisfaction_control: read for label_node={redact_read_error(label_node)}",
            retry_on=(PlaywrightError,),
        )
        fill = self._button_fill_over(box) if box is not None else None
        if fill is not None:
            fill.click(force=True)
            return
        label_node.click(force=True)

    def _button_fill_over(self, box: dict) -> Locator | None:
        """Visible button fill in the report frame that contains this box."""
        fills = self._report_frame().locator(".ui-role-button-fill").filter(visible=True)
        count = self.retry_with_backoff(
            lambda _retry_step: (min(fills.count(), 30)),
            description=f"PublicInquiriesPage._button_fill_over: read for box={redact_read_error(box)}",
            retry_on=(PlaywrightError,),
        )
        center_x = box["x"] + box["width"] / 2
        center_y = box["y"] + box["height"] / 2
        best = None
        best_area = None
        for index in range(count):
            fill = fills.nth(index)
            fill_box = self.retry_with_backoff(
                lambda _retry_step: (fill.bounding_box(timeout=500)),
                description=f"PublicInquiriesPage._button_fill_over: read for box={redact_read_error(box)}",
                retry_on=(PlaywrightError,),
            )
            if fill_box is None or fill_box["width"] < 1 or fill_box["height"] < 1:
                continue
            inside_x = fill_box["x"] <= center_x <= fill_box["x"] + fill_box["width"]
            inside_y = fill_box["y"] <= center_y <= fill_box["y"] + fill_box["height"]
            if not inside_x or not inside_y:
                continue
            area = fill_box["width"] * fill_box["height"]
            if best_area is None or area < best_area:
                best = fill
                best_area = area
        return best

    def _hide_satisfaction_spinner(self) -> None:
        """Hide a visible spinner in the service-reception section.

        When that section has no visual host, hide a visible spinner in the
        report frame instead. A missing spinner is not a failure.
        """
        try:
            scope: Locator | FrameLocator = self._visual_container(self._SATISFACTION_SECTION_TITLE)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # Without a dedicated section host, check for the spinner in the report frame.
            scope = self._report_frame()
        spinner = scope.locator("[class*='spinner'], [aria-busy='true']").filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description='PublicInquiriesPage._hide_satisfaction_spinner: read for spinner', retry_on=(PlaywrightError, AssertionError,)):
            expect(spinner.first).to_be_hidden(timeout=self.timeout)

    def _wait_for_survey_cards(self) -> None:
        """Classify each survey card. A titled card that is still loading raises."""
        self._wait_for_survey_regions()

    def _wait_for_survey_regions(self) -> None:
        """Poll per-card states until two reads match.

        ``absent`` and ``empty`` may stabilize. ``loading``, a changing metric,
        or a missing report frame raises ``Survey cards did not settle``.
        """
        body = self._report_frame().locator("body")
        deadline = time.monotonic() + (self.timeout / 1000)
        previous = None
        latest = None
        while True:
            latest = self.retry_with_backoff(
                lambda _retry_step: (body.evaluate(_SURVEY_REGION_JS)),
                description='PublicInquiriesPage._wait_for_survey_regions: read for body',
                retry_on=(PlaywrightError,),
            )
            stable = (
                isinstance(latest, dict)
                and latest == previous
                and all(not str(value).startswith("loading") for value in latest.values())
            )
            if stable:
                return
            if time.monotonic() >= deadline:
                raise AssertionError("Survey cards did not settle")
            previous = latest
            time.sleep(0.25)

    def _hide_card_spinner(self, title: str) -> None:
        """Hide a visible spinner inside the visual that contains this title."""
        try:
            container = self._visual_container(title)
        except (ReadError, LoadTimeoutError):
            raise
        except AssertionError:
            # An absent card has no spinner; the card reader reports a missing required card.
            return
        spinner = container.locator("[class*='spinner'], [aria-busy='true']").filter(visible=True)
        if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description=f"PublicInquiriesPage._hide_card_spinner: read for title={redact_read_error(title)}", retry_on=(PlaywrightError, AssertionError,)):
            expect(spinner.first).to_be_hidden(timeout=self.timeout)

    def _expect_survey_metrics_settled(self) -> None:
        """Poll until each survey card is stable. A loading card still raises."""
        self._wait_for_survey_regions()

    def read_satisfaction(self) -> dict:
        """Survey cards plus the distributions and channel charts currently on screen.

        Chart keys do not wait for the survey cards. The summary key classifies
        each card and raises when a titled card is still loading.
        """
        return _SatisfactionView(self)

    def _satisfaction_section(self, key: str):
        """One satisfaction block. Only the summary waits on survey cards."""
        if key == "surveys_summary":
            self._wait_for_survey_regions()
            return self._read_surveys_summary()
        if key == "message_reception":
            return {
                "question": "האם המידע שהתקבל סייע",
                "responses": self._read_category_chart("message_reception", "level"),
            }
        if key == "service_reception":
            question = getattr(self, "_selected_satisfaction_question", None) or (
                "האם השירות שהתקבל היה אדיב"
            )
            return {
                "question": question,
                "responses": self._read_category_chart("service_reception", "level"),
            }
        if key == "leading_contact_channels":
            return self._read_category_chart("leading_contact_channels", "channel")
        if key == "platforms_breakdown":
            return self._read_category_chart("platforms_breakdown", "platform")
        raise KeyError(key)

    def _read_surveys_summary(self) -> dict:
        summary: dict = {}
        for section, titles in self._SURVEY_SECTIONS.items():
            title = self._first_visible_title(titles)
            text = self._survey_section_text(title) if title is not None else ""
            block: dict[str, str] = {}
            for field, labels in self._SURVEY_LABELS.items():
                if section == "quality_control" and field in ("surveys_sent", "surveys_filled"):
                    continue
                if section != "quality_control" and field in (
                    "valid_calls_checked",
                    "validity_percentage",
                ):
                    continue
                value = self._value_after_label(text, labels)
                if value is None and title is not None:
                    value = self._metric_near_label(labels, title)
                if value is not None:
                    block[field] = value
            if block:
                summary[section] = block
        return summary

    def _metric_near_label(self, labels: tuple[str, ...], anchor: str) -> str | None:
        """Value painted under a survey label. The number often sits in a sibling visual."""
        frame = self._report_frame()
        anchor_box = self.retry_with_backoff(
            lambda _retry_step: (self._first_outside_tooltip(
                frame.get_by_role(
                    "heading", name=re.compile(re.escape(anchor))
                ).filter(visible=True)
            ).bounding_box()),
            description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
            retry_on=(PlaywrightError,),
        )
        if anchor_box is None:
            anchor_box = self.retry_with_backoff(
                lambda _retry_step: (self._first_outside_tooltip(
                    frame.get_by_text(anchor, exact=False).filter(visible=True)
                ).bounding_box()),
                description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
                retry_on=(PlaywrightError,),
            )
        if anchor_box is None:
            return None
        best_value = None
        best_distance = None
        for label in sorted(labels, key=len, reverse=True):
            nodes = frame.get_by_text(label, exact=True).filter(visible=True)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                label_node = nodes.nth(index)
                if not self._node_is_paintable(label_node):
                    continue
                box = self.retry_with_backoff(
                    lambda _retry_step: (label_node.bounding_box()),
                    description=f"PublicInquiriesPage._metric_near_label: read for labels={redact_read_error(labels)}",
                    retry_on=(PlaywrightError,),
                )
                if box is None:
                    continue
                # A label above this heading belongs to the previous card.
                dy = box["y"] - anchor_box["y"]
                if dy < -30:
                    continue
                distance = dy + abs(box["x"] - anchor_box["x"])
                if distance > 320:
                    continue
                if best_distance is not None and distance >= best_distance:
                    continue
                value = self._metric_under_box(label_node)
                if not value:
                    continue
                best_distance = distance
                best_value = value
        return best_value

    def _metric_under_box(self, label_node: Locator) -> str | None:
        """Short metric painted just under a label. Both boxes are measured in the iframe."""
        hits = self.retry_with_backoff(
            lambda _retry_step: (label_node.evaluate(
                """(el) => {
                    const label = el.getBoundingClientRect();
                    const labelCenter = label.x + label.width / 2;
                    const labelBottom = label.y + label.height;
                    const hidden = (node) => {
                        if (!node || node.getAttribute("aria-hidden") === "true") return true;
                        if (node.getAttribute("role") === "tooltip" || node.closest("[role='tooltip']")) return true;
                        const style = window.getComputedStyle(node);
                        if (style.display === "none" || style.visibility === "hidden") return true;
                        const rect = node.getBoundingClientRect();
                        return rect.width < 2 || rect.height < 2;
                    };
                    const hits = [];
                    const root = el.ownerDocument.body;
                    for (const node of root.querySelectorAll('*')) {
                        if (hidden(node)) continue;
                        const text = (node.innerText || '').trim();
                        if (!text || text.length > 24 || text.includes('\\n')) continue;
                        if (!/^(\\d[\\d,]*|לא ידוע|אין מידע)$/.test(text)) continue;
                        const rect = node.getBoundingClientRect();
                        if (rect.width < 2 || rect.height < 2) continue;
                        const center = rect.x + rect.width / 2;
                        const dy = rect.y - labelBottom;
                        if (Math.abs(center - labelCenter) > 80) continue;
                        if (dy < -30 || dy > 70) continue;
                        hits.push({text, dy});
                    }
                    return hits;
                }"""
            )),
            description=f"PublicInquiriesPage._metric_under_box: read for label_node={redact_read_error(label_node)}",
            retry_on=(PlaywrightError,),
        )
        if not hits:
            return None
        hits.sort(key=lambda item: item["dy"] if item["dy"] >= 0 else 1_000 + abs(item["dy"]))
        return str(hits[0]["text"])

    def _value_after_label(self, text: str, labels: tuple[str, ...]) -> str | None:
        """Metric on the label's line, the next line, or the previous line."""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        ordered = tuple(sorted(labels, key=len, reverse=True))
        for index, line in enumerate(lines):
            for label in ordered:
                if label not in line:
                    continue
                rest = line.split(label, 1)[-1].strip(" :|-")
                if _looks_like_metric(rest):
                    return rest
                if index + 1 < len(lines) and _looks_like_metric(lines[index + 1]):
                    return lines[index + 1]
                if index > 0 and _looks_like_metric(lines[index - 1]):
                    return lines[index - 1]
                break
        return None

    def _visible_block_text(self, node: Locator) -> str:
        """Visible text of one node, skipping tooltips and aria-hidden descendants."""
        raw = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(
                """el => {
                    const hidden = (current) => {
                        if (!current || current.nodeType !== 1) return false;
                        if (current.getAttribute("aria-hidden") === "true") return true;
                        if (current.getAttribute("role") === "tooltip" || current.closest("[role='tooltip']")) return true;
                        const style = window.getComputedStyle(current);
                        return style.display === "none" || style.visibility === "hidden";
                    };
                    const parts = [];
                    const walk = (current) => {
                        if (current.nodeType === 3) {
                            const text = (current.textContent || "").replace(/\\s+/g, " ").trim();
                            if (text) parts.push(text);
                            return;
                        }
                        if (current.nodeType !== 1 || hidden(current)) return;
                        for (const child of current.childNodes) walk(child);
                    };
                    if (hidden(el)) return "";
                    for (const child of el.childNodes) walk(child);
                    return parts.join("\\n");
                }"""
            )),
            description=f"PublicInquiriesPage._visible_block_text: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
        return normalize_text(str(raw or ""), rules=CELL_TEXT)

    def _survey_section_text(self, title: str) -> str:
        """Card text for one survey block, including both metric lines."""
        frame = self._report_frame()
        node = self._first_outside_tooltip(
            frame.get_by_role(
                "heading", name=re.compile(re.escape(title))
            ).filter(visible=True)
        )
        current = next(
            (aliases for aliases in self._SURVEY_SECTIONS.values() if title in aliases),
            (title,),
        )
        others = [
            alias
            for aliases in self._SURVEY_SECTIONS.values()
            for alias in aliases
            if alias not in current
        ]
        chosen = ""
        scoped = ""
        for _ in range(8):
            chosen = self.retry_with_backoff(
                lambda _retry_step: (self._visible_block_text(node)),
                description=f"PublicInquiriesPage._survey_section_text: read for title={redact_read_error(title)}",
                retry_on=(PlaywrightError,),
            )
            if any(other in chosen for other in others):
                break
            scoped = chosen
            has_pair = ("מולאו" in chosen and "נשלחו" in chosen) or (
                "נבדקו" in chosen and "אחוז" in chosen
            )
            has_value = bool(re.search(r"\d", chosen)) or "לא ידוע" in chosen or "אין מידע" in chosen
            parent = node.locator("xpath=..")
            if self.retry_with_backoff(lambda _retry_step: (parent.count() == 0), description=f"PublicInquiriesPage._survey_section_text: read for title={redact_read_error(title)}", retry_on=(PlaywrightError,)):
                break
            node = parent
            if has_pair and has_value and re.search(r"\d", chosen):
                return chosen
        return scoped
