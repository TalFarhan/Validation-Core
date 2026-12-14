# Implementation Plan: Portal Shell Sanity

**Branch**: `test/portal-smoke` (planning does not switch the checkout; spec directory `065-portal-shell-sanity`) | **Date**: 2026-12-14 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/065-portal-shell-sanity/spec.md`, plus the planning input that finalizes the two shell labels and drops verbatim equality between catalog card names and internal report titles. The 2026-12-14 input adds the ArcGIS Online OAuth popup for `מערכת המאי"ה`. The catalog title is already that string.

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`. The `tasks.md` already in this directory is stale: it still deletes `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL`, and it still fails a dashboard when the catalog title is missing inside the report. It is not rewritten here.

`.specify/feature.json` points at `specs/065-portal-shell-sanity`.
Spec 064 is not edited. Planning does not switch the git checkout.

## Summary

Keep the portal-shell sanity slice on the chrome that is actually on
screen, and change how a dashboard counts as loaded.

`PORTAL_PERSONAL_AREA_LABEL` defaults to `אזור אישי` and
`PORTAL_FAQ_LABEL` defaults to `שאלות ותשובות`. `PortalPage` reads
those two settings for those two tabs. `קטלוג`, `כלים נוספים`,
`אודות`, and `סנן מוצרים לפי סביבה מבצעית` stay constants on the page.
The shell test still requires the landing button, the five tabs, and
the environment filter to be visible, to accept a click, and to open
without an error banner. It does not select an environment.

The load test still walks all 13 rows in `data/portal/catalog.yaml`
and opens each one by its catalog `title`. It does not fail because
the Power BI header differs from that title. A row passes when the
catalog click leaves no portal error, 404, or permission or
load-failure banner, the report iframe is visible, spinners are gone,
and the report rendered. Rendered means a visible Power BI visual
container, unless the row sets optional `internal_title`, in which
case that phrase is the content check. Each attempt logs
`catalog_name`, the settled page URL, and pass or the failure reason.

Login, catalog search, and the iframe wait stay calls into
`ReportShell`. The crawl does not call `navigate()`, because that
method's ready wait is the old title gate and its already-open
short-circuit would skip the catalog click if the ready locator were
any visual. `core/portal`, `core/components`, and the other sanity
suites are not edited. New and edited comments stay in English.

`מערכת המאי"ה` is already the catalog title. Opening it raises a
separate page at `arcgis.com/sharing/rest/oauth2/authorize` (`כניסה
ל-ArcGIS`, buttons `בטל` and `הירשם`) while the main tab stays on a
loading indicator. `browser_session.is_auth_url` matches `oauth` and
leaves that page open, so the iframe wait ends as a generic timeout.
`PortalPage` cancels that popup only when the catalog row sets
`external_auth: true`. If the main tab then renders, the row uses the
existing render reason. If it stays on the ArcGIS Online login, the
row is recorded as `external ArcGIS Online authentication required`,
the crawl returns through `קטלוג`, and the remaining products still
open. This path does not sign in to ArcGIS Online.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API. Settings from `config/settings.py` and `.env` via the existing loader.

**Primary Dependencies**: `pytest`, Playwright, PyYAML, the shared `auth_page` fixture, `ReportShell`, `validation_step` from `reports/test_run_report.py`, and `bypass_secondary_auth` from `pages/secondary_auth.py` for the four gated products. No new package. No SQL client. `allure-pytest` is not added.

**Storage**: `data/portal/catalog.yaml` (13 products). Optional `internal_title` is allowed and left unset on every current row. Optional `external_auth` is set true only on `מערכת המאי"ה`. The page does not load the file. Primary auth remains `AUTH_FILE` (`auth_state.json`). No new credential file. No ArcGIS Online username or password. No environment-name file.

**Testing**:

