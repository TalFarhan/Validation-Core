---
description: "Task list for stabilizing authorities status dashboard sanity tests"
---

# Tasks: Stabilize Authorities Status Dashboard Sanity Tests

**Input**: Design documents from `/specs/078-authorities-sanity-stabilize/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/date-apply.md, contracts/district-select-read.md, contracts/screen4-survey-count.md, quickstart.md

**Tests**: Spec 078 does not require new browser-free unit tests. Independent checks are the live Screen 1, 2, 4, and 7 sanity tests and the full authorities sanity suite. This slice does not edit `core/portal`, `ReportShell`, or shared navigation. Fleet smoke is a completion gate only when `core/` has a diff (T020). A portal or report-ready timeout is environment. Do not edit the golden file to make a live run pass.

**Organization**: US1 (P1) keeps Screen 1 on `מחוז חיפה`. US2 (P1) scrolls the Screen 2 date list to `10/03/2026`. US3 (P1) reads the painted Screen 4 survey count `1`. US4 (P1) changes a leftover Screen 6 date `09/06/2026` to Screen 7 `10/06/2026`. US5 (P2) keeps `core/` and Screens 3, 5, and 6 on their current contracts. US1–US4 all edit `pages/authorities_status/page.py`, in that order. Later stories start after the previous page edit so the writes do not collide. US5 starts after all four.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, US4, or US5 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`select_screen_1_filter`, `select_screen_2_filter`, `_select_date`, `_pick_open_date`, `_scroll_date_list`, `_date_scroll_container`, `_raise_date_not_visible`, `_chips`, `_selected_filter_label`, `read_screen_1_metrics`, `read_screen_4_metrics`, `_read_summary`, `_fill_summary`, `_metric_near`, `_digit_text`, `apply_block_filters`)
- Sanity tests, unchanged unless a page method cannot satisfy the current assertion: `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `test_screen2_sanity.py`, `test_screen4_sanity.py`, `test_screen7_sanity.py`, `yaml_screen.py`
- Golden file, read and not edited: `data/reshuyot/db_sanity.yaml` (`screen_1_national_status`, `screen_2_service_targets`, `screen_4_protection_and_activation`, `screen_7_educational_institutions`)
- Shared-helper unit tests, unchanged: `tests/unit/test_visual_table_bounds.py`, `tests/unit/test_visual_table_hit.py`, `tests/unit/test_scope_host.py`
- Live gate: `tests/sanity/authorities_status_dashboard/`
- Contracts: `specs/078-authorities-sanity-stabilize/contracts/date-apply.md`, `specs/078-authorities-sanity-stabilize/contracts/district-select-read.md`, `specs/078-authorities-sanity-stabilize/contracts/screen4-survey-count.md`
- OFF-LIMITS: `core/`, `data/reshuyot/db_sanity.yaml`, `specs/077-public-inquiries-feedback-date-range/`, `pages/public_inquiries/page.py`, `pages/hosen_status/page.py`, `pages/alerts_analysis/population_page.py`, `pages/fleet_dashboard/main_dashboard_page.py`, `db/`

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in the edited Python stay English. Do not put `בחירת מחוז`, `בחירת תאריך`, `בחירת נפה`, or `רשויות הזינו את הסקר` under `core/`. Do not treat `Slicer.select` returning after two attempts as a selected district. Do not click the center of a district dropdown that has a clear or eraser icon. Do not replace `_pick_open_date` with a second scroll helper. Do not treat Escape as a committed date. Do not change `_measure_text` for every table on the page. Do not change `DEFAULT_TIMEOUT`, `LOAD_TIMEOUT_MS`, `Slicer`, `VisualTable.read_rows`, or `collect_virtualized_rows`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record why Screens 1, 2, 4, and 7 failed on run `20261220_084406`

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/078-authorities-sanity-stabilize"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/077-public-inquiries-feedback-date-range/`, `core/`, or `data/reshuyot/db_sanity.yaml`.
- [X] T002 [P] Inventory without editing. In `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, confirm `test_authorities_screen1_matches_golden` applies the golden date, then each golden slicer, then compares `read_screen_1_metrics()`. In `pages/authorities_status/page.py`, confirm `select_screen_1_filter` calls `Slicer.select` when a `בחירת מחוז` combobox exists and otherwise `_select_sandbox`, and that `read_screen_1_metrics` reads district only through `_chips("בחירת מחוז")`. Confirm `_pick_open_date` already loops `_visible_date_choice` and `_scroll_date_list`. Confirm `_select_date` raises when the combobox text does not contain the requested date. Confirm `read_screen_4_metrics` uses `read_block_metrics` and `_read_summary` / `_metric_near` for `רשויות_הזינו_את_הסקר`. Confirm `apply_block_filters` calls `_select_date` for a scalar date. In `core/components/slicer.py`, confirm `Slicer.select` returns after two attempts even when the combobox does not show the value. Confirm `data/reshuyot/db_sanity.yaml` has Screen 1 `date: "15/06/2025"` and `district: "מחוז חיפה"`, Screen 2 `date: "10/03/2026"`, Screen 4 `רשויות_הזינו_את_הסקר: 1`, Screen 6 `date: "09/06/2026"`, and Screen 7 `date: "10/06/2026"`. Confirm run `result/runs/20261220_084406` failed Screen 1 with `district: ui=''`, Screen 2 with `Open date option '10/03/2026' was not visible`, Screen 4 with `רשויות_הזינו_את_הסקר: ui='' golden=1`, and Screen 7 with combobox `'09/06/2026'` not containing `'10/06/2026'`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Confirm the authorities page already owns date picking, district selection, and summary reads. No new `core/` API.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, confirm `_select_date` opens `בחירת תאריך`, `_pick_open_date` clicks a visible date row, `_selected_filter_label` already falls back from sandbox chips to combobox text, and `_digit_text` already reads an SVG digit. Confirm `_screen_1_settle` returns false, which lets `Slicer.select` finish without a matching combobox label. Do not add a date picker or district helper to `core/components/slicer.py`. Do not import public inquiries, Hosen, population, or alerts date helpers. Do not change `select_screen_1_filter`, `_pick_open_date`, `_select_date`, or `read_screen_4_metrics` in this task.

**Checkpoint**: The page can open its own date list, district control, and survey card. Shared readers are unchanged. District verify, date-list scroll, survey-count read, and Screen 7 date retry are not implemented yet.

---

## Phase 3: User Story 1 - Screen 1 keeps the golden district (Priority: P1) 🎯 MVP

**Goal**: After Screen 1 applies `15/06/2025`, `מחוז חיפה`, and `נפת גדור`, the live district control shows `מחוז חיפה` and `read_screen_1_metrics()["filters"]["district"]` returns that label.

**Independent Test**: After Screen 1 filters are applied, `read_screen_1_metrics()["filters"]["district"]` equals `מחוז חיפה`. A placeholder `בחירת מחוז` or an empty chip fails before the survey compare. The live check is T015.

### Implementation for User Story 1

- [X] T004 [US1] In `pages/authorities_status/page.py` `select_screen_1_filter`, keep the date branch on `_select_date`. For `district` and `sub_district`, resolve the live `בחירת מחוז` or `בחירת נפה` control. When opening a dropdown, click the chevron or a point away from any clear or eraser icon. Do not click the center of a control that has that icon. Choose `מחוז חיפה` or `נפת גדור` from the open list, scrolling that list when the row is not in the first viewport. `Slicer.select` may still click a named option. Its return is not success by itself. Keep the signature `select_screen_1_filter(self, slicer_id: str, value: str) -> None`. English comments. Do not edit `core/components/slicer.py`. Do not change `_pick_open_date` in this task.
- [X] T005 [US1] In `pages/authorities_status/page.py`, after district or sub-district select and `wait_for_screen_1_idle()`, require the live control to show the requested label. Read that label the way `_selected_filter_label` already does: sandbox chip when present, otherwise combobox text. A placeholder `בחירת מחוז`, an empty chip, or a combobox that still lacks `מחוז חיפה` raises `AssertionError` with the shown value and the requested label. A later `נפת גדור` selection does not clear `מחוז חיפה`. Depends on T004.
- [X] T006 [US1] In `pages/authorities_status/page.py` `read_screen_1_metrics`, stop reading district and sub-district only through `_chips`. Use the same live-control read as T005: chip first, then combobox text. Return `מחוז חיפה` when that is the shown district. Return `""` only when the live control has no selected district. Keep the return shape of `read_screen_1_metrics`. Do not edit `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` unless the page change cannot satisfy the current `filters.district` assertion. Do not edit `data/reshuyot/db_sanity.yaml`. Depends on T005.

**Checkpoint**: Screen 1 select finishes only when the live district control shows `מחוז חיפה`. The metrics read returns that label. Date-list scroll, Screen 4 survey count, and Screen 7 date retry are still later stories. The live Screen 1 test has not been run yet.

---

## Phase 4: User Story 2 - Screen 2 reaches a date below the first viewport (Priority: P1)

**Goal**: Screen 2 selects golden date `10/03/2026` even when that row is below the first painted page of the open date list.

**Independent Test**: `select_screen_2_filter("date", "10/03/2026")` leaves the date combobox showing `10/03/2026`. A miss after the list stops moving still raises with the visible rows. The live check is T016.

### Implementation for User Story 2

- [X] T007 [US2] In `pages/authorities_status/page.py` `_pick_open_date`, keep the existing bounded search. Click a visible matching radio, option, or slicer row immediately. When `10/03/2026` is absent, scroll the open `[role='listbox']` or popup scroller, not only `[class*='scrollRegion']` if that node does not move this list. After each scroll, wait until the last visible date row changes. Keep `_visible_date_choice` and `_date_pattern`. A first-viewport date such as `15/06/2025` is clicked without a full-list walk. Do not add a second scroll helper. Do not type the date into the combobox. Do not edit `core/`. Depends on T006 because this task edits `pages/authorities_status/page.py`.
- [X] T008 [US2] In `pages/authorities_status/page.py` `_pick_open_date` and `_scroll_date_list`, stop when the target row is visible, the last visible date row does not change, or the bounded budget ends. A scroll that leaves the list at the top is not a completed search. If the target is still absent, call `_raise_date_not_visible` with the requested date and the rows then on screen. Keep the current error shape `Open date option {value!r} was not visible. rows=...`. Do not edit `data/reshuyot/db_sanity.yaml` to a nearer date. Depends on T007.

**Checkpoint**: Screen 2 can scroll to `10/03/2026`. A stuck list still raises with the visible rows. Screen 7 combobox retry is still US4. The live Screen 2 test has not been run yet.

---

## Phase 5: User Story 3 - Screen 4 reads the painted survey count (Priority: P1)

**Goal**: `read_screen_4_metrics` returns `summary.רשויות_הזינו_את_הסקר` equal to the painted `1`.

**Independent Test**: `read_screen_4_metrics` returns `summary.רשויות_הזינו_את_הסקר` equal to `1`. An empty string fails on that YAML path. The live check is T017.

### Implementation for User Story 3

- [X] T009 [US3] In `pages/authorities_status/page.py`, keep `read_screen_4_metrics` and the golden walk. For summary key `רשויות_הזינו_את_הסקר`, locate the visible caption `רשויות הזינו את הסקר` and read that card. Accept a pure number beside the caption. Accept the leading digit on a line such as `1 רשויות מתוך 259`. Do not change `_measure_text` for every table and summary on the page. Do not insert `1` when the card has no digit. English comments. Depends on T008 because this task edits `pages/authorities_status/page.py`.
- [X] T010 [US3] In `pages/authorities_status/page.py`, when the Screen 4 survey card `inner_text` has no digit, read SVG `text` / `tspan`, including `text.value`, on that card. Reuse the local `_digit_text` pattern if it fits. Return the digit string. Return `""` only when no digit is painted. After this value is `1`, leave `רשויות_מתוך` on the existing summary walk so it can still compare to `259`. Do not edit `tests/sanity/authorities_status_dashboard/yaml_screen.py` or `data/reshuyot/db_sanity.yaml`. Depends on T009.

**Checkpoint**: The Screen 4 compare can see `1` for the survey count. Screen 7 date retry is still US4. The live Screen 4 test has not been run yet.

---

## Phase 6: User Story 4 - Screen 7 changes the leftover Screen 6 date (Priority: P1)

**Goal**: After Screen 7 opens on a tab left at `09/06/2026`, `apply_block_filters` leaves the date combobox showing `10/06/2026`.

**Independent Test**: After Screen 7 opens on a tab whose date is `09/06/2026`, `apply_block_filters` leaves the date combobox showing `10/06/2026`. The live check is T018.

### Implementation for User Story 4

- [X] T011 [US4] In `pages/authorities_status/page.py` `_select_date`, re-resolve the visible `בחירת תאריך` combobox on the current screen. After `_pick_open_date` clicks a row, re-read the combobox. Success is combobox text that contains the requested date. Escape is not success by itself. If the combobox still shows a leftover value such as `09/06/2026` after a `10/06/2026` apply, click the visible target row once more and wait for the combobox text. On a second mismatch, raise `AssertionError` with the shown combobox text and the requested date. Retry only when the combobox does not already contain the requested date, so Screens 1, 3, and 6 keep a matching date. Keep `_select_date(self, value: str, settle=...)`. Do not reload the report between Screen 6 and Screen 7. Do not edit `data/reshuyot/db_sanity.yaml`. Depends on T010 because this task edits `pages/authorities_status/page.py`.

**Checkpoint**: Screen 7 apply succeeds only when the combobox contains `10/06/2026`. Shared date callers still accept `DD/MM/YYYY`. The live Screen 7 test has not been run yet.

---

## Phase 7: User Story 5 - Shared helpers and passing screens keep their contracts (Priority: P2)

**Goal**: `core/` has no diff from this slice. Screens 3, 5, and 6 still apply their golden dates and filters. Existing visual-table unit tests still pass.

**Independent Test**: `git diff -- core/` is empty. `data/reshuyot/db_sanity.yaml` is unchanged. `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q` passes. The live full-suite check is T019.

### Implementation for User Story 5

- [X] T012 [P] [US5] Confirm `git diff -- core/` is empty. The diff for this slice may include `pages/authorities_status/page.py`. It must not include `core/components/slicer.py`, `core/components/kpi.py`, `core/components/visual_table.py`, `core/components/virtual_grid.py`, `core/portal/page.py`, `pages/public_inquiries/page.py`, `pages/hosen_status/page.py`, or `data/reshuyot/db_sanity.yaml`. Confirm `core/` contains none of `בחירת מחוז`, `בחירת תאריך`, `בחירת נפה`, or `רשויות הזינו את הסקר` added by this slice. Confirm `_select_date` still accepts a `DD/MM/YYYY` string. Do not edit those paths to satisfy this task. If `core/` has a diff, stop and satisfy T020 before calling the slice done. Depends on T011.
- [X] T013 [P] [US5] Run `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`. Do not edit those tests. Do not edit `core/` to make them pass. A failure here means this slice changed a shared helper and must be reverted before T014. Depends on T011.

**Checkpoint**: Shared helpers match their existing tests. The authorities page is the only product edit.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Run the offline set from quickstart.md, then the targeted and full live sanity checks when a portal session exists

- [X] T014 Run the offline command from `specs/078-authorities-sanity-stabilize/quickstart.md`: `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`. All of those tests pass. Confirm `data/reshuyot/db_sanity.yaml` still contains Screen 1 `district: "מחוז חיפה"`, Screen 2 `date: "10/03/2026"`, Screen 4 `רשויות_הזינו_את_הסקר: 1`, and Screen 7 `date: "10/06/2026"`. Do not edit the golden file.
- [X] T015 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v`. Screen 1 reads `filters.district` as `מחוז חיפה`. A catalog or report-ready timeout is recorded as a load failure. An empty district or a national unfiltered view returns to T004–T006. Do not edit `data/reshuyot/db_sanity.yaml` to make this run pass.
- [ ] T016 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v`. Screen 2 selects `10/03/2026` and compares the golden block. A catalog or report-ready timeout is recorded as a load failure. `Open date option '10/03/2026' was not visible` while the list is still at the top returns to T007–T008. Do not edit the golden date.
- [X] T017 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`. Screen 4 reads `רשויות_הזינו_את_הסקר` as `1`. A catalog or report-ready timeout is recorded as a load failure. `ui='' golden=1` returns to T009–T010. Do not edit the golden integer.
- [ ] T018 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Screen 7 applies `10/06/2026` on a tab that may still show `09/06/2026`. A catalog or report-ready timeout is recorded as a load failure. Combobox `'09/06/2026' does not contain '10/06/2026'` returns to T011. Do not edit the golden date.
- [ ] T019 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`. All 7 tests pass, including Screens 3, 5, and 6. A catalog or report-ready timeout is recorded as a load failure. A Screen 1, 3, 5, or 6 date mismatch returns to T007, T008, or T011. Do not edit the golden file or weaken the sanity compares.
- [X] T020 In the same change, confirm `git diff --name-only -- core/ core/portal/` is empty. Fleet smoke stays unrun in that case. If either path has a diff, run `.\.venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` and require a pass at 100% before the slice is done. Do not change fleet tests to obtain that pass.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. MVP. No dependency on US2–US5.
- **User Story 2 (Phase 4)**: Depends on Foundational and on T006, because T007–T008 edit `pages/authorities_status/page.py` after the Screen 1 district change.
- **User Story 3 (Phase 5)**: Depends on T008, because T009–T010 edit the same page file.
- **User Story 4 (Phase 6)**: Depends on T010, because T011 edits `_select_date` on the same page file after the date-list scroll from US2.
- **User Story 5 (Phase 7)**: Depends on T011. It checks that those edits stayed out of `core/`.
- **Polish (Phase 8)**: Depends on US1–US5.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. T004 then T005 then T006 edit the page in order. Independently testable by the live Screen 1 check in T015.
- **User Story 2 (P1)**: Starts after T006. Independently testable by Screen 2 selecting `10/03/2026`. The live check is T016.
- **User Story 3 (P1)**: Starts after T008. Independently testable by Screen 4 reading survey count `1`. The live check is T017.
- **User Story 4 (P1)**: Starts after T010. Uses the US2 date-list search. Independently testable by Screen 7 changing `09/06/2026` to `10/06/2026`. The live check is T018.
- **User Story 5 (P2)**: Starts after T011. No product code of its own. Independently testable by the empty `core/` diff and the shared unit tests.

### Within Each User Story

- T004 finishes before T005. T005 finishes before T006.
- T007 finishes before T008.
- T009 finishes before T010.
- T011 waits until T007–T008 have landed, because Screen 7 uses the same `_select_date` path.
- US5 runs after all page edits.
- T015–T018 run after T014. T019 runs after T015–T018. T020 runs on the finished diff.

### Parallel Opportunities

- T002 can run in parallel with T001.
- T012 and T013 can run in parallel after T011.
- T015, T016, T017, and T018 cannot share one portal session at the same time. Run them sequentially on the reused authorities tab, in screen order, so Screen 7 still sees the leftover Screen 6 date.
- Do not implement T004–T006, T007–T008, T009–T010, and T011 at the same time. They edit `pages/authorities_status/page.py`.

---

## Parallel Example: User Story 1

```text
# After Phase 2, one implementer owns the page sequence:
Task: "T004 open Screen 1 district from the chevron in pages/authorities_status/page.py"
Task: "T005 verify the live district label after select in pages/authorities_status/page.py"
Task: "T006 read district from the live control in read_screen_1_metrics in pages/authorities_status/page.py"
```

## Parallel Example: User Story 5

```text
# After T011, run together:
Task: "Confirm git diff -- core/ is empty"
Task: "pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete T004, T005, and T006.
3. Stop and, when a portal session exists, run `pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v`.
4. Screens 2, 4, and 7 still need US2, US3, and US4.

