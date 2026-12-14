# Contract: Portal Shell Sanity

**Feature**: `065-portal-shell-sanity` | **Date**: 2026-12-14

Screen 7, every report page, `core/portal`, `core/components`, root
`conftest.py`, other sanity modules, and `tests/helpers/` stay
unchanged. No SQL client is added. The portal test does not import a
report page. Inline comments in the edited files stay English.

## Settings

`config/settings.py` and `.env.example` keep these two attributes and
set their defaults:

| Attribute | Default |
|-----------|---------|
| `PORTAL_PERSONAL_AREA_LABEL` | `אזור אישי` |
| `PORTAL_FAQ_LABEL` | `שאלות ותשובות` |

The settings comment stays English and says these defaults are the
visible Personal Area and FAQ tab labels. An empty environment value
still wins over the default, and the shell test fails naming that
setting.

No other variables are added. Existing `LOGIN_URL`, `DASHBOARD_URL`,
`PORTAL_CATALOG_URL`, `PORTAL_ALL_PRODUCTS_LABEL`, `AUTH_FILE`,
`MANUAL_LOGIN`, and `HEADLESS` stay. The committed default of
`PORTAL_ALL_PRODUCTS_LABEL` stays `למעבר לקטלוג המוצרים`.

## Catalog file

`data/portal/catalog.yaml` keeps the 13 titles in `data-model.md`.
The Maya title stays `מערכת המאי"ה`. An English comment documents
optional `internal_title` and optional `external_auth`. No row sets
`internal_title`. Only `מערכת המאי"ה` sets `external_auth: true`.
`secondary_auth` flags stay as they are.

`dashboards` is loaded by the test module with `yaml.safe_load`. The
page does not open the file.

Loader failures:

- File missing or not a mapping: `data/portal/catalog.yaml could not be loaded: ...`
- `dashboards` missing or empty: `data/portal/catalog.yaml has no dashboards`
- A row without a non-empty `title` or without a boolean
  `secondary_auth`: `data/portal/catalog.yaml row <n>: title and secondary_auth are required`
- A row whose `internal_title` is present and is not a non-empty
  string: `data/portal/catalog.yaml row <n>: internal_title must be a non-empty string when set`

A missing `internal_title` key becomes `None` on the runtime entry.
A missing `external_auth` key becomes `False`. A present
`external_auth` that is not a boolean raises
`data/portal/catalog.yaml row <n>: external_auth must be a boolean when set`.

## Page

`pages/portal/portal_page.py`

Class `PortalPage` inherits `ReportShell`.

| Rule | Value |
|------|--------|
| `self.url` | `settings.LOGIN_URL or settings.DASHBOARD_URL` |
| Ready locator | `internal_title` via `_iframe_phrase_locator` when the current entry set it; otherwise the first visible visual container in the iframe |
| Visual container | `[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']` inside `_report_frame()` |
| Secondary auth | `bypass_secondary_auth(self.page)` only when the current entry says so, called from `open_dashboard` after the catalog click |
| Open one product | `_open_dashboard_via_portal_search()` after the catalog title is set on the instance. Not `navigate()` |
| Landing button | `_all_products_control()`, label `settings.PORTAL_ALL_PRODUCTS_LABEL` |
| Catalog ready | `_portal_search_box()` visible |
| Personal Area tab | `settings.PORTAL_PERSONAL_AREA_LABEL` |
| FAQ tab | `settings.PORTAL_FAQ_LABEL` |
| Other shell tabs | Exact names `קטלוג`, `כלים נוספים`, `אודות` |
| Filter caption | Exact name `סנן מוצרים לפי סביבה מבצעית` |

`pages/portal/__init__.py` already exports `PortalPage`. Do not add a
username, a password, a KPI title, or an environment-name constant.
Do not call `verify_freshness`. Do not call `navigate` from the crawl.

Tab lookup order: `role=tab` with the exact name, then `role=link`,
then `role=button`, then exact text. The pattern is anchored so
`קטלוג` does not match `למעבר לקטלוג המוצרים`.

### `login(self) -> None`

