# Feature Specification: Portal Shell Sanity

**Feature Branch**: `test/portal-smoke` (spec directory `065-portal-shell-sanity`; planning does not switch the checkout)

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: automated Pytest sanity for the portal shell after login — the landing button `למעבר לקטלוג המוצרים`, the persistent five-tab header (`קטלוג`, `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות`), and the filter `סנן מוצרים לפי סביבה מבצעית` — then open every configured catalog dashboard and confirm it loads, without checking dashboard data, filters, or BI widgets.

## Clarifications

### Session 2026-12-10

- Q: Which feature directory and git checkout? → A: Directory
  `specs/065-portal-shell-sanity`. `.specify/feature.json` points here.
  Planning does not switch the git checkout. Spec 064 is the Screen 7
  policy-filter slice and is not edited.
- Q: Where do login, catalog search, and the iframe wait live? → A: They
  stay on `ReportShell`. `PortalPage` subclasses it and calls those
  methods. It does not copy them.
- Q: Where do username and password come from? → A: Primary login has
  no username or password in `.env` or `config/settings.py`. The session
  is `AUTH_FILE` plus the existing SSO click (`התחברות`) and
  `MANUAL_LOGIN`. `PortalPage` reads `LOGIN_URL` and
  `PORTAL_CATALOG_URL` from settings. It does not gain credential keys.
- Q: How many dashboards, and is 20 a screen count? → A: One catalog
  product per existing page-object search term. That list has 13
  products. Internal screens (authorities 1–7, hosen, credit export,
  alerts population) are out of scope. The test walks the configured
  file. It does not invent titles to reach 20, and it does not assert
  the number 20.
- Q: Does this suite use `@allure.step`? → A: No. `allure-pytest` is
  not in `requirements.txt`, and no module imports `allure`. Steps go
  through `validation_step`, which is what the sanity suites record
  today. ReportPortal stays opt-in.

### Session 2026-12-13

- Q: What is on screen immediately after login? → A: A primary button
  labeled `למעבר לקטלוג המוצרים`. `PortalPage` verifies that button is
  visible and clicks it to enter the Catalog. That step does not skip
  the button and open `PORTAL_CATALOG_URL` instead.
- Q: What stays in the top shell? → A: Five navigation tabs —
  `קטלוג`, `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות` —
  and the filter control `סנן מוצרים לפי סביבה מבצעית`. The header is
  visible on the post-login landing page and inside the Catalog.
- Q: Are Personal Area and FAQ still empty settings? → A: No. The
  2026-12-10 decision not to guess those two strings is superseded.
  The implementation-plan session below supersedes the decision to
  delete the settings. `PORTAL_PERSONAL_AREA_LABEL` defaults to
  `אזור אישי` and `PORTAL_FAQ_LABEL` defaults to `שאלות ותשובות`.
  `PortalPage` reads those two settings. `קטלוג`, `כלים נוספים`,
  `אודות`, and the filter caption stay on `PortalPage`. The landing
  button keeps `settings.PORTAL_ALL_PRODUCTS_LABEL`, whose default is
  already `למעבר לקטלוג המוצרים`.
- Q: May the test hardcode an operational environment? → A: No. The
  filter caption is fixed. Option values are read from the open control
  when it exposes a list. The sanity tests do not select an environment
  and do not assert a particular option name.
- Q: How does a dashboard check return to the Catalog? → A: By clicking
  the persistent `קטלוג` tab. Not by clicking `למעבר לקטלוג המוצרים`
  again.
- Q: Must the opened report's header equal the catalog card name? → A:
  No. The test launches each of the 13 products by its catalog `title`.
  A different internal report header is not a failure by itself. Pass
  means navigation left no portal error page, 404, or permission or
  load-failure banner, the Power BI iframe is visible, and the report
  rendered: a non-empty visual canvas, or the row's `internal_title`
  when that field is set. Each attempt records `catalog_name`, the
  page URL, and pass or the failure reason.

### Session 2026-12-14

