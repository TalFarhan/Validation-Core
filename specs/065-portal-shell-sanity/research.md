# Research: Portal Shell Sanity

**Date**: 2026-12-14 | **Spec**: [spec.md](./spec.md)

All Technical Context items are resolved here. Nothing is left as
NEEDS CLARIFICATION. Decisions from 2026-12-10 and from the earlier
2026-12-13 shell replan that still hold are kept. Two of those
decisions are superseded below: deleting the Personal Area and FAQ
settings, and requiring the catalog title to appear inside the report.

## Decision: Replan in place, checkout stays

**Decision**: Update `specs/065-portal-shell-sanity` on the current
checkout `test/portal-smoke`. Do not create another spec directory and
do not switch branches. Leave spec 064 unedited.

**Rationale**: Setup resolved this directory and this branch. The user
input corrects how this slice proves the shell and a dashboard load.
`PortalPage`, the catalog file, and `tests/sanity/test_portal_navigation.py`
already exist.

**Alternatives considered**: A new `066-` directory was rejected because
the code and the tests to change are the ones this spec already names.

## Decision: PortalPage subclasses ReportShell

**Decision**: Keep `PortalPage(ReportShell)`. Login still calls
`page.goto` on `settings.LOGIN_URL` (fallback `settings.DASHBOARD_URL`)
and `_ensure_authenticated`. Opening one product sets
`DASHBOARD_SEARCH_TERM` to the catalog title and calls
`_open_dashboard_via_portal_search`, which clicks that catalog card and
waits for the iframe. The page then calls `_bypass_secondary_auth`.

**Rationale**: Constitution I and IV forbid a second login, catalog
search, or iframe wait. Those methods already exist on `ReportShell`.
`core/portal/page.py` is not edited.

**Alternatives considered**: Putting the five tabs into `ReportShell`
was rejected. Fleet navigation does not use that header, and those
labels in `core/` would violate principle II. Calling `navigate()` for
the crawl was rejected in the launch decision below.

## Decision: The landing button is the existing all-products control

**Decision**: After login, `PortalPage` asserts
`_all_products_control()` is visible, clicks it, and waits until
`_portal_search_box()` is visible. The label is
`settings.PORTAL_ALL_PRODUCTS_LABEL`. Its default in `config/settings.py`
and `.env.example` stays `למעבר לקטלוג המוצרים`. This method does not
call `page.goto` on `PORTAL_CATALOG_URL`.

**Rationale**: Layer 0 already locates that button in
`_all_products_control` and clicks it inside `_open_all_products_catalog`.
That opener is the wrong assertion here: if a search box is already
visible it returns without a click, and if the button is missing it
falls through to `PORTAL_CATALOG_URL`. The shell test has to see the
button and click it. Reusing the locator avoids a second copy.

**Alternatives considered**: Calling `_open_all_products_catalog` as the
landing step was rejected for the short-circuit and the URL fallback.
A new locator string on `PortalPage` was rejected because it would
drift from the setting Layer 0 already uses.

## Decision: Personal Area and FAQ stay settings with visible defaults

**Decision**: Keep `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL`.
Their defaults in `config/settings.py` and `.env.example` are
`אזור אישי` and `שאלות ותשובות`. `PortalPage` reads those settings
when it resolves the five tab labels. `קטלוג`, `כלים נוספים`,
`אודות`, and `סנן מוצרים לפי סביבה מבצעית` are constants on
`PortalPage`. An empty override fails before the click and names the
setting (`PORTAL_PERSONAL_AREA_LABEL` or `PORTAL_FAQ_LABEL`).

A tab locator prefers `role=tab` with an exact name, then a link or
button with that exact name. `קטלוג` must not match
`למעבר לקטלוג המוצרים`.

The shell test checks that all five tabs and the environment filter
are visible, accepts a click on each tab, and shows no error banner.
It may open the filter and ignore the option labels. It does not
select an environment. The catalog search box, after the landing
click, is the product-selection control. There is no second hardcoded
product dropdown.

