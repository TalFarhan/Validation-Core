---
description: "Task list for Screen 1 filter read after date and Screen 7 Show as a table"
---

# Tasks: Screen 1 Filter Read After Date, Screen 7 Show as a Table

**Input**: Design documents from `/specs/080-authorities-filter-read-screen7-table/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen1-filter-apply-read.md, contracts/screen7-show-as-table.md, contracts/other-screens-filter-order.md, quickstart.md

**Tests**: Spec 080 does not require new browser-free unit tests. Independent checks are the live Screen 1 and Screen 7 sanity tests, Screens 2 and 3 as the apply-order regression gate, and the full authorities sanity suite. This slice does not edit `core/portal`, `ReportShell`, or shared navigation. Fleet smoke is a completion gate only when `core/` has a diff (T022). A portal or report-ready timeout is environment. Do not edit `data/reshuyot/db_sanity.yaml`.

**Organization**: US1 (P1) reads Screen 1 `מחוז חיפה` and `נפת גדור` after the date is applied last. US2 (P1) reads Screen 7 alerts `table_data` without a hierarchy-menu miss and without a false `חזרה לדוח` failure. US3 (P2) keeps Screens 2–7 apply order. US1 and US2 both edit `pages/authorities_status/page.py`, in that order. Later page edits wait so the writes do not collide.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`select_screen_1_filter`, `wait_for_screen_1_idle`, `_live_filter_labels`, `_require_filter_label`, `read_screen_1_metrics`, `_read_date`, `_read_tab_section`, `_visuals_under_tab`, `_grid_matches_distinctive`, `_open_tab_chart`, `_open_show_as_table`, `_back_to_report`, `_export_view_open`, `_export_grid_open`, `apply_block_filters`)
- Sanity tests: `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` (edit only if the page wait cannot satisfy the contract), `test_screen2_sanity.py`, `test_screen3_sanity.py`, `test_screen7_sanity.py`, `yaml_screen.py`
- Golden file, unchanged: `data/reshuyot/db_sanity.yaml` (`screen_1_national_status.filters`, `screen_1_national_status.date`, `screen_7_educational_institutions.bottom_tabs_section.alerts`)
- Shared-helper unit tests, unchanged: `tests/unit/test_visual_table_bounds.py`, `tests/unit/test_visual_table_hit.py`, `tests/unit/test_scope_host.py`
- Live gate: `tests/sanity/authorities_status_dashboard/`
- Evidence: `result/runs/20261223_095449/`, `result/runs/20261223_091057/`, `result/runs/20261223_094703/`
- Contracts: `specs/080-authorities-filter-read-screen7-table/contracts/screen1-filter-apply-read.md`, `specs/080-authorities-filter-read-screen7-table/contracts/screen7-show-as-table.md`, `specs/080-authorities-filter-read-screen7-table/contracts/other-screens-filter-order.md`
- OFF-LIMITS: `core/`, `specs/079-authorities-run-094125-failures/`, `pages/public_inquiries/page.py`, `pages/hosen_status/page.py`, `pages/alerts_analysis/population_page.py`, `pages/fleet_dashboard/main_dashboard_page.py`

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in the edited Python stay English. Do not put `בחירת מחוז`, `בחירת נפה`, `בחירת תאריך`, `הצג כטבלה`, `חזרה לדוח`, or `התרעות` under `core/`. Do not return empty Screen 1 filter labels while the live controls still paint the selected values. Do not read the Screen 7 `סה"כ אירועים` grid as `מתחילת_המלחמה`. Do not treat a hierarchy-only menu as Show as a table. Do not let `_back_to_report` replace a Screen 7 menu miss. Do not reorder Screens 2–7 apply helpers. Do not change `DEFAULT_TIMEOUT`, `LOAD_TIMEOUT_MS`, `Slicer`, `VisualTable.read_rows`, or `collect_virtualized_rows`. Do not edit `data/reshuyot/db_sanity.yaml`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record why Screen 1 and Screen 7 failed on run `20261223_095449`

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/080-authorities-filter-read-screen7-table"`. Git checkout stays `test/rescue-dashborad`. Confirm `.cursor/rules/specify-rules.mdc` points at `specs/080-authorities-filter-read-screen7-table/plan.md`. Do not edit `specs/079-authorities-run-094125-failures/`, `core/`, or `data/reshuyot/db_sanity.yaml`.
- [X] T002 [P] Inventory without editing. In `result/runs/20261223_095449/junit.xml`, confirm Screen 1 failed with `dashboard.screen_1_national_status.filters.district: ui='' golden='מחוז חיפה'` and Screen 7 failed with `'חזרה לדוח' did not leave Show as a table (back_visible=True, export_grid=False)` after `'הצג כטבלה' was not in the context menu`. Confirm `result/runs/20261223_095449/authorities_status/screen1/test_authorities_screen1_matches_golden/screenshot.png` paints `מחוז חיפה`, `נפת גדור`, and date `15/06/2025`. Confirm `result/runs/20261223_095449/authorities_status/screen1/test_authorities_screen1_matches_golden/steps.csv` applied district, then remaining slicers, then date. Confirm `result/runs/20261223_095449/authorities_status/screen7/test_authorities_screen7_matches_golden/screenshot.png` shows the alerts chart, a hierarchy menu, and a table with `סה"כ אירועים`. Confirm `result/runs/20261223_091057/junit.xml` failed Screen 1 with `filters.sub_district: ui=[] golden=['נפת גדור']` and passed Screens 2 and 3. Confirm `result/runs/20261223_094703/junit.xml` passed Screen 7. In `data/reshuyot/db_sanity.yaml`, confirm Screen 1 `filters.district: "מחוז חיפה"`, `filters.sub_district` contains `נפת גדור`, `date: "15/06/2025"`, and Screen 7 alerts `tab_name: "התרעות"` with `time_range_filter: "מתחילת המלחמה"`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged by this task.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Confirm the authorities page already owns Screen 1 filter apply/read and Screen 7 Show-as-a-table helpers. No new `core/` API.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, confirm `select_screen_1_filter` applies district and sub-district through SmartFilter chips and calls `_require_filter_label`. Confirm `_live_filter_labels` waits for matching chips, then falls back to combobox text, and treats placeholder `בחירת מחוז` / `בחירת נפה` as empty. Confirm `wait_for_screen_1_idle` waits for a spinner and the report-ready locator only. Confirm `read_screen_1_metrics` currently reads district, then `_read_date`, then sub-district. Confirm `_read_tab_section` searches `_visuals_under_tab` with `_grid_matches_distinctive`, then calls `_open_show_as_table(self._open_tab_chart(), tab_name)` inside `try` / `finally` with `_back_to_report`. Confirm `_open_show_as_table` right-clicks the visual and raises with `_open_menu_text` when `הצג כטבלה` is missing. Confirm `_back_to_report` raises when `_export_view_open` is true after a missed click. Confirm `apply_block_filters` applies `date` first. Do not add a filter helper or table-menu helper to `core/`. Do not change those methods in this task.
- [X] T004 [P] In `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, confirm the working-tree apply order is district, then remaining non-date filters, then date last, each followed by `wait_for_screen_1_idle`. Confirm `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` and `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` still apply the date before slicers. Confirm `tests/sanity/authorities_status_dashboard/yaml_screen.py` still calls `apply_block_filters`. Do not edit those files in this task.

**Checkpoint**: The page can apply Screen 1 filters, read SmartFilter chips, open Show as a table, and return with `חזרה לדוח`. Shared readers are unchanged. Screen 1 live-label wait, Screen 7 menu recovery, and the Screens 2–7 apply-order inventory are not implemented yet.

---

## Phase 3: User Story 1 - Screen 1 reads the painted district and sub-district (Priority: P1) 🎯 MVP

**Goal**: After Screen 1 applies `מחוז חיפה`, then `נפת גדור`, then date `15/06/2025`, `read_screen_1_metrics` returns those live filter labels. The golden compare sees `מחוז חיפה` and `נפת גדור`.

**Independent Test**: After the Screen 1 golden filters and date, `read_screen_1_metrics()["filters"]["district"]` is `מחוז חיפה` and `filters.sub_district` contains `נפת גדור`. The live check is T010.

### Implementation for User Story 1

- [X] T005 [US1] In `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, keep apply order as `district`, then remaining non-date filters, then date last. After each selection, keep `page.wait_for_screen_1_idle()`. After the date apply, wait until Screen 1 is idle before `read_screen_1_metrics()`. Update the test docstring so step 1 matches that order. Do not add locators to the test. Do not edit `data/reshuyot/db_sanity.yaml`. Depends on T003 and T004.
- [X] T006 [US1] In `pages/authorities_status/page.py`, after `select_screen_1_filter("district", ...)`, wait until `_live_filter_labels("district")` contains the requested district and Screen 1 is idle. After `select_screen_1_filter("sub_district", ...)`, wait until `_live_filter_labels("sub_district")` contains the requested sub-district and `_live_filter_labels("district")` still contains the district. After `select_screen_1_filter("date", ...)`, wait until Screen 1 is idle and both live district and sub-district labels are present again. Bound each wait by `self.timeout`. A timeout raises with the shown labels. English comments. Do not edit `core/`. Depends on T005.
- [X] T007 [US1] In `pages/authorities_status/page.py` `read_screen_1_metrics`, read `_live_filter_labels("district")` and `_live_filter_labels("sub_district")` before `_read_date()`. Keep the return shape `{"date", "filters": {"district", "sub_district"}, "survey_status", "authorities_status", "facilities", "missing_daily_report"}`. Prefer a matching SmartFilter chip. Fall back to combobox text only when that text is a selected label. Do not treat placeholder `בחירת מחוז` or `בחירת נפה` as a selected label. Depends on T006.
- [X] T008 [US1] In `pages/authorities_status/page.py` `_live_filter_labels` and the Screen 1 read path, do not return `""` or `[]` while the live controls still paint the selected labels. If the wait ends and the labels are still absent, raise `AssertionError` with the slicer role name and the shown labels. Keep `_require_filter_label` as the apply-time check. Do not change `Slicer` in `core/components/slicer.py`. Depends on T007.
- [X] T009 [US1] If T006–T008 still leave Screen 1 reading empty labels, add a page-object wait in `pages/authorities_status/page.py` that `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` can call after the date apply and before `read_screen_1_metrics()`. Keep locators on the page. Do not add Playwright locators to the test body. Skip this edit when T006–T008 already restore the live labels. Depends on T008.

