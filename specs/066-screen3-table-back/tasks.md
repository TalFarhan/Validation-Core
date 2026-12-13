---
description: "Task list for the Screen 3 Show-as-a-table open and Back-to-report exit"
---

# Tasks: Screen 3 Back to Report After Show as a Table

**Input**: Design documents from `/specs/066-screen3-table-back/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/screen3-table-back.md, quickstart.md

**Tests**: Do not add a test file. US1 re-runs `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`. US3 re-runs `test_screen5_sanity.py`. Screen 2 is extra only if `extract_visual_as_table` starts failing after the shared exit change. Fleet smoke is not a gate: `core/portal` and `core/components` are not edited.

**Organization**: Tasks follow user stories in spec.md. US1 reads `show_as_table_summary` only after the table view is confirmed. US2 makes a missed open a different sentence from a missed exit. US3 keeps the other Screen 3 readers and the Screen 5 exit. The frame search and the export-grid check are foundational because every story uses them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/authorities_status/page.py` (`AuthoritiesStatusPage`)
- Golden record (do not edit): `data/reshuyot/db_sanity.yaml` block `dashboard.screen_3_reference_yaklar`
- Existing Screen 3 test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py`
- Regression test (do not edit): `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`
- Assertion helper (do not edit): `tests/sanity/authorities_status_dashboard/yaml_screen.py`
- Contract: `specs/066-screen3-table-back/contracts/screen3-table-back.md`
- OFF-LIMITS: `core/portal/`, `core/components/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, `specs/065-portal-shell-sanity/`

Do not switch git branches. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not embed `ציון_סופי`, `100`, `גליל עליון`, or the Screen 3 title in `pages/authorities_status/page.py`. Do not edit `_summary_mapping`, `_read_screen3_table`, `_read_date`, or the keys returned by `read_screen_3_metrics`. Do not add a menu click point. Comments inside edited functions stay English. Hebrew stays in assertion strings that name `'חזרה לדוח'`, `Back to report`, or `הצג כטבלה`.

The open sentence and the exit sentence are different. Open: `show_as_table_summary: Show as a table view did not open`. Exit when the control is absent: `{name}: 'חזרה לדוח' was not visible to leave Show as a table`. Exit when the control stays: `{name}: 'חזרה לדוח' stayed visible after Show as a table`. The old shared sentence `'חזרה לדוח' was not visible after Show as a table` leaves `_summary_from_open_export` and `_back_to_report`. It may stay on the Screen 5 open guards inside `_read_menu_rows` and `_read_wide_menu_rows`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the two raise sites and the frame mismatch

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/066-screen3-table-back"`. Git checkout stays `main`. Do not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, or `specs/065-portal-shell-sanity/`.
- [X] T002 [P] Inventory without editing `pages/authorities_status/page.py`. Confirm `_summary_from_open_export` (about line 5751) raises `show_as_table_summary: 'חזרה לדוח' was not visible after Show as a table` when `_export_back_visible(self.timeout)` is false, and only then calls `_back_to_report("show_as_table_summary")`. Confirm `_back_to_report` (about line 4463) raises that same sentence when `_click_back_to_report` returns false, and raises the stayed-visible sentence when `_back_button_gone` fails. Confirm `_export_back_visible` (about line 5686) waits only on `_report_frame().get_by_text(...)`. Confirm `_click_back_to_report` (about line 4371) already walks `page.frames` and the host page. Confirm `_back_button_gone` (about line 4435) runs `wait_for_function` only on `_report_content_frame()`. Confirm `_click_show_table_menuitem` presses Escape when `_export_back_visible(8000)` is false. Confirm `_probe_show_table` returns true from `_click_show_table_menuitem` or from `_click_show_table_in_any_frame` plus `_export_back_visible(4000)`. In `data/reshuyot/db_sanity.yaml`, confirm `dashboard.screen_3_reference_yaklar.show_as_table_summary` is `ציון_סופי: 100` and Screen 5 still has `view_mode: "הצג טבלה"`.