**Rationale**: The planning input names those two settings and the
visible top-navigation strings. Deleting the settings would ignore
that input. Putting all five tabs only in settings would add variables
Layer 0 does not read. The page reads the two settings so the shell
and an operator override stay one source for those two labels. The
comment on the settings stays English and states that the defaults are
the visible tab labels.

**Alternatives considered**: Deleting the two settings and hardcoding
every tab on the page was the previous replan. It is superseded because
this planning input tells the slice to set the settings. Leaving the
defaults empty was rejected because the shell test would fail before
it could see the tabs the portal already shows.

## Decision: Environment options are read, not listed

**Decision**: `PortalPage` can open `סנן מוצרים לפי סביבה מבצעית` when
the control is a combobox, listbox, or menu, read the visible option
labels, and close the popup. A caller may select one label that was
read. The method body contains no environment name. Both sanity tests
only require the control to be visible. They do not select an option
and do not assert option text. If the control does not expose a list,
the reader returns an empty list and visibility still passes.

**Rationale**: The caption is stable shell chrome. The option values
depend on the portal environment and are already embedded in portal
URLs elsewhere (`environment=` query on `LOGIN_URL` and
`PORTAL_CATALOG_URL`). Selecting one would hide catalog products and
change the load test. Asserting a fixed option would fail when the
portal adds or renames an environment.

**Alternatives considered**: Hardcoding `סביבה מבצעית` as the only
option was rejected. Copying environment names out of the default URLs
into the page was rejected for the same reason.

## Decision: Shell sections open from the tabs

**Decision**: After the landing click, the shell test opens, in order,
`אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות`, and `קטלוג`.
The first and third of those come from the two settings, which default
to those strings. A section is clean when the click finds a positive
render signal and `assert_no_error_banner` passes. The positive signal
is any one of: the tab is selected, a heading with that exact name is
visible, or — for `קטלוג` only — the catalog search box is visible.
The five tabs and the filter are still visible after each open. These
sections do not require a report iframe. `assert_catalog_lists` is
removed. The shell test no longer searches every catalog card.

**Rationale**: The shell test is header visibility, the landing click,
and a clean open of each section. Searching all 13 titles in that test
duplicates the load test. The search box is the catalog-ready signal
Layer 0 already uses, so the `קטלוג` section can reuse
`_portal_search_box` without a new catalog policy.

**Alternatives considered**: Keeping `assert_catalog_lists` in the
shell test was rejected because the requested shell test does not
include it. Treating every section as a report iframe was rejected.
Personal Area, tools, FAQ, and About are chrome pages.

## Decision: Return through the קטלוג tab

**Decision**: `back_to_catalog` clicks the `קטלוג` tab, then waits
until `_portal_search_box()` is visible and the error-banner check
passes. It does not click `למעבר לקטלוג המוצרים` and it does not
`goto` `PORTAL_CATALOG_URL`. If the tab is missing, the failure names
`קטלוג` and the URL.

**Rationale**: The landing button is the post-login entry. The
persistent tab is how the shell moves back to the Catalog from another
section and from an open dashboard. `_open_all_products_catalog` does
the landing click or the URL fallback, so it does not prove the tab.

**Alternatives considered**: Leaving `back_to_catalog` on
`_open_all_products_catalog` was rejected. It can succeed without ever
seeing the `קטלוג` tab.

## Decision: Launch by catalog card, prove render, not header equality

**Decision**: `open_dashboard` receives the catalog `title`, the
`secondary_auth` flag, and optional `internal_title`. It sets
`DASHBOARD_SEARCH_TERM` to the catalog title, calls
`_open_dashboard_via_portal_search()`, then `_bypass_secondary_auth()`.
It does not call `navigate()`.

`assert_dashboard_loaded` then requires:

