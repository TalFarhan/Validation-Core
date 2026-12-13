# Feature Specification: Portal Shell Sanity

**Feature Branch**: `main` (spec directory `065-portal-shell-sanity`; git checkout stays put)

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: automated Pytest sanity for the portal shell — login, Catalog, Personal Area, and FAQ — then open every configured catalog dashboard and confirm it loads, without checking dashboard data, filters, or BI widgets.

## Clarifications

### Session 2026-12-10

- Q: Which feature directory and git checkout? → A: New directory
  `specs/065-portal-shell-sanity`. `.specify/feature.json` is
  repointed here. Checkout stays `main`. Spec 064 is the Screen 7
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
- Q: Are Personal Area and FAQ labels already in the repo? → A: No.
  Catalog already uses `PORTAL_ALL_PRODUCTS_LABEL`. Personal Area and
  FAQ come from new settings `PORTAL_PERSONAL_AREA_LABEL` and
  `PORTAL_FAQ_LABEL`. Empty values fail with a message that names the
  variable. The plan does not guess the Hebrew.
- Q: Does this suite use `@allure.step`? → A: No. `allure-pytest` is
  not in `requirements.txt`, and no module imports `allure`. Steps go
  through `validation_step`, which is what the sanity suites record
  today. ReportPortal stays opt-in.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Login and shell sections (Priority: P1)

A validation author logs into the portal, opens Personal Area, opens
FAQ, and opens the Catalog. Each section renders. None of them shows an
HTTP or empty error banner. The Catalog lists every dashboard in the
configured catalog file.

**Why this priority**: The shell is the front door for every report
suite. A broken Catalog, Personal Area, or FAQ blocks later dashboard
work and is not covered by a single-report smoke test.

**Independent Test**: `pytest tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation -m sanity -v`

**Acceptance Scenarios**:

1. **Given** `LOGIN_URL` and a reusable auth file (or one interactive
   SSO completion when `MANUAL_LOGIN` is true),
   **When** the portal test logs in,
   **Then** the browser is past the login landing and the assertion
   names the URL and title if it is still on login.
2. **Given** an authenticated shell,
   **When** Personal Area is opened,
   **Then** the section is visible and no error banner is shown.
3. **Given** an authenticated shell,
   **When** FAQ is opened,
   **Then** the section is visible and no error banner is shown.
4. **Given** the configured catalog file,
   **When** the Catalog is opened,
   **Then** each configured title is visible as a catalog result.

---

### User Story 2 - Every configured dashboard opens (Priority: P1)

A validation author opens each catalog product from the Catalog, checks
that its title is visible and the report container loaded cleanly, then
returns to the Catalog for the next product.

**Why this priority**: Report suites prove one product in depth. Nothing
today walks the whole catalog for a clean load.

**Independent Test**: `pytest tests/sanity/test_portal_navigation.py::test_all_dashboards_load_from_catalog -m sanity -v`

**Acceptance Scenarios**:

1. **Given** a catalog entry with a title,
   **When** that product is opened,
   **Then** the same title is visible and the report iframe is visible.
2. **Given** the report iframe is up,
   **When** load is checked,
   **Then** visible spinners and skeletons are gone, and no error
   banner for 403, 404, 500, or an empty error state is shown.
3. **Given** a product that uses the ArcGIS gate,
   **When** it is opened,
   **Then** the existing secondary-auth helper runs and is a no-op when
   that gate is already passed.
4. **Given** the product was checked,
   **When** the test continues,
   **Then** it is back on the Catalog before the next title.

---

### Edge Cases

- `PORTAL_PERSONAL_AREA_LABEL` or `PORTAL_FAQ_LABEL` is empty: the test
  fails before the click and names the missing variable.
- The auth file is missing and `MANUAL_LOGIN` is false (or the browser
  is headless): login fails with the existing `ReportShell` message. No
  second click loop is added.
- A catalog title is absent: the failure names that title.
- A dashboard iframe never appears, or the title never appears: the
  failure names the title and the page URL.
- A visible spinner or skeleton stays until the page timeout: the
  failure names the title.
- An error banner is visible: the failure quotes the banner text and
  the title. A number inside a report visual is not an error banner.
- Four products can show the ArcGIS gate. The shared helper already
  pauses for an SMS code when that gate is actually shown. This slice
  does not add a new OTP path.
- The catalog file is empty: the load test fails before opening
  anything.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Add `PortalPage` in `pages/portal/portal_page.py`. It
  subclasses `ReportShell`. Login, catalog search, and iframe wait are
  calls into `ReportShell`, not a second implementation.
