import re
import time

from playwright.sync_api import Page, expect

from config.settings import settings
from core.components.slicer import Slicer, SlicerDefinition
from core.components.visual_table import VisualTable, rows_to_label_values
from core.errors import LoadTimeoutError
from core.portal.page import ReportShell
from reports.test_run_report import get_current_report
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from core.errors import ReadError, redact_read_error, handle_cleanup_error
from core.portal.page import ESCAPE_OVERLAY
from core.components.visual import ALL_VISUAL_CONTAINERS, VISUAL_GROUP_ANCESTOR, VISUAL_HOST_ANCESTORS, VisualContainerOptions, find_visual_container
from core.text import RLM


class ExpandHierarchyUnavailable(AssertionError):
    """הסתעפות missing, disabled, or click did not change the visual."""

    def __init__(self, chart_key: str, reason: str):
        super().__init__(
            f"הסתעפות unavailable on chart '{chart_key}': {reason}"
        )
        self.chart_key = chart_key
        self.reason = reason


class MainDashboardPage(ReportShell):
    _KPI_TITLES = {
        "total": 'סה"כ רכבים שנקלטו',
        "in_use": 'סה"כ רכבים בשימוש',
        "withdrawn": "רכבים שזוכו",
        "allocated": "רכבים שווסתו",
    }

    _TAB_KPI_MAP = {
        "all": "total",
        "in_use": "in_use",
        "allocated": "allocated",
        "withdrawn": "withdrawn",
    }

    _CHART_TITLES = {
        # UI may use either spelling of "משיכה/משיכת".
        "source": ("פילוח מקור משיכת רכבים בשימוש", "פילוח מקור משיכה רכבים בשימוש"),
        "unit": ("פילוח רכבים בשימוש ביחידות",),
        "category": ("פילוח קטגוריות רכב",),
        "withdrawal": ("פילוח סיבות לזיכוי רכב",),
    }

    # Power BI tooltips render as transient overlays at report scope (not always
    # nested under the visual group). Prefer real chart tooltip hosts; exclude
    # chrome hints (Enter-to-explore / follow) via _tooltip_is_visible filtering.
    _TOOLTIP_SELECTOR = (
        ".tooltip-container, .modern-tooltip-container, "
        ".tooltip-content-container, .visual-tooltip, "
        ".pbi-tooltip-content, "
        "[class*='tooltip-container'], [class*='TooltipHost'], "
        "[class*='modern-tooltip'], [class*='tooltip-content'], "
        "[class*='TooltipContent'], [class*='pbi-tooltip']"
    )
    _TOOLTIP_NOISE = (
        "הקש enter כדי לחקור",
        "press enter to explore",
        "לחץ כאן כדי מעקב",
        "click here to follow",
    )
    _HOVER_SCAN_POSITIONS = (
        (0.20, 0.55),
        (0.35, 0.50),
        (0.50, 0.45),
        (0.65, 0.50),
        (0.80, 0.55),
        (0.40, 0.65),
        (0.60, 0.65),
        (0.50, 0.35),
    )

    # Power BI visual-header hierarchy controls (Hebrew + English locales).
    # הסתעפות = expand one hierarchy level (forked arrows / Expand-all).
    # כינוס = opposite of הסתעפות (collapse / drill up).
    # NOT the single down arrow ("Drill down") and NOT the double-down
    # ("Go to the next level in the hierarchy").
    _EXPAND_HIERARCHY_PATTERN = re.compile(
        r"הסתעפות|"
        r"Expand all down one level|"
        r"expand all down one level|"
        r"Expand all down|"
        r"הרחב הכל.*רמה אחת|"
        r"רמה אחת למטה בהיררכיה",
        re.I,
    )
    _NOT_EXPAND_HIERARCHY_PATTERN = re.compile(
        r"^\s*Drill down\s*$|"
        r"Click to turn on Drill Down|"
        r"Go to the next level|"
        r"עבור לרמה הבאה|"
        r"הפעל מצב פירוט|"
        r"לחץ כדי להפעיל הסתעפות|"
        r"להפעיל הסתעפות|"
        r"הפעל.*drill|"
        r"כינוס",
        re.I,
    )
    _DRILL_UP_PATTERN = re.compile(
        r"כינוס|עלה ברמה|Drill up|drill up|Collapse",
        re.I,
    )

    # Page-owned definitions. Role names stay here so core/ stays report-agnostic.
    _SLICER_DEFINITIONS = (
        SlicerDefinition(
            id="district", role_name="Unit", kind="dropdown", cascade_rank=0
        ),
        SlicerDefinition(
            id="sub_unit", role_name="SubUnit", kind="dropdown", cascade_rank=1
        ),
        SlicerDefinition(
            id="source", role_name="VehicleSource", kind="dropdown"
        ),
        SlicerDefinition(
            id="category", role_name="VehicleCategory", kind="dropdown"
        ),
        SlicerDefinition(
            id="search",
            role_name="Search",
            kind="search",
            host="visual_sandbox",
        ),
    )
    _SLICER_LISTBOXES = {item.id: item.role_name for item in _SLICER_DEFINITIONS}

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.PORTAL_CATALOG_URL
        self.dashboard = page.frame_locator("main iframe")
        self._slicer = Slicer(
            page=page,
            frame=self.dashboard,
            definitions=self._SLICER_DEFINITIONS,
            settle=self._slicer_settle,
            timeout_ms=self.timeout, retry_page=self,
        )

        self.district_dropdown = self._slicer.control("district")
        self.sub_unit_dropdown = self._slicer.control("sub_unit")
        self.source_dropdown = self._slicer.control("source")
        self.category_dropdown = self._slicer.control("category")
        self.clear_filters_btn = self._slicer.clear_all_control
        self.vehicle_search = self._slicer.control("search")

        self.total_vehicles_kpi = self._kpi_card(self._KPI_TITLES["total"])
        self.in_use_kpi = self._kpi_card(self._KPI_TITLES["in_use"])
        self.withdrawn_vehicles_kpi = self._kpi_card(self._KPI_TITLES["withdrawn"])
        self.allocated_vehicles_kpi = self._kpi_card(self._KPI_TITLES["allocated"])

        self.all_vehicles_tab = self._tab("כל הרכבים")
        self.in_use_tab = self._tab("בשימוש")
        self.allocated_tab = self._tab("שווסתו")
        self.withdrawn_tab = self._tab("שזוכו")

        self._tab_map = {
            "all": self.all_vehicles_tab,
            "in_use": self.in_use_tab,
            "allocated": self.allocated_tab,
            "withdrawn": self.withdrawn_tab,
        }

        # KPI cards also expose role="grid". The vehicle matrix is the grid whose
        # header includes the row-selection column, not the first grid on the page.
        self.vehicle_table = self._locate_vehicle_table()

    def _report_ready_locator(self):
        return self.total_vehicles_kpi

    def _tab(self, label: str):
        return self.dashboard.get_by_text(label, exact=True).first

    def _kpi_card(self, title: str):
        return self.dashboard.get_by_role("button", name=re.compile(re.escape(title)))

    def after_navigate(self) -> None:
        self.reset_dashboard_filters()

    def navigate(self, *, force_reload: bool = False) -> None:
        super().navigate(force_reload=force_reload)

    def reload_and_measure_ready_ms(self) -> int:
        return super().reload_and_measure_ready_ms()

    def option(self, option_name: str, listbox_name: str):
        return self._slicer.option_by_role(option_name, listbox_name)

    def _slicer_settle(
        self,
        kind: str = "after_select",
        *,
        required: bool = False,
        timeout_ms: int | None = None,
    ) -> bool:
        """Domain settle: dismiss/wait on fleet KPI cards. Layer 2 never names them."""
        if kind == "before_select":
            self._slicer_prev_total = self.get_kpi_value("total", record=False)
            self._slicer_prev_in_use = self.get_kpi_value("in_use", record=False)
            return False
        if kind == "after_select":
            self._report_ready_locator().click(force=True)
            previous_total = getattr(self, "_slicer_prev_total", 0)
            previous_in_use = getattr(self, "_slicer_prev_in_use", 0)
            self.wait_for_kpi_update(
                "total",
                previous_total,
                required=False,
                timeout_ms=self.timeout,
            )
            self.wait_for_kpi_update(
                "in_use",
                previous_in_use,
                required=False,
                timeout_ms=self.timeout,
            )
            last_total = self.get_kpi_value("total", record=False)
            report = get_current_report()
            if report is not None:
                report.log_kpi_read("total", last_total)
            return last_total != previous_total
        if kind == "before_clear":
            self._slicer_prev_total = self.get_kpi_value("total", record=False)
            return False
        if kind == "after_clear":
            previous_total = getattr(self, "_slicer_prev_total", 0)
            if timeout_ms is not None:
                self.wait_for_kpi_update(
                    "total",
                    previous_total,
                    required=required,
                    timeout_ms=timeout_ms,
                )
            else:
                self.wait_for_kpi_update(
                    "total",
                    previous_total,
                    required=required,
                )
            last_total = self.get_kpi_value("total", record=False)
            report = get_current_report()
            if report is not None:
                report.log_kpi_read("total", last_total)
            return last_total != previous_total
        if kind == "before_search":
            self._slicer_prev_table = self.get_table_row_count()
            return False
        if kind == "after_search":
            previous_count = getattr(self, "_slicer_prev_table", 0)
            self._wait_for_table_change(
                previous_count,
                required=required,
                timeout_ms=timeout_ms,
            )
            return True
        return False

    def select_district(self, district_name: str) -> None:
        self._slicer.select("district", district_name)

    def select_sub_unit(self, sub_unit_name: str) -> None:
        self._slicer.select("sub_unit", sub_unit_name)

    def select_source(self, source_name: str) -> None:
        self._slicer.select("source", source_name)

    def select_category(self, category_name: str) -> None:
        self._slicer.select("category", category_name)

    def click_tab(self, tab_name: str) -> None:
        if tab_name not in self._tab_map:
            raise ValueError(f"Targeted navigation tab is invalid: {tab_name}")

        self._tab_map[tab_name].click(force=True)

    def get_kpi_value(self, metric_type: str, *, record: bool = True) -> int:
        if metric_type not in self._KPI_TITLES:
            raise ValueError(f"Unknown metric representation targeted: {metric_type}")

        value = self._read_kpi_value(self._kpi_card(self._KPI_TITLES[metric_type]))
        if record:
            report = get_current_report()
            if report is not None:
                report.log_kpi_read(metric_type, value)
        return value

    def wait_for_kpi_update(
        self,
        metric_type: str,
        previous_value: int,
        *,
        required: bool = True,
        timeout_ms: int | None = None,
    ) -> None:
        card = self._kpi_card(self._KPI_TITLES[metric_type])
        super().wait_for_kpi_update(
            card, previous_value, required=required, timeout_ms=timeout_ms
        )

    def reset_dashboard_filters(self) -> None:
        """Clear slicers and vehicle search so shared-session tests start clean."""
        try:
            self.clear_vehicle_search()
        except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
            handle_cleanup_error(cleanup_error, 'MainDashboardPage.reset_dashboard_filters: cleanup for reset_dashboard_filters')
        # Fast visibility check — do not inherit DEFAULT_TIMEOUT here.
        if not self.clear_filters_btn.is_visible(timeout=1000):
            return
        self._slicer.clear_all(wait_full_timeout=False)
        report = get_current_report()
        if report is not None:
            report.log_ui("Reset dashboard filters to baseline")

    def clear_all_applied_filters(self) -> None:
        self._slicer.clear_all()
        report = get_current_report()
        if report is not None:
            report.log_ui("Cleared all applied filters")

    def apply_filters(
        self,
        *,
        district: str | None = None,
        sub_unit: str | None = None,
        category: str | None = None,
        source: str | None = None,
    ) -> None:
        selections = {
            key: value
            for key, value in (
                ("district", district),
                ("sub_unit", sub_unit),
                ("category", category),
                ("source", source),
            )
            if value is not None
        }
        self._slicer.apply(selections)

    def _locate_vehicle_table(self):
        return (
            self.dashboard.locator('[role="grid"]')
            .filter(has_text="בחירת שורה")
            .first
        )

    def _wait_for_vehicle_table(self) -> None:
        """Wait until the vehicle matrix is visible and its header has loaded."""
        table = self.vehicle_table
        self.wait_for_visible(table, description="vehicle table")
        self.wait_for_visible(
            table.get_by_text("בחירת שורה", exact=True).first,
            description="vehicle table header",
        )
        header_row = table.get_by_role("row").first
        self.wait_for_visible(header_row, description="vehicle table header row")

    def select_tab(self, tab_name: str) -> None:
        # Tab labels are Power BI <span class="textRun"> nodes — they never get
        # selected/active classes. Wait for the vehicle table to reflect the bookmark.
        previous_count = self.get_table_row_count()
        self.click_tab(tab_name)
        settle_seconds = min(5.0, self.timeout / 1000)
        deadline = time.monotonic() + settle_seconds
        while time.monotonic() < deadline:
            if self.get_table_row_count() != previous_count:
                return
            time.sleep(0.25)
        self._wait_for_vehicle_table()

    def get_table_row_count(self) -> int:
        self._wait_for_vehicle_table()
        rows = self.vehicle_table.get_by_role("row")
        row_count = rows.count()
        return max(0, row_count - 1)

    def search_vehicle(self, query: str) -> None:
        self._slicer.search("search", query)

    def clear_vehicle_search(self) -> None:
        self._slicer.clear_search("search")

    def table_contains_text(self, text: str) -> bool:
        return self.vehicle_table.get_by_text(str(text), exact=False).count() > 0

    def get_table_row_text(self, index: int = 0) -> str:
        """Return inner text of a data row (0-based, header excluded)."""
        self._wait_for_vehicle_table()
        rows = self.vehicle_table.get_by_role("row")
        row_count = rows.count()
        if row_count <= 1:
            raise AssertionError("Vehicle table has no data rows")
        data_index = index + 1  # nth(0) is the header
        if data_index >= row_count:
            raise AssertionError(
                f"Table row index {index} out of range (data rows={row_count - 1})"
            )
        return (rows.nth(data_index).inner_text() or "").strip()

    def click_table_row(self, index: int = 0) -> str:
        """
        Click a matrix/table data row to trigger Power BI cross-filtering.

        Returns the row text at click time. Waits optionally for the total KPI
        to change (highlight-only selections may leave KPIs unchanged).
        """
        self._wait_for_vehicle_table()
        rows = self.vehicle_table.get_by_role("row")
        row_count = rows.count()
        if row_count <= 1:
            raise AssertionError("Vehicle table has no data rows to click")
        data_index = index + 1
        if data_index >= row_count:
            raise AssertionError(
                f"Table row index {index} out of range (data rows={row_count - 1})"
            )

        row = rows.nth(data_index)
        row.scroll_into_view_if_needed()
        text = (row.inner_text() or "").strip()
        previous_total = self.get_kpi_value("total", record=False)
        # Prefer a gridcell click — more reliable than the full row host in PBI.
        cells = row.get_by_role("gridcell")
        try:
            if cells.count() > 0:
                cells.first.click(force=True, timeout=5000)
            else:
                row.click(force=True, timeout=5000)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage.click_table_row: read for index={redact_read_error(index)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        self.wait_for_kpi_update("total", previous_total, required=False)
        return text

    def _wait_for_table_change(
        self,
        previous_count: int,
        *,
        required: bool = True,
        timeout_ms: int | None = None,
    ) -> None:
        if timeout_ms is None:
            timeout_ms = (
                self.timeout if required else settings.KPI_OPTIONAL_WAIT_MS
            )
        deadline = time.monotonic() + timeout_ms / 1000
        while time.monotonic() < deadline:
            if self.get_table_row_count() != previous_count:
                return
            time.sleep(0.15)

        if required:
            current = self.get_table_row_count()
            raise AssertionError(
                f"Table row count stayed at {previous_count} (current: {current})"
            )

    def _chart_title_options(self, chart_key: str) -> tuple[str, ...]:
        titles = self._CHART_TITLES[chart_key]
        return titles if isinstance(titles, tuple) else (titles,)

    def _chart_title_locator(self, chart_key: str):
        options = self._chart_title_options(chart_key)
        locator = self.dashboard.get_by_text(options[0], exact=True)
        for title in options[1:]:
            locator = locator.or_(self.dashboard.get_by_text(title, exact=True))
        return locator.first

    def _other_chart_titles(self, chart_key: str) -> tuple[str, ...]:
        """Titles of every chart except ``chart_key`` (used to reject shared hosts)."""
        titles: list[str] = []
        for key, value in self._CHART_TITLES.items():
            if key == chart_key:
                continue
            if isinstance(value, tuple):
                titles.extend(value)
            else:
                titles.append(value)
        return tuple(titles)

    def _node_contains_any_title(self, node, titles: tuple[str, ...]) -> bool:
        for title in titles:
            if self.retry_with_backoff(lambda _retry_step: (node.get_by_text(title, exact=True).count() > 0), description=f"MainDashboardPage._node_contains_any_title: read for titles={redact_read_error(titles)}", retry_on=(PlaywrightError,)):
                return True
        return False

    def _scan_shape_box(self, locator, timeout_ms: int):
        """Measure one chart glyph during a scan.

        A short probe timeout means this glyph is not measurable. The scan
        continues. A closed page still fails.
        """
        try:
            return locator.bounding_box(timeout=timeout_ms)
        except PlaywrightTimeoutError:
            if self.page.is_closed():
                raise ReadError(
                    "MainDashboardPage._scan_shape_box: chart glyph geometry failed because the page is closed"
                )
            return None

    def _try_scan_action(self, action, timeout_ms: int, **kwargs) -> bool:
        """Run one optional scan gesture; False when the target is unavailable.

        The scan moves on to its next candidate, and the caller still fails if
        no candidate succeeds. A closed page and other errors still raise.
        """
        try:
            action(timeout=timeout_ms, **kwargs)
        except PlaywrightTimeoutError:
            if self.page.is_closed():
                raise
            return False
        except PlaywrightError as exc:
            if self.page.is_closed() or "outside of the viewport" not in str(exc):
                raise
            return False
        return True

    def _count_interactive_bars(self, node) -> int:
        """Count bar/slice-like glyphs inside a visual host (excludes plot chrome)."""
        shapes = node.locator(
            "svg.plotArea rect, svg .plotArea rect, .plotArea rect, "
            ".bar, .column, svg rect[width], svg path[d], "
            "[class*='bar'], [class*='slice']"
        )
        total = self.retry_with_backoff(
            lambda _retry_step: (min(shapes.count(), 40)),
            description=f"MainDashboardPage._count_interactive_bars: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )
        found = 0
        for i in range(total):
            box = self._scan_shape_box(shapes.nth(i), 300)
            if box is None or box["width"] < 5 or box["height"] < 5:
                continue
            if box["width"] > 400 and box["height"] < 60:
                continue
            if box["height"] > 400 and box["width"] < 60:
                continue
            aspect = max(box["width"], box["height"]) / max(
                1.0, min(box["width"], box["height"])
            )
            if aspect < 1.4 and box["width"] * box["height"] < 800:
                continue
            found += 1
        return found

    def report_iframe(self):
        """The iframe element that hosts the report."""
        return self.page.locator("main iframe")

    @staticmethod
    def chart_svg_titles(section):
        """SVG title elements inside one chart section."""
        return section.locator("svg title")

    @staticmethod
    def chart_label(section, label: str):
        """Elements inside one chart section whose text equals the label."""
        return section.get_by_text(label, exact=True)

    def chart_section(self, chart_key: str):
        """Exclusive visual host for a chart: own title, real bars, no sibling charts."""
        title = self._chart_title_locator(chart_key)
        other_titles = self._other_chart_titles(chart_key)

        # Prefer: exclusive host with the most bar glyphs, then smallest area.
        # Re-resolve the host on every attempt and wait until it has a layout
        # box. A detached or still-rendering host is not treated as missing.
        def _select_host(_retry_step):
            candidates = []
            visuals = self.dashboard.locator(
                ".visualContainerHost, .visual-container-host, "
                "[class*='visualContainerHost'], "
                ".visualContainer, .visual-container, "
                ".visual-container-component, "
                "[class*='visualContainer'], [class*='visual-container']"
            ).filter(has=title)
            for i in range(visuals.count()):
                candidates.append(visuals.nth(i))
            for xpath in VISUAL_HOST_ANCESTORS + (VISUAL_GROUP_ANCESTOR,):
                node = find_visual_container(
                    None,
                    anchor=title,
                    options=VisualContainerOptions(ancestor_paths=(xpath,), missing="none"),
                )
                if node is not None:
                    candidates.append(node)

            best = None
            best_key: tuple[int, float] | None = None
            weak = None
            weak_key: tuple[int, float] | None = None
            unmeasured = False
            last_measure_error = None
            for node in candidates:
                try:
                    box = node.bounding_box(timeout=1000)
                except PlaywrightError as exc:
                    unmeasured = True
                    last_measure_error = exc
                    continue
                if box is None or box["width"] < 80 or box["height"] < 80:
                    continue
                if other_titles and self._node_contains_any_title(node, other_titles):
                    continue
                bars = self._count_interactive_bars(node)
                area = box["width"] * box["height"]
                key = (bars, -area)
                if bars >= 1:
                    if best_key is None or key > best_key:
                        best_key = key
                        best = node
                elif weak_key is None or key > weak_key:
                    weak_key = key
                    weak = node
            if best is not None:
                return best
            if unmeasured:
                raise PlaywrightError(
                    f"chart '{chart_key}' host has no layout box yet"
                ) from last_measure_error
            if weak is not None:
                return weak
            return title.locator('xpath=ancestor::*[@role="group"][1]')

        return self.retry_with_backoff(
            _select_host,
            description=f"MainDashboardPage.chart_section: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )

    def chart_plot(self, chart_key: str):
        """Interactive plot area inside a chart visual (SVG / canvas / plot div)."""
        section = self.chart_section(chart_key)
        return section.locator(
            "svg, canvas, .plotArea, .visual-plotArea, .cartesianChart, "
            ".donutChart, .pieChart"
        ).first

    def tooltip(self):
        """Power BI chart tooltip overlay inside the dashboard iframe."""
        tips = self.dashboard.locator(self._TOOLTIP_SELECTOR)
        count = self.retry_with_backoff(
            lambda _retry_step: (tips.count()),
            description='MainDashboardPage.tooltip: read for tips',
            retry_on=(PlaywrightError,),
        )
        for i in range(count - 1, -1, -1):
            tip = tips.nth(i)
            if self.retry_with_backoff(lambda _retry_step: (self._is_chart_tooltip(tip)), description='MainDashboardPage.tooltip: read for tooltip', retry_on=(PlaywrightError,)):
                return tip
        return tips.last

    def assert_chart_visible(self, chart_key: str) -> None:
        expect(self._chart_title_locator(chart_key)).to_be_visible(timeout=self.timeout)

    def _is_chart_tooltip(self, tip) -> bool:
        """True for a visible non-empty tooltip that is not Power BI chrome UI."""
        def _read_attempt_E515(_retry_step):
            if not tip.is_visible():
                return ("return", (False))
            cls = (tip.get_attribute("class") or "").lower()
            if "visualsenterhint" in cls.replace(" ", ""):
                return ("return", (False))
            text = (tip.inner_text() or "").strip()
            if not text:
                return ("return", (False))
            lowered = text.lower().replace(RLM, "")
            if any(noise in lowered for noise in self._TOOLTIP_NOISE):
                return ("return", (False))
            return ("return", (True))
        _read_signal_E515 = self.retry_with_backoff(_read_attempt_E515, description=f"MainDashboardPage._is_chart_tooltip: read for tip={redact_read_error(tip)}", retry_on=(PlaywrightError,))
        if _read_signal_E515 is not None:
            return _read_signal_E515[1]

    def _tooltip_is_visible(self) -> bool:
        tips = self.dashboard.locator(self._TOOLTIP_SELECTOR)
        count = self.retry_with_backoff(
            lambda _retry_step: (tips.count()),
            description='MainDashboardPage._tooltip_is_visible: read for tips',
            retry_on=(PlaywrightError,),
        )
        for i in range(count - 1, -1, -1):
            if self.retry_with_backoff(lambda _retry_step: (self._is_chart_tooltip(tips.nth(i))), description='MainDashboardPage._tooltip_is_visible: read for _tooltip_is_visible', retry_on=(PlaywrightError,)):
                return True
        return False

    def _hover_element_center(self, locator) -> None:
        # SVG bars/slices are often not "visible" to Playwright; use geometry only.
        box = locator.bounding_box(timeout=2000)
        if box is None:
            raise AssertionError("Hover target has no bounding box")
        x = box["x"] + box["width"] / 2
        y = box["y"] + box["height"] / 2
        # Real mouse move (with steps) is more reliable for Power BI tooltips
        # than locator.hover(force=True), which can skip hit-testing.
        self.page.mouse.move(x, y, steps=8)

    def _read_visible_tooltip_text(self) -> str:
        if not self._tooltip_is_visible():
            return ""
        return self.retry_with_backoff(
            lambda _retry_step: ((self.tooltip().inner_text() or "").strip()),
            description='MainDashboardPage._read_visible_tooltip_text: read for self.tooltip()',
            retry_on=(PlaywrightError,),
        )

    def _iter_chart_shapes(
        self,
        chart_key: str,
        *,
        max_shapes: int = 24,
        largest_first: bool = False,
    ):
        """Yield bar/slice shapes, preferring compact data glyphs over plot chrome."""
        section = self.chart_section(chart_key)
        shapes = section.locator(
            "svg.plotArea rect, svg .plotArea rect, "
            ".plotArea rect, .bar, .column, "
            "svg rect[width], svg path[d], svg circle, "
            "[class*='bar'], [class*='slice']"
        )
        total = self.retry_with_backoff(
            lambda _retry_step: (min(shapes.count(), max_shapes * 3)),
            description=f"MainDashboardPage._iter_chart_shapes: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        scored: list[tuple[float, int]] = []
        for i in range(total):
            box = self._scan_shape_box(shapes.nth(i), 500)
            if box is None or box["width"] < 3 or box["height"] < 3:
                continue
            # Huge flat rects are usually plot backgrounds / hit areas.
            if box["width"] > 400 and box["height"] < 60:
                continue
            if box["height"] > 400 and box["width"] < 60:
                continue
            # Prefer elongated bar/slice glyphs over near-square chrome icons.
            aspect = max(box["width"], box["height"]) / max(
                1.0, min(box["width"], box["height"])
            )
            if aspect < 1.4 and box["width"] * box["height"] < 800:
                continue
            area = box["width"] * box["height"]
            scored.append((area, i))
        scored.sort(key=lambda item: item[0], reverse=largest_first)
        for _area, i in scored[:max_shapes]:
            yield shapes.nth(i)

    def _shapes_for_segment_label(self, chart_key: str, label: str):
        """Yield SVG graphics whose ``<title>`` equals the segment label."""
        section = self.chart_section(chart_key)
        titles = self.chart_svg_titles(section)
        title_count = self.retry_with_backoff(
            lambda _retry_step: (titles.count()),
            description=f"MainDashboardPage._shapes_for_segment_label: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}",
            retry_on=(PlaywrightError,),
        )
        for i in range(title_count):
            title = titles.nth(i)
            if self.retry_with_backoff(lambda _retry_step: ((title.text_content() or "").strip() != label), description=f"MainDashboardPage._shapes_for_segment_label: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                continue
            group = title.locator("xpath=ancestor::*[name()='g'][1]")
            graphics = group.locator(
                "xpath=.//*[name()='rect' or name()='path' or name()='circle']"
            )
            gcount = self.retry_with_backoff(
                lambda _retry_step: (min(graphics.count(), 6)),
                description=f"MainDashboardPage._shapes_for_segment_label: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}",
                retry_on=(PlaywrightError,),
            )
            yielded = False
            for j in range(gcount):
                graphic = graphics.nth(j)
                box = self._scan_shape_box(graphic, 1000)
                if box and box["width"] >= 3 and box["height"] >= 3:
                    yielded = True
                    yield graphic
            if not yielded:
                parent = title.locator("xpath=..")
                box = self._scan_shape_box(parent, 1000)
                if box and box["width"] >= 3 and box["height"] >= 3:
                    yield parent

    def _hover_plot_position(self, chart_key: str, x_ratio: float, y_ratio: float) -> None:
        plot = self.chart_plot(chart_key)
        plot.wait_for(state="visible", timeout=min(10000, self.timeout))
        box = plot.bounding_box()
        if box is None:
            raise AssertionError(f"Chart plot for '{chart_key}' has no bounding box")
        x = box["x"] + max(1, box["width"] * x_ratio)
        y = box["y"] + max(1, box["height"] * y_ratio)
        self.page.mouse.move(x, y, steps=8)

    def _hover_chart_shapes(
        self,
        chart_key: str,
        *,
        label: str | None = None,
        max_shapes: int = 16,
    ) -> bool:
        """Hover SVG bars/slices — more reliable than empty plot whitespace."""
        for shape in self._iter_chart_shapes(chart_key, max_shapes=max_shapes):
            if self._scan_shape_box(shape, 2000) is None:
                continue
            def _read_attempt_E526(_retry_step):
                self._hover_element_center(shape)
                deadline = time.monotonic() + self._hover_attempt_s(weight=0.5)
                while time.monotonic() < deadline:
                    if not self._tooltip_is_visible():
                        time.sleep(0.08)
                        continue
                    if label is None:
                        return ("return", (True))
                    text = self._read_visible_tooltip_text().replace(RLM, "")
                    if label in text:
                        return ("return", (True))
                    break
            try:
                _read_signal_E526 = self.retry_with_backoff(_read_attempt_E526, description=f"MainDashboardPage._hover_chart_shapes: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}", retry_on=(PlaywrightError,))
            except AssertionError as exc:
                if "no bounding box" not in str(exc):
                    raise
                continue
            if _read_signal_E526 is not None:
                return _read_signal_E526[1]
        return False

    def _segment_label_target(self, chart_key: str, label: str):
        """
        Resolve a hoverable node for a chart segment label.

        Prefer SVG ``<title>`` → bar/slice graphic; axis text is a weaker fallback
        (hovering the label often misses the bar hit-target).
        """
        for graphic in self._shapes_for_segment_label(chart_key, label):
            return graphic

        section = self.chart_section(chart_key)
        visible_text = section.locator(
            "text, tspan, .label, [class*='label'], [class*='Legend']"
        ).get_by_text(label, exact=True)
        if visible_text.count() > 0:
            for i in range(min(visible_text.count(), 5)):
                node = visible_text.nth(i)
                if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description=f"MainDashboardPage._segment_label_target: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}", retry_on=(PlaywrightError,)):
                    return node

        return (
            section.get_by_text(label, exact=True)
            .or_(section.get_by_label(label, exact=True))
            .first
        )

    def _hover_budget_s(self) -> float:
        """Overall per-segment hover/tooltip budget in seconds.

        Derived from ``self.timeout`` (milliseconds) so slow report renders get
        proportionally more time to open a tooltip, bounded so a stuck hover can
        never wedge the suite indefinitely.
        """
        return max(20.0, min(self.timeout / 2000.0, 60.0))

    def _hover_attempt_s(self, weight: float = 1.0) -> float:
        """Per-attempt tooltip-detection window in seconds.

        Scaled from ``self.timeout`` instead of a fixed literal; ``weight`` tunes
        how long a single hover/click target is polled before moving on.
        """
        base = max(0.6, min(self.timeout / 60000.0, 2.0))
        return max(0.3, base * weight)

    def _pin_segment_tooltip(
        self,
        chart_key: str,
        label: str,
        expected_value: int | None = None,
    ) -> str | None:
        """Click a segment glyph to pin a persistent tooltip; return its text.

        Power BI hover hit-testing frequently fails to open a tooltip on SVG
        bars/slices. A click selects the data point and opens a tooltip that stays
        put, which is more reliable than hovering empty plot whitespace. Returns
        the matched tooltip text when one opens, otherwise None so the caller
        decides whether to raise.
        """

        def _accept(text: str) -> str | None:
            if not text:
                return None
            normalized = text.replace(RLM, "").replace(",", "")
            if label in normalized:
                return text
            if expected_value is not None and str(expected_value) in normalized:
                return text
            return None

        # Prefer the label's own glyph, then its axis/legend node. Pie slices
        # rarely expose the bare name in their <title>, so also click the largest
        # data glyphs and accept a tooltip that carries the expected value.
        targets = list(self._shapes_for_segment_label(chart_key, label))
        label_target = self._segment_label_target(chart_key, label)
        if label_target is not None:
            targets.append(label_target)
        targets.extend(
            self._iter_chart_shapes(chart_key, max_shapes=12, largest_first=True)
        )

        attempt_s = self._hover_attempt_s(weight=2.0)
        for target in targets:
            self._try_scan_action(target.scroll_into_view_if_needed, 2000)
            try:
                if not self._try_scan_action(target.click, 3000, force=True):
                    continue
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"MainDashboardPage._pin_segment_tooltip: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            deadline = time.monotonic() + attempt_s
            while time.monotonic() < deadline:
                matched = _accept(self._read_visible_tooltip_text())
                if matched is not None:
                    return matched
                time.sleep(0.08)
            # Clear the selection/tooltip before trying the next glyph so the
            # overlays do not stack and mask the next match.
            try:
                self.dismiss_tooltip()
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"MainDashboardPage._pin_segment_tooltip: cleanup for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}")
        return None

    def hover_chart_segment(
        self,
        chart_key: str,
        label: str,
        *,
        expected_value: int | None = None,
    ) -> str:
        """
        Hover the bar/slice for an axis/legend label until a matching tooltip appears.

        Returns the matched tooltip text so callers can assert without relying on
        the overlay still being present after the hover returns (Power BI flickers).

        Power BI tooltips often omit the category text and show only the measure
        value — so a tooltip that contains ``expected_value`` after hovering from
        that label's geometry is accepted.
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")

        self.assert_chart_visible(chart_key)
        section = self.chart_section(chart_key)
        section.scroll_into_view_if_needed()
        # Avoid clicking the plot first — a selection can suppress hover tooltips.

        # Overall budget scales with self.timeout so slow renders get more room.
        hover_budget_s = self._hover_budget_s()
        overall_deadline = time.monotonic() + hover_budget_s

        def _matched_tooltip() -> str | None:
            text = self._read_visible_tooltip_text()
            if not text:
                return None
            normalized = text.replace(RLM, "").replace(",", "")
            if label in normalized:
                return text
            if expected_value is not None and str(expected_value) in normalized:
                return text
            return None

        def _hover_until_match(target, wait_s: float) -> str | None:
            self._try_scan_action(target.scroll_into_view_if_needed, 2000)
            center_box = self._scan_shape_box(target, 2000)
            if center_box is None:
                return None
            self.page.mouse.move(
                center_box["x"] + center_box["width"] / 2,
                center_box["y"] + center_box["height"] / 2,
                steps=8,
            )
            deadline = time.monotonic() + wait_s
            while time.monotonic() < deadline and time.monotonic() < overall_deadline:
                matched = _matched_tooltip()
                if matched is not None:
                    return matched
                time.sleep(0.08)
            # Horizontal bars: try left/center/right along the glyph.
            box = self._scan_shape_box(target, 1000)
            if box and box["width"] >= box["height"] * 1.5:
                for ratio in (0.25, 0.5, 0.75):
                    if time.monotonic() >= overall_deadline:
                        break
                    try:
                        self.page.mouse.move(
                            box["x"] + box["width"] * ratio,
                            box["y"] + box["height"] / 2,
                            steps=5,
                        )
                        deadline = time.monotonic() + 0.5
                        while time.monotonic() < deadline:
                            matched = _matched_tooltip()
                            if matched is not None:
                                return matched
                            time.sleep(0.08)
                    except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                        if isinstance(read_error, (ReadError, LoadTimeoutError)):
                            raise
                        raise ReadError(f"MainDashboardPage._hover_until_match: read for target={redact_read_error(target)}, wait_s={redact_read_error(wait_s)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            return None

        # 1) Graphics whose SVG <title> equals the segment label.
        for graphic in self._shapes_for_segment_label(chart_key, label):
            if time.monotonic() >= overall_deadline:
                break
            matched = _hover_until_match(graphic, self._hover_attempt_s(weight=0.6))
            if matched is not None:
                return matched

        # 2) Scan bars/slices — largest first (top DB segments are usually tallest).
        for shape in self._iter_chart_shapes(
            chart_key, max_shapes=20, largest_first=True
        ):
            if time.monotonic() >= overall_deadline:
                break
            matched = _hover_until_match(shape, self._hover_attempt_s(weight=0.35))
            if matched is not None:
                return matched

        # 3) Axis-label geometry + offsets into the bar (clamped to this chart).
        target = self._segment_label_target(chart_key, label)
        box = None
        section_box = None
        box = self._scan_shape_box(target, 1500)
        section_box = self._scan_shape_box(section, 1000)
        if box is not None and time.monotonic() < overall_deadline:
            matched = _hover_until_match(target, self._hover_attempt_s(weight=0.4))
            if matched is not None:
                return matched
            hover_points = [
                (box["x"] + box["width"] / 2, box["y"] - 40),
                (box["x"] + box["width"] / 2, box["y"] - 90),
                (box["x"] + box["width"] / 2, box["y"] - 140),
            ]
            for x, y in hover_points:
                if time.monotonic() >= overall_deadline:
                    break
                if section_box is not None:
                    # Keep pointer inside this visual — sideways offsets land on
                    # sibling charts (source has no drilldown).
                    x = min(
                        max(x, section_box["x"] + 4),
                        section_box["x"] + section_box["width"] - 4,
                    )
                    y = min(
                        max(y, section_box["y"] + 4),
                        section_box["y"] + section_box["height"] - 4,
                    )
                try:
                    self.page.mouse.move(max(1, x), max(1, y), steps=6)
                    deadline = time.monotonic() + 0.6
                    while time.monotonic() < deadline:
                        matched = _matched_tooltip()
                        if matched is not None:
                            return matched
                        time.sleep(0.08)
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"MainDashboardPage.hover_chart_segment: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

        # 4) Plot-position scan.
        if time.monotonic() < overall_deadline:
            for x_ratio, y_ratio in self._HOVER_SCAN_POSITIONS:
                if time.monotonic() >= overall_deadline:
                    break
                def _read_attempt_E538(_retry_step):
                    nonlocal deadline, matched
                    self._hover_plot_position(chart_key, x_ratio, y_ratio)
                    deadline = time.monotonic() + 0.6
                    while time.monotonic() < deadline:
                        matched = _matched_tooltip()
                        if matched is not None:
                            return ("return", (matched))
                        time.sleep(0.08)
                _read_signal_E538 = self.retry_with_backoff(_read_attempt_E538, description=f"MainDashboardPage.hover_chart_segment: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}", retry_on=(PlaywrightError,))
                if _read_signal_E538 is not None:
                    return _read_signal_E538[1]

        # 5) Click-to-pin fallback — a hover never opened a tooltip, so click the
        #    segment glyph to pin a persistent one before giving up.
        if time.monotonic() < overall_deadline:
            pinned = self._pin_segment_tooltip(chart_key, label, expected_value)
            if pinned is not None:
                return pinned

        raise LoadTimeoutError(
            f"chart tooltip for segment '{label}' on '{chart_key}'",
            steps_ms=[int(hover_budget_s * 1000)],
        )

    def hover_chart(
        self,
        chart_key: str,
        *,
        label: str | None = None,
        position: tuple[float, float] | None = None,
    ) -> None:
        """
        Hover a chart until a tooltip appears.

        Prefer ``label`` (legend / category text). Otherwise hover SVG shapes,
        then scan plot positions (or a single ``position`` as x/y ratios in 0..1).
        When ``label`` is set, keep scanning until the tooltip text includes it.
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")

        self.assert_chart_visible(chart_key)
        section = self.chart_section(chart_key)
        section.scroll_into_view_if_needed()
        try:
            # Activate the visual so Power BI enables tooltip hit-testing.
            section.click(position={"x": 8, "y": 8}, force=True, timeout=3000)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage.hover_chart: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        time.sleep(0.2)

        def _tooltip_has_label() -> bool:
            if not self._tooltip_is_visible():
                return False
            if label is None:
                return True
            text = (self.tooltip().inner_text() or "").replace(RLM, "")
            return label in text

        if label is not None:
            # Stay inside this chart only — dashboard-wide text (slicers / other
            # visuals) steers the pointer onto charts without drilldown.
            candidates = section.get_by_text(label, exact=True).or_(
                section.get_by_label(label, exact=True)
            )
            if candidates.count() > 0:
                def _read_attempt_E540(_retry_step):
                    nonlocal deadline
                    self._hover_element_center(candidates.first)
                    deadline = time.monotonic() + 2.0
                    while time.monotonic() < deadline:
                        if _tooltip_has_label():
                            return ("return", None)
                        time.sleep(0.1)
                _read_signal_E540 = self.retry_with_backoff(_read_attempt_E540, description=f"MainDashboardPage.hover_chart: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}", retry_on=(PlaywrightError,))
                if _read_signal_E540 is not None:
                    return _read_signal_E540[1]

        if position is not None:
            self._hover_plot_position(chart_key, position[0], position[1])
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline:
                if _tooltip_has_label():
                    return
                time.sleep(0.1)
            if label is not None:
                raise AssertionError(
                    f"Tooltip at position {position} for chart '{chart_key}' "
                    f"does not contain '{label}'"
                )
            raise LoadTimeoutError(
                f"chart tooltip on '{chart_key}'",
                steps_ms=[2000],
            )

        if label is None and self._hover_chart_shapes(chart_key):
            return

        if label is not None and self._hover_chart_shapes(chart_key, label=label):
            return

        last_error: Exception | None = None
        for x_ratio, y_ratio in self._HOVER_SCAN_POSITIONS:
            def _read_attempt_E541(_retry_step):
                nonlocal deadline
                self._hover_plot_position(chart_key, x_ratio, y_ratio)
                deadline = time.monotonic() + 1.5
                while time.monotonic() < deadline:
                    if _tooltip_has_label():
                        return ("return", None)
                    time.sleep(0.1)
            _read_signal_E541 = self.retry_with_backoff(_read_attempt_E541, description=f"MainDashboardPage.hover_chart: read for chart_key={redact_read_error(chart_key)}, label={redact_read_error(label)}", retry_on=(PlaywrightError,))
            if _read_signal_E541 is not None:
                return _read_signal_E541[1]

        detail = f" containing '{label}'" if label else ""
        if last_error is not None:
            raise LoadTimeoutError(
                f"chart tooltip{detail} on '{chart_key}'",
                steps_ms=[1500 * len(self._HOVER_SCAN_POSITIONS)],
                cause=last_error,
            ) from last_error
        raise LoadTimeoutError(
            f"chart tooltip{detail} on '{chart_key}'",
            steps_ms=[1500 * len(self._HOVER_SCAN_POSITIONS)],
        )

    def get_tooltip_text(self) -> str:
        self.assert_tooltip_visible()
        tip = self.tooltip()
        return (tip.inner_text() or "").strip()

    def parse_tooltip_entries(self) -> dict[str, int]:
        """
        Parse Power BI tooltip rows into label → integer value.

        Supports row cells (title/value) and plain multiline text where a label
        line is followed by a numeric line.
        """
        tip = self.tooltip()
        # Short timeout: callers usually already confirmed a match via hover.
        expect(tip).to_be_visible(timeout=min(3000, self.timeout))

        entries: dict[str, int] = {}
        rows = tip.locator(
            ".tooltip-row, [class*='tooltip-row'], "
            "[class*='TooltipRow'], .tooltip-content-container > div"
        )
        row_count = rows.count()
        for i in range(row_count):
            row = rows.nth(i)
            title = row.locator(
                ".tooltip-title-cell, [class*='tooltip-title'], "
                "[class*='TooltipTitle'], .title"
            ).first
            value = row.locator(
                ".tooltip-value-cell, [class*='tooltip-value'], "
                "[class*='TooltipValue'], .value"
            ).first
            if title.count() and value.count():
                label = (title.inner_text() or "").strip()
                raw = (value.inner_text() or "").strip().replace(",", "").replace(RLM, "")
                if label and re.fullmatch(r"-?\d+", raw):
                    entries[label] = int(raw)

        if entries:
            return entries

        # Fallback: alternate non-empty lines → label, number
        lines = [
            line.strip().replace(RLM, "")
            for line in self.get_tooltip_text().splitlines()
            if line.strip()
        ]
        i = 0
        while i < len(lines):
            label = lines[i]
            if i + 1 < len(lines):
                raw = lines[i + 1].replace(",", "")
                if re.fullmatch(r"-?\d+", raw):
                    entries[label] = int(raw)
                    i += 2
                    continue
            # Single line may be "Label 123"
            match = re.match(r"^(.+?)\s+(-?\d[\d,]*)$", label)
            if match:
                entries[match.group(1).strip()] = int(match.group(2).replace(",", ""))
            i += 1
        return entries

    def assert_tooltip_visible(self) -> None:
        # Do not use expect(locator) on .last — Power BI leaves hidden
        # tooltip-content-container nodes in the DOM; poll for a non-empty one.
        tooltip_budget = min(8000, self.timeout) / 1000
        deadline = time.monotonic() + tooltip_budget
        while time.monotonic() < deadline:
            if self._tooltip_is_visible():
                return
            time.sleep(0.1)
        raise LoadTimeoutError(
            "chart tooltip",
            steps_ms=[min(8000, self.timeout)],
        )

    def assert_tooltip_hidden(self) -> None:
        # Match dismiss semantics: only a non-empty visible tooltip counts.
        deadline = time.monotonic() + min(8.0, self.timeout / 1000)
        while time.monotonic() < deadline:
            if not self._tooltip_is_visible():
                return
            time.sleep(0.1)
        raise AssertionError("Tooltip remained visible after dismiss")

    def assert_tooltip_contains(self, *parts: str | int) -> None:
        text = self.get_tooltip_text()
        normalized = text.replace(",", "").replace(RLM, "")
        missing = []
        for part in parts:
            needle = str(part).replace(",", "")
            if needle not in text and needle not in normalized:
                missing.append(needle)
        assert not missing, (
            f"Tooltip missing {missing}. Full tooltip text:\n{text}"
        )

    def dismiss_tooltip(self) -> None:
        """Close Power BI tooltip via Escape + move pointer off the visual."""
        # These are alternative ways to dismiss the same tooltip. A control may
        # be hidden, so continue with the other actions and verify the result.
        cleanup_errors: list[PlaywrightError] = []

        def dismiss_action(action) -> None:
            try:
                action()
            except PlaywrightError as cleanup_error:
                if self.page.is_closed() is True:
                    handle_cleanup_error(
                        cleanup_error, "MainDashboardPage.dismiss_tooltip: cleanup for closed browser"
                    )
                cleanup_errors.append(cleanup_error)

        dismiss_action(lambda: self.dismiss_overlay(options=ESCAPE_OVERLAY))
        dismiss_action(lambda: self.clear_filters_btn.hover(force=True, timeout=3000))
        dismiss_action(lambda: self.page.mouse.move(8, 8, steps=6))
        dismiss_action(lambda: self.total_vehicles_kpi.hover(force=True, timeout=2000))
        deadline = time.monotonic() + min(5.0, self.timeout / 1000)
        while time.monotonic() < deadline:
            if not self._tooltip_is_visible():
                return
            dismiss_action(lambda: self.dismiss_overlay(options=ESCAPE_OVERLAY))
            time.sleep(0.15)
        if cleanup_errors and self._tooltip_is_visible():
            handle_cleanup_error(
                cleanup_errors[-1],
                "MainDashboardPage.dismiss_tooltip: cleanup failed for visible chart tooltip",
            )

    def _chart_visual_host(self, chart_key: str):
        """Visual host for header chrome — prefer exclusive host (not multi-chart parent)."""
        title = self._chart_title_locator(chart_key)
        other_titles = self._other_chart_titles(chart_key)
        host = find_visual_container(
            self.dashboard,
            options=VisualContainerOptions(
                selection="smallest",
                container_selector=ALL_VISUAL_CONTAINERS,
                container_anchor=title,
                visible_containers=False,
                min_width=80,
                min_height=80,
                box_timeout_ms=1000,
                prefer=lambda node: not (
                    other_titles and self._node_contains_any_title(node, other_titles)
                ),
                fallback_to_first=True,
                retry=True,
                context=lambda: f"MainDashboardPage._chart_visual_host: read for chart_key={redact_read_error(chart_key)}",
                missing="none",
            ),
            retry_page=self,
        )
        if host is None:
            return self.chart_section(chart_key)
        return host

    def _reveal_chart_header(self, chart_key: str) -> None:
        """Select + hover the top of the visual so Power BI shows header icons."""
        self.assert_chart_visible(chart_key)
        section = self.chart_section(chart_key)
        self.retry_with_backoff(
            lambda _retry_step: (section.scroll_into_view_if_needed(timeout=3000)),
            description=f"MainDashboardPage._reveal_chart_header: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        # Click once so the visual is active (headers often require selection).
        try:
            section.click(position={"x": 24, "y": 24}, force=True, timeout=3000)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage._reveal_chart_header: read for chart_key={redact_read_error(chart_key)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        box = self.retry_with_backoff(
            lambda _retry_step: (section.bounding_box(timeout=2000)),
            description=f"MainDashboardPage._reveal_chart_header: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        if box is not None:
            # Header icons render along the top edge of the visual.
            self.page.mouse.move(
                box["x"] + max(40.0, box["width"] * 0.35),
                box["y"] + 10,
                steps=6,
            )
        else:
            try:
                self._chart_title_locator(chart_key).hover(force=True, timeout=3000)
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"MainDashboardPage._reveal_chart_header: read for chart_key={redact_read_error(chart_key)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        time.sleep(0.45)

    def _control_label(self, node) -> str:
        return self.retry_with_backoff(
            lambda _retry_step: (" ".join(
                filter(
                    None,
                    [
                        node.get_attribute("aria-label"),
                        node.get_attribute("title"),
                        (node.inner_text() or "")[:120],
                    ],
                )
            ).strip()),
            description=f"MainDashboardPage._control_label: read for node={redact_read_error(node)}",
            retry_on=(PlaywrightError,),
        )

    def _is_drill_mode_toggle(self, label: str) -> bool:
        """True for the drill-mode button, which does not expand the hierarchy."""
        return bool(
            label
            and re.search(
                r"לחץ כדי להפעיל הסתעפות|Click to turn on Drill Down|הפעל מצב פירוט",
                label,
                re.I,
            )
        )

    def _ui_label_shows_child(self, ui_label: str, child_label: str) -> bool:
        """True when the rendered label is the child, not merely its parent prefix."""
        ui = (ui_label or "").replace(RLM, "")
        child = (child_label or "").replace(RLM, "")
        if not ui or not child:
            return False
        return ui == child or child in ui

    def _label_matches_expand_hierarchy(self, label: str) -> bool:
        """True only for forked-arrow הסתעפות — never single/double down-arrow."""
        if not label:
            return False
        if self._is_drill_mode_toggle(label):
            return False
        if self._NOT_EXPAND_HIERARCHY_PATTERN.search(label):
            # Allow only if the expand-all / הסתעפות phrase is also present.
            if not self._EXPAND_HIERARCHY_PATTERN.search(label):
                return False
            if re.search(r"Drill down|Go to the next level|עבור לרמה הבאה", label, re.I):
                if "הסתעפות" not in label and "Expand all" not in label:
                    return False
        return bool(self._EXPAND_HIERARCHY_PATTERN.search(label))

    def _header_action_button(self, chart_key: str, pattern: re.Pattern[str]):
        """Locate a visual-header action button for a chart (scoped, then global)."""
        if pattern is self._EXPAND_HIERARCHY_PATTERN:
            found = self._find_expand_hierarchy_button(chart_key)
            if found is not None:
                return found
            # Empty locator for callers that check is_visible → absent.
            return self.dashboard.locator("button[data-vc-expand-missing='1']")

        self._reveal_chart_header(chart_key)
        host = self._chart_visual_host(chart_key)

        def _accept(node) -> bool:
            return bool(pattern.search(self._control_label(node) or ""))

        scoped = host.get_by_role("button", name=pattern)
        def _read_attempt_E554(_retry_step):
            nonlocal i
            for i in range(min(scoped.count(), 8)):
                return ("return", (scoped.nth(i)))
        _read_signal_E554 = self.retry_with_backoff(_read_attempt_E554, description=f"MainDashboardPage._header_action_button: read for chart_key={redact_read_error(chart_key)}", retry_on=(PlaywrightError,))
        if _read_signal_E554 is not None:
            return _read_signal_E554[1]

        global_btn = self.dashboard.get_by_role("button", name=pattern)
        def _read_attempt_E555(_retry_step):
            nonlocal i, node
            for i in range(min(global_btn.count(), 12)):
                node = global_btn.nth(i)
                if _accept(node):
                    return ("return", (node))
            if global_btn.count() > 0:
                return ("return", (global_btn.first))
        _read_signal_E555 = self.retry_with_backoff(_read_attempt_E555, description=f"MainDashboardPage._header_action_button: read for chart_key={redact_read_error(chart_key)}", retry_on=(PlaywrightError,))
        if _read_signal_E555 is not None:
            return _read_signal_E555[1]

        attr_candidates = host.locator("button, [role='button'], .visual-header-item")
        total = self.retry_with_backoff(
            lambda _retry_step: (attr_candidates.count()),
            description=f"MainDashboardPage._header_action_button: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        for i in range(total):
            node = attr_candidates.nth(i)
            if _accept(node):
                return node

        dashboard_items = self.dashboard.locator(
            "button, [role='button'], .visual-header-item"
        )
        total = self.retry_with_backoff(
            lambda _retry_step: (min(dashboard_items.count(), 80)),
            description=f"MainDashboardPage._header_action_button: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        host_box = None
        host_box = self.retry_with_backoff(
            lambda _retry_step: (host.bounding_box(timeout=1000)),
            description=f"MainDashboardPage._header_action_button: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        for i in range(total):
            node = dashboard_items.nth(i)
            if not _accept(node):
                continue
            if host_box is None:
                return node
            box = self.retry_with_backoff(
                lambda _retry_step: (node.bounding_box(timeout=500)),
                description=f"MainDashboardPage._header_action_button: read for chart_key={redact_read_error(chart_key)}",
                retry_on=(PlaywrightError,),
            )
            if box is None:
                continue
            cx = box["x"] + box["width"] / 2
            cy = box["y"] + box["height"] / 2
            if (
                host_box["x"] - 40 <= cx <= host_box["x"] + host_box["width"] + 40
                and host_box["y"] - 60 <= cy <= host_box["y"] + host_box["height"] + 40
            ):
                return node
        return global_btn.first

    def _find_expand_hierarchy_button(self, chart_key: str):
        """
        Find forked-arrow הסתעפות (Expand all down one level).

        Power BI often exposes English ``title`` / class ``expandAll``, not Hebrew name.
        Returns a locator node or None (never a random unmatched button).
        """
        self._reveal_chart_header(chart_key)
        host = self._chart_visual_host(chart_key)
        section = self.chart_section(chart_key)
        roots = (host, section, self.dashboard)

        css_selectors = (
            "[title*='Expand all down one level']",
            "[aria-label*='Expand all down one level']",
            "[title*='Expand all down']",
            "[aria-label*='Expand all down']",
            "[title*='הסתעפות']",
            "[aria-label*='הסתעפות']",
            "[title*='הרחב הכל']",
            "[aria-label*='הרחב הכל']",
            "[class*='inline-drill']",
            "[class*='expandAll']",
            "[class*='ExpandAll']",
            "button.expandAll",
            ".expandAll",
        )
        for root in roots:
            for sel in css_selectors:
                loc = root.locator(sel)
                total = self.retry_with_backoff(
                    lambda _retry_step: (min(loc.count(), 8)),
                    description=f"MainDashboardPage._find_expand_hierarchy_button: read for chart_key={redact_read_error(chart_key)}",
                    retry_on=(PlaywrightError,),
                )
                for i in range(total):
                    node = loc.nth(i)
                    if self.retry_with_backoff(lambda _retry_step: (not node.is_visible(timeout=800)), description=f"MainDashboardPage._find_expand_hierarchy_button: read for chart_key={redact_read_error(chart_key)}", retry_on=(PlaywrightError,)):
                        continue
                    label = self._control_label(node)
                    if label and re.search(
                        r"^\s*Drill down\s*$|Go to the next level|כינוס",
                        label,
                        re.I,
                    ):
                        continue
                    if self._is_drill_mode_toggle(label):
                        continue
                    if label and not self._label_matches_expand_hierarchy(label):
                        # class/title selector already targeted expandAll — accept.
                        if "expandall" not in (node.get_attribute("class") or "").lower():
                            if "Expand all" not in label and "הרחב הכל" not in label:
                                continue
                    return node

        # Near-chart header buttons by title/label scan.
        host_box = self.retry_with_backoff(
            lambda _retry_step: (host.bounding_box(timeout=1000)),
            description=f"MainDashboardPage._find_expand_hierarchy_button: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        header_btns = self.dashboard.locator(
            ".visual-header button, .visual-header-item button, "
            ".visual-header-item, [class*='visual-header'] button, "
            "button[class*='menu'], button[class*='Menu'], "
            "button.drillDownLevelGrouped, [aria-label*='הרחב הכל']"
        )
        total = self.retry_with_backoff(
            lambda _retry_step: (min(header_btns.count(), 60)),
            description=f"MainDashboardPage._find_expand_hierarchy_button: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        near: list = []
        for i in range(total):
            node = header_btns.nth(i)
            if False:  # Keep callback assignments local to the enclosing function.
                box = None
            def _read_attempt_E564(_retry_step):
                nonlocal box
                if not node.is_visible(timeout=300):
                    return ("continue", None)
                box = node.bounding_box(timeout=300)
            _read_signal_E564 = self.retry_with_backoff(_read_attempt_E564, description=f"MainDashboardPage._find_expand_hierarchy_button: read for chart_key={redact_read_error(chart_key)}", retry_on=(PlaywrightError,))
            if _read_signal_E564 is not None:
                if _read_signal_E564[0] == 'continue':
                    continue
            if box is None:
                continue
            if host_box is not None:
                cx = box["x"] + box["width"] / 2
                cy = box["y"] + box["height"] / 2
                if not (
                    host_box["x"] - 20 <= cx <= host_box["x"] + host_box["width"] + 20
                    and host_box["y"] - 50 <= cy <= host_box["y"] + 80
                ):
                    continue
            label = self._control_label(node)
            if self._is_drill_mode_toggle(label):
                continue
            if self._label_matches_expand_hierarchy(label):
                return node
            near.append((node, label, box))

        # Positional fallback: among top-of-visual header icons, expand-all is
        # usually the 4th drill control (after up / down / next-level).
        if len(near) >= 4:
            candidate = near[3][0]
            label = near[3][1]
            if self._is_drill_mode_toggle(label):
                return None
            if not re.search(r"Drill up|כינוס|Focus|Filter|מסנן", label or "", re.I):
                return candidate
        return None

    def _is_header_button_enabled(self, button, *, strict: bool = True) -> bool:
        """
        Whether a header control looks usable.

        For הסתעפות (``strict=False``): Power BI often sets ``aria-disabled``
        even when the forked icon still works after selecting a bar — so we only
        require visibility. Real usability is verified by whether labels change.
        """
        if self.retry_with_backoff(lambda _retry_step: (not button.is_visible()), description=f"MainDashboardPage._is_header_button_enabled: read for button={redact_read_error(button)}, strict={redact_read_error(strict)}", retry_on=(PlaywrightError,)):
            return False
        if not strict:
            return True
        def _read_attempt_E566(_retry_step):
            aria_disabled = (button.get_attribute("aria-disabled") or "").lower()
            if aria_disabled in ("true", "1"):
                return ("return", (False))
        _read_signal_E566 = self.retry_with_backoff(_read_attempt_E566, description=f"MainDashboardPage._is_header_button_enabled: read for button={redact_read_error(button)}, strict={redact_read_error(strict)}", retry_on=(PlaywrightError,))
        if _read_signal_E566 is not None:
            return _read_signal_E566[1]
        def _read_attempt_E567(_retry_step):
            disabled = button.get_attribute("disabled")
            if disabled is not None:
                return ("return", (False))
        _read_signal_E567 = self.retry_with_backoff(_read_attempt_E567, description=f"MainDashboardPage._is_header_button_enabled: read for button={redact_read_error(button)}, strict={redact_read_error(strict)}", retry_on=(PlaywrightError,))
        if _read_signal_E567 is not None:
            return _read_signal_E567[1]
        def _read_attempt_E568(_retry_step):
            cls = (button.get_attribute("class") or "").lower()
            # Avoid false positives from long class strings; require token-ish match.
            if re.search(r"(^|[\s_-])disabled($|[\s_-])", cls):
                return ("return", (False))
        _read_signal_E568 = self.retry_with_backoff(_read_attempt_E568, description=f"MainDashboardPage._is_header_button_enabled: read for button={redact_read_error(button)}, strict={redact_read_error(strict)}", retry_on=(PlaywrightError,))
        if _read_signal_E568 is not None:
            return _read_signal_E568[1]
        return True

    def _drilldown_action_locators(self):
        """Tooltip/overlay הסתעפות text — forked action, not Drill-down arrow."""
        pattern = self._EXPAND_HIERARCHY_PATTERN
        return (
            self.dashboard.get_by_role("button", name=pattern),
            self.dashboard.get_by_text(re.compile(r"הסתעפות"), exact=False),
            self.dashboard.locator(
                "[aria-label*='הסתעפות'], [title*='הסתעפות'], "
                "[aria-label*='Expand all down'], [title*='Expand all down']"
            ),
        )

    def _node_center_inside(self, node, host) -> bool:
        """True when the node center sits inside the host box."""
        try:
            box = node.bounding_box(timeout=500)
            host_box = host.bounding_box(timeout=500)
        except (PlaywrightError, ValueError, TypeError, KeyError):
            return False
        if box is None or host_box is None:
            return False
        cx = box["x"] + box["width"] / 2
        cy = box["y"] + box["height"] / 2
        return (
            host_box["x"] <= cx <= host_box["x"] + host_box["width"]
            and host_box["y"] <= cy <= host_box["y"] + host_box["height"]
        )

    def _drilldown_action_on_other_chart(self, node, chart_key: str) -> bool:
        """True when this הסתעפות control belongs to a different chart."""
        for other_key in self._CHART_TITLES:
            if other_key == chart_key:
                continue
            try:
                section = self.chart_section(other_key)
            except (PlaywrightError, ReadError, LoadTimeoutError, AssertionError, ValueError):
                continue
            if self._node_center_inside(node, section):
                return True
        return False

    def _find_visible_drilldown_action(self, chart_key: str | None = None):
        """Return visible forked-arrow / הסתעפות control, never plain Drill down.

        When ``chart_key`` is set, skip header controls that belong to another chart.
        """
        for group in self._drilldown_action_locators():
            total = self.retry_with_backoff(
                lambda _retry_step: (min(group.count(), 12)),
                description='MainDashboardPage._find_visible_drilldown_action: read for group',
                retry_on=(PlaywrightError,),
            )
            for i in range(total):
                node = group.nth(i)
                if self.retry_with_backoff(lambda _retry_step: (not node.is_visible()), description='MainDashboardPage._find_visible_drilldown_action: read for node', retry_on=(PlaywrightError,)):
                    continue
                if chart_key and self._drilldown_action_on_other_chart(node, chart_key):
                    continue
                label = self._control_label(node)
                if self._label_matches_expand_hierarchy(label):
                    return node
                # Plain visible text node "הסתעפות" (tooltip row) has little aria-label.
                text = self.retry_with_backoff(
                    lambda _retry_step: ((node.inner_text() or "").strip()),
                    description='MainDashboardPage._find_visible_drilldown_action: read for node',
                    retry_on=(PlaywrightError,),
                )
                if self._label_matches_expand_hierarchy(text) or text == "הסתעפות":
                    return node
        return None

    def _tooltip_has_drilldown_action(self) -> bool:
        """True when forked הסתעפות is available (header or tooltip)."""
        return self._find_visible_drilldown_action() is not None

    def _click_tooltip_drilldown_action(self, chart_key: str | None = None) -> bool:
        action = self._find_visible_drilldown_action(chart_key)
        if action is None:
            return False
        try:
            action.click(force=True)
            return True
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage._click_tooltip_drilldown_action: read for action: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def _optional_segment_hover(
        self, chart_key: str, segment_label: str, expected_value: int | None = None
    ) -> bool:
        """Hover a segment as a preparatory step; False when no matching tooltip appears.

        The caller still reads the hierarchy control and fails if that read fails.
        Other read failures and a closed page still raise.
        """
        try:
            self.hover_chart_segment(chart_key, segment_label, expected_value=expected_value)
        except LoadTimeoutError as exc:
            if self.page.is_closed() or not exc.description.startswith("chart tooltip for segment"):
                raise
            return False
        return True

    def _focus_hierarchy_segment(
        self, chart_key: str, segment_label: str, expected_value: int | None, settle_s: float
    ) -> None:
        """Optionally focus a segment before using the hierarchy controls."""
        if self._optional_segment_hover(chart_key, segment_label, expected_value):
            self.dismiss_tooltip()
        target = self._segment_label_target(chart_key, segment_label)
        if self._try_scan_action(target.click, 3000, force=True):
            time.sleep(settle_s)

    def probe_expand_hierarchy(
        self,
        chart_key: str,
        *,
        segment_label: str | None = None,
        expected_value: int | None = None,
    ) -> str:
        """
        Probe forked-arrow הסתעפות on the chart header.

        Returns:
            ``"enabled"`` — control visible (try clicking; ignore flaky aria-disabled)
            ``"absent"`` — control not found
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")

        # Selecting a bar often "unlocks" hierarchy actions in Power BI.
        if segment_label:
            try:
                self._focus_hierarchy_segment(chart_key, segment_label, expected_value, 0.25)
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"MainDashboardPage.probe_expand_hierarchy: read for chart_key={redact_read_error(chart_key)}, segment_label={redact_read_error(segment_label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

        button = self._find_expand_hierarchy_button(chart_key)
        if button is None:
            return "absent"
        if self.retry_with_backoff(lambda _retry_step: (not button.is_visible(timeout=1500)), description=f"MainDashboardPage.probe_expand_hierarchy: read for chart_key={redact_read_error(chart_key)}, segment_label={redact_read_error(segment_label)}", retry_on=(PlaywrightError,)):
            return "absent"
        # Do not report "disabled" from aria — it is unreliable for this control.
        return "enabled"

    def _try_click_header_expand(self, chart_key: str) -> bool:
        """Click forked-arrow header הסתעפות (not single/double down arrows)."""
        button = self._find_expand_hierarchy_button(chart_key)
        if button is None or not self._is_header_button_enabled(button, strict=False):
            return False
        try:
            button.click(force=True)
            return True
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage._try_click_header_expand: read for chart_key={redact_read_error(chart_key)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

    def assert_expand_hierarchy_visible(
        self,
        chart_key: str,
        *,
        segment_label: str | None = None,
        expected_value: int | None = None,
    ) -> str:
        """
        Return expand state: enabled / disabled / absent.

        Does not fail when הסתעפות is missing or disabled — callers should skip.
        Optional tooltip probe only when header is absent and segment_label is set.
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")

        state = self.probe_expand_hierarchy(chart_key)
        if state == "enabled":
            return state
        if state == "disabled":
            return state

        # Header absent — optional tooltip הסתעפות still counts as enabled.
        if segment_label:
            try:
                bars = self._count_interactive_bars(self.chart_section(chart_key))
                if bars >= 1:
                    self.hover_chart_segment(
                        chart_key, segment_label, expected_value=expected_value
                    )
                    deadline = time.monotonic() + 2.0
                    while time.monotonic() < deadline:
                        if self._tooltip_has_drilldown_action():
                            return "enabled"
                        time.sleep(0.15)
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"MainDashboardPage.assert_expand_hierarchy_visible: read for chart_key={redact_read_error(chart_key)}, segment_label={redact_read_error(segment_label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
            finally:
                try:
                    self.dismiss_tooltip()
                except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                    handle_cleanup_error(cleanup_error, f"MainDashboardPage.assert_expand_hierarchy_visible: cleanup for chart_key={redact_read_error(chart_key)}, segment_label={redact_read_error(segment_label)}")
        return "absent"

    def expand_chart_hierarchy(
        self,
        chart_key: str,
        *,
        segment_label: str | None = None,
        expected_value: int | None = None,
        expected_child_labels: list[str] | None = None,
    ) -> list[str]:
        """
        Expand via forked-arrow הסתעפות — header first, then tooltip fallback.

        Flow: focus segment (optional) → click header branching icon →
        wait until labels change / expected children appear.
        If the header control is missing or ineffective and ``segment_label``
        is set, try tooltip ``הסתעפות``.

        Raises ``ExpandHierarchyUnavailable`` when the control is absent,
        disabled, or the click has no effect (callers should pytest.skip).
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")

        state = self.probe_expand_hierarchy(
            chart_key,
            segment_label=segment_label,
            expected_value=expected_value,
        )
        before = self.get_chart_segment_labels(chart_key)

        # Focus the datapoint so Power BI applies hierarchy on this visual.
        if segment_label:
            try:
                self._focus_hierarchy_segment(chart_key, segment_label, expected_value, 0.3)
            except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                if isinstance(read_error, (ReadError, LoadTimeoutError)):
                    raise
                raise ReadError(f"MainDashboardPage.expand_chart_hierarchy: read for chart_key={redact_read_error(chart_key)}, segment_label={redact_read_error(segment_label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

        if state == "enabled" and self._try_click_header_expand(chart_key):
            after = self.wait_for_chart_labels_change(
                chart_key,
                before,
                required=False,
                expected_labels=expected_child_labels,
            )
            if expected_child_labels:
                kids = {label.replace(RLM, "") for label in expected_child_labels}
                ui = {label.replace(RLM, "") for label in after}
                if any(
                    self._ui_label_shows_child(label, kid)
                    for kid in kids
                    for label in ui
                ):
                    return after
            if set(after) != set(before):
                return after

        # Tooltip הסתעפות — primary UX when header icon is flaky/absent.
        if segment_label:
            try:
                return self.expand_via_tooltip_drilldown(
                    chart_key,
                    segment_label,
                    expected_value=expected_value,
                )
            except (ExpandHierarchyUnavailable, ReadError, LoadTimeoutError):
                raise
            except AssertionError as exc:
                raise ReadError(
                    f"MainDashboardPage.expand_chart_hierarchy: expand failed for chart {chart_key!r}: "
                    f"{type(exc).__name__}: {redact_read_error(exc)}"
                ) from exc

        if state == "absent":
            raise ExpandHierarchyUnavailable(chart_key, "control absent")
        if state == "disabled":
            raise ExpandHierarchyUnavailable(chart_key, "control disabled")
        raise ExpandHierarchyUnavailable(
            chart_key,
            f"click had no effect (labels still {before})",
        )

    def _find_visible_collapse_action(self):
        """Return visible כינוס control (tooltip/overlay), opposite of הסתעפות."""
        pattern = re.compile(r"כינוס")
        groups = (
            self.dashboard.get_by_role("button", name=pattern),
            self.dashboard.get_by_text(pattern, exact=False),
            self.dashboard.locator("[aria-label*='כינוס'], [title*='כינוס']"),
        )
        for group in groups:
            total = self.retry_with_backoff(
                lambda _retry_step: (min(group.count(), 12)),
                description='MainDashboardPage._find_visible_collapse_action: read for group',
                retry_on=(PlaywrightError,),
            )
            for i in range(total):
                node = group.nth(i)
                if self.retry_with_backoff(lambda _retry_step: (node.is_visible()), description='MainDashboardPage._find_visible_collapse_action: read for node', retry_on=(PlaywrightError,)):
                    return node
        return None

    def drill_up_chart(self, chart_key: str) -> list[str]:
        """
        Collapse one hierarchy level (opposite of הסתעפות).

        Tries header Drill-up / כינוס first, then tooltip כינוס.
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")

        before = self.get_chart_segment_labels(chart_key)

        button = self._header_action_button(chart_key, self._DRILL_UP_PATTERN)
        try:
            if button.is_visible(timeout=2000) and self._is_header_button_enabled(button):
                button.click(force=True)
                self.wait_for_chart_labels_change(chart_key, before, required=True)
                return self.get_chart_segment_labels(chart_key)
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage.drill_up_chart: read for chart_key={redact_read_error(chart_key)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

        # Tooltip path: כינוס is the reverse of הסתעפות.
        action = self._find_visible_collapse_action()
        missed: list[str] = []
        if action is None:
            # Hover a current segment so the tooltip exposes כינוס.
            labels = before or self.get_chart_segment_labels(chart_key)
            for label in labels[:3]:
                try:
                    if not self._optional_segment_hover(chart_key, label):
                        missed.append(label)
                        continue
                    deadline = time.monotonic() + 2.0
                    while time.monotonic() < deadline:
                        action = self._find_visible_collapse_action()
                        if action is not None:
                            break
                        time.sleep(0.15)
                    if action is not None:
                        break
                except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
                    if isinstance(read_error, (ReadError, LoadTimeoutError)):
                        raise
                    raise ReadError(f"MainDashboardPage.drill_up_chart: read for chart_key={redact_read_error(chart_key)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        if action is None and missed:
            raise ReadError(
                f"MainDashboardPage.drill_up_chart: hover failed for chart {chart_key!r} segments {missed!r}"
            )
        if action is None:
            raise AssertionError(
                f"כינוס / Drill-up not available on chart '{chart_key}' "
                "(already at top level, or control missing)"
            )
        action.click(force=True)
        self.wait_for_chart_labels_change(chart_key, before, required=True)
        return self.get_chart_segment_labels(chart_key)

    def reset_chart_hierarchy(self, chart_key: str, *, max_levels: int = 4) -> None:
        """Drill up via header while enabled; no-op when control is absent."""
        self.assert_chart_visible(chart_key)
        for _ in range(max_levels):
            button = self._header_action_button(chart_key, self._DRILL_UP_PATTERN)
            try:
                visible = button.is_visible(timeout=800)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"MainDashboardPage.reset_chart_hierarchy: cleanup for chart_key={redact_read_error(chart_key)}")
                visible = False
            if not visible or not self._is_header_button_enabled(button):
                return
            before = self.get_chart_segment_labels(chart_key)
            try:
                button.click(force=True)
            except (PlaywrightError, ReadError, LoadTimeoutError) as cleanup_error:
                handle_cleanup_error(cleanup_error, f"MainDashboardPage.reset_chart_hierarchy: cleanup for chart_key={redact_read_error(chart_key)}")
                return
            self.wait_for_chart_labels_change(chart_key, before, required=False)

    def read_chart_segments(self, chart_key: str) -> dict[str, int]:
        """Read one chart's category labels and counts from Show as a table.

        Hierarchy polling keeps using the canvas label list. This method is
        the extraction path for golden counts.
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")
        self.assert_chart_visible(chart_key)
        self.dismiss_tooltip()
        rows = VisualTable(
            self.page, self.dashboard, timeout_ms=self.timeout, retry_page=self
        ).read_rows(self.chart_section(chart_key), name=chart_key)
        return rows_to_label_values(rows, skip_labels=('סה"כ',))

    def get_chart_segment_labels(self, chart_key: str) -> list[str]:
        """Collect category / segment labels currently rendered on a chart."""
        section = self.chart_section(chart_key)
        self.retry_with_backoff(
            lambda _retry_step: (section.locator("svg text, .legend text").first.wait_for(state="visible", timeout=4000)),
            description=f"MainDashboardPage.get_chart_segment_labels: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        labels: list[str] = []
        seen: set[str] = set()

        def _add_candidate(text: str) -> None:
            if not text or text in seen:
                return
            # Skip pure numbers / measure chrome / pie data labels like "3 (50.0%)".
            if re.fullmatch(r"-?\d[\d,.]*%?", text):
                return
            if re.fullmatch(r"-?\d[\d,.]*\s*\(\s*\d+([.,]\d+)?\s*%\s*\)", text):
                return
            if text.lower() in {"null", "(blank)", "blank"}:
                return
            # Prefer short category labels; drop noisy concatenated junk.
            if len(text) > 80:
                return
            seen.add(text)
            labels.append(text)

        def _add(raw: str | None) -> None:
            text = (raw or "").strip().replace(RLM, "")
            if not text:
                return
            # Power BI sometimes concatenates the same tick twice: מחוז דןמחוז דן
            if len(text) >= 4 and len(text) % 2 == 0:
                half = len(text) // 2
                if text[:half] == text[half:]:
                    text = text[:half]
            # Pie/segment titles often read "name 3 (50%)" or "name 3". Expose the
            # bare category name as well so it can fold to a golden key, while the
            # measure/percent chrome is still dropped by _add_candidate below.
            name_only = re.sub(
                r"\s+-?\d[\d,.]*\s*(?:\(\s*\d+(?:[.,]\d+)?\s*%\s*\))?$", "", text
            ).strip()
            _add_candidate(text)
            if name_only and name_only != text:
                _add_candidate(name_only)

        # SVG <title> often holds clean names — but pie charts put "3 (50%)"
        # there, so always also harvest axis / legend text nodes.
        titles = self.chart_svg_titles(section)
        title_count = self.retry_with_backoff(
            lambda _retry_step: (titles.count()),
            description=f"MainDashboardPage.get_chart_segment_labels: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        for i in range(title_count):
            self.retry_with_backoff(
                lambda _retry_step: (_add(titles.nth(i).text_content())),
                description=f"MainDashboardPage.get_chart_segment_labels: read for chart_key={redact_read_error(chart_key)}",
                retry_on=(PlaywrightError,),
            )

        texts = section.locator(
            "svg text, .axis text, [class*='tick'] text, "
            "[class*='category'] text, [class*='legend'] text, "
            "[class*='Legend'] text, .legend text"
        )
        text_count = self.retry_with_backoff(
            lambda _retry_step: (min(texts.count(), 60)),
            description=f"MainDashboardPage.get_chart_segment_labels: read for chart_key={redact_read_error(chart_key)}",
            retry_on=(PlaywrightError,),
        )
        for i in range(text_count):
            self.retry_with_backoff(
                lambda _retry_step: (_add(texts.nth(i).text_content())),
                description=f"MainDashboardPage.get_chart_segment_labels: read for chart_key={redact_read_error(chart_key)}",
                retry_on=(PlaywrightError,),
            )

        return labels

    def wait_for_chart_labels_change(
        self,
        chart_key: str,
        previous_labels: list[str],
        *,
        required: bool = True,
        timeout_ms: int | None = None,
        expected_labels: list[str] | None = None,
    ) -> list[str]:
        """Poll until labels change, or until an expected child label appears."""
        budget = (timeout_ms if timeout_ms is not None else self.timeout) / 1000
        deadline = time.monotonic() + budget
        prev = set(previous_labels)
        current = previous_labels
        expected = [
            label.replace(RLM, "") for label in (expected_labels or []) if label
        ]
        while time.monotonic() < deadline:
            current = self.get_chart_segment_labels(chart_key)
            ui = {label.replace(RLM, "") for label in current}
            if expected and any(
                self._ui_label_shows_child(label, exp)
                for exp in expected
                for label in ui
            ):
                return current
            if set(current) != prev:
                return current
            time.sleep(0.2)
        if required:
            raise AssertionError(
                f"Chart '{chart_key}' labels did not change after hierarchy action. "
                f"Still: {previous_labels}"
            )
        return current

    def expand_via_tooltip_drilldown(
        self,
        chart_key: str,
        segment_label: str,
        *,
        expected_value: int | None = None,
    ) -> list[str]:
        """
        Hover the segment with the same path as tooltip tests, then click הסתעפות.

        ``הסתעפות`` is searched in the whole report iframe — Power BI often renders
        it as a tooltip sibling action, not inside the value tooltip node.

        Raises ``ExpandHierarchyUnavailable`` when the action is missing or the
        visual does not change (callers should pytest.skip).
        """
        if chart_key not in self._CHART_TITLES:
            raise ValueError(f"Unknown chart key: {chart_key}")

        before = self.get_chart_segment_labels(chart_key)
        bars = self._count_interactive_bars(self.chart_section(chart_key))
        if bars < 1:
            raise ExpandHierarchyUnavailable(
                chart_key, "chart_section has no bars — wrong host"
            )

        try:
            last_tooltip = self.hover_chart_segment(
                chart_key, segment_label, expected_value=expected_value
            )
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage.expand_via_tooltip_drilldown: read for chart_key={redact_read_error(chart_key)}, segment_label={redact_read_error(segment_label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

        normalized = last_tooltip.replace(RLM, "")
        if segment_label.replace(RLM, "") not in normalized:
            if expected_value is None or str(expected_value) not in normalized.replace(",", ""):
                raise ExpandHierarchyUnavailable(
                    chart_key,
                    f"hover did not land on '{segment_label}'. Tooltip:\n{last_tooltip!r}",
                )

        try:
            self.dashboard.get_by_text("הסתעפות", exact=False).first.wait_for(
                state="visible", timeout=4000
            )
        except (PlaywrightError, AssertionError):
            pass
        last_tooltip = self._read_visible_tooltip_text() or last_tooltip
        if self._click_tooltip_drilldown_action(chart_key):
            after = self.wait_for_chart_labels_change(
                chart_key, before, required=False
            )
            if set(after) != set(before):
                return after
            raise ExpandHierarchyUnavailable(
                chart_key,
                f"tooltip הסתעפות click had no effect (labels still {before})",
            )

        # Fallback: right-click the segment label target for Power BI context drill.
        try:
            target = self._segment_label_target(chart_key, segment_label)
            target.click(button="right", force=True, timeout=3000)
            try:
                self.dashboard.get_by_text("הסתעפות", exact=True).first.wait_for(
                    state="visible", timeout=2000
                )
            except (PlaywrightError, AssertionError):
                pass
            if self._click_tooltip_drilldown_action(chart_key):
                after = self.wait_for_chart_labels_change(
                    chart_key, before, required=False
                )
                if set(after) != set(before):
                    return after
        except (PlaywrightError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"MainDashboardPage.expand_via_tooltip_drilldown: read for chart_key={redact_read_error(chart_key)}, segment_label={redact_read_error(segment_label)}: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error

        raise ExpandHierarchyUnavailable(
            chart_key,
            f"הסתעפות not found after hovering '{segment_label}'. "
            f"Tooltip was:\n{last_tooltip!r}",
        )
