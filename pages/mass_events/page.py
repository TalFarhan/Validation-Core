"""Mass Events report — Layer 0 binding only (no slicers / KPIs).

Gated behind an ArcGIS secondary-auth/entry screen shown after the catalog
click; ``secondary_auth_handler`` registers the shared sign-in flow.
"""

from playwright.sync_api import Page

from config.settings import settings
from core.portal.page import ReportShell
from pages.secondary_auth import bypass_secondary_auth


class MassEventsPage(ReportShell):
    DASHBOARD_SEARCH_TERM = 'תמ"צ אירועים המוניים'

    def __init__(self, page: Page):
        super().__init__(page)
        self.url = settings.LOGIN_URL or settings.DASHBOARD_URL
    def _report_ready_locator(self):
        # Temporary: use the catalog search term as an exact-text ready visual
        # until the real landing title is confirmed from a live run.
        return self._report_frame().get_by_text(
            'תמ"צ אירועים המוניים',
            exact=True,
        )

    # Run the existing secondary sign-in shown after the catalog click.
    # No-op when the screen is absent (reused/saved session).
    secondary_auth_handler = staticmethod(bypass_secondary_auth)