**Checkpoint**: The slice directory is pinned. No product code changed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: One frame list and one export-grid check. Callers keep today's behavior until a story wires them.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/authorities_status/page.py`, add `_export_search_roots` next to `_back_button_pattern`. It returns the report content frame from `_report_content_frame()`, every entry in `self.page.frames` that is not that same frame, and the host `self.page`. Add `_compact_back_visible(self, timeout_ms: int) -> bool` that returns true only when one of those roots has a visible node whose text, after bidi marks (`U+200E`, `U+200F`, `U+202A`–`U+202C`) and a leading `<` are removed and whitespace is collapsed, matches `חזרה לדוח` or `Back to report`, is at most 32 characters, and whose box is at least 8×8 and at most 360 wide and 48 tall. The whole search uses `timeout_ms`, not `self.timeout` per root. The method does not click and does not press Escape. Do not call it from `_export_back_visible`, `_summary_from_open_export`, `_probe_show_table`, or `_back_to_report` in this task. The comment is English.
- [X] T004 In `pages/authorities_status/page.py`, add `_export_grid_open(self) -> bool` next to `_compact_back_visible`. It returns true when a visible `grid`, `table`, or `treegrid` on the roots from `_export_search_roots` has a data cell and is not the locator `_screen3_authority_grid` returns. The authority table on the normal report is not an open Show-as-a-table view. Do not call this method yet. Do not change `_visible_export_grid`, `_visible_export_grids`, or `_read_open_export_rows` in this task.

**Checkpoint**: The helpers exist and nothing calls them. Screen 3 still fails the same way.

---

## Phase 3: User Story 1 - Summary is read only from an open table view (Priority: P1) 🎯 MVP

**Goal**: Show as a table is confirmed before any summary cells are read and before Back to report is clicked. A confirmed view still returns `show_as_table_summary` from the export rows and then leaves the view.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`

### Implementation for User Story 1

- [X] T005 [US1] In `pages/authorities_status/page.py`, change `_export_back_visible(self, timeout_ms: int)` so it returns `_compact_back_visible(timeout_ms)`. Delete the `_report_frame().get_by_text(...).wait_for` search. Do not pass `self.timeout` from this method. Do not click. Do not press Escape. Screen 5 may still call it with `self.timeout`. The Screen 3 summary path must not.
- [X] T006 [US1] In `_click_show_table_menuitem` and `_probe_show_table` in `pages/authorities_status/page.py`, treat the view as open when `_export_back_visible` is true or `_export_grid_open` is true. Keep the existing click points. `_click_show_table_menuitem` still uses 8000 ms for the back-control wait. `_probe_show_table` still uses 4000 ms after `_click_show_table_in_any_frame`. Before either method presses Escape, check `_export_grid_open`. If the grid is open, return true and do not press Escape. A closed menu is not an open view. Do not add a gesture.
- [X] T007 [US1] In `_summary_from_open_export` in `pages/authorities_status/page.py`, if neither `_compact_back_visible` nor `_export_grid_open` is true, raise `AssertionError` with `show_as_table_summary: Show as a table view did not open` and include `menus=` from `_screen3_menu_samples`. Do not call `_back_to_report`. Do not call `_read_open_export_rows`. Do not pass `self.timeout`. When either signal is true, keep the current order: `_read_open_export_rows`, `_summary_mapping`, `_back_to_report("show_as_table_summary")`, then the existing `show_as_table_summary: Show as a table returned no summary row` error when the mapping is empty. In `_read_show_as_table_summary`, a probe that returns false stays a miss. If every probe misses, keep `show_as_table_summary: Show as a table was not opened` and the menu samples. If a confirmed view is gone before the read, the error that propagates is the did-not-open sentence, not `'חזרה לדוח' was not visible after Show as a table`. Do not change `read_screen_3_metrics` keys or `_summary_mapping`.
- [X] T008 [US1] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen3_sanity.py -m sanity -v`. Pass means `dashboard.screen_3_reference_yaklar.show_as_table_summary` matches the golden block, including `ציון_סופי`, and the page is back on the report. If it fails, read the assertion text, `screenshot.png`, and `validation-steps.csv` before another edit. Fix only the open confirmation or the frame search in `pages/authorities_status/page.py` and run the same command once more. Do not edit `data/reshuyot/db_sanity.yaml`. Do not edit `tests/sanity/authorities_status_dashboard/test_screen3_sanity.py` or `yaml_screen.py`. Do not change the menu click points on that second run. Do not start a third run. Report the command and pass or fail. Result: passed in `result/runs/20261210_114526` (157s). `show_as_table_summary` matched the golden block.

