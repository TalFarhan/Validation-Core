---
description: "Task list for the portal shell sanity test"
---

# Tasks: Portal Shell Sanity

**Input**: Design documents from `/specs/065-portal-shell-sanity/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/portal-shell-sanity.md, quickstart.md

**Tests**: The sanity module is the product, not a TDD stub. Extend `tests/sanity/test_portal_navigation.py` after the `PortalPage` method it calls. No `tests/sanity/conftest.py`. No `bind_dashboard`. Fleet smoke is not a gate: `core/portal/page.py` is not edited, and `navigate` / `verify_freshness` on `ReportShell` stay as they are. Do not add a `pytest tests/ui/fleet_dashboard/` task.

**Organization**: US1 checks the post-login landing button, the five-tab header, the operational-environment filter, and a clean open of each shell section. US2 opens every configured catalog product by catalog card name, proves the Power BI report rendered, logs each row, and returns through the `קטלוג` tab. The 2026-12-14 increment cancels the ArcGIS Online OAuth popup for `מערכת המאי"ה` and lets that crawl finish.

T001–T011 are already implemented. Do not redo them. T012 is superseded by T016. The open work is T013–T016.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 or US2 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/portal/portal_page.py` (`PortalPage`)
- Catalog: `data/portal/catalog.yaml` (13 products; `external_auth: true` on `מערכת המאי"ה` and `תמ"צ מחסים ציבוריים`)
- Test: `tests/sanity/test_portal_navigation.py`
- Settings: `config/settings.py`, `.env.example`
- Contract: `specs/065-portal-shell-sanity/contracts/portal-shell-sanity.md`
- OFF-LIMITS: `core/portal/`, `core/components/`, `browser_session.py`, `pages/secondary_auth.py`, `pages/maya_system/`, `pages/portal/__init__.py`, every other report page, every other file under `tests/sanity/`, golden YAML, `tests/helpers/`, `db/`, root `conftest.py`, `specs/064-screen7-filter-read/`, `docs/COVERAGE_CATALOG.md`

Do not switch git branches. Do not add a portal username, a password, or ArcGIS Online credentials. Do not add `allure-pytest` or `@allure.step`. Do not assert that the catalog length is 20. Do not hardcode an operational-environment option. Do not rename `מערכת המאי"ה`. Do not click `הירשם`. New and edited comments stay English. Hebrew belongs only in visible labels and catalog titles.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Keep this slice on the existing feature directory and leave Layer 0 alone

- [X] T001 Confirm `.specify/feature.json` has `"feature_directory": "specs/065-portal-shell-sanity"`. Leave that file, `pages/portal/__init__.py`, `core/portal/`, and `core/components/` unchanged. Do not create another spec directory and do not switch the git checkout.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shell chrome on `PortalPage` that both stories call, and the two visible shell-label defaults. Landing click, header check, section open, and the filter reader. Dashboard launch stays for User Story 2.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T002 [P] In `config/settings.py` and `.env.example`, set the default of `PORTAL_PERSONAL_AREA_LABEL` to `אזור אישי` and the default of `PORTAL_FAQ_LABEL` to `שאלות ותשובות`. Replace the comment that says the Hebrew is not guessed with an English comment that these defaults are the visible Personal Area and FAQ tab labels. Do not delete the settings. Do not add settings for the other tabs or the filter. Leave `PORTAL_ALL_PRODUCTS_LABEL` defaulted to `למעבר לקטלוג המוצרים`. Leave `LOGIN_URL`, `DASHBOARD_URL`, `PORTAL_CATALOG_URL`, `AUTH_FILE`, `MANUAL_LOGIN`, and `HEADLESS` unchanged. Can run beside T003.

