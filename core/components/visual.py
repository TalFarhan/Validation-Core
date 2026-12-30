"""Shared generic Power BI visual helpers (Layer 2).

Scope host, empty-versus-zero classification, data-mark counting, and the
title currently shown on a visual. Titles and scopes passed in by callers
stay opaque. This module does not know report names or metric titles.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from playwright.sync_api import FrameLocator, Locator
from core.base_page import BasePage, resolve_retry_page
from playwright.sync_api import Error as PlaywrightError
from core.errors import redact_read_error
from core.text import strip_bidi

# Plot glyphs. Title text and axis hairlines are not marks.
_DATA_MARKS = (
    "svg.plotArea rect, svg .plotArea rect, .plotArea rect, "
    ".bar, .column, svg rect[aria-label], svg path[aria-label], "
    "svg circle[aria-label], [class*='bar'], [class*='dataPoint']"
)
_VISUAL_TITLE = ".visualTitle, [class*='visualTitle'], [class*='visual-title']"
# Generic Power BI visual chrome. Not a report title or a visual id.
_VISUAL_CONTAINERS = (
    ".visualContainerHost, .visual-container-host, "
    "[class*='visualContainerHost'], "
    ".visualContainer, .visual-container, "
    ".visual-container-component, "
    "[class*='visualContainer'], [class*='visual-container']"
)


def _visible_canvas(frame: FrameLocator) -> Locator:
    """Visible Power BI visual containers on the active report page.

    Hidden pages drop out through Playwright's visibility check. The locator
    is not filtered by a scope string.
    """
    return frame.locator(_VISUAL_CONTAINERS).filter(visible=True)


def scope_host(frame: FrameLocator, scope: str | None) -> FrameLocator | Locator:
    """Return the search root for a visual lookup.

    None or whitespace uses the full report iframe. A non-empty scope uses a
    role=group whose accessible name matches. A text node that merely contains
    the scope is not a section. When no named group matches, the host is the
    visible visual containers, so hidden pages stay out of the search. Never filter ``*`` — that ancestor is the report root.
    ``count()`` decides the tier and does not wait the action timeout.
    """
    if scope is None or not str(scope).strip():
        return frame
    pattern = re.compile(re.escape(str(scope).strip()))
    named = frame.get_by_role("group", name=pattern)
    if named.count() > 0:
        return named.first
    return _visible_canvas(frame)


def classify_presence(
    numbers: Sequence[int | float | None],
    mark_count: int,
) -> Literal["value", "empty"]:
    """Distinguish a rendered reading, including 0, from a blank visual.

    A present 0 is ``value``. ``None`` means absent and is not a zero. Marks
    with no readable number are still ``value`` so callers do not substitute 0.
    """
    if any(number is not None for number in numbers):
        return "value"
    if mark_count > 0:
        return "value"
    return "empty"


def count_data_marks(container: Locator, *, retry_page: BasePage | None = None) -> int:
    """Count plot glyphs inside a visual. Title text is not a mark."""
    marks = container.locator(_DATA_MARKS)
    total = resolve_retry_page(getattr(container, 'page', None), retry_page).retry_with_backoff(
        lambda _retry_step: (min(marks.count(), 40)),
        description=f"visual.count_data_marks: read for container={redact_read_error(container)}, retry_page={redact_read_error(retry_page)}",
        retry_on=(PlaywrightError,),
    )
    found = 0
    for index in range(total):
        node = marks.nth(index)
        box = resolve_retry_page(getattr(container, 'page', None), retry_page).retry_with_backoff(
            lambda _retry_step: (node.bounding_box(timeout=300)),
            description=f"visual.count_data_marks: read for container={redact_read_error(container)}, retry_page={redact_read_error(retry_page)}",
            retry_on=(PlaywrightError,),
        )
        if box is None or box["width"] < 2 or box["height"] < 2:
            continue
        # Axis hairlines are chrome, not data.
        if box["width"] > 400 and box["height"] < 4:
            continue
        if box["height"] > 400 and box["width"] < 4:
            continue
        found += 1
    return found


def _first_text(locator: Locator, *, retry_page: BasePage | None = None) -> str:
    """Text of the first match, or an empty string when the node is absent."""
    if False:  # Keep callback assignments local to the enclosing function.
        text = None
    def _read_attempt_E799(_retry_step):
        nonlocal text
        if locator.count() == 0:
            return ("return", (""))
        text = locator.first.text_content(timeout=1000) or ""
    _read_signal_E799 = resolve_retry_page(getattr(locator, 'page', None), retry_page).retry_with_backoff(_read_attempt_E799, description=f"visual._first_text: read for locator={redact_read_error(locator)}, retry_page={redact_read_error(retry_page)}", retry_on=(PlaywrightError,))
    if _read_signal_E799 is not None:
        return _read_signal_E799[1]
    return strip_bidi(text or "").strip()


def displayed_title_text(container: Locator, *, retry_page: BasePage | None = None) -> str:
    """Full title currently shown on a visual container.

    First non-empty source wins: heading, visual-title node, then the
    container's accessible name. Bidi marks are stripped. The lookup anchor
    is not removed from the result.
    """
    heading = _first_text(container.get_by_role("heading"), retry_page=retry_page)
    if heading:
        return heading
    title_node = _first_text(container.locator(_VISUAL_TITLE), retry_page=retry_page)
    if title_node:
        return title_node
    aria = resolve_retry_page(getattr(container, 'page', None), retry_page).retry_with_backoff(
        lambda _retry_step: (container.get_attribute("aria-label") or ""),
        description=f"visual.displayed_title_text: read for container={redact_read_error(container)}, retry_page={redact_read_error(retry_page)}",
        retry_on=(PlaywrightError,),
    )
    aria = strip_bidi(aria or "").strip()
    if aria:
        return aria
    labelled = resolve_retry_page(getattr(container, 'page', None), retry_page).retry_with_backoff(
        lambda _retry_step: (container.evaluate(
            """el => {
                const by = el.getAttribute('aria-labelledby');
                if (!by) return '';
                return by.split(/\\s+/).map(id => {
                    const node = el.ownerDocument.getElementById(id);
                    return node ? (node.textContent || '') : '';
                }).join(' ').trim();
            }"""
        )),
        description=f"visual.displayed_title_text: read for container={redact_read_error(container)}, retry_page={redact_read_error(retry_page)}",
        retry_on=(PlaywrightError,),
    )
    return strip_bidi((labelled or "") or "").strip()


VISUAL_ANCESTOR = (
    "ancestor::*[contains(@class,'visualContainer')"
    " or contains(@class,'visual-container')]"
)
VISUAL_OR_GROUP_ANCESTOR = (
    "ancestor::*[contains(@class,'visualContainer')"
    " or contains(@class,'visual-container')"
    " or @role='group']"
)
VISUAL_HOST_ANCESTORS = (
    "xpath=ancestor::*[contains(@class,'visualContainerHost')][1]",
    "xpath=ancestor::*[contains(@class,'visual-container-host')][1]",
    "xpath=ancestor::*[contains(@class,'visualContainer')][1]",
    "xpath=ancestor::*[contains(@class,'visual-container')][1]",
)
VISUAL_GROUP_ANCESTOR = 'xpath=ancestor::*[@role="group"][1]'
EXACT_VISUAL_ANCESTOR = (
    "xpath=ancestor::*[contains(concat(' ', normalize-space(@class), ' '), "
    "' visualContainer ')][1]"
)
TEST_ID_VISUAL_ANCESTORS = (
    'xpath=ancestor::*[@data-testid="visual-container"][1]',
    'xpath=ancestor::*[contains(@class,"visual-container-component")][1]',
    'xpath=ancestor::div[contains(concat(" ", normalize-space(@class), " "), " visualContainer ")][1]',
    'xpath=ancestor::*[@role="group"][1]',
)
TITLED_VISUAL_CONTAINERS = (
    "[class*='visualContainerHost'], [class*='visual-container-host'], "
    "[class*='visualContainer'], [class*='visual-container']"
)
ALL_VISUAL_CONTAINERS = (
    ".visualContainerHost, .visual-container-host, "
    "[class*='visualContainerHost'], [class*='visual-container-host'], "
    ".visualContainer, .visual-container, "
    "[class*='visualContainer'], [class*='visual-container']"
)


@dataclass(frozen=True)
class VisualContainerOptions:
    """Generic options for locating a Power BI visual container."""

    lookup: tuple[str, ...] = ("text", "group")
    selection: Literal["ordered", "walk", "parents", "smallest", "marked"] = "ordered"
    ancestor_paths: tuple[str, ...] = ("xpath=" + VISUAL_ANCESTOR + "[1]",)
    max_depth: int = 11
    max_candidates: int | None = None
    include_anchor: bool = True
    collect_before_checking: bool = False
    return_first: bool = True
    require_title: bool = False
    require_digit: bool = False
    required_phrases: tuple[str, ...] = ()
    blocked_phrases: tuple[str, ...] = ()
    accept: Callable[[Locator], bool] | None = None
    prefer: Callable[[Locator], bool] | None = None
    filter_anchor: Callable[[Locator], Locator] | None = None
    container_selector: str = TITLED_VISUAL_CONTAINERS
    container_anchor: Locator | None = None
    visible_containers: bool = True
    min_width: float = 0
    min_height: float = 0
    max_width: float | None = None
    max_height: float | None = None
    box_timeout_ms: int = 500
    fallback_to_first: bool = False
    fallback: VisualContainerOptions | None = None
    fallback_named_group: bool = False
    fallback_action: Callable[[], Locator | None] | None = None
    marker_attribute: str = ""
    marker_class: str = ""
    plot_min_width: float | None = None
    plot_min_height: float | None = None
    retry: bool = False
    context: str | Callable[[], str] = "Visual container lookup"
    missing: Literal["none", "anchor", "raise"] = "anchor"
    missing_title: Literal["none", "raise"] = "raise"
    missing_error: Callable[[], Exception] | None = None


def find_visual_container(
    root: FrameLocator | Locator | None,
    title: str | None = None,
    *,
    anchor: Locator | None = None,
    options: VisualContainerOptions | None = None,
    retry_page: BasePage | None = None,
) -> Locator | None:
    """Single implementation of generic Power BI visual container lookup."""
    options = options or VisualContainerOptions()

    def read(operation: Callable[[], Any]) -> Any:
        if options.retry and retry_page is not None:
            description = options.context() if callable(options.context) else options.context
            return retry_page.retry_with_backoff(
                lambda _retry_step: operation(),
                description=description,
                retry_on=(PlaywrightError,),
            )
        return operation()

    def error() -> Exception:
        if options.missing_error is not None:
            return options.missing_error()
        return AssertionError(f"Chart {title!r} has no visual container")

    def missing(node: Locator | None) -> Locator | None:
        if options.fallback_action is not None:
            return options.fallback_action()
        if options.missing == "raise":
            raise error()
        if options.missing == "anchor":
            return node
        return None

    def resolve_title() -> Locator | None:
        found = None
        if options.lookup == ("named_button", "named_group"):
            pattern = re.compile(re.escape(title))
            group = root.get_by_role("group", name=pattern)
            button = root.get_by_role("button", name=pattern)
            if read(lambda: button.count() > 0):
                found = button.first
            elif group.count() > 0:
                found = group.first
        elif options.lookup == ("regex",):
            found = root.get_by_text(re.compile(re.escape(title))).first
        else:
            def candidates(strategy: str) -> Locator:
                if strategy == "exact":
                    return root.get_by_text(title, exact=True).filter(visible=True)
                if strategy == "text":
                    return root.get_by_text(title, exact=False).filter(visible=True)
                if strategy == "text_default":
                    return root.get_by_text(title).filter(visible=True)
                if strategy == "group":
                    return root.get_by_role("group", name=title, exact=False).filter(visible=True)
                raise ValueError(f"Unknown visual title lookup: {strategy}")

            if options.lookup == ("exact", "text_default"):
                state = {"visible": candidates("exact")}

                def exact_or_substring():
                    if state["visible"].count() == 0:
                        state["visible"] = candidates("text_default")
                    return state["visible"].count() > 0

                if read(exact_or_substring):
                    found = state["visible"].first
            else:
                for strategy in options.lookup:
                    candidate = candidates(strategy)
                    if read(lambda: candidate.count() > 0):
                        found = candidate.first
                        break
            if found is not None and options.filter_anchor is not None:
                found = options.filter_anchor(candidate)

        if found is None and options.missing_title == "raise":
            raise error()
        return found

    def accepted(node: Locator) -> bool:
        if (
            options.require_title
            or options.require_digit
            or options.required_phrases
            or options.blocked_phrases
        ):
            text = read(lambda: node.inner_text(timeout=2000) or "")
            if options.require_title and title not in text:
                return False
            if any(phrase not in text for phrase in options.required_phrases):
                return False
            if any(phrase in text for phrase in options.blocked_phrases):
                return False
            if options.require_digit and not any(character.isdigit() for character in text):
                return False
        return options.accept(node) if options.accept is not None else True

    if options.selection == "smallest":
        candidates_list: list[Locator] = []
        hosts = None
        if anchor is not None:
            for xpath in options.ancestor_paths:
                node = anchor.locator(xpath)
                if read(lambda: node.count() > 0):
                    candidates_list.append(node.first)
        else:
            hosts = root.locator(options.container_selector)
            if options.container_anchor is not None:
                hosts = hosts.filter(has=options.container_anchor)
            else:
                hosts = hosts.filter(has_text=title)
            if options.visible_containers:
                hosts = hosts.filter(visible=True)
            count = read(lambda: hosts.count())
            if count == 0 and options.fallback_to_first:
                return None
            limit = count if options.max_candidates is None else min(count, options.max_candidates)
            candidates_list = [hosts.nth(index) for index in range(limit)]

        best = None
        best_area = None
        fallback = hosts.first if hosts is not None and options.fallback_to_first else None
        fallback_area = None
        for node in candidates_list:
            if options.accept is not None and not options.accept(node):
                continue
            box = read(lambda: node.bounding_box(timeout=options.box_timeout_ms))
            if box is None or box["width"] < options.min_width or box["height"] < options.min_height:
                continue
            if options.max_width is not None and box["width"] > options.max_width:
                continue
            if options.max_height is not None and box["height"] > options.max_height:
                continue
            area = box["width"] * box["height"]
            if options.prefer is not None:
                if fallback_area is None or area < fallback_area:
                    fallback_area = area
                    fallback = node
                if not options.prefer(node):
                    continue
            if best_area is None or area < best_area:
                best = node
                best_area = area
        if best is not None:
            return best
        if options.fallback_to_first:
            return fallback
        if options.fallback is not None:
            return find_visual_container(root, title, options=options.fallback, retry_page=retry_page)
        return missing(anchor)

    node = anchor if anchor is not None else resolve_title()
    if node is None:
        return None

    if options.selection == "ordered":
        for xpath in options.ancestor_paths:
            def probe():
                found = node.locator(xpath)
                if found.count() > 0:
                    return found.first if options.return_first else found
                return None

            found = read(probe)
            if found is not None:
                return found
        if options.fallback_named_group:
            named = root.get_by_role("group", name=re.compile(re.escape(title)))
            if read(lambda: named.count() > 0):
                return named.first
        return missing(node)

    if options.selection == "walk":
        if options.collect_before_checking:
            nodes = [node] if options.include_anchor else []
            for index in range(1, options.max_depth + 1):
                candidate = node.locator(f"{options.ancestor_paths[0]}[{index}]")
                if read(lambda: candidate.count() == 0):
                    break
                nodes.append(candidate)
            for candidate in nodes:
                if accepted(candidate):
                    return candidate
            return missing(node)

        if options.include_anchor and accepted(node):
            return node
        for index in range(1, options.max_depth + 1):
            candidate = node.locator(f"{options.ancestor_paths[0]}[{index}]")
            if read(lambda: candidate.count() == 0):
                break
            if accepted(candidate):
                return candidate
        return missing(node)

    if options.selection == "parents":
        current = node
        for _ in range(options.max_depth):
            if accepted(current):
                return current
            parent = current.locator("xpath=..")
            if read(lambda: parent.count() == 0):
                break
            current = parent
        return missing(node)

    if options.selection == "marked":
        settings = {
            "depth": options.max_depth,
            "attr": options.marker_attribute,
            "cls": options.marker_class,
            "minWidth": options.min_width,
            "minHeight": options.min_height,
            "maxWidth": options.max_width,
            "maxHeight": options.max_height,
            "plotWidth": options.plot_min_width,
            "plotHeight": options.plot_min_height,
        }
        marked = read(lambda: node.evaluate(
            """(el, opts) => {
              let current = el.parentElement;
              for (let depth = 0; depth < opts.depth && current; depth += 1) {
                const box = current.getBoundingClientRect();
                let sized = box.width >= opts.minWidth && box.height >= opts.minHeight;
                if (opts.maxWidth !== null && box.width > opts.maxWidth) sized = false;
                if (opts.maxHeight !== null && box.height > opts.maxHeight) sized = false;
                if (opts.cls && !String(current.className || '').includes(opts.cls)) sized = false;
                if (opts.plotWidth !== null) {
                  const plot = current.querySelector('svg, canvas');
                  if (!plot || !sized) {
                    current = current.parentElement;
                    continue;
                  }
                  const plotBox = plot.getBoundingClientRect();
                  if (plotBox.width < opts.plotWidth || plotBox.height < opts.plotHeight) {
                    current = current.parentElement;
                    continue;
                  }
                }
                if (sized) {
                  current.setAttribute(opts.attr, 'active');
                  return true;
                }
                current = current.parentElement;
              }
              return false;
            }""",
            settings,
        ))
        if not marked:
            return None
        target = root.locator(f"[{options.marker_attribute}='active']")
        if read(lambda: target.count() == 0):
            return None
        return target.first

    raise ValueError(f"Unknown visual selection: {options.selection}")


# Same generic Power BI chrome Chart uses to climb from a title to its visual.
_CONTAINER_XPATHS = (
    'xpath=ancestor::*[contains(@class,"visualContainerHost")][1]',
    'xpath=ancestor::*[contains(@class,"visual-container-host")][1]',
    'xpath=ancestor::*[contains(@class,"visualContainer")][1]',
    'xpath=ancestor::*[contains(@class,"visual-container")][1]',
    'xpath=ancestor::*[@role="group"][1]',
)


def map_container(frame, name: str, scope: str | None):
    """Visual container for an opaque map title. Not a report-specific id."""
    host = scope_host(frame, scope)
    pattern = re.compile(re.escape(name))
    named = host.get_by_role("group", name=pattern)
    owner = resolve_retry_page(getattr(named, "page", None))
    description = f"db_parity_engine._map_container: read for map={redact_read_error(name)}"
    if owner.retry_with_backoff(
        lambda _step: named.count() > 0,
        description=description,
        retry_on=(PlaywrightError,),
    ):
        return named.first
    title_node = host.get_by_text(pattern).first
    for xpath in _CONTAINER_XPATHS:
        node = title_node.locator(xpath)
        if owner.retry_with_backoff(
            lambda _step: node.count() > 0,
            description=description,
            retry_on=(PlaywrightError,),
        ):
            return node.first
    return title_node
