---
description: "Task list for the Marsal dependent filter settle"
---

# Tasks: Marsal Dependent Filter Settle

**Input**: Design documents from `/specs/078-marsal-filter-settle/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/filter-settle.md, contracts/slicer-bind-retry.md, quickstart.md

**Tests**: Spec 078 does not require new browser-free unit tests. Independent checks are source reads of the wait, retry, and pointer dismiss, plus the live Marsal sanity suite run twice. This slice does not edit `core/portal`, `ReportShell`, or shared navigation. Fleet smoke is a completion gate only when `core/` has a diff (T014). A portal or report-ready timeout is environment. Do not edit the golden file to make a live run pass.

**Organization**: US1 (P1) waits until the current YAML filter label and dropdown are actionable before `_slicer_for`. US2 (P1) retries `_filter_dropdown_name` and `_slicer_for` until the page timeout. US3 (P1) closes the dropdown and moves the mouse off the visual after `Slicer.select`. US4 (P2) keeps the live `aria-label` contract and leaves `core/` and the golden file unchanged. All four stories edit or inspect `pages/marsal/page.py`. US2 starts after US1, and US3 starts after US2, so those edits do not collide. US4 starts after the page edits.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3, or US4 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Page: `pages/marsal/page.py` (`wait_for_dashboard_idle`, `_filter_dropdown_name`, `_slicer_for`, `apply_dashboard_filters`, `_read_filter_values`, `_frame_for_role`)
- Sanity test, read and not edited: `tests/sanity/marsal_dashboard/test_dashboard_sanity.py` (`test_marsal_dashboard_matches_golden`)
- Golden file, read and not edited: `data/marsel/db_sanity.yaml` (`dashboard.right_sidebar.filters`)
- Live gate: `tests/sanity/marsal_dashboard/`
- Contracts: `specs/078-marsal-filter-settle/contracts/filter-settle.md`, `specs/078-marsal-filter-settle/contracts/slicer-bind-retry.md`
- Evidence: `result/runs/20261222_092553/marsal/dashboard_sanity/test_marsal_dashboard_matches_golden/`
- OFF-LIMITS: `core/`, `data/marsel/db_sanity.yaml`, `tests/sanity/marsal_dashboard/`, `specs/073-marsal-filter-dropdown/`, `specs/077-public-inquiries-feedback-date-range/`, `pages/fleet_dashboard/main_dashboard_page.py`, `db/`

Do not switch git branches. Checkout stays `test/marsel`. Comments added in the edited Python stay English. Do not put `מחוז`, `נפה`, or `MahoznamePQR` under `core/`. Do not hardcode those strings as lookup keys in `pages/marsal/page.py`. Do not use `BasePage.retry_with_backoff` or raise `LoadTimeoutError` for a missing filter. Do not replace the Hebrew anchor `העוגן לא נמצא ולכן הבלוק לא נבדק`. Do not treat `wait_for_dashboard_idle` as proof that the next filter has settled. Do not add a single long `wait_for_timeout`. Do not change `DEFAULT_TIMEOUT`, `LOAD_TIMEOUT_MS`, or `Slicer.select`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record why `sub_district` fails after district is applied

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/078-marsal-filter-settle"`. Git checkout stays `test/marsel`. Do not edit `specs/073-marsal-filter-dropdown/`, `specs/077-public-inquiries-feedback-date-range/`, `core/`, or `data/marsel/db_sanity.yaml`.
- [X] T002 [P] Inventory without editing. In `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`, confirm `test_marsal_dashboard_matches_golden` calls `dashboard.navigate()`, then `dashboard.apply_dashboard_filters(block)`, then `dashboard.wait_for_dashboard_idle()`, then `dashboard.read_dashboard(block)`. In `pages/marsal/page.py`, confirm `apply_dashboard_filters` writes the date range, then for each non-null filter calls `_slicer_for(slicer_id, role_name)` with the YAML `label`, checks `control` visibility, and on a shown-text miss calls `slicer.select`, `Escape`, and `wait_for_dashboard_idle`. Confirm `_filter_dropdown_name` walks visible `span.textRun` nodes to a one-dropdown ancestor and returns `""` after one pass. Confirm `_slicer_for` raises `_anchor(f"dashboard.right_sidebar.filters[{slicer_id}]")` immediately when that name is empty. Confirm `wait_for_dashboard_idle` hides a spinner and requires `_report_ready_locator()`. Confirm `_read_filter_values` also calls `_slicer_for`. Confirm `data/marsel/db_sanity.yaml` has district `label: מחוז` / `selected_value: מחוז דן` and `sub_district` `label: נפה` / `selected_value: הכל`. Confirm run `result/runs/20261222_092553` failed with `dashboard.right_sidebar.filters[sub_district]: העוגן לא נמצא ולכן הבלוק לא נבדק`. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Confirm the page already owns the caption lookup, idle wait, and `Slicer` bind. No new `core/` API.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `pages/marsal/page.py`, confirm `_filter_dropdown_name` still matches a visible `span.textRun` with `_quote_variants` and `_fold`, skips `aria-label` `SlicerDate`, and returns the live dropdown `aria-label`. Confirm `_slicer_for` builds `SlicerDefinition(id=slicer_id, role_name=live_name, kind="dropdown")` and does not fall back to the Hebrew `label`. Confirm `Slicer.select` in `core/components/slicer.py` remains the click path. Confirm `pages/marsal/page.py` currently has no `import time` and no `mouse.move`. Do not add a filter helper to `core/components/slicer.py`. Do not import fleet `dismiss_tooltip`. Do not change `_filter_dropdown_name`, `_slicer_for`, or `apply_dashboard_filters` in this task.