- [X] T003 [P] In `pages/portal/portal_page.py`, resolve the five tabs as `קטלוג`, `settings.PORTAL_PERSONAL_AREA_LABEL`, `כלים נוספים`, `settings.PORTAL_FAQ_LABEL`, and `אודות`, plus filter caption `סנן מוצרים לפי סביבה מבצעית`. `קטלוג`, `כלים נוספים`, `אודות`, and the filter caption are constants on the page. Personal Area and FAQ are read from settings at use time. Add a tab locator that tries `role=tab`, then `role=link`, then `role=button`, then exact text, with the name anchored so `קטלוג` does not match `למעבר לקטלוג המוצרים`. Delete `open_personal_area`, `open_faq`, and `assert_catalog_lists`. Keep `login`, `open_dashboard`, `assert_dashboard_loaded`, `assert_no_error_banner`, `_report_ready_locator`, and `_bypass_secondary_auth` unchanged in this task. Keep `self.url` as `settings.LOGIN_URL or settings.DASHBOARD_URL`. Do not copy `_all_products_control`, `_ensure_authenticated`, `navigate`, `_open_dashboard_via_portal_search`, or `_wait_for_dashboard_iframe`. Do not add an environment-name constant, a username, or a password. Can run beside T002.

- [X] T004 In `pages/portal/portal_page.py`, add `assert_landing_catalog_button`, `assert_shell_header`, and `enter_catalog_from_landing`. `assert_landing_catalog_button` requires `ReportShell._all_products_control()` visible within `self.timeout` and does not click. Failure text is `'{label}' was not visible after login. ` plus `_page_debug_summary()`, where `label` is `settings.PORTAL_ALL_PRODUCTS_LABEL`. `assert_shell_header` requires each of the five resolved tabs and `סנן מוצרים לפי סביבה מבצעית` visible. If `PORTAL_PERSONAL_AREA_LABEL` or `PORTAL_FAQ_LABEL` is empty, fail first with `PORTAL_PERSONAL_AREA_LABEL is empty` or `PORTAL_FAQ_LABEL is empty`. Any other miss names the first missing label plus `_page_debug_summary()`. `enter_catalog_from_landing` calls `assert_landing_catalog_button`, clicks `_all_products_control()`, waits until `_portal_search_box()` is visible, then calls `assert_shell_header` and `assert_no_error_banner` with the landing-label setting value. It must not call `_open_all_products_catalog` and must not `goto` `settings.PORTAL_CATALOG_URL`. A missing search box fails with the landing label and `_page_debug_summary()`. Depends on T003.

- [X] T005 In `pages/portal/portal_page.py`, add `open_shell_section`, `operational_environment_options`, and `select_operational_environment`. `open_shell_section(label)` accepts only the five resolved tab names and raises `Unknown shell section {label!r}.` otherwise. It clicks that tab, then requires one positive signal: the tab has `aria-selected=true`, or a heading with that exact name is visible, or `label` is `קטלוג` and `_portal_search_box()` is visible. Then it calls `assert_shell_header` and `assert_no_error_banner(label)`. A shell section does not require a report iframe. Failure names `label` and `_page_debug_summary()`. `operational_environment_options` finds `סנן מוצרים לפי סביבה מבצעית`. If that control is hidden, fail with the caption and `_page_debug_summary()`. If it is a combobox, listbox, or menu, open it, read visible option labels in DOM order, press Escape, and return them. If it exposes no list, return `[]`. The method body contains no environment name and must not leave the popup open. `select_operational_environment(label)` clicks the option whose text equals the argument. If that text was not read, raise `Operational environment {label!r} was not listed. Saw {options!r}. ` plus `_page_debug_summary()`. Depends on T004.

**Checkpoint**: `PortalPage` can prove the landing button, the header, a catalog entry from that button, and a shell-section open. The two shell settings default to the visible Hebrew labels. Dashboard open is still the previous implementation.

---

## Phase 3: User Story 1 - Login and shell sections (Priority: P1) 🎯 MVP

**Goal**: After login, the landing button `למעבר לקטלוג המוצרים` is visible, the five tabs and `סנן מוצרים לפי סביבה מבצעית` are visible, the landing button opens the Catalog, and each shell section renders with no error banner.

**Independent Test**: `pytest tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation -m sanity -v`

### Implementation for User Story 1