**Checkpoint**: Screen 1 apply stays date last. Metrics read district and sub-district before the date. Empty painted labels are no longer returned. The live Screen 1 test has not been run yet. Screen 7 table helpers are still later.

- [X] T010 [US1] When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v`. Screen 1 must read `filters.district` `מחוז חיפה` and `filters.sub_district` containing `נפת גדור`. A catalog or report-ready timeout is recorded as a load failure. `district: ui=''` or `sub_district: ui=[]` returns to T006–T009. Do not edit `data/reshuyot/db_sanity.yaml` to make this run pass. Depends on T009.

**Checkpoint**: User Story 1 is independently testable. Screen 1 reads the painted Haifa filters after the date apply.

---

## Phase 4: User Story 2 - Screen 7 alerts table opens or is already readable (Priority: P1)

**Goal**: Screen 7 selects `התרעות`, then `מתחילת המלחמה`, and reads alerts `table_data`. If Show as a table must open, the menu contains `הצג כטבלה`. After the read, the report view returns. A menu miss does not become a `חזרה לדוח` failure.

**Independent Test**: Screen 7 `bottom_tabs_section.alerts.table_data` is read without `'הצג כטבלה' was not in the context menu` and without `'חזרה לדוח' did not leave Show as a table`. The live check is T015.

### Implementation for User Story 2

- [X] T011 [US2] In `pages/authorities_status/page.py` `_read_tab_section`, after clicking `התרעות` and `מתחילת המלחמה`, wait until the tab is idle, then search `_visuals_under_tab("התרעות")` for a grid whose headers include `מתחילת המלחמה` through `_grid_matches_distinctive`. On a match, read that grid with `_read_header_rows` and do not call `_open_show_as_table`. A grid whose headers are `סה"כ אירועים` is not that match. Bound the wait by `self.timeout`. Keep `read_screen_7_metrics` returning `read_block_metrics`. Do not click `שבוע אחרון`. Do not edit `data/reshuyot/db_sanity.yaml`. Depends on T003 and T010.
- [X] T012 [US2] In `pages/authorities_status/page.py` `_open_show_as_table`, treat a context menu of `הצג את הרמה הבאה` / `הרחב לרמה הבאה` with no `הצג כטבלה` as a miss. Dismiss that menu. Retry from the visual header, keyboard context menu, or `אפשרויות` / more-options control. Click `הצג כטבלה` or `Show as a table` when it is present. Confirm the export view with visible `חזרה לדוח` or the export grid. Do not treat a hierarchy-only menu as success. Keep the failure message naming the open menu items. Screens 1–6 callers of `_open_show_as_table` must keep working. Do not edit `core/`. Depends on T011.
- [X] T013 [US2] In `pages/authorities_status/page.py` `_back_to_report`, when Show as a table opened, click compact `חזרה לדוח` and require that control to leave. When Show as a table never opened, dismiss leftover menus and return cleanly if the export grid is closed. A compact-back hit with `export_grid=False` after a menu miss is not a table-view failure. Keep Screen 5 able to leave a real table view. Do not ignore `_back_to_report` failures on every screen. Depends on T012.
- [X] T014 [US2] In `pages/authorities_status/page.py` `_read_tab_section`, keep `finally: self._back_to_report(tab_name)`. If `_open_show_as_table` raises, `finally` must not replace that error with `'חזרה לדוח' did not leave Show as a table`. After a successful table read, the next tab click happens only after the report view is back. Do not edit `tests/sanity/authorities_status_dashboard/test_screen7_sanity.py` unless the page edit cannot make the contract observable. Depends on T013.

