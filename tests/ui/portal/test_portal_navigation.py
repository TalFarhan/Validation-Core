"""Objective: The portal shell logs in, shows the landing button and the five
header tabs, and each configured catalog product launches and renders.

Preconditions: LOGIN_URL and AUTH_FILE are set. PORTAL_PERSONAL_AREA_LABEL
and PORTAL_FAQ_LABEL default to the visible Personal Area and FAQ tabs.
data/portal/catalog.yaml lists the products.

Test Steps:
1. Log in through PortalPage.
2. Check the landing button, the five tabs, and the environment filter.
3. Enter the Catalog from the landing button and open each shell section.
4. Open each catalog card, confirm the report rendered, and return through
   the catalog tab.

Expected Result: Each shell section is visible and has no error banner.
Each catalog product shows a report iframe and rendered content. The report
header does not have to equal the catalog name. The page does not read a
filter value, a KPI, a chart, or a table.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from config.settings import settings
from pages.portal.page import PortalPage
from reports.test_run_report import validation_step
from tests.helpers.sanity_yaml.loader import load_yaml

_CATALOG = Path(__file__).resolve().parents[3] / "data" / "portal" / "catalog.yaml"
_TAB_TOOLS = "כלים נוספים"
_TAB_ABOUT = "אודות"
_TAB_CATALOG = "קטלוג"


def load_catalog() -> list[dict]:
    """Catalog rows. The page does not open this file."""
    try:
        loaded = load_yaml(_CATALOG)
    except Exception as exc:
        raise AssertionError(
            f"data/portal/catalog.yaml could not be loaded: {exc}"
        ) from exc
    if not isinstance(loaded, dict):
        raise AssertionError(
            "data/portal/catalog.yaml could not be loaded: expected a mapping"
        )
    rows = loaded.get("dashboards")
    if not isinstance(rows, list) or not rows:
        raise AssertionError("data/portal/catalog.yaml has no dashboards")
    entries: list[dict] = []
    for index, row in enumerate(rows, start=1):
        title = row.get("title") if isinstance(row, dict) else None
        flag = row.get("secondary_auth") if isinstance(row, dict) else None
        if not isinstance(title, str) or not title.strip() or not isinstance(flag, bool):
            raise AssertionError(
                f"data/portal/catalog.yaml row {index}: "
                "title and secondary_auth are required"
            )
        if isinstance(row, dict) and "internal_title" in row:
            internal = row.get("internal_title")
            if not isinstance(internal, str) or not internal.strip():
                raise AssertionError(
                    f"data/portal/catalog.yaml row {index}: "
                    "internal_title must be a non-empty string when set"
                )
            internal_title: str | None = internal
        else:
            internal_title = None
        if isinstance(row, dict) and "external_auth" in row:
            external_auth = row.get("external_auth")
            if not isinstance(external_auth, bool):
                raise AssertionError(
                    f"data/portal/catalog.yaml row {index}: "
                    "external_auth must be a boolean when set"
                )
        else:
            external_auth = False
        entries.append(
            {
                "title": title,
                "secondary_auth": flag,
                "internal_title": internal_title,
                "external_auth": external_auth,
            }
        )
    return entries


@pytest.mark.sanity
def test_portal_login_and_shell_navigation(auth_page):
    """Objective: Login, the landing button, the five tabs, and each shell section.

    Preconditions / Active Filters: The shared auth_page is the portal session.
    PORTAL_PERSONAL_AREA_LABEL and PORTAL_FAQ_LABEL name the Personal Area
    and FAQ tabs. The landing label is PORTAL_ALL_PRODUCTS_LABEL.

    Test Steps:
    1. Log in.
    2. Check the landing button and the shell header.
    3. Read the operational-environment options without selecting one.
    4. Enter the Catalog from the landing button.
    5. Open Personal Area, extra tools, FAQ, About, and the Catalog tab.

    Expected Result: Each section is visible and has no error banner. The
    top bar stays visible. No catalog product is opened.
    """
    portal = PortalPage(auth_page)
    with validation_step("Log in to the portal"):
        portal.login()
    with validation_step("Landing catalog button is visible"):
        portal.assert_landing_catalog_button()
    with validation_step("Shell header is visible"):
        portal.assert_shell_header()
    with validation_step("Read operational environment options"):
        portal.operational_environment_options()
    with validation_step("Enter catalog from the landing button"):
        portal.enter_catalog_from_landing()
    for label in (
        settings.PORTAL_PERSONAL_AREA_LABEL,
        _TAB_TOOLS,
        settings.PORTAL_FAQ_LABEL,
        _TAB_ABOUT,
        _TAB_CATALOG,
    ):
        with validation_step(f"Open shell section {label}"):
            portal.open_shell_section(label)


@pytest.mark.sanity
def test_all_dashboards_load_from_catalog(auth_page):
    """Objective: Every configured catalog product launches and renders.

    Preconditions / Active Filters: The shared auth_page is the portal session. The catalog
    file lists the products, including which ones use secondary auth.
    internal_title is optional and is checked only when a row sets it.

    Test Steps:
    1. Log in.
    2. Enter the Catalog from the landing button.
    3. For each catalog row, open the card, confirm the report rendered,
       record the row, and return through the catalog tab.

    Expected Result: The iframe is up and the report rendered. A product
    marked secondary_auth passes when its ArcGIS sign-in screen is visible;
    the test does not click that screen. A row marked external_auth,
    including מערכת המאי"ה and תמ"צ מחסים ציבוריים, passes as a rendered
    report after its ArcGIS Online OAuth popup is cancelled, or as
    external ArcGIS Online authentication required when the main tab stays
    on that login. The following rows still open. The report header does
    not have to equal the catalog name. No filter value, KPI, chart, or
    table is read.
    """
    portal = PortalPage(auth_page)
    entries = load_catalog()
    with validation_step("Log in to the portal"):
        portal.login()
    with validation_step("Enter catalog from the landing button"):
        portal.enter_catalog_from_landing()
    for entry in entries:
        title = entry["title"]
        internal_title = entry["internal_title"]
        with validation_step(f"Open {title}"):
            portal.open_dashboard(
                title,
                secondary_auth=entry["secondary_auth"],
                internal_title=internal_title,
                external_auth=entry["external_auth"],
            )
            reason = portal.assert_dashboard_loaded(
                title, internal_title=internal_title
            )
            portal.record_dashboard_status(title, status="pass", reason=reason)
            portal.back_to_catalog()