- [X] T006 [P] [US1] Rewrite the module docstring and `test_portal_login_and_shell_navigation` in `tests/sanity/test_portal_navigation.py`. The docstring keeps Objective, Preconditions, Test Steps, and Expected Result. It names the landing button, the five tabs (`קטלוג`, `אזור אישי`, `כלים נוספים`, `שאלות ותשובות`, `אודות`), `סנן מוצרים לפי סביבה מבצעית`, and that Personal Area and FAQ come from `PORTAL_PERSONAL_AREA_LABEL` and `PORTAL_FAQ_LABEL`. Build `PortalPage(auth_page)`. Marker stays `sanity`. Steps, each in `validation_step`: `login`; `assert_landing_catalog_button`; `assert_shell_header`; `operational_environment_options` with the returned labels ignored; `enter_catalog_from_landing`; then `open_shell_section` for `settings.PORTAL_PERSONAL_AREA_LABEL`, `כלים נוספים`, `settings.PORTAL_FAQ_LABEL`, `אודות`, and `קטלוג` in that order. Do not call `select_operational_environment`, `load_catalog`, `open_dashboard`, or `assert_catalog_lists`. Leave `load_catalog` and `test_all_dashboards_load_from_catalog` in the file for User Story 2. Do not add `tests/sanity/conftest.py`. Can run beside T007 and T008 after T005.

**Checkpoint**: User Story 1 is testable on its own. Do not change `test_portal_login_and_shell_navigation` while implementing T013–T015.

---

## Phase 4: User Story 2 - Every configured dashboard opens (Priority: P1)

**Goal**: From the Catalog, each of the 13 rows in `data/portal/catalog.yaml` opens by its catalog card name, the Power BI report mounts and renders, the row is logged, and the test returns through the persistent `קטלוג` tab. A different internal report header is not a failure. `מערכת המאי"ה` cancels its ArcGIS Online OAuth popup and still lets the rest of the catalog run.

**Independent Test**: `pytest tests/sanity/test_portal_navigation.py::test_all_dashboards_load_from_catalog -m sanity -v`

### Implementation for User Story 2

- [X] T007 [P] [US2] In `data/portal/catalog.yaml`, add an English comment that `internal_title` is optional and is checked only when a row sets it. Do not add, remove, or rename the 13 `title` rows. Do not change any `secondary_auth` flag. Do not add an `internal_title` value. Can run beside T006 and T008. T013 adds `external_auth` on top of this comment. Do not redo T007 by deleting that flag.

- [X] T008 [P] [US2] Replace `open_dashboard` in `pages/portal/portal_page.py` with `open_dashboard(self, title: str, *, secondary_auth: bool, internal_title: str | None = None)`. Set `DASHBOARD_SEARCH_TERM` to `title`. Remember `secondary_auth` and `internal_title` for this open. Call `_open_dashboard_via_portal_search()`, then `_bypass_secondary_auth()`. Do not call `navigate()`. Do not set the ready phrase to `title`. On a failure from the catalog search or the iframe wait, raise `AssertionError` from the original exception with `catalog_name={title!r}`, `url={self.page.url!r}`, and `reason='catalog card not opened'` or `reason='iframe not visible'`. Depends on T005. Can run beside T006 and T007. Done against the code that opens through `_open_catalog_card`. Do not reopen this task to call `bypass_secondary_auth` for the ArcGIS Online authorize popup. T014 owns that popup.

- [X] T009 [US2] Replace `assert_dashboard_loaded`, `_report_ready_locator`, and the dashboard half of `assert_no_error_banner` in `pages/portal/portal_page.py`, and add `record_dashboard_status`. `assert_dashboard_loaded(self, title: str, *, internal_title: str | None = None)` requires, in order: the report iframe visible via `_wait_for_dashboard_iframe`; `assert_no_error_banner(title)`; visible `[class*='spinner'], [class*='skeleton'], [aria-busy='true']` inside the iframe waited to count 0 within `self.timeout`; then content. If `internal_title` is set, `_iframe_phrase_locator(internal_title)` must be visible. If it is absent, at least one visible node matching `[class*='visualContainer'], [class*='visual-container'], [class*='visualWrapper']` inside `_report_frame()` must be visible. Do not assert that `title` appears in the report. Failure text includes `catalog_name`, `url`, and one of `reason='iframe not visible'`, `reason='error banner'` plus the banner text, `reason='spinner still visible'`, `reason='internal title not visible'`, or `reason='report visuals did not render'`. Banner phrases stay `403`, `404`, `500`, `Forbidden`, `Not Found`, `Internal Server Error`, `אירעה שגיאה בטעינת הפרופיל`, `Failed to get user`, `fetch failed`, and `אירעה שגיאה`, read from alert or short status nodes only, not from KPI digits. A shell-section banner failure stays `Error banner while checking {context!r}: {banner!r}. ` plus `_page_debug_summary()`. `record_dashboard_status(self, catalog_name, *, status, reason)` writes `catalog_name={catalog_name!r} url={self.page.url!r} status={status} reason={reason}` through `get_current_report().log_ui` when `get_current_report()` is not `None`, including `status=fail` before a dashboard assertion is raised. `_report_ready_locator` returns `_iframe_phrase_locator(internal_title)` when the current open set one, otherwise the first visible visual-container locator. It must not use the catalog title. If no open has been set, raise `PortalPage ready locator requested before a dashboard open was set.` Depends on T008. A `secondary_auth` row may already return `secondary auth screen visible` when `arcgis_gate_visible` is true. Keep that path. T014 adds the external-auth outcome beside it.