- Gate, after implementation: `.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py -m sanity -v`
- That command must run both `test_portal_login_and_shell_navigation` and `test_all_dashboards_load_from_catalog`. This planning command does not launch the live crawl.
- Marker `sanity`. Verbosity `-v` is already in `pytest.ini` `addopts` and is repeated on the command.
- The test uses `auth_page`. It does not call `bind_dashboard`, which would open one report before the shell checks.
- Fleet smoke is not a gate. `core/portal`, `core/components`, and `pages/fleet_dashboard/` stay as they are.
- Existing sanity suites other than `tests/sanity/test_portal_navigation.py` are not a gate and are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing root browser fixtures.

**Project Type**: Internal validation framework. Shell page `pages/portal/portal_page.py` (edit). Catalog list `data/portal/catalog.yaml` (English comment plus `external_auth: true` on `מערכת המאי"ה`; titles unchanged). Sanity module `tests/sanity/test_portal_navigation.py` (edit). Settings defaults (edit). `browser_session.py` and `pages/secondary_auth.py` are not edited.

**Performance Goals**: N/A. One login, one landing click, five shell-section opens, then one catalog-card open per configured product with a return through the `קטלוג` tab. Waits use the page timeout and Playwright `expect`. No new fixed delays and no `networkidle`.

**Constraints**:

