"""Authorities Status report — Screen 2."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from playwright.sync_api import Locator, expect
from core.components.kpi import KPI
from core.components.virtual_grid import collect_virtualized_rows
from core.components.visual_table import VisualTable
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error, restore_read_state, save_read_state, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY
from core.components.visual import EXACT_VISUAL_ANCESTOR, VisualContainerOptions, find_visual_container
from core.components.kpi import KPIReadOptions

from pages.authorities_status.common import (
    AuthoritiesStatusCommon,
    DATE_CELL,
    HEBREW,
    SKIP_CELL,
    canon_date,
    fold_quotes,
    load_script,
    plain,
    quote_spellings,
)


_SCREEN_2_PROFILE_LABELS = (
    ("average_final_score", ("ציון סופי ממוצע",)),
    ("national_average_score", ("ממוצע ארצי",)),
    ("number_of_residents", ("מספר תושבים",)),
    ("resilience_score_percentage", ("ציון חוסן",)),
    ("defense_policy", ("מדיניות התגוננות",)),
    (
        "total_alerts_last_24h",
        ('סה"כ התרעות', "סה״כ התרעות", "התרעות ב-24", "התרעות ב־24"),
    ),
)


_SCREEN_2_PROTECTION_LABELS = (
    ("mamad_mamak", ("ממד / ממ״ק", 'ממד / ממ"ק', "ממ״ק", 'ממ"ק')),
    ("shared_shelter", ("מיגון משותף", "מקלט משותף", "מקלטים משותפים")),
    ("public_shelters_capacity", ("קיבולת מקלטים ציבוריים",)),
    ("without_shelter", ("ללא מיגון",)),
)


_SCREEN_2_SECTION_LABELS = {
    "sector_profile": ("פרופיל גזרתי",),
    "protection_data": ("נתוני מיגון",),
    "service_targets": ("יעדי השירות",),
    "data": ("מגמת ציון מחוזי",),
    "final_grade_trend": ("מגמת ציון סופי",),
    "table_data": ("טבלת ציונים",),
}


_SCREEN_2_SUB_TABS = (
    "יעדי השירות",
    "מגמת ציון סופי",
    "מגמות ציונים",
    "טבלת ציונים",
)


_SUB_TAB_MARK = "data-authorities-s2-subtab"


def _authority_score_header(label: str) -> bool:
    """True when this export header is the authority score column."""
    compact = fold_quotes(label).replace("_", "").replace(" ", "")
    return "ציון" in compact and "רשותי" in compact


def _final_grade_point(date: str, score: str, selected_date: str) -> dict:
    """One final-grade row. ``selected`` is set only for the live selected date."""
    row = {"English_Date": date, "ציון_רשותי": score}
    if selected_date and date == selected_date:
        row["selected"] = True
    return row


def _choose_selected_date(facts: dict) -> str:
    """One chart category that the live visual marks as selected. Empty otherwise.

    Axis labels are rotated, so a marker is paired by left-to-right index, not
    by the nearest label. A date is returned only when a single signal names it.
    """
    if not isinstance(facts, dict) or facts.get("error"):
        return ""
    axis = [item for item in facts.get("axis") or [] if isinstance(item, dict)]
    dates = [canon_date(str(item.get("date", ""))) for item in axis]
    dates = [item for item in dates if item]
    on_chart = set(dates)

    def only(candidates: list[str]) -> str:
        chosen = {canon_date(item) for item in candidates if canon_date(item)}
        chosen &= on_chart or chosen
        if on_chart:
            chosen &= on_chart
        return next(iter(chosen)) if len(chosen) == 1 else ""

    aria = only([str(item) for item in facts.get("aria") or []])
    if aria:
        return aria
    tips: list[str] = []
    for text in facts.get("tooltips") or []:
        found = canon_date(str(text))
        if found and ("ציון" in str(text) or "ללא" in str(text)):
            tips.append(found)
    tip = only(tips)
    if tip:
        return tip
    markers = [item for item in facts.get("markers") or [] if isinstance(item, dict)]
    emphasized = [
        index
        for index, item in enumerate(markers)
        if re.search(r"select|highlight|emphas", str(item.get("cls", "")), re.I)
    ]
    radii: dict[float, list[int]] = {}
    for index, item in enumerate(markers):
        radii.setdefault(round(float(item.get("r") or 0), 1), []).append(index)
    unique_radii = [indexes[0] for indexes in radii.values() if len(indexes) == 1]
    if len(radii) > 1 and len(unique_radii) == 1:
        emphasized.append(unique_radii[0])
    emphasized = list(dict.fromkeys(emphasized))
    if len(emphasized) == 1 and dates:
        index = emphasized[0]
        if len(markers) == len(dates) and index < len(dates):
            return dates[index]
        if index < len(dates):
            return dates[min(index, len(dates) - 1)]
    weights: dict[str, list[str]] = {}
    for item in axis:
        date = canon_date(str(item.get("date", "")))
        if not date:
            continue
        weights.setdefault(str(item.get("weight") or ""), []).append(date)
    bold = [
        dates_for
        for weight, dates_for in weights.items()
        if weight.isdigit() and int(weight) >= 600 and len(dates_for) == 1
    ]
    if len(bold) == 1 and len(weights) > 1:
        return bold[0][0]
    lines = [item for item in facts.get("lines") or [] if isinstance(item, dict)]
    if len(lines) == 1 and dates:
        line_x = float(lines[0].get("x") or 0)
        if markers:
            nearest = min(
                range(len(markers)),
                key=lambda index: abs(float(markers[index].get("x") or 0) - line_x),
            )
            if abs(float(markers[nearest].get("x") or 0) - line_x) <= 14:
                if len(markers) == len(dates):
                    return dates[nearest]
                return dates[min(nearest, len(dates) - 1)]
        left = [
            date
            for item, date in zip(axis, dates)
            if float(item.get("x") or 0) <= line_x
        ]
        if left:
            return left[-1]
    return ""


def _map_final_grade_rows(raw_rows: list, selected_date: str) -> list[dict]:
    """Show-as-a-table dicts to ``{English_Date, ציון_רשותי}`` points."""
    points: list[dict] = []
    chosen = canon_date(selected_date)
    for raw in raw_rows:
        if not isinstance(raw, dict):
            continue
        wide: list[tuple[str, str]] = []
        date_cell = ""
        score_cell = ""
        loose: list[str] = []
        for header, value in raw.items():
            label = plain(str(header))
            cell = plain(str(value))
            header_date = canon_date(label)
            cell_date = canon_date(cell)
            if header_date and cell and not cell_date:
                wide.append((header_date, cell))
                continue
            if cell_date and not date_cell:
                date_cell = cell_date
                continue
            if _authority_score_header(label):
                score_cell = cell
                continue
            if cell and not cell_date:
                loose.append(cell)
        if wide:
            points.extend(
                _final_grade_point(date, score, chosen) for date, score in wide
            )
            continue
        if not date_cell:
            continue
        if not score_cell and len(loose) == 1:
            score_cell = loose[0]
        points.append(_final_grade_point(date_cell, score_cell, chosen))
    return points


def _dedupe_doubled(text: str) -> str:
    """Collapse a Power BI label that was painted twice in one text node."""
    if len(text) >= 4 and len(text) % 2 == 0:
        half = len(text) // 2
        if half >= 2 and text[:half] == text[half:]:
            return text[:half]
    return text


def _doubled_tokens(blob: str) -> list[str]:
    """Split concatenated doubled chart text into dates, scores, and axis ticks."""
    pattern = re.compile(
        r"(\d{1,2}/\d{1,2}/\d{4})\1|(ללא ציון)\2|(\d+(?:[.,]\d+)?)\3"
    )
    tokens: list[str] = []
    for match in pattern.finditer(plain(blob)):
        token = next(group for group in match.groups() if group)
        tokens.append(token)
    return tokens


def _label_date_score(label: str) -> tuple[str, str]:
    """Date and authority score from one chart option or tooltip label."""
    text = plain(label)
    date = canon_date(text)
    if not date:
        return "", ""
    if "ללא ציון" in text:
        return date, "ללא ציון"
    match = re.search(r"ציון\s*רשותי\s+([^\s.]+)", text)
    if match is None:
        return date, ""
    return date, plain(match.group(1))


def _series_from_chart_blob(blob: str) -> list[dict]:
    """Zip dates and scores when the chart SVG text lists both in order.

    A leading run of axis ticks (0, 20, 40, …) is dropped when that leaves
    one score for each date. ``ללא ציון`` stays a score token.
    """
    tokens = _doubled_tokens(blob)
    axis = {"0", "20", "40", "50", "60", "80", "100"}
    dates: list[str] = []
    scores: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        date = canon_date(token)
        if date and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", token):
            if date not in seen:
                seen.add(date)
                dates.append(date)
            continue
        if token == "ללא ציון" or re.fullmatch(r"-?\d+(?:[.,]\d+)?", token):
            scores.append(token)
    if len(dates) < 10:
        return []
    prefix = 0
    while prefix < len(scores) and scores[prefix] in axis:
        prefix += 1
    body = scores[prefix:] if prefix >= 2 else scores
    if len(body) < len(dates):
        return []
    return [
        {"English_Date": date, "ציון_רשותי": score}
        for date, score in zip(dates, body[: len(dates)])
    ]


def _map_district_rows(raw_rows: list) -> list[dict]:
    """Show-as-a-table dicts to district rows keyed by ``מחוז``."""
    found: list[dict] = []
    for raw in raw_rows:
        if not isinstance(raw, dict):
            continue
        row: dict[str, str] = {}
        for header, value in raw.items():
            label = plain(str(header))
            cell = plain(str(value))
            if not label and not cell:
                continue
            if "מחוז" in label or (not row.get("מחוז") and "מחוז" in cell):
                row["מחוז"] = cell or label
                continue
            if label:
                row[label] = cell
        if row.get("מחוז"):
            found.append(row)
    return found



NEAREST_METRIC_JS = load_script("screen2/nearest_metric.js")
PAINTED_CHART_GROUPS_JS = load_script("screen2/painted_chart_groups.js")
VISIBLE_TEXT_NODES_JS = load_script("screen2/visible_text_nodes.js")
VISIBLE_TEXT_NODES_2_JS = load_script("screen2/visible_text_nodes_2.js")
ARIA_BLOB_JS = load_script("screen2/aria_blob.js")
SERVICE_TARGETS_FROM_ARIA_JS = load_script("screen2/service_targets_from_aria.js")
TRENDS_HEADING_JS = load_script("screen2/trends_heading.js")
TRENDS_HEADING_2_JS = load_script("screen2/trends_heading_2.js")
CHART_HOST_JS = load_script("screen2/chart_host.js")
LARGEST_PLOT_JS = load_script("screen2/largest_plot.js")
SELECTION_FACTS_JS = load_script("screen2/selection_facts.js")
MARK_TABLE_HOST_JS = load_script("screen2/mark_table_host.js")
READ_DISTRICT_GRID_JS = load_script("screen2/read_district_grid.js")
WAIT_SUB_TAB_READY_JS = load_script("screen2/wait_sub_tab_ready.js")
MARK_SUB_TAB_JS = load_script("screen2/mark_sub_tab.js")
MARK_SCREEN2_VISUAL_JS = load_script("screen2/mark_screen2_visual.js")
MARK_TRENDS_VISUAL_JS = load_script("screen2/mark_trends_visual.js")
SELECTED_OPTION_DATE_JS = load_script("screen2/selected_option_date.js")
CHART_SCORE_LABEL_JS = load_script("screen2/chart_score_label.js")
SCORES_FOR_AXIS_DATES_JS = load_script("screen2/scores_for_axis_dates.js")
SCORES_FOR_AXIS_DATES_2_JS = load_script("screen2/scores_for_axis_dates_2.js")
WALK_CHART_SCORES_JS = load_script("screen2/walk_chart_scores.js")
FINAL_GRADE_PLOT_ROWS_JS = load_script("screen2/final_grade_plot_rows.js")



class AuthoritiesStatusScreen2(AuthoritiesStatusCommon):
    def _screen_2_page_name(self) -> str:
        """Trailing segment of the stored Screen 2 title."""
        title = self._screen_2_title or ""
        if " - " in title:
            return title.rsplit(" - ", 1)[-1].strip()
        return title

    def _screen2_frames(self) -> list:
        """Report document and nested visual frames. Other page frames stay out."""
        found: list = []
        try:
            report = self._report_content_frame()
        except (PlaywrightError, ReadError, LoadTimeoutError, AssertionError):
            return [self._report_frame()]
        found.append(report)
        for child in report.child_frames:
            found.append(child)
            if len(found) >= 8:
                break
        return found

    def _trends_tab_ready(self) -> bool:
        """True when the live grade-trends chart is painted."""
        try:
            return bool(
                self._report_content_frame().evaluate(
                    WAIT_SUB_TAB_READY_JS, "מגמות ציונים"
                )
            )
        except (PlaywrightError, ReadError, LoadTimeoutError, AssertionError):
            return False

    def _screen_2_ready_locator(self) -> Locator:
        """Exact page-name text, including quote variants."""
        frame = self._report_frame()
        locator: Locator | None = None
        for name in quote_spellings(self._screen_2_page_name()):
            piece = frame.get_by_text(name, exact=True)
            locator = piece if locator is None else locator.or_(piece)
        if locator is None:
            return frame.get_by_text("\u0000", exact=True)
        return locator

    def _screen_2_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the Screen 2 page name.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_screen_2_idle()
        return False

    def wait_for_screen_2_idle(self) -> None:
        """Wait until a visible spinner is gone and Screen 2 is ready."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        # Optional UI: Screen 2 spinner may be absent; only absence is tolerable, while a stuck spinner must fail.
        # The report may finish loading before this check; a zero count confirms absence.
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage.wait_for_screen_2_idle: read for spinner: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        expect(self._screen_2_ready_locator().first).to_be_visible(timeout=self.timeout)

    def open_screen_2(self, title: str) -> None:
        """Open the Screen 2 page named by the golden title. Do not assert it."""
        self._screen_2_title = title
        labels = self._page_nav_labels(title)
        opened = self._click_page_nav(labels)
        if not opened and not self._locator_visible(self._screen_2_ready_locator()):
            raise AssertionError(
                f"Screen 2 navigation control for {title!r} was not visible"
            )
        self.wait_for_screen_2_idle()

    def select_screen_2_filter(self, slicer_id: str, value: str) -> None:
        """Select one label on Screen 2. A later call does not clear prior labels."""
        role_name = self._role_name(slicer_id)
        if slicer_id == "date":
            self._select_date(value, settle=self._screen_2_settle)
            return
        slicer = self._slicer(slicer_id, role_name, settle=self._screen_2_settle)
        control = slicer.control(slicer_id)
        has_combo = self.retry_with_backoff(
            lambda _retry_step: (control.count() > 0),
            description=f"AuthoritiesStatusPage.select_screen_2_filter: read for slicer_id={redact_read_error(slicer_id)}, value={redact_read_error(value)}",
            retry_on=(PlaywrightError,),
        )
        if has_combo:
            slicer.select(slicer_id, value)
            return
        self._select_sandbox(role_name, value)
        self.wait_for_screen_2_idle()

    def _phrase_visible(self, labels: Sequence[str]) -> bool:
        """True when any locator candidate for these headings is on screen."""
        return self._first_visible_phrase(labels) is not None

    def screen_2_section_visible(self, section: str) -> bool:
        """True when that Screen 2 block is on the open page."""
        def _read_attempt_E104(_retry_step):
            if section == "date":
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת תאריך", exact=True
                )
                return ("return", (control.count() > 0 and control.first.is_visible()))
            if section == "filters":
                field, _frame = self._sandbox_input("בחירת מחוז")
                if field is not None and field.is_visible():
                    return ("return", (True))
                control = self._report_frame().get_by_role(
                    "combobox", name="בחירת מחוז", exact=True
                )
                return ("return", (control.count() > 0 and control.first.is_visible()))
            if section == "sector_profile":
                return ("return", (self._phrase_visible(_SCREEN_2_SECTION_LABELS["sector_profile"])))
            if section == "protection_data":
                return ("return", (self._phrase_visible(_SCREEN_2_SECTION_LABELS["protection_data"])))
            if section == "service_targets":
                if self._service_targets_grid() is not None:
                    return ("return", (True))
                return ("return", (self._phrase_visible(_SCREEN_2_SECTION_LABELS["service_targets"])))
            if section == "data":
                self.select_sub_tab("מגמות ציונים")
                return ("return", (self._trends_heading() is not None or self._trends_chart_host() is not None))
            if section == "final_grade_trend":
                return ("return", (self._final_grade_node() is not None))
            if section == "table_data":
                return ("return", (self._district_table_node() is not None))
        _read_signal_E104 = self.retry_with_backoff(_read_attempt_E104, description=f"AuthoritiesStatusPage.screen_2_section_visible: read for section={redact_read_error(section)}", retry_on=(PlaywrightError,))
        if _read_signal_E104 is not None:
            return _read_signal_E104[1]
        return False

    def _nearest_metric(self, labels: Sequence[str], kind: str) -> str:
        """Value painted nearest these headings. ``kind`` is digit, percent, or text."""
        heading = self._first_visible_phrase(labels)
        if heading is not None:
            self.retry_with_backoff(
                lambda _retry_step: (expect(heading).to_be_visible(timeout=self.timeout)),
                description=f"AuthoritiesStatusPage._nearest_metric: read for labels={redact_read_error(labels)}",
                retry_on=(PlaywrightError, AssertionError,),
            )
        result = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").evaluate(
                NEAREST_METRIC_JS,
                {"labels": list(labels), "kind": kind},
            )),
            description=f"AuthoritiesStatusPage._nearest_metric: read for labels={redact_read_error(labels)}",
            retry_on=(PlaywrightError,),
        )
        text = plain(result)
        if kind == "text":
            text = text.strip("|").strip()
        if text:
            return text
        return self._metric_from_visual(labels, kind)

    def _metric_from_visual(self, labels: Sequence[str], kind: str) -> str:
        """Parse inner text of the heading visual when the nearest-node walk misses."""
        section = self._visual_for_phrase(labels)
        if section is None:
            return ""
        return KPI(self.page, None, timeout_ms=self.timeout).read(
            container=section,
            options=KPIReadOptions(
                source="container",
                output={"percent": "percent", "text": "text_line"}.get(kind, "numeric_text"),
                retry_page=self,
                context=lambda step: f"AuthoritiesStatusPage._metric_from_visual: read for labels={redact_read_error(labels)}",
                normalize=plain,
                fold=fold_quotes,
                line_pattern=HEBREW,
                labels=tuple(labels),
                missing="",
            ),
        )

    def _read_sector_profile(self) -> dict:
        found: dict[str, str] = {}
        for key, labels in _SCREEN_2_PROFILE_LABELS:
            if key == "defense_policy":
                kind = "text"
            elif key.endswith("_percentage"):
                kind = "percent"
            else:
                kind = "digit"
            found[key] = self._nearest_metric(labels, kind)
        return found

    def _protection_blob(self) -> str:
        """Visible text of the protection block, else the report body."""
        section = self._visual_for_phrase(_SCREEN_2_SECTION_LABELS["protection_data"])
        chunks: list[str] = []
        if section is not None:
            self.retry_with_backoff(
                lambda _retry_step: (chunks.append(plain(section.inner_text(timeout=self.timeout) or ""))),
                description='AuthoritiesStatusPage._protection_blob: read for section',
                retry_on=(PlaywrightError,),
            )
        self.retry_with_backoff(
            lambda _retry_step: (chunks.append(
                plain(
                    self._report_frame().locator("body").inner_text(timeout=self.timeout)
                    or ""
                )
            )),
            description="AuthoritiesStatusPage._protection_blob: read for self._report_frame().locator('body')",
            retry_on=(PlaywrightError,),
        )
        return "\n".join(chunk for chunk in chunks if chunk)

    def _read_protection_data(self) -> dict:
        blob = self._protection_blob()
        found: dict[str, dict[str, str]] = {}
        for key, labels in _SCREEN_2_PROTECTION_LABELS:
            count = self._nearest_metric(labels, "digit")
            percent = self._nearest_metric(labels, "percent")
            if not count:
                count = self._value_after_label(blob, labels, "digit")
            if not percent:
                percent = self._value_after_label(blob, labels, "percent")
            found[key] = {"count": count, "population_percentage": percent}
        return found

    def _service_targets_grid(self) -> Locator | None:
        """Visible grid whose headers look like a name/score service table."""
        frame = self._report_frame()
        grids = frame.get_by_role("grid")
        count = self.retry_with_backoff(
            lambda _retry_step: (grids.count()),
            description='AuthoritiesStatusPage._service_targets_grid: read for grids',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            grid = grids.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description='AuthoritiesStatusPage._service_targets_grid: read for grid', retry_on=(PlaywrightError,)):
                continue
            if self._header_index(grid, "מחוז") >= 0:
                continue
            score_at = self._header_index(grid, "ציון")
            name_at = self._header_index(grid, "יעד")
            if name_at < 0:
                name_at = self._header_index(grid, "שם")
            if score_at >= 0 and self._header_index(grid, "ציון סופי") == score_at and name_at < 0:
                continue
            if score_at >= 0 or name_at >= 0:
                return grid
        heading = self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])
        if heading is None:
            return None
        def _read_attempt_E115(_retry_step):
            host = find_visual_container(None, anchor=heading, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='anchor'))
            nested = host.get_by_role("grid")
            if nested.count() > 0:
                return ("return", (nested.first))
        _read_signal_E115 = self.retry_with_backoff(_read_attempt_E115, description='AuthoritiesStatusPage._service_targets_grid: read for section', retry_on=(PlaywrightError,))
        if _read_signal_E115 is not None:
            return _read_signal_E115[1]
        return None

    def _map_service_rows(self, raw_rows: list[dict]) -> list[dict[str, str]]:
        """Map Show-as-a-table dicts to ``{name, score}``."""
        found: list[dict[str, str]] = []
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            name = ""
            score = ""
            for header, value in raw.items():
                cell = plain(str(value))
                header_text = plain(str(header))
                if HEBREW.search(cell) and not re.search(r"\d", cell.replace(".", "")):
                    name = cell
                elif re.search(r"\d", cell):
                    score = cell
                elif HEBREW.search(header_text) and not name:
                    name = header_text
                    if re.search(r"\d", cell):
                        score = cell
            if name:
                found.append({"name": name, "score": score})
        return found

    def _chart_skip(self) -> set[str]:
        """Headings that are not service names on the bar chart."""
        extra = (
            "פריטים",
            "פריט",
            "המהווים",
            "מהאוכלוסייה",
            "פרופיל גזרתי",
            "ציון חוסן",
            "ציון סופי",
            "מגמת ציון סופי",
            "מגמות ציונים",
            "ציונים",
            "הערכת מצב רשויות",
            'תמ"צ יעדי השירות',
            "תמ״צ יעדי השירות",
            "ניווט לעזר חזותי",
            "ממוצע ארצי",
            "טבלת",
            "טבלה",
        )
        labels = [
            *extra,
            *[label for group in _SCREEN_2_SECTION_LABELS.values() for label in group],
            *[label for _key, group in _SCREEN_2_PROFILE_LABELS for label in group],
            *[label for _key, group in _SCREEN_2_PROTECTION_LABELS for label in group],
        ]
        return {fold_quotes(label) for label in labels}

    def _painted_chart_nodes(self) -> list[dict]:
        """Visible leaf text in the report, with on-screen position."""
        groups = self._painted_chart_groups()
        found: list[dict] = []
        for group in groups:
            found.extend(group)
        return found

    def _painted_chart_groups(self) -> list[list[dict]]:
        """Leaf text grouped by visual container, including nested visual frames."""
        script = PAINTED_CHART_GROUPS_JS
        found: list[list[dict]] = []
        frames = self._screen2_frames()
        seen = 0
        for frame in frames:
            groups = self.retry_with_backoff(
                lambda _retry_step, current=frame: (current.locator("body").evaluate(script)),
                description="AuthoritiesStatusPage._painted_chart_groups: read for frame.locator('body')",
                timeout_ms=4000,
                retry_on=(PlaywrightError,),
            )
            if not isinstance(groups, list):
                continue
            for group in groups:
                if isinstance(group, list) and group:
                    found.append(group)
                    seen += 1
            if seen > 80:
                break
        return found

    def _pair_paint_by_row(
        self, items: list[dict], *, max_gap: float = 800, value_side: str = ""
    ) -> list[dict[str, str]]:
        """Pair a Hebrew label with the nearest number on the same row."""
        skip = self._chart_skip()
        names: list[dict] = []
        scores: list[dict] = []
        mixed_name = re.compile(
            r"^(?P<name>[\u0590-\u05FF][\u0590-\u05FF\s,\"״'\-]+?)\s+"
            r"(?P<score>-?\d+(?:[.,]\d+)?)$"
        )
        mixed_score = re.compile(
            r"^(?P<score>-?\d+(?:[.,]\d+)?)\s+"
            r"(?P<name>[\u0590-\u05FF][\u0590-\u05FF\s,\"״'\-]+)$"
        )
        for item in items:
            text = plain(item.get("text"))
            if not text:
                continue
            folded = fold_quotes(text)
            if folded in skip:
                continue
            mixed = mixed_name.fullmatch(text) or mixed_score.fullmatch(text)
            if mixed:
                names.append({**item, "text": mixed.group("name")})
                scores.append({**item, "text": mixed.group("score")})
                continue
            number = re.fullmatch(r"-?\d+(?:[.,]\d+)?%?", text.replace(",", ""))
            if number:
                if "%" in text:
                    continue
                digits = text.replace(",", "").replace("%", "")
                if re.fullmatch(r"-?\d+", digits):
                    continue
                scores.append({**item, "text": text})
                continue
            if HEBREW.search(text) and not re.search(r"\d", text.replace(".", "")):
                names.append({**item, "text": text})
        found: list[dict[str, str]] = []
        used: set[int] = set()
        if value_side == "left":
            pairs: list[tuple[float, float, int, int]] = []
            for name_index, name in enumerate(names):
                for score_index, score in enumerate(scores):
                    dx = float(name["x"]) - float(score["x"])
                    dy = abs(float(name["y"]) - float(score["y"]))
                    if dx < -40 or dy > 36 or dx > max_gap:
                        continue
                    pairs.append((max(dx, 0.0), dy, name_index, score_index))
            used_names: set[int] = set()
            for _gap, _dy, name_index, score_index in sorted(pairs):
                if name_index in used_names or score_index in used:
                    continue
                used_names.add(name_index)
                used.add(score_index)
                found.append(
                    {
                        "name": plain(names[name_index]["text"]),
                        "score": plain(scores[score_index]["text"]),
                    }
                )
            return found

        def pick(name: dict, max_dist: float) -> int:
            best_i = -1
            best_rank = (2, float("inf"))
            for index, score in enumerate(scores):
                if index in used:
                    continue
                dy = abs(float(name["y"]) - float(score["y"]))
                if dy > 40:
                    continue
                dist = abs(float(name["x"]) - float(score["x"]))
                if dist > max_dist:
                    continue
                raw = str(score["text"])
                whole = 0 if ("." in raw or "," in raw) else 1
                rank = (whole, dist)
                if rank >= best_rank:
                    continue
                best_rank = rank
                best_i = index
            return best_i

        for name in sorted(names, key=lambda item: -float(item["x"])):
            best_i = pick(name, 90)
            if best_i < 0 and max_gap > 90:
                best_i = pick(name, max_gap)
            if best_i < 0:
                continue
            used.add(best_i)
            found.append(
                {"name": plain(name["text"]), "score": plain(scores[best_i]["text"])}
            )
        return found

    def _service_targets_from_paint(self) -> list[dict[str, str]]:
        """Read bar-chart name/score pairs from painted SVG text."""
        needles = {
            fold_quotes(label)
            for label in _SCREEN_2_SECTION_LABELS["service_targets"]
        }
        headed: list[dict[str, str]] = []
        crowded: list[dict[str, str]] = []
        for group in self._painted_chart_groups():
            texts = {
                fold_quotes(plain(item.get("text"))) for item in group
            }
            rows = [
                {
                    "name": self._trim_service_name(row["name"]),
                    "score": row["score"],
                }
                for row in self._pair_paint_by_row(group)
            ]
            rows = [row for row in rows if row["name"]]
            if texts & needles and len(rows) > len(headed):
                headed = rows
            if len(rows) > len(crowded):
                crowded = rows
        if len(headed) >= 5:
            return headed
        if len(crowded) >= 5:
            return crowded
        return headed or crowded

    def _pairs_from_chart_text(self, text: str) -> list[dict[str, str]]:
        """Hebrew service name plus a score, from painted bar-chart text."""
        skip = self._chart_skip()
        skip.update(
            fold_quotes(label)
            for _key, labels in (
                *_SCREEN_2_PROFILE_LABELS,
                *_SCREEN_2_PROTECTION_LABELS,
            )
            for label in labels
        )
        blob = plain(text).replace("\u00a0", " ")
        found: list[dict[str, str]] = []
        seen: set[str] = set()
        chunks = re.split(r"\n+|  +", blob)
        for chunk in chunks:
            for match in re.finditer(
                r"([\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]{1,40}?)\s+"
                r"(-?\d+(?:[.,]\d+)?)",
                chunk,
            ):
                name = plain(match.group(1)).strip(" ,.|")
                folded = fold_quotes(name)
                if not name or folded in skip or folded in seen:
                    continue
                seen.add(folded)
                found.append({"name": name, "score": match.group(2)})
        if found:
            return found
        found = []
        pending = ""
        for raw_line in (text or "").splitlines():
            line = plain(raw_line)
            if not line or fold_quotes(line) in skip:
                continue
            pair = re.search(
                r"([\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]+?)\s+"
                r"(-?\d+(?:[.,]\d+)?)$",
                line,
            )
            if pair is None:
                pair = re.search(
                    r"(-?\d+(?:[.,]\d+)?)\s+"
                    r"([\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]+)$",
                    line,
                )
                if pair is not None:
                    found.append({"name": plain(pair.group(2)), "score": pair.group(1)})
                    pending = ""
                    continue
            if pair is not None:
                found.append({"name": plain(pair.group(1)), "score": pair.group(2)})
                pending = ""
                continue
            if HEBREW.search(line) and not re.search(r"\d", line.replace(".", "")):
                pending = line
                continue
            number = re.search(r"-?\d+(?:[.,]\d+)?", line)
            if pending and number:
                found.append({"name": pending, "score": number.group(0)})
                pending = ""
        return found

    def _service_visual_rows(self) -> list[dict[str, str]]:
        """Name/score pairs painted inside the service-targets visual only."""
        host = self._visual_for_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])
        if host is None:
            return []
        positioned = self._pair_paint_by_row(
            self._visible_text_nodes(host), max_gap=420, value_side="left"
        )
        positioned = [
            {"name": self._trim_service_name(row["name"]), "score": row["score"]}
            for row in positioned
            if row.get("name")
        ]
        if len(positioned) >= 8:
            return positioned
        painted = self.retry_with_backoff(
            lambda _retry_step: (self._pairs_from_chart_text(host.inner_text(timeout=self.timeout) or "")),
            description='AuthoritiesStatusPage._service_visual_rows: read for host',
            retry_on=(PlaywrightError,),
        )
        painted = [
            {"name": self._trim_service_name(row["name"]), "score": row["score"]}
            for row in painted
            if row.get("name")
        ]
        if len(painted) > len(positioned):
            return painted
        return positioned

    def _visible_text_nodes(self, host: Locator) -> list[dict]:
        """Leaf text and its center, from the card that holds ``host``."""
        attr = "data-authorities-s2-svc-read"
        marked = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(
                VISIBLE_TEXT_NODES_JS,
                attr,
            )),
            description=f"AuthoritiesStatusPage._visible_text_nodes: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        if not marked:
            return []
        try:
            raw = self.retry_with_backoff(
                lambda _retry_step: (self._report_frame().locator(f'[{attr}="active"]').first.evaluate(
                    VISIBLE_TEXT_NODES_2_JS
                )),
                description=f"AuthoritiesStatusPage._visible_text_nodes: read for host={redact_read_error(host)}",
                retry_on=(PlaywrightError,),
            )
        finally:
            self._clear_marked(attr)
        return raw or []

    def _read_service_targets(self) -> list[dict[str, str]]:
        visual = self._service_visual_rows()
        if len(visual) >= 8:
            return visual
        grid = self._service_targets_grid()
        if grid is not None:

            def read_visible(current: Locator) -> list[dict[str, str]]:
                name_index = self._header_index(current, "יעד")
                if name_index < 0:
                    name_index = self._header_index(current, "שם")
                score_index = self._header_index(current, "ציון")
                rows = current.get_by_role("row")
                found: list[dict[str, str]] = []
                count = self.retry_with_backoff(
                    lambda _retry_step: (rows.count()),
                    description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}",
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    row = rows.nth(index)
                    if False:  # Keep callback assignments local to the enclosing function.
                        texts = None
                    _read_state_E122 = {}
                    def _read_attempt_E122(_retry_step):
                        nonlocal found, texts
                        if _read_state_E122:
                            if 'found' in _read_state_E122:
                                found = restore_read_state(_read_state_E122['found'])
                            if 'texts' in _read_state_E122:
                                texts = restore_read_state(_read_state_E122['texts'])
                        else:
                            _read_state_E122['__saved__'] = True
                            try:
                                _read_state_E122['found'] = save_read_state(found)
                            except NameError:
                                pass  # The variable is initialized by this read.
                            try:
                                _read_state_E122['texts'] = save_read_state(texts)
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
                        score = (
                            texts[score_index] if 0 <= score_index < len(texts) else ""
                        )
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
                        found.append({"name": name, "score": score})
                    _read_signal_E122 = self.retry_with_backoff(_read_attempt_E122, description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}", retry_on=(PlaywrightError,))
                    if _read_signal_E122 is not None:
                        if _read_signal_E122[0] == 'continue':
                            continue
                return found

            rows = collect_virtualized_rows(
                grid,
                read_visible,
                lambda row: row.get("name", ""),
                timeout_ms=self.timeout,
            )
            if rows:
                return rows
        rows: list[dict[str, str]] = []
        hosts = [self._report_frame().locator("body")]
        hosts.extend(self._chart_candidates()[:3])
        for host in hosts:
            try:
                raw_rows = VisualTable(
                    self.page,
                    self._report_frame(),
                    timeout_ms=4000, retry_page=self,
                ).read_rows(host, name="service_targets")
                mapped = self._map_service_rows(raw_rows)
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._read_service_targets: read for _read_service_targets: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            finally:
                try:
                    self.dismiss_overlay(options=ESCAPE_OVERLAY)
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._read_service_targets: cleanup for _read_service_targets')
            if len(mapped) >= 5:
                return mapped
            if len(mapped) > len(rows):
                rows = mapped
        painted = self._service_targets_from_paint()
        if len(painted) >= 5:
            return painted
        located = self._service_targets_from_locators()
        if len(located) > len(rows):
            return located
        return rows or painted or located

    def _service_targets_from_locators(self) -> list[dict[str, str]]:
        """Pair visible Hebrew labels with scores across report frames."""
        skip = self._chart_skip()
        items: list[dict] = []
        best: list[dict[str, str]] = []
        pair_re = re.compile(
            r"[\u0590-\u05FF][\u0590-\u05FF0-9\s,\"״'\-]{1,40}?\s+"
            r"-?\d+(?:[.,]\d+)?"
        )

        def absorb(root, locator: Locator, limit: int) -> None:
            count = self.retry_with_backoff(
                lambda _retry_step: (min(locator.count(), limit)),
                description=f"AuthoritiesStatusPage.absorb: read for root={redact_read_error(root)}, locator={redact_read_error(locator)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                node = locator.nth(index)
                if False:  # Keep callback assignments local to the enclosing function.
                    box = None
                    text = None
                def _read_attempt_E126(_retry_step):
                    nonlocal box, text
                    if not node.is_visible():
                        return ("continue", None)
                    box = node.bounding_box()
                    text = plain(node.inner_text(timeout=600) or "")
                _read_signal_E126 = self.retry_with_backoff(_read_attempt_E126, description=f"AuthoritiesStatusPage.absorb: read for root={redact_read_error(root)}, locator={redact_read_error(locator)}", retry_on=(PlaywrightError,))
                if _read_signal_E126 is not None:
                    if _read_signal_E126[0] == 'continue':
                        continue
                line = text.split("\n")[0]
                if (
                    not box
                    or not line
                    or fold_quotes(line) in skip
                    or len(line) > 42
                    or len(line.split()) > 5
                ):
                    continue
                items.append(
                    {
                        "text": line,
                        "x": box["x"] + box["width"] / 2,
                        "y": box["y"] + box["height"] / 2,
                    }
                )

        frames = self._screen2_frames()
        for frame in frames:
            blob = self.retry_with_backoff(
                lambda _retry_step, current=frame: (plain(current.locator("body").inner_text(timeout=1500) or "")),
                description="AuthoritiesStatusPage._service_targets_from_locators: read for frame.locator('body')",
                timeout_ms=4000,
                retry_on=(PlaywrightError,),
            )
            if blob:
                parsed = self._pairs_from_chart_text(blob)
                if len(parsed) > len(best):
                    best = parsed
            absorb(
                frame,
                frame.get_by_text(pair_re),
                40,
            )
            absorb(
                frame,
                frame.get_by_text(
                    re.compile(r"^[\u0590-\u05FF][\u0590-\u05FF\s,\"״'\-]{1,40}$")
                ),
                40,
            )
            absorb(
                frame,
                frame.get_by_text(re.compile(r"^-?\d{1,3}(?:[.,]\d{1,2})?$")),
                40,
            )
        for group in self._painted_chart_groups():
            for item in group:
                line = plain(item.get("text"))
                if not line or fold_quotes(line) in skip or len(line) > 42:
                    continue
                items.append(
                    {
                        "text": line.split("\n")[0],
                        "x": float(item.get("x") or 0),
                        "y": float(item.get("y") or 0),
                    }
                )
        paired = [
            {
                "name": self._trim_service_name(row["name"]),
                "score": row["score"],
            }
            for row in self._pair_paint_by_row(items)
        ]
        paired = [row for row in paired if row["name"]]
        cleaned = []
        seen: set[str] = set()
        for row in best:
            name = self._trim_service_name(row["name"])
            folded = fold_quotes(name)
            if not name or folded in seen or "  " in name:
                continue
            seen.add(folded)
            cleaned.append({"name": name, "score": row["score"]})
        if len(paired) >= 5:
            return paired
        if len(cleaned) > len(paired):
            return cleaned
        return paired

    def _trim_service_name(self, name: str) -> str:
        """Drop chart/page headings that inner-text glued onto a service name."""
        text = plain(name)
        for label in sorted(self._chart_skip(), key=len, reverse=True):
            if not label:
                continue
            text = re.sub(re.sub(r"\s+", r"\\s+", re.escape(label)), " ", text)
        text = re.sub(r"\s+", " ", text).strip(" -|,")
        words = text.split()
        if len(words) > 5:
            text = " ".join(words[-2:])
        return text

    def _aria_blob(self, host: Locator) -> str:
        """aria-label text on this visual, including zero-size access nodes."""
        labels = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(
                ARIA_BLOB_JS
            )),
            description=f"AuthoritiesStatusPage._aria_blob: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        return plain(labels)

    def _service_targets_from_aria(self) -> list[dict[str, str]]:
        """Bar values exposed on img/visual aria-labels, including nested frames."""
        best: list[dict[str, str]] = []
        for frame in self._screen2_frames():
            blobs = self.retry_with_backoff(
                lambda _retry_step, current=frame: (current.locator("body").evaluate(
                    SERVICE_TARGETS_FROM_ARIA_JS
                )),
                description="AuthoritiesStatusPage._service_targets_from_aria: read for frame.locator('body')",
                timeout_ms=4000,
                retry_on=(PlaywrightError,),
            )
            for blob in blobs or []:
                rows = self._pairs_from_chart_text(str(blob))
                if len(rows) > len(best):
                    best = rows
        return best

    def _service_chart_heading(self) -> Locator | None:
        """Service-targets title, skipping a bar-chart column header."""
        frame = self._report_frame()
        for label in _SCREEN_2_SECTION_LABELS["service_targets"]:
            for variant in quote_spellings(label):
                nodes = frame.get_by_text(variant, exact=False)
                count = self.retry_with_backoff(
                    lambda _retry_step: (min(nodes.count(), 16)),
                    description='AuthoritiesStatusPage._service_chart_heading: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    node = nodes.nth(index)
                    def _read_attempt_E131(_retry_step):
                        if not node.is_visible():
                            return ("continue", None)
                        if (node.get_attribute("role") or "") == "columnheader":
                            return ("continue", None)
                    _read_signal_E131 = self.retry_with_backoff(_read_attempt_E131, description='AuthoritiesStatusPage._service_chart_heading: read for node', retry_on=(PlaywrightError,))
                    if _read_signal_E131 is not None:
                        if _read_signal_E131[0] == 'continue':
                            continue
                    return node
        return self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])

    def _nested_frame_text(self, host: Locator) -> str:
        """Visible text of iframes mounted inside this visual."""
        chunks: list[str] = []
        for frame in self._screen2_frames():
            if False:  # Keep callback assignments local to the enclosing function.
                inside = None
            def _read_attempt_E132(_retry_step, current=frame):
                nonlocal inside
                element = current.frame_element()
                inside = host.evaluate(
                    "(node, nested) => Boolean(nested && node.contains(nested))",
                    element,
                )
            self.retry_with_backoff(_read_attempt_E132, description=f"AuthoritiesStatusPage._nested_frame_text: read for host={redact_read_error(host)}", timeout_ms=4000, retry_on=(PlaywrightError,))
            if not inside:
                continue
            self.retry_with_backoff(
                lambda _retry_step, current=frame: (chunks.append(plain(current.locator("body").inner_text(timeout=2000) or ""))),
                description=f"AuthoritiesStatusPage._nested_frame_text: read for host={redact_read_error(host)}",
                timeout_ms=4000,
                retry_on=(PlaywrightError,),
            )
        return "\n".join(chunk for chunk in chunks if chunk)

    def _trends_chart_host(self) -> Locator | None:
        """Chart visual on the grade-trends tab, titled with that tab name."""
        found = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").evaluate(
                MARK_TRENDS_VISUAL_JS,
                "data-authorities-s2-trend",
            )),
            description="AuthoritiesStatusPage._trends_chart_host: read for trends visual",
            retry_on=(PlaywrightError,),
        )
        if not found:
            return None
        return self._report_frame().locator('[data-authorities-s2-trend="active"]').first

    def _trends_heading(self) -> Locator | None:
        """Trends heading when it is not the service-targets bar visual."""
        trends = self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["data"])
        if trends is None:
            return None
        services = self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["service_targets"])
        if services is None:
            return trends
        marked = False
        try:
            if False:  # Keep callback assignments local to the enclosing function.
                same = None
            def _read_attempt_E134(_retry_step):
                nonlocal marked, same
                services.evaluate(
                    TRENDS_HEADING_JS
                )
                marked = True
                same = trends.evaluate(
                    TRENDS_HEADING_2_JS
                )
            self.retry_with_backoff(_read_attempt_E134, description='AuthoritiesStatusPage._trends_heading: read for services', retry_on=(PlaywrightError,))
        finally:
            if marked:
                try:
                    self._report_frame().locator(
                        '[data-authorities-s2-svc-ref="1"]'
                    ).first.evaluate(
                        "node => node.removeAttribute('data-authorities-s2-svc-ref')"
                    )
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._trends_heading: cleanup for self._report_frame().locator(\'[data-authorities-s2-svc-ref="1"]\').first')
        if same:
            return None
        return trends

    def _chart_host(self, node: Locator, attr: str) -> Locator | None:
        """Mark a visual body large enough to right-click, then return it."""
        found = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(
                CHART_HOST_JS,
                attr,
            )),
            description=f"AuthoritiesStatusPage._chart_host: read for node={redact_read_error(node)}, attr={redact_read_error(attr)}",
            retry_on=(PlaywrightError,),
        )
        if not found:
            return None
        return self._report_frame().locator(f'[{attr}="active"]').first

    def _largest_plot(self, attr: str) -> Locator | None:
        """Largest on-screen plot that is a visual, not the whole report canvas."""
        found = self.retry_with_backoff(
            lambda _retry_step: (self._report_frame().locator("body").evaluate(
                LARGEST_PLOT_JS,
                attr,
            )),
            description=f"AuthoritiesStatusPage._largest_plot: read for attr={redact_read_error(attr)}",
            retry_on=(PlaywrightError,),
        )
        if not found:
            return None
        return self._report_frame().locator(f'[{attr}="active"]').first

    def _chart_candidates(self) -> list[Locator]:
        """Sized visual containers, largest first, for Show-as-a-table."""
        frame = self._report_frame()
        nodes = frame.locator("[class*='visualContainer']")
        found: list[tuple[float, Locator]] = []
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 24)),
            description='AuthoritiesStatusPage._chart_candidates: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E139(_retry_step):
                nonlocal box
                if not node.is_visible():
                    return ("continue", None)
                box = node.bounding_box()
            _read_signal_E139 = self.retry_with_backoff(_read_attempt_E139, description='AuthoritiesStatusPage._chart_candidates: read for node', retry_on=(PlaywrightError,))
            if _read_signal_E139 is not None:
                if _read_signal_E139[0] == 'continue':
                    continue
            if box is None:
                continue
            if box["width"] < 220 or box["width"] > 1100:
                continue
            if box["height"] < 140 or box["height"] > 720:
                continue
            found.append((box["width"] * box["height"], node))
        found.sort(key=lambda item: item[0], reverse=True)
        return [node for _area, node in found]

    def _map_trend_rows(self, raw_rows: list[dict]) -> list[dict]:
        """Turn Show-as-a-table dicts into ``{date, scores}`` rows."""
        if not raw_rows:
            return []
        first = raw_rows[0] if isinstance(raw_rows[0], dict) else {}
        headers = [plain(header) for header in first.keys()]
        date_headers = [header for header in headers if DATE_CELL.search(header)]
        if len(date_headers) >= 2:
            by_date: dict[str, dict[str, str]] = {}
            for raw in raw_rows:
                if not isinstance(raw, dict):
                    continue
                category = ""
                pending: list[tuple[str, str]] = []
                for header, value in raw.items():
                    label = plain(header)
                    cell = plain(str(value))
                    date_match = DATE_CELL.search(label)
                    if date_match:
                        pending.append((date_match.group(0), cell))
                    elif (
                        not category
                        and cell
                        and not re.search(r"\d", cell.replace(".", ""))
                    ):
                        category = cell
                if not category:
                    continue
                for date, score in pending:
                    by_date.setdefault(date, {})[category] = score
            return [
                {"date": date, "scores": scores} for date, scores in by_date.items()
            ]
        parsed: list[dict] = []
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            date = ""
            scores: dict[str, str] = {}
            for header, value in raw.items():
                label = plain(header)
                cell = plain(str(value))
                date_match = DATE_CELL.search(cell)
                if date_match and not date:
                    date = date_match.group(0)
                    continue
                if label and cell:
                    scores[label] = cell
            if date:
                parsed.append({"date": date, "scores": scores})
        return parsed

    def _read_grade_trends(self) -> list[dict]:
        self.select_sub_tab("מגמות ציונים")
        heading = self._trends_heading()
        host = (
            self._chart_host(heading, "data-authorities-s2-trend")
            if heading is not None
            else self._trends_chart_host()
        )
        if host is None:
            return []
        try:
            raw_rows = VisualTable(
                self.page,
                self._report_frame(),
                timeout_ms=self.timeout, retry_page=self,
            ).read_rows(host, name="grade_trends")
        finally:
            try:
                host.evaluate(
                    "node => node.removeAttribute('data-authorities-s2-trend')"
                )
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._read_grade_trends: cleanup for host')
        return self._map_trend_rows(raw_rows)

    def _view_label_visible(self, pattern: str) -> bool:
        """True when this text is showing inside the report."""
        nodes = self._report_frame().get_by_text(re.compile(pattern))
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 6)),
            description=f"AuthoritiesStatusPage._view_label_visible: read for pattern={redact_read_error(pattern)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            if self.retry_with_backoff(lambda _retry_step: (nodes.nth(index).is_visible()), description=f"AuthoritiesStatusPage._view_label_visible: read for pattern={redact_read_error(pattern)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _open_screen_2_view(
        self, label: str, *, ready: Callable[[], bool] | None = None
    ) -> None:
        """Show one visual tab on Screen 2. A selected tab is left as it is."""
        frame = self._report_frame()
        candidates: list[Locator] = []
        for variant in quote_spellings(label):
            candidates.extend(
                (
                    frame.get_by_role("tab", name=variant, exact=True),
                    frame.get_by_role("button", name=variant, exact=True),
                    frame.get_by_role("option", name=variant, exact=True),
                    frame.locator(
                        "[class*='slicerItem'], [class*='slicerText'], [role='tab']"
                    ).filter(has_text=variant),
                    frame.get_by_text(variant, exact=True),
                )
            )
        for candidate in candidates:
            count = self.retry_with_backoff(
                lambda _retry_step: (min(candidate.count(), 4)),
                description=f"AuthoritiesStatusPage._open_screen_2_view: read for label={redact_read_error(label)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                target = candidate.nth(index)
                try:
                    if not target.is_visible():
                        continue
                    selected = (
                        target.get_attribute("aria-selected")
                        or target.get_attribute("aria-pressed")
                        or ""
                    ).lower()
                    if selected == "true" and (ready is None or ready()):
                        return
                    target.click(timeout=5000)
                    self.retry_with_backoff(
                        lambda _retry_step: (self.wait_for_screen_2_idle()),
                        description=f"AuthoritiesStatusPage._open_screen_2_view: read for label={redact_read_error(label)}",
                        retry_on=(PlaywrightError,),
                    )
                    if ready is None or ready():
                        return
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"AuthoritiesStatusPage._open_screen_2_view: read for label={redact_read_error(label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def _final_grade_node(self) -> Locator | None:
        """The final-grade tab, without opening it."""
        return self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["final_grade_trend"])

    def _district_score_grid(self) -> Locator | None:
        """Visible grid whose headers include a district and a final score."""
        frame = self._report_frame()
        grids = frame.get_by_role("grid")
        count = self.retry_with_backoff(
            lambda _retry_step: (grids.count()),
            description='AuthoritiesStatusPage._district_score_grid: read for grids',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            grid = grids.nth(index)
            if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description='AuthoritiesStatusPage._district_score_grid: read for grid', retry_on=(PlaywrightError,)):
                continue
            if (
                self._header_index(grid, "מחוז") >= 0
                and self._header_index(grid, "ציון סופי") >= 0
            ):
                return grid
        return None

    def _district_table_node(self) -> Locator | None:
        """The district-table tab, without opening it."""
        return self._first_visible_phrase(_SCREEN_2_SECTION_LABELS["table_data"])

    def _selection_facts(self, host: Locator) -> dict:
        """Chart geometry used to find one selected category. Never raises."""
        facts = self.retry_with_backoff(
            lambda _retry_step: (host.evaluate(
                SELECTION_FACTS_JS
            )),
            description=f"AuthoritiesStatusPage._selection_facts: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        return facts if isinstance(facts, dict) else {}

    def _selected_point_date(self, host: Locator) -> str:
        """Date of the selected or emphasized point, read before Show-as-a-table."""
        return _choose_selected_date(self._selection_facts(host))

    def _clear_marked(self, attr: str) -> None:
        """Drop a host mark left for Show-as-a-table."""
        try:
            self._report_frame().locator(f'[{attr}="active"]').first.evaluate(
                "(node, name) => node.removeAttribute(name)",
                attr,
            )
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._clear_marked: cleanup for attr={redact_read_error(attr)}")

    def _mark_table_host(self, node: Locator, attr: str) -> Locator | None:
        """Mark a visual container that may be a table rather than a plot."""
        found = self.retry_with_backoff(
            lambda _retry_step: (node.evaluate(
                MARK_TABLE_HOST_JS,
                attr,
            )),
            description=f"AuthoritiesStatusPage._mark_table_host: read for node={redact_read_error(node)}, attr={redact_read_error(attr)}",
            retry_on=(PlaywrightError,),
        )
        if not found:
            return None
        return self._report_frame().locator(f'[{attr}="active"]').first

    def _read_marked_table(self, node: Locator, attr: str, name: str) -> list[dict]:
        """Show-as-a-table for this visual's own container. Empty when it has no menu."""
        self.retry_with_backoff(
            lambda _retry_step: (node.scroll_into_view_if_needed(timeout=self.timeout)),
            description=f"AuthoritiesStatusPage._read_marked_table: read for node={redact_read_error(node)}, attr={redact_read_error(attr)}",
            retry_on=(PlaywrightError,),
        )
        host = self._mark_table_host(node, attr)
        if host is None:
            return []
        try:
            return VisualTable(
                self.page,
                self._report_frame(),
                timeout_ms=self.timeout, retry_page=self,
            ).read_rows(host, name=name)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._read_marked_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        finally:
            self._clear_marked(attr)

    def _read_district_grid(self, grid: Locator) -> list[dict]:
        """Header-keyed rows from a district score grid."""

        def read_visible(current: Locator) -> list[dict]:
            # textContent keeps columns that are clipped or wrapped onto two
            # lines ("קבלת" / "החלטות"). inner_text drops those.
            snapshot = self.retry_with_backoff(
                lambda _retry_step: (current.evaluate(
                    READ_DISTRICT_GRID_JS
                )),
                description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}",
                retry_on=(PlaywrightError,),
            )
            if not isinstance(snapshot, dict):
                return []
            labels = [plain(item) for item in (snapshot.get("headers") or [])]
            found: list[dict] = []
            for item in snapshot.get("body") or []:
                if not isinstance(item, dict):
                    continue
                row_heads = [
                    plain(part) for part in (item.get("head") or []) if plain(part)
                ]
                texts = [plain(part) for part in (item.get("cells") or [])]
                # The district name is a row header. Its column header stays
                # pinned, so value cells line up with the headers after it.
                district = next((part for part in row_heads if "מחוז" in part), "")
                value_labels = labels
                if (
                    district
                    and labels
                    and "מחוז" in labels[0]
                    and (not texts or "מחוז" not in texts[0])
                ):
                    value_labels = labels[1:]
                paired: dict[str, str] = {}
                if district:
                    paired["מחוז"] = district
                for cell_index, text in enumerate(texts):
                    if not text or cell_index >= len(value_labels):
                        continue
                    label = value_labels[cell_index]
                    if not label:
                        continue
                    if "מחוז" in label and "מחוז" not in paired:
                        paired["מחוז"] = text
                        continue
                    paired[label] = text
                found.extend(_map_district_rows([paired]))
            return found

        collected = collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: row.get("מחוז", ""),
            timeout_ms=self.timeout,
        )
        found: dict[str, dict] = {}

        def absorb(batch: list) -> None:
            for row in batch:
                key = plain(row.get("מחוז", ""))
                if not key:
                    continue
                current = found.setdefault(key, {})
                for name, value in row.items():
                    text = plain(value)
                    if text and not plain(current.get(name, "")):
                        current[name] = text

        absorb(collected)
        # Columns past the fold stay out of the first viewport. A real wheel
        # event is what this matrix scrolls on.
        box = self.retry_with_backoff(
            lambda _retry_step: (grid.bounding_box()),
            description=f"AuthoritiesStatusPage._read_district_grid: read for grid={redact_read_error(grid)}",
            retry_on=(PlaywrightError,),
        )
        if box and box["width"] > 40:
            try:
                self.page.mouse.move(
                    box["x"] + box["width"] * 0.55,
                    box["y"] + min(70, box["height"] * 0.35),
                )
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._read_district_grid: read for grid={redact_read_error(grid)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        if box:
            for delta in (480, -480):
                for _ in range(8):
                    try:
                        self.page.mouse.wheel(delta, 0)
                    except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                        if isinstance(read_error, (ReadError, LoadTimeoutError)):
                            raise
                        raise ReadError(f"AuthoritiesStatusPage._read_district_grid: read for grid={redact_read_error(grid)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
                    self.retry_with_backoff(
                        lambda _retry_step: (grid.evaluate(
                            "() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
                        )),
                        description=f"AuthoritiesStatusPage._read_district_grid: read for grid={redact_read_error(grid)}",
                        retry_on=(PlaywrightError,),
                    )
                    absorb(read_visible(grid))
        return list(found.values()) or collected

    def _final_grade_ready(self) -> bool:
        """True once a large visual shows the authority-score dates."""
        nodes = self._report_frame().locator("visual-modern")
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 30)),
            description='AuthoritiesStatusPage._final_grade_ready: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                text = None
            def _read_attempt_E163(_retry_step):
                nonlocal text
                box = node.bounding_box()
                if box is None or box["width"] < 300 or box["height"] < 150:
                    return ("continue", None)
                text = node.inner_text(timeout=1000) or ""
            _read_signal_E163 = self.retry_with_backoff(_read_attempt_E163, description='AuthoritiesStatusPage._final_grade_ready: read for node', retry_on=(PlaywrightError,))
            if _read_signal_E163 is not None:
                if _read_signal_E163[0] == 'continue':
                    continue
            if "ללא ציון" in text or re.search(r"\d{1,2}/\d{1,2}/2025", text):
                return True
        return False

    def select_sub_tab(self, tab_name: str) -> None:
        """Open one Screen 2 sub-tab and wait until its visual is showing."""
        if tab_name not in _SCREEN_2_SUB_TABS:
            known = ", ".join(_SCREEN_2_SUB_TABS)
            raise AssertionError(
                f"Screen 2 sub-tab {tab_name!r} is not one of: {known}"
            )
        try:
            self.dismiss_overlay(options=ESCAPE_OVERLAY)
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage.select_sub_tab: cleanup for tab_name={redact_read_error(tab_name)}")
        self._leave_show_as_table()
        already_open = (
            self._trends_tab_ready()
            if tab_name == "מגמות ציונים"
            else self._locator_visible(self._sub_tab_signal(tab_name))
        )
        if already_open:
            self.wait_for_screen_2_idle()
            return
        last_error: Exception | None = None
        for attempt in range(2):
            control = self._mark_sub_tab(tab_name)
            if control is None:
                raise AssertionError(f"Screen 2 sub-tab {tab_name!r} was not visible")
            try:
                self.retry_with_backoff(
                    lambda _retry_step: (control.scroll_into_view_if_needed(timeout=self.timeout)),
                    description=f"AuthoritiesStatusPage.select_sub_tab: read for tab_name={redact_read_error(tab_name)}",
                    timeout_ms=self.timeout,
                    retry_on=(PlaywrightError,),
                )
                control.click(force=True, timeout=self.timeout)
            finally:
                self._clear_sub_tab_mark()
            self.wait_for_screen_2_idle()
            try:
                self._wait_sub_tab_ready(tab_name)
                self.wait_for_screen_2_idle()
                return
            except ReadError as exc:
                last_error = exc
                if attempt == 1:
                    raise
        if last_error is not None:
            raise last_error

    def _wait_sub_tab_ready(self, tab_name: str) -> None:
        """Wait until this sub-tab's visual has a laid-out box.

        Power BI paints chart dates in hidden SVG titles, so a text locator
        stays hidden after the bookmark has already switched.
        """
        frame = self._report_content_frame()
        try:
            frame.wait_for_function(
                WAIT_SUB_TAB_READY_JS,
                arg=tab_name,
                timeout=self.timeout,
            )
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"Screen 2 sub-tab {tab_name!r} did not activate"
            ) from exc

    def _sub_tab_signal(self, tab_name: str) -> Locator:
        """Pressed tab control, or the visual that only that tab paints."""
        frame = self._report_frame()
        named = (
            frame.get_by_role("button", name=tab_name, exact=True)
            .or_(frame.get_by_role("tab", name=tab_name, exact=True))
            .or_(frame.get_by_role("option", name=tab_name, exact=True))
        )
        pressed = named.and_(
            frame.locator("[aria-pressed='true'], [aria-selected='true']")
        )
        return pressed.or_(self._sub_tab_content(tab_name))

    def _sub_tab_content(self, tab_name: str) -> Locator:
        """Leaf text or header that belongs to this sub-tab's visual."""
        frame = self._report_frame()
        if tab_name == "יעדי השירות":
            return frame.get_by_text("כוח אדם", exact=True).filter(visible=True)
        if tab_name == "מגמת ציון סופי":
            # Axis labels are visible text. SVG <title> nodes carry the same
            # date but stay hidden, so the wait must ignore them.
            return frame.get_by_text(re.compile(r"\d{2}/\d{2}/2025")).filter(
                visible=True
            )
        if tab_name == "מגמות ציונים":
            return frame.get_by_text("פגיעה בסביבה", exact=True).filter(visible=True)
        return frame.get_by_role(
            "columnheader", name=re.compile(r"ציון סופי")
        ).filter(visible=True)

    def _mark_sub_tab(self, tab_name: str) -> Locator | None:
        """Mark the tab-strip label, not a chart title that reuses the same words."""
        frame = self._report_frame()
        found = self.retry_with_backoff(
            lambda _retry_step: (frame.locator("body").evaluate(
                MARK_SUB_TAB_JS,
                {
                    "attr": _SUB_TAB_MARK,
                    "wanted": tab_name,
                    "names": list(_SCREEN_2_SUB_TABS),
                },
            )),
            description=f"AuthoritiesStatusPage._mark_sub_tab: read for tab_name={redact_read_error(tab_name)}",
            retry_on=(PlaywrightError,),
        )
        if not found:
            return None
        return frame.locator(f'[{_SUB_TAB_MARK}="1"]').first

    def _clear_sub_tab_mark(self) -> None:
        """Drop the tab-strip mark after the click."""
        try:
            self._report_frame().locator(f'[{_SUB_TAB_MARK}="1"]').first.evaluate(
                "(node, name) => node.removeAttribute(name)",
                _SUB_TAB_MARK,
            )
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._clear_sub_tab_mark: cleanup for self._report_frame().locator(f\'[{_SUB_TAB_MARK}="1"]\').first')

    def _mark_screen2_visual(self, attr: str, kind: str) -> Locator | None:
        """Mark the open sub-tab's chart or matrix, never the tab strip."""
        frame = self._report_frame()
        found = self.retry_with_backoff(
            lambda _retry_step: (frame.locator("body").evaluate(
                MARK_SCREEN2_VISUAL_JS,
                {
                    "attr": attr,
                    "kind": kind,
                    "names": list(_SCREEN_2_SUB_TABS),
                },
            )),
            description=f"AuthoritiesStatusPage._mark_screen2_visual: read for attr={redact_read_error(attr)}, kind={redact_read_error(kind)}",
            retry_on=(PlaywrightError,),
        )
        if not found:
            return None
        return frame.locator(f'[{attr}="active"]').first

    def _plot_target(self, visual: Locator) -> Locator:
        """Inner svg or canvas. The visual body is the fallback."""
        plots = visual.locator("svg, canvas")
        best: Locator | None = None
        best_area = 0.0
        count = self.retry_with_backoff(
            lambda _retry_step: (min(plots.count(), 8)),
            description=f"AuthoritiesStatusPage._plot_target: read for visual={redact_read_error(visual)}",
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = plots.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E173(_retry_step):
                nonlocal box
                if not node.is_visible():
                    return ("continue", None)
                box = node.bounding_box()
            _read_signal_E173 = self.retry_with_backoff(_read_attempt_E173, description=f"AuthoritiesStatusPage._plot_target: read for visual={redact_read_error(visual)}", retry_on=(PlaywrightError,))
            if _read_signal_E173 is not None:
                if _read_signal_E173[0] == 'continue':
                    continue
            if box is None or box["width"] < 80 or box["height"] < 48:
                continue
            area = box["width"] * box["height"]
            if area <= best_area:
                continue
            best_area = area
            best = node
        return best if best is not None else visual

    def _native_score_grid(self, visual: Locator) -> Locator | None:
        """A grid this visual already shows, so Show as a table is unnecessary."""
        for role in ("grid", "table", "treegrid"):
            nodes = visual.get_by_role(role)
            count = self.retry_with_backoff(
                lambda _retry_step: (nodes.count()),
                description=f"AuthoritiesStatusPage._native_score_grid: read for visual={redact_read_error(visual)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(count):
                grid = nodes.nth(index)
                if self.retry_with_backoff(lambda _retry_step: (not grid.is_visible()), description=f"AuthoritiesStatusPage._native_score_grid: read for visual={redact_read_error(visual)}", retry_on=(PlaywrightError,)):
                    continue
                if self._header_index(grid, "מחוז") >= 0:
                    return grid
                headers = grid.get_by_role("columnheader")
                cells = grid.locator("[role='gridcell'], [role='cell'], td")
                if self.retry_with_backoff(lambda _retry_step: (headers.count() > 0 and cells.filter(visible=True).count() > 0), description=f"AuthoritiesStatusPage._native_score_grid: read for visual={redact_read_error(visual)}", retry_on=(PlaywrightError,)):
                    return grid
        return None

    def _read_plain_grid(self, grid: Locator) -> list[dict]:
        """Header-keyed rows. ``selected`` is kept when ARIA marks the row."""

        def read_visible(current: Locator) -> list[dict]:
            header_nodes = current.get_by_role("columnheader")
            headers: list[str] = []
            header_count = self.retry_with_backoff(
                lambda _retry_step: (header_nodes.count()),
                description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}",
                retry_on=(PlaywrightError,),
            )
            for index in range(header_count):
                raw = self.retry_with_backoff(
                    lambda _retry_step: (header_nodes.nth(index).inner_text(timeout=500) or ""),
                    description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}",
                    retry_on=(PlaywrightError,),
                )
                headers.append(plain(raw.split("\n")[0]))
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
                _read_state_E181 = {}
                def _read_attempt_E181(_retry_step):
                    nonlocal found, item, raw, texts
                    if _read_state_E181:
                        if 'found' in _read_state_E181:
                            found = restore_read_state(_read_state_E181['found'])
                        if 'item' in _read_state_E181:
                            item = restore_read_state(_read_state_E181['item'])
                        if 'texts' in _read_state_E181:
                            texts = restore_read_state(_read_state_E181['texts'])
                    else:
                        _read_state_E181['__saved__'] = True
                        try:
                            _read_state_E181['found'] = save_read_state(found)
                        except NameError:
                            pass  # The variable is initialized by this read.
                        try:
                            _read_state_E181['item'] = save_read_state(item)
                        except NameError:
                            pass  # The variable is initialized by this read.
                        try:
                            _read_state_E181['texts'] = save_read_state(texts)
                        except NameError:
                            pass  # The variable is initialized by this read.
                    if not row.is_visible():
                        return ("continue", None)
                    texts = []
                    selected = (
                        row.get_attribute("aria-selected") or ""
                    ).lower() == "true"
                    for role in ("rowheader", "gridcell", "cell"):
                        nodes = row.get_by_role(role)
                        cell_count = self.retry_with_backoff(
                            lambda _retry_step: (nodes.count()),
                            description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}",
                            retry_on=(PlaywrightError,),
                        )
                        for cell_index in range(cell_count):
                            cell = nodes.nth(cell_index)
                            raw = cell.inner_text(timeout=500) or ""
                            texts.append(plain(raw.split("\n")[0]))
                            if not selected and (
                                cell.get_attribute("aria-selected") or ""
                            ).lower() == "true":
                                selected = True
                    if not texts or (headers and texts == headers):
                        return ("continue", None)
                    item = {}
                    for cell_index, text in enumerate(texts):
                        if headers and cell_index < len(headers) and headers[cell_index]:
                            key = headers[cell_index]
                        else:
                            key = str(cell_index)
                        if key in item:
                            key = f"{key}\x00{cell_index}"
                        item[key] = text
                    if selected:
                        item["selected"] = "true"
                    if any(item.values()):
                        found.append(item)
                _read_signal_E181 = self.retry_with_backoff(_read_attempt_E181, description=f"AuthoritiesStatusPage.read_visible: read for current={redact_read_error(current)}", retry_on=(PlaywrightError,))
                if _read_signal_E181 is not None:
                    if _read_signal_E181[0] == 'continue':
                        continue
            return found

        return collect_virtualized_rows(
            grid,
            read_visible,
            lambda row: "\x1f".join(str(value) for value in row.values()),
            timeout_ms=self.timeout,
        )

    def _leave_show_as_table(self) -> None:
        """Close Show as a table when a previous visual left that view open."""
        if not self._click_back_to_report():
            return
        try:
            self._back_button_gone()
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'AuthoritiesStatusPage._leave_show_as_table: cleanup for _leave_show_as_table')

    def extract_visual_as_table(
        self,
        visual_locator_or_title: Locator | str,
        *,
        name: str = "visual",
        prefer_native: bool = True,
    ) -> list[dict]:
        """Read one Power BI visual as a table and return to the report.

        A visual that already shows a grid is parsed directly. A chart is
        right-clicked on its plot, then ``הצג כטבלה`` or ``הצג טבלה`` opens
        the data grid. ``חזרה לדוח`` always runs after that menu opens.
        """
        if isinstance(visual_locator_or_title, str):
            node = self._first_visible_phrase((visual_locator_or_title,))
            if node is None:
                raise AssertionError(
                    f"{name}: visual {visual_locator_or_title!r} was not visible"
                )
            visual = self._mark_table_host(node, "data-authorities-s2-extract") or node
        else:
            visual = visual_locator_or_title
        if prefer_native:
            native = self._native_score_grid(visual)
            if native is not None:
                rows = self._read_district_grid(native)
                if rows:
                    return rows
                plain = self._read_plain_grid(native)
                if plain:
                    return plain
        opened = False
        error: Exception | None = None
        rows: list[dict] = []
        try:
            self._open_show_as_table(visual, name)
            opened = True
            grid_cell = self._report_frame().locator(
                "[role='grid'] [role='gridcell'], [role='grid'] [role='cell'], "
                "[role='table'] td, table td"
            ).filter(visible=True)
            try:
                grid_cell.first.wait_for(state="visible", timeout=self.timeout)
            except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
                if isinstance(exc, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(
                    f"{name}: Show as a table did not show a data grid"
                ) from exc
            grid = self._visible_export_grid()
            if grid is None:
                raise AssertionError(f"{name}: Show as a table grid was not visible")
            rows = self._read_plain_grid(grid)
        except BaseException as read_error:
            error = read_error if isinstance(read_error, Exception) else None
            if not opened:
                try:
                    self.dismiss_overlay(options=ESCAPE_OVERLAY)
                except PlaywrightError as cleanup_error:
                    # Cleanup: dismiss the context menu after Show as a table failed to open.
                    handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage.extract_visual_as_table: cleanup for {name}")
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            if isinstance(read_error, (PlaywrightError, ValueError, TypeError, KeyError)):
                failure = ReadError(f"AuthoritiesStatusPage.extract_visual_as_table: read for visual_locator_or_title={redact_read_error(visual_locator_or_title)}, name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}")
                for note in getattr(read_error, "__notes__", []):
                    failure.add_note(note)
                error = failure
                raise failure from read_error
            raise
        finally:
            if opened:
                try:
                    self._back_to_report(name)
                except (PlaywrightError, AssertionError) as leave_exc:
                    # Cleanup: restore the report view while preserving any original extraction error.
                    if error is not None:
                        error.add_note(
                            f"AuthoritiesStatusPage.extract_visual_as_table: cleanup failed for {name}: "
                            f"{type(leave_exc).__name__}: {redact_read_error(leave_exc)}"
                        )
                    else:
                        raise ReadError(
                            f"AuthoritiesStatusPage.extract_visual_as_table: cleanup failed for {name}: "
                            f"{type(leave_exc).__name__}: {redact_read_error(leave_exc)}"
                        ) from leave_exc
            if isinstance(visual_locator_or_title, str):
                self._clear_marked("data-authorities-s2-extract")
        if error is not None:
            if isinstance(error, AssertionError):
                raise error
            raise AssertionError(f"{name}: Show as a table failed ({error})") from error
        return rows

    def _visible_export_grid(self) -> Locator | None:
        """Visible grid or table that already has a data cell."""
        frame = self._report_frame()
        for root in (frame, self.page):
            for role in ("grid", "table", "treegrid"):
                nodes = root.get_by_role(role)
                count = self.retry_with_backoff(
                    lambda _retry_step: (nodes.count()),
                    description='AuthoritiesStatusPage._visible_export_grid: read for nodes',
                    retry_on=(PlaywrightError,),
                )
                for index in range(count):
                    candidate = nodes.nth(index)
                    def _read_attempt_E212(_retry_step):
                        if not candidate.is_visible():
                            return ("continue", None)
                        cells = candidate.locator(
                            "[role='gridcell'], [role='cell'], td"
                        ).filter(visible=True)
                        if cells.count() > 0:
                            return ("return", (candidate))
                    _read_signal_E212 = self.retry_with_backoff(_read_attempt_E212, description='AuthoritiesStatusPage._visible_export_grid: read for candidate', retry_on=(PlaywrightError,))
                    if _read_signal_E212 is not None:
                        if _read_signal_E212[0] == 'return':
                            return _read_signal_E212[1]
                        elif _read_signal_E212[0] == 'continue':
                            continue
        return None

    def _selected_option_date(self) -> str:
        """Date of the chart category listbox option ARIA marks selected.

        Those options are often off-screen, so visibility is not required.
        A long list of dates is the chart axis. The page date slicer is not.
        """
        raw = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame().evaluate(
                SELECTED_OPTION_DATE_JS
            )),
            description='AuthoritiesStatusPage._selected_option_date: read for self._report_content_frame()',
            retry_on=(PlaywrightError,),
        )
        return canon_date(raw or "")

    def _export_selected_date(self, raw_rows: list, chart_date: str) -> str:
        """Chart selection wins. Otherwise the exported row ARIA marked selected."""
        chosen = canon_date(chart_date)
        if chosen:
            return chosen
        for raw in raw_rows:
            if not isinstance(raw, dict):
                continue
            if str(raw.get("selected", "")).lower() != "true":
                continue
            for value in raw.values():
                found = canon_date(str(value))
                if found:
                    return found
        return ""

    def _chart_score_label(self) -> str:
        """Accessible name of the focused final-grade point, when Power BI exposes one."""
        label = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame().evaluate(
                CHART_SCORE_LABEL_JS
            )),
            description='AuthoritiesStatusPage._chart_score_label: read for self._report_content_frame()',
            retry_on=(PlaywrightError,),
        )
        return plain(label or "")

    def _scores_for_axis_dates(
        self, dates: list[str], positioned: list | None = None
    ) -> list[dict]:
        """Focus each axis date and read the one score label Power BI exposes."""
        frame = self._report_content_frame()
        positions: dict[str, dict] = {}
        for item in positioned or []:
            key = str(item.get("date") or "")
            if key and key not in positions:
                positions[key] = item
        origin = self.retry_with_backoff(
            lambda _retry_step: (self.page.locator("main iframe").first.bounding_box()),
            description=f"AuthoritiesStatusPage._scores_for_axis_dates: read for dates={redact_read_error(dates)}, positioned={redact_read_error(positioned)}",
            retry_on=(PlaywrightError,),
        )
        rows: list[dict] = []
        seen: set[str] = set()
        misses = 0
        for date in dates[:45]:
            if date in seen:
                continue
            marked = self.retry_with_backoff(
                lambda _retry_step: (frame.evaluate(
                    SCORES_FOR_AXIS_DATES_JS,
                    date,
                )),
                description=f"AuthoritiesStatusPage._scores_for_axis_dates: read for dates={redact_read_error(dates)}, positioned={redact_read_error(positioned)}",
                retry_on=(PlaywrightError,),
            )
            if marked:
                try:
                    self._report_frame().locator(
                        "[data-authorities-s2-date='1']"
                    ).click(force=True, timeout=1500)
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"AuthoritiesStatusPage._scores_for_axis_dates: read for dates={redact_read_error(dates)}, positioned={redact_read_error(positioned)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            if not marked and origin is not None and date in positions:
                item = positions[date]
                try:
                    self.page.mouse.click(
                        origin["x"] + float(item.get("x") or 0),
                        origin["y"] + float(item.get("y") or 0),
                    )
                    marked = True
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"AuthoritiesStatusPage._scores_for_axis_dates: read for dates={redact_read_error(dates)}, positioned={redact_read_error(positioned)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            if not marked:
                misses += 1
                if misses >= 3 and not rows:
                    break
                continue
            self.retry_with_backoff(
                lambda _retry_step: (frame.wait_for_function(
                    SCORES_FOR_AXIS_DATES_2_JS,
                    arg=date,
                    timeout=1200,
                )),
                description=f"AuthoritiesStatusPage._scores_for_axis_dates: read for dates={redact_read_error(dates)}, positioned={redact_read_error(positioned)}",
                retry_on=(PlaywrightError,),
            )
            misses = 0
            got, score = _label_date_score(self._chart_score_label())
            if got == date and score:
                seen.add(date)
                rows.append({"English_Date": date, "ציון_רשותי": score})
        try:
            frame.evaluate(
                """() => {
                  const stale = document.querySelector('[data-authorities-s2-date]');
                  if (stale) stale.removeAttribute('data-authorities-s2-date');
                }"""
            )
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, f"AuthoritiesStatusPage._scores_for_axis_dates: cleanup for dates={redact_read_error(dates)}, positioned={redact_read_error(positioned)}")
        return rows

    def _walk_chart_scores(self, host: Locator) -> list[dict]:
        """Move across chart points and read each accessible score label.

        Show as a table is preferred. Arrow keys update the single data-point
        option Power BI keeps for the focused category.
        """
        box = self.retry_with_backoff(
            lambda _retry_step: (host.bounding_box()),
            description=f"AuthoritiesStatusPage._walk_chart_scores: read for host={redact_read_error(host)}",
            retry_on=(PlaywrightError,),
        )
        if box:
            try:
                host.click(
                    position={
                        "x": max(8, box["width"] * 0.08),
                        "y": max(8, box["height"] * 0.4),
                    },
                    force=True,
                    timeout=3000,
                )
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"AuthoritiesStatusPage._walk_chart_scores: read for host={redact_read_error(host)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        rows: list[dict] = []
        seen: set[str] = set()

        def absorb(label: str) -> None:
            date, score = _label_date_score(label)
            if not date or not score or date in seen:
                return
            seen.add(date)
            rows.append({"English_Date": date, "ציון_רשותי": score})

        absorb(self._chart_score_label())
        frame = self._report_content_frame()
        for key in ("ArrowRight", "ArrowLeft"):
            stale = 0
            for _ in range(40):
                previous = self._chart_score_label()
                try:
                    self.page.keyboard.press(key)
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"AuthoritiesStatusPage._walk_chart_scores: read for host={redact_read_error(host)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
                try:
                    frame.wait_for_function(
                        WALK_CHART_SCORES_JS,
                        arg=previous,
                        timeout=900,
                    )
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"AuthoritiesStatusPage._walk_chart_scores: read for host={redact_read_error(host)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
                stale = 0
                absorb(self._chart_score_label())
            if len(rows) >= 10:
                break
        return rows

    def _final_grade_grid_rows(self) -> list[dict]:
        """Rows from an open Show-as-a-table grid, when that grid is the chart."""
        grid = self._visible_export_grid()
        if grid is None:
            return []
        preview = self.retry_with_backoff(
            lambda _retry_step: (plain(grid.inner_text(timeout=1000) or "")),
            description='AuthoritiesStatusPage._final_grade_grid_rows: read for grid',
            retry_on=(PlaywrightError,),
        )
        if "ציון" not in preview or DATE_CELL.search(preview) is None:
            return []
        raw = self._read_plain_grid(grid)
        mapped = _map_final_grade_rows(raw, "")
        if len(mapped) < 10:
            return []
        return raw

    def _final_grade_plot_rows(self, host: Locator) -> list[dict]:
        """Date and score labels painted on the final-grade chart.

        Show as a table is preferred. This reads the chart when that menu
        item is not offered: the open data grid, then SVG titles and the
        focused point's accessible name.
        """
        grid_rows = self._final_grade_grid_rows()
        if len(grid_rows) >= 10:
            return grid_rows
        try:
            payload = host.evaluate(
                FINAL_GRADE_PLOT_ROWS_JS
            )
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as exc:
            if isinstance(exc, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(
                f"final_grade_trend: chart labels could not be read ({exc})"
            ) from exc
        detailed = payload.get("detailed") if isinstance(payload, dict) else []
        if len(detailed) >= 10:
            rows = []
            for item in detailed:
                row = {
                    "English_Date": canon_date(item.get("date", "")),
                    "ציון_רשותי": item.get("score", ""),
                }
                if item.get("selected"):
                    row["selected"] = "true"
                if row["English_Date"] and row["ציון_רשותי"]:
                    rows.append(row)
            if len(rows) >= 10:
                return rows
        labels = payload.get("labels") if isinstance(payload, dict) else []
        dates = []
        scores = []
        for item in labels or []:
            text = _dedupe_doubled(plain(item.get("text", "")))
            date = canon_date(text)
            if date and text == date or (date and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", text)):
                dates.append({**item, "date": date, "text": text})
                continue
            if text == "ללא ציון" or re.fullmatch(r"-?\d+(?:[.,]\d+)?", text):
                scores.append({**item, "text": text})
        dates.sort(key=lambda item: (float(item.get("x") or 0), float(item.get("y") or 0)))
        unique_dates = []
        seen_dates: set[str] = set()
        for item in dates:
            if item["date"] in seen_dates:
                continue
            seen_dates.add(item["date"])
            unique_dates.append(item)
        axis_ticks = {"0", "20", "40", "50", "60", "80", "100"}
        left_edge = float(unique_dates[0].get("x") or 0) - 36 if unique_dates else 0
        plot_scores = []
        for item in sorted(scores, key=lambda item: float(item.get("x") or 0)):
            text = _dedupe_doubled(plain(item.get("text", "")))
            if text in axis_ticks and float(item.get("x") or 0) < left_edge:
                continue
            plot_scores.append({**item, "text": text})
        deduped_scores = []
        for item in plot_scores:
            if deduped_scores and abs(
                float(item.get("x") or 0) - float(deduped_scores[-1].get("x") or 0)
            ) < 8:
                continue
            deduped_scores.append(item)
        plot_scores = deduped_scores
        rows = []
        # Point labels sit on the same x as the rotated date under them.
        if len(unique_dates) >= 10 and plot_scores:
            used: set[int] = set()
            for item in unique_dates:
                date_x = float(item.get("x") or 0)
                best_index = None
                best_dist = 12.0
                for index, score in enumerate(plot_scores):
                    if index in used:
                        continue
                    dist = abs(float(score.get("x") or 0) - date_x)
                    if dist < best_dist:
                        best_dist = dist
                        best_index = index
                if best_index is None:
                    rows.append(
                        {
                            "English_Date": item["date"],
                            "ציון_רשותי": "ללא ציון",
                        }
                    )
                    continue
                used.add(best_index)
                rows.append(
                    {
                        "English_Date": item["date"],
                        "ציון_רשותי": plot_scores[best_index]["text"],
                    }
                )
        if len(rows) >= 10:
            return rows
        blob = payload.get("blob", "") if isinstance(payload, dict) else ""
        blob_rows = _series_from_chart_blob(blob)
        if len(blob_rows) >= 10:
            return blob_rows
        axis_dates: list[str] = []
        seen_dates: set[str] = set()
        for token in _doubled_tokens(blob):
            date = canon_date(token)
            if not date or date in seen_dates:
                continue
            if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", date):
                continue
            seen_dates.add(date)
            axis_dates.append(date)
        focused = self._scores_for_axis_dates(axis_dates, dates)
        if len(focused) >= 10:
            return focused
        walked = self._walk_chart_scores(host)
        if len(walked) >= 10:
            return walked
        sample = [item.get("text") for item in (labels or [])[:8]]
        titles = payload.get("titles") if isinstance(payload, dict) else []
        blob = payload.get("blob", "") if isinstance(payload, dict) else ""
        raise AssertionError(
            "final_grade_trend: chart did not expose date and score labels "
            f"(sample={sample}, titles={titles}, blob={blob[:240]!r}, "
            f"focused={len(focused)}, walked={len(walked)})"
        )

    def _read_final_grade_trend(self) -> dict:
        """``{"data": [...]}`` from the final-grade sub-tab. Raises when it cannot."""
        tab_name = _SCREEN_2_SECTION_LABELS["final_grade_trend"][0]
        self.select_sub_tab(tab_name)
        host = self._mark_screen2_visual("data-authorities-s2-final", "chart")
        if host is None:
            host = self._largest_chart_plot()
        if host is None:
            raise AssertionError(
                f"Screen 2 sub-tab {tab_name!r} has no chart visual to read"
            )
        selected = self.retry_with_backoff(
            lambda _retry_step: (self._selected_point_date(host) or self._selected_option_date()),
            description='AuthoritiesStatusPage._read_final_grade_trend: read for _read_final_grade_trend',
            retry_on=(PlaywrightError,),
        )
        try:
            try:
                raw_rows = self._final_grade_plot_rows(host)
            except (ReadError, LoadTimeoutError):
                raise
            except AssertionError:
                # The plot can successfully expose too few labels; the table view
                # provides the same complete date and score series.
                raw_rows = []
            if len(raw_rows) < 10:
                try:
                    raw_rows = self.extract_visual_as_table(
                        host, name="final_grade_trend", prefer_native=False
                    )
                except (ReadError, LoadTimeoutError):
                    raise
                except AssertionError as menu_exc:
                    try:
                        raw_rows = self._final_grade_grid_rows()
                        if len(raw_rows) < 10:
                            raw_rows = self._final_grade_plot_rows(host)
                    except (ReadError, LoadTimeoutError):
                        raise
                    except AssertionError as plot_exc:
                        raise AssertionError(f"{menu_exc}; {plot_exc}") from plot_exc
        finally:
            self._clear_marked("data-authorities-s2-final")
        mapped = _map_final_grade_rows(
            raw_rows, self._export_selected_date(raw_rows, selected)
        )
        if not mapped:
            headers = list(raw_rows[0]) if raw_rows else []
            raise AssertionError(
                "final_grade_trend: Show as a table returned no date rows "
                f"(headers={headers})"
            )
        return {"data": mapped}

    def _largest_chart_plot(self) -> Locator | None:
        """The biggest on-screen plot, which is the Screen 2 chart rather than the map."""
        plots = self._report_frame().locator("svg")
        best: Locator | None = None
        best_area = 0.0
        count = self.retry_with_backoff(
            lambda _retry_step: (min(plots.count(), 24)),
            description='AuthoritiesStatusPage._largest_chart_plot: read for plots',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            plot = plots.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E230(_retry_step):
                nonlocal box
                if not plot.is_visible():
                    return ("continue", None)
                box = plot.bounding_box()
            _read_signal_E230 = self.retry_with_backoff(_read_attempt_E230, description='AuthoritiesStatusPage._largest_chart_plot: read for plot', retry_on=(PlaywrightError,))
            if _read_signal_E230 is not None:
                if _read_signal_E230[0] == 'continue':
                    continue
            if box is None or box["width"] < 300 or box["height"] < 120:
                continue
            area = box["width"] * box["height"]
            if area <= best_area:
                continue
            best_area = area
            best = plot
        return best

    def _final_grade_from_chart_text(self) -> list[dict]:
        """Date/score pairs painted on the authority-score chart."""
        nodes = self._report_frame().locator("visual-modern")
        best = ""
        count = self.retry_with_backoff(
            lambda _retry_step: (min(nodes.count(), 40)),
            description='AuthoritiesStatusPage._final_grade_from_chart_text: read for nodes',
            retry_on=(PlaywrightError,),
        )
        for index in range(count):
            node = nodes.nth(index)
            if False:  # Keep callback assignments local to the enclosing function.
                text = None
            def _read_attempt_E232(_retry_step):
                nonlocal text
                box = node.bounding_box()
                if box is None or box["width"] < 300 or box["height"] < 150:
                    return ("continue", None)
                text = plain(node.inner_text(timeout=1000) or "")
            _read_signal_E232 = self.retry_with_backoff(_read_attempt_E232, description='AuthoritiesStatusPage._final_grade_from_chart_text: read for node', retry_on=(PlaywrightError,))
            if _read_signal_E232 is not None:
                if _read_signal_E232[0] == 'continue':
                    continue
            if "ללא ציון" in text or re.search(r"\d{1,2}/\d{1,2}/2025", text):
                if len(text) > len(best):
                    best = text
        if not best:
            return []
        tokens = [part for part in re.split(r"\s+", best) if part]
        points: list[dict] = []
        index = 0
        while index < len(tokens):
            date = canon_date(tokens[index])
            if not date:
                index += 1
                continue
            if index + 1 >= len(tokens):
                break
            nxt = tokens[index + 1]
            if nxt == "ללא" and index + 2 < len(tokens) and tokens[index + 2] == "ציון":
                score = "ללא ציון"
                index += 3
            elif re.fullmatch(r"-?\d+(?:[.,]\d+)?", nxt):
                score = nxt
                index += 2
            else:
                index += 1
                continue
            points.append(_final_grade_point(date, score, ""))
        return points

    def _read_plot_table(
        self, host: Locator | None, attr: str, name: str
    ) -> list[dict]:
        """Show-as-a-table from the plot inside an already marked visual."""
        if host is None:
            return []
        plot = host.locator("svg, canvas")
        if False:  # Keep callback assignments local to the enclosing function.
            target = None
        def _read_attempt_E233(_retry_step):
            nonlocal target
            if plot.count() == 0:
                return ("return", ([]))
            target = plot.first
            box = target.bounding_box()
            if box is None or box["width"] < 120 or box["height"] < 80:
                return ("return", ([]))
        _read_signal_E233 = self.retry_with_backoff(_read_attempt_E233, description=f"AuthoritiesStatusPage._read_plot_table: read for host={redact_read_error(host)}, attr={redact_read_error(attr)}", retry_on=(PlaywrightError,))
        if _read_signal_E233 is not None:
            return _read_signal_E233[1]
        try:
            return VisualTable(
                self.page,
                self._report_frame(),
                timeout_ms=self.timeout, retry_page=self,
            ).read_rows(target, name=name)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage._read_plot_table: read for name={redact_read_error(name)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        finally:
            self._clear_marked(attr)

    def _read_table_data(self, *, retry: bool = True) -> list[dict]:
        """District score rows from the grades-table sub-tab."""
        tab_name = _SCREEN_2_SECTION_LABELS["table_data"][0]
        self.select_sub_tab(tab_name)
        grid = self._district_score_grid()
        if grid is not None and self._header_index(grid, "סניטצ") >= 0:
            self.retry_with_backoff(
                lambda _retry_step: (grid.scroll_into_view_if_needed(timeout=self.timeout)),
                description=f"AuthoritiesStatusPage._read_table_data: read for retry={redact_read_error(retry)}",
                retry_on=(PlaywrightError,),
            )
            rows = self._read_district_grid(grid)
            if rows:
                return rows
        host = self._mark_screen2_visual("data-authorities-s2-district", "grid")
        if host is None and grid is not None:
            host = self._mark_table_host(grid, "data-authorities-s2-district")
        if host is None:
            raise AssertionError(
                f"Screen 2 sub-tab {tab_name!r} has no grades table to read"
            )
        try:
            raw_rows = self.extract_visual_as_table(
                host, name="table_data", prefer_native=True
            )
        finally:
            self._clear_marked("data-authorities-s2-district")
        rows = _map_district_rows(raw_rows)
        if not rows:
            headers = list(raw_rows[0]) if raw_rows else []
            if retry and any("English_Date" in str(header) for header in headers):
                self._leave_show_as_table()
                return self._read_table_data(retry=False)
            raise AssertionError(
                f"table_data: grades table returned no district rows (headers={headers})"
            )
        return rows

    def read_screen_2_metrics(self) -> dict:
        """Screen 2 date, filters, profile, protection, services, and trends."""
        expect(self._screen_2_ready_locator().first).to_be_visible(timeout=self.timeout)
        return {
            "date": self._read_date(),
            "filters": {
                "district": self._selected_filter_label("district"),
                "sub_district": self._selected_filter_label("sub_district"),
            },
            "sector_profile": self._read_sector_profile(),
            "protection_data": self._read_protection_data(),
            "service_targets": self._read_service_targets(),
            "grade_trends": None,
            "data": self._read_grade_trends(),
            "final_grade_trend": self._read_final_grade_trend(),
            "table_data": self._read_table_data(),
        }