- [X] T010 [US2] Replace `back_to_catalog` in `pages/portal/portal_page.py`. Click the `קטלוג` tab, wait until `_portal_search_box()` is visible, and call `assert_no_error_banner("קטלוג")`. If the tab is missing, raise `'קטלוג' was not visible. ` plus `_page_debug_summary()`. Do not click `למעבר לקטלוג המוצרים`, do not call `_open_all_products_catalog`, and do not `goto` `settings.PORTAL_CATALOG_URL`. Depends on T009.

- [X] T011 [US2] Update `load_catalog` and `test_all_dashboards_load_from_catalog` in `tests/sanity/test_portal_navigation.py`. `load_catalog` still requires a non-empty `title` and a boolean `secondary_auth` on every row, and still raises `data/portal/catalog.yaml row <n>: title and secondary_auth are required` when either is missing. A missing `internal_title` key becomes `None`. A present `internal_title` that is not a non-empty string raises `data/portal/catalog.yaml row <n>: internal_title must be a non-empty string when set`. Each returned mapping has `title`, `secondary_auth`, and `internal_title`. The load-test docstring keeps Objective, Preconditions, Test Steps, and Expected Result, and it says the product is opened by catalog card name, the report header need not match that name, and the return path is the `קטלוג` tab. Steps: `validation_step` `login`; `validation_step` `enter_catalog_from_landing`; then for each `load_catalog()` row, in file order, one `validation_step` named with the catalog title that calls `open_dashboard(title, secondary_auth=flag, internal_title=internal_title)`, `assert_dashboard_loaded(title, internal_title=internal_title)`, `record_dashboard_status(title, status="pass", reason=...)`, and `back_to_catalog`. Do not call `select_operational_environment`. Do not read a filter value, KPI, chart, or table. Do not compare the catalog title to the report header. Do not change `test_portal_login_and_shell_navigation`. Depends on T006 and T010. T015 adds `external_auth` to this loader and this call. Do not drop the existing steps.

- [X] T013 [P] [US2] In `data/portal/catalog.yaml`, extend the English header comment so it also says `external_auth` is optional, and that when it is true an ArcGIS Online OAuth popup (`arcgis.com` and `oauth2/authorize`) is cancelled and a main tab that stays on that login is recorded as `external ArcGIS Online authentication required`. On the existing row whose title is `מערכת המאי"ה`, add `external_auth: true` and leave `secondary_auth: true`. Do not add, remove, or rename any `title`. Do not change any other `secondary_auth` flag. Do not set `external_auth` on any other row. Do not add `internal_title`. Do not edit `pages/maya_system/page.py`. Can run beside T014.

