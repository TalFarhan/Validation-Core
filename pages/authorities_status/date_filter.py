"""Date dropdown and slicer selection shared by the Authorities Status screens."""

from __future__ import annotations

import re
from collections.abc import Callable
from playwright.sync_api import Locator, expect
from core.components.slicer import Slicer, SlicerDefinition
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY
from pages.authorities_status.helpers import (
    BUMP_SCROLL_TOP_JS,
    FILTER_ROLES,
    SCROLL_DATE_LIST_JS,
    WAIT_FOR_DATE_ROWS_JS,
    plain,
)


class AuthoritiesDateFilter:
    """Date dropdown and slicer selection shared by the Authorities Status screens."""

    def _role_name(self, slicer_id: str) -> str:
        """Hebrew accessible name for a golden slicer id."""
        for known_id, role_name in FILTER_ROLES:
            if known_id == slicer_id:
                return role_name
        known = ", ".join(known_id for known_id, _name in FILTER_ROLES)
        raise KeyError(f"Unknown slicer id {slicer_id!r}. Known: {known}")

    def _slicer(
        self,
        slicer_id: str,
        role_name: str,
        settle: Callable[..., bool | None] | None = None,
    ) -> Slicer:
        return Slicer(
            page=self.page,
            frame=self._report_frame(),
            definitions=(
                SlicerDefinition(
                    id=slicer_id,
                    role_name=role_name,
                    kind="dropdown",
                ),
            ),
            settle=settle or self._screen_1_settle,
            timeout_ms=self.timeout, retry_page=self,
        )

    def _visible_slicer_control(self, slicer: Slicer, slicer_id: str) -> Locator | None:
        """Visible combobox for ``slicer_id``, skipping a hidden duplicate."""
        control = slicer.control(slicer_id)
        count = self.retry_with_backoff(
            lambda _retry_step: (control.count()),
            description=f"AuthoritiesStatusPage._visible_slicer_control: read for slicer_id={redact_read_error(slicer_id)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = control.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"AuthoritiesStatusPage._visible_slicer_control: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,)):
                return node
        return None

    def _chip_texts_match_placeholder(self, placeholder: str, chips: list[str]) -> bool:
        """True when chip text belongs to this SmartFilter prompt."""
        if placeholder == "בחירת מחוז":
            return any("מחוז" in item for item in chips)
        if placeholder == "בחירת נפה":
            return any("נפת" in item or "נפה" in item for item in chips)
        return True

    def _select_date(
        self,
        value: str,
        settle: Callable[..., bool | None] | None = None,
    ) -> None:
        """Open the date combobox and choose ``value``.

        A date that is already painted is clicked at once. A virtualized
        list that opened on another month is scrolled with ``_pick_open_date``.
        The shared slicer wait is not used, because that wait sits on a
        missing option for the full action timeout.
        """
        settle = settle or self._screen_1_settle
        role_name = self._role_name("date")
        control = self._visible_date_control()
        if control is None:
            raise KeyError(
                f"Slicer 'date' has no dropdown. Tried {role_name!r}."
            )
        expect(control).to_be_visible(timeout=self.timeout)
        shown = plain(control.inner_text(timeout=self.timeout))
        if value in shown:
            settle("after_select")
            return
        for attempt in range(2):
            control = self._visible_date_control() or control
            expect(control).to_be_visible(timeout=self.timeout)
            self._ensure_date_dropdown_open(control)
            choice = self._visible_date_choice(value)
            if choice is not None:
                choice.click(force=True)
            else:
                self._ensure_date_dropdown_open(control)
                self._pick_open_date(control, value)
            settle("after_select")
            control = self._visible_date_control() or control
            shown = plain(control.inner_text(timeout=self.timeout))
            if value in shown:
                try:
                    self.dismiss_overlay(options=ESCAPE_OVERLAY)
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._select_date: cleanup for value={redact_read_error(value)}")
                return
            if attempt == 0:
                continue
        raise AssertionError(
            f"Slicer 'date' combobox {shown!r} does not contain {value!r}"
        )

    def _ensure_date_dropdown_open(self, control: Locator) -> None:
        """Open the date list when it is closed, then wait for a painted row."""
        if self._date_scroll_container() is None and self._visible_date_choice_row() is None:
            control.click(force=True)
        self._wait_for_date_rows()
        if self._date_scroll_container() is None and self._visible_date_choice_row() is None:
            control.click(force=True)
            self._wait_for_date_rows()

    def _visible_date_choice_row(self) -> Locator | None:
        """Any visible date row, used to tell whether the dropdown is open."""
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            count = self.retry_with_backoff(
                lambda _retry_step: (min(rows.count(), 8)),
                description='AuthoritiesStatusPage._visible_date_choice_row: read for rows',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (row.is_visible()), description='AuthoritiesStatusPage._visible_date_choice_row: read for row', retry_on=(PlaywrightError,)):
                    return row
        return None

    def _visible_date_control(self) -> Locator | None:
        """Visible ``בחירת תאריך`` combobox on the current screen."""
        role_name = self._role_name("date")
        return self._visible_slicer_control(
            self._slicer("date", role_name),
            "date",
        )

    def _date_listbox(self) -> tuple[str, object]:
        """Accessible name and frame of a visible open listbox, if one exists."""
        for frame in self.page.frames:
            boxes = frame.get_by_role("listbox")
            count = self.retry_with_backoff(
                lambda _retry_step: (boxes.count()),
                description='AuthoritiesStatusPage._date_listbox: read for boxes',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                box = boxes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not box.is_visible()), description='AuthoritiesStatusPage._date_listbox: read for box', retry_on=(PlaywrightError,)):
                    continue
                label = plain(box.get_attribute("aria-label") or "")
                return label, frame
        return "", None

    def _pick_open_date(self, control: Locator, value: str) -> None:
        """Scroll the open date list until ``value`` is visible, then click it.

        The virtual list can open on an earlier month, so a miss scrolling
        down is followed by a shorter scroll back up. An empty panel is the
        list still loading, not a list that cannot move.
        """
        self._wait_for_date_rows()
        for delta in self._date_scroll_deltas(value):
            for _ in range(40):
                choice = self._visible_date_choice(value)
                if choice is not None:
                    choice.click(force=True)
                    return
                if not self._scroll_date_list(delta):
                    break
        self._raise_date_not_visible(control, value)

    def _date_scroll_deltas(self, value: str) -> tuple[int, int]:
        """Scroll toward ``value``. Newer dates sit above older ones."""
        target = self._date_ordinal(value)
        visible = [
            ordinal
            for text in self._visible_date_texts()
            if (ordinal := self._date_ordinal(text)) is not None
        ]
        if target is not None and visible and target > max(visible):
            return (-200, 480)
        return (480, -200)

    def _date_ordinal(self, text: str) -> int | None:
        """``DD/MM/YYYY`` as a comparable day number. ``None`` when absent."""
        match = re.search(r"(\d{1,2})\D+(\d{1,2})\D+(\d{4})", text or "")
        if match is None:
            return None
        day, month, year = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
        return year * 372 + month * 31 + day

    def _date_pattern(self, value: str) -> re.Pattern[str]:
        """Match the date even when the slash is a unicode divider."""
        parts = [re.escape(part) for part in re.split(r"\D+", value) if part]
        return re.compile(r"\D*".join(parts))

    def _visible_date_choice(self, value: str) -> Locator | None:
        """A visible radio, checkbox, option, or slicer row for ``value``."""
        pattern = self._date_pattern(value)
        for frame in self.page.frames:
            candidates = (
                frame.get_by_role("radio", name=pattern),
                frame.get_by_role("checkbox", name=pattern),
                frame.get_by_role("option", name=pattern),
                frame.locator("[class*='slicerText'], [class*='slicerItem']").filter(
                    has_text=pattern
                ),
            )
            for candidate in candidates:
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(candidate.count(), 8)),
                    description=f"AuthoritiesStatusPage._visible_date_choice: read for value={redact_read_error(value)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    node = candidate.nth(index)
                    if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"AuthoritiesStatusPage._visible_date_choice: read for value={redact_read_error(value)}", retry_on=(PlaywrightError,)):
                        return node
        return None

    def _date_row_selector(self) -> str:
        """Date radios and slicer labels. Chart ``option`` nodes are excluded."""
        return "[role='radio'], [role='checkbox'], [class*='slicerText']"

    def _date_scroll_container(self) -> Locator | None:
        """Open date dropdown scroller. Chart listboxes are ignored."""
        row_selector = self._date_row_selector()
        selectors = (
            "[role='listbox'][aria-label='בחירת תאריך'] .scroll-content",
            "[role='listbox'][aria-label='SlicerDate'] .scroll-content",
            ".slicer-dropdown-popup .scroll-content",
            "[role='listbox'][aria-label='בחירת תאריך']",
            "[role='listbox'][aria-label='SlicerDate']",
            ".slicer-dropdown-popup .scroll-wrapper",
            ".slicer-dropdown-popup",
            "[class*='scroll-wrapper']",
            "[class*='scrollRegion']",
        )
        for frame in self.page.frames:
            for selector in selectors:
                regions = frame.locator(selector)
                count = self.retry_with_backoff(
                    lambda _retry_step: (regions.count()),
                    description='AuthoritiesStatusPage._date_scroll_container: read for regions',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    region = regions.nth(index)
                    def _read_attempt_E020(_retry_step):
                        if not region.is_visible():
                            return ("continue", None)
                        if region.locator(row_selector).count() == 0:
                            return ("continue", None)
                    _read_signal_E020 = self.retry_with_backoff(_read_attempt_E020, description='AuthoritiesStatusPage._date_scroll_container: read for region', retry_on=(PlaywrightError,))
                    if _read_signal_E020 is not None:
                        if _read_signal_E020[0] == 'continue':
                            continue
                    return region
        return None

    def _wait_for_date_rows(self) -> bool:
        """True once the open date dropdown has painted a row."""
        self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame().wait_for_function(
                WAIT_FOR_DATE_ROWS_JS,
                timeout=self.timeout,
            )),
            description='AuthoritiesStatusPage._wait_for_date_rows: read for _wait_for_date_rows',
            retry_on=(PlaywrightError,),
        )
        return True

    def _visible_date_texts(self) -> list[str]:
        """Visible date-row labels, in paint order."""
        labels: list[str] = []
        date_like = re.compile(r"היום|\d{1,2}\D+\d{1,2}\D+\d{2,4}")
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            count = self.retry_with_backoff(
                lambda _retry_step: (min(rows.count(), 40)),
                description='AuthoritiesStatusPage._visible_date_texts: read for rows',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    text = None
                def _read_attempt_E023(_retry_step):
                    nonlocal text
                    if not row.is_visible():
                        return ("continue", None)
                    text = " ".join((row.inner_text(timeout=300) or "").split())
                _read_signal_E023 = self.retry_with_backoff(_read_attempt_E023, description='AuthoritiesStatusPage._visible_date_texts: read for row', retry_on=(PlaywrightError,))
                if _read_signal_E023 is not None:
                    if _read_signal_E023[0] == 'continue':
                        continue
                if text and date_like.search(text) and text not in labels:
                    labels.append(text)
        return labels

    def _last_visible_date_text(self) -> str:
        """Label of the last visible date row, to tell whether the list moved."""
        labels = self._visible_date_texts()
        return labels[-1] if labels else ""

    def _first_visible_date_text(self) -> str:
        """Label of the first visible date row, to tell whether the list moved."""
        row = self._visible_date_row()
        if row is None:
            return ""
        return self.retry_with_backoff(
            lambda _retry_step: (" ".join((row.inner_text(timeout=500) or "").split())),
            description='AuthoritiesStatusPage._first_visible_date_text: read for row',
            retry_on=(PlaywrightError,),
        )

    def _scroll_date_list(self, delta: int = 480) -> bool:
        """Scroll the open date list. False when the last visible row stays put."""
        before = self._last_visible_date_text()
        container = self._date_scroll_container()
        moved = False
        if container is not None:
            bumped = self._bump_scroll_top(container, delta)
            moved = bool(bumped)
            box = self.retry_with_backoff(
                lambda _retry_step: (container.bounding_box()),
                description=f"AuthoritiesStatusPage._scroll_date_list: read for delta={redact_read_error(delta)}",
                retry_on=(PlaywrightError,),
            )
            if box is not None:
                self.page.mouse.move(
                    box["x"] + min(24, box["width"] / 2),
                    box["y"] + min(24, box["height"] / 2),
                )
                self.page.mouse.wheel(0, delta)
        row = self._visible_date_row() or container
        if row is not None and container is None:
            box = self.retry_with_backoff(
                lambda _retry_step: (row.bounding_box()),
                description=f"AuthoritiesStatusPage._scroll_date_list: read for delta={redact_read_error(delta)}",
                retry_on=(PlaywrightError,),
            )
            if box is not None:
                self.page.mouse.move(
                    box["x"] + min(24, box["width"] / 2),
                    box["y"] + min(12, box["height"] / 2),
                )
                self.page.mouse.wheel(0, delta)
        if not before:
            return False
        try:
            self._report_content_frame().wait_for_function(
                SCROLL_DATE_LIST_JS,
                arg=before,
                timeout=800,
            )
        except PlaywrightTimeoutError as timeout_error:
            # Optional UI: The date list does not change when scrolling reaches its end.
            # Re-read the list; the caller tries the opposite direction and fails if the date is missing.
            if self.page.is_closed():
                raise ReadError(
                    f"AuthoritiesStatusPage._scroll_date_list: page closed for delta={redact_read_error(delta)}"
                ) from timeout_error
            after = self._last_visible_date_text()
            if not after:
                raise ReadError(
                    f"AuthoritiesStatusPage._scroll_date_list: no visible dates after scrolling delta={redact_read_error(delta)}"
                ) from timeout_error
            return moved and after != before
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._scroll_date_list: read for delta={redact_read_error(delta)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return True

    def _bump_scroll_top(self, node: Locator, delta: int = 150) -> bool | None:
        """Move the scrollable node by ``delta``. None when no scroller was found."""
        try:
            return node.evaluate(
                BUMP_SCROLL_TOP_JS,
                delta,
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._bump_scroll_top: read for node={redact_read_error(node)}, delta={redact_read_error(delta)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def _visible_date_row(self) -> Locator | None:
        """Any visible date row, used to find the list when it has no scroll region."""
        for frame in self.page.frames:
            rows = frame.locator(self._date_row_selector())
            count = self.retry_with_backoff(
                lambda _retry_step: (min(rows.count(), 8)),
                description='AuthoritiesStatusPage._visible_date_row: read for rows',
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (row.is_visible()), description='AuthoritiesStatusPage._visible_date_row: read for row', retry_on=(PlaywrightError,)):
                    return row
        return None

    def _raise_date_not_visible(self, control: Locator, value: str) -> None:
        """Fail with the rows on screen, same shape as the previous date error."""
        expanded = plain(control.get_attribute("aria-expanded") or "")
        if expanded != "true":
            control.click(force=True)
        labels: list[str] = []
        for frame in self.page.frames:
            nodes = frame.locator(
                "[role='radio'], [role='checkbox'], [class*='slicerText']"
            )
            try:
                count = min(nodes.count(), 8)
            except PlaywrightError:
                # Cleanup: Counts date rows only to describe an already determined missing-date failure.
                continue
            for index in range(count):
                node = nodes.nth(index)
                try:
                    if not node.is_visible():
                        continue
                    labels.append(plain(node.inner_text(timeout=300))[:40])
                except PlaywrightError:
                    # Cleanup: Collects visible date labels only for the missing-date error message.
                    continue
        raise AssertionError(
            f"Open date option {value!r} was not visible. rows={labels or 'none'}"
        )

    def _read_date(self) -> str:
        control = self._report_frame().get_by_role(
            "combobox", name="בחירת תאריך", exact=True
        )
        def _read_attempt_E068(_retry_step):
            if control.count() == 0:
                return ("return", (""))
            return ("return", (plain(control.first.inner_text(timeout=self.timeout))))
        _read_signal_E068 = self.retry_with_backoff(_read_attempt_E068, description='AuthoritiesStatusPage._read_date: read for control', retry_on=(PlaywrightError,))
        if _read_signal_E068 is not None:
            return _read_signal_E068[1]
