---
description: "Task list for fixing authorities sanity failures from run 20261222_094125"
---

# Tasks: Fix Authorities Sanity Failures From Run 20261222_094125

**Input**: Design documents from `/specs/079-authorities-run-094125-failures/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen5-table-nav.md, contracts/screen1-survey-count.md, contracts/golden-dwh-verify.md, quickstart.md

**Tests**: Spec 079 does not require new browser-free unit tests. Independent checks are the live Screen 5, Screen 6, Screen 1, Screen 3, Screen 4, Screen 2, and Screen 7 sanity tests and the full authorities sanity suite. This slice does not edit `core/portal`, `ReportShell`, or shared navigation. Fleet smoke is a completion gate only when `core/` has a diff (T022). A portal or report-ready timeout is environment. Do not edit `data/reshuyot/db_sanity.yaml` during Screen 1 or Screen 5 reader fixes. Screen 2 and Screen 7 golden values change only after DWH verification.

**Organization**: US1 (P1) reads Screen 5 from the already-open table and returns to the report so Screens 6 and 7 can open. US2 (P2) reads Screen 1 `survey_status.filled` from the painted survey card. US3 (P3) verifies Screen 2 `protection_data` and Screen 7 `alerts.table_data` against DWH before any YAML edit. US1 and US2 both edit `pages/authorities_status/page.py`, in that order. US3 starts after US1 so Screen 7 can open. Later page edits wait so the writes do not collide.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`read_screen_5_metrics`, `read_block_metrics`, `_read_summary_record`, `_read_wide_menu_rows`, `_read_table_rows`, `_read_pivot_rows`, `_collapsed_summary`, `_export_grid_open`, `_non_authority_export_grid`, `_compact_back_visible`, `_back_to_report`, `_open_show_as_table`, `open_screen_by_title`, `_read_survey_status`, `_survey_measure_text`, `_digit_text`, `_read_protection_data`)
- Sanity tests, unchanged unless a page method cannot satisfy the current assertion: `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py`, `test_screen2_sanity.py`, `test_screen3_sanity.py`, `test_screen4_sanity.py`, `test_screen5_sanity.py`, `test_screen6_sanity.py`, `test_screen7_sanity.py`, `yaml_screen.py`
- Golden file: `data/reshuyot/db_sanity.yaml` (`screen_1_national_status.survey_status.filled`, `screen_2_service_targets.protection_data`, `screen_5_tasks_and_targets.view_mode`, `screen_7_educational_institutions.bottom_tabs_section.alerts.table_data`)
- Shared-helper unit tests, unchanged: `tests/unit/test_visual_table_bounds.py`, `tests/unit/test_visual_table_hit.py`, `tests/unit/test_scope_host.py`
- DWH connection, read-only: `db/connection.py` (`create_db_engine`)
- Live gate: `tests/sanity/authorities_status_dashboard/`
- Evidence: `result/runs/20261222_094125/`
- Contracts: `specs/079-authorities-run-094125-failures/contracts/screen5-table-nav.md`, `specs/079-authorities-run-094125-failures/contracts/screen1-survey-count.md`, `specs/079-authorities-run-094125-failures/contracts/golden-dwh-verify.md`
- OFF-LIMITS: `core/`, `specs/078-authorities-sanity-stabilize/`, `pages/public_inquiries/page.py`, `pages/hosen_status/page.py`, `pages/alerts_analysis/population_page.py`, `pages/fleet_dashboard/main_dashboard_page.py`

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in the edited Python stay English. Do not put `חזרה לדוח`, `הצג טבלה`, `הצג כטבלה`, or `רשויות הזינו את הסקר` under `core/`. Do not reopen the context menu when `חזרה לדוח` is already visible. Do not treat every `רשות` grid as Show as a table. Do not reverse `_digit_text` for every SVG caller. Do not change `_read_protection_data` or the Screen 7 alerts reader to force a golden match. Do not change `DEFAULT_TIMEOUT`, `LOAD_TIMEOUT_MS`, `Slicer`, `VisualTable.read_rows`, or `collect_virtualized_rows`. Do not edit `data/reshuyot/db_sanity.yaml` from a screenshot alone.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record why Screens 1, 2, 5, 6, and 7 failed on run `20261222_094125`

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/079-authorities-run-094125-failures"`. Git checkout stays `test/rescue-dashborad`. Confirm `.cursor/rules/specify-rules.mdc` points at `specs/079-authorities-run-094125-failures/plan.md`. Do not edit `specs/078-authorities-sanity-stabilize/`, `core/`, or `data/reshuyot/db_sanity.yaml`.
- [X] T002 [P] Inventory without editing. In `result/runs/20261222_094125/junit.xml`, confirm Screens 3 and 4 passed and Screens 1, 2, 5, 6, and 7 failed. Confirm Screen 1 failed with `survey_status.filled: ui='53' golden=18` while `result/runs/20261222_094125/authorities_status/screen1/test_authorities_screen1_matches_golden/screenshot.png` paints `18` under `רשויות הזינו את הסקר`. Confirm Screen 2 failed with `protection_data.mamad_mamak.count: ui='317,607' golden=313848` while the Screen 2 screenshot paints `317,607` / `51.4%`. Confirm Screen 5 failed with `'הצג כטבלה' was not in the context menu` and hierarchy items `הצג את הרמה הבאה` / `הרחב לרמה הבאה`. Confirm Screens 6 and 7 failed in `open_screen_by_title` with `חזרה לדוח` still in the control list. In `data/reshuyot/db_sanity.yaml`, confirm Screen 1 `survey_status.filled: 18`, Screen 5 `view_mode: "הצג טבלה"`, Screen 2 `mamad_mamak.count: 313848`, and Screen 7 `מטה יהודה` / `מתחילת_המלחמה: 5434`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Confirm the authorities page already owns table-view return, Screen 5 summary reads, and Screen 1 SVG digit reads. No new `core/` API.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, confirm `_view_mode_is_table` matches `הצג טבלה`, `_read_summary_record` calls `_read_wide_menu_rows` when that mode is true, and `_read_wide_menu_rows` calls `_open_show_as_table` before `try` / `finally`. Confirm `_non_authority_export_grid` skips a grid whose `_header_index(..., "רשות")` is `>= 0`, so `_export_grid_open` is false on the Screen 5 export grid. Confirm `_back_to_report` and `_click_back_to_report` already exist. Confirm `open_screen_by_title` searches navigation without first clicking `חזרה לדוח`. Confirm `_read_survey_status` calls `_survey_measure_text("svg[aria-label^='GOALS_COUNT_MUNI']")` and `_digit_text` returns the first `aria-label` number before painted `text` / `tspan`. Confirm `_read_protection_data` reads painted Screen 2 protection cards. Do not add a table-view helper or survey helper to `core/`. Do not change those methods in this task.

