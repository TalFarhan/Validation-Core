# Quickstart: Portal Shell Sanity

**Date**: 2026-12-14 | **Branch**: `test/portal-smoke` (planning does not switch the checkout)

## What this slice checks

A sanity test that logs into the portal, proves the post-login shell,
then opens each product in `data/portal/catalog.yaml` by its catalog
card and checks that the Power BI report mounted and rendered. It does
not read dashboard data, and it does not require the report header to
equal the catalog name.

After login the landing screen shows `למעבר לקטלוג המוצרים`. The top
bar shows `קטלוג`, `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`,
`אודות`, and `סנן מוצרים לפי סביבה מבצעית`. Personal Area and FAQ come
from `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL`, whose defaults
are those two strings. The shell test clicks the landing button and
opens each of the five sections. The load test returns from each
dashboard through the `קטלוג` tab.

A dashboard passes when the catalog click leaves no error banner, the
report iframe is visible, spinners are gone, and a Power BI visual
container is visible. If that row sets `internal_title`, that phrase
is the content check instead. Each row logs `catalog_name`, the page
URL, and pass or the failure reason.

`מערכת המאי"ה` is already the catalog title and sets
`external_auth: true`. Opening it can show a separate page at
`arcgis.com/sharing/rest/oauth2/authorize` (`כניסה ל-ArcGIS`, with
`בטל` and `הירשם`) while the main tab shows a loading indicator.
`PortalPage` clicks `בטל` or closes that popup. If the main tab then
renders, the row passes as a rendered report. If it stays on that
login, the log reason is
`external ArcGIS Online authentication required`, and the crawl still
returns through `קטלוג` and opens the rest of the file. The suite
does not sign in on that popup.

## Files

Touch:

- `pages/portal/portal_page.py` — shell labels from settings plus page constants, catalog-card launch, render check, status log, `קטלוג` return, and the ArcGIS OAuth cancel when `external_auth` is true.
- `tests/sanity/test_portal_navigation.py` — the two tests follow that shell and the render check.
- `config/settings.py` — default `PORTAL_PERSONAL_AREA_LABEL` to `אזור אישי` and `PORTAL_FAQ_LABEL` to `שאלות ותשובות`. Do not delete them.
- `.env.example` — the same two defaults, not empty.
- `data/portal/catalog.yaml` — English comment that `internal_title` and `external_auth` are optional. `external_auth: true` only on `מערכת המאי"ה`. Titles stay as they are.

Leave:

- `browser_session.py` (`oauth` stays a Microsoft SSO hint)
- `pages/secondary_auth.py`
- `pages/maya_system/`
- `pages/portal/__init__.py`
- `core/portal/`
- `core/components/`
- `conftest.py`
- `tests/helpers/`
- every report page, every other sanity module, and golden files
- `specs/064-screen7-filter-read/`
- `docs/COVERAGE_CATALOG.md`
- `PORTAL_ALL_PRODUCTS_LABEL` (default stays `למעבר לקטלוג המוצרים`)

## Preconditions

- Windows workstation. Chromium from the existing root fixtures.
- Python 3.11 with the repo venv (`.\venv\Scripts\python.exe`), pytest, PyYAML, and Playwright.
- `.env` already used by the other sanity suites: `LOGIN_URL`,
  `PORTAL_CATALOG_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, `HEADLESS`.
- If `.env` still sets `PORTAL_PERSONAL_AREA_LABEL` or `PORTAL_FAQ_LABEL`
  to empty, set them to `אזור אישי` and `שאלות ותשובות`, or delete those
  lines so the settings defaults apply. An empty value overrides the
  default.
- Do not add a portal username or password. Primary login stays the
  saved auth file and the existing `התחברות` click.
- Do not put operational-environment names in the catalog file or on
  the page. The filter caption is fixed. Option text is whatever the
  control shows. The tests do not select an option.
- Do not add `internal_title` unless the report header for that row is
  known. The crawl passes without it when the visual container renders.
- Do not switch git branches for this plan.

The four products marked `secondary_auth: true` may still show the
in-portal ArcGIS gate. `מערכת המאי"ה` additionally sets
`external_auth: true`. That flag cancels the ArcGIS Online OAuth
popup. It does not type an ArcGIS Online password and it does not
click `הירשם`. The other three gated products do not set
`external_auth`.

## Run

This planning command does not start the browser. After implementation,
from the repo root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py -m sanity -v
```

Both tests must run and pass:

- `test_portal_login_and_shell_navigation`
- `test_all_dashboards_load_from_catalog` (all 13 catalog rows, including `מערכת המאי"ה` after its OAuth popup is cancelled)

One story at a time:

```powershell
.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation -m sanity -v
.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py::test_all_dashboards_load_from_catalog -m sanity -v
```

ReportPortal stays opt-in: add `--reportportal` only when `RP_API_KEY`
is already configured. Do not put that key in the spec or the catalog
file.

`tasks.md` in this directory still describes the previous shell,
including deleting the two label settings and requiring the catalog
title inside the report. Regenerate it with `/speckit-tasks` before
implementing this replan.

## What a failure should say

- Login still on the login page: the message includes the URL.
- Landing button missing: the message names `למעבר לקטלוג המוצרים`.
- A tab or the filter missing: the message names that label
  (`קטלוג`, `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות`,
  or `סנן מוצרים לפי סביבה מבצעית`).
- Personal Area or FAQ setting empty: the message names
  `PORTAL_PERSONAL_AREA_LABEL` or `PORTAL_FAQ_LABEL`.
- A shell section did not render: the message names the section.
- Dashboard did not launch or render: the message includes
  `catalog_name`, `url`, and `reason`.
- Error banner: the message quotes the banner and names the catalog
  title or the section.
- Return from a dashboard missed the tab: the message names `קטלוג`.

The tests do not fail because the report header differs from the
catalog card. They do not fail because an environment option was
absent, and they do not select one. Fleet smoke is not part of this
gate. Layer 0 is not modified.

A passing load row is a UI log line:

`catalog_name='...' url='...' status=pass reason='report rendered'`

or `reason='internal title visible'` when that row set `internal_title`.

`מערכת המאי"ה` may instead log:

`catalog_name='מערכת המאי"ה' url='...' status=pass reason='external ArcGIS Online authentication required'`

That line means the authorize popup was cancelled and the main tab
stayed on the ArcGIS Online login or its loading indicator. A generic
`iframe not visible` or `spinner still visible` on that row is not
this outcome. The following catalog rows still run.