1. `page.goto(self.url, wait_until="domcontentloaded")`.
2. Call `_ensure_authenticated`.
3. Assert the page is not a login page. Message:
   `Portal login did not leave the login page. ` plus
   `_page_debug_summary()`.

Does not click the landing button and does not wait for a report visual.

### `assert_landing_catalog_button(self) -> None`

Require `_all_products_control()` visible within the page timeout.
Failure: `'{label}' was not visible after login. ` plus
`_page_debug_summary()`, where `label` is
`settings.PORTAL_ALL_PRODUCTS_LABEL`.

Does not click and does not open `PORTAL_CATALOG_URL`.

### `assert_shell_header(self) -> None`

Require each of the five tabs and the filter caption to be visible
within the page timeout. Personal Area and FAQ use the setting values.
If either setting is empty, fail with
`PORTAL_PERSONAL_AREA_LABEL is empty` or `PORTAL_FAQ_LABEL is empty`
before looking for a tab. Any other miss names the first missing label
and includes `_page_debug_summary()`.

Does not click a tab and does not select a filter option.

### `enter_catalog_from_landing(self) -> None`

1. `assert_landing_catalog_button`.
2. Click `_all_products_control()`.
3. Wait until `_portal_search_box()` is visible.
4. `assert_shell_header`.
5. `assert_no_error_banner` with context `למעבר לקטלוג המוצרים` (the
   setting value).

Do not call `_open_all_products_catalog`. Do not `goto`
`PORTAL_CATALOG_URL`. A missing search box fails with the landing
label and `_page_debug_summary()`.

### `open_shell_section(self, label: str) -> None`

`label` is one of the five resolved tab names. Click that tab. Then
require a positive render signal:

- the tab reports selected (`aria-selected=true`), or
- a heading with that exact name is visible, or
- `label` is `קטלוג` and `_portal_search_box()` is visible.

Then `assert_shell_header` and `assert_no_error_banner(label)`. No
report iframe is required. Failure names `label` and
`_page_debug_summary()`. An unknown label fails before the click with
`Unknown shell section {label!r}.`

### `operational_environment_options(self) -> list[str]`

Locate the filter by `סנן מוצרים לפי סביבה מבצעית`. If it is not
visible, fail with that caption and `_page_debug_summary()`. If it
exposes a list (combobox, listbox, or menu), open it, read the visible
option labels, close it with Escape, and return those labels in DOM
order. If it does not expose a list, return an empty list. The method
contains no environment name. Do not leave the popup open.

### `select_operational_environment(self, label: str) -> None`

Call `operational_environment_options`. Click the option whose text
equals `label`. If `label` was not read, fail with
`Operational environment {label!r} was not listed. Saw {options!r}.`
plus `_page_debug_summary()`. The sanity tests do not call this method.
`label` is an argument. It is not a constant in the method.

### `open_personal_area`, `open_faq`, and `assert_catalog_lists`

Remove them. Personal Area is `open_shell_section` with
`settings.PORTAL_PERSONAL_AREA_LABEL`. FAQ is `open_shell_section` with
`settings.PORTAL_FAQ_LABEL`. The shell test does not search every
catalog card.

### `open_dashboard(self, title: str, *, secondary_auth: bool, internal_title: str | None = None, external_auth: bool = False) -> None`

Set the instance search term to `title`. Remember `secondary_auth`,
`internal_title`, and `external_auth`. Call `_open_catalog_card()`,
which calls `_open_dashboard_via_portal_search()`.

When `external_auth` is true, register a `page` listener on
`self.page.context` before that call, and remove it when the attempt
finishes. Also sweep pages already in the context. A new page is the
ArcGIS Online popup when its URL contains both `arcgis.com` and
`oauth2/authorize`. Dismiss it by clicking the button named `בטל` when
that button is visible, otherwise `close()` the popup page, then
`bring_to_front` on the main portal tab. If the new page is still
`about:blank`, dismiss on its next navigation that matches that URL.
Ignore Microsoft hosts such as `login.microsoftonline.com`. Do not
click `הירשם`. Do not call `bypass_secondary_auth` for this popup.
Do not install the listener when `external_auth` is false.