- Q: What is the catalog title for the Maya product? → A: It is already
  `מערכת המאי"ה` in `data/portal/catalog.yaml`. This plan does not
  rename it. `pages/maya_system/page.py` still searches
  `מערכת המא"יה` and is not edited.
- Q: What opens when that product is launched? → A: A separate browser
  popup at `arcgis.com/sharing/rest/oauth2/authorize` (`כניסה ל-ArcGIS`,
  with `בטל` and `הירשם`) while the main portal tab shows a loading
  indicator. `browser_session.is_auth_url` treats `oauth` as Microsoft
  SSO and leaves that popup open. This plan does not change that
  helper.
- Q: Does the crawl sign in to ArcGIS Online? → A: No. `PortalPage`
  cancels the popup (`בטל`, or close the popup page). It does not click
  `הירשם`, and it does not call `bypass_secondary_auth` for this popup.
- Q: What if the main tab stays behind that login? → A: The Maya row
  sets `external_auth: true`. The crawl records
  `external ArcGIS Online authentication required` and continues. If
  the main tab renders after the popup is cancelled, the row passes
  with the existing render reason. Other rows do not cancel OAuth
  popups and do not get this non-failure status.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Login and shell sections (Priority: P1)

A validation author logs into the portal. The landing screen shows
`למעבר לקטלוג המוצרים`. The top bar shows the five tabs and the
operational-environment filter. The author clicks the landing button,
then opens `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות`, and
`קטלוג`. Each section renders. None of them shows an HTTP or UI error
banner. The top bar stays visible.

**Why this priority**: The shell is the front door for every report
suite. A missing landing button, tab, or filter blocks later dashboard
work and is not covered by a single-report smoke test.

**Independent Test**: `pytest tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation -m sanity -v`

**Acceptance Scenarios**:

1. **Given** `LOGIN_URL` and a reusable auth file (or one interactive
   SSO completion when `MANUAL_LOGIN` is true),
   **When** the portal test logs in,
   **Then** the browser is past the login landing and the assertion
   names the URL and title if it is still on login.
2. **Given** an authenticated landing page,
   **When** the shell is checked,
   **Then** `למעבר לקטלוג המוצרים` is visible, and the five tabs
   `קטלוג`, `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, and `אודות`
   plus `סנן מוצרים לפי סביבה מבצעית` are visible.
3. **Given** that landing button,
   **When** it is clicked,
   **Then** the Catalog view is up, the same top bar is still visible,
   and no error banner is shown.
4. **Given** the Catalog,
   **When** each shell section is opened,
   **Then** `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות`, and
   `קטלוג` each render with the top bar still visible and no error
   banner.

---

### User Story 2 - Every configured dashboard opens (Priority: P1)

A validation author starts from the Catalog, opens each catalog product
by its catalog card name, checks that the Power BI report mounted and
rendered, then returns to the Catalog through the `קטלוג` tab. The
internal report header does not have to equal the catalog name.

**Why this priority**: Report suites prove one product in depth. Nothing
today walks the whole catalog for a clean load and a return through the
persistent tab.

**Independent Test**: `pytest tests/sanity/test_portal_navigation.py::test_all_dashboards_load_from_catalog -m sanity -v`

**Acceptance Scenarios**:

1. **Given** a catalog entry with a title,
   **When** that product is opened from the Catalog by that title,
   **Then** navigation did not land on a portal error, 404, or
   permission or load-failure banner, the report iframe is visible,
   and the report rendered. Rendered means a non-empty Power BI visual
   canvas, or the entry's `internal_title` when that field is set.
   A different report header is not a failure.
2. **Given** the report iframe is up,
   **When** load is checked,
   **Then** visible spinners and skeletons are gone, and no error
   banner for 403, 404, 500, or an empty error state is shown.
3. **Given** a product that uses the in-portal ArcGIS gate,
   **When** it is opened,
   **Then** that gate is recognized and is a no-op when it is already
   passed. The ArcGIS Online authorize popup in the next scenario is
   not that gate and is not sent through `bypass_secondary_auth`.
4. **Given** the catalog row `מערכת המאי"ה` with `external_auth: true`,
   **When** it is opened and a popup URL contains `arcgis.com` and
   `oauth2/authorize`,
   **Then** `PortalPage` clicks `בטל` or closes that popup, then checks
   the main portal tab. A rendered report passes with the existing
   render reason. A main tab that stays on the ArcGIS Online login or
   its loading indicator is recorded as
   `external ArcGIS Online authentication required` and is not a
   generic iframe or spinner timeout. The crawl then returns through
   `קטלוג` and opens the remaining rows.