**Checkpoint**: The page can detect compact `חזרה לדוח`, read a visible pivot, and read an SVG digit. Shared readers are unchanged. Screen 5 open-table read, Screen 1 painted survey read, and DWH verification are not implemented yet.

---

## Phase 3: User Story 1 - Screen 5 reads the open table and returns to the report (Priority: P1) 🎯 MVP

**Goal**: Screen 5 with `view_mode: "הצג טבלה"` reads `show_as_table_summary` from the already-open table, returns with `חזרה לדוח` even on error, and leaves Screens 6 and 7 able to open from their titles.

**Independent Test**: Screen 5 `show_as_table_summary` is read without a second context-menu open. After Screen 5, `open_screen_by_title` for Screen 6 finds `התייצבות יקל"ר`. The live checks are T016 and T017.

### Implementation for User Story 1

- [X] T004 [US1] In `pages/authorities_status/page.py`, treat visible compact `חזרה לדוח` as an open Show-as-a-table view. Use `_compact_back_visible` or `_compact_back_box`. This check stays true when the open grid has a `רשות` column. Do not drop the `רשות` skip in `_non_authority_export_grid` for every grid. A normal Screen 3 grid with `רשות` and no `חזרה לדוח` is not Show as a table. Keep `_export_grid_open` from becoming true on that Screen 3 grid. English comments. Do not edit `core/`. Depends on T003.
- [X] T005 [US1] In `pages/authorities_status/page.py` `_read_summary_record`, when `view_mode == "הצג טבלה"` or compact `חזרה לדוח` is already visible, read the open table, pivot, or export grid. Reuse `_read_pivot_rows`, `_read_open_export_rows`, or the already-visible grid. Do not call `_open_show_as_table` and do not reopen the context menu. Collapse totals with `_collapsed_summary` so a detail row such as `שפיר` is not the summary. Keep the return shape of `_read_summary_record`. Do not edit `tests/sanity/authorities_status_dashboard/yaml_screen.py` or `data/reshuyot/db_sanity.yaml`. Depends on T004.
- [X] T006 [US1] In `pages/authorities_status/page.py`, wrap the Screen 5 summary path so `_back_to_report` runs in `finally`, including when the read raises. If `_read_wide_menu_rows` remains on the path, move `_open_show_as_table` inside its `try` so a menu miss still reaches `finally`. Keep `_back_to_report` as the return helper. A missed click while `חזרה לדוח` is visible is a failure, not a clean return. After Screen 5, screen navigation titles must be visible. Depends on T005.
- [X] T007 [US1] In `pages/authorities_status/page.py` `open_screen_by_title`, click visible `חזרה לדוח` before searching for the screen navigation control named by `title`. Reuse `_click_back_to_report` or `_leave_show_as_table`. Keep the signature `open_screen_by_title(self, title: str) -> None`. Screens 6 and 7 keep using this opener through `open_screen_6` and `open_screen_7`. Do not edit `core/`. Depends on T006.