**Checkpoint**: The page can already pair a YAML label with a live `aria-label`. Shared slicer clicks are unchanged. The wait, retry, and pointer dismiss are not implemented yet.

---

## Phase 3: User Story 1 - The next sidebar filter is ready after a cascade (Priority: P1) 🎯 MVP

**Goal**: After dates and district are applied, apply waits until the next filter's YAML label and dropdown are visible and actionable, then calls `_slicer_for`.

**Independent Test**: A source read of `apply_dashboard_filters` in `pages/marsal/page.py` shows a wait on the current YAML `label` before `_slicer_for`. The wait uses `self.timeout` and does not hardcode `נפה` or `מחוז`. A filter that never becomes actionable still raises `dashboard.right_sidebar.filters[<id>]: העוגן לא נמצא ולכן הבלוק לא נבדק`. The live suite check is T014.

### Implementation for User Story 1

- [X] T004 [US1] In `pages/marsal/page.py`, add a private helper such as `_wait_for_filter_ready(self, slicer_id: str, label: str) -> None`. Poll until `self.timeout` ends. On each pass, treat the filter as actionable only when `_filter_dropdown_name(label)` returns a non-empty live `aria-label`. Use a short poll inside the deadline. Do not use one long fixed sleep. Do not hardcode `נפה`, `מחוז`, or a field `aria-label`. Keep `wait_for_dashboard_idle` as the spinner and ready-locator wait; do not change it into this filter wait. English comments. Do not change `_slicer_for` or the select path in this task. Depends on T003.
- [X] T005 [US1] In `pages/marsal/page.py` `apply_dashboard_filters`, after the date-range write and `Escape`, and before each `_slicer_for(slicer_id, role_name)`, call the T004 wait with that filter's YAML `id` and `label`. Keep the existing skip when `selected_value` is `None` or not a string. Keep the visibility check, shown-text compare, `Slicer.select`, `Escape`, and `wait_for_dashboard_idle` as they are in this task. If the wait deadline ends with no live name, raise `_anchor(path)` for `dashboard.right_sidebar.filters[<id>]` and keep the last lookup miss for debugging. Do not edit `tests/sanity/marsal_dashboard/test_dashboard_sanity.py`. Depends on T004.

**Checkpoint**: Apply waits for the current filter before bind. Lookup retry inside `_filter_dropdown_name` / `_slicer_for` is still the US2 change. Pointer dismiss is still the US3 change. The live sanity suite has not been run yet.

---

## Phase 4: User Story 2 - Dropdown lookup retries until the page deadline (Priority: P1)

**Goal**: A transient empty lookup during cascade does not fail the filter. A lookup that stays empty through `self.timeout` still raises the existing anchor and keeps the last error.

**Independent Test**: A source read shows `_filter_dropdown_name` and `_slicer_for` retry until `self.timeout`. `_slicer_for` still raises the Hebrew anchor on a final miss, with the last error as the cause. `_read_filter_values` still calls `_slicer_for`. The live suite check is T014.

### Implementation for User Story 2

