"""Public Inquiries (Hasbara) report.

Layer 0 portal steps stay on ReportShell. Tab labels, slicer names, chart
titles, and grid headers live on this page.
"""

from __future__ import annotations

import re
import time
from playwright.sync_api import Page, expect
from config.settings import settings
from core.components.kpi import KPI
from core.components.slicer import Slicer, SlicerDefinition
from core.components.visual_table import VisualTable
from core.portal.page import ReportShell
from playwright.sync_api import Error as PlaywrightError
from core.errors import redact_read_error
from pages.public_inquiries.helpers import (
    CELL_TEXT,
    LOCKED_EMPTY,
    QUOTE_TEXT,
    RowKeyState,
    SPACE_TEXT,
    bind_viewport,
    chart_host_matches,
    content_band,
    header_index_at_x,
    map_bound_rows,
    normalize_cell,
    project_bound_row,
)
from pages.public_inquiries.filters import PublicInquiriesFilters
from pages.public_inquiries.kpis import PublicInquiriesKpis
from pages.public_inquiries.charts import PublicInquiriesCharts
from pages.public_inquiries.satisfaction import PublicInquiriesSatisfaction
from pages.public_inquiries.grids import PublicInquiriesGrids


class PublicInquiriesPage(
    PublicInquiriesFilters,
    PublicInquiriesKpis,
    PublicInquiriesCharts,
    PublicInquiriesSatisfaction,
    PublicInquiriesGrids,
    ReportShell,
):
    """Hasbara inquiries report. Screen 1 is the landing written-response page."""

    DASHBOARD_SEARCH_TERM = "ניתוח פניות הסברה"

    SCREEN_TITLES = {
        "screen_1": "ניתוח פניות הסברה - תחקור פניות מענה כתוב",
        "screen_2": "ניתוח פניות הסברה - תחקור פניות מענה כתוב",
        "screen_3": "ניתוח פניות הסברה - ניתוח משובי שביעות רצון",
        "screen_4": "ניתוח פניות הסברה - ניתוח משובי שביעות רצון (תחקור משובים)",
    }

    # Page-navigation accessible names. Screen 3's rail label is the shorter "משובים".
    TAB_LABELS = {
        "screen_2": ("תחקור מענה כתוב",),
        "screen_3": ("ניתוח משובי שביעות רצון", "משובים"),
        "screen_4": ("תחקור משובים",),
    }
    _SCREEN_1_TAB_CANDIDATES = ("מענה כתוב",)

    # Combobox accessible names from the live report. Hebrew captions sit beside them.
    _SLICER_DEFINITIONS = (
        SlicerDefinition(id="hours", role_name="Hour_Formatted", kind="dropdown"),
        SlicerDefinition(id="language", role_name="LanguageLabel", kind="dropdown"),
        SlicerDefinition(id="platform", role_name="InboxChannelName", kind="dropdown"),
        SlicerDefinition(id="topic", role_name="נושא", kind="dropdown"),
        SlicerDefinition(id="settlement", role_name="city", kind="dropdown"),
        SlicerDefinition(id="information", role_name="info_desc", kind="dropdown"),
        SlicerDefinition(id="service_orientation", role_name="serve_desc", kind="dropdown"),
        SlicerDefinition(id="professionalism", role_name="prof_desc", kind="dropdown"),
    )
    _SLICER_ALIASES = {
        "hours": ("Hour_Formatted", "שעות"),
        "language": ("LanguageLabel", "שפה"),
        "platform": ("InboxChannelName", "PLATFORM", "פלטפורמה"),
        "topic": ("נושא", "Label"),
        "settlement": ("city", "יישוב"),
        "information": ("info_desc", "מידע"),
        "service_orientation": ("serve_desc", "אופן השירות"),
        "professionalism": ("prof_desc", "מקצועיות"),
    }

    # Measure id is the live img aria-label. Headings are the visible card titles.
    # Duration widgets are not in this list: each one holds two captions.
    _KPI_SPECS: tuple[tuple[tuple[str, ...], str, tuple[str, ...]], ...] = (
        (("inquiries_summary", "total_chats"), "CountConversationsID", ('סה"כ שיחות', "סה״כ שיחות")),
        (("inquiries_summary", "total_requests"), "CountTotalTickets", ('סה"כ פניות', "סה״כ פניות")),
        (("inquiries_summary", "open_requests"), "CountOpen", ("פניות פתוחות",)),
        (("inquiries_summary", "closed_requests"), "CountTickets", ("פניות סגורות",)),
    )

    # One visual per golden block. The second closing-times title omits the yod.
    _DURATION_WIDGETS: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("request_closing_times", ("זמני סגירת פנייה", "זמני סגירת פניה")),
        ("response_wait_times", ("זמני המתנה למענה",)),
    )

    _DURATION_CAPTIONS: tuple[tuple[str, str], ...] = (
        ("average", "ממוצע"),
        ("maximum", "מקסימלי"),
    )

    _CHART_TITLES = {
        "written_media_breakdown": ("פילוח פניות במדיה כתובה", "פילוח לפי מדיה"),
        "language_breakdown": ("פילוח שפות",),
        "recurring_requests_breakdown": ("פילוח פניות חוזרות",),
        "leading_topics": ("נושאים מובילים",),
        "requests_by_hour_trend": ("מספר פניות לפי שעה",),
        "message_reception": ("האם המידע שהתקבל סייע",),
        "service_reception": (
            "האם השירות שהתקבל היה אדיב",
            "האם השירות שהתקבל היה מקצועי",
        ),
        "leading_contact_channels": (
            "ערוצי פנייה מובילים",
            "ערוצי פניה מובילים",
            "ערוצי יצירת קשר מובילים",
            "ערוצי התקשרות מובילים",
        ),
        "platforms_breakdown": ("פילוח פלטפורמות", "פלטפורמות"),
    }

    # Courtesy sub-tabs sit above the chart in this section. Not a page-rail label.
    _SATISFACTION_SECTION_TITLE = "התקבלות השירות"

    # Each sub-tab shows one question. The reader uses the tab that was clicked.
    _SATISFACTION_TAB_QUESTIONS = {
        "אופן אדיב": "האם השירות שהתקבל היה אדיב",
        "אופן מקצועי": "האם השירות שהתקבל היה מקצועי",
    }
    _CHART_LABEL_FIELD = {
        "written_media_breakdown": "platform",
        "language_breakdown": "language",
        "recurring_requests_breakdown": "type",
        "leading_topics": "topic",
        "message_reception": "level",
        "service_reception": "level",
        "leading_contact_channels": "channel",
        "platforms_breakdown": "platform",
    }
    _SURVEY_SECTIONS = {
        "phone_center": ("מוקד טלפוני",),
        "written_response": ("מענה כתוב",),
        "quality_control": ("בקרת איכות", "אחוז תקינות", "שיחות שנבדקו"),
    }
    _SURVEY_LABELS = {
        "surveys_sent": ("סקרים שנשלחו", "נשלחו"),
        "surveys_filled": ("סקרים שמולאו", "מולאו"),
        "valid_calls_checked": (
            "שיחות שנבדקו ויצאו תקינות",
            "שיחות תקינות שנבדקו",
            "נבדקו",
        ),
        "validity_percentage": ("אחוז תקינות", "אחוז"),
    }
    INVESTIGATION_HEADERS = {
        "request_id": ("מזהה פנייה", "מזהה פניה", "מזהה בקשה"),
        "handling_time": ("זמן טיפול",),
        "platform": ("פלטפורמה",),
        "topic": ("נושא",),
        "initial_response_wait_time": ("זמן המתנה למענה ראשוני", "המתנה למענה"),
        "initial_response_time": ("זמן מענה ראשוני", "מועד מענה ראשוני"),
        "opening_time": ("זמן פתיחה", "מועד פתיחה"),
        "language": ("שפה",),
        "agent_name": ("שם נציג", "נציג", "שם מטפל"),
        "customer_name": ("שם לקוח", "לקוח"),
        "chat_id": ("מזהה צ'אט", "מזהה צ׳אט", "מזהה שיחה"),
    }
    FEEDBACK_HEADERS = {
        "request_id": ("מזהה פנייה", "מזהה פניה", "מזהה בירור"),
        "comments": ("הערות", "הערה"),
        "opening_time": ("זמן פתיחה", "מועד פתיחה", "מועד פתיחת הפנייה"),
        "initial_response_time": ("זמן מענה ראשוני", "מועד מענה ראשוני"),
        "platform": ("פלטפורמה",),
        "customer_name": ("שם לקוח", "לקוח"),
        "agent_name": ("שם נציג", "נציג", "שם מטפל"),
        "survey_sent_time": (
            "זמן שליחת סקר",
            "מועד שליחת סקר",
            "מועד שליחת הסקר",
            "שליחת הסקר",
        ),
        "service_courteous": ("האם השירות היה אדיב", "האם השירות אדיב", "אדיב"),
        "service_professional": ("האם השירות היה מקצועי", "האם השירות מקצועי", "מקצועי"),
        "info_helpful": ("האם המידע סייע", "המידע סייע", "האם מידע סייע"),
        "phone_number": ("מספר טלפון", "טלפון"),
    }

    _PERIOD_TOGGLE_LABELS = ("כלל התאריכים", "יום נוכחי")

    def __init__(self, page: Page):
        super().__init__(page)
        self._current_screen_id = "screen_1"
        self._row_key_state = RowKeyState()
        self.url = settings.PORTAL_CATALOG_URL
        frame = page.frame_locator("main iframe")
        self._kpi = KPI(page=page, frame=frame, timeout_ms=self.timeout)
        self._charts = VisualTable(page=page, frame=frame, timeout_ms=self.timeout, retry_page=self)
        self._slicer = Slicer(
            page=page,
            frame=frame,
            definitions=self._SLICER_DEFINITIONS,
            settle=lambda *_args, **_kwargs: False,
            timeout_ms=self.timeout, retry_page=self,
        )

    def _report_ready_locator(self):
        return self._report_frame().get_by_text(
            "ניתוח פניות הסברה",
            exact=True,
        )

    def phrase_is_visible(self, phrase: str, timeout_ms: int = 2_000) -> bool:
        """True when the report iframe shows this phrase.

        An exact phrase and a `` - `` header match before any comma split.
        A comma-separated string is checked item by item only after both fail.
        """
        if not isinstance(phrase, str) or not phrase:
            return False
        if self._single_phrase_visible(phrase, timeout_ms):
            return True
        core = re.sub(r"\s*\([^)]*\)\s*$", "", phrase).strip()
        parts = [part.strip() for part in core.split(" - ") if part.strip()]
        if len(parts) > 1 and all(self._body_contains(part) for part in parts):
            return True
        tokens = [token.strip() for token in core.split(", ") if token.strip()]
        if len(tokens) > 1:
            return self.items_are_visible(tokens, timeout_ms)
        return False

    def items_are_visible(self, items, timeout_ms: int = 2_000) -> bool:
        """True when every item is visible as its own phrase. Items are not split."""
        if isinstance(items, str) or not items:
            return False
        return all(
            self._single_phrase_visible(str(item), timeout_ms)
            for item in items
            if str(item).strip()
        )

    def _single_phrase_visible(self, phrase: str, timeout_ms: int = 2_000) -> bool:
        """Exact locator or collapsed body text. Does not split on dashes or commas."""
        if not isinstance(phrase, str) or not phrase:
            return False
        locator = self._iframe_phrase_locator(phrase)
        if self.retry_with_backoff(lambda _retry_step: (locator.is_visible(timeout=timeout_ms)), description=f"PublicInquiriesPage._single_phrase_visible: read for phrase={redact_read_error(phrase)}, timeout_ms={redact_read_error(timeout_ms)}", retry_on=(PlaywrightError,)):
            return True
        return self._body_contains(phrase)

    def visual_is_rendered(self, title: str) -> bool:
        """True when a chart or card title is visible. Does not open a table."""
        return self.phrase_is_visible(title)

    def chart_is_rendered(self, chart_key: str) -> bool:
        """True when any live title for this golden chart key is visible."""
        return self._first_visible_title(self._CHART_TITLES.get(chart_key, ())) is not None

    def grid_is_rendered(self, screen_id: str) -> bool:
        """True when this screen's grid is visible.

        Screen 4 uses the survey-sent column header, which is on screen in the
        live grid. Other screens still require their title and a grid.
        """
        if screen_id == "screen_4":
            return self._comments_header_visible()
        title = self.SCREEN_TITLES.get(screen_id, "")
        if title and not self.phrase_is_visible(title):
            return False
        return self._visible_grid() is not None

    def kpi_cards_rendered(self) -> bool:
        """True when at least one screen 1 KPI title is visible."""
        return self._any_kpi_visible()

    def _wait_until_ready(self, screen_id: str) -> None:
        """Wait on a screen-specific locator. The full title is split across text runs."""
        frame = self._report_frame()
        if screen_id == "screen_1":
            expect(
                self._first_outside_tooltip(
                    frame.get_by_text("תחקור פניות מענה כתוב", exact=False).filter(visible=True)
                )
            ).to_be_visible(timeout=self.timeout)
            self._wait_for_inquiries_widget()
            return
        if screen_id == "screen_3":
            expect(
                self._first_outside_tooltip(
                    frame.get_by_text("ניתוח משובי שביעות רצון", exact=False).filter(visible=True)
                )
            ).to_be_visible(timeout=self.timeout)
            return
        if screen_id == "screen_4":
            # Headers can show before the October range is applied. Do not wait
            # for a data cell here; the default view may have none.
            expect(self._feedback_comments_header()).to_be_visible(timeout=self.timeout)
            return
        expect(frame.get_by_role("grid").or_(frame.get_by_role("row")).first).to_be_visible(
            timeout=self.timeout
        )