5. **Given** the product was checked,
   **When** the test continues,
   **Then** it is back on the Catalog via the `קטלוג` tab before the
   next title.

---

### Edge Cases

- `למעבר לקטלוג המוצרים` is missing after login: the test fails before
  any catalog URL navigation and names that label and the page URL.
- A shell tab is missing: the failure names that tab (`קטלוג`,
  `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, or `אודות`).
- `סנן מוצרים לפי סביבה מבצעית` is missing: the failure names that
  caption. Option text is not required for this failure.
- The filter control does not open a list: visibility still passes.
  The option reader returns no labels. No environment name is asserted.
- A shell section click leaves an error banner: the failure quotes the
  banner and names the section. The section does not require a report
  iframe.
- The auth file is missing and `MANUAL_LOGIN` is false (or the browser
  is headless): login fails with the existing `ReportShell` message. No
  second click loop is added.
- A catalog card cannot be opened: the failure names that catalog
  title, the page URL, and the reason.
- A dashboard iframe never appears, or the report canvas stays empty:
  the failure names the catalog title, the page URL, and the reason.
  It does not fail only because the report header differs from the
  catalog title. When the row sets `internal_title` and that phrase
  is missing, the failure names the catalog title and that phrase.
- A visible spinner or skeleton stays until the page timeout: the
  failure names the title.
- An error banner is visible on a dashboard: the failure quotes the
  banner text and the title. A number inside a report visual is not an
  error banner.
- The `קטלוג` tab is not visible after a dashboard opens: the return
  fails with that tab name and the URL. The landing button is not used
  as a substitute.
- Four products can show the ArcGIS gate. The shared helper already
  pauses for an SMS code when that gate is actually shown. This slice
  does not add a new OTP path.
- `מערכת המאי"ה` opens an ArcGIS Online OAuth popup
  (`arcgis.com` and `oauth2/authorize`) and the main tab keeps loading.
  The popup is cancelled. If the main tab then renders, the row passes
  as a rendered report. If it stays on that login, the recorded reason
  is `external ArcGIS Online authentication required` and the next
  catalog row still opens. The failure is not `iframe not visible` or
  `spinner still visible`.
- A row without `external_auth` does not cancel that popup and does not
  pass because of that reason.
- The catalog file is empty: the load test fails before opening
  anything.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `PortalPage` in `pages/portal/portal_page.py` subclasses
  `ReportShell`. Login, catalog search for a product, and iframe wait
  are calls into `ReportShell`, not a second implementation.
- **FR-002**: Login uses `settings.LOGIN_URL` (fallback
  `settings.DASHBOARD_URL`), `settings.AUTH_FILE`, and the existing SSO
  path. No username or password is hardcoded or added for primary login.
- **FR-003**: After login, `PortalPage` verifies that the control named
  by `settings.PORTAL_ALL_PRODUCTS_LABEL` is visible and clicks it to
  enter the Catalog. The committed default of that setting stays
  `למעבר לקטלוג המוצרים`. This step does not call `page.goto` on
  `PORTAL_CATALOG_URL`.
- **FR-004**: `PortalPage` owns locators for the five tabs `קטלוג`,
  `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, and `אודות`, and for
  the filter `סנן מוצרים לפי סביבה מבצעית`. It can show that all six
  are visible, open each tab, and read operational-environment options
  from the live control without a hardcoded environment list.
  `PORTAL_PERSONAL_AREA_LABEL` defaults to `אזור אישי` and
  `PORTAL_FAQ_LABEL` defaults to `שאלות ותשובות` in
  `config/settings.py` and `.env.example`. `PortalPage` reads those
  two settings for those two tabs. The other three tab labels and the
  filter caption are constants on `PortalPage`. An empty override of
  either setting fails the shell test and names that setting.
- **FR-005**: The expected dashboards live in `data/portal/catalog.yaml`.
  The page does not load that file. The test loads it and passes each
  entry in.
- **FR-006**: The catalog file lists the 13 products already named by
  page objects, with `secondary_auth: true` only on the four products
  that already call `pages/secondary_auth.py`. A row may also set
  optional `internal_title`. This plan does not invent that string for
  any of the 13 rows.
- **FR-007**: `test_portal_login_and_shell_navigation` logs in, verifies
  the landing button, verifies the five tabs and the filter, clicks
  `למעבר לקטלוג המוצרים`, and verifies each shell section opens cleanly.
- **FR-008**: `test_all_dashboards_load_from_catalog` starts from the
  Catalog, opens each configured catalog title, checks that the report
  launched and rendered, and returns through the `קטלוג` tab. It does
  not require the internal report header to equal the catalog title.
  It does not read filters, KPIs, charts, or tables, and it does not
  select an operational environment. For each of the 13 rows it logs
  `catalog_name`, the page URL, and pass or the failure reason.
- **FR-009**: A dashboard launched cleanly when there is no portal
  error page and no error banner, the report iframe is visible, visible
  spinners and skeletons are hidden, and the report rendered. Rendered
  means at least one visible Power BI visual container inside the
  iframe, unless the catalog row sets `internal_title`, in which case
  that phrase is visible in the iframe instead of a title comparison
  against the catalog name. Error banners are alerts or status text for
  403, 404, 500, forbidden, not found, internal server error, or the
  portal profile-error phrases `ReportShell` already recognizes. KPI
  digits are not scanned. A shell section is clean when its tab opened
  and the same banner check passes. A shell section does not require
  an iframe.
- **FR-010**: Assertion messages name the action, the title or section
  or filter caption, and the page URL when the shell can read it.
- **FR-011**: Each user-visible phase is a `validation_step`. Tests use
  the `sanity` marker and the Objective / Preconditions / Test Steps /
  Expected Result docstring used by the other sanity modules.
- **FR-012**: The test builds `PortalPage` on the shared `auth_page`.
  It does not use `bind_dashboard`, because that fixture opens one
  report immediately. It does not add `tests/sanity/conftest.py`.
- **FR-013**: While opening a catalog row with `external_auth: true`,
  `PortalPage` detects a new browser page whose URL contains
  `arcgis.com` and `oauth2/authorize`, clicks `בטל` when that button
  is visible, and otherwise closes the popup page. It then checks the
  main portal tab. Rendered content uses the existing pass reasons.
  A main tab that stays on the ArcGIS Online login or a loading
  indicator, after that popup was cancelled, is
  `external ArcGIS Online authentication required`. The load test
  records that reason, returns through `קטלוג`, and continues. This
  path does not call `bypass_secondary_auth`, does not click `הירשם`,
  and does not read ArcGIS credentials. `browser_session.py` is not
  edited. `מערכת המאי"ה` and `תמ"צ מחסים ציבוריים` set
  `external_auth: true`. The catalog
  title is already that string and is not renamed.

### Key Entities

- **Catalog entry**: One portal product. Fields: `title` (string, the
  catalog card and search text), `secondary_auth` (boolean), optional
  `internal_title` (string), and optional `external_auth` (boolean).
  `internal_title` is checked only when the row sets it. The catalog
  `title` is not compared to the report header. `external_auth` is
  true for `מערכת המאי"ה` and `תמ"צ מחסים ציבוריים`. When that flag
  is absent it is false.
- **Shell tab**: One of `קטלוג`, `אזור אישי`, `כלים נוספים`,
  `שאלות ותשובות`, `אודות`. Identified by that exact label on
  `PortalPage`. Not a report iframe.
- **Landing catalog button**: The post-login control
  `למעבר לקטלוג המוצרים`, read through
  `settings.PORTAL_ALL_PRODUCTS_LABEL`.
- **Operational-environment filter**: The control captioned
  `סנן מוצרים לפי סביבה מבצעית`. Option labels are runtime text, not
  a stored catalog.
- **Clean load**: For a dashboard, no error banner, iframe visible,
  spinner and skeleton hidden, and either a non-empty report visual
  or the row's `internal_title` when that field is set. For a shell
  section, the section rendered and no error banner.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` are not edited.
  Dashboard catalog names stay in `data/portal/catalog.yaml`.
  `אזור אישי` and `שאלות ותשובות` are the defaults of
  `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL`. The other three
  tab labels and the filter caption stay on `PortalPage`. The landing
  button label stays in `settings.PORTAL_ALL_PRODUCTS_LABEL`. `core/`
  does not learn the tabs, the filter, or the catalog file.
- **AC-002**: `PortalPage` inherits `ReportShell`. It does not
  re-implement login, catalog search, iframe wait, visual-load timeout,
  or last-refresh verification. The landing click reuses the existing
  all-products control. It does not copy that locator.
- **AC-003**: The ready locator on `PortalPage` is the row's
  `internal_title` inside the report iframe when that field is set,
  and otherwise a visible Power BI visual container inside that iframe.
  It is not the catalog card name, not a fleet KPI, and not another
  report's widget. The catalog crawl launches through
  `ReportShell` catalog search. It does not treat a generic visual as
  proof that the catalog click can be skipped.
- **AC-004**: `navigate`, `verify_freshness`, and every existing report
  page keep their contracts. This slice does not edit them.
- **AC-005**: The catalog file is Layer 3 data. The page receives an
  entry. It does not parse YAML. `core/` does not load the file.
  Operational-environment names are not added to that file.
- **AC-006**: The shell page lives in `pages/portal/`. It is not a
  report page under `tests/`. No SQL client is added. Root `conftest.py`
  does not import `PortalPage`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/test_portal_navigation.py -m sanity -v`
  passes when the portal session can open the shell and every row in
  `data/portal/catalog.yaml`. `מערכת המאי"ה` counts as handled when its
  report renders after the ArcGIS OAuth popup is cancelled, or when
  the row is recorded as
  `external ArcGIS Online authentication required` and the crawl
  continues. A generic iframe or spinner timeout on that row is not a
  pass.
- **SC-002**: A missing landing button, tab, filter caption, or shell
  section fails with a message that names that label. A dashboard that
  does not launch or render fails with `catalog_name`, the page URL,
  and the reason. A report header that differs from the catalog name
  is not that failure.
- **SC-003**: A run that reaches the assertions does not compare a KPI,
  a filter value, a chart, or a SQL value, and does not require a
  specific operational environment.
- **SC-004**: Fleet smoke is unchanged because `core/portal`,
  `core/components`, and `pages/fleet_dashboard/` are not edited.

## Assumptions

- The operator can reach the same portal the other sanity suites use
  (`LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, `HEADLESS`).
- "20 dashboards" in the original request means the catalog set. The
  repository names 13 catalog products. Additional products are new
  rows in `data/portal/catalog.yaml`, not new titles invented by this
  plan.
- The five tab labels, the landing button, and the filter caption are
  the portal chrome supplied for this replan. They stay reachable from
  the shell header on the landing page and inside the Catalog.
- The `קטלוג` tab stays in the portal chrome while a dashboard is open,
  so the load test can return without a new URL.
- Four products may still pause on the ArcGIS SMS step. That behavior
  belongs to `pages/secondary_auth.py` and is unchanged. The Experience
  Builder popup for `מערכת המאי"ה` is cancelled by `PortalPage` and is
  not that SMS flow.
- The Maya catalog title is already `מערכת המאי"ה`. This slice does
  not rename catalog rows and does not edit `pages/maya_system/`.
- `docs/COVERAGE_CATALOG.md` stays as the fleet measure map. This slice
  adds no measure, slicer, or query.