- [X] T006 [US2] In `pages/marsal/page.py`, add `import time` if the deadline loop needs it. Change `_filter_dropdown_name` so the existing caption-to-dropdown walk repeats until a non-empty live `aria-label` is found or `self.timeout` ends. Keep the spec 073 rules: visible `span.textRun`, exact fold, one-dropdown ancestor, skip `SlicerDate`, `_plain` of `aria-label`. On a miss, record the last error and poll briefly. Return `""` only after the deadline. Do not use `retry_with_backoff`. Do not hardcode field names. English comments. Do not change `_slicer_for` in this task. Depends on T005.
- [X] T007 [US2] In `pages/marsal/page.py` `_slicer_for`, retry the live-name bind until `self.timeout`. When `_filter_dropdown_name(role_name)` returns a live name, build `Slicer` with that `role_name`, keep `wait_for_dashboard_idle` as the settle hook, and keep `timeout_ms=self.timeout`. When the deadline ends with an empty name, `raise _anchor(f"dashboard.right_sidebar.filters[{slicer_id}]")` and chain the last error. Do not pass the Hebrew YAML `label` to `Slicer`. Leave `_read_filter_values` calling `_slicer_for(slicer_id, role_name)` so reads get the same retry. Do not edit `core/components/slicer.py`. Depends on T006.

**Checkpoint**: Both helpers retry within the page timeout. A final miss still raises the existing anchor. Pointer dismiss is still the US3 change.

---

## Phase 5: User Story 3 - The visual toolbar leaves the filter row (Priority: P1)

**Goal**: After `Slicer.select`, the dropdown is closed and the pointer is on a neutral point off the visual, so the Power BI toolbar can hide before the next filter is bound.

**Independent Test**: A source read of `apply_dashboard_filters` shows that after `slicer.select`, the page presses `Escape`, calls `page.mouse.move` to a point off the visual such as `(8, 8)`, and calls `wait_for_dashboard_idle`. A filter whose shown text already contains `selected_value` still skips `Slicer.select`. The live suite check is T014.

### Implementation for User Story 3

- [X] T008 [US3] In `pages/marsal/page.py` `apply_dashboard_filters`, after `slicer.select(slicer_id, selected)`, press `Escape`, move the mouse to a neutral point off the visual with `self.page.mouse.move(8, 8)` (steps allowed), then call `wait_for_dashboard_idle`. The move does not click. Do not hover a KPI, the reset button, or another report visual to dismiss the toolbar. Do not import `pages/fleet_dashboard/main_dashboard_page.py`. Do not edit `core/components/slicer.py`. Keep the skip when the shown text already contains `selected_value`. English comments. Depends on T007.

**Checkpoint**: A select closes the list and parks the pointer off the visual. The live `aria-label` contract check is US4.

---

## Phase 6: User Story 4 - The filter contract stays the same (Priority: P2)

**Goal**: The golden file, the test body, and Layer 2 stay as they are. `Slicer` still receives the dropdown's live `aria-label`. No field name is written into Python.

**Independent Test**: `git diff --name-only` for this slice is only `pages/marsal/page.py` plus spec artifacts. `pages/marsal/page.py` does not contain `MahoznamePQR` and does not use `נפה` or `מחוז` as lookup keys. `core/` has no Marsal filter label added by this slice.

### Implementation for User Story 4

- [X] T009 [P] [US4] Confirm `git diff -- core/` is empty and `git diff -- data/marsel/db_sanity.yaml tests/sanity/marsal_dashboard/` is empty. The product diff for this slice may include only `pages/marsal/page.py`. Confirm `pages/marsal/page.py` `_slicer_for` still passes the live dropdown `aria-label` as `SlicerDefinition.role_name`, and that an empty lookup still raises the Hebrew anchor instead of calling `Slicer` with the YAML `label`. Confirm the page source does not contain `MahoznamePQR`. Confirm `core/` contains none of `מחוז`, `נפה`, or `MahoznamePQR` added by this slice. Do not edit those paths to satisfy this task. If `core/` has a diff, stop and satisfy T014 before calling the slice done. Depends on T008.
- [X] T010 [P] [US4] Confirm `apply_dashboard_filters(block)`, `wait_for_dashboard_idle()`, and `read_dashboard(block)` keep their names and return shapes. Confirm new comments in `pages/marsal/page.py` are English. Confirm `SlicerDate` is still skipped by `_filter_dropdown_name` and the date-range writer is unchanged. Do not edit `data/marsel/db_sanity.yaml`. Depends on T008.

**Checkpoint**: The slice stayed on the Marsal page. The live `aria-label` remains the `Slicer` anchor.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Run the live Marsal sanity suite twice when a portal session exists, and keep fleet smoke gated on a `core/` diff