**Checkpoint**: Screen 7 alerts prefers an already visible `מתחילת המלחמה` grid. A hierarchy menu retries from the visual header. A menu miss stays the original error. The live Screen 7 test has not been run yet.

- [X] T015 [US2] When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Screen 7 must read alerts `table_data` without `'הצג כטבלה' was not in the context menu` and without `'חזרה לדוח' did not leave Show as a table`. A catalog or report-ready timeout is recorded as a load failure. Those two menu or back errors return to T011–T014. A later `table_data` value mismatch is recorded and does not authorize a YAML edit in this slice. Do not edit `data/reshuyot/db_sanity.yaml` to make this run pass. Depends on T014.

**Checkpoint**: User Story 2 is independently testable. Screen 7 alerts table read no longer fails on the hierarchy menu or the false `חזרה לדוח` error.

---

## Phase 5: User Story 3 - Other authorities screens keep their current apply order (Priority: P2)

**Goal**: Screens 2 and 3 keep date-first apply. Screens 4–7 keep `apply_block_filters` date-first. Screen 7 stays gated on the alerts table path.

**Independent Test**: Screens 2–6 keep their current apply helpers. Screen 7 is gated on the alerts table path. The live check is T017.

### Implementation for User Story 3

- [X] T016 [P] [US3] Confirm without editing that `tests/sanity/authorities_status_dashboard/test_screen2_sanity.py` still applies the date, then slicers. Confirm `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` still applies the date, then slicers. Confirm `pages/authorities_status/page.py` `apply_block_filters` still applies `date` first, then non-null filters. Confirm `tests/sanity/authorities_status_dashboard/yaml_screen.py` still calls `page.apply_block_filters(expected)`. Do not reorder those helpers in this slice. If a live run shows Screens 2–7 reading empty filter labels after date apply, stop and record that as a new slice. Depends on T004.
- [X] T017 [US3] When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`. Screens 2 and 3 must stay green with their current apply order. A catalog or report-ready timeout is recorded as a load failure. Do not change Screen 2 or Screen 3 apply order to make this run pass. Depends on T016 and T015.

**Checkpoint**: Screens 2 and 3 still pass. Screens 4–7 apply order is unchanged. Screen 7 remains gated on US2.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm shared helpers, the golden file, `core/`, and the full authorities suite after US1–US3

- [X] T018 Run `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`. These unit tests must pass. Do not edit `core/components/` to make them pass. Depends on T014.
- [X] T019 Confirm `git diff -- core/` is empty. Confirm this slice added no further edit to `data/reshuyot/db_sanity.yaml`. Confirm `pages/authorities_status/page.py` still owns `בחירת מחוז`, `בחירת נפה`, `בחירת תאריך`, `הצג כטבלה`, `חזרה לדוח`, and `התרעות`. Depends on T017 and T018.
- [X] T020 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`. Screen 1 and Screen 7 are the live gate from T010 and T015. Screens 2 and 3 stay the apply-order gate from T017. A catalog or report-ready timeout is recorded as a load failure. Do not edit `data/reshuyot/db_sanity.yaml` to make this run pass. Depends on T019.
- [X] T021 Run the validation steps in `specs/080-authorities-filter-read-screen7-table/quickstart.md`. Confirm Screen 1 reads `מחוז חיפה` and `נפת גדור`, Screen 7 reads the alerts table without a hierarchy-menu miss, and Screens 2 and 3 stay green. Depends on T020.
- [X] T022 If any implementation edit touched `core/`, run `.\.venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/` and require 100% pass. If `core/` has no diff, record that fleet smoke is not required. Depends on T019.