### Incremental Delivery

1. Setup and foundational confirmation leave product code unchanged.
2. User Story 1 makes Screen 1 keep and read `מחוז חיפה`.
3. User Story 2 scrolls the date list to `10/03/2026`.
4. User Story 3 reads the painted Screen 4 survey count `1`.
5. User Story 4 verifies the Screen 7 combobox after the date-row click.
6. User Story 5 proves `core/` stayed untouched and the existing unit tests still pass.
7. Polish runs the offline set, the four targeted screen tests, then the full authorities sanity suite.

### Parallel Team Strategy

One implementer owns `pages/authorities_status/page.py` through T004–T011 in order. A second person can run T012 and T013 together after T011. Live screen tests stay sequential on the shared portal session.

---

## Notes

- [P] tasks use different files or commands and do not edit `pages/authorities_status/page.py` at the same time.
- [US1], [US2], [US3], [US4], and [US5] map to spec.md. Setup, foundational, and polish tasks have no story label.
- Spec 078 does not require new unit-test files. Live sanity checks are the independent tests.
- Do not commit unless the user asks.
- The live gate needs the existing portal session. A load timeout is not a reason to edit the golden file.
- Total tasks: 20. US1: 3. US2: 2. US3: 2. US4: 1. US5: 2. Setup: 2. Foundational: 1. Polish: 7.