- [X] T014 [P] [US2] In `pages/portal/portal_page.py`, extend `open_dashboard` with `external_auth: bool = False` and remember that flag for the open. When it is true, before `_open_catalog_card`, listen on `self.page.context` for a new page and also sweep pages already in the context. A page is the ArcGIS Online popup when its URL contains both `arcgis.com` and `oauth2/authorize`. If the new page is still empty or `about:blank`, dismiss it on the later navigation that matches that URL. Dismiss by clicking the button named `בטל` when that button is visible; otherwise `close()` the popup page. Then `bring_to_front` on the main portal tab. Ignore `login.microsoftonline.com` and any page that is not that authorize URL. Do not click `הירשם`. Do not call `bypass_secondary_auth` for this popup. Do not install the listener when `external_auth` is false. Remove the listener when the open attempt finishes. Do not edit `browser_session.py`: `is_auth_url` still treats `oauth` as Microsoft SSO and leaves the popup open, and this listener is what closes the ArcGIS authorize page. Do not edit `core/portal/page.py`. The Layer 0 iframe wait may still use the page timeout once. Do not start a second render timeout after that wait already failed. If `external_auth` is true, an authorize popup was dismissed, and the open raises because the iframe never appeared, do not raise `iframe not visible`. Remember that outcome for `assert_dashboard_loaded`. Any other open failure still raises `AssertionError` from the original exception with `catalog_name`, `url`, and `reason='catalog card not opened'` or `reason='iframe not visible'`. In `assert_dashboard_loaded`, when that popup was dismissed: if the main tab then shows rendered report content, return `report rendered` or `internal title visible`; if `היכנס אל ArcGIS` is visible, return `secondary auth screen visible` and do not click it; if the main tab still has no report iframe, or it shows `כניסה ל-ArcGIS` or only a loading indicator, return `external ArcGIS Online authentication required` and do not raise. A row that did not dismiss that popup keeps the existing failure reasons. Do not call `navigate()`. Depends on T009 and T010. Can run beside T013.

- [X] T015 [US2] In `tests/sanity/test_portal_navigation.py`, extend `load_catalog` so a missing `external_auth` key becomes `False`, and a present `external_auth` that is not a boolean raises `data/portal/catalog.yaml row <n>: external_auth must be a boolean when set`. Each returned mapping includes `external_auth`. Pass it to `open_dashboard(..., external_auth=external_auth)`. Keep passing `secondary_auth` and `internal_title`. Keep `assert_dashboard_loaded`, `record_dashboard_status(title, status="pass", reason=reason)` using the string `assert_dashboard_loaded` returns, and `back_to_catalog`, including when that reason is `external ArcGIS Online authentication required`. Update the load-test docstring so Expected Result says `מערכת המאי"ה` passes as a rendered report after the OAuth popup is cancelled, or as that external-auth reason when the main tab stays on the ArcGIS Online login, and the following rows still open. Do not change `test_portal_login_and_shell_navigation`. Depends on T013 and T014.

**Checkpoint**: User Story 2 still launches by catalog card name. `מערכת המאי"ה` no longer hangs on the ArcGIS Online authorize popup. A blocked main tab is a recorded pass with `external ArcGIS Online authentication required`, then `back_to_catalog`, then the remaining rows.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Prove the slice collects, the guardrails held, and the live shell plus full catalog crawl pass

- [X] T012 Superseded by T016 in `specs/065-portal-shell-sanity/tasks.md`. Do not run the old confirmation that forbids `external_auth` on `data/portal/catalog.yaml` and treats every catalog row as `report rendered` or `internal title visible` only.

- [ ] T016 From the repo root, run `.\venv\Scripts\python.exe -m py_compile pages/portal/portal_page.py tests/sanity/test_portal_navigation.py` and `.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py --collect-only -q`. Confirm `config/settings.py` and `.env.example` still define `PORTAL_PERSONAL_AREA_LABEL` as `אזור אישי` and `PORTAL_FAQ_LABEL` as `שאלות ותשובות`. Confirm `data/portal/catalog.yaml` still has the same 13 titles, the same four `secondary_auth: true` rows, `external_auth: true` on `מערכת המאי"ה` and `תמ"צ מחסים ציבוריים`, and no `internal_title`. Confirm this work does not change `core/portal/`, `core/components/`, `browser_session.py`, `pages/secondary_auth.py`, `pages/maya_system/`, `pages/portal/__init__.py`, or any sanity module other than `tests/sanity/test_portal_navigation.py`. Confirm new comments in the touched files are English. Do not run `pytest tests/ui/fleet_dashboard/`. Then run `.\venv\Scripts\python.exe -m pytest tests/sanity/test_portal_navigation.py -m sanity -v` and confirm both `test_portal_login_and_shell_navigation` and `test_all_dashboards_load_from_catalog` execute and pass, including all 13 catalog rows. `מערכת המאי"ה` passes with `report rendered`, `internal title visible`, `secondary auth screen visible`, or `external ArcGIS Online authentication required`. It must not fail as `iframe not visible` or `spinner still visible` after its authorize popup was cancelled. Use the portal session described in `specs/065-portal-shell-sanity/quickstart.md`. Depends on T015.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Complete (T001).
- **Foundational (Phase 2)**: Complete (T002–T005). Blocks both user stories.
- **User Story 1 (Phase 3)**: Complete (T006). Does not depend on User Story 2.
- **User Story 2 (Phase 4)**: T007–T011 are complete. T013 and T014 start from that code. T015 depends on both. T016 depends on T015.
- **Polish (Phase 5)**: T012 is closed. T016 is the live gate.