**Checkpoint**: The slice is complete when Screen 1 reads the painted filters, Screen 7 reads the alerts table, Screens 2 and 3 still pass, `core/` has no diff, and the golden file has no diff from this slice.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 can start together.
- **Foundational (Phase 2)**: Depends on Setup. T003 and T004 can start together. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. MVP.
- **User Story 2 (Phase 4)**: Depends on Foundational and on US1 page writes finishing, because both stories edit `pages/authorities_status/page.py`. Independently testable with the Screen 7 sanity test.
- **User Story 3 (Phase 5)**: Depends on Foundational for the apply-order inventory (T016). The live Screens 2 and 3 run waits for US2 so Screen 7 helper edits are already in place.
- **Polish (Phase 6)**: Depends on US1, US2, and US3.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. No dependency on US2 or US3.
- **User Story 2 (P1)**: Starts after Phase 2. Page edits wait for US1 so `pages/authorities_status/page.py` is not written by two stories at once. The Screen 7 test does not need Screen 1 filters.
- **User Story 3 (P2)**: Inventory can start after Phase 2. Live Screens 2 and 3 wait for US2.

### Within Each User Story

- Inventory before implementation
- Apply-order and wait before the metric read
- Measure-grid wait before Show as a table
- Menu recovery before `_back_to_report`
- Live sanity after the story implementation
- Story complete before the next page-edit story

