"""Tab navigation, date range, and slicer controls."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, expect
from playwright.sync_api import Error as PlaywrightError
from core.errors import redact_read_error
from core.components.input import InputOptions, fill_input, find_input
from core.text import normalize_text
from pages.public_inquiries.helpers import CELL_TEXT


_DATE_RANGE = re.compile(r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})")


class PublicInquiriesFilters:
    """Tab navigation, date range, and slicer controls."""

    def apply_date_range(self, date_range: str) -> None:
        """Show the YAML range. One toggle click leaves the default period."""
        target = self._normalize_range(date_range)
        start, separator, end = target.partition(" - ")
        if (
            not separator
            or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", start)
            or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", end)
        ):
            raise ValueError(
                f"date_range must be DD/MM/YYYY - DD/MM/YYYY, got {date_range!r}"
            )
        if self.read_date_range() == target:
            self._wait_for_report_settled()
            return
        if not self._date_inputs_ready():
            self._click_period_toggle()
            self._expect_date_inputs_ready()
        elif self._current_screen_id == "screen_4":
            # Current-day inputs can already be visible. One click leaves that
            # default period so Tab commits the typed range to the visual.
            self._click_period_toggle()
            self._expect_date_inputs_ready()
        shown = ""
        for _attempt in range(2):
            filled_start = self._fill_date_input("תאריך התחלה", "Start date", start)
            filled_end = self._fill_date_input("תאריך סיום", "End date", end)
            if not filled_start or not filled_end:
                raise AssertionError(
                    "Date inputs stayed unavailable after the period toggle"
                )
            self._wait_for_report_settled()
            shown = self.read_date_range()
            if shown == target:
                return
        raise AssertionError(
            f"Date range shows {shown!r}, expected {target!r}"
        )

    def read_date_range(self) -> str:
        """Range from the two date inputs, or an empty string when they are locked."""
        start = self._input_value("תאריך התחלה", "Start date")
        end = self._input_value("תאריך סיום", "End date")
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", start) and re.fullmatch(
            r"\d{2}/\d{2}/\d{4}", end
        ):
            return f"{start} - {end}"
        return ""

    def slicer_is_visible(self, slicer_id: str) -> bool:
        """True when this slicer id has a visible combobox. Does not open it."""
        control = self._slicer_control(slicer_id)
        if control is None:
            return False
        return self.retry_with_backoff(
            lambda _retry_step: (control.is_visible(timeout=1_500)),
            description=f"PublicInquiriesPage.slicer_is_visible: read for slicer_id={redact_read_error(slicer_id)}",
            retry_on=(PlaywrightError,),
        )

    def read_slicer_text(self, slicer_id: str) -> str:
        """Visible slicer text. Does not open the dropdown or select a value."""
        control = self._slicer_control(slicer_id)
        if control is None:
            return ""
        return self.retry_with_backoff(
            lambda _retry_step: (normalize_text(control.inner_text(timeout=self.timeout), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage.read_slicer_text: read for slicer_id={redact_read_error(slicer_id)}",
            retry_on=(PlaywrightError,),
        )

    def open_screen(self, screen_id: str) -> None:
        """Open one of the four screens and wait until its title and data locator show."""
        if screen_id not in self.SCREEN_TITLES:
            raise ValueError(f"Unknown screen_id {screen_id!r}")
        self._current_screen_id = screen_id
        if screen_id == "screen_1":
            if not self._any_kpi_visible():
                for label in self._SCREEN_1_TAB_CANDIDATES:
                    if self._tab_is_visible(label):
                        self._click_tab(label)
                        break
        else:
            self._open_tab(self.TAB_LABELS[screen_id])
        self._wait_for_report_settled()

    def _slicer_control(self, slicer_id: str) -> Locator | None:
        aliases = self._SLICER_ALIASES.get(slicer_id)
        if not aliases:
            return None
        frame = self._report_frame()
        for name in aliases:
            locator = frame.get_by_role("combobox", name=name, exact=True)
            if self.retry_with_backoff(lambda _retry_step: (locator.count() > 0 and locator.first.is_visible(timeout=400)), description=f"PublicInquiriesPage._slicer_control: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,)):
                return locator.first
        try:
            control = self._slicer.control(slicer_id)
        except KeyError:
            return None
        if self.retry_with_backoff(lambda _retry_step: (control.count() > 0), description=f"PublicInquiriesPage._slicer_control: read for slicer_id={redact_read_error(slicer_id)}", retry_on=(PlaywrightError,)):
            return control.first
        return None

    def _tab_is_visible(self, label: str) -> bool:
        locator = self._tab_locator(label)
        return self.retry_with_backoff(
            lambda _retry_step: (locator.is_visible(timeout=800)),
            description=f"PublicInquiriesPage._tab_is_visible: read for label={redact_read_error(label)}",
            retry_on=(PlaywrightError,),
        )

    def _open_tab(self, labels: tuple[str, ...]) -> None:
        for label in labels:
            if self._tab_is_visible(label):
                self._click_tab(label)
                return
        self._click_tab(labels[0])

    def _wait_for_report_settled(self) -> None:
        """Hide a visible loading spinner, then require this screen's ready locator."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        if self.retry_with_backoff(lambda _retry_step: (spinner.count() > 0), description='PublicInquiriesPage._wait_for_report_settled: read for spinner', retry_on=(PlaywrightError, AssertionError,)):
            expect(spinner.first).to_be_hidden(timeout=self.timeout)
        self._wait_until_ready(self._current_screen_id)

    def _date_inputs_ready(self) -> bool:
        """True when both date inputs are visible and enabled."""
        start = self._date_field("תאריך התחלה", "Start date")
        end = self._date_field("תאריך סיום", "End date")
        return self.retry_with_backoff(
            lambda _retry_step: (start.is_visible(timeout=1_000)
                and start.is_enabled(timeout=1_000)
                and end.is_visible(timeout=1_000)
                and end.is_enabled(timeout=1_000)),
            description='PublicInquiriesPage._date_inputs_ready: read for start',
            retry_on=(PlaywrightError,),
        )

    def _expect_date_inputs_ready(self) -> None:
        """Fail when the toggle click does not reveal both date inputs."""
        start = self._date_field("תאריך התחלה", "Start date")
        end = self._date_field("תאריך סיום", "End date")
        expect(start).to_be_visible(timeout=self.timeout)
        expect(start).to_be_enabled(timeout=self.timeout)
        expect(end).to_be_visible(timeout=self.timeout)
        expect(end).to_be_enabled(timeout=self.timeout)

    def _click_period_toggle(self) -> None:
        """Click the filter-bar label כלל התאריכים or יום נוכחי, once."""
        toggle = self._period_toggle()
        expect(toggle).to_be_visible(timeout=self.timeout)
        toggle.click(force=True)

    def _period_toggle(self) -> Locator:
        """Visible action button that unlocks the start and end date inputs."""
        frame = self._report_frame()
        toggle = frame.locator(".visual-actionButton").filter(has_text=self._PERIOD_TOGGLE_LABELS[0])
        for label in self._PERIOD_TOGGLE_LABELS:
            toggle = toggle.or_(frame.locator(".visual-actionButton").filter(has_text=label))
            toggle = toggle.or_(frame.get_by_role("button", name=label, exact=True))
        return toggle.filter(visible=True).first

    def _date_field(self, hebrew: str, english: str) -> Locator:
        """Visible bilingual date input. Enabled state is checked by the caller."""
        frame = self._report_frame()
        return find_input(frame, [hebrew, english], visible_only=True)

    def _click_tab(self, label: str) -> None:
        locator = self._tab_locator(label)
        expect(locator).to_be_visible(timeout=self.timeout)
        locator.click(force=True)

    def _tab_locator(self, label: str) -> Locator:
        """Page-rail name is 'ניווט בין עמודים . {label}', anchored so משובים is not תחקור משובים."""
        frame = self._report_frame()
        pattern = re.compile(rf"ניווט בין עמודים\s*\.\s*{re.escape(label)}$")
        return (
            frame.get_by_role("link", name=pattern)
            .or_(frame.get_by_role("img", name=pattern))
            .or_(frame.get_by_role("button", name=pattern))
            .filter(visible=True)
            .first
        )

    def _fill_date_input(self, hebrew: str, english: str, value: str) -> bool:
        """Fill the live date input and commit it with Tab.

        Enter can leave the typed text on screen while Screen 4 keeps an empty
        grid. Tab commits the value and moves off the input. Power BI can
        replace the node after that commit, so the input is resolved again.
        """
        field = self._date_input(hebrew, english)
        return fill_input(
            self.page,
            field,
            value,
            options=InputOptions(
                click="force",
                commit=("Tab",),
                error_context=lambda: f"PublicInquiriesPage._fill_date_input: read for value={redact_read_error(value)}",
                after=lambda: self._date_input(hebrew, english),
            ),
        )

    def _body_contains(self, phrase: str) -> bool:
        """True when split text runs still contain the phrase once whitespace is collapsed."""
        text = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").inner_text(timeout=2_000)),
            description=f"PublicInquiriesPage._body_contains: read for phrase={redact_read_error(phrase)}",
            retry_on=(PlaywrightError,),
        )
        collapsed = re.sub(r"\s+", " ", normalize_text(text, rules=CELL_TEXT))
        return phrase in collapsed

    def _date_input(self, hebrew: str, english: str) -> Locator | None:
        field = self._date_field(hebrew, english)
        if self.retry_with_backoff(lambda _retry_step: (field.is_visible(timeout=1_000) and field.is_enabled(timeout=1_000)), description=f"PublicInquiriesPage._date_input: read for hebrew={redact_read_error(hebrew)}, english={redact_read_error(english)}", retry_on=(PlaywrightError,)):
            return field
        return None

    def _input_value(self, hebrew: str, english: str) -> str:
        field = self._date_input(hebrew, english)
        if field is None:
            return ""
        return self.retry_with_backoff(
            lambda _retry_step: (normalize_text(field.input_value(timeout=1_000), rules=CELL_TEXT)),
            description=f"PublicInquiriesPage._input_value: read for hebrew={redact_read_error(hebrew)}, english={redact_read_error(english)}",
            retry_on=(PlaywrightError,),
        )

    @staticmethod
    def _normalize_range(date_range: str) -> str:
        match = _DATE_RANGE.search(date_range or "")
        if match is None:
            return normalize_text(date_range, rules=CELL_TEXT)
        return f"{match.group(1)} - {match.group(2)}"