**Checkpoint**: Screen 5 no longer reopens `הצג כטבלה` on the already-open grid. A summary error still returns to the report. Screen 6 can search for `התייצבות יקל"ר`. Screen 1 survey read and DWH verification are still later stories. The live Screen 5 and Screen 6 tests have not been run yet.

---

## Phase 4: User Story 2 - Screen 1 survey count is the painted 18 (Priority: P2)

**Goal**: After Screen 1 filters, `read_screen_1_metrics()["survey_status"]["filled"]` returns the painted digit `18` next to `רשויות הזינו את הסקר`.

**Independent Test**: `read_screen_1_metrics()["survey_status"]["filled"]` equals the painted card digit `18`. A stale `aria-label` of `53` does not win while painted `text` / `tspan` is present. The live check is T018.

### Implementation for User Story 2

- [X] T008 [US2] In `pages/authorities_status/page.py` `_read_survey_status`, keep `read_screen_1_metrics` and the golden walk. For `filled`, locate the visible survey card caption `רשויות הזינו את הסקר` and the SVG on that card. Read painted `text` / `tspan` first. Do not insert `18`. Return `""` only when neither painted text nor the fallback has a digit. Do not edit `data/reshuyot/db_sanity.yaml`. English comments. Depends on T007 because this task edits `pages/authorities_status/page.py`.
- [X] T009 [US2] In `pages/authorities_status/page.py`, keep `aria-label` strictly as a fallback when painted text has no digit. Leave `_digit_text` order unchanged for `_count_for_heading` and facility SVG callers (`unknownCenter`, `openPartMigun`). Leave Screen 4 `_survey_filled_count` unchanged. Keep `out_of` on the existing survey read unless the same painted-first rule is required for that card. Do not edit `tests/sanity/authorities_status_dashboard/test_screen1_sanity.py` unless the page change cannot satisfy the current `survey_status.filled` assertion. Depends on T008.

**Checkpoint**: The Screen 1 compare can see `18` for `survey_status.filled`. Screen 4 still uses its painted-first card read. DWH verification is still US3. The live Screen 1 test has not been run yet.

---

## Phase 5: User Story 3 - Golden mismatches are verified against DWH before YAML edits (Priority: P3)

**Goal**: Screen 2 `protection_data` and Screen 7 `alerts.table_data` are compared to DWH. `data/reshuyot/db_sanity.yaml` changes only when DWH matches the live UI.

**Independent Test**: A DWH check for Screen 2 `mamad_mamak` and Screen 7 `מטה יהודה` / `מתחילת_המלחמה` is recorded before any YAML value change. Reader code for those compares stays unchanged.

### Implementation for User Story 3