Do not call `navigate()`. Do not set the ready phrase to `title`.
Do not edit `browser_session.py`. Layer 0 still calls
`ensure_single_tab`, which leaves `oauth` URLs open. The listener
above is what closes the ArcGIS authorize page.

When `external_auth` is true and the catalog open raises because the
iframe never appeared, and an authorize popup was dismissed: do not
raise `iframe not visible` yet. Remember that the main tab is still
unchecked, and let `assert_dashboard_loaded` classify it. Any other
open failure still raises `AssertionError` with `catalog_name`,
`url`, and `reason='catalog card not opened'` or
`reason='iframe not visible'`.

On any other failure before the render check, raise `AssertionError`
that includes `catalog_name={title!r}`, `url={page.url!r}`, and
`reason='catalog card not opened'` or `reason='iframe not visible'`.
`_open_dashboard_via_portal_search` already raises when the card or the
iframe is missing. Catch that and re-raise with those three fields.
Do not drop the original exception (`raise ... from exc`). The
external-auth case in the previous paragraph is the exception: a
dismissed authorize popup plus a missing iframe is not re-raised here.

`_open_dashboard_via_portal_search` may call `_open_all_products_catalog`
internally. That stays Layer 0. It is not the landing proof and it is
not the return path.

### `assert_dashboard_loaded(self, title: str, *, internal_title: str | None = None) -> str`

1. Report iframe is visible. Otherwise fail with
   `catalog_name`, `url`, and `reason='iframe not visible'`.
2. `assert_no_error_banner` for `title`. On a banner, the failure
   includes `catalog_name`, `url`, `reason='error banner'`, and the
   banner text.
3. In the iframe, a visible spinner or skeleton
   (`[class*='spinner'], [class*='skeleton'], [aria-busy='true']`)
   is waited to hidden with the page timeout. A missing match is
   success. A match that stays visible fails with `catalog_name`,
   `url`, and `reason='spinner still visible'`.
4. Content:
   - `internal_title` set: `_iframe_phrase_locator(internal_title)` is
     visible. Otherwise `reason='internal title not visible'`.
   - `internal_title` absent: at least one visible visual container
     inside the iframe. Otherwise `reason='report visuals did not render'`.

Do not assert that `title` is visible in the report. A header that
differs from `title` is not a failure when step 4 passes.

When the current open has `external_auth` and an ArcGIS Online
authorize popup was dismissed:

- If the main tab then shows a report iframe and rendered content,
  return the existing success reason (`report rendered` or
  `internal title visible`).
- If the in-portal gate `היכנס אל ArcGIS` is visible, return
  `secondary auth screen visible`. Do not click it.
- If the main tab still has no report iframe, or it shows
  `כניסה ל-ArcGIS` or only a loading indicator, return
  `external ArcGIS Online authentication required`. Do not raise.
  Do not wait another render timeout when the Layer 0 iframe wait
  already failed.

A row with `external_auth` false never returns that reason. A flagged
row that never opened the authorize popup still uses the existing
failure reasons when the report does not render.

No `sleep` and no `networkidle`. The existing short poll inside
`_wait_for_gate_or_report` may stay. Do not add a second long wait
after the OAuth popup was cancelled and the iframe is still absent.

On success the caller logs `status=pass`. The reason is
`internal title visible` when `internal_title` was set and that phrase
is visible, `external ArcGIS Online authentication required` for the
blocked flagged row, `secondary auth screen visible` for the in-portal
gate, otherwise `report rendered`.

### `record_dashboard_status(self, catalog_name: str, *, status: str, reason: str) -> None`

Write one UI log line when `get_current_report()` is not `None`:

`catalog_name={catalog_name!r} url={page.url!r} status={status} reason={reason}`

`status` is `pass` or `fail`. The test calls this on the success path.
The failure path raises before a pass line is written; the assertion
text is the fail record. If a run report exists, the failure path also
writes `status=fail` before raising, so the CSV names the broken row
even when pytest truncates the message.

### `assert_no_error_banner(self, context: str) -> None`

Look at visible `role=alert` nodes and visible status text on the page
and, when an iframe exists, inside it. Fail when the visible text
contains any of:

- `403`, `404`, `500` as banner text (the node's own text, not a
  substring hunt across the report body)