1. No error banner and no portal error page. The existing banner
   phrases stay: `403`, `404`, `500`, Forbidden, Not Found, Internal
   Server Error, and the profile-error phrases `ReportShell` already
   uses, plus `אירעה שגיאה`. The check reads alert and short status
   nodes. It does not scan KPI digits.
2. The report iframe is visible (`_wait_for_dashboard_iframe`).
3. Visible spinners and skeletons inside the iframe are gone
   (`[class*='spinner'], [class*='skeleton'], [aria-busy='true']`).
4. Content rendered. If `internal_title` is set, `_iframe_phrase_locator`
   for that phrase is visible. If it is absent, at least one visible
   node matches `[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']`
   inside the iframe.

The catalog title is not required in the report header. A mismatch
alone is a pass when the four checks above pass.

`_report_ready_locator` follows the same split: `internal_title` when
set, otherwise the first visible visual-container node. It is not the
catalog title. The crawl does not use that locator to decide whether
to skip catalog search.

**Rationale**: Operators launch from the catalog card. Several reports
show an internal header that is not the card name. `navigate()` always
ends on `_report_ready_locator()`, and with `force_reload=False` it
returns immediately when `_dashboard_ready()` is true. A ready locator
that matches any visual would let a report already on screen skip the
next catalog click. Calling the Layer 0 search method forces the card
click and the iframe wait without copying them. The visual-container
selector is the same Power BI chrome report pages already use to mean
"a visual is on screen". It stays on `PortalPage` so `core/` does not
learn this check. `internal_title` is the escape hatch when a row's
real header is known. None of the 13 rows has that fact recorded, so
the file does not gain guessed Hebrew titles.

**Alternatives considered**: Keeping `navigate()` and setting the ready
phrase to the catalog title was rejected. That is the verbatim-title
failure this plan removes. Keeping `navigate()` and pointing the ready
locator at any visual was rejected because `_dashboard_ready()` would
then treat the wrong report as already open. Comparing the catalog
title with `exact=False` was rejected. A substring of the card name
inside an unrelated visual would still be a title assertion.

## Decision: Each dashboard logs catalog name, URL, and reason

**Decision**: After each row, success or failure, record
`catalog_name`, the settled `page.url`, and a short reason. Success
uses `get_current_report().log_ui` when a run report exists, with text
`catalog_name=... url=... status=pass reason=...`. Failure raises
`AssertionError` with the same three fields, and the test's
`validation_step` is named with the catalog title. Reasons are stable
phrases: `catalog card not opened`, `iframe not visible`,
`error banner`, `spinner still visible`, `report visuals did not render`,
`internal title not visible`. The banner reason also quotes the banner
text.

**Rationale**: A 13-row crawl that stops on the first failure has to
name which product broke and why. The CSV UI log keeps the rows that
passed before that failure. Constitution VI is the run report, not a
new log file.

**Alternatives considered**: A separate results YAML was rejected. It
would be a second artifact the sanity suites do not use. Printing only
to stdout was rejected because the CSV run report is the audit trail
the other suites already write.

## Decision: The catalog list stays the 13 named products

**Decision**: `data/portal/catalog.yaml` keeps its 13 rows and flags.
A header comment, in English, says `internal_title` is optional and
checked only when set. No row gains an `internal_title` in this plan.
The load test iterates the file. It does not assert 20. Internal
screens of one product are not extra rows.

**Rationale**: The page objects and the file already name the same 13
products. The replan changes the load proof, not the product list.
Guessing internal headers would recreate the title coupling this plan
removes.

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
| `מערכת המאי"ה` | true | Catalog file. `pages/maya_system/page.py` still says `מערכת המא"יה` and is not edited. This row also sets `external_auth: true`. |
| `תמ"צ מחסים ציבוריים` | true | `pages/public_shelters/page.py` |

The four `true` rows are the pages that import `bypass_secondary_auth`.

## Decision: Primary login is the existing session

