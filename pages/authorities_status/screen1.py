"""Authorities Status report — Screen 1."""

from __future__ import annotations

import re
import time
from playwright.sync_api import Locator, expect
from core.components.virtual_grid import collect_virtualized_rows
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, restore_read_state, save_read_state, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY
from core.components.visual import EXACT_VISUAL_ANCESTOR, VisualContainerOptions, find_visual_container

from pages.authorities_status.common import (
    AuthoritiesStatusCommon,
    HEBREW,
    SKIP_CELL,
    load_script,
    plain,
)


_STATUS_HEADINGS = (
    ("coping_well", "מתמודדות", True),
    ("may_struggle", "עלולות להתקשות", False),
    ("struggling", "מתקשות", True),
)


_FACILITY_HEADINGS = (
    ("operation_centers", "מרכזי הפעלה"),
    ("protection_facilities", "מתקני מיגון"),
    ("call_centers_106", "מוקדי 106"),
)


def _trend_from_paint(css: str) -> str:
    """Red arrow paint is down. Green arrow paint is up. Gray and white are ignored."""
    match = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", css or "")
    if match is None:
        return ""
    red, green, blue = int(match.group(1)), int(match.group(2)), int(match.group(3))
    if abs(red - green) < 18 and abs(green - blue) < 18:
        return ""
    if red > green + 25 and red > blue + 25 and red > 120:
        return "down"
    if green > red + 25 and green > blue + 15 and green > 80:
        return "up"
    return ""



SANDBOX_COMBO_VISIBLE_JS = load_script("screen1/sandbox_combo_visible.js")
COUNT_FOR_HEADING_JS = load_script("screen1/count_for_heading.js")
GRID_NEAR_HEADING_JS = load_script("screen1/grid_near_heading.js")
ROW_TREND_JS = load_script("screen1/row_trend.js")
NAMES_UNDER_JS = load_script("screen1/names_under.js")
FACILITY_NEAR_JS = load_script("screen1/facility_near.js")
FACILITY_SIDES_JS = load_script("screen1/facility_sides.js")
FACILITY_SIDES_2_JS = load_script("screen1/facility_sides_2.js")