- `Forbidden`, `Not Found`, `Internal Server Error`
- `אירעה שגיאה בטעינת הפרופיל`, `Failed to get user`, `fetch failed`
- `אירעה שגיאה`

For a dashboard, the message includes `catalog_name`, `url`,
`reason='error banner'`, and the banner text. For a shell section, the
message is `Error banner while checking {context!r}: {banner!r}. ` plus
`_page_debug_summary()`.

Do not treat a KPI or table cell whose digits happen to include 403,
404, or 500 as a banner. The node has to be an alert or a short status
message, not an arbitrary visual. A shell section with no iframe skips
the iframe half of this check. A portal error page that never mounts
an iframe fails the iframe check instead, with `iframe not visible`.

### `back_to_catalog(self) -> None`

Click the `קטלוג` tab. Wait until `_portal_search_box()` is visible.
`assert_no_error_banner("קטלוג")`. If the tab is not visible:
`'קטלוג' was not visible. ` plus `_page_debug_summary()`.

Do not click the landing button. Do not call
`_open_all_products_catalog`. Do not `goto` `PORTAL_CATALOG_URL`.

### `_report_ready_locator(self)`

Return `_iframe_phrase_locator` for `internal_title` when the current
open set one. Otherwise return the first visible visual-container
locator in the report iframe. Do not use the catalog title. If neither
an open nor a container can be described yet, raise `AssertionError`:
`PortalPage ready locator requested before a dashboard open was set.`

The crawl does not call `navigate`, so this locator is not a license
to skip `_open_dashboard_via_portal_search`.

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

No `tests/sanity/conftest.py`. No `bind_dashboard`. The module docstring
describes the landing button, the five tabs, the filter, the catalog
launch, and the render check. It names `PORTAL_PERSONAL_AREA_LABEL`
and `PORTAL_FAQ_LABEL` as the Personal Area and FAQ sources, with the
visible defaults. It does not require the report header to equal the
catalog title.

The loader returns `title`, `secondary_auth`, `internal_title`
(`None` when omitted), and `external_auth` (`False` when omitted).
A present `external_auth` that is not a boolean raises
`data/portal/catalog.yaml row <n>: external_auth must be a boolean when set`.

### `test_portal_login_and_shell_navigation`

1. `login`
2. `assert_landing_catalog_button`
3. `assert_shell_header`
4. `enter_catalog_from_landing`
5. `open_shell_section` for the Personal Area setting, then
   `כלים נוספים`, then the FAQ setting, then `אודות`, then `קטלוג`

The test may call `operational_environment_options` and ignore the
returned labels. It does not call `select_operational_environment`.
It does not pass the catalog titles into the page.

### `test_all_dashboards_load_from_catalog`

1. `login`
2. `enter_catalog_from_landing`
3. For each catalog row, in file order, one `validation_step` named with
   the catalog title:
   - `open_dashboard(title, secondary_auth=flag, internal_title=internal_title, external_auth=external_auth)`
   - `assert_dashboard_loaded(title, internal_title=internal_title)`
   - `record_dashboard_status(..., status="pass", reason=...)`
   - `back_to_catalog`

The test does not call filter, KPI, chart, or table methods. It does
not select an operational environment. It does not open a second screen
inside a product. It does not compare the catalog title to the report
header.

## Out of scope

- Editing `core/portal/page.py` or `core/components/`
- Editing any file under `pages/<report>/` other than `pages/portal/portal_page.py`
- Editing sanity modules other than `tests/sanity/test_portal_navigation.py`
- Adding `internal_title` values for the 13 current rows
- Renaming `מערכת המאי"ה` or editing `pages/maya_system/`
- Editing `browser_session.py` or `pages/secondary_auth.py`
- Signing in to ArcGIS Online, clicking `הירשם`, or storing ArcGIS credentials
- Golden YAML for report data, `docs/COVERAGE_CATALOG.md`, and SQL
- Asserting that the catalog length is 20
- Asserting or selecting a specific operational environment
- `@allure.step` and a new `allure-pytest` dependency
- Rewriting `tasks.md` in this planning command
- Running the live portal crawl in this planning command
