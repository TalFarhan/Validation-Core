# Quickstart: Portal Shell Sanity

**Date**: 2026-12-10 | **Branch**: `main` (checkout stays)

## What this slice adds

A sanity test that logs into the portal, opens Personal Area, FAQ, and
the Catalog, then opens each product in `data/portal/catalog.yaml` and
checks that the container loaded. It does not read dashboard data.

## Files

Touch:

- `pages/portal/__init__.py` — export `PortalPage`.
- `pages/portal/portal_page.py` — `PortalPage(ReportShell)`.
- `data/portal/catalog.yaml` — 13 catalog titles.
- `tests/sanity/test_portal_navigation.py` — two tests.
- `config/settings.py` — `PORTAL_PERSONAL_AREA_LABEL`, `PORTAL_FAQ_LABEL`.
- `.env.example` — document those two names, left empty.

Leave:

- `core/portal/`
- `core/components/`
- `conftest.py`
- `tests/helpers/`
- every report page and golden file
- `specs/064-screen7-filter-read/`
- `docs/COVERAGE_CATALOG.md`

## Preconditions

- Windows workstation. Chromium from the existing root fixtures.
- Python 3.11 with the repo's pytest, PyYAML, and Playwright dependencies.
- `.env` already used by the other sanity suites: `LOGIN_URL`,
  `PORTAL_CATALOG_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, `HEADLESS`.
- Set `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL` to the visible
  control names before the shell test. Empty values fail on purpose.
- Do not add a portal username or password. Primary login stays the
  saved auth file and the existing `התחברות` click.
- Do not switch git branches.

The four products marked `secondary_auth: true` use
`pages/secondary_auth.py`. When that ArcGIS gate is already passed, the
helper returns. When it is not, the existing SMS pause still applies.

## Run

```powershell
pytest tests/sanity/test_portal_navigation.py -m sanity -v
```

One story at a time:

```powershell
pytest tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation -m sanity -v
pytest tests/sanity/test_portal_navigation.py::test_all_dashboards_load_from_catalog -m sanity -v
```

ReportPortal stays opt-in: add `--reportportal` only when `RP_API_KEY`
is already configured. Do not put that key in the spec or the catalog
file.

## What a failure should say

- Login still on the landing page: the message includes the URL.
- Missing shell label: the message names `PORTAL_PERSONAL_AREA_LABEL`
  or `PORTAL_FAQ_LABEL`.
- Missing catalog card: the message names the title.
- Dashboard did not load: the message names the title and the URL.
- Error banner: the message quotes the banner and names the title.

Fleet smoke is not part of this gate. Layer 0 is not modified.
