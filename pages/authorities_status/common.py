"""Shared Authorities Status report behavior."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect
from config.settings import settings
from core.portal.page import ReportShell
from playwright.sync_api import Error as PlaywrightError
from core.errors import LoadTimeoutError, ReadError, redact_read_error
from core.components.visual import (
    EXACT_VISUAL_ANCESTOR,
    VisualContainerOptions,
    find_visual_container,
)
from pages.authorities_status.helpers import (
    ABSORB_EXPORT_BUCKET_JS,
    ACTIVE_PAGE_CAPTION_JS,
    BACK_CONTROL_SCRIPT_JS,
    BUMP_SCROLL_TOP_JS,
    CAPTION_COLUMN_MEASURE_JS,
    CHECKED_SLICER_LABELS_JS,
    CLEAR_BLOCK_FILTER_JS,
    DATE_CELL,
    DONUT_MEASURE_BLOB_2_JS,
    DONUT_MEASURE_BLOB_JS,
    FILTER_ROLES,
    HEADER_DATES_JS,
    HEBREW,
    OPEN_SHOW_AS_TABLE_2_JS,
    OPEN_SHOW_AS_TABLE_JS,
    PIVOT_MATRIX_JS,
    READ_PIVOT_ROWS_JS,
    SANDBOX_CHIP_JS,
    SANDBOX_OPTION_COUNT_JS,
    SANDBOX_PICK_NOW_JS,
    SANDBOX_SELECTED_TOKENS_JS,
    SANDBOX_TOKENS_JS,
    SCROLL_DATE_LIST_JS,
    SELECT_TITLED_CHECKBOX_JS,
    SKIP_CELL,
    TOKENS_NEAR_LABEL_JS,
    VALUE_FOR_FILTER_LABEL_2_JS,
    VALUE_FOR_FILTER_LABEL_3_JS,
    VALUE_FOR_FILTER_LABEL_JS,
    VisualNotFoundError,
    WAIT_FOR_DATE_ROWS_JS,
    canon_date,
    fold_quotes,
    load_script,
    measure_text,
    plain,
    quote_spellings,
    summary_mapping,
)
from pages.authorities_status.date_filter import AuthoritiesDateFilter
from pages.authorities_status.sandbox_filter import AuthoritiesSandboxFilter
from pages.authorities_status.navigation import AuthoritiesNavigation
from pages.authorities_status.show_as_table import AuthoritiesShowAsTable
from pages.authorities_status.export_grid import AuthoritiesExportGrid
from pages.authorities_status.block_filters import AuthoritiesBlockFilters
from pages.authorities_status.metrics import AuthoritiesMetrics
from pages.authorities_status.tables import AuthoritiesTables


class AuthoritiesStatusCommon(
    AuthoritiesDateFilter,
    AuthoritiesSandboxFilter,
    AuthoritiesNavigation,
    AuthoritiesShowAsTable,
    AuthoritiesExportGrid,
    AuthoritiesBlockFilters,
    AuthoritiesMetrics,
    AuthoritiesTables,
    ReportShell,
):
    DASHBOARD_SEARCH_TERM = "הערכת מצב רשויות"

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.PORTAL_CATALOG_URL    
        self._screen_2_title = ""
        self._screen_3_title = ""
        self._block_title = ""
        self._block_export_cache: list[dict] | None = None
        self._last_nav_match = ""
        self._screen_1_selected: dict[str, list[str]] = {}

    def _report_ready_locator(self):
        return self._iframe_phrase_locator(self.DASHBOARD_SEARCH_TERM)

    def _block_page_name(self) -> str:
        """Trailing segment of the title passed to ``open_screen_by_title``."""
        title = self._block_title or ""
        if " - " in title:
            return title.rsplit(" - ", 1)[-1].strip()
        return title

    def _active_page_caption(self) -> str:
        """Current report page name, not a rail copy of the golden title.

        A selected navigation control wins. Otherwise a short text node in
        the top header band counts when it equals the opened block title.
        ``_block_ready_locator`` is not this caption.
        """
        title = fold_quotes(self._block_title or "")
        if not title:
            return ""
        found = self.retry_with_backoff(
            lambda _retry_step: (self._report_content_frame().evaluate(ACTIVE_PAGE_CAPTION_JS, title)),
            description='AuthoritiesStatusPage._active_page_caption: read for self._report_content_frame()',
            retry_on=(PlaywrightError,),
        )
        return plain(found or "")

    def _task_slicer_host(self, role_name: str) -> Locator | None:
        """Visual for the task list.

        The painted heading is the tail of the YAML name. The goals bookmark
        uses a different heading and must not match.
        """
        host = self._filter_host(role_name)
        if host is not None:
            return host
        words = role_name.split()
        if "מתוך" not in words:
            return None
        tail = " ".join(words[words.index("מתוך") :])
        node = self._visible_text(tail)
        if node is None:
            return None
        climbed = find_visual_container(None, anchor=node, options=VisualContainerOptions(ancestor_paths=(EXACT_VISUAL_ANCESTOR,), missing='none', retry=True, context=lambda: f'AuthoritiesStatusPage._task_slicer_host: read for role_name={redact_read_error(role_name)}'), retry_page=self)
        if climbed is not None:
            return climbed
        return node

    def _expect_task_row(self, role_name: str, value: str) -> None:
        """Wait until the task slicer shows a row for this golden label."""
        host = self._task_slicer_host(role_name)
        if host is None:
            raise AssertionError(f"Slicer {role_name!r} was not visible")
        probe = value if len(value) <= 12 else value[:12]
        row = host.locator("[class*='slicerItem'], [role='checkbox']").filter(
            has_text=probe
        )
        expect(row.first).to_be_visible(timeout=self.timeout)

    def _block_ready_locator(self) -> Locator:
        """Exact page-name text for the block that was just opened."""
        frame = self._report_frame()
        locator: Locator | None = None
        names: list[str] = []
        for raw in (self._block_page_name(), self._last_nav_match):
            for name in quote_spellings(raw):
                if name and name not in names:
                    names.append(name)
        for name in names:
            piece = frame.get_by_role("document", name=name).or_(
                frame.get_by_text(name, exact=True)
            )
            locator = piece if locator is None else locator.or_(piece)
        if locator is None:
            return frame.get_by_text("\u0000", exact=True)
        return locator

    def _block_settle(self, kind: str = "after_select", **_kwargs) -> bool:
        """Hide a visible spinner, then require the opened page name.

        Returning false lets ``Slicer.select`` confirm the combobox label.
        """
        if kind != "after_select":
            return False
        self.wait_for_block_idle()
        return False

    def wait_for_block_idle(self) -> None:
        """Wait until a visible spinner is gone and the opened title is visible."""
        frame = self._report_frame()
        spinner = frame.locator("[class*='spinner'], [aria-busy='true']").filter(
            visible=True
        )
        # Optional UI: Block spinner may be absent; only absence is tolerable, while a stuck spinner must fail.
        # The report may finish loading before this check; a zero count confirms absence.
        try:
            if spinner.count() > 0:
                expect(spinner.first).to_be_hidden(timeout=self.timeout)
        except (PlaywrightError, AssertionError, ValueError, TypeError, KeyError) as read_error:
            if isinstance(read_error, (ReadError, LoadTimeoutError)):
                raise
            raise ReadError(f"AuthoritiesStatusPage.wait_for_block_idle: read for spinner: {type(read_error).__name__}: {redact_read_error(read_error)}") from read_error
        expect(self._block_ready_locator().first).to_be_visible(timeout=self.timeout)

    def open_screen_by_title(self, title: str) -> None:
        """Open the page named by ``title``. Do not assert the title as data."""
        self._block_title = title
        self._block_export_cache = None
        if self._compact_back_box() is not None:
            self._back_to_report(title)
        labels = self._page_nav_labels(title)
        opened = self._click_page_nav(labels)
        if not opened and not self._locator_visible(self._block_ready_locator()):
            raise AssertionError(
                f"Screen navigation control for {title!r} was not visible "
                f"(controls={self._visible_nav_names()})"
            )
        self.wait_for_block_idle()

    def _read_block_value(self, key: str, expected, block: dict):
        """Dispatch one YAML node by its shape."""
        if isinstance(expected, list):
            if not expected or isinstance(expected[0], str):
                return self._read_name_list(key)
            if isinstance(expected[0], dict) and "role" in expected[0]:
                return self._read_roles(expected)
            if isinstance(expected[0], dict):
                return self._read_table_rows(key, expected, block)
            return []
        if not isinstance(expected, dict):
            return self._metric_near("", self._filter_role_name(key), "text")
        if expected.get("type") in {"donut", "gauge", "card"}:
            return self._read_typed_visual(key, expected)
        if "available_tabs" in expected or any(
            isinstance(value, dict) and "tab_name" in value for value in expected.values()
        ):
            return self._read_tab_section(expected, block)
        if "table_data" in expected or "active_tab" in expected:
            return self._read_section(key, expected, block)
        if expected and all(
            isinstance(value, dict) and value.get("type") in {"donut", "gauge", "card"}
            for value in expected.values()
        ):
            return {
                child: self._read_typed_visual(child, spec)
                for child, spec in expected.items()
            }
        return self._read_summary(key, expected)

    def read_block_metrics(self, block: dict) -> dict:
        """Data keys of ``block``. Locator keys are not returned."""
        if not isinstance(block, dict):
            raise AssertionError("read_block_metrics expected a mapping")
        self._block_export_cache = None
        expect(self._block_ready_locator().first).to_be_visible(timeout=self.timeout)
        found: dict = {}
        if "date" in block:
            if isinstance(block.get("date"), list):
                found["date"] = [str(item.get("text") or "") for item in self._header_dates()]
            else:
                found["date"] = self._read_date()
        filters = block.get("filters")
        if isinstance(filters, dict):
            selected: dict = {}
            for key, value in filters.items():
                if value is None:
                    continue
                selected[key] = self._read_block_filter(key, many=isinstance(value, list))
            found["filters"] = selected
        for key, value in block.items():
            if key in {"title", "screen_number", "view_mode", "date", "filters"}:
                continue
            if key == "show_as_table_summary" and isinstance(value, dict):
                found[key] = self._read_summary_record(key, value, block)
                continue
            if key == "table_data" and isinstance(value, list):
                found[key] = self._read_table_rows(key, value, block)
                continue
            if key == "roles" and isinstance(value, list):
                found[key] = self._read_roles(value)
                continue
            found[key] = self._read_block_value(key, value, block)
        filters_again = block.get("filters")
        if isinstance(filters_again, dict) and isinstance(found.get("filters"), dict):
            for key, value in filters_again.items():
                if value is None or found["filters"].get(key):
                    continue
                found["filters"][key] = self._read_block_filter(
                    key, many=isinstance(value, list)
                )
        return found
