"""Generic Power BI KPI card reader (Layer 2).

Knows how to find a KPI card by its title text inside a report iframe, read the
displayed value, and normalize it for comparison. Does not know any report's
business KPI names. Domain pages / tests supply the (opaque) title string and,
when titles repeat under different sections, an optional opaque scope string.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from playwright.sync_api import FrameLocator, Locator, Page, expect
from playwright.sync_api import Error as PlaywrightError

from config.settings import settings
from core.components.visual import classify_presence, count_data_marks, scope_host

# Invisible bidi marks Power BI injects around Hebrew/RTL values.
_BIDI_MARKS = ("\u200f", "\u200e", "\u202a", "\u202b", "\u202c")
# Whitespace to strip, including the non-breaking space used as a thousands sep.
_WHITESPACE = re.compile(r"[\s\u00a0]+")
# A numeric run embedded in a longer label (e.g. a group's aria-label that also
# carries the Hebrew title). Allows internal thousands separators / decimals /
# spaces so "1,234" or "1 234.5" is captured as one token.
_NUMBER_TOKEN = re.compile(r"-?\d[\d.,\u00a0\u202f ]*\d|-?\d")
# Compact number token for Gauge detection only: no ASCII space (so "0 1,337 3"
# is three tokens, not one). Used by bound-pair capture and compact Gauge shape.
_NUMBER_TOKEN_COMPACT = re.compile(r"-?\d[\d.,\u00a0\u202f]*\d|-?\d")
# Generic Power BI Gauge chrome ("minimum/maximum value") plus the scale number
# that follows it. Not a report metric title. English is case-insensitive.
_GAUGE_BOUND_PAIR = re.compile(
    r"(?:ערך\s+מינימלי|ערך\s+מקסימלי|Minimum\s+value|Maximum\s+value)\s*"
    r"(?:-?\d[\d.,\u00a0\u202f]*\d|-?\d)\.?",
    re.IGNORECASE,
)
# Same chrome as _GAUGE_BOUND_PAIR, but the label and the number are captured
# so a scale reader can keep minimum and maximum instead of discarding them.
_GAUGE_BOUND_CAPTURE = re.compile(
    r"(?P<label>ערך\s+מינימלי|ערך\s+מקסימלי|Minimum\s+value|Maximum\s+value)\s*"
    r"(?P<number>-?\d[\d.,\u00a0\u202f]*\d|-?\d)\.?",
    re.IGNORECASE,
)
# One numerator/denominator pair. Extra numbers disqualify this shape.
_SLASH_PAIR = re.compile(
    r"(?P<left>-?\d[\d.,\u00a0\u202f]*\d|-?\d)\s*/\s*"
    r"(?P<right>-?\d[\d.,\u00a0\u202f]*\d|-?\d)"
)


class GaugeScale(TypedDict):
    """Current figure plus optional bounds. Missing limits are None, not 0."""

    state: Literal["value", "empty"]
    value: int | float | None
    minimum: int | float | None
    maximum: int | float | None


def _strip_bidi(raw: str) -> str:
    """Remove the invisible RTL/LTR marks Power BI injects around values."""
    text = raw or ""
    for mark in _BIDI_MARKS:
        text = text.replace(mark, "")
    return text


def normalize_kpi_text(raw: str) -> str:
    """Return a clean, comparable value string from raw KPI card text.

    Strips invisible RTL/LTR marks, thousands separators (commas), and all
    whitespace (including the non-breaking space). Leaves digits, signs, and a
    decimal point intact so the result can be parsed as a number.
    """
    text = _strip_bidi(raw)
    text = text.replace(",", "")
    text = _WHITESPACE.sub("", text)
    return text.strip()


def extract_kpi_value_text(raw: str) -> str:
    """Pull the numeric value out of a mixed label (e.g. a group's aria-label).

    Group visuals expose the value on a child ``img`` whose ``aria-label`` often
    bundles the Hebrew title together with the number. Strip the bidi marks, then
    return the longest numeric run found (KPIs carry a single value). Gauge
    labels that embed min/max chrome are reduced to the current value first.
    Falls back to the stripped text when no number is present so the caller can
    surface a meaningful parse error.
    """
    cleaned = _strip_bidi(raw).strip()
    if _GAUGE_BOUND_PAIR.search(cleaned):
        cleaned = _GAUGE_BOUND_PAIR.sub("", cleaned).strip()
    else:
        compact = _NUMBER_TOKEN_COMPACT.findall(cleaned)
        if len(compact) == 3:
            return compact[-1].strip()
    matches = _NUMBER_TOKEN.findall(cleaned)
    if not matches:
        return cleaned
    return max((match.strip() for match in matches), key=len)


def _parse_normalized_token(token: str | None) -> int | float | None:
    """Parse one numeric token. None stays None. 0 is a real number."""
    if token is None:
        return None
    clean = normalize_kpi_text(token)
    if not clean:
        return None
    try:
        number = float(clean)
    except ValueError:
        return None
    if number.is_integer():
        return int(number)
    return number


def _longest_number_token(text: str) -> str | None:
    """Longest numeric run in ``text``, or None when the text has no digits."""
    matches = [match.strip() for match in _NUMBER_TOKEN.findall(text)]
    if not matches:
        return None
    return max(matches, key=len)


def _is_minimum_label(label: str) -> bool:
    """True for generic minimum chrome. Maximum chrome does not match this."""
    return re.search(r"מינימלי|minimum", label, re.IGNORECASE) is not None


def _scale(
    value: int | float | None,
    minimum: int | float | None = None,
    maximum: int | float | None = None,
) -> GaugeScale:
    """Build a scale. A parsed value, including 0, is state ``value``."""
    state: Literal["value", "empty"] = "value" if value is not None else "empty"
    return {
        "state": state,
        "value": value,
        "minimum": minimum,
        "maximum": maximum,
    }


def extract_gauge_scale(raw: str) -> GaugeScale:
    """Parse a gauge or ratio label into value, minimum, and maximum.

    Shapes, first match wins: labeled min/max chrome, exactly three compact
    numbers (minimum, maximum, current), one slash pair (value / maximum),
    then a single figure. A denominator is ``maximum``. Absent limits are
    None. This does not change ``extract_kpi_value_text``.
    """
    cleaned = _strip_bidi(raw).strip()
    bounds = list(_GAUGE_BOUND_CAPTURE.finditer(cleaned))
    if bounds:
        minimum: int | float | None = None
        maximum: int | float | None = None
        for match in bounds:
            number = _parse_normalized_token(match.group("number"))
            if _is_minimum_label(match.group("label")):
                minimum = number
            else:
                maximum = number
        remainder = _GAUGE_BOUND_CAPTURE.sub(" ", cleaned)
        value = _parse_normalized_token(_longest_number_token(remainder))
        return _scale(value, minimum, maximum)

    compact = [token.strip() for token in _NUMBER_TOKEN_COMPACT.findall(cleaned)]
    if len(compact) == 3:
        return _scale(
            _parse_normalized_token(compact[2]),
            _parse_normalized_token(compact[0]),
            _parse_normalized_token(compact[1]),
        )

    pairs = list(_SLASH_PAIR.finditer(cleaned))
    if len(pairs) == 1 and len(compact) == 2:
        pair = pairs[0]
        return _scale(
            _parse_normalized_token(pair.group("left")),
            None,
            _parse_normalized_token(pair.group("right")),
        )

    token = _longest_number_token(cleaned)
    if token is None:
        return _scale(None)
    return _scale(_parse_normalized_token(token))


def _to_number(clean: str) -> int | float:
    """Parse a normalized KPI string into int (when integral) or float."""
    if not clean:
        raise ValueError("Empty KPI value cannot be parsed as a number")
    number = float(clean)
    if number.is_integer():
        return int(number)
    return number



@dataclass(frozen=True)
class KPIReadOptions:
    """Generic sources and extraction rules for reading a KPI."""

    source: str = "standard"
    output: str = "raw"
    visual_title: str | None = None
    excluded_titles: Callable[[], set[str]] | tuple[str, ...] = ()
    retry_page: Any = None
    context: Callable[[str], str] | None = None
    missing: Any = None
    normalize: Callable[[Any], str] | None = None
    parse_number: Callable[[str], Any] | None = None
    extract_numbers: Callable[[str], list[str]] | None = None
    remove_characters: tuple[str, ...] = ()
    read_visible: Callable[[Locator], Any] | None = None
    read_image: Callable[[Locator], Any] | None = None
    read_rows: Callable[[Locator], str] | None = None
    read_group: Callable[[], Any] | None = None
    container_provider: Callable[[], Locator | None] | None = None
    named_title: str | None = None
    displayed: bool = True
    extract_percentage: Callable[[str], str] | None = None
    extract_display: Callable[[str], str] | None = None
    ignored_snapshot_text: str = ""
    fallback_container: Callable[[], Locator | None] | None = None
    clear_fallback: Callable[[Locator], None] | None = None
    signals_script: str = ""
    interpret_signals: Callable[[list], Any] | None = None
    kpi_provider: Callable[[], Any] | None = None
    fold: Callable[[str], str] | None = None
    line_pattern: Any = None
    labels: tuple[str, ...] = ()
    snapshot: dict | None = None
    encloses: Callable[[dict, dict], bool] | None = None
    snapshot_svg: Callable[[dict, str], Any] | None = None
    snapshot_line: Callable[[dict, str], Any] | None = None


def read_kpi_locator(locator: Locator, *, output: str = "integer") -> Any:
    """Read the last paragraph of a KPI locator, preserving strict conversion."""
    text = locator.locator("p").last.text_content() or ""
    if output == "integer":
        return int(text.strip().replace(",", ""))
    if output == "raw":
        return text
    if output == "normalized":
        return normalize_kpi_text(text)
    raise ValueError(f"Unknown KPI output: {output}")


def read_kpi_snapshot(title: str, options: KPIReadOptions) -> Any:
    """Read a KPI from the smallest captured visual around its heading."""
    snap = options.snapshot or {}
    fold = options.fold or (lambda value: value)
    wanted = fold(title)
    headings = [
        run
        for run in snap.get("runs") or []
        if run.get("tag") == "H3" and fold(run.get("text") or "") == wanted
    ]
    hosts = []
    for heading in headings:
        for visual in snap.get("visuals") or []:
            if options.encloses(visual, heading) and options.snapshot_svg(visual, title) is not None:
                hosts.append(visual)
    if not hosts:
        for visual in snap.get("visuals") or []:
            lines = visual.get("lines") or []
            if any(fold(line) == wanted for line in lines) and options.snapshot_svg(visual, title) is not None:
                hosts.append(visual)
    if not hosts:
        return options.missing
    host = min(hosts, key=lambda item: item["w"] * item["h"])
    # The painted callout is the card's own text line.
    line = options.snapshot_line(host, title)
    if line is not None:
        return line
    return options.snapshot_svg(host, title)


class KPI:
    """Composed by a caller with the report iframe. Titles and scopes are opaque to core."""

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

    def _scope_host(self, scope: str | None) -> FrameLocator | Locator:
        """Return the search root for a title lookup.

        Delegates to ``scope_host``. Blank scope uses the iframe. A matching
        group is that group. Otherwise the host is the visible visual
        containers. Never ``locator("*")``.
        """
        return scope_host(self._frame, scope)

    def _resolve_card(
        self, title: str, scope: str | None = None
    ) -> tuple[Locator, str]:
        """Return the KPI locator and its kind ("button" or "group").

        Power BI renders KPI visuals either as role="button" cards or as
        role="group" visuals (a heading plus a data image). Prefer the button;
        fall back to the group when no button carries the title. When scope is
        set, both queries run inside the scoped host, not the full iframe.
        """
        host = self._scope_host(scope)
        pattern = re.compile(re.escape(title))
        button = host.get_by_role("button", name=pattern).first
        if button.count() > 0:
            return button, "button"
        group = host.get_by_role("group", name=pattern).first
        return group, "group"

    def card(self, title: str, scope: str | None = None) -> Locator:
        """Locate a KPI card by its title text (button card, or group fallback)."""
        return self._resolve_card(title, scope)[0]

    def _read_group_value(self, card: Locator) -> str:
        """Extract the value text from a role="group" KPI visual.

        The number lives on the group's inner ``img`` (usually its ``aria-label``,
        sometimes its ``title``); fall back to the group's own text. The returned
        text may still bundle the title, so pull the numeric token out of it.
        """
        img = card.locator("img").first
        raw = ""
        if img.count() > 0:
            for attr in ("aria-label", "title"):
                value = img.get_attribute(attr, timeout=self._timeout)
                if value:
                    raw = value
                    break
        if not raw:
            raw = card.text_content(timeout=self._timeout) or ""
        return extract_kpi_value_text(raw)

    def read_text(self, title: str, scope: str | None = None) -> str:
        """Raw, un-normalized value text from the card's value node."""
        card, kind = self._resolve_card(title, scope)
        expect(card).to_be_visible(timeout=self._timeout)
        if kind == "group":
            return self._read_group_value(card)
        # Power BI KPI cards render the value in the last <p> of the card.
        value_node = card.locator("p").last
        return value_node.text_content(timeout=self._timeout) or ""

    def value(self, title: str, scope: str | None = None) -> str:
        """Normalized string value (commas, whitespace, and bidi marks stripped)."""
        return normalize_kpi_text(self.read_text(title, scope))

    def number(self, title: str, scope: str | None = None) -> int | float:
        """Normalized numeric value (int when integral, else float)."""
        return _to_number(self.value(title, scope))

    def _read_raw(self, title: str, scope: str | None = None) -> tuple[str, Locator]:
        """Return the unparsed label and the resolved card.

        Group visuals prefer the inner image aria-label, then its title, then
        the group's own text. Button cards use the last paragraph. The current
        value is not extracted here, so gauge limits stay in the string.
        """
        card, kind = self._resolve_card(title, scope)
        expect(card).to_be_visible(timeout=self._timeout)
        if kind == "group":
            img = card.locator("img").first
            raw = ""
            if img.count() > 0:
                for attr in ("aria-label", "title"):
                    value = img.get_attribute(attr, timeout=self._timeout)
                    if value:
                        raw = value
                        break
            if not raw:
                raw = card.text_content(timeout=self._timeout) or ""
            return raw, card
        value_node = card.locator("p").last
        return value_node.text_content(timeout=self._timeout) or "", card

    def scale(self, title: str, scope: str | None = None) -> GaugeScale:
        """Current value plus optional minimum and maximum.

        ``number`` is unchanged. A missing figure is not stored as 0. When the
        label has no number, data marks inside the card decide value versus empty.
        """
        raw, card = self._read_raw(title, scope)
        parsed = extract_gauge_scale(raw)
        if parsed["value"] is not None:
            return parsed
        state = classify_presence([None], count_data_marks(card))
        return {
            "state": state,
            "value": None,
            "minimum": parsed["minimum"],
            "maximum": parsed["maximum"],
        }

    def read(
        self,
        title: str | None = None,
        *,
        container: Locator | None = None,
        scope: str | None = None,
        options: KPIReadOptions | None = None,
    ) -> Any:
        """Read a KPI using generic source and output options."""
        options = options or KPIReadOptions()

        def retry(operation: Callable[[], Any], step: str = "read", retry_on=None) -> Any:
            if options.retry_page is None:
                return operation()
            description = options.context(step) if options.context else f"KPI.read: {step}"
            return options.retry_page.retry_with_backoff(
                lambda _retry_step: operation(),
                description=description,
                retry_on=retry_on or (PlaywrightError,),
            )

        normalize = options.normalize or (lambda value: value)
        source = options.source

        if source == "standard":
            if options.output == "number":
                return retry(lambda: self.number(title, scope=scope))
            if options.output == "normalized":
                return self.value(title, scope=scope)
            if options.output == "gauge":
                return self.scale(title, scope=scope)
            return self.read_text(title, scope=scope)

        if source == "grouped_visual":
            return self._read_grouped_visual(title, options, retry)

        if source == "text_with_image":
            def visible_or_image():
                visible = options.read_visible(container)
                image = options.read_image(container)
                if visible and image and re.sub(r"\D", "", visible) != re.sub(r"\D", "", image):
                    return visible
                if visible:
                    return visible
                return image

            return retry(visible_or_image)

        if source == "svg_grade":
            return self._read_svg_grade_card(title, options, retry)

        if source == "metric_fallbacks":
            if options.named_title:
                kpi = options.kpi_provider() if options.kpi_provider else self
                return retry(lambda: kpi.number(options.named_title), "named")
            if not options.displayed:
                return options.missing
            node = options.container_provider() if options.container_provider else container
            text = ""
            if node is not None:
                text = retry(lambda: normalize(node.inner_text(timeout=2000)))
                if not text and options.read_rows is not None:
                    text = options.read_rows(node)
            numbers = options.extract_numbers(text) if text else []
            if not numbers and node is not None:
                def image_list():
                    images = node.locator("img")
                    return images, min(images.count(), 8)

                images, count = retry(image_list)
                for index in range(count):
                    label = retry(
                        lambda: normalize(images.nth(index).get_attribute("aria-label") or "")
                    )
                    numbers = options.extract_numbers(label)
                    if numbers:
                        break
            if numbers:
                return options.parse_number(numbers[0])
            if options.read_group is not None:
                return options.read_group()
            return options.missing

        if source == "single_card_group":
            if container is None:
                return options.missing
            text = retry(lambda: container.evaluate(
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
            ))
            numbers = options.extract_numbers(normalize(text))
            if not numbers:
                return options.missing
            return options.parse_number(numbers[0])

        if source == "container":
            if container is None:
                return options.missing

            def read_container():
                expect(container).to_be_visible(timeout=self._timeout)
                return normalize(container.inner_text(timeout=self._timeout) or "")

            raw = retry(read_container, retry_on=(PlaywrightError, AssertionError))
            if options.output == "percent":
                match = re.search(r"-?\d[\d,.\u00a0\u202f ]*%", raw)
                return match.group(0) if match else ""
            if options.output == "text_line":
                fold = options.fold or (lambda value: value)
                heading = fold(options.labels[0]) if options.labels else ""
                for line in raw.splitlines():
                    cleaned = normalize(line).strip("|").strip()
                    if not cleaned or fold(cleaned) == heading:
                        continue
                    if re.search(r"\d", cleaned) or (
                        options.line_pattern is not None and not options.line_pattern.search(cleaned)
                    ):
                        continue
                    return cleaned
                return ""
            if options.output == "raw":
                return raw
            match = re.search(r"-?\d[\d,.\u00a0\u202f ]+", raw)
            return match.group(0) if match else ""

        if source == "gauge":
            image = self._frame.locator(f"[aria-label^='{title}']")

            def read_gauge():
                if image.count() == 0:
                    return ""
                return image.first.get_attribute("aria-label") or ""

            raw = retry(read_gauge)
            if not raw:
                return options.missing
            scale = extract_gauge_scale(raw)
            if options.output == "integer":
                return None if scale["value"] is None else int(scale["value"])
            return scale

        if source == "snapshot":
            return read_kpi_snapshot(title, options)

        raise ValueError(f"Unknown KPI source: {source}")

    def _read_grouped_visual(self, title, options, retry):
        visual_title = options.visual_title if options.visual_title is not None else title
        frame = self._frame
        title_node = frame.get_by_text(visual_title, exact=False).filter(visible=True)
        node = retry(lambda: title_node.first if title_node.count() > 0 else None, "visual")
        raw = ""
        if node is not None:
            excluded = options.excluded_titles
            others = excluded() if callable(excluded) else excluded
            for _ in range(12):
                text = retry(lambda: node.inner_text(timeout=500) or "", "visual")
                has_value = bool(re.search(r"\d", text))
                if (
                    visual_title in text
                    and has_value
                    and not any(other in text for other in others)
                ):
                    raw = text
                elif raw:
                    break
                parent = node.locator("xpath=..")
                if retry(lambda: parent.count() == 0, "visual"):
                    break
                node = parent

        if not raw:
            if title == visual_title:
                buttons = frame.get_by_role("button")
            else:
                buttons = frame.get_by_role("button", name=re.compile(re.escape(title)))
            count = retry(lambda: buttons.count(), "buttons")
            best = None
            best_span = None
            for index in range(count):
                button = buttons.nth(index)

                def button_text():
                    if not button.is_visible():
                        return None
                    return " ".join(
                        (
                            button.get_attribute("aria-label") or "",
                            button.inner_text(timeout=500) or "",
                        )
                    )

                candidate = retry(button_text, "buttons")
                if candidate is None:
                    continue
                if title != visual_title and title not in candidate:
                    continue
                if title == visual_title and options.parse_number(candidate) is None:
                    continue
                if options.output == "percent" and "%" not in candidate:
                    continue
                if options.output == "number" and "%" in candidate:
                    continue
                span = self._kpi_ancestor_span(button, visual_title, retry)
                if span is None:
                    continue
                if best_span is None or span < best_span:
                    best = button
                    best_span = span
            if best is None:
                return options.missing
            raw = retry(
                lambda: " ".join(
                    (
                        best.get_attribute("aria-label") or "",
                        best.inner_text(timeout=1_000) or "",
                    )
                ),
                "card",
            )

        text = options.normalize(raw) if options.normalize else raw
        for character in options.remove_characters:
            text = text.replace(character, " ")
        if title != visual_title:
            marker = text.find(title)
            if marker < 0:
                return options.missing
            text = text[marker : marker + 80]
        if options.output == "percent":
            match = re.search(r"-?\d+(?:\.\d+)?%", text.replace(",", ""))
            return match.group(0) if match else options.missing
        if options.output == "raw":
            return text
        return options.parse_number(text)

    @staticmethod
    def _kpi_ancestor_span(button, visual_title, retry):
        node = button
        for _ in range(14):
            text = retry(lambda: node.inner_text(timeout=400) or "", "span")
            if visual_title in text:
                return len(text)
            parent = node.locator("xpath=..")
            if retry(lambda: parent.count() == 0, "span"):
                return None
            node = parent
        return None

    def _svg_grade(self, root: Locator, options: KPIReadOptions) -> str:
        node = root.locator(".value tspan").first
        if node.count() == 0:
            node = root.locator(
                "xpath=.//*[local-name()='text' and contains("
                "concat(' ', normalize-space(@class), ' '), ' value ')]"
                "/*[local-name()='tspan']"
            ).first
        if node.count() == 0:
            return ""
        raw = node.text_content(timeout=self._timeout) or ""
        normalize = options.normalize or (lambda value: value)
        grade = options.extract_percentage(normalize(raw))
        return grade or normalize(raw)

    def _read_svg_grade_card(self, title, options, retry):
        normalize = options.normalize or (lambda value: value)
        provider = options.kpi_provider or (lambda: self)

        def primary():
            card = provider().card(title)
            if card.count() > 0 and card.is_visible():
                percentage = self._svg_grade(card, options)
                if not percentage:
                    raw = retry(lambda: provider().read_text(title))
                    percentage = options.extract_percentage(normalize(raw))
                signals = retry(lambda: card.evaluate(options.signals_script))
                return {
                    "title": title,
                    "percentage": percentage,
                    "trend": options.interpret_signals(signals if isinstance(signals, list) else []),
                }
            return None

        result = retry(primary)
        if result is not None:
            return result
        host = options.fallback_container()
        if host is None:
            return options.missing
        state = {"percentage": "", "snapshot": "", "signals": []}
        try:
            def fallback():
                state["percentage"] = self._svg_grade(host, options)
                state["snapshot"] = host.aria_snapshot() or ""

                def read_signals():
                    evaluated = host.evaluate(options.signals_script)
                    state["signals"] = evaluated if isinstance(evaluated, list) else []

                retry(read_signals)

            retry(fallback)
        finally:
            options.clear_fallback(host)

        percentage = state["percentage"]
        snapshot = state["snapshot"]
        if not percentage:
            for name in re.findall(r'img "([^"]*)"', snapshot or ""):
                if options.ignored_snapshot_text and options.ignored_snapshot_text in name.lower():
                    continue
                value = options.extract_display(name)
                if value:
                    percentage = value
                    break
        if not percentage:
            percentage = options.extract_percentage(normalize(snapshot))
        signals = state["signals"]
        return {
            "title": title,
            "percentage": percentage,
            "trend": options.interpret_signals(signals if isinstance(signals, list) else []),
        }