- Do not edit `core/portal/page.py` or anything under `core/components/`.
- Do not copy `_ensure_authenticated`, `_open_all_products_catalog`, `_open_dashboard_via_portal_search`, `_all_products_control`, or `_wait_for_dashboard_iframe`.
- Do not add primary-login username or password keys. The landing button is `settings.PORTAL_ALL_PRODUCTS_LABEL`. Leave that default as `למעבר לקטלוג המוצרים`.
- Set `PORTAL_PERSONAL_AREA_LABEL` default to `אזור אישי` and `PORTAL_FAQ_LABEL` default to `שאלות ותשובות` in `config/settings.py` and `.env.example`. Do not delete those settings. Do not add settings for the other three tabs or the filter.
- `PortalPage` reads those two settings. An empty override fails before the click and names the setting. The other tab labels and the filter caption are exact constants on `PortalPage`. A tab locator for `קטלוג` must not also match `למעבר לקטלוג המוצרים`.
- Do not hardcode operational-environment option values. Do not select an environment in either sanity test. The environment filter must still be visible. Opening it to read options is allowed. Choosing an option is not part of either test.
- Entering the Catalog from the landing page clicks the landing button and then waits until the existing catalog search box is visible. It does not `goto` `PORTAL_CATALOG_URL`. `_open_all_products_catalog` is the wrong proof for that step: it returns when a search box is already visible and it falls back to the catalog URL.
- Returning from a dashboard clicks the `קטלוג` tab and then waits for the search box. It does not click the landing button as a fallback.
- Launch each dashboard by its catalog `title` through `_open_dashboard_via_portal_search` after `DASHBOARD_SEARCH_TERM` is set to that title. Then call `_bypass_secondary_auth`. Do not call `navigate()` for this crawl.
- Do not fail a row only because the report header differs from the catalog title. Do not put the catalog title into `_report_ready_locator`.
- When `internal_title` is absent, content proof is a visible Power BI visual container inside the iframe: `[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']`. When `internal_title` is set, content proof is `_iframe_phrase_locator` for that phrase. Both paths still require a visible iframe, hidden spinners and skeletons, and no error banner.
- Do not invent `internal_title` values. The 13 current rows stay without that field.
- Log every attempt with `catalog_name`, `page.url`, and pass or the failure reason. Assertion text carries the same three fields. Use `get_current_report().log_ui` when a run report exists. A handled external-auth row logs `status=pass` and `reason='external ArcGIS Online authentication required'`.
- For a row with `external_auth: true`, before the catalog click, watch `page.context` for a new page whose URL contains `arcgis.com` and `oauth2/authorize`. Click `בטל` when that button is visible; otherwise close the popup page. Bring the main portal tab forward. Do not click `הירשם`. Do not call `bypass_secondary_auth` for this popup. Do not arm this watcher for rows where the flag is absent or false.
- After the popup is cancelled, still check the main tab. Rendered content keeps the existing pass reasons. If the iframe never mounts, or the main tab stays on `כניסה ל-ArcGIS` or a loading indicator, record the external-auth reason and continue. Do not raise `iframe not visible` or `spinner still visible` for that case. Do not start a second render timeout after Layer 0 already waited for the iframe.
- Do not change `browser_session.is_auth_url` or `install_single_tab_policy`. Those leave every `oauth` URL open so Microsoft SSO can finish. PortalPage closes only the ArcGIS Online authorize popup, and only for `external_auth`.
- Do not rename `מערכת המאי"ה`. Do not edit `pages/maya_system/page.py`. Do not add ArcGIS Online credentials.
- The catalog file stays the 13 search terms already on the page objects. `secondary_auth: true` only for mass events, life-saving guidelines, Maya, and public shelters. Do not add authorities screens, hosen screens, or the alerts population page as extra products.
- Do not assert the number 20. Iterate the file. Do not require every catalog card to be listed in the shell-navigation test. Product presence is proved by opening each row.
- Error check is a visible banner or status, not a scan of every number in the iframe. Shell sections do not require a report iframe.
- Do not add `tests/sanity/conftest.py`. Do not import `PortalPage` from root `conftest.py`. Do not import a report page from the portal test.
- Do not edit spec 064, other report pages, other sanity modules, or their golden files.
- Keep the `sanity` marker, `validation_step`, and the four-part docstring.
- Inline code comments stay English (`# ...`). Do not add Hebrew comments.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/portal/portal_page.py` | EDIT | Settings-backed Personal Area and FAQ labels, five-tab header, filter, catalog-card launch, render check, per-dashboard log, `קטלוג` return, ArcGIS OAuth popup cancel for `external_auth`. |
| `pages/portal/__init__.py` | NONE | Already exports `PortalPage`. |
| `tests/sanity/test_portal_navigation.py` | EDIT | Shell test uses the resolved labels. Load test passes optional `internal_title` and `external_auth`, and records each row's result. |
| `config/settings.py` | EDIT | Default the two shell labels to the visible Hebrew. Do not delete them. |
| `.env.example` | EDIT | Same two defaults, not empty. |
| `data/portal/catalog.yaml` | EDIT | Document optional `internal_title` and optional `external_auth`. Set `external_auth: true` only on `מערכת המאי"ה`. Do not rename titles or change `secondary_auth`. |
| `core/portal/` | NONE | |
| `core/components/` | NONE | |
| `browser_session.py` | NONE | `oauth` stays an SSO hint. |
| `pages/secondary_auth.py` | NONE | SMS gate stays. The OAuth cancel is not that flow. |
| `pages/maya_system/` | NONE | Search term spelling stays. |
| `tests/helpers/` | NONE | |
| `conftest.py` | NONE | |
| Other `tests/sanity/**` | NONE | |
| `docs/COVERAGE_CATALOG.md` | NONE | No measure, slicer, or query change. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `PortalPage` subclasses `ReportShell`. Login, catalog search, and iframe wait stay the Layer 0 methods. The landing click calls `_all_products_control`. The crawl calls `_open_dashboard_via_portal_search` and `_wait_for_dashboard_iframe`. The five-tab header is not moved into `ReportShell`. `navigate` on `ReportShell` is not rewritten.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. The 13 titles, the secondary-auth flags, and any future `internal_title` stay in `data/portal/catalog.yaml`. Personal Area and FAQ labels are settings the shell page reads. The other tabs and the filter caption are this portal's chrome on `pages/portal/portal_page.py`, not in `core/`. The visual-container selector used as a render check stays on `PortalPage`. Root `conftest.py` does not import `PortalPage`. The portal test does not import a report page.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate` and `verify_freshness` keep their contracts because `core/portal/page.py` is not edited. No existing report test module is edited. Fleet smoke is required when Layer 0 or the fleet navigation surface changes. This plan changes neither. `PortalPage.open_dashboard` stops calling `navigate` so a generic visual cannot satisfy `_dashboard_ready` and skip the catalog click.
- **Page object discipline (IV)**: PASS. Tests call `PortalPage`. Locators for the landing check, the five tabs, the filter, the error banner, the spinner, and the visual container stay on that page. Catalog search and the iframe stay on `ReportShell`.
- **Warehouse as source of truth (V)**: PASS for this slice. The check is portal chrome and a rendered container, not UI versus SQL. No business SQL is added. Layer 0 stays free of SQL.
- **Observability (VI)**: PASS. `validation_step` records each phase on the CSV run report. Each dashboard also logs `catalog_name`, URL, and pass or the failure reason through `log_ui` when a run report exists. The shared session still takes screenshots and traces on failure. ReportPortal stays opt-in. `allure-pytest` is absent from `requirements.txt` and is not introduced.
- **Extract shared behavior only (VII)**: PASS. The header, the filter reader, the banner check, and the visual-container render check stay on `PortalPage`. They are not moved into `ReportShell`. `tests/helpers/` does not gain a portal module. Secondary auth stays in `pages/secondary_auth.py`. Cancelling the Experience Builder OAuth popup stays on `PortalPage` for the `external_auth` row. It is not added to `bypass_secondary_auth`, which confirms the in-portal dialog and continues into credentials.