- **FR-002**: Login uses `settings.LOGIN_URL` (fallback
  `settings.DASHBOARD_URL`), `settings.AUTH_FILE`, and the existing SSO
  path. No username or password is hardcoded or added for primary login.
- **FR-003**: Catalog navigation uses `settings.PORTAL_ALL_PRODUCTS_LABEL`
  and `settings.PORTAL_CATALOG_URL` through the existing catalog opener.
- **FR-004**: Personal Area and FAQ use
  `settings.PORTAL_PERSONAL_AREA_LABEL` and
  `settings.PORTAL_FAQ_LABEL`, documented in `.env.example` and read in
  `config/settings.py`.
- **FR-005**: The expected dashboards live in `data/portal/catalog.yaml`.
  The page does not load that file. The test loads it and passes each
  entry in.
- **FR-006**: The catalog file lists the 13 products already named by
  page objects, with `secondary_auth: true` only on the four products
  that already call `pages/secondary_auth.py`.
- **FR-007**: `test_portal_login_and_shell_navigation` logs in, checks
  Personal Area and FAQ, and checks that the Catalog shows every
  configured title.
- **FR-008**: `test_all_dashboards_load_from_catalog` opens each
  configured title, checks title plus a clean load, and returns to the
  Catalog. It does not read filters, KPIs, charts, or tables.
- **FR-009**: Clean load means the report iframe is visible, visible
  spinners and skeletons are hidden, and no error banner is visible.
  Error banners are alerts or status text for 403, 404, 500, forbidden,
  not found, internal server error, or the portal profile-error
  phrases `ReportShell` already recognizes. KPI digits are not scanned.
- **FR-010**: Assertion messages name the action, the title or section,
  and the page URL when the shell can read it.
- **FR-011**: Each user-visible phase is a `validation_step`. Tests use
  the `sanity` marker and the Objective / Preconditions / Test Steps /
  Expected Result docstring used by the other sanity modules.
- **FR-012**: The test builds `PortalPage` on the shared `auth_page`.
  It does not use `bind_dashboard`, because that fixture opens one
  report immediately. It does not add `tests/sanity/conftest.py`.

### Key Entities

- **Catalog entry**: One portal product. Fields: `title` (string, the
  catalog search text), `secondary_auth` (boolean).
- **Shell section**: Personal Area or FAQ. Identified by the label in
  settings. Not a report iframe.
- **Clean load**: Iframe visible, spinner and skeleton hidden, no error
  banner, catalog title visible.

## Architectural Constraints *(mandatory for core/portal and page-object work)*

- **AC-001**: `core/portal` and `core/components` are not edited.
  Dashboard titles stay in `data/portal/catalog.yaml`. Personal Area
  and FAQ labels stay in settings. `core/` does not learn them.
- **AC-002**: `PortalPage` inherits `ReportShell`. It does not
  re-implement login, catalog search, iframe wait, visual-load timeout,
  or last-refresh verification.
- **AC-003**: The ready locator on `PortalPage` is the catalog title
  inside the report iframe for the entry being opened. It is not a
  fleet KPI and not another report's widget.
- **AC-004**: `navigate`, `verify_freshness`, and every existing report
  page keep their contracts. This slice does not edit them.
- **AC-005**: The catalog file is Layer 3 data. The page receives an
  entry. It does not parse YAML. `core/` does not load the file.
- **AC-006**: The shell page lives in `pages/portal/`. It is not a
  report page under `tests/`. No SQL client is added. Root `conftest.py`
  does not import `PortalPage`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `pytest tests/sanity/test_portal_navigation.py -m sanity -v`
  passes when the portal session can open the shell and every row in
  `data/portal/catalog.yaml`.
- **SC-002**: Personal Area, FAQ, and each catalog title fail with a
  message that names the section or title.
- **SC-003**: A run that reaches the assertions does not compare a KPI,
  a filter, a chart, or a SQL value.
- **SC-004**: Fleet smoke is unchanged because `core/portal`,
  `core/components`, and `pages/fleet_dashboard/` are not edited.

## Assumptions

- The operator can reach the same portal the other sanity suites use
  (`LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, `HEADLESS`).
- "20 dashboards" in the request means the catalog set. The repository
  names 13 catalog products. Additional products are new rows in
  `data/portal/catalog.yaml`, not new titles invented by this plan.
- Personal Area and FAQ stay reachable from the portal chrome after
  login. If a section navigates away, the next catalog open uses the
  existing catalog control or `PORTAL_CATALOG_URL`.
- Four products may still pause on the ArcGIS SMS step. That behavior
  belongs to `pages/secondary_auth.py` and is unchanged.
- `docs/COVERAGE_CATALOG.md` stays as the fleet measure map. This slice
  adds no measure, slicer, or query.