class AuthoritiesStatusScreen1(AuthoritiesStatusCommon):
    def _screen_1_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the Screen 1 ready locator.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_screen_1_idle()
        return False

    def wait_for_screen_1_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 1 is ready."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        # Optional UI: Screen 1 spinner may be absent; only absence is tolerable, while a stuck spinner must fail.
        # The report may finish loading before this check; a zero count confirms absence.
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage.wait_for_screen_1_idle: read for spinner: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)

    def select_screen_1_filter(self, slicer_id: str, value: str) -> None:
        """Select one label. A later call does not clear labels already chosen."""
        role_name = self._role_name(slicer_id)
        if slicer_id == "date":
            self._select_date(value)
            self.wait_for_screen_1_idle()
            # Date refresh can clear SmartFilter chips. Restore the labels that
            # were selected before the date apply.
            self._restore_screen_1_filters(
                list(self._screen_1_selected.get("district", [])),
                list(self._screen_1_selected.get("sub_district", [])),
            )
            return
        slicer = self._slicer(slicer_id, role_name)
        control = self._visible_slicer_control(slicer, slicer_id)
        sandbox_field, _sandbox_frame = self._sandbox_input(role_name)
        if sandbox_field is not None:
            # Screen 1 district and sub-district are SmartFilter token lists.
            self._select_sandbox(role_name, value)
        elif control is not None:
            # Open from the chevron or the text side so a clear icon is not hit.
            self._select_dropdown_label(control, role_name, value)
        else:
            self._select_sandbox(role_name, value)
        self.wait_for_screen_1_idle()
        self._require_filter_label(slicer_id, value)
        chosen = self._screen_1_selected.setdefault(slicer_id, [])
        if value not in chosen:
            chosen.append(value)
        if slicer_id == "sub_district":
            district = self._current_filter_labels("district")
            if district:
                self._require_filter_label("district", district[0])

    def _open_dropdown_away_from_clear(self, control: Locator) -> None:
        """Open a slicer without clicking a clear or eraser icon."""
        host = control
        def _read_attempt_E004(_retry_step):
            nonlocal host
            climbed = find_visual_container(None, anchor=control, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none'))
            if climbed is not None:
                host = climbed
        self.retry_with_backoff(_read_attempt_E004, description=f"AuthoritiesStatusPage._open_dropdown_away_from_clear: read for control={redact_read_error(control)}", retry_on=(PlaywrightError,))
        chevron = host.locator(
            ".dropdown-chevron, [class*='dropdown-chevron'], "
            ".slicer-dropdown-menu i, [class*='chevron']"
        )
        chevron_count = self.retry_with_backoff(
            lambda _retry_step: (min(chevron.count(), 6)),
            description=f"AuthoritiesStatusPage._open_dropdown_away_from_clear: read for control={redact_read_error(control)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(chevron_count):
            icon = chevron.nth(index)
            try:
                if not icon.is_visible():
                    continue
                label = plain(
                    (icon.get_attribute("aria-label") or "")
                    + " "
                    + (icon.get_attribute("title") or "")
                    + " "
                    + (icon.get_attribute("class") or "")
                ).casefold()
                if any(token in label for token in ("clear", "eraser", "נקה", "הסר")):
                    continue
                icon.click(force=True)
                return
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._open_dropdown_away_from_clear: read for control={redact_read_error(control)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        box = self.retry_with_backoff(
            lambda _retry_step: (control.bounding_box()),
            description=f"AuthoritiesStatusPage._open_dropdown_away_from_clear: read for control={redact_read_error(control)}",
            retry_on=(PlaywrightError,),
        )
        if box is not None and box.get("width", 0) > 16:
            # Prefer the text side. Trailing icons sit at the far edge.
            control.click(
                force=True,
                position={
                    "x": max(12, min(box["width"] * 0.35, box["width"] - 28)),
                    "y": max(8, box["height"] / 2),
                },
            )
            return
        control.click(force=True)

    def _pick_open_filter_choice(self, value: str) -> bool:
        """Click a visible open-list row named ``value``. False when none is visible."""
        pattern = re.compile(re.escape(value))
        for frame in self.page.frames:
            candidates = (
                frame.get_by_role("option", name=value, exact=True),
                frame.get_by_role("radio", name=value, exact=True),
                frame.get_by_role("checkbox", name=value, exact=True),
                frame.get_by_role("treeitem", name=value, exact=True),
                frame.locator("[class*='slicerText'], [class*='slicerItem']").filter(
                    has_text=pattern
                ),
            )
            for candidate in candidates:
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(candidate.count(), 8)),
                    description=f"AuthoritiesStatusPage._pick_open_filter_choice: read for value={redact_read_error(value)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    node = candidate.nth(index)
                    try:
                        if not node.is_visible():
                            continue
                        node.click(force=True)
                        return True
                    except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                        if isinstance(read_error, (ReadError, LoadTimeoutError)):
                            raise
                        raise ReadError(f"AuthoritiesStatusPage._pick_open_filter_choice: read for value={redact_read_error(value)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        return False

    def _select_dropdown_label(
        self, control: Locator, role_name: str, value: str
    ) -> None:
        """Open ``control`` and choose ``value`` from the painted list."""
        expect(control).to_be_visible(timeout=self.timeout)
        self._open_dropdown_away_from_clear(control)
        if self._pick_open_filter_choice(value):
            self.dismiss_overlay(options=ESCAPE_OVERLAY)
            return
        try:
            self.dismiss_overlay(options=ESCAPE_OVERLAY)
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._select_dropdown_label: cleanup for role_name={redact_read_error(role_name)}")
        field, _frame = self._sandbox_input(role_name)
        if field is not None:
            self._select_sandbox(role_name, value)

    def _chips_match_slicer(self, slicer_id: str, chips: list[str]) -> bool:
        """True when sandbox chips belong to this Screen 1 slicer."""
        if slicer_id == "district":
            return self._chip_texts_match_placeholder("בחירת מחוז", chips)
        if slicer_id == "sub_district":
            return self._chip_texts_match_placeholder("בחירת נפה", chips)
        return True

    def _current_filter_labels(self, slicer_id: str) -> list[str]:
        """One live read of selected labels. Empty when the control is a placeholder."""
        role_name = self._role_name(slicer_id)
        chips = self._chips(role_name)
        if chips and self._chips_match_slicer(slicer_id, chips):
            return chips
        slicer = self._slicer(slicer_id, role_name)
        control = self._visible_slicer_control(slicer, slicer_id)
        if control is None:
            return []
        shown = self.retry_with_backoff(
            lambda _retry_step: (plain(control.inner_text(timeout=min(self.timeout, 2000)))),
            description=f"AuthoritiesStatusPage._current_filter_labels: read for slicer_id={redact_read_error(slicer_id)}",
            retry_on=(PlaywrightError,),
        )
        if not shown or shown == role_name:
            return []
        if slicer_id in {"district", "sub_district"} and not self._chips_match_slicer(
            slicer_id, [shown]
        ):
            return []
        return [shown]

    def _live_filter_labels(self, slicer_id: str) -> list[str]:
        """Selected labels from a sandbox chip, else the combobox text."""
        deadline = time.monotonic() + self.timeout / 1000
        labels: list[str] = []
        while True:
            labels = self._current_filter_labels(slicer_id)
            if labels:
                return labels
            if time.monotonic() >= deadline:
                break
            # Sandbox token lists can disappear for a few seconds after a pick.
            self.page.wait_for_timeout(250)
        return labels

    def _await_live_filter_labels(
        self, slicer_id: str, expected: list[str] | None = None
    ) -> list[str]:
        """Wait until live labels return. Raise when the painted selection stays empty."""
        shown = self._live_filter_labels(slicer_id)
        if expected:
            if any(
                want in item or item in want
                for want in expected
                for item in shown
            ):
                return shown
        elif shown:
            return shown
        role_name = self._role_name(slicer_id)
        raise AssertionError(
            f"Slicer {role_name!r} shows {shown!r} after waiting for {expected or 'a selected label'!r}"
        )

    def _restore_screen_1_filters(
        self, district: list[str], sub_district: list[str]
    ) -> None:
        """Put district and sub-district back when a date apply cleared them."""
        if district:
            for label in district:
                self._reselect_sandbox_after_date("בחירת מחוז", label)
            self._await_live_filter_labels("district", district)
        if sub_district:
            for label in sub_district:
                self._reselect_sandbox_after_date("בחירת נפה", label)
            self._await_live_filter_labels("sub_district", sub_district)

    def _reselect_sandbox_after_date(self, placeholder: str, value: str) -> None:
        """Re-pick a SmartFilter chip after a date change emptied the hidden select."""
        last_error = ""
        for _attempt in range(3):
            field, frame = self._wait_sandbox_input(placeholder)
            if field is None or frame is None:
                last_error = "no sandbox input"
                continue
            self._wait_sandbox_options(frame, placeholder, timeout_ms=self.timeout)
            picked = self._sandbox_pick_now(frame, placeholder, value)
            if not picked.get("ok"):
                self._open_sandbox_dropdown(field, frame)
                self._pick_sandbox_choice(field, value)
            deadline = time.monotonic() + self.timeout / 1000
            while time.monotonic() < deadline:
                if self._sandbox_has_value(placeholder, value):
                    self.wait_for_screen_1_idle()
                    if self._sandbox_has_value(placeholder, value):
                        return
                    break
                self.page.wait_for_timeout(250)
            last_error = str(self._chips(placeholder))
        raise AssertionError(
            f"Slicer {placeholder!r} shows {last_error!r} and does not contain {value!r}"
        )

    def wait_for_screen_1_filter_labels(self) -> None:
        """Wait until Screen 1 district and sub-district labels are live."""
        self.wait_for_screen_1_idle()
        remembered_district = list(self._screen_1_selected.get("district", []))
        remembered_sub = list(self._screen_1_selected.get("sub_district", []))
        if remembered_district or remembered_sub:
            self._restore_screen_1_filters(remembered_district, remembered_sub)
            return
        district = self._live_filter_labels("district")
        sub_district = self._live_filter_labels("sub_district")
        if not district and not sub_district:
            raise AssertionError(
                "Screen 1 district and sub-district labels were empty after settle"
            )

    def _require_filter_label(self, slicer_id: str, value: str) -> None:
        """Fail when the live district or sub-district control does not show ``value``."""
        shown = self._live_filter_labels(slicer_id)
        if any(value in item or item in value for item in shown):
            return
        role_name = self._role_name(slicer_id)
        raise AssertionError(
            f"Slicer {role_name!r} shows {shown!r} and does not contain {value!r}"
        )

    def _sandbox_combo_visible(self, placeholder: str) -> bool:
        """True when the SmartFilter combo for ``placeholder`` is on screen.

        A selected chip clears the input placeholder, so the prompt locator
        alone is not enough after district or sub-district is chosen.
        """
        field, _frame = self._sandbox_input(placeholder)
        if field is not None:
            if self.retry_with_backoff(lambda _retry_step: (field.is_visible()), description=f"AuthoritiesStatusPage._sandbox_combo_visible: read for placeholder={redact_read_error(placeholder)}", retry_on=(PlaywrightError,)):
                return True
        for frame in self.page.frames:
            if "sandbox" not in (frame.url or "").lower():
                continue
            visible = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(
                    SANDBOX_COMBO_VISIBLE_JS,
                    placeholder,
                )),
                description=f"AuthoritiesStatusPage._sandbox_combo_visible: read for placeholder={redact_read_error(placeholder)}",
                retry_on=(PlaywrightError,),
            )
            if visible:
                return True
        return False

    def section_anchor_visible(self, section: str) -> bool:
        """True when that Screen 1 block is on the landing page."""
        def _read_attempt_E059(_retry_step):
            if section == "date":
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת תאריך", exact=True
                )
                return ("return", (control.count() > 0 and control.first.is_visible()))
            if section == "filters":
                return ("return", (self._sandbox_combo_visible("בחירת מחוז")))
            if section == "survey_status":
                return ("return", (self._document_visible("רשויות הזינו את הסקר")))
            if section == "authorities_status":
                return ("return", (self._document_visible("מתמודדות", exact=True)))
            if section == "facilities":
                return ("return", (self._document_visible("מרכזי הפעלה")))
            if section == "missing_daily_report":
                return ("return", (self._document_visible("לא הוזן")))
        _read_signal_E059 = self.retry_with_backoff(_read_attempt_E059, description=f"AuthoritiesStatusPage.section_anchor_visible: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,))
        if _read_signal_E059 is not None:
            return _read_signal_E059[1]
        return False

    def _document_visible(self, label: str, *, exact: bool = False) -> bool:
        node = self._report_frame().get_by_role("document", name=label, exact=exact)
        return node.count() > 0 and node.first.is_visible()

    def _svg_text(self, section: Locator, aria_prefix: str) -> str:
        """Displayed digit of the first SVG whose accessible name starts with ``aria_prefix``."""
        node = section.locator(f"svg[aria-label^='{aria_prefix}']")
        if self.retry_with_backoff(lambda _retry_step: (node.count() == 0), description=f"AuthoritiesStatusPage._svg_text: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,)):
            return ""
        return self._digit_text(node)

    def read_screen_1_metrics(self) -> dict:
        """Screen 1 date, filters, survey, status, facilities, and missing report."""
        expect(self._report_ready_locator()).to_be_visible(timeout=self.timeout)
        self.wait_for_screen_1_filter_labels()
        district = self._await_live_filter_labels("district")
        sub_district = self._await_live_filter_labels("sub_district")
        return {
            "filters": {
                "district": district[0] if district else "",
                "sub_district": sub_district,
            },
            "date": self._read_date(),
            "survey_status": self._read_survey_status(),
            "authorities_status": self._read_authorities_status(),
            "facilities": self._read_facilities(),
            "missing_daily_report": self._read_missing_daily_report(),
        }

    def _survey_measure_text(self, selector: str) -> str:
        """Digit painted inside one survey SVG. Empty when that text never appears."""
        return self._digit_text(self._report_frame().locator(selector))

    def _count_for_heading(self, label: str, *, exact: bool) -> str:
        """Status count nearest this heading. The column grid and the number sit apart."""
        frame = self._report_frame()
        heading = frame.get_by_role("document", name=label, exact=exact)
        if False:  # Keep callback assignments local to the enclosing function.
            found = None
        def _read_attempt_E069(_retry_step):
            nonlocal found
            if heading.count() == 0:
                return ("return", (""))
            found = heading.first.evaluate(
                COUNT_FOR_HEADING_JS
            )
        _read_signal_E069 = self.retry_with_backoff(_read_attempt_E069, description=f"AuthoritiesStatusPage._count_for_heading: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,))
        if _read_signal_E069 is not None:
            return _read_signal_E069[1]
        if not found:
            return ""
        svg = frame.locator('svg[data-authorities-count="active"]')
        try:
            return self._digit_text(svg)
        finally:
            try:
                svg.first.evaluate(
                    "node => node.removeAttribute('data-authorities-count')"
                )
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._count_for_heading: cleanup for label={redact_read_error(label)}")

    def _grid_near_heading(self, label: str, *, exact: bool) -> Locator | None:
        """Authority grid nearest this heading. The count visual does not contain it."""
        frame = self._report_frame()
        heading = frame.get_by_role("document", name=label, exact=exact)
        if False:  # Keep callback assignments local to the enclosing function.
            found = None
        def _read_attempt_E071(_retry_step):
            nonlocal found
            if heading.count() == 0:
                return ("return", (None))
            found = heading.first.evaluate(
                GRID_NEAR_HEADING_JS
            )
        _read_signal_E071 = self.retry_with_backoff(_read_attempt_E071, description=f"AuthoritiesStatusPage._grid_near_heading: read for label={redact_read_error(label)}", retry_on=(PlaywrightError,))
        if _read_signal_E071 is not None:
            return _read_signal_E071[1]
        if not found:
            return None
        return frame.locator('[data-authorities-grid="active"]').first

    def _painted_svg_digit(self, svg: Locator) -> str:
        """Digit from SVG text or tspan. aria-label is used only as a fallback."""
        digit = re.compile(r"\d")
        def _read_attempt_E072(_retry_step):
            if svg.count() == 0:
                return ("return", (""))
            expect(svg.first).to_be_visible(timeout=self.timeout)
        _read_signal_E072 = self.retry_with_backoff(_read_attempt_E072, description=f"AuthoritiesStatusPage._painted_svg_digit: read for svg={redact_read_error(svg)}", retry_on=(PlaywrightError, AssertionError,))
        if _read_signal_E072 is not None:
            return _read_signal_E072[1]
        text = svg.first.locator("text, tspan").filter(has_text=digit)
        if False:  # Keep callback assignments local to the enclosing function.
            painted = None
        def _read_attempt_E073(_retry_step):
            nonlocal numbers, painted
            expect(text.first).to_be_visible(timeout=self.timeout)
            painted = plain(text.first.text_content(timeout=self.timeout) or "")
            numbers = re.findall(r"\d+", painted.replace(",", ""))
            if numbers:
                return ("return", (numbers[0]))
        _read_signal_E073 = self.retry_with_backoff(_read_attempt_E073, description=f"AuthoritiesStatusPage._painted_svg_digit: read for svg={redact_read_error(svg)}", retry_on=(PlaywrightError, AssertionError,))
        if _read_signal_E073 is not None:
            return _read_signal_E073[1]
        def _read_attempt_E074(_retry_step):
            nonlocal numbers, painted
            painted = plain(svg.first.text_content(timeout=self.timeout) or "")
            numbers = re.findall(r"\d+", painted.replace(",", ""))
            if numbers:
                return ("return", (numbers[0]))
        _read_signal_E074 = self.retry_with_backoff(_read_attempt_E074, description=f"AuthoritiesStatusPage._painted_svg_digit: read for svg={redact_read_error(svg)}", retry_on=(PlaywrightError,))
        if _read_signal_E074 is not None:
            return _read_signal_E074[1]
        label = self.retry_with_backoff(
            lambda _retry_step: (plain(svg.first.get_attribute("aria-label") or "")),
            description=f"AuthoritiesStatusPage._painted_svg_digit: read for svg={redact_read_error(svg)}",
            retry_on=(PlaywrightError,),
        )
        numbers = re.findall(r"\d+", label)
        return numbers[0] if numbers else ""

    def _survey_filled_digit(self) -> str:
        """Painted Screen 1 survey count beside רשויות הזינו את הסקר."""
        caption = "רשויות הזינו את הסקר"
        node = self._visible_text(caption)
        host = None
        if node is not None:
            climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: 'AuthoritiesStatusPage._survey_filled_digit: read for climbed'), retry_page=self)
            if climbed is not None:
                host = climbed
        if host is None:
            host = node
        svg = None
        if host is not None:
            named = host.locator("svg[aria-label^='GOALS_COUNT_MUNI']")
            if self.retry_with_backoff(lambda _retry_step: (named.count() > 0), description='AuthoritiesStatusPage._survey_filled_digit: read for named', retry_on=(PlaywrightError,)):
                svg = named
            if svg is None:
                scoped = host.locator("svg")
                if self.retry_with_backoff(lambda _retry_step: (scoped.count() > 0), description='AuthoritiesStatusPage._survey_filled_digit: read for scoped', retry_on=(PlaywrightError,)):
                    svg = scoped
        if svg is None:
            svg = self._report_frame().locator("svg[aria-label^='GOALS_COUNT_MUNI']")
        painted = self._painted_svg_digit(svg)
        if painted:
            return painted
        return self._survey_measure_text("svg[aria-label^='GOALS_COUNT_MUNI']")

    def _read_survey_status(self) -> dict:
        """Filled count from the painted survey card, then the out-of total."""
        return {
            "filled": self._survey_filled_digit(),
            "out_of": self._survey_measure_text("svg[aria-label*='Muni_Code']"),
        }

    def _read_authorities_status(self) -> dict:
        found = {}
        for key, heading, exact in _STATUS_HEADINGS:
            section = self._section(heading, exact=exact)
            count = ""
            if section is not None:
                count = self._svg_text(section, "count_records")
            if not count:
                count = self._count_for_heading(heading, exact=exact)
            grid = self._grid_near_heading(heading, exact=exact)
            if grid is None and section is not None:
                nested = section.get_by_role("grid")
                if self.retry_with_backoff(lambda _retry_step: (nested.count() > 0), description='AuthoritiesStatusPage._read_authorities_status: read for nested', retry_on=(PlaywrightError,)):
                    grid = nested.first
            found[key] = {
                "count": count,
                "authorities": self._status_rows(grid) if grid is not None else [],
            }
        return found

    def _row_trend(self, row: Locator) -> str:
        """Arrow word from an accessible name, otherwise from the triangle fill."""
        signals = self.retry_with_backoff(
            lambda _retry_step: (row.evaluate(
                ROW_TREND_JS
            )),
            description=f"AuthoritiesStatusPage._row_trend: read for row={redact_read_error(row)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(signals, dict):
            return ""
        for label in signals.get("labels") or []:
            word = plain(label)
            folded = word.lower()
            if folded in {"up", "down", "flat"}:
                return folded
            if "כלפי מטה" in word:
                return "down"
            if "כלפי מעלה" in word:
                return "up"
        for paint in signals.get("paints") or []:
            trend = _trend_from_paint(paint)
            if trend:
                return trend
        return ""

    def _status_rows(self, grid: Locator) -> list[dict]:
        def read_visible(current: Locator) -> list[dict]:
            name_index = self._header_index(current, "רשות")
            score_index = self._header_index(current, "ציון")
            rows = current.get_by_role("row")
            found: list[dict] = []
            count = self.retry_with_backoff(
                lambda _retry_step: (rows.count()),
                description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    item = None
                    texts = None
                _read_state_E083 = {}
                def _read_attempt_E083(_retry_step):
                    nonlocal found, item, texts
                    if _read_state_E083:
                        if 'found' in _read_state_E083:
                            found = restore_read_state(_read_state_E083['found'])
                        if 'item' in _read_state_E083:
                            item = restore_read_state(_read_state_E083['item'])
                        if 'texts' in _read_state_E083:
                            texts = restore_read_state(_read_state_E083['texts'])
                    else:
                        _read_state_E083['__saved__'] = True
                        try:
                            _read_state_E083['found'] = save_read_state(found)
                        except NameError:
                            pass  # The variable is initialized by this read.
                        try:
                            _read_state_E083['item'] = save_read_state(item)
                        except NameError:
                            pass  # The variable is initialized by this read.
                        try:
                            _read_state_E083['texts'] = save_read_state(texts)
                        except NameError:
                            pass  # The variable is initialized by this read.
                    if row.get_by_role("columnheader").count() > 0:
                        return ("continue", None)
                    cells = row.get_by_role("gridcell")
                    texts = []
                    for cell_index in range(cells.count()):
                        raw = cells.nth(cell_index).inner_text(timeout=500) or ""
                        texts.append(plain(raw.split("\n")[0]))
                    name = texts[name_index] if 0 <= name_index < len(texts) else ""
                    score = texts[score_index] if 0 <= score_index < len(texts) else ""
                    if not name:
                        for text in texts:
                            if text in SKIP_CELL or not text:
                                continue
                            if HEBREW.search(text):
                                name = text
                            elif re.search(r"\d", text) and not score:
                                score = text
                    if not name:
                        return ("continue", None)
                    item = {"name": name, "score": score}
                    trend = self._row_trend(row)
                    if trend:
                        item["trend"] = trend
                    found.append(item)
                _read_signal_E083 = self.retry_with_backoff(_read_attempt_E083, description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}", retry_on=(PlaywrightError,))
                if _read_signal_E083 is not None:
                    if _read_signal_E083[0] == 'continue':
                        continue
            return found

        return collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: row.get("name", ""),
            timeout_ms=self.timeout,
        )

    def _read_facilities(self) -> dict:
        found = {}
        for key, heading in _FACILITY_HEADINGS:
            section = self._section(heading)
            if section is None:
                sides = {
                    "open": {"count": "", "authorities": []},
                    "closed": {"count": "", "authorities": []},
                }
            else:
                sides = self._facility_sides(section)
            near = self._facility_near(heading)
            for side_name in ("open", "closed"):
                if not sides[side_name]["count"]:
                    sides[side_name]["count"] = near[side_name]["count"]
                if not sides[side_name]["authorities"]:
                    sides[side_name]["authorities"] = near[side_name]["authorities"]
                if (
                    not sides[side_name]["authorities"]
                    and sides[side_name]["count"] not in ("", "0")
                ):
                    word = "פתוחים" if side_name == "open" else "סגורים"
                    sides[side_name]["authorities"] = self._names_under(heading, word)
            block = {
                "open": sides["open"],
                "closed": sides["closed"],
            }
            if key == "operation_centers":
                block["unknown_in"] = self._survey_measure_text(
                    "svg[aria-label^='unknownCenter']"
                )
            if key == "protection_facilities":
                block["partially_open_count"] = self._survey_measure_text(
                    "svg[aria-label^='openPartMigun']"
                )
            found[key] = block
        return found

    def _names_under(self, heading: str, word: str) -> list[str]:
        """Hebrew names in the column under ``word``, nearest this facility heading."""
        frame = self._report_frame()
        names = self.retry_with_backoff(
            lambda _retry_step: (frame.locator("body").evaluate(
                NAMES_UNDER_JS,
                {"heading": heading, "word": word},
            )),
            description=f"AuthoritiesStatusPage._names_under: read for heading={redact_read_error(heading)}, word={redact_read_error(word)}",
            retry_on=(PlaywrightError,),
        )
        if not isinstance(names, list):
            return []
        return [str(name) for name in names if name]

    def _facility_near(self, heading: str) -> dict:
        """Open and closed counts nearest this facility heading."""
        sides = {
            "open": {"count": "", "authorities": []},
            "closed": {"count": "", "authorities": []},
        }
        frame = self._report_frame()
        paired = self.retry_with_backoff(
            lambda _retry_step: (frame.locator("body").evaluate(
                FACILITY_NEAR_JS,
                heading,
            )),
            description=f"AuthoritiesStatusPage._facility_near: read for heading={redact_read_error(heading)}",
            retry_on=(PlaywrightError,),
        )
        if isinstance(paired, dict):
            sides["open"]["count"] = paired.get("open") or ""
            sides["closed"]["count"] = paired.get("closed") or ""
        for side_name in ("open", "closed"):
            grid = frame.locator(f'[data-facility-side="{side_name}"]')
            if self.retry_with_backoff(lambda _retry_step: (grid.count() > 0), description=f"AuthoritiesStatusPage._facility_near: read for heading={redact_read_error(heading)}", retry_on=(PlaywrightError,)):
                sides[side_name]["authorities"] = self._name_rows(grid.first)
        return sides

    def _facility_sides(self, section: Locator) -> dict:
        """Open and closed counts plus authority names, paired by the nearby label."""
        sides = {
            "open": {"count": "", "authorities": []},
            "closed": {"count": "", "authorities": []},
        }
        paired = self.retry_with_backoff(
            lambda _retry_step: (section.evaluate(
                FACILITY_SIDES_JS
            )),
            description=f"AuthoritiesStatusPage._facility_sides: read for section={redact_read_error(section)}",
            retry_on=(PlaywrightError,),
        )
        sides["open"]["count"] = paired.get("open", "") if isinstance(paired, dict) else ""
        sides["closed"]["count"] = paired.get("closed", "") if isinstance(paired, dict) else ""
        grids = section.get_by_role("grid")
        count = self.retry_with_backoff(
            lambda _retry_step: (grids.count()),
            description=f"AuthoritiesStatusPage._facility_sides: read for section={redact_read_error(section)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            grid = grids.nth(index)
            which = self.retry_with_backoff(
                lambda _retry_step: (grid.evaluate(
                    FACILITY_SIDES_2_JS
                )),
                description=f"AuthoritiesStatusPage._facility_sides: read for section={redact_read_error(section)}",
                retry_on=(PlaywrightError,),
            )
            if which not in sides:
                continue
            sides[which]["authorities"] = self._name_rows(grid)
        return sides

    def _name_rows(self, grid: Locator) -> list[str]:
        def read_visible(current: Locator) -> list[dict[str, str]]:
            rows = current.get_by_role("row")
            found: list[dict[str, str]] = []
            count = self.retry_with_backoff(
                lambda _retry_step: (rows.count()),
                description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                row = rows.nth(index)
                _read_state_E091 = {}
                def _read_attempt_E091(_retry_step):
                    nonlocal found
                    if _read_state_E091:
                        if 'found' in _read_state_E091:
                            found = restore_read_state(_read_state_E091['found'])
                    else:
                        _read_state_E091['__saved__'] = True
                        try:
                            _read_state_E091['found'] = save_read_state(found)
                        except NameError:
                            pass  # The variable is initialized by this read.
                    if row.get_by_role("columnheader").count() > 0:
                        return ("continue", None)
                    cells = row.get_by_role("gridcell")
                    name = ""
                    for cell_index in range(cells.count()):
                        raw = cells.nth(cell_index).inner_text(timeout=500) or ""
                        text = plain(raw.split("\n")[0])
                        if not text or text in SKIP_CELL or not HEBREW.search(text):
                            continue
                        name = text
                        break
                    if name:
                        found.append({"name": name})
                _read_signal_E091 = self.retry_with_backoff(_read_attempt_E091, description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}", retry_on=(PlaywrightError,))
                if _read_signal_E091 is not None:
                    if _read_signal_E091[0] == 'continue':
                        continue
            return found

        rows = collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: row.get("name", ""),
            timeout_ms=self.timeout,
        )
        return [row["name"] for row in rows if row.get("name")]

    def _read_missing_daily_report(self) -> dict:
        """Missing daily-report names from the list under that heading.

        Count is the number of names on that list. An empty list is 0.
        """
        names: list[str] = []
        grid = self._grid_near_heading("לא הוזן", exact=False)
        if grid is None:
            section = self._section("לא הוזן")
            if section is not None:
                grids = section.get_by_role("grid")
                if self.retry_with_backoff(lambda _retry_step: (grids.count() > 0), description='AuthoritiesStatusPage._read_missing_daily_report: read for grids', retry_on=(PlaywrightError,)):
                    grid = grids.first
        if grid is None:
            return {"count": "", "authorities": names}
        names = self._name_rows(grid)
        return {"count": str(len(names)), "authorities": names}