- [X] T010 [US3] Do not change `_read_protection_data` in `pages/authorities_status/page.py` and do not change the Screen 7 alerts reader to force a golden match. When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` and record every live `protection_data` bucket from the screenshot or assertion: `mamad_mamak`, `shared_shelter`, `public_shelters_capacity`, and `without_shelter`. The run `20261222_094125` screenshot paints `317,607` / `51.4%`, `195,307` / `31.6%`, `37,347` / `6.0%`, and `64,035` / `10.4%`. A catalog or report-ready timeout is recorded as a load failure. Do not edit `data/reshuyot/db_sanity.yaml` in this task. Depends on T007 so Screen 5 no longer leaves the reused tab in table view. Screen 2 itself does not need the US2 survey change.
- [X] T011 [US3] Query DWH read-only through `db/connection.py` `create_db_engine` for Screen 2 `protection_data` under date `10/03/2026`, district `מחוז דרום`, and sub-district `נפת לכיש`. Record the warehouse count and percentage for each bucket beside the live UI and the current golden values in `data/reshuyot/db_sanity.yaml`. Do not add SQL to `pages/authorities_status/page.py` or `core/`. Do not add `db/clients/reshuyot.py` unless the warehouse tables cannot be queried without it. If DWH cannot be queried, leave the golden file and stop this data slice. Depends on T010.
- [X] T012 [US3] After US1, when the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen7_sanity.py -m sanity -v`. Confirm Screen 7 opens from `פתיחת מוסדות חינוך`. Record the live `alerts.table_data` value for `מטה יהודה` / `מתחילת_המלחמה`. The reported later mismatch is `4,843` against golden `5434` in `data/reshuyot/db_sanity.yaml`. A navigation miss that still lists `חזרה לדוח` returns to T004–T007. A catalog or report-ready timeout is recorded as a load failure. Do not edit the golden `5434` in this task. Depends on T007.
- [X] T013 [US3] Query DWH read-only through `db/connection.py` `create_db_engine` for Screen 7 `מטה יהודה` / `מתחילת_המלחמה` under the Screen 7 golden date and filters in `data/reshuyot/db_sanity.yaml`. Record the warehouse value beside the live UI and golden `5434`. Do not add SQL to `pages/authorities_status/page.py` or `core/`. If DWH cannot be queried, leave the golden file. Depends on T012.
- [X] T014 [US3] Update `data/reshuyot/db_sanity.yaml` only for paths where DWH matches the live UI and differs from the current golden value. Apply that rule to Screen 2 `protection_data` buckets and Screen 7 `alerts.table_data` `מטה יהודה` / `מתחילת_המלחמה`. If DWH still matches YAML, leave the golden file and report the live mismatch as a product or reader issue. Do not edit YAML from the `20261222_094125` screenshots alone. Do not change Screen 1 `survey_status.filled: 18`. Depends on T011 and T013.

**Checkpoint**: A written DWH decision exists for each mismatched golden path. YAML is unchanged unless that decision approved the live value. Reader code for Screen 2 protection and Screen 7 alerts is unchanged.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Prove `core/` stayed untouched, passing screens stay green, and the live authorities suite is the completion gate

- [X] T015 [P] Confirm `git diff -- core/` is empty. The diff for this slice may include `pages/authorities_status/page.py`. It must not include `core/portal/page.py`, `core/components/slicer.py`, `core/components/kpi.py`, `core/components/visual_table.py`, or `core/components/virtual_grid.py`. Confirm `core/` contains none of `חזרה לדוח`, `הצג טבלה`, `הצג כטבלה`, or `רשויות הזינו את הסקר` added by this slice. Confirm `data/reshuyot/db_sanity.yaml` still has Screen 1 `survey_status.filled: 18` unless T014 approved a different Screen 2 or Screen 7 path. Do not edit those paths to satisfy this task. If `core/` has a diff, stop and satisfy T022 before calling the slice done. Depends on T009 and T014.
- [X] T016 [P] Run `.\.venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`. Do not edit those tests. Do not edit `core/` to make them pass. A failure here means this slice changed a shared helper and must be reverted. Depends on T009.
- [X] T017 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`. Screen 5 reads `show_as_table_summary` from the already-open table and leaves table view. A catalog or report-ready timeout is recorded as a load failure. `'הצג כטבלה' was not in the context menu` returns to T004–T006. Do not edit `data/reshuyot/db_sanity.yaml` to make this run pass. Depends on T007 and T016.
- [X] T018 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen6_sanity.py -m sanity -v`. Screen 6 finds `התייצבות יקל"ר` after Screen 5. A leftover `חזרה לדוח` returns to T006–T007. Depends on T017.
- [X] T019 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen1_sanity.py -m sanity -v`. Screen 1 reads `survey_status.filled` as `18`. `ui='53' golden=18` returns to T008–T009. Do not edit the golden integer. Depends on T009 and T016.
- [X] T020 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py tests/sanity/authorities_status_dashboard/test_screen4_sanity.py -m sanity -v`. Screens 3 and 4 stay green. A Screen 3 regression after the `רשות` / `חזרה לדוח` change returns to T004. A Screen 4 survey regression returns to T009. Depends on T017 and T019.
- [X] T021 When the organizational portal session is available, run `.\.venv\Scripts\python.exe -m pytest tests/sanity/authorities_status_dashboard/ -m sanity -v`. Screens 1, 3, 4, 5, and 6 pass. Screens 2 and 7 either match YAML or remain on the T014 DWH decision. A catalog or report-ready timeout is recorded as a load failure. Do not answer a remaining reader failure by editing the golden file or by changing `core/`. Depends on T014, T018, and T020.
- [X] T022 In the same change, confirm `git diff --name-only -- core/ core/portal/` is empty. Fleet smoke stays unrun in that case. If either path has a diff, run `.\.venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` and require a pass at 100% before the slice is done. Do not change fleet tests to obtain that pass. Depends on T015.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. MVP. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on Foundational and on T007, because T008–T009 edit `pages/authorities_status/page.py` after the Screen 5 change.
- **User Story 3 (Phase 5)**: Depends on T007 so Screen 7 can open. T010 can record Screen 2 after T007. T014 waits on both DWH queries.
- **Polish (Phase 6)**: Depends on US1–US3. T016 can run after T009. Live Screen 5/6/1/3/4 checks run before the full suite.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. T004 then T005 then T006 then T007 edit the page in order. Independently testable by Screen 5 reading the open table and Screen 6 finding its title. The live checks are T017 and T018.
- **User Story 2 (P2)**: Starts after T007. Independently testable by Screen 1 reading painted survey count `18`. The live check is T019.
- **User Story 3 (P3)**: Starts after T007. No reader rewrite. Independently testable by a recorded DWH decision before any YAML edit.

