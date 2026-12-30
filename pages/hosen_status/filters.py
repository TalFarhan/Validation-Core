"""Slicer, dropdown, and date filter controls shared by the Hosen Status screens."""

from __future__ import annotations

import re
import time
from functools import partial
from playwright.sync_api import Locator, expect
from core.components.slicer import Slicer, SlicerDefinition
from core.text import TRIM_TEXT, normalize_text
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from core.portal.page import ESCAPE_OVERLAY
from core.components.input import InputOptions, InputRecovery, fill_input
from pages.hosen_status.helpers import FILTER_ROLES


class HosenFilters:
    """Slicer, dropdown, and date filter controls shared by the Hosen Status screens."""

    def _select_smart_filter(
        self,
        role_names: tuple[str, ...],
        value: str,
        settle=None,
    ) -> bool:
        """Choose a label in the Smart Filter visual.

        District and sub-district are a hidden multi-select. The visible search
        box placeholder is the Hebrew title.
        """
        hook = settle or self._screen_1_settle

        def filter_input_present(_step_ms):
            for sandbox in self.page.frames:
                if "Sandbox" not in (sandbox.url or ""):
                    continue
                for hint in role_names:
                    if sandbox.locator(f"input[placeholder*='{hint}']").count() > 0:
                        return True
            return False

        # Sandbox frames are cross-origin, so inspect each frame directly.
        # A successful absence check lets the search below decide whether this
        # filter is available; browser read errors still fail the test.
        deadline = time.monotonic() + self.timeout / 1000
        while True:
            present = self.retry_with_backoff(
                filter_input_present,
                description=f"HosenStatusPage._select_smart_filter: read for role_names={redact_read_error(role_names)}, value={redact_read_error(value)}",
                retry_on=(PlaywrightError,),
            )
            if present or time.monotonic() >= deadline:
                break
            self.page.wait_for_timeout(250)
        field = None
        owner = None
        viewport = self.page.viewport_size or {"width": 1600, "height": 900}
        for frame in self.page.frames:
            if "Sandbox" not in (frame.url or ""):
                continue
            for hint in role_names:
                candidate = frame.locator(f"input[placeholder*='{hint}']")
                count = self.retry_with_backoff(
                    lambda _retry_step: (candidate.count()),
                    description=f"HosenStatusPage._select_smart_filter: read for role_names={redact_read_error(role_names)}, value={redact_read_error(value)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    item = candidate.nth(index)
                    box = self.retry_with_backoff(
                        lambda _retry_step: (item.bounding_box()),
                        description=f"HosenStatusPage._select_smart_filter: read for role_names={redact_read_error(role_names)}, value={redact_read_error(value)}",
                        retry_on=(PlaywrightError,),
                    )
                    if box is None or box["width"] < 8 or box["height"] < 8:
                        continue
                    center_x = box["x"] + box["width"] / 2
                    center_y = box["y"] + box["height"] / 2
                    if not (0 <= center_x <= viewport["width"] and 0 <= center_y <= viewport["height"]):
                        continue
                    field = item
                    owner = frame
                    break
                if field is not None:
                    break
            if field is not None:
                break
        if field is None or owner is None:
            self._dropdown_trace = "no-field"
            return False
        shell = field.locator(
            "xpath=ancestor::ul[contains(@class, 'TokensContainer')][1]"
        )
        try:
            box = shell.bounding_box()
            if box is None or box["width"] > 450 or box["height"] > 80:
                self._dropdown_trace = "no-arrow"
                return False
            search_input = field
            shell.click(timeout=5000)
            # force=True bypasses the ul.TokensContainer overlay that intercepts pointer events.
            fill_input(
                self.page,
                search_input,
                value,
                options=InputOptions(click="force", force_fill=True, commit=("Enter",)),
            )
            if self._smart_filter_label(role_names) != value and not self._filter_value_visible(value):
                choice = owner.locator("li").get_by_text(value, exact=True).filter(
                    visible=True
                )
                expect(choice.first).to_be_visible(timeout=5000)
                choice.first.click(force=True)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"HosenStatusPage._select_smart_filter: read for role_names={redact_read_error(role_names)}, value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        self.dismiss_overlay(options=ESCAPE_OVERLAY)
        if self._smart_filter_label(role_names) == value or self._filter_value_visible(value):
            hook("after_select")
            return True
        self._dropdown_trace = "arrow-clicked-no-token"
        return False

    def _click_open_choice(self, frame, value: str) -> bool:
        """Click a visible list row whose text is the golden label."""
        exact = re.compile(rf"^{re.escape(value)}$")
        for scope in (frame, self.page):
            choice = scope.locator("li, [role='option']").filter(has_text=exact)
            count = self.retry_with_backoff(
                lambda _retry_step: (min(choice.count(), 8)),
                description=f"HosenStatusPage._click_open_choice: read for value={redact_read_error(value)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                item = choice.nth(index)
                try:
                    if not item.is_visible():
                        continue
                    item.click(timeout=3000)
                    return True
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"HosenStatusPage._click_open_choice: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _filter_value_visible(self, value: str) -> bool:
        """True when the selected chip is on screen.

        The chip text is the golden label. An open list row is hidden after Escape.
        """
        for frame in self.page.frames:
            if "Sandbox" not in (frame.url or ""):
                continue
            chip = frame.get_by_text(value, exact=True).filter(visible=True)
            if self.retry_with_backoff(lambda _retry_step: (chip.count() > 0), description=f"HosenStatusPage._filter_value_visible: read for value={redact_read_error(value)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _smart_filter_label(self, role_names: tuple[str, ...]) -> str:
        """Selected chip in the right-hand Smart Filter boxes.

        District is the top box. Sub-district is the next one. The chip replaces
        the placeholder, so the box text is the selected label.
        """
        index = 0
        for known_id, names in FILTER_ROLES:
            if names != role_names:
                continue
            index = 1 if known_id == "subdistrict" else 0
            break
        for frame in self.page.frames:
            if "Sandbox" not in (frame.url or ""):
                continue
            shells = frame.locator("ul.TokensContainer")
            count = self.retry_with_backoff(
                lambda _retry_step: (shells.count()),
                description=f"HosenStatusPage._smart_filter_label: read for role_names={redact_read_error(role_names)}",
                retry_on=(PlaywrightError,),
            )
            boxes: list[tuple[float, Locator]] = []
            for item_index in range(count):
                item = shells.nth(item_index)
                box = self.retry_with_backoff(
                    lambda _retry_step: (item.bounding_box()),
                    description=f"HosenStatusPage._smart_filter_label: read for role_names={redact_read_error(role_names)}",
                    retry_on=(PlaywrightError,),
                )
                if box is None or box["width"] < 8 or box["width"] > 450:
                    continue
                if box["height"] < 8 or box["height"] > 120:
                    continue
                boxes.append((box["y"], item))
            boxes.sort(key=lambda pair: pair[0])
            chips: list[str] = []
            for _top, item in boxes:
                text = self.retry_with_backoff(
                    lambda _retry_step: (item.inner_text(timeout=2000)),
                    description=f"HosenStatusPage._smart_filter_label: read for role_names={redact_read_error(role_names)}",
                    retry_on=(PlaywrightError,),
                )
                cleaned = (
                    normalize_text(text, rules=TRIM_TEXT).replace("×", "").replace("✕", "").replace("✖", "").strip()
                )
                if not cleaned or cleaned.startswith("בחר"):
                    continue
                chips.append(cleaned)
            if index < len(chips):
                return chips[index]
        return ""

    def _report_frames(self) -> list:
        """The report iframe and the frames nested inside it."""
        if False:  # Keep callback assignments local to the enclosing function.
            report = None
        def _read_attempt_E412(_retry_step):
            nonlocal report
            host = self.page.locator("main iframe, iframe").first.element_handle()
            report = host.content_frame() if host is not None else None
        self.retry_with_backoff(_read_attempt_E412, description='HosenStatusPage._report_frames: read for _report_frames', retry_on=(PlaywrightError,))
        if report is None:
            return []
        frames = [report]
        for child in self.page.frames:
            parent = child.parent_frame
            while parent is not None:
                if parent == report:
                    frames.append(child)
                    break
                parent = parent.parent_frame
        return frames

    def _unnamed_comboboxes(self) -> list[Locator]:
        """Visible dropdowns whose accessible name is empty.

        The district and sub-district slicers expose no Hebrew title in the
        accessibility tree. The date slicer is named ``SlicerDate`` and is skipped.
        """
        found: list[Locator] = []
        for child in self._report_frames():
            if False:  # Keep callback assignments local to the enclosing function.
                combos = None
                count = None
            def _read_attempt_E413(_retry_step):
                nonlocal combos, count
                combos = child.get_by_role("combobox")
                count = combos.count()
            self.retry_with_backoff(_read_attempt_E413, description='HosenStatusPage._unnamed_comboboxes: read for combos', retry_on=(PlaywrightError,))
            for index in range(count):
                combo = combos.nth(index)
                label = normalize_text(combo.get_attribute("aria-label") or "", rules=TRIM_TEXT)
                if label:
                    continue
                if self.retry_with_backoff(lambda _retry_step: (not combo.is_visible()), description='HosenStatusPage._unnamed_comboboxes: read for combo', retry_on=(PlaywrightError,)):
                    continue
                found.append(combo)
        return found

    def _select_unnamed_combobox(self, value: str) -> bool:
        """Open each unnamed dropdown until one lists the golden value."""
        for combo in self._unnamed_comboboxes():
            try:
                combo.click(force=True)
                owner = combo.element_handle().owner_frame()
                choice = owner.get_by_role("option", name=value, exact=True)
                if choice.count() == 0:
                    choice = owner.get_by_role("checkbox", name=value, exact=True)
                if choice.count() == 0:
                    self.dismiss_overlay(options=ESCAPE_OVERLAY)
                    continue
                expect(choice.first).to_be_visible(timeout=self.timeout)
                choice.first.click(force=True)
            except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"HosenStatusPage._select_unnamed_combobox: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            self.dismiss_overlay(options=ESCAPE_OVERLAY)
            self._screen_1_settle("after_select")
            return True
        return False

    def _filter_role_names(self, slicer_id: str) -> tuple[str, ...]:
        """Role-name hints for a golden filter id."""
        for known_id, role_names in FILTER_ROLES:
            if known_id == slicer_id:
                return role_names
        known = ", ".join(known_id for known_id, _names in FILTER_ROLES)
        raise KeyError(f"Unknown slicer id {slicer_id!r}. Known: {known}")

    def select_screen_1_filter(self, slicer_id: str, value: str) -> None:
        """Select one golden dropdown label, then wait for Screen 1 to settle."""
        role_names = self._filter_role_names(slicer_id)
        if slicer_id in ("district", "subdistrict"):
            if self._select_smart_filter(role_names, value):
                return
            trace = getattr(self, "_dropdown_trace", "")
            raise KeyError(
                f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
            )
        control, _names = self._filter_control(slicer_id, role_names)
        if slicer_id == "date":
            if control is None:
                trace = getattr(self, "_dropdown_trace", "")
                raise KeyError(
                    f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
                )
            self._select_date_combobox(control, value)
            return
        if control is None and self._select_smart_filter(role_names, value):
            return
        if control is None:
            if self._select_unnamed_combobox(value):
                return
            trace = getattr(self, "_dropdown_trace", "")
            raise KeyError(
                f"Slicer {slicer_id!r} has no dropdown. Tried {role_names!r}. {trace}"
            )

    def _select_combobox(self, slicer_id: str, role_name: str, value: str) -> None:
        """Choose a dropdown option through Layer 2 ``Slicer.select``."""
        slicer = Slicer(
            page=self.page,
            frame=self._report_frame(),
            definitions=(
                SlicerDefinition(
                    id=slicer_id,
                    role_name=role_name,
                    kind="dropdown",
                ),
            ),
            settle=self._screen_1_settle,
            timeout_ms=self.timeout, retry_page=self,
        )
        slicer.select(slicer_id, value)

    def _frames_under(self, host) -> list:
        """A frame plus the iframes nested inside it."""
        if host is None:
            return []
        frames = [host]
        stack = [host]
        while stack:
            current = stack.pop()
            children = self.retry_with_backoff(
                lambda _retry_step: (list(current.child_frames)),
                description=f"HosenStatusPage._frames_under: read for host={redact_read_error(host)}",
                retry_on=(PlaywrightError,),
            )
            for child in children:
                frames.append(child)
                stack.append(child)
        return frames

    def _visible_listbox(self, frames) -> tuple[Locator | None, object]:
        """Visible open listbox in these frames. Prefer the one named SlicerDate."""
        fallback: Locator | None = None
        fallback_frame = None
        for frame in frames:
            is_detached = getattr(frame, "is_detached", None)
            # Optional UI: a detached frame cannot display a listbox.
            if callable(is_detached) and is_detached() is True:
                continue
            def read_frame(_step_ms):
                frame_fallback = None
                try:
                    boxes = frame.get_by_role("listbox")
                    count = boxes.count()
                    for index in range(count):
                        box = boxes.nth(index)
                        if not box.is_visible():
                            continue
                        label = normalize_text(box.get_attribute("aria-label") or "", rules=TRIM_TEXT)
                        if label == "SlicerDate":
                            return box, True
                        if frame_fallback is None:
                            frame_fallback = box
                except PlaywrightError as exc:
                    # Optional UI: the frame detached during the search. Skip it
                    # only when the page is open and detachment is confirmed.
                    if (
                        "Frame was detached" in str(exc)
                        and self.page.is_closed() is not True
                        and callable(is_detached)
                        and is_detached() is True
                    ):
                        return None, False
                    raise
                return frame_fallback, False

            found, preferred = self.retry_with_backoff(
                read_frame,
                description=f"HosenStatusPage._visible_listbox: read for frames={redact_read_error(frames)}",
                retry_on=(PlaywrightError,),
            )
            if preferred:
                return found, frame
            if fallback is None and found is not None:
                fallback = found
                fallback_frame = frame
        return fallback, fallback_frame

    def _frame_has_slicer_date_combobox(self, frame) -> bool:
        """True when this frame holds the combobox ``Slicer.select`` will click."""
        return self.retry_with_backoff(
            lambda _retry_step: (frame.get_by_role("combobox", name="SlicerDate", exact=True).count()
                > 0),
            description=f"HosenStatusPage._frame_has_slicer_date_combobox: read for frame={redact_read_error(frame)}",
            retry_on=(PlaywrightError,),
        )

    def _select_date_combobox(self, control: Locator, value: str, settle=None) -> None:
        """Open the resolved date combobox once and choose ``value``.

        The option is taken from this control's frame, including a nested iframe.
        ``Slicer.select`` runs only for an open listbox named ``SlicerDate`` in the
        same frame as that combobox. A miss after settle raises.
        ``settle`` defaults to the Screen 1 hook. Screen 1 callers omit it.
        """
        hook = settle or self._screen_1_settle
        expect(control).to_be_visible(timeout=self.timeout)
        # One open click on the combobox _filter_control already returned.
        control.click(force=True)
        host = control.element_handle().owner_frame()
        if host is None:
            raise AssertionError("Date combobox has no owner frame")
        frames, listbox, listbox_frame = self._wait_for_date_popup(host, value)
        listbox_name = ""
        if listbox is not None:
            listbox_name = normalize_text(listbox.get_attribute("aria-label") or "", rules=TRIM_TEXT)
        if (
            listbox_name == "SlicerDate"
            and listbox_frame is not None
            and self._frame_has_slicer_date_combobox(listbox_frame)
        ):
            self._select_slicer_date(listbox_frame, value, settle=hook)
        else:
            self._click_open_date_option(frames, listbox, value, listbox_frame=listbox_frame)
        hook("after_select")
        shown = normalize_text(control.inner_text(timeout=self.timeout), rules=TRIM_TEXT)
        if value not in shown:
            raise AssertionError(
                f"Slicer 'date' combobox {shown!r} does not contain {value!r}"
            )

    def _wait_for_date_popup(self, host, value: str):
        """Wait until the open list or its option is visible under the combobox frame."""
        deadline = time.monotonic() + (self.timeout / 1000)
        frames = self._frames_under(host)
        listbox: Locator | None = None
        listbox_frame = None
        while True:
            frames = self._frames_under(host)
            listbox, listbox_frame = self._visible_listbox(frames)
            if listbox is not None:
                label = normalize_text(listbox.get_attribute("aria-label") or "", rules=TRIM_TEXT)
                if label == "SlicerDate" or self._visible_named_option(listbox, value, owner_frame=listbox_frame) is not None:
                    return frames, listbox, listbox_frame
            for frame in frames:
                if self._visible_named_option(frame, value) is not None:
                    return frames, listbox, listbox_frame
            if time.monotonic() >= deadline:
                return frames, listbox, listbox_frame

    def _select_slicer_date(self, frame, value: str, settle=None) -> None:
        """Choose ``value`` through Layer 2 when the open listbox is SlicerDate."""
        hook = settle or self._screen_1_settle
        Slicer(
            page=self.page,
            frame=frame,
            definitions=(
                SlicerDefinition(
                    id="date",
                    role_name="SlicerDate",
                    kind="dropdown",
                ),
            ),
            settle=hook,
            timeout_ms=self.timeout, retry_page=self,
        ).select("date", value)

    def _click_open_date_option(self, frames, listbox: Locator | None, value: str, *, listbox_frame=None) -> None:
        """Click the already-open option. Do not click the combobox again."""
        option = None
        if listbox is not None:
            option = self._visible_named_option(listbox, value, owner_frame=listbox_frame)
        if option is None:
            for frame in frames:
                option = self._visible_named_option(frame, value)
                if option is not None:
                    break
        if option is None:
            raise AssertionError(f"Open date option {value!r} was not visible")
        option.click(force=True)

    def _visible_named_option(self, scope, value: str, *, owner_frame=None) -> Locator | None:
        """A visible option named ``value`` inside a listbox or a frame."""
        frame = owner_frame if owner_frame is not None else scope
        is_detached = getattr(frame, "is_detached", None)

        def detached() -> bool:
            return (
                self.page.is_closed() is not True
                and callable(is_detached)
                and is_detached() is True
            )

        # Optional UI: a detached frame cannot display a date option.
        if detached():
            return None

        options = scope.get_by_role("option", name=value, exact=True)

        def read_count(_retry_step):
            try:
                return options.count()
            except PlaywrightError as exc:
                # Optional UI: skip only a confirmed detached frame.
                if "Frame was detached" in str(exc) and detached():
                    return 0
                raise

        count = self.retry_with_backoff(
            read_count,
            description=f"HosenStatusPage._visible_named_option: read for value={redact_read_error(value)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(min(count, 8)):
            item = options.nth(index)

            def read_visible(_retry_step):
                try:
                    return item.is_visible()
                except PlaywrightError as exc:
                    # Optional UI: skip only a confirmed detached frame.
                    if "Frame was detached" in str(exc) and detached():
                        return False
                    raise

            if self.retry_with_backoff(read_visible, description=f"HosenStatusPage._visible_named_option: read for value={redact_read_error(value)}", retry_on=(PlaywrightError,)):
                return item
        return None

    def _choose_dropdown_option(self, control: Locator, value: str) -> None:
        """Open a titled dropdown that is not a combobox and choose one option."""
        expect(control).to_be_visible(timeout=self.timeout)
        control.click(force=True)
        owner = control.element_handle().owner_frame()
        option = owner.get_by_role("option", name=value, exact=True)
        if option.count() == 0:
            option = owner.get_by_text(value, exact=True)
        expect(option.first).to_be_visible(timeout=self.timeout)
        option.first.click(force=True)
        self.dismiss_overlay(options=ESCAPE_OVERLAY)

    def _filter_control(
        self, slicer_id: str, role_names: tuple[str, ...]
    ) -> tuple[Locator | None, tuple[str, ...]]:
        """Dropdown for this filter via ``Slicer.control``, then a name scan."""
        frame = self._report_frame()
        for role_name in role_names:
            control = self._slicer(slicer_id, role_name).control(slicer_id)
            if control.count() > 0:
                return control, (role_name,)
        combos = frame.get_by_role("combobox")
        for index in range(combos.count()):
            combo = combos.nth(index)
            label = normalize_text(
                combo.get_attribute("aria-label")
                or combo.inner_text(timeout=1000)
                or "", rules=TRIM_TEXT
            )
            if not any(role_name in label for role_name in role_names):
                continue
            exact = combo.get_attribute("aria-label") or label.splitlines()[0]
            control = self._slicer(slicer_id, exact).control(slicer_id)
            if control.count() > 0:
                return control, (exact, *role_names)
            return combo, (exact, *role_names)
        titled = self._locate_titled_dropdown(role_names)
        if titled is not None:
            label = normalize_text(titled.get_attribute("aria-label") or "", rules=TRIM_TEXT)
            if label:
                return titled, (label, *role_names)
            return titled, role_names
        return None, role_names

    def _locate_titled_dropdown(self, role_names: tuple[str, ...]) -> Locator | None:
        """Dropdown inside the visual whose title matches a role hint."""
        for child in self._report_frames():
            located = self._mark_titled_dropdown(child, role_names)
            if located is not None:
                return located
        return None

    def _mark_titled_dropdown(self, frame, role_names: tuple[str, ...]) -> Locator | None:
        """Mark the dropdown in one frame, including a nested visual frame."""
        found = self.retry_with_backoff(
            lambda _retry_step: (frame.evaluate(
                """(needles) => {
                  const selector = '[role="combobox"], button, [role="button"], [aria-haspopup="listbox"], [class*="slicer-dropdown"], [class*="dropdown-menu"]';
                  const nodes = [...document.querySelectorAll('div, span, h3, p, button, label')];
                  const mark = (target) => {
                    document.querySelectorAll('[data-hosen-slicer]').forEach((el) => {
                      el.removeAttribute('data-hosen-slicer');
                    });
                    target.setAttribute('data-hosen-slicer', 'active');
                    return true;
                  };
                  const visible = (el) => {
                    const style = window.getComputedStyle(el);
                    if (style.visibility === 'hidden' || style.display === 'none') return false;
                    const rect = el.getBoundingClientRect();
                    return rect.width > 0 && rect.height > 0;
                  };
                  const isClear = (el) => {
                    const label = el.getAttribute('aria-label') || '';
                    const cls = typeof el.className === 'string' ? el.className : '';
                    return label.includes('נקה') || cls.includes('clear');
                  };
                  const dropdownIn = (el) => {
                    const found = [];
                    if (el.matches && el.matches(selector)) found.push(el);
                    found.push(...el.querySelectorAll(selector));
                    const choices = found.filter((node) => visible(node) && !isClear(node));
                    return choices.find((node) => node.getAttribute('role') === 'combobox') || choices[0] || null;
                  };
                  const consider = (node, needle, exact) => {
                    const own = [...node.childNodes]
                      .filter((child) => child.nodeType === Node.TEXT_NODE)
                      .map((child) => child.textContent || '')
                      .join('')
                      .replace(/\\s+/g, ' ')
                      .trim();
                    const label = (node.getAttribute('aria-label') || '').trim();
                    const text = own || (node.innerText || '').replace(/\\s+/g, ' ').trim();
                    const hit = exact
                      ? text === needle || label === needle
                      : (text.length > 0 && text.length <= 40 && text.includes(needle))
                        || (label.length > 0 && label.length <= 40 && label.includes(needle));
                    if (!hit) return false;
                    let current = node;
                    for (let depth = 0; depth < 8 && current; depth += 1) {
                      const hostText = (current.innerText || '').replace(/\\s+/g, ' ').trim();
                      if (hostText.length > 240) break;
                      const target = dropdownIn(current);
                      const name = target ? (target.getAttribute('aria-label') || '') : '';
                      if (target && name !== 'SlicerDate') return mark(target);
                      current = current.parentElement;
                    }
                    return false;
                  };
                  for (const exact of [true, false]) {
                    for (const needle of needles) {
                      for (const node of nodes) {
                        if (consider(node, needle, exact)) return true;
                      }
                    }
                  }
                  return false;
                }""",
                list(role_names),
            )),
            description=f"HosenStatusPage._mark_titled_dropdown: read for role_names={redact_read_error(role_names)}",
            retry_on=(PlaywrightError,),
        )
        if not found:
            return None
        marked = frame.locator("[data-hosen-slicer='active']")
        if marked.count() == 0:
            return None
        return marked.first

    def _selected_label(self, control: Locator, role_names: tuple[str, ...]) -> str:
        expect(control).to_be_visible(timeout=self.timeout)
        text = normalize_text(control.inner_text(timeout=self.timeout), rules=TRIM_TEXT)
        banned = {normalize_text(name, rules=TRIM_TEXT) for name in role_names}
        lines = [line.strip(" ") for line in text.splitlines() if line.strip()]
        values = [line for line in lines if normalize_text(line, rules=TRIM_TEXT) not in banned and line]
        if values:
            return values[-1]
        return text

    def _read_active_filters(self) -> dict:
        selected: dict[str, str] = {}
        for slicer_id, role_names in FILTER_ROLES:
            control, names = self._filter_control(slicer_id, role_names)
            if control is None:
                label = self._smart_filter_label(role_names)
            else:
                label = self._selected_label(control, names)
            if not label or label in role_names:
                chip = self._smart_filter_label(role_names)
                if chip:
                    label = chip
            if label and label not in role_names:
                selected[slicer_id] = label
        return selected

    def _date_textbox(self, label: str) -> Locator | None:
        """Geographic date input. The live control is a textbox, not SlicerDate."""
        frame = self._report_frame()
        field = frame.locator(f"input[aria-label^='{label}']")
        if self.retry_with_backoff(lambda _retry_step: (field.count() > 0 and field.first.is_visible()), description=f"HosenStatusPage._date_textbox: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
            return field.first
        box = frame.get_by_role("textbox", name=re.compile(rf"^{re.escape(label)}"))
        def _read_attempt_E460(_retry_step):
            visible = box.filter(visible=True)
            if visible.count() > 0:
                return ("return", (visible.first))
        _read_signal_E460 = self.retry_with_backoff(_read_attempt_E460, description=f"HosenStatusPage._date_textbox: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,))
        if _read_signal_E460 is not None:
            return _read_signal_E460[1]
        return None

    def _read_textbox_date(self, label: str) -> str:
        """Value typed into a geographic date textbox."""
        field = self._date_textbox(label)
        if field is None:
            return ""
        return self.retry_with_backoff(
            lambda _retry_step: (normalize_text(field.input_value(timeout=1000), rules=TRIM_TEXT)),
            description=f"HosenStatusPage._read_textbox_date: read for label={redact_read_error(label)}",
            retry_on=(PlaywrightError,),
        )

    def _fill_date_textbox(self, label: str, value: str) -> None:
        """Type one geographic date and commit it with Enter.

        Power BI can replace the textbox while the calendar commits. Enter
        and the value check each use a newly resolved node. The press stays
        on a short action timeout.
        """
        fill_input(
            self.page,
            lambda: self._date_textbox(label),
            value,
            options=InputOptions(
                click="force",
                require_visible=True,
                timeout_ms=self.timeout,
                commit=("Enter",),
                commit_timeout_ms=3_000,
                attempts=2,
                missing=lambda: KeyError(f"Slicer 'date_range' has no textbox {label!r}."),
                recovery=InputRecovery(
                    settle=lambda: self._screen_3_settle("after_select"),
                    normalize=partial(normalize_text, rules=TRIM_TEXT),
                    read_displayed=lambda: self._read_textbox_date(label),
                    read_context=lambda: f"HosenStatusPage._fill_date_textbox: read for label={redact_read_error(label)}, value={redact_read_error(value)}",
                    failure=lambda shown, cause: AssertionError(
                        f"Slicer 'date_range' textbox {label!r} shows {shown!r}, "
                        f"expected {value!r}; cause={cause}"
                    ),
                    verify_timeout_ms=8_000,
                ),
            ),
            retry_page=self,
        )

    def _read_date_range_labels(self) -> tuple[str, str]:
        """Selected start and end labels from the two geographic textboxes."""
        return (
            self._read_textbox_date("תאריך התחלה"),
            self._read_textbox_date("תאריך סיום"),
        )

    def select_screen_3_date_range(self, start: str, end: str) -> None:
        """Apply the geographic start date, then the end date."""
        self._fill_date_textbox("תאריך התחלה", start)
        self._fill_date_textbox("תאריך סיום", end)

    def _roles_from(self, table: tuple, slicer_id: str) -> tuple[str, ...]:
        """Placeholder hints for one screen-local filter id."""
        for known_id, role_names in table:
            if known_id == slicer_id:
                return role_names
        known = ", ".join(known_id for known_id, _names in table)
        raise KeyError(f"Unknown slicer id {slicer_id!r}. Known: {known}")

    def _filter_shell_texts(self) -> list[str]:
        """Smart-filter shell texts from top to bottom, including empty placeholders."""
        for frame in self.page.frames:
            if "Sandbox" not in (frame.url or ""):
                continue
            shells = frame.locator("ul.TokensContainer")
            count = self.retry_with_backoff(
                lambda _retry_step: (shells.count()),
                description='HosenStatusPage._filter_shell_texts: read for shells',
                retry_on=(PlaywrightError,),
            )
            boxes: list[tuple[float, str]] = []
            for index in range(count):
                item = shells.nth(index)
                box, text = self.retry_with_backoff(lambda _retry_step: ((item.bounding_box()), (item.inner_text(timeout=2000))), description='HosenStatusPage._filter_shell_texts: read for item', retry_on=(PlaywrightError,))
                if box is None or box["width"] < 8 or box["width"] > 450:
                    continue
                if box["height"] < 8 or box["height"] > 120:
                    continue
                cleaned = (
                    normalize_text(text, rules=TRIM_TEXT).replace("×", "").replace("✕", "").replace("✖", "").strip()
                )
                boxes.append((box["y"], cleaned))
            if boxes:
                boxes.sort(key=lambda pair: pair[0])
                return [text for _top, text in boxes]
        return []

    def _chip_for_role_names(self, role_names: tuple[str, ...]) -> str | None:
        """Chip whose search placeholder matches. None when that input is absent."""
        viewport = self.page.viewport_size or {"width": 1600, "height": 900}
        hints = {normalize_text(name, rules=TRIM_TEXT) for name in role_names}
        for frame in self.page.frames:
            if "Sandbox" not in (frame.url or ""):
                continue
            for hint in role_names:
                candidate = frame.locator(f"input[placeholder*='{hint}']")
                count = self.retry_with_backoff(
                    lambda _retry_step: (candidate.count()),
                    description=f"HosenStatusPage._chip_for_role_names: read for role_names={redact_read_error(role_names)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    item = candidate.nth(index)
                    box = self.retry_with_backoff(
                        lambda _retry_step: (item.bounding_box()),
                        description=f"HosenStatusPage._chip_for_role_names: read for role_names={redact_read_error(role_names)}",
                        retry_on=(PlaywrightError,),
                    )
                    if box is None or box["width"] < 8 or box["height"] < 8:
                        continue
                    center_x = box["x"] + box["width"] / 2
                    center_y = box["y"] + box["height"] / 2
                    if not (
                        0 <= center_x <= viewport["width"]
                        and 0 <= center_y <= viewport["height"]
                    ):
                        continue
                    shell = item.locator(
                        "xpath=ancestor::ul[contains(@class, 'TokensContainer')][1]"
                    )
                    text = self.retry_with_backoff(
                        lambda _retry_step: (shell.inner_text(timeout=2000)),
                        description=f"HosenStatusPage._chip_for_role_names: read for role_names={redact_read_error(role_names)}",
                        retry_on=(PlaywrightError,),
                    )
                    cleaned = (
                        normalize_text(text, rules=TRIM_TEXT).replace("×", "").replace("✕", "").replace("✖", "").strip()
                    )
                    if not cleaned or cleaned.startswith("בחר") or normalize_text(cleaned, rules=TRIM_TEXT) in hints:
                        return ""
                    return cleaned
        return None

    def _read_screen_filter(self, table: tuple, slicer_id: str) -> str:
        """Selected chip for one id. Empty when the box still shows its placeholder."""
        role_names = self._roles_from(table, slicer_id)
        found = self._chip_for_role_names(role_names)
        if found is not None:
            return found
        # level_selected is a button, not a TokensContainer, so it must not
        # consume a chip index. District stays the first shell.
        chip_ids = [
            known_id
            for known_id, _names in table
            if known_id != "level_selected"
        ]
        if slicer_id not in chip_ids:
            return ""
        index = chip_ids.index(slicer_id)
        shells = self._filter_shell_texts()
        if index >= len(shells):
            return ""
        text = shells[index]
        hints = {normalize_text(name, rules=TRIM_TEXT) for name in role_names}
        if not text or text.startswith("בחר") or normalize_text(text, rules=TRIM_TEXT) in hints:
            return ""
        return text

    def _pressed_level(self) -> str:
        """Label of the pressed geographic level button. Empty when none is pressed."""
        frame = self._report_frame()
        for label in ("מחוז", "נפה", "רשות"):
            button = frame.get_by_role("button", name=label, exact=True).filter(visible=True)
            def _read_attempt_E468(_retry_step):
                if button.count() == 0:
                    return ("continue", None)
                target = button.first
                state = " ".join(
                    (
                        target.get_attribute("aria-pressed") or "",
                        target.get_attribute("aria-selected") or "",
                        target.get_attribute("aria-checked") or "",
                    )
                ).lower()
                if "true" in state:
                    return ("return", (label))
            _read_signal_E468 = self.retry_with_backoff(_read_attempt_E468, description='HosenStatusPage._pressed_level: read for button', retry_on=(PlaywrightError,))
            if _read_signal_E468 is not None:
                if _read_signal_E468[0] == 'return':
                    return _read_signal_E468[1]
                elif _read_signal_E468[0] == 'continue':
                    continue
        return ""

    def _read_filter_map(self, table: tuple) -> dict[str, str]:
        """Every id in ``table``. A placeholder box is an empty string."""
        selected = {
            slicer_id: self._read_screen_filter(table, slicer_id)
            for slicer_id, _names in table
        }
        if "level_selected" in selected:
            pressed = self._pressed_level()
            if pressed:
                selected["level_selected"] = pressed
        return selected

    def _press_level_button(self, value: str) -> bool:
        """Click the geographic level button (מחוז, נפה, or רשות) when it is not already pressed."""
        frame = self._report_frame()
        button = frame.get_by_role("button", name=value, exact=True).filter(visible=True)
        try:
            if button.count() == 0:
                return False
            target = button.first
            pressed = (target.get_attribute("aria-pressed") or "").lower()
            if pressed != "true":
                target.click(force=True)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"HosenStatusPage._press_level_button: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        self._screen_3_settle("after_select")
        return True
