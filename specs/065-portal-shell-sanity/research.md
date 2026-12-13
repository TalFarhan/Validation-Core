# Research: Portal Shell Sanity

**Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

All Technical Context items are resolved here. Nothing is left as
NEEDS CLARIFICATION.

## Decision: New spec directory, checkout stays

**Decision**: Plan this slice in `specs/065-portal-shell-sanity` and
repoint `.specify/feature.json`. Leave `specs/064-screen7-filter-read`
and the git checkout (`main`) unchanged.

**Rationale**: Setup resolved the pinned feature, which is Screen 7 and
already has a plan. The user input is a different slice. Spec 062 used
the same rule when `feature.json` pointed at an unrelated feature.

**Alternatives considered**: Rewriting `specs/064-screen7-filter-read/plan.md`
was rejected because that plan belongs to the policy-chip read. Creating
a git branch was rejected because recent slices in this repo keep the
checkout and identify the feature by directory.

## Decision: PortalPage subclasses ReportShell

**Decision**: `pages/portal/portal_page.py` defines `PortalPage(ReportShell)`.
Login calls `page.goto` on `settings.LOGIN_URL` (fallback
`settings.DASHBOARD_URL`) and `ReportShell._ensure_authenticated`.
Catalog listing and dashboard open call `_open_all_products_catalog`
and `_open_dashboard_via_portal_search` / `navigate`. The iframe wait
stays `_wait_for_dashboard_iframe` plus the ready locator.

**Rationale**: Constitution I and IV forbid a second login, catalog
search, or iframe wait. Those methods already exist on `ReportShell`
(`navigate`, `_ensure_authenticated`, `_open_all_products_catalog`,
`_open_dashboard_via_portal_search`, `_catalog_result_locator`,
`_portal_search_box`). `core/portal/page.py` is not edited.

**Alternatives considered**: Putting Personal Area, FAQ, and the 13
titles into `ReportShell` was rejected. Those labels are not generic
chrome the fleet path needs, and titles in `core/` violate principle II.
A page under `tests/` was rejected by principle IV and AC-006.

## Decision: Primary login is the existing session, not new credentials

**Decision**: Do not add username or password settings for portal login.
Use `LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, and `HEADLESS` as
`config/settings.py` and `.env.example` already define them. The root
`auth_page` fixture supplies the browser tab.

**Rationale**: `.env.example` has no portal username or password.
`ReportShell._ensure_authenticated` clicks `התחברות` once, then either
saves storage state or pauses when `MANUAL_LOGIN` is true. Inventing
`USERNAME` / `PASSWORD` would be a second auth design.

**Alternatives considered**: Reading undocumented `PORTAL_USERNAME` and
`PORTAL_PASSWORD` keys was rejected. The secondary ArcGIS email and
password already live in `pages/secondary_auth.py`
(`AGAMIM_SECONDARY_EMAIL`, `AGAMIM_SECONDARY_PASSWORD`) and stay there.

## Decision: The catalog list is the 13 named products

**Decision**: `data/portal/catalog.yaml` lists one row per
`DASHBOARD_SEARCH_TERM` already defined on a page object. The test
iterates that file. It does not assert 20. Internal screens of one
product are not extra rows.

**Rationale**: `docs/PROJECT_GUIDE.md` section 5 and the page classes
name 13 catalog products. Status picture and alerts population share
`ניתוח התרעות`. Authorities screens, hosen screens, and the credit
export page are screens inside a product. The request allows a
configured list. Titles that are not in the repo are not guessed.

**Alternatives considered**: Hardcoding 20 and inventing seven titles
was rejected. Counting every sanity screen (authorities 1–7 and the
rest) was rejected because the request excludes internal dashboard
behavior and says the Catalog is the source.

Products and the secondary-auth flag:

| Title | `secondary_auth` | Where the term is defined |
|-------|------------------|---------------------------|
| `שליטה בניוד` | false | `settings.DASHBOARD_SEARCH_TERM` default; fleet page uses settings |
| `ניתוח התרעות` | false | `pages/alerts_analysis/page.py` |
| `צריכת אשראי` | false | `pages/credit_consumption/credit_consumption_page.py` |
| `תמונת מצב הפסקות חשמל` | false | `pages/power_outages/page.py` |
| `מרס"ל` | false | `pages/marsal/page.py` |
| `הערכת מצב רשויות` | false | `pages/authorities_status/page.py` |
| `תמ"צ חוסן` | false | `pages/hosen_status/page.py` |
| `כשירויות חילוץ במרחב האזרחי` | false | `pages/rescue_capabilities/page.py` |
| `ניתוח פניות הסברה` | false | `pages/public_inquiries/page.py` |
| `תמ"צ אירועים המוניים` | true | `pages/mass_events/page.py` |
| `תמ"צ שליטה - סטטוס הנחיות מצילות חיים` | true | `pages/life_saving_guidelines/page.py` |
| `מערכת המא"יה` | true | `pages/maya_system/page.py` |
| `תמ"צ מחסים ציבוריים` | true | `pages/public_shelters/page.py` |