**Checkpoint**: Screen 3 reads the summary from an open table view and returns to the report. The golden file is unchanged.

---

## Phase 4: User Story 2 - A missed open is not reported as a missed exit (Priority: P1)

**Goal**: A view that never opened fails with the open sentence and does not call `_back_to_report`. A confirmed view whose leave control cannot be clicked fails with the exit sentence and says whether an export grid remains.

**Independent Test**: The Screen 3 command from T008. On a red run, the assertion text and `screenshot.png` name the same state.

### Implementation for User Story 2

- [X] T009 [US2] In `pages/authorities_status/page.py`, make `_click_back_via_pointer`, the gone-wait, and `_back_to_report` use the compact rule and `_export_search_roots`. `_back_button_gone` must wait until no compact leave control remains on any of those roots. The wait budget stays the caller's timeout: 4000 ms on the pointer path and 2500 ms on the coordinate path, not `self.timeout` and not that budget once per frame. Keep the DOM `click()` fallback and the per-frame coordinate scan as fallbacks. The coordinate scan may keep its existing width cap of 240. Apply the 32-character and 360×48 compact rule to the pointer path and the gone-wait so a paragraph that merely contains the words does not count. `_back_to_report` still runs only after the caller confirmed the view. If no control is found, and a menu covers the page, and `_export_grid_open` is false, one Escape is allowed and the search runs once more. Do not press Escape when the leave control or the export grid is already visible. If no control is found, raise `{name}: 'חזרה לדוח' was not visible to leave Show as a table` and include whether an export grid is still visible. If a compact control remains after the click, keep `{name}: 'חזרה לדוח' stayed visible after Show as a table`. `_leave_show_as_table` may still ignore a missing control.
- [X] T010 [US2] In `pages/authorities_status/page.py`, confirm `_summary_from_open_export` no longer contains `'חזרה לדוח' was not visible after Show as a table`, and that a false `_compact_back_visible` together with a false `_export_grid_open` returns before `_back_to_report`. Confirm `_back_to_report` uses `was not visible to leave` for the absent control. If T008 was red, the assertion on that run must be `Show as a table view did not open` when `screenshot.png` shows the normal report, not the old shared sentence. Do not start another pytest in this task.

**Checkpoint**: A missed open and a missed exit are different sentences. Escape is not sent into an open export.

---

## Phase 5: User Story 3 - Other Screen 3 sections and later table exits stay (Priority: P2)

**Goal**: Date, filters, and `table_data` stay on their current readers. Screen 5 still leaves Show as a table through `_back_to_report`.

**Independent Test**: `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`

### Implementation for User Story 3

- [X] T011 [US3] In `pages/authorities_status/page.py`, leave `_read_date`, the Screen 3 filter reads, `_read_screen3_table`, `_summary_mapping`, and the `read_screen_3_metrics` return keys as they are. Leave the scroll loop in `_read_wide_menu_rows` and the row read in `_read_menu_rows` as they are. Both still call `_export_back_visible(self.timeout)` as their own open check and still call `_back_to_report(name)` in `finally`. Do not change those two assertion strings. Do not press Escape in those methods after the export is open. `extract_visual_as_table` still calls `_back_to_report` only after its grid wait, and still presses Escape only when the export was not opened.
- [X] T012 [US3] From the repo root, run `pytest tests/sanity/authorities_status_dashboard/test_screen5_sanity.py -m sanity -v`. It must pass, including the return from Show as a table. If it fails because the wider search or the new exit sentence closed a view that was open, or because Escape fired after the export opened, fix that branch in `pages/authorities_status/page.py` and run the same file once more. Do not edit `data/reshuyot/db_sanity.yaml` or `tests/sanity/authorities_status_dashboard/test_screen5_sanity.py`. Do not start a third run. If `extract_visual_as_table` is on the failing traceback, also run `pytest tests/sanity/authorities_status_dashboard/test_screen2_sanity.py -m sanity -v` once and report that result. Screen 2 is not part of the default gate. Report each command and pass or fail. Result: passed in `result/runs/20261210_115047` (123s). Screen 2 was not run.

