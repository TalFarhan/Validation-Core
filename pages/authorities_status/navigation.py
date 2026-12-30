"""Page navigation and label lookup shared by the Authorities Status screens."""

from __future__ import annotations

import re
from collections.abc import Sequence
from playwright.sync_api import Locator, expect
from playwright.sync_api import Error as PlaywrightError
from core.errors import ReadError, redact_read_error
from core.components.visual import (
    EXACT_VISUAL_ANCESTOR,
    VisualContainerOptions,
    find_visual_container,
)
from pages.authorities_status.helpers import fold_quotes, plain, quote_spellings


_SCREEN_2_NAV_ROLES = ("tab", "button", "menuitem", "option", "link")


class AuthoritiesNavigation:
    """Page navigation and label lookup shared by the Authorities Status screens."""

    def _section(self, label: str, *, exact: bool = False) -> Locator | None:
        """Smallest visual that holds this heading and its numbers or grid."""
        frame = self._report_frame()
        title = frame.get_by_role("document", name=label, exact=exact)
        if self.retry_with_backoff(lambda _retry_step: (title.count() == 0), description=f"AuthoritiesStatusPage._section: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
            return None
        node = title.first
        for _ in range(6):
            current = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._section: read for label={redact_read_error(label)}'), retry_page=self)
            if current is None:
                return node
            if self.retry_with_backoff(lambda _retry_step: (current.locator("svg[aria-label], [role='grid']").count() > 0), description=f"AuthoritiesStatusPage._section: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                return current
            node = current
        return node

    def _digit_text(self, svg: Locator) -> str:
        """Digit painted inside ``svg``. Empty when that text never appears."""
        digit = re.compile(r"\d")
        self.retry_with_backoff(
            lambda _retry_step: (expect(svg.first).to_be_visible(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}",
            retry_on=(PlaywrightError, AssertionError,),
        )
        label = self.retry_with_backoff(
            lambda _retry_step: (plain(svg.first.get_attribute("aria-label") or "")),
            description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}",
            retry_on=(PlaywrightError,),
        )
        numbers = re.findall(r"\d+", label)
        if numbers:
            return numbers[0]
        text = svg.first.locator("text, tspan").filter(has_text=digit)
        def _read_attempt_E066(_retry_step):
            expect(text.first).to_be_visible(timeout=self.timeout)
            expect(text.first).to_have_text(digit, timeout=self.timeout)
            return ("return", (plain(text.first.text_content(timeout=self.timeout) or "")))
        _read_signal_E066 = self.retry_with_backoff(_read_attempt_E066, description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}", retry_on=(PlaywrightError, AssertionError,))
        if _read_signal_E066 is not None:
            return _read_signal_E066[1]
        def _read_attempt_E067(_retry_step):
            expect(svg.first).to_have_text(digit, timeout=self.timeout)
            return ("return", (plain(svg.first.text_content(timeout=self.timeout) or "")))
        _read_signal_E067 = self.retry_with_backoff(_read_attempt_E067, description=f"AuthoritiesStatusPage._digit_text: read for svg={redact_read_error(svg)}", retry_on=(PlaywrightError, AssertionError,))
        if _read_signal_E067 is not None:
            return _read_signal_E067[1]

    def _header_index(self, grid: Locator, name: str) -> int:
        headers = grid.get_by_role("columnheader")
        count = self.retry_with_backoff(
            lambda _retry_step: (headers.count()),
            description=f"AuthoritiesStatusPage._header_index: read for grid={redact_read_error(grid)}, name={redact_read_error(name)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            label = plain(
                self.retry_with_backoff(
                    lambda _retry_step, header=headers.nth(index): (
                        header.inner_text(timeout=500) or ""
                    ),
                    description=f"AuthoritiesStatusPage._header_index: read for grid={redact_read_error(grid)}, name={redact_read_error(name)}",
                    retry_on=(PlaywrightError,),
                )
            )
            if name in label:
                return index
        return -1

    def _page_nav_labels(self, title: str) -> list[str]:
        """Full title and trailing page name, each quote spelling once."""
        labels: list[str] = []
        seen: set[str] = set()
        for variant in quote_spellings(title):
            pieces = [variant]
            if " - " in variant:
                pieces.append(variant.rsplit(" - ", 1)[-1].strip())
            for piece in pieces:
                if piece and piece not in seen:
                    seen.add(piece)
                    labels.append(piece)
        return labels

    def _nav_name_matches(self, actual: str, labels: Sequence[str]) -> bool:
        """True when a control name equals a label or ends with the page name.

        The rail label is ``ניווט בין עמודים . <page>``. The golden title may
        be that page name, or the start of it when the rail adds a suffix.
        """
        folded = " ".join(fold_quotes(actual).replace(".", " ").split())
        page_part = folded
        for prefix in ("ניווט בין עמודים", "Page navigation"):
            if prefix in folded:
                page_part = folded.split(prefix, 1)[-1].strip()
                break
        for label in labels:
            needle = " ".join(fold_quotes(label).split())
            if not needle:
                continue
            if folded == needle or folded.endswith(needle) or page_part == needle:
                return True
            if page_part.startswith(needle + " ") or page_part.startswith(needle + "+"):
                return True
            if len(page_part) >= 4 and needle.startswith(page_part):
                return True
            if self._nav_suffix_matches(page_part, needle):
                return True
        return False

    def _nav_suffix_matches(self, page_part: str, needle: str) -> bool:
        """True when the rail abbreviates the start of the golden page name.

        A shared trailing word sequence matches. One shared word is enough
        when the rail's unmatched head is a single abbreviation token.
        """
        page_words = page_part.split()
        needle_words = needle.split()
        if not page_words or not needle_words:
            return False
        shared = 0
        for page_word, needle_word in zip(reversed(page_words), reversed(needle_words)):
            if page_word != needle_word:
                break
            shared += 1
        if shared == 0 or shared == len(page_words):
            return False
        if shared >= 2:
            return True
        head = page_words[:-shared]
        if len(head) != 1:
            return False
        token = head[0]
        return '"' in token or "'" in token or "״" in token or "׳" in token

    def _click_page_nav(self, labels: Sequence[str]) -> bool:
        """Click the first visible page-navigation control matching ``labels``."""
        frame = self._report_frame()
        for role in _SCREEN_2_NAV_ROLES:
            if False:  # Keep callback assignments local to the enclosing function.
                count = None
                nodes = None
            def _read_attempt_E095(_retry_step):
                nonlocal count, nodes
                nodes = frame.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 80)
            self.retry_with_backoff(_read_attempt_E095, description=f"AuthoritiesStatusPage._click_page_nav: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,))
            for index in range(count):
                node = nodes.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    name = None
                def _read_attempt_E096(_retry_step):
                    nonlocal name
                    name = plain(node.get_attribute("aria-label") or "")
                    if not name:
                        try:
                            name = plain(node.inner_text(timeout=1000) or "")
                        except PlaywrightError as exc:
                            if "Node is not an HTMLElement" not in str(exc):
                                raise
                            # SVG controls do not support inner_text; read the same element's text.
                            text = node.text_content(timeout=1000)
                            if text is None:
                                raise ReadError(
                                    "AuthoritiesStatusPage._click_page_nav: navigation control text is missing"
                                ) from exc
                            name = plain(text)
                    if not name:
                        name = plain(node.get_attribute("title") or "")
                self.retry_with_backoff(_read_attempt_E096, description=f"AuthoritiesStatusPage._click_page_nav: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,))
                if not self._nav_name_matches(name, labels):
                    continue
                folded = " ".join(fold_quotes(name).replace(".", " ").split())
                page_part = folded
                for prefix in ("ניווט בין עמודים", "Page navigation"):
                    if prefix in folded:
                        page_part = folded.split(prefix, 1)[-1].strip()
                        break
                self._last_nav_match = page_part or name
                node.click(force=True, timeout=5000)
                return True
        return False

    def _visible_nav_names(self) -> list[str]:
        """Visible navigation-control names, for the error when a page is missing."""
        frame = self._report_frame()
        found: list[str] = []
        for role in _SCREEN_2_NAV_ROLES:
            try:
                nodes = frame.get_by_role(role).filter(visible=True)
                count = min(nodes.count(), 80)
            except PlaywrightError:
                # Cleanup: Counts navigation controls only to build the missing-page error message.
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    name = plain(node.get_attribute("aria-label") or "")
                    if not name:
                        name = plain(node.inner_text(timeout=300) or "")
                    if not name:
                        name = plain(node.get_attribute("title") or "")
                except PlaywrightError:
                    # Cleanup: Reads navigation names only to include them in the missing-page error.
                    continue
                if name and name not in found:
                    found.append(name)
        return found[:40]

    def _locator_visible(self, locator: Locator) -> bool:
        count = self.retry_with_backoff(
            lambda _retry_step: (locator.count()),
            description=f"AuthoritiesStatusPage._locator_visible: read for locator={redact_read_error(locator)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 8)):
            if self.retry_with_backoff(lambda _retry_step: (locator.nth(index).is_visible()), description=f"AuthoritiesStatusPage._locator_visible: read for locator={redact_read_error(locator)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _first_visible_phrase(self, labels: Sequence[str]) -> Locator | None:
        """First visible heading, document, image, or text for these labels."""
        frame = self._report_frame()
        for label in labels:
            for variant in quote_spellings(label):
                candidates = (
                    frame.get_by_role("document", name=variant),
                    frame.get_by_role("heading", name=variant),
                    frame.get_by_role("img", name=variant),
                    frame.get_by_text(variant, exact=True),
                    frame.get_by_text(variant, exact=False),
                )
                for candidate in candidates:
                    if self.retry_with_backoff(lambda _retry_step: (candidate.count() > 0 and candidate.first.is_visible()), description=f"AuthoritiesStatusPage._first_visible_phrase: read for labels={redact_read_error(labels)}", retry_on=(PlaywrightError,)):
                        return candidate.first
        return None

    def _selected_filter_label(self, slicer_id: str) -> str:
        """One selected label for a Screen 2 filter. Empty when nothing is chosen."""
        role_name = self._role_name(slicer_id)
        chips = self._chips(role_name)
        if chips:
            return chips[0]
        def _read_attempt_E106(_retry_step):
            control = self._slicer(slicer_id, role_name).control(slicer_id)
            if control.count() == 0:
                return ("return", (""))
            return ("return", (plain(control.first.inner_text(timeout=self.timeout))))
        _read_signal_E106 = self.retry_with_backoff(_read_attempt_E106, description=f"AuthoritiesStatusPage._selected_filter_label: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,))
        if _read_signal_E106 is not None:
            return _read_signal_E106[1]

    def _visual_for_phrase(self, labels: Sequence[str]) -> Locator | None:
        """Smallest visual container that holds this heading."""
        node = self._first_visible_phrase(labels)
        if node is None:
            for label in labels:
                section = self._section(label)
                if section is not None:
                    return section
            return None
        host = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._visual_for_phrase: read for labels={redact_read_error(labels)}'), retry_page=self)
        if host is not None:
            return host
        return node

    def _value_after_label(
        self, raw: str, labels: Sequence[str], kind: str
    ) -> str:
        """First number or percent after a card title in a text blob."""
        blob = fold_quotes(raw)
        for label in labels:
            pattern = re.sub(r"\s+", r"\\s+", re.escape(fold_quotes(label)))
            if not pattern:
                continue
            match = re.search(pattern, blob)
            if match is None:
                continue
            after = blob[match.end() :]
            if kind == "percent":
                found = re.search(r"-?\d[\d,.\u00a0\u202f ]*%", after)
            else:
                found = re.search(r"-?\d[\d,.\u00a0\u202f ]+", after)
            if found:
                return found.group(0)
        return ""