### Parallel Opportunities

- T001 and T002 can run in parallel
- T003 and T004 can run in parallel
- T016 can start after T004, in parallel with US1 and US2 implementation, because it does not edit files
- Live Screen 1 (T010) and the US3 inventory (T016) can run in parallel after US1 implementation
- T018 can run after T014, in parallel with T015 if the portal session is busy

---

## Parallel Example: User Story 1

```text
# After Phase 2, US1 page and test edits stay sequential because they share the Screen 1 apply/read path:
Task: "T005 keep date-last apply in tests/sanity/authorities_status_dashboard/test_screen1_sanity.py"
Task: "T006 wait for live district and sub-district labels in pages/authorities_status/page.py"
Task: "T007 read filters before date in pages/authorities_status/page.py"

# After US1 implementation, these checks do not edit the same files:
Task: "T010 live Screen 1 sanity"
Task: "T016 confirm Screens 2-7 apply order without editing"
```

## Parallel Example: User Story 2

```text
# US2 page edits stay sequential on pages/authorities_status/page.py:
Task: "T011 wait for the alerts measure grid"
Task: "T012 recover _open_show_as_table from a hierarchy menu"
Task: "T013 stabilize _back_to_report"
Task: "T014 keep the original menu error in finally"

# After T014:
Task: "T015 live Screen 7 sanity"
Task: "T018 unit helpers tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py"
```

## Parallel Example: User Story 3

```text
# Inventory does not edit files:
Task: "T016 confirm test_screen2_sanity.py, test_screen3_sanity.py, apply_block_filters, and yaml_screen.py"

# Live regression waits for US2:
Task: "T017 live Screens 2 and 3 sanity"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: T010 Screen 1 reads `מחוז חיפה` and `נפת גדור`
5. Continue to US2 only after Screen 1 is green

### Incremental Delivery

1. Setup + Foundational → slice pinned, current helpers confirmed
2. US1 → Screen 1 filter read after date → live T010
3. US2 → Screen 7 alerts table path → live T015
4. US3 → Screens 2 and 3 keep date-first apply → live T017
5. Polish → unit helpers, `core/` and YAML unchanged, full authorities suite

### Parallel Team Strategy

US1 and US2 both edit `pages/authorities_status/page.py`, so one implementer should take those stories in order. A second person can run T016 inventory while US1 is in progress. Live portal runs stay sequential because they share the authorities dashboard session.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently testable with its live sanity command
- Do not edit `data/reshuyot/db_sanity.yaml` in this slice
- Do not switch git branches
- Suggested MVP: User Story 1 only