**Checkpoint**: Screen 5 still leaves the export. Screen 3's date, filters, and authority table were not retuned.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the edit stayed on the authorities page

- [X] T013 Confirm the diff edits only `pages/authorities_status/page.py` plus this feature's specs under `specs/066-screen3-table-back/`. Confirm it does not edit `core/`, `data/reshuyot/db_sanity.yaml`, `tests/sanity/authorities_status_dashboard/`, `tests/helpers/`, `db/`, root `conftest.py`, or `specs/065-portal-shell-sanity/`. Confirm `pages/authorities_status/page.py` contains no new literal `ציון_סופי`, no new literal `100` used as the summary, and no new literal `גליל עליון`. Confirm comments added on `_export_search_roots`, `_compact_back_visible`, `_export_grid_open`, `_export_back_visible`, `_summary_from_open_export`, and `_back_to_report` are English. Confirm `_report_frame()` is still `ReportShell._report_frame`. Fleet smoke is not required.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. No dependency on User Story 2 or User Story 3.
- **User Story 2 (Phase 4)**: Depends on Foundational and on the open gate in User Story 1. Both stories edit `pages/authorities_status/page.py`.
- **User Story 3 (Phase 5)**: Depends on the shared exit in User Story 2. Screen 5 calls `_back_to_report`.
- **Polish (Phase 6)**: Depends on User Story 1, User Story 2, and User Story 3.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T004. Delivers a confirmed open, the summary read, and the return to the report. MVP.
- **User Story 2 (P1)**: Starts after T007. Splits the exit sentence from the open sentence. It does not add a second menu gesture.
- **User Story 3 (P2)**: Starts after T009. Confirms the other Screen 3 readers and Screen 5. It does not retune row reads.

### Within Each User Story

- T003 before T004. T004 uses the root list from T003. Both edit `pages/authorities_status/page.py`.
- T005 before T006. T006 before T007. T007 before T008.
- T009 after T007. T010 after T009 and after the Screen 3 run in T008.
- T011 after T009. T012 after T011.

### Parallel Opportunities

- T002 can run alongside T001. Both are read-only and touch different files.
- T003 and T004 cannot run in parallel. They edit the same page.
- T005, T006, and T007 cannot run in parallel. They edit the same page.
- User Story 2 cannot run in parallel with User Story 1. It changes the exit helper User Story 1 calls.
- User Story 3 cannot run in parallel with User Story 2. Screen 5 uses that exit helper.
- T008 and T012 each run one pytest command. Do not run Screen 3 and Screen 5 at the same time against one shared portal session.

---

## Parallel Example: Setup

```text
Task: "Confirm .specify/feature.json pins specs/066-screen3-table-back"
Task: "Inventory _summary_from_open_export, _back_to_report, and the Screen 3 golden summary without editing"
```

User Story 1, User Story 2, and User Story 3 have no parallel tasks. Each step edits `pages/authorities_status/page.py` or runs the check that depends on that edit.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: `_export_search_roots`, `_compact_back_visible`, and `_export_grid_open` in `pages/authorities_status/page.py`.
3. Complete Phase 3: wire the open check, refuse `_back_to_report` until the view is confirmed, then run Screen 3.
4. **STOP and VALIDATE**: `show_as_table_summary` matches the golden block.

### Incremental Delivery

1. Setup and the unused helpers add no behavior.
2. User Story 1 makes the Screen 3 summary read a confirmed table view. Screen 3 is the MVP check.
3. User Story 2 gives a missed exit its own sentence and keeps Escape off an open export.
4. User Story 3 re-runs Screen 5 and leaves date, filters, and `table_data` alone.
5. Polish confirms the golden file, the tests, and `core/` were not edited.

### Parallel Team Strategy

One implementer. The frame search, the summary helper, and the exit helper are the same page object, and the live sanity checks share the portal. Do not split T005, T006, and T007 across two edits that land separately.

---

## Notes

- [P] tasks = different files, no dependencies
- [US1], [US2], and [US3] map to spec.md
- User Story 1 is independently testable by the Screen 3 pytest
- User Story 3 is independently testable by the Screen 5 pytest
- Do not add `@allure.step`, a new test module, or a fleet smoke run
- Commit only when the user asks