### User Story Dependencies

- **User Story 1 (P1)**: Done. No dependency on User Story 2. T015 must not edit `test_portal_login_and_shell_navigation`.
- **User Story 2 (P1)**: The OAuth increment starts after T011. Its pytest node does not run `test_portal_login_and_shell_navigation`.

### Within Each User Story

- Page methods before the test that calls them.
- T013 and T014 do not wait on each other.
- T014 before T015 (`open_dashboard` must accept `external_auth`).
- T013 before T015 (the loader reads the new catalog field).
- T015 before T016.

### Parallel Opportunities

- T013 and T014 can run in parallel (`data/portal/catalog.yaml` versus `pages/portal/portal_page.py`).
- T015 and T016 stay sequential, and both stay after that pair.
- Do not parallelize T014 with T015. Both would otherwise fight only at the call site; T015 is a different file, but it is not correct until the page signature exists.

---

## Parallel Example: User Story 2 OAuth increment

```text
# After T011, together:
Task: "T013 [P] [US2] set external_auth true on מערכת המאי\"ה in data/portal/catalog.yaml"
Task: "T014 [P] [US2] cancel the arcgis.com oauth2/authorize popup in pages/portal/portal_page.py"

# Then, in order:
Task: "T015 [US2] pass external_auth from tests/sanity/test_portal_navigation.py"
Task: "T016 run pytest tests/sanity/test_portal_navigation.py -m sanity -v"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 through Phase 3 are already complete.
2. **STOP and VALIDATE**: `pytest tests/sanity/test_portal_navigation.py::test_portal_login_and_shell_navigation -m sanity -v` when a portal session is available.
3. User Story 1 does not open `מערכת המאי"ה`.

### Incremental Delivery

1. Setup + Foundational + User Story 1 are already in the tree.
2. User Story 2 shell crawl (T007–T011) is already in the tree.
3. T013–T015 add the ArcGIS Online OAuth cancel for `מערכת המאי"ה` without renaming the catalog title and without signing in.
4. T016 is the full catalog run from `specs/065-portal-shell-sanity/quickstart.md`.

### Parallel Team Strategy

1. Leave T001–T012 closed.
2. Split T013 (`data/portal/catalog.yaml`) and T014 (`pages/portal/portal_page.py`).
3. Then one person finishes T015 and T016 in order.

---

## Notes

- [P] tasks use different files and do not wait on each other.
- [US1] and [US2] map to spec.md. Setup, foundational, and polish tasks have no story label.
- User Story 1 does not open a dashboard. User Story 2 does not select an operational environment and does not fail a row only because the report header differs from the catalog title.
- `data/portal/catalog.yaml` stays the 13 titles already listed. The Maya title stays `מערכת המאי"ה`. `secondary_auth: true` stays on the four ArcGIS products only. `external_auth: true` is added only on that Maya row. `internal_title` stays unset.
- `browser_session.py` stays unchanged, so Microsoft SSO popups stay open. `PortalPage` closes only the ArcGIS Online authorize popup, and only while `external_auth` is true.
- Do not call `bypass_secondary_auth` for that authorize popup. Do not click `הירשם`.
- The crawl still does not call `navigate()`.
- Commit after each task or logical group if the operator asked for commits.
- Stop at a checkpoint to validate that story on its own.