The four `true` rows are the pages that import `bypass_secondary_auth`.
Fleet's ready visual is the total-vehicles KPI. This shell test does
not use that KPI. Its ready text is the catalog title.

## Decision: Personal Area and FAQ labels are settings

**Decision**: Add `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL`
to `config/settings.py` and `.env.example`, default empty. Catalog
keeps `PORTAL_ALL_PRODUCTS_LABEL` (`למעבר לקטלוג המוצרים`).

**Rationale**: A repo search finds the catalog label and no Personal
Area or FAQ string. Guessing the Hebrew would make the locator fail
for a reason the assertion could not explain. An empty value fails
before the click and names the variable.

**Alternatives considered**: Hardcoding English "Personal Area" and
"FAQ" was rejected because the portal chrome that exists in code is
Hebrew (`למעבר לקטלוג המוצרים`, `התחברות`).

## Decision: Steps are validation_step, not Allure

**Decision**: Wrap each phase in `validation_step` from
`reports/test_run_report.py`. Do not add `allure-pytest` and do not
decorate with `@allure.step`.

**Rationale**: `requirements.txt` lists `pytest`, `pytest-html`,
Playwright, and `pytest-reportportal`. It does not list `allure-pytest`.
No Python module imports `allure`. Current sanity tests
(`tests/sanity/marsal_dashboard/test_dashboard_sanity.py` and the
others) record steps with `validation_step` and a four-part docstring.
ReportPortal is opt-in via `pytest --reportportal` and is already wired
in the root `conftest.py`. Constitution VI is met by the CSV step row,
screenshots, and traces that this session already keeps.

**Alternatives considered**: Adding `allure-pytest` so the new tests
can use `@allure.step` was rejected. It would be a new dependency used
by no other test, and an import of `allure` would fail collection
until that package was installed.

## Decision: auth_page, not bind_dashboard

**Decision**: The tests construct `PortalPage(auth_page)`. They do not
register `bind_dashboard`.

**Rationale**: `tests/helpers/dashboard_fixture.py` `open_report` calls
`navigate` immediately, which searches one `DASHBOARD_SEARCH_TERM` and
waits for that report. Story 1 has to stop on the shell. Root
`conftest.py` `auth_page` is the shared tab without opening a product.
A `tests/sanity/conftest.py` would apply to every sanity package, so
the fixture stays inside the test module.

**Alternatives considered**: `bind_dashboard(PortalPage)` was rejected
because it opens a report before Personal Area and FAQ run.

## Decision: Clean load ignores KPI digits

**Decision**: After the iframe and the title are visible, hide visible
nodes matching `[class*='spinner'], [class*='skeleton'], [aria-busy='true']`
inside the report iframe. Fail on a visible error banner: `role=alert`,
or visible text that is an HTTP status banner (`403`, `404`, `500`,
Forbidden, Not Found, Internal Server Error) or a portal profile error
(`אירעה שגיאה בטעינת הפרופיל`, `Failed to get user`, `fetch failed`).
Do not search the whole iframe for the digits 403, 404, or 500.

**Rationale**: The user asked for a clean container, not widget data.
A KPI value of 500 would false-fail a full-text scan. The spinner
selector matches the one already used on report pages
(`[class*='spinner'], [aria-busy='true']`); the skeleton class is added
only on `PortalPage` because the user named skeletons and Layer 0 is
not edited. Profile-error phrases are the ones `ReportShell._is_portal_profile_error`
already uses.

**Alternatives considered**: Editing `ReportShell` to grow a shared
banner helper was rejected. Fleet's load path must stay behaviorally
the same, and principle VII says not to add unused generic APIs.
Calling `verify_freshness` was rejected because freshness is report
data, not shell load.

## Decision: Gated products call the existing secondary-auth helper

**Decision**: When the catalog entry has `secondary_auth: true`,
`PortalPage._bypass_secondary_auth` calls
`pages.secondary_auth.bypass_secondary_auth`. Otherwise it stays a
no-op. `navigate` already calls the hook.

**Rationale**: Mass events, life-saving guidelines, Maya, and public
shelters show an ArcGIS gate after the catalog click. The helper is
already the shared implementation and is a no-op when the gate is
absent. Copying it into `PortalPage` or into `core/` is forbidden.

**Alternatives considered**: Skipping those four products was rejected
because they are catalog products the shell is supposed to open.
Reimplementing the SMS pause was rejected.

## Best practices applied

- Page objects own locators. The test owns the YAML load and the
  assertions' step names, matching `tests/sanity/marsal_dashboard/`.
- Settings own environment text. The page reads `settings`, not
  `os.getenv`, matching `config/settings.py`.
- Timeouts stay on `BasePage` / `ReportShell` (`self.timeout` from
  `DEFAULT_TIMEOUT`). No `time.sleep` and no `networkidle`.
- Failure text includes the title and `_page_debug_summary()` so the
  HTML report and the CSV row identify the product.