**Post-design re-check**: PASS. The design edits the shell page, the shell test, the two label defaults, and the catalog file (`external_auth` on `מערכת המאי"ה` only). It does not edit `core/portal`, `core/components`, `browser_session.py`, `pages/secondary_auth.py`, root `conftest.py`, spec 064, other sanity suites, or any report page. Login remains the existing SSO session. The catalog count is the 13 named products. Personal Area and FAQ come from settings. The other tab labels and the filter caption stay on `PortalPage`. Environment names stay runtime text. The landing button stays the existing setting. Return from a dashboard is the `קטלוג` tab. Load proof is iframe plus rendered content, not catalog-title equality, except the one external-auth row, which may pass with `external ArcGIS Online authentication required` after its OAuth popup is cancelled. The per-dashboard log names the row and that reason. Microsoft SSO popups stay untouched because `is_auth_url` is not changed.

## Project Structure

### Documentation (this feature)

```text
specs/065-portal-shell-sanity/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── portal-shell-sanity.md
└── tasks.md              # /speckit-tasks — stale; not rewritten here
```

### Source Code (repository root)

```text
config/settings.py
  # EDIT: default PORTAL_PERSONAL_AREA_LABEL and PORTAL_FAQ_LABEL
.env.example
  # EDIT: same two defaults
data/portal/catalog.yaml
  # EDIT: optional internal_title comment; external_auth true only on מערכת המאי"ה
pages/portal/__init__.py
  # NONE
pages/portal/portal_page.py
  # EDIT: shell labels, catalog-card launch, render check, status log,
  #       ArcGIS OAuth popup cancel when external_auth is true
browser_session.py
  # NONE
pages/secondary_auth.py
  # NONE
pages/maya_system/
  # NONE
tests/sanity/test_portal_navigation.py
  # EDIT: two sanity tests
core/portal/
  # NONE
core/components/
  # NONE
conftest.py
  # NONE — auth_page already exists
```

**Structure Decision**: Shell behavior that Layer 0 already owns is
called from `PortalPage` (`_ensure_authenticated`, `_all_products_control`,
`_open_dashboard_via_portal_search`, `_portal_search_box`,
`_wait_for_dashboard_iframe`). Shell behavior Layer 0 does not own —
the five tabs, the filter, the landing visibility proof, the render
check, the status log, the `קטלוג` return, and the ArcGIS Online
OAuth cancel — stays on `PortalPage`. The 13 product titles stay in
`data/portal/catalog.yaml`. `external_auth` is set only on
`מערכת המאי"ה`. The test module stays
`tests/sanity/test_portal_navigation.py`, with no new
`tests/sanity/conftest.py`.

## Complexity Tracking

No constitution violations. The table is empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| | | |