- [X] T011 Confirm `specs/078-marsal-filter-settle/quickstart.md` still names `pages/marsal/page.py` as the only product edit, and that `data/marsel/db_sanity.yaml` still has district `מחוז דן` and `sub_district` `הכל`. Do not edit the golden file.
- [X] T012 When the organizational portal session is available, run `.\venv\Scripts\python.exe -m pytest tests/sanity/marsal_dashboard/ -m sanity -v`. If the interpreter is `.venv\Scripts\python.exe`, use that instead. The run must get past `dashboard.right_sidebar.filters[sub_district]` and finish the golden comparison. A catalog or report-ready timeout is recorded as a load failure. A `sub_district` missing-anchor failure after district is applied returns to T005, T007, or T008. Do not edit `data/marsel/db_sanity.yaml` or `core/` to make this run pass.
- [X] T013 Repeat the same command from T012. The second run must also pass, so the cascade wait is not a one-off timing accident. A second-run `sub_district` anchor returns to T005, T007, or T008. Do not add a long fixed sleep to obtain the pass.
- [X] T014 In the same change, confirm `git diff --name-only -- core/ core/portal/` is empty. Fleet smoke stays unrun in that case. If either path has a diff, run `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` and require a pass at 100% before the slice is done. Do not change fleet tests to obtain that pass.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. MVP. No dependency on US2, US3, or US4.
- **User Story 2 (Phase 4)**: Depends on Foundational and on T005, because T006 and T007 edit `pages/marsal/page.py` after the US1 wait is in the apply loop.
- **User Story 3 (Phase 5)**: Depends on T007. T008 edits the same apply method after select.
- **User Story 4 (Phase 6)**: Depends on T008. It checks that those edits stayed out of `core/` and the golden file.
- **Polish (Phase 7)**: Depends on US1, US2, US3, and US4.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. T004 then T005 edit the page in order. Independently testable by the source wait before `_slicer_for`. The live `sub_district` check is T012 and needs US2 and US3 as well, because the reported failure is a cascade plus a single lookup plus leftover hover.
- **User Story 2 (P1)**: Starts after T005. T006 then T007. Independently testable by the retry loops and the preserved Hebrew anchor.
- **User Story 3 (P1)**: Starts after T007. Independently testable by the Escape, corner mouse move, and idle sequence after `Slicer.select`.
- **User Story 4 (P2)**: Starts after T008. No product code of its own. Independently testable by the empty `core/` and golden-file diffs and the live `aria-label` bind.

### Within Each User Story

- T004 finishes before T005.
- T006 finishes before T007.
- T008 waits until T007 has landed in `pages/marsal/page.py`.
- US4 runs after the page edits.
- T012 runs after T011. T013 runs after T012. T014 runs on the finished diff.

### Parallel Opportunities

- T002 can run in parallel with T001.
- T009 and T010 can run in parallel after T008.
- Do not implement T004–T008 at the same time. They edit `pages/marsal/page.py`.

---

## Parallel Example: User Story 1

```text
# After Phase 2, finish the page sequence in order:
Task: "T004 add _wait_for_filter_ready in pages/marsal/page.py"
Task: "T005 call that wait before _slicer_for in apply_dashboard_filters in pages/marsal/page.py"
```

## Parallel Example: User Story 4

```text
# After T008, run together:
Task: "T009 confirm git diff -- core/ and data/marsel/db_sanity.yaml are empty"
Task: "T010 confirm apply_dashboard_filters, wait_for_dashboard_idle, and read_dashboard keep their contracts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete T004 and T005.
3. Stop and confirm `apply_dashboard_filters` waits on the YAML `label` before `_slicer_for`.
4. The live `sub_district` failure still needs US2 retry and US3 pointer dismiss if the lookup is still a single check or the toolbar still covers the row.

### Incremental Delivery

1. Setup and foundational confirmation leave product code unchanged.
2. User Story 1 waits until the current filter is actionable before bind.
3. User Story 2 retries the lookup and slicer bind until the page timeout.
4. User Story 3 closes the dropdown and moves the pointer off the visual after select.
5. User Story 4 proves `core/`, the golden file, and the live `aria-label` contract stayed intact.
6. Polish runs the Marsal sanity suite, then runs it again.

### Parallel Team Strategy

One implementer owns `pages/marsal/page.py` through T004–T008. A second person can inventory T002 while T001 is confirmed, and can run T009 and T010 together after T008.

---

## Notes

- [P] tasks use different files or commands and do not edit `pages/marsal/page.py` at the same time.
- [US1], [US2], [US3], and [US4] map to spec.md. Setup, foundational, and polish tasks have no story label.
- Spec 078 does not require new unit-test files. Live sanity checks are the completion tests.
- Do not commit unless the user asks.
- The live gate needs the existing portal session. A load timeout is not a reason to edit the golden file.
- Total tasks: 14. US1: 2. US2: 2. US3: 1. US4: 2. Setup: 2. Foundational: 1. Polish: 4.

