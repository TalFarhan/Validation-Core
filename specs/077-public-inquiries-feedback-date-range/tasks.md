---
description: "Task list for the public inquiries feedback date range"
---

# Tasks: Public Inquiries Feedback Date Range

**Input**: Design documents from `/specs/077-public-inquiries-feedback-date-range/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/date-range-apply.md, contracts/feedback-grid-ready.md, quickstart.md

**Tests**: Spec 077 does not require new browser-free unit tests. Independent checks are the live Screen 4 range assertion, the Screen 4 feedback read, and the public inquiries sanity suite. This slice does not edit `core/portal`, `ReportShell`, or shared navigation. Fleet smoke is a completion gate only when `core/` has a diff (T014). A portal or report-ready timeout is environment. Do not edit the golden file to make a live run pass.

**Organization**: US1 (P1) makes `01/10/2026 - 31/10/2026` the active Screen 4 range before rows are read. US2 (P1) waits for Screen 4 data cells after that range is active. US3 (P2) keeps `core/` and the other public inquiries screens on their current contracts. US1 and US2 both edit `pages/public_inquiries/page.py`, in that order. US2 starts after US1 so the two edits do not collide. US3 starts after both.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/public_inquiries/page.py` (`apply_date_range`, `read_date_range`, `_date_field`, `_date_input`, `_input_value`, `_fill_date_input`, `_click_period_toggle`, `_date_inputs_ready`, `_wait_for_report_settled`, `_wait_until_ready`, `read_feedback_rows`, `_read_grid`, `_poll_grid_data`, `_feedback_table_host`)
- Sanity test: `tests/sanity/public_inquiries_dashboard/test_data_validation.py` (`_apply_screen`, `_dashboard_info`, `assert_value`, `test_hasbara_screen4_feedback_rows_match_golden`)
- Golden file, read and not edited: `data/hasbara/db_sanity.yaml` (`screen_4_feedback_investigation.dashboard_info.date_range`)
- Existing unit tests, unchanged: `tests/unit/test_public_inquiries_grid_wait.py`, `tests/unit/test_public_inquiries_chart_host.py`, `tests/unit/test_public_inquiries_grid_binding.py`
- Shared-helper unit tests, unchanged: `tests/unit/test_visual_table_bounds.py`, `tests/unit/test_visual_table_hit.py`, `tests/unit/test_scope_host.py`
- Live gate: `tests/sanity/public_inquiries_dashboard/`
- Contracts: `specs/077-public-inquiries-feedback-date-range/contracts/date-range-apply.md`, `specs/077-public-inquiries-feedback-date-range/contracts/feedback-grid-ready.md`
- OFF-LIMITS: `core/`, `data/hasbara/db_sanity.yaml`, `specs/076-public-inquiries-grid-platform/`, `pages/hosen_status/page.py`, `pages/authorities_status/page.py`, `pages/alerts_analysis/population_page.py`, `pages/fleet_dashboard/main_dashboard_page.py`, `db/`

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in the edited Python stay English. Do not put `כלל התאריכים`, `יום נוכחי`, `תאריך התחלה`, `תאריך סיום`, or `שליחת הסקר` under `core/`. Do not click the period toggle a second time to recover a missed fill. Do not call `wait_for_function` on a `Locator` or a `FrameLocator`. Do not wait for Screen 4 data cells inside `_wait_until_ready`. Do not change `DEFAULT_TIMEOUT`, `LOAD_TIMEOUT_MS`, `Slicer`, `VisualTable.read_rows`, or `collect_virtualized_rows`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record why Screen 4 feedback rows are read on the default period

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/077-public-inquiries-feedback-date-range"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/076-public-inquiries-grid-platform/`, `core/`, or `data/hasbara/db_sanity.yaml`.
- [X] T002 [P] Inventory without editing. In `tests/sanity/public_inquiries_dashboard/test_data_validation.py`, confirm `test_hasbara_screen4_feedback_rows_match_golden` calls `_apply_screen(page, "screen_4", screen)` and then `page.read_feedback_rows()`, and that it does not call `page.read_date_range()`. Confirm `_apply_screen` calls `page.open_screen(screen_id)` and then `page.apply_date_range(date_range)` when `_dashboard_info(screen)["date_range"]` is a non-empty string. In `pages/public_inquiries/page.py`, confirm `apply_date_range` returns when `read_date_range() == target`, fills start and end, and returns after `_wait_for_report_settled()` without re-reading the inputs. Confirm `_date_field` uses `.first` and does not filter visible enabled inputs. Confirm `_fill_date_input` keeps the locator from before `fill` and `Enter`. Confirm `_wait_until_ready` for `screen_4` waits only for `_feedback_comments_header()`. Confirm `read_feedback_rows` calls `_read_grid`, and `_read_grid` maps a header-only body to `[]` after `_poll_grid_data`. In `core/components/slicer.py`, confirm `Slicer` has dropdown, checkbox, and search kinds and no date-range kind. Confirm `data/hasbara/db_sanity.yaml` has `screen_4_feedback_investigation.dashboard_info.date_range: "01/10/2026 - 31/10/2026"`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Confirm the page already owns the period toggle, date inputs, and grid paint wait. No new `core/` API.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/public_inquiries/page.py`, confirm `_PERIOD_TOGGLE_LABELS` is `("כלל התאריכים", "יום נוכחי")`, `_click_period_toggle` clicks that visible action button once, and `_fill_date_input` already uses `click(force=True)`, `fill`, `Enter`, and `Escape`. Confirm `_poll_grid_data` evaluates the live locator and does not call `wait_for_function`. Confirm `_feedback_table_host` returns the visible `visual-tableEx` that contains `שליחת הסקר`. Do not add a date-range helper to `core/components/slicer.py`. Do not import Hosen, Authorities, population, or alerts date helpers. Do not change `apply_date_range` or `read_feedback_rows` in this task.

**Checkpoint**: The page can unlock, fill, and re-read its own date inputs, and it can wait for a data cell on the live grid host. Shared readers are unchanged. Neither the range verification nor the Screen 4 data-cell raise is implemented yet.

---

## Phase 3: User Story 1 - YAML date range is the active Screen 4 range (Priority: P1) 🎯 MVP

**Goal**: After Screen 4 opens, the live start and end inputs show `01/10/2026 - 31/10/2026`. A default period fails before the feedback grid compare.

**Independent Test**: After `_apply_screen` for Screen 4, `read_date_range()` equals `dashboard_info.date_range`. A range that stays on `כלל התאריכים`, `יום נוכחי`, or `19/12/2026 - 19/12/2026` fails with the shown range and the YAML range. The live check is T012.

### Implementation for User Story 1

- [X] T004 [US1] In `pages/public_inquiries/page.py`, change `_date_field` so it returns the visible enabled start or end input. Keep the bilingual selectors `input[aria-label^='תאריך התחלה']` / `Start date` and `input[aria-label^='תאריך סיום']` / `End date`. Filter `visible=True`. Do not use an unfiltered `.first` that can hit a hidden duplicate. Update `_date_input` and `_input_value` to use that visible enabled input. `_date_inputs_ready` stays true only when both of those inputs are visible and enabled. English comments. Do not change `apply_date_range` in this task. Do not edit `core/`.
- [X] T005 [US1] In `pages/public_inquiries/page.py` `_fill_date_input`, resolve the visible enabled input, `click(force=True)`, `fill(value)`, and `press("Enter")`. After Enter, resolve the input again before any later value check. If the first locator is replaced, do not reuse it. Keep `Escape` to close a leftover calendar. Return `False` only when the visible enabled input cannot be filled. Do not click the period toggle from this method. Do not edit `pages/hosen_status/page.py`. Depends on T004.
- [X] T006 [US1] In `pages/public_inquiries/page.py` `apply_date_range`, keep the `DD/MM/YYYY - DD/MM/YYYY` validation and `_normalize_range`. When `read_date_range()` already equals the target, call `_wait_for_report_settled()` and return. When either input is locked, click the period toggle once and wait until both inputs are visible and enabled. Fill start and end through T005. Call `_wait_for_report_settled()`. Require `read_date_range()` to equal the target. On mismatch, retry the fill once with newly resolved inputs, settle again, and check again. On a second mismatch, raise `AssertionError` that includes the shown range and the YAML range. Treat `כלל התאריכים`, `יום נוכחי`, an empty `read_date_range()`, and a current-day pair such as `19/12/2026 - 19/12/2026` as unsuccessful applies. Do not click the period toggle a second time. Keep the signature `apply_date_range(self, date_range: str) -> None`. Depends on T005.
- [X] T007 [P] [US1] In `tests/sanity/public_inquiries_dashboard/test_data_validation.py` `test_hasbara_screen4_feedback_rows_match_golden`, after `_apply_screen(page, "screen_4", screen)` and before `page.read_feedback_rows()`, read `date_range` from `_dashboard_info(screen)` and call `assert_value` with path `hasbara_dashboard.screen_4_feedback_investigation.dashboard_info.date_range`, actual `page.read_date_range()`, and that YAML string. Keep locators out of the test. Do not rename the test. Do not edit `data/hasbara/db_sanity.yaml`. Do not change `_assert_feedback_rows`. This task edits only the test file and may run while T004–T006 edit the page.

**Checkpoint**: Apply finishes only when the live inputs show the YAML range. The Screen 4 rows test asserts that range before the grid compare. Screen 4 data-cell waiting is still the US2 change. The live Screen 4 rows test has not been run yet.

---

## Phase 4: User Story 2 - Feedback rows are read after data cells paint (Priority: P1)

**Goal**: After the YAML range is active, `read_feedback_rows` waits for a data cell on the survey-sent table. A header-only body raises with step, selector, range, and cause.

**Independent Test**: `read_feedback_rows` waits until the survey-sent `visual-tableEx` has a non-empty data cell, or it raises naming `read_feedback_rows`, that host, `read_date_range()`, and the header-only cause. Painted rows still go through `_assert_feedback_rows`. The live check is T012.

### Implementation for User Story 2

- [X] T008 [US2] In `pages/public_inquiries/page.py` `read_feedback_rows`, after the YAML range is active, resolve `_feedback_table_host()` and call `_poll_grid_data(host, timeout_ms=self.timeout)`. Keep the existing `_GRID_PAINT_JS` predicate: non-empty `[role='gridcell']`, `[role='cell']`, `td`, or `.pivotTableCellWrap` inside `.mid-viewport`. Each pass evaluates the live host. Do not call `wait_for_function` on a `Locator`. When that budget ends with headers and no data cell, raise `AssertionError` whose message includes step `read_feedback_rows`, selector `visual-tableEx` containing `שליחת הסקר`, the value of `read_date_range()`, and cause `header-only body`. Do not return `[]` for that header-only Screen 4 body. When a data cell is present, continue into the existing `_read_grid(self._FEEDBACK_HEADERS)` path. Leave `_wait_until_ready("screen_4")` waiting only for `_feedback_comments_header()`. Leave Screen 2 `_poll_grid_data` at the default 4000 ms best-effort return. Leave `_read_via_show_as_table` unchanged except for the shared `_read_grid` call already used by Screen 2. Do not edit `core/components/virtual_grid.py` or `core/components/visual_table.py`. Depends on T006.

**Checkpoint**: A verified October range is followed by a data-cell wait. A header-only Screen 4 body raises with the four diagnostic fields. `_assert_feedback_rows` is still the golden compare. The live Screen 4 rows test has not been run yet.

---

## Phase 5: User Story 3 - Shared helpers and other screens keep their contracts (Priority: P2)

**Goal**: `core/` has no diff from this slice. Screen 1–4 filter tests still compare `read_date_range()` to the golden range. Existing public inquiries unit tests still pass.

**Independent Test**: `git diff -- core/` is empty. `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q` passes. The live full-suite check is T013.

### Implementation for User Story 3

- [X] T009 [P] [US3] Confirm `git diff -- core/` is empty. The diff for this slice may include `pages/public_inquiries/page.py` and `tests/sanity/public_inquiries_dashboard/test_data_validation.py`. It must not include `core/components/slicer.py`, `core/components/visual.py`, `core/components/visual_table.py`, `core/components/virtual_grid.py`, `core/portal/page.py`, `pages/hosen_status/page.py`, `pages/authorities_status/page.py`, `pages/alerts_analysis/population_page.py`, or `data/hasbara/db_sanity.yaml`. Confirm `core/` contains none of `כלל התאריכים`, `יום נוכחי`, `תאריך התחלה`, `תאריך סיום`, or `שליחת הסקר` added by this slice. Do not edit those paths to satisfy this task. If `core/` has a diff, stop and satisfy T014 before calling the slice done. Depends on T006 and T008.
- [X] T010 [P] [US3] Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py` tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`. If the interpreter is `.venv\Scripts\python.exe`, use that instead. Do not edit those tests. Do not edit `core/` to make them pass. A failure here means this slice changed a shared helper or the existing grid wait and must be reverted before T011. Depends on T008.

**Checkpoint**: Shared helpers match their existing tests. The public inquiries page and the Screen 4 rows assertion are the only product edits.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Run the offline set from quickstart.md, then the targeted and full live sanity checks when a portal session exists

- [X] T011 Run the offline command from `specs/077-public-inquiries-feedback-date-range/quickstart.md`: `.\venv\Scripts\python.exe -m pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q`. All of those tests pass. Confirm `data/hasbara/db_sanity.yaml` still contains `date_range: "01/10/2026 - 31/10/2026"` and the Screen 4 `feedback_investigation_table_data` rows. Do not edit the golden file.
- [X] T012 When the organizational portal session is available, run `.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -v -k feedback_rows`. The Screen 4 rows test shows `read_date_range()` equal to `01/10/2026 - 31/10/2026` and compares October feedback rows. A catalog or report-ready timeout is recorded as a load failure. A range that stays on `כלל התאריכים` or on the current day returns to T006. Feedback `ui=[]` while the golden block has rows, or a header-only raise, returns to T008. Do not edit `data/hasbara/db_sanity.yaml` to make this run pass.
- [X] T013 When the organizational portal session is available, run `.\venv\Scripts\python.exe -m pytest tests/sanity/public_inquiries_dashboard/ -m sanity -v`. Screen 1–4 filters, Screen 1 KPI and charts, Screen 2 investigation rows, Screen 3 surveys and distributions, and Screen 4 feedback rows pass. Screen 4 filters still assert `read_date_range()`. A catalog or report-ready timeout is recorded as a load failure. A Screen 1–3 date mismatch returns to T006. Do not edit the golden file or weaken `_assert_date_and_filters`.
- [X] T014 In the same change, confirm `git diff --name-only -- core/ core/portal/` is empty. Fleet smoke stays unrun in that case. If either path has a diff, run `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` and require a pass at 100% before the slice is done. Do not change fleet tests to obtain that pass.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. MVP. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on Foundational and on T006, because T008 reads rows only after apply verifies the YAML range, and both tasks edit `pages/public_inquiries/page.py`.
- **User Story 3 (Phase 5)**: Depends on T006 and T008. It checks that those edits stayed out of `core/`.
- **Polish (Phase 6)**: Depends on US1, US2, and US3.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. T004 then T005 then T006 edit the page in order. T007 edits the sanity test and can run in parallel with those page edits. Independently testable by the live range assertion in T012.
- **User Story 2 (P1)**: Starts after T006. Independently testable by the Screen 4 data-cell wait and the header-only diagnostic. The live row compare is T012.
- **User Story 3 (P2)**: Starts after T006 and T008. No product code of its own. Independently testable by the empty `core/` diff and the shared unit tests.

### Within Each User Story

- T004 finishes before T005. T005 finishes before T006.
- T007 can land before or after T006. The live US1 check needs both.
- T008 waits until T006 has landed in `pages/public_inquiries/page.py`.
- US3 runs after both page edits.
- T012 runs after T011. T013 runs after T012. T014 runs on the finished diff.

### Parallel Opportunities

- T002 can run in parallel with T001.
- T007 can run in parallel with T004, T005, and T006 because it edits only `tests/sanity/public_inquiries_dashboard/test_data_validation.py`.
- T009 and T010 can run in parallel after T008.
- Do not implement T004–T006 and T008 at the same time. They edit `pages/public_inquiries/page.py`.

---

## Parallel Example: User Story 1

```text
# After Phase 2, these can start together:
Task: "T004 change _date_field to the visible enabled input in pages/public_inquiries/page.py"
Task: "T007 assert read_date_range in test_hasbara_screen4_feedback_rows_match_golden in tests/sanity/public_inquiries_dashboard/test_data_validation.py"