**Decision**: Do not add username or password settings. Use
`LOGIN_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, and `HEADLESS` as they
already are. The root `auth_page` fixture supplies the browser tab.

**Rationale**: `.env.example` has no portal username or password.
`ReportShell._ensure_authenticated` clicks `התחברות` once, then either
saves storage state or pauses when `MANUAL_LOGIN` is true.

**Alternatives considered**: Reading `PORTAL_USERNAME` and
`PORTAL_PASSWORD` was rejected. ArcGIS email and password stay in
`pages/secondary_auth.py`.

## Decision: Steps are validation_step, not Allure

**Decision**: Wrap each phase in `validation_step` from
`reports/test_run_report.py`. Do not add `allure-pytest` and do not
decorate with `@allure.step`.

**Rationale**: `requirements.txt` does not list `allure-pytest`. No
Python module imports `allure`. Current sanity tests record steps with
`validation_step` and a four-part docstring. Constitution VI is met by
the CSV step row, the per-dashboard UI log line, screenshots, and
traces.

**Alternatives considered**: Adding `allure-pytest` was rejected. It
would be a new dependency used by no other test.

## Decision: auth_page, not bind_dashboard

**Decision**: The tests construct `PortalPage(auth_page)`. They do not
register `bind_dashboard`.

**Rationale**: `open_report` calls `navigate` immediately and would open
one product before the landing button can be checked. Root `auth_page`
is the shared tab. A `tests/sanity/conftest.py` would apply to every
sanity package.

**Alternatives considered**: `bind_dashboard(PortalPage)` was rejected
because it opens a report before the shell header is checked.

## Decision: Gated products call the existing secondary-auth helper

**Decision**: When the catalog entry has `secondary_auth: true`,
`PortalPage._bypass_secondary_auth` calls
`pages.secondary_auth.bypass_secondary_auth`. Otherwise it stays a
no-op. `open_dashboard` calls the hook after the catalog click because
this path does not go through `navigate`.

**Rationale**: Mass events, life-saving guidelines, Maya, and public
shelters show an ArcGIS gate after the catalog click. The helper is
already the shared implementation. Copying it into `PortalPage` or
into `core/` is forbidden. `navigate` is what used to call the hook;
skipping `navigate` must not skip the gate.

**Alternatives considered**: Skipping those four products was rejected.
Reimplementing the SMS pause was rejected.

## Decision: Comments stay English

**Decision**: New and edited comments in the touched Python and YAML
files are English. Hebrew remains only in user-visible labels and
catalog titles.

**Rationale**: The planning input requires `#` comments in English.
The visible portal strings are data, not comments.

**Alternatives considered**: Bilingual comments were rejected.

## Superseded

**2026-12-10, Personal Area and FAQ as empty settings.** Superseded.
The settings exist and this plan fills their defaults.

**2026-12-13 earlier replan, delete `PORTAL_PERSONAL_AREA_LABEL` and
`PORTAL_FAQ_LABEL`.** Superseded by the settings decision above. Do
not delete them.

**2026-12-13 earlier replan, ready text is the catalog title.**
Superseded by the launch-and-render decision above. Do not fail a row
only because the report header differs from the catalog card.

**2026-12-13, every ArcGIS prompt is the shared SMS helper.**
Superseded for `מערכת המאי"ה` only. That row's
`arcgis.com/sharing/rest/oauth2/authorize` popup is cancelled by
`PortalPage`. The other gated products stay on
`pages/secondary_auth.py`.

## Decision: Cancel the ArcGIS Online OAuth popup for מערכת המאי"ה

**Decision**: The catalog title is already `מערכת המאי"ה`. Do not rename
it. Add optional `external_auth: true` on that row only. While
`PortalPage.open_dashboard` is opening a row with that flag, listen
for a new browser page whose URL contains `arcgis.com` and
`oauth2/authorize`. Click `בטל` when that button is visible; otherwise
close the popup page. Bring the main portal tab forward. Then check
whether the main tab rendered.