### Within Each User Story

- T004 finishes before T005. T005 finishes before T006. T006 finishes before T007.
- T008 finishes before T009.
- T010 finishes before T011. T012 finishes before T013. T014 waits on T011 and T013.
- T017–T020 run after T016. T021 runs after T014, T018, and T020. T022 runs on the finished diff.

### Parallel Opportunities

- T002 can run in parallel with T001.
- T015 and T016 can run in parallel after T009, and T015 also waits on T014.
- T010 and T012 both need T007. They cannot share one portal session at the same time. Run Screen 2, then Screen 7, sequentially on the reused authorities tab.
- T011 can run after T010 without a browser. T013 can run after T012 without a browser.
- Do not implement T004–T007 and T008–T009 at the same time. They edit `pages/authorities_status/page.py`.
- T017, T018, T019, and T020 cannot share one portal session at the same time. Run them sequentially in screen order.

---

## Parallel Example: User Story 1

```text
# After Phase 2, one implementer owns the page sequence:
Task: "T004 detect open export view by חזרה לדוח in pages/authorities_status/page.py"
Task: "T005 read Screen 5 summary from the open table in pages/authorities_status/page.py"
Task: "T006 return to the report in finally in pages/authorities_status/page.py"
Task: "T007 click חזרה לדוח at the start of open_screen_by_title in pages/authorities_status/page.py"
```

## Parallel Example: User Story 3

```text
# After T007, live reads stay sequential on one portal session:
Task: "T010 re-run Screen 2 and record live protection_data"
Task: "T012 re-run Screen 7 and record live מטה יהודה / מתחילת_המלחמה"

# After those live reads, DWH queries can proceed without the browser:
Task: "T011 query DWH for Screen 2 protection_data"
Task: "T013 query DWH for Screen 7 alerts"
```

## Parallel Example: Polish

```text
# After T009 and T014:
Task: "Confirm git diff -- core/ is empty"
Task: "pytest tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete T004, T005, T006, and T007.
3. Stop and, when a portal session exists, run `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v` and then `test_screen6_sanity.py`.
4. Screen 1 survey count and Screen 2 / Screen 7 data compares still need US2 and US3.

### Incremental Delivery

1. Setup and foundational confirmation leave product code unchanged.
2. User Story 1 makes Screen 5 read the open table and lets Screens 6 and 7 open.
3. User Story 2 reads the painted Screen 1 survey count `18`.
4. User Story 3 records DWH values and edits YAML only when the warehouse matches the live UI.
5. Polish proves `core/` stayed untouched, Screens 3 and 4 stay green, and the full authorities sanity suite is the live gate.

### Parallel Team Strategy

One implementer owns `pages/authorities_status/page.py` through T004–T009 in order. After T007, Screen 2 and Screen 7 live reads stay sequential on the shared portal session. DWH queries in T011 and T013 can proceed after those live records exist. A second person can run T015 and T016 together after the page edits and the DWH decision.

---

## Notes

- [P] tasks use different files or commands and do not edit `pages/authorities_status/page.py` at the same time.
- [US1], [US2], and [US3] map to spec.md. Setup, foundational, and polish tasks have no story label.
- Spec 079 does not require new unit-test files. Live sanity checks are the independent tests.
- Do not commit unless the user asks.
- The live gate needs the existing portal session. A load timeout is not a reason to edit the golden file.
- Total tasks: 22. Setup: 2. Foundational: 1. US1: 4. US2: 2. US3: 5. Polish: 8.
