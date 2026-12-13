# Implementation Plan: Portal Shell Sanity

**Branch**: `main` (git checkout stays; spec directory `065-portal-shell-sanity`) | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/065-portal-shell-sanity/spec.md`

**Note**: This plan is filled by `/speckit-plan`. The formal `tasks.md` is produced by `/speckit-tasks`.

`.specify/feature.json` was pinned to `specs/064-screen7-filter-read`.
That slice is the Screen 7 policy-chip read and already has a plan.
This command's input is the portal shell sanity test, so planning created
`specs/065-portal-shell-sanity/` and repointed `feature.json` here.
Spec 064 is not edited. Planning does not switch the git checkout.

## Summary

Add one portal-shell sanity module. It logs in through the existing
Playwright session, opens Personal Area, FAQ, and the Catalog, then
opens every catalog product the repository already names and checks
that the product loaded. It does not read filters, KPIs, charts,
tables, or SQL.

`PortalPage` in `pages/portal/portal_page.py` subclasses `ReportShell`.
Login, catalog search, and the iframe wait stay on Layer 0 and are
called, not copied. The expected products live in
`data/portal/catalog.yaml` (13 titles). The test loads that file. The
page does not. Personal Area and FAQ labels are new settings because
those strings are not in the repo today. Catalog already uses
`PORTAL_ALL_PRODUCTS_LABEL`.

Steps use `validation_step`. `allure-pytest` is not a dependency of this
repository. `core/portal` and `core/components` are not edited.

## Technical Context

**Language/Version**: Python 3.11+. Playwright sync API. Settings from `config/settings.py` and `.env` via the existing loader.

**Primary Dependencies**: `pytest`, Playwright, PyYAML, the shared `auth_page` fixture, `ReportShell`, `validation_step` from `reports/test_run_report.py`, and `bypass_secondary_auth` from `pages/secondary_auth.py` for the four gated products. No new package. No SQL client. `allure-pytest` is not added.

**Storage**: `data/portal/catalog.yaml`. The page does not load it. Primary auth remains `AUTH_FILE` (`auth_state.json`). No new credential file.

**Testing**:

- Gate: `pytest tests/sanity/test_portal_navigation.py -m sanity -v`
- Marker `sanity`. Verbosity `-v` is already in `pytest.ini` `addopts` and is repeated on the command.
- The test uses `auth_page`. It does not call `bind_dashboard`, which would open one report before the shell checks.
- Fleet smoke is not a gate. `core/portal`, `core/components`, and `pages/fleet_dashboard/` stay as they are.
- Existing sanity suites are not a gate and are not edited.

**Target Platform**: Windows workstation (PowerShell), Chromium against the organizational Power BI portal through the existing root browser fixtures.

**Project Type**: Internal validation framework. Shell page `pages/portal/portal_page.py`. Catalog list `data/portal/catalog.yaml`. Sanity module `tests/sanity/test_portal_navigation.py`.

**Performance Goals**: N/A. One login, two shell sections, one catalog listing pass, then one open per configured product with a return to the Catalog. Waits use the page timeout and Playwright `expect`. No new fixed delays and no `networkidle`.

**Constraints**:

- Do not edit `core/portal/page.py` or anything under `core/components/`.
- Do not copy `_ensure_authenticated`, `_open_all_products_catalog`, `_open_dashboard_via_portal_search`, or `_wait_for_dashboard_iframe`.
- Do not add primary-login username or password keys. Read `LOGIN_URL`, `DASHBOARD_URL`, `PORTAL_CATALOG_URL`, and `PORTAL_ALL_PRODUCTS_LABEL` from settings.
- Personal Area and FAQ labels are `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL`. Empty means fail with the variable name. Do not invent the Hebrew in code.
- The catalog file is the 13 search terms already on the page objects. `secondary_auth: true` only for mass events, life-saving guidelines, Maya, and public shelters. Do not add authorities screens, hosen screens, or the alerts population page as extra products.
- Do not assert the number 20. Iterate the file.
- Title check is the catalog title visible on the page or in the iframe. Do not wait on a fleet KPI or any other report widget.
- Error check is a visible banner or status, not a scan of every number in the iframe.
- Do not add `tests/sanity/conftest.py`. Do not import `PortalPage` from root `conftest.py`. Do not import a report page from the portal test.
- Do not edit spec 064, other report pages, or their golden files.
- Keep the `sanity` marker, `validation_step`, and the four-part docstring.

**Scale/Scope**:

| Path | Change | Purpose |
|------|--------|---------|
| `pages/portal/__init__.py` | NEW | Export `PortalPage`. |
| `pages/portal/portal_page.py` | NEW | Shell actions on top of `ReportShell`. |
| `data/portal/catalog.yaml` | NEW | 13 catalog titles and the secondary-auth flag. |
| `tests/sanity/test_portal_navigation.py` | NEW | Two sanity tests. Loads the YAML. |
| `config/settings.py` | EDIT | `PORTAL_PERSONAL_AREA_LABEL`, `PORTAL_FAQ_LABEL`. |
| `.env.example` | EDIT | Document those two variables, empty, with a comment. No secrets. |
| `core/portal/` | NONE | |
| `core/components/` | NONE | |
| `tests/helpers/` | NONE | |
| `conftest.py` | NONE | |
| `docs/COVERAGE_CATALOG.md` | NONE | No measure, slicer, or query change. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Layered portal (I)**: PASS. `PortalPage` subclasses `ReportShell`. Login, catalog search, and iframe wait are the Layer 0 methods. A new report is not added. The shell page is not a copy of the SSO flow.
- **Zero domain leakage (II, NON-NEGOTIABLE)**: PASS. The 13 titles and the secondary-auth flags stay in `data/portal/catalog.yaml`. Personal Area and FAQ labels stay in settings. `core/` is not edited and does not load the YAML. Root `conftest.py` does not import `PortalPage`. The portal test does not import a report page.
- **Existing tests are the contract (III, NON-NEGOTIABLE)**: PASS. `navigate` and `verify_freshness` keep their contracts. No existing test module is edited. Fleet smoke is required when Layer 0 or the fleet navigation surface changes. This plan changes neither.
- **Page object discipline (IV)**: PASS. Tests call `PortalPage`. Locators for Personal Area, FAQ, the error banner, and the spinner stay on that page. Catalog search and the iframe stay on `ReportShell`.
- **Warehouse as source of truth (V)**: PASS for this slice. The check is portal chrome and a clean container, not UI versus SQL. No business SQL is added. Layer 0 stays free of SQL.
- **Observability (VI)**: PASS. `validation_step` records each phase on the CSV run report. The shared session still takes screenshots and traces on failure. ReportPortal stays opt-in. `allure-pytest` is absent from `requirements.txt` and is not introduced. Assertion text names the section or title.
- **Extract shared behavior only (VII)**: PASS. Spinner, skeleton, and error-banner checks are shell assertions for this test. They are not moved into `ReportShell`, because the fleet ready path already has its own wait and must not gain a new banner policy. `tests/helpers/` does not gain a portal module. Secondary auth stays in `pages/secondary_auth.py`.

**Post-design re-check**: PASS. The design adds one shell page, one catalog file, one test module, and two settings. It does not edit `core/portal`, `core/components`, root `conftest.py`, spec 064, or any report page. Login remains the existing SSO session. The catalog count is the 13 named products. Personal Area and FAQ labels stay outside `core/` and outside the page as hardcoded Hebrew.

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
└── tasks.md              # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
config/settings.py
  # EDIT: PORTAL_PERSONAL_AREA_LABEL, PORTAL_FAQ_LABEL
.env.example
  # EDIT: document the two labels, empty
data/portal/catalog.yaml
  # NEW: 13 products
pages/portal/__init__.py
  # NEW
pages/portal/portal_page.py
  # NEW: PortalPage(ReportShell)
tests/sanity/test_portal_navigation.py
  # NEW: two sanity tests, YAML loaded here
core/portal/
  # NONE
core/components/
  # NONE
conftest.py
  # NONE — auth_page already exists
```

**Structure Decision**: Shell behavior that Layer 0 already owns is
called from `PortalPage`. Shell behavior Layer 0 does not own (Personal
Area, FAQ, the banner check, the catalog list) stays on `PortalPage`
and in `data/portal/` plus settings. The test module sits at the path
requested, `tests/sanity/test_portal_navigation.py`, with no new
`tests/sanity/conftest.py`, so other sanity packages do not gain a
portal fixture.

## Complexity Tracking

No constitution violations. The table is empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| | | |