If a report iframe and rendered content appear, the pass reason stays
`report rendered` or `internal title visible`. If the in-portal ArcGIS
gate (`היכנס אל ArcGIS`) is what is visible, the existing secondary-auth
pass still applies. If the popup was cancelled and the main tab still
has no report iframe, or it still shows `כניסה ל-ArcGIS` or only a
loading indicator, record `status=pass` and
`reason='external ArcGIS Online authentication required'`, return
through the `קטלוג` tab, and open the remaining rows. Do not raise
`iframe not visible` or `spinner still visible` for that outcome, and
do not start a second render timeout after the Layer 0 iframe wait
already ended.

Rows without `external_auth` do not install the listener and cannot
pass with that reason.

Do not click `הירשם`. Do not call `bypass_secondary_auth` for this
popup. Do not read or add ArcGIS Online credentials. Do not edit
`browser_session.py`: `is_auth_url` matches the substring `oauth`, so
`install_single_tab_policy` and `ensure_single_tab` leave the
authorize page open on purpose for Microsoft SSO. Do not edit
`pages/secondary_auth.py` or `pages/maya_system/page.py`. The Maya
page object still searches `מערכת המא"יה`. The portal crawl uses the
catalog title, not that page object.

The listener is registered before `_open_catalog_card` and removed
when that attempt finishes. It also sweeps `context.pages` for a
matching popup that is already open. The handler stays short: on
`page`, if the URL is still empty or `about:blank`, wait for a later
navigation on that page, then dismiss. It ignores
`login.microsoftonline.com` and any page that is not the ArcGIS
authorize URL.

**Rationale**: The popup is a separate window. The main tab's loading
indicator waits on it. Because the URL contains `oauth`, the shared
tab policy will not close it, and `_wait_for_dashboard_iframe` then
fails as a generic timeout. The sanity crawl has no ArcGIS Online
account to complete `כניסה ל-ArcGIS`. Cancelling the popup lets the
main tab settle. If the embedded app still requires that login, a
named status is the result, and the other twelve products still run.
Scoping the listener to `external_auth` leaves the other three gated
products on their current in-portal dialog behavior.

**Alternatives considered**: Changing `is_auth_url` so every `oauth`
popup is closed was rejected. Microsoft SSO URLs also contain `oauth`,
and closing those loops `התחברות`. Calling `bypass_secondary_auth` was
rejected. That helper clicks `אישור` and continues into the Agamim
password and SMS steps. This screen is `בטל` / `הירשם` on
`arcgis.com`. Failing the Maya row with the new reason was rejected.
The load test stops on the first assertion, so later catalog rows
would not open. Treating a missing iframe as external auth without
seeing the authorize popup was rejected. A slow Power BI load would
be recorded as an auth wall.

## Decision: Catalog titles on disk stay

**Decision**: This plan does not add, remove, or rename the 13 titles
in `data/portal/catalog.yaml`. The Maya row is already
`מערכת המאי"ה` with `secondary_auth: true`. The only catalog edit is
the English comment for `external_auth` and `external_auth: true` on
that row. `internal_title` stays unset.

**Rationale**: The planning input says the catalog name is already
updated. The crawl searches by the catalog file, not by
`MayaSystemPage.DASHBOARD_SEARCH_TERM`.

**Alternatives considered**: Rewriting `pages/maya_system/page.py` to
the new spelling was rejected. That page is outside this slice, and
its ready text is a separate report contract.

## Best practices applied

- Page objects own locators. The test owns the YAML load and the step
  names.
- The landing label and the two shell labels that the planning input
  named stay in settings. The other tabs do not, so they stay on the
  page.
- Timeouts stay on `BasePage` / `ReportShell` (`self.timeout` from
  `DEFAULT_TIMEOUT`). No `time.sleep` and no `networkidle`.
- Failure text includes the catalog name, the URL, and the reason.