# Then finish the page sequence:
Task: "T005 re-resolve the date input after Enter in pages/public_inquiries/page.py"
Task: "T006 verify the live YAML range in apply_date_range in pages/public_inquiries/page.py"
```

## Parallel Example: User Story 3

```text
# After T008, run together:
Task: "Confirm git diff -- core/ is empty"
Task: "pytest tests/unit/test_public_inquiries_grid_wait.py tests/unit/test_public_inquiries_chart_host.py tests/unit/test_public_inquiries_grid_binding.py tests/unit/test_visual_table_bounds.py tests/unit/test_visual_table_hit.py tests/unit/test_scope_host.py -q"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete T004, T005, T006, and T007.
3. Stop and, when a portal session exists, run `pytest tests/sanity/public_inquiries_dashboard/test_data_validation.py -m sanity -v -k "screen4_filters or feedback_rows"`.
4. Screen 4 rows still need US2 if the October range is active and the grid is still header-only.

### Incremental Delivery

1. Setup and foundational confirmation leave product code unchanged.
2. User Story 1 makes the YAML range the active Screen 4 period and asserts it before the grid compare.
3. User Story 2 waits for Screen 4 data cells and raises with diagnostics when the body stays header-only.
4. User Story 3 proves `core/` stayed untouched and the existing unit tests still pass.
5. Polish runs the offline set, the targeted `-k feedback_rows` check, then the full public inquiries sanity file.

### Parallel Team Strategy

One implementer owns `pages/public_inquiries/page.py` through T004–T006 and then T008. A second person can write T007 while those page edits are in progress, and can run T009 and T010 together after T008.

---

## Notes

- [P] tasks use different files or commands and do not edit `pages/public_inquiries/page.py` at the same time.
- [US1], [US2], and [US3] map to spec.md. Setup, foundational, and polish tasks have no story label.
- Spec 077 does not require new unit-test files. Live sanity checks are the independent tests.
- Do not commit unless the user asks.
- The live gate needs the existing portal session. A load timeout is not a reason to edit the golden file.
- Total tasks: 14. US1: 4. US2: 1. US3: 2. Setup: 2. Foundational: 1. Polish: 4.
