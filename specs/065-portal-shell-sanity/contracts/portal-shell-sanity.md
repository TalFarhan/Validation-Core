# Contract: Portal Shell Sanity

**Feature**: `065-portal-shell-sanity` | **Date**: 2026-12-10

Screen 7, every report page, `core/portal`, `core/components`, root
`conftest.py`, and `tests/helpers/` stay unchanged. No SQL client is
added. The portal test does not import a report page.

## Settings

`config/settings.py` gains:

| Attribute | Environment | Default |
|-----------|-------------|---------|
| `PORTAL_PERSONAL_AREA_LABEL` | `PORTAL_PERSONAL_AREA_LABEL` | `""` |
| `PORTAL_FAQ_LABEL` | `PORTAL_FAQ_LABEL` | `""` |

`.env.example` documents both under the portal block, value empty, with
a comment that the value is the visible control name. No secret is
added. Existing `LOGIN_URL`, `DASHBOARD_URL`, `PORTAL_CATALOG_URL`,
`PORTAL_ALL_PRODUCTS_LABEL`, `AUTH_FILE`, `MANUAL_LOGIN`, and
`HEADLESS` stay the login and catalog inputs.

## Catalog file

`data/portal/catalog.yaml`

`dashboards` is the list in `data-model.md`. Thirteen rows. The test
module loads it with `yaml.safe_load`. The page does not open the file.

Loader failures:

- File missing or not a mapping: `data/portal/catalog.yaml could not be loaded: ...`
- `dashboards` missing or empty: `data/portal/catalog.yaml has no dashboards`
- A row without a non-empty `title` or without a boolean
  `secondary_auth`: `data/portal/catalog.yaml row <n>: title and secondary_auth are required`

## Page

`pages/portal/portal_page.py`

Class `PortalPage` inherits `ReportShell`.

| Rule | Value |
|------|--------|
| `self.url` | `settings.LOGIN_URL or settings.DASHBOARD_URL` |
| Ready locator | `_iframe_phrase_locator` of the title currently being opened |
| Secondary auth | `bypass_secondary_auth(self.page)` only when the current entry says so |
| Open one product | `navigate(force_reload=True)` after the title is set on the instance |
| Catalog chrome | `_open_all_products_catalog` |
| Catalog result | `_catalog_result_locator(title)` after filling `_portal_search_box` |

`pages/portal/__init__.py` exports `PortalPage`.

The class does not define a username, a password, a KPI title, or a
filter name. It does not call `verify_freshness`.

### `login(self) -> None`

1. `page.goto(self.url, wait_until="domcontentloaded")`.
2. Call `_ensure_authenticated`.
3. Assert the page is not a login page. Message:
   `Portal login did not leave the login page. ` plus
   `_page_debug_summary()`.

Does not search the catalog and does not wait for a report visual.

### `open_personal_area(self) -> None` and `open_faq(self) -> None`

Read the matching setting. If it is empty, raise `AssertionError` with
`PORTAL_PERSONAL_AREA_LABEL is empty` or `PORTAL_FAQ_LABEL is empty`.

Locate the control the same way Layer 0 locates the all-products
control (link, button, label, title, aria-label, text), using the
setting as the name. Click it. Then assert the section is up:

- The label is still visible, or a heading with that name is visible.
- `assert_no_error_banner` passes.
- This section does not require a report iframe.

If the control is not on the current view, call
`_open_all_products_catalog` once and look again. A second miss fails
with the label and `_page_debug_summary()`.

### `assert_catalog_lists(self, titles: list[str]) -> None`

Call `_open_all_products_catalog`. For each title, fill the existing
search box, press Enter, and require `_catalog_result_locator(title)`
to be visible within the page timeout. Clear the search before the next
title. Failure: `Catalog is missing {title!r}. ` plus
`_page_debug_summary()`.

### `open_dashboard(self, title: str, *, secondary_auth: bool) -> None`

Set the instance search term and the ready phrase to `title`. Remember
`secondary_auth` for `_bypass_secondary_auth`. Call
`navigate(force_reload=True)`. On `LoadTimeoutError`, raise
`AssertionError`: `Dashboard {title!r} did not show its title. ` plus
`_page_debug_summary()`.

### `assert_dashboard_loaded(self, title: str) -> None`

1. Report iframe is visible. Otherwise:
   `Dashboard {title!r} iframe was not visible. ` plus the debug summary.
2. `title` is visible on the page or in the iframe. Otherwise:
   `Dashboard title {title!r} was not visible after open. ` plus the
   debug summary.
3. In the iframe, a visible spinner or skeleton
   (`[class*='spinner'], [class*='skeleton'], [aria-busy='true']`)
   is waited to hidden with the page timeout. A missing match is
   success. A match that stays visible fails with
   `Dashboard {title!r} still shows a loading spinner or skeleton.`
4. `assert_no_error_banner(title)` passes.

No `sleep`, no `wait_for_timeout`, no `networkidle`.

### `assert_no_error_banner(self, context: str) -> None`

Look at visible `role=alert` nodes and visible status text on the page
and, when an iframe exists, inside it. Fail when the visible text
contains any of:

- `403`, `404`, `500` as banner text (the node's own text, not a
  substring hunt across the report body)
- `Forbidden`, `Not Found`, `Internal Server Error`
- `אירעה שגיאה בטעינת הפרופיל`, `Failed to get user`, `fetch failed`
- `אירעה שגיאה`

Message: `Error banner while checking {context!r}: {banner!r}. ` plus
`_page_debug_summary()`.

Do not treat a KPI or table cell whose digits happen to include 403,
404, or 500 as a banner. The node has to be an alert or a short status
message, not an arbitrary visual.

### `back_to_catalog(self) -> None`

Call `_open_all_products_catalog`. Failure uses that method's existing
catalog message.

### `_report_ready_locator(self)`

Return `_iframe_phrase_locator` for the title set by `open_dashboard`.
If `open_dashboard` has not set one, raise `AssertionError`:
`PortalPage ready locator requested before a dashboard title was set.`

### `_bypass_secondary_auth(self) -> None`

When the current entry has `secondary_auth`, call
`bypass_secondary_auth(self.page)`. Otherwise return. Do not read
`AGAMIM_SECONDARY_EMAIL` or `AGAMIM_SECONDARY_PASSWORD` here.

## Tests

`tests/sanity/test_portal_navigation.py`

Uses `auth_page` from the root conftest. Builds `PortalPage` in the
test. Marker `sanity`. Each phase is a `with validation_step(...)`.
Docstring on each test has Objective, Preconditions, Test Steps, and
Expected Result, same shape as
`tests/sanity/marsal_dashboard/test_dashboard_sanity.py`.

No `tests/sanity/conftest.py`. No `bind_dashboard`.

### `test_portal_login_and_shell_navigation`

1. `login`
2. `open_personal_area`
3. `open_faq`
4. `assert_catalog_lists` with the titles from `data/portal/catalog.yaml`

### `test_all_dashboards_load_from_catalog`

1. `login`
2. For each catalog row, in file order, one `validation_step` named with
   the title:
   - `open_dashboard(title, secondary_auth=flag)`
   - `assert_dashboard_loaded(title)`
   - `back_to_catalog`

The test does not call filter, KPI, chart, or table methods. It does
not open a second screen inside a product.

## Out of scope

- Editing `core/portal/page.py` or `core/components/`
- Editing any file under `pages/<report>/` other than adding
  `pages/portal/`
- Golden YAML for report data, `docs/COVERAGE_CATALOG.md`, and SQL
- Asserting that the catalog length is 20
- `@allure.step` and a new `allure-pytest` dependency
