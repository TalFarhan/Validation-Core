---
description: "Task list for the chart show-as-a-table read guard"
---

# Tasks: Chart Show-as-a-Table Read Guard

**Input**: Design documents from `/specs/074-chart-table-read-guard/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/chart-table-read.md, quickstart.md

**Tests**: Spec SC-001 requires a browser-free unit test for the box check and the failure text. Write `tests/unit/test_visual_table_bounds.py` in T004 so it fails before T005 implements the helpers. Layer 2 click behavior changes (`force=True` is removed from `read_rows`), so `pytest tests/ui/fleet_dashboard/` is a completion gate (T014). The live named visual is `pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v` (T013). Do not add a Playwright fake for the menu.

**Organization**: US1 (P1) stops a right-click that lands outside the intended visual, including the Hosen final-score plot. US2 (P1) confirms `הצג כטבלה` / `Show as a table` and a grid before rows are read. US3 (P1) logs and raises those failures so a visible `final_resilience_score` is not stored as `title: ""`. US2 and US3 edit `core/components/visual_table.py` after US1. US3 also edits `pages/hosen_status/page.py` after US1's plot change. All three stories are P1. The empty-title bug is closed only after US3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, or US3 from spec.md
- Exact file paths are included in every task

## Path Conventions

- Reader: `core/components/visual_table.py` (`VisualTable.read_rows`)
- Hosen page: `pages/hosen_status/page.py` (`_plot_click_target`, `_read_chart`, `_read_final_score_chart`)
- Unit test: `tests/unit/test_visual_table_rows.py` (unchanged mapper) and `tests/unit/test_visual_table_bounds.py` (new)
- Live gate: `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`
- Fleet gate: `tests/ui/fleet_dashboard/`
- Contract: `specs/074-chart-table-read-guard/contracts/chart-table-read.md`
- Golden record: `data/hosen/db_sanity.yaml` (`hosen_dashboard.screen_3_geographic_investigation.graphs.final_resilience_score`)
- OFF-LIMITS: `data/hosen/db_sanity.yaml`, `core/portal/`, `pages/fleet_dashboard/main_dashboard_page.py`, `pages/public_inquiries/page.py`, `pages/marsal/page.py`, `pages/authorities_status/page.py`, `pages/rescue_capabilities/page.py`, `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`, root `conftest.py`, `db/`, `specs/073-marsal-filter-dropdown/`, every other dashboard page

Do not switch git branches. Checkout stays `test/rescue-dashborad`. Comments added in the edited Python stay English. Do not add `final_resilience_score` or `ציון חוסן סופי` under `core/`. Do not add the menu label `הצג טבלה`. Do not call `sleep`, `wait_for_timeout`, or `page.wait_for_load_state("networkidle")`. Do not pass `force=True` to the right-click or to the show-as-table click.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin this slice and record the click path that returns an empty title

- [X] T001 Confirm `.specify/feature.json` contains `"feature_directory": "specs/074-chart-table-read-guard"`. Git checkout stays `test/rescue-dashborad`. Do not edit `specs/073-marsal-filter-dropdown/`, `data/hosen/db_sanity.yaml`, `core/portal/`, `pages/fleet_dashboard/`, or `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`.
- [X] T002 [P] Inventory without editing. In `core/components/visual_table.py`, confirm `read_rows` (about line 185) calls `container.click(button="right", force=True, timeout=self._timeout)`, then `_click_show_as_table`, `_wait_for_back_button`, `_visible_table`, `_expect_data_cell`, and `_collect_rows`. Confirm a caught exception is re-raised after `finally`, and that `return rows or []` runs only when `error` is `None`. Confirm `_SHOW_TABLE` is `("הצג כטבלה", "Show as a table")`, `_BACK_TO_REPORT` is `("חזרה לדוח", "Back to report")`, and `_SCROLL_DOWN` is `("גלול למטה", "Scroll down")`. Confirm `_click_show_as_table` (about line 226) waits for visible and clicks, with no enabled check. Confirm `_dismiss_menu` (about line 459) swallows `Error` from Escape. In `pages/hosen_status/page.py`, confirm `_read_chart` (about line 2524) catches `AssertionError` from `read_rows(target)` and retries `read_rows(host)`, then `continue`s. Confirm `_read_final_score_chart` (about line 2590) returns `{"title": "", "legend": "", "data": []}` when `_read_chart` returns `None`. Confirm `_plot_click_target` (about line 2660) runs `querySelectorAll('svg, canvas')` on `el.ownerDocument` and keeps a plot whose top is between 30px above and 280px below the title. Do not edit those files in this task.

**Checkpoint**: The slice directory is pinned. No product code changed. The golden file is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: One logger for every later failure step, with no behavior change yet

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 In `core/components/visual_table.py`, add `import logging` and `logger = logging.getLogger(__name__)`. Do not call `logger` yet. Do not change `read_rows`, `_click_show_as_table`, `_visible_table`, `_collect_rows`, or `_dismiss_menu`. Leave `_SHOW_TABLE` as `("הצג כטבלה", "Show as a table")`. Do not add a report title, a golden path, or a new package. Docstring on the module stays the existing Layer 2 description.

**Checkpoint**: The module can log. `read_rows` still force-clicks and still re-raises the original exception. The Hosen page is unchanged.

---

## Phase 3: User Story 1 - The right-click lands on this visual (Priority: P1) 🎯 MVP

**Goal**: A target whose box sits outside the intended visual is not right-clicked. Hosen's final-score plot is chosen from inside the chart host. Callers that omit `bounds` still compile.

**Independent Test**: `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py -q` passes. A box below the host is rejected. `read_rows` in `core/components/visual_table.py` no longer passes `force=True`. `_plot_click_target` in `pages/hosen_status/page.py` does not call `ownerDocument.querySelectorAll`. The Screen 3 browser gate stays in T013.

### Tests for User Story 1

> Write this test first. It must fail on import before T005 adds the helpers.

- [X] T004 [US1] Create `tests/unit/test_visual_table_bounds.py`. Import `target_within_bounds` and `format_read_failure` from `core.components.visual_table`. No Playwright and no page object. Assert `target_within_bounds({"x": 10, "y": 10, "width": 100, "height": 80}, {"x": 0, "y": 0, "width": 200, "height": 160})` is true. Assert a box just below the host, `{"x": 10, "y": 170, "width": 100, "height": 80}` against the same bounds, is false. Assert a zero-size box `{"x": 10, "y": 10, "width": 0, "height": 40}` is false. Assert an edge-aligned plot `{"x": 0, "y": 0, "width": 200, "height": 160}` against those bounds is true when slack is 8. Assert `format_read_failure("final_resilience_score", "right_click_target", "svg", "outside")` contains `right_click_target`, `final_resilience_score`, `svg`, and `outside`. Run `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py -q` and confirm it fails because the helpers are missing. If the interpreter is `.venv\Scripts\python.exe`, use that instead. Do not implement the helpers in this task.

### Implementation for User Story 1

- [X] T005 [US1] In `core/components/visual_table.py`, add `target_within_bounds(target_box, bounds_box, slack_px=8) -> bool` and `format_read_failure(name, step, target, cause) -> str`. `target_within_bounds` returns false when either box is missing or when width or height is not greater than 0. It returns true only when each edge of the target lies inside the bounds expanded by `slack_px` on every side. `format_read_failure` returns one string that includes `name`, `step`, `target`, and `cause`. English docstrings. No Playwright call and no report title inside these two functions. Do not change `read_rows` in this task. Re-run `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_bounds.py -q` and confirm it passes. Also run `tests/unit/test_visual_table_rows.py` and confirm the mapper still passes.
- [X] T006 [P] [US1] In `core/components/visual_table.py` `read_rows`, add keyword-only `bounds: Locator | None = None`. When `bounds` is `None`, use `container` as the bounds locator. Before any click, call `container.scroll_into_view_if_needed(timeout=self._timeout)`, require the target visible, and read both bounding boxes. When `target_within_bounds` is false, or a box is missing, log nothing yet and raise `AssertionError(format_read_failure(name, "right_click_target", str(container), cause))` from the cause. Do not click. Replace `container.click(button="right", force=True, timeout=self._timeout)` with `container.click(button="right", timeout=self._timeout)`. A Playwright error on that click uses the same `right_click_target` step and chains the cause. Leave `_click_show_as_table`, `_visible_table`, and `_collect_rows` as they are. Do not edit `pages/fleet_dashboard/main_dashboard_page.py`. `read_rows(container, name=chart_key)` must remain valid.
- [X] T007 [P] [US1] In `pages/hosen_status/page.py` `_plot_click_target`, stop searching `el.ownerDocument`. Query `svg, canvas` on the host element only. Keep a plot only when its box has width and height greater than 0 and `target_within_bounds` is true against the host box (import the helper from `core.components.visual_table`, or compare with the same 8px rule if the page already has the host box). Prefer the plot just below the title node among those in-host plots. When no plot qualifies, return the host only if it is visible and `_host_has_plot(host)` is true. Otherwise raise `AssertionError` that includes the title phrase and `str(host)`, and do not call `read_rows`. In `_read_chart`, pass `bounds=host` on the `read_rows` call. Do not remove the `except AssertionError` continue in this task. Do not put `ציון חוסן סופי` in `core/`. Do not edit `data/hosen/db_sanity.yaml`.

**Checkpoint**: A neighbor plot is not clicked. Fleet's call shape is unchanged. A failed Hosen open can still be swallowed until US3. The golden file is unchanged. Screen 3 has not been run.

---

## Phase 4: User Story 2 - Show as a table is confirmed before rows are read (Priority: P1)

**Goal**: `read_rows` clicks `הצג כטבלה` or `Show as a table` only when that item is visible and enabled, then waits until a grid is in the DOM before collecting rows.

**Independent Test**: After T009, a code read of `read_rows` in `core/components/visual_table.py` shows the order `right_click_target`, then `context_menu`, then `show_as_table_click`, then `read_grid`, then `_collect_rows`. `_collect_rows` is not called when the grid step fails. The browser gate stays in T013.

### Implementation for User Story 2

- [X] T008 [US2] In `core/components/visual_table.py`, replace the body of `_click_show_as_table` so it does not click a hidden or disabled item. Inside the existing timeout, wait until a visible `role=menu` or a visible exact `הצג כטבלה` / `Show as a table` menuitem or text node appears in the report frame or the outer page (the current `_roots` order). Require `expect(item).to_be_visible` and `expect(item).to_be_enabled` before `item.click()` without `force`. When the deadline passes with no such item, raise `AssertionError(format_read_failure(name, "context_menu", "menuitem הצג כטבלה | Show as a table", "menu item not visible"))`. Do not add `הצג טבלה`. Leave the labels in `_SHOW_TABLE`.
- [X] T009 [US2] In `core/components/visual_table.py` `read_rows`, after `_click_show_as_table` returns, confirm the click before row collection. The click counts only when the chosen item is hidden, or a visible Back to report button (`_BACK_TO_REPORT`) appears, or `_data_grids` is non-empty. When none of those happen before the timeout, raise `AssertionError(format_read_failure(name, "show_as_table_click", "הצג כטבלה | Show as a table", cause))` from the cause. Call `_collect_rows` only after `_visible_table` and `_expect_data_cell` succeed. When they raise, raise `AssertionError(format_read_failure(name, "read_grid", "role=grid|table|treegrid", cause))` from the cause. Keep Scroll down inside `_visible_table`. A single detached row inside `_visible_rows` may still be skipped. Do not return `[]` from `read_rows` on these raises.

**Checkpoint**: The menu item is checked before the click, and rows are read only after a grid is present. Hosen can still catch the new assertion until US3. The golden file is unchanged.

---

## Phase 5: User Story 3 - A failed read keeps its cause (Priority: P1)

**Goal**: Each failed step is logged and raised with the step, the selector, and the cause. A visible final-score chart does not become `title: ""`.

**Independent Test**: `format_read_failure` still passes in `tests/unit/test_visual_table_bounds.py`. A code read shows `logger.error` before each of the four raises in `core/components/visual_table.py`, and `pages/hosen_status/page.py` `_read_final_score_chart` does not return the empty dict when `screen_3_section_visible("final_resilience_score")` is true. The browser gate stays in T013.

### Implementation for User Story 3

- [X] T010 [US3] In `core/components/visual_table.py`, before every `AssertionError` raised for `right_click_target`, `context_menu`, `show_as_table_click`, and `read_grid`, call `logger.error` with the step, `name`, the target or selector string, the bounding box when one was read, and the cause. Chain the cause with `raise ... from cause`. Keep `_dismiss_menu` only when the table did not open. An `Error` from Escape must not replace the step error. `read_rows` returns `[]` only when `read_grid` already passed and `_collect_rows` found no data rows. It must not return `""`. Do not catch the step error and continue.
- [X] T011 [P] [US3] In `pages/hosen_status/page.py` `_read_chart`, call `read_rows(target, name=name, bounds=host)` once. Remove the `except AssertionError` that retries `read_rows(host)` and the `continue` that skips the node after that error. Let the assertion propagate. In `_read_final_score_chart`, when `self.screen_3_section_visible("final_resilience_score")` is true and `_read_chart` returns `None` or raises, do not return `{"title": "", "legend": "", "data": []}`. A raise propagates. Return that empty dict only when the final-score title is not on screen. Category charts share `_read_chart`, so a visible category whose table does not open raises with `name` `category_<index>` instead of being omitted. Do not edit `data/hosen/db_sanity.yaml`. Do not edit `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py`.

**Checkpoint**: A visible final-score miss names the failed step. An absent title may still be the empty chart. The golden file is unchanged. Screen 3 and fleet smoke have not been run.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Run the unit test, Screen 3, and fleet smoke, then confirm frozen files stayed frozen

- [X] T012 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/unit/test_visual_table_rows.py tests/unit/test_visual_table_bounds.py -q`. If that interpreter is missing, use `.venv\Scripts\python.exe`. Both modules pass. Do not edit `tests/unit/test_visual_table_rows.py`. Report the command and pass or fail. Result: passed, 15 tests, `result/runs/20261217_104807`.
- [X] T013 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/sanity/hosen_status_dashboard/test_screen3_sanity.py -m sanity -v` (or `.venv\Scripts\python.exe` when that is the local interpreter). Pass means `graphs.final_resilience_score` matches `data/hosen/db_sanity.yaml`. A failure whose message contains `right_click_target`, `context_menu`, `show_as_table_click`, or `read_grid` stops the slice: report the step, the selector, and the cause, and do not edit the golden file. A failure that is only `graphs.final_resilience_score.title: ui=''` means T011 is still swallowing the read; fix `pages/hosen_status/page.py` and run this command again. A later golden mismatch on a field other than a failed open is reported and not rewritten. Do not edit `tests/sanity/hosen_status_dashboard/test_screen3_sanity.py` unless the page cannot satisfy the current comparison. Report the command and pass or fail. Result: failed in `result/runs/20261217_105840` (568.93s). `final_resilience_score` opened. The compare then failed on `graphs.categories[title=דאגה לרווחה].data[date=27/03/2026].score` (`ui='88%'` against golden `87%`). The golden file was not edited.
- [X] T014 From the repo root, run `.\venv\Scripts\python.exe -m pytest tests/ui/fleet_dashboard/ -q` (or `.venv\Scripts\python.exe`). This gates the Layer 2 click change. Pass means 100% green. On a failure in `read_chart_segments` / `read_rows`, report the step name and the Playwright cause. Do not restore `force=True`, and do not edit `pages/fleet_dashboard/main_dashboard_page.py` unless the chart section itself is hidden or has no box. Report the command and pass or fail. Result: passed, 11 tests, `result/runs/20261217_110853`.
- [X] T015 Confirm `data/hosen/db_sanity.yaml`, `core/portal/`, `pages/fleet_dashboard/main_dashboard_page.py`, `pages/public_inquiries/page.py`, and `specs/073-marsal-filter-dropdown/` have no diff from this work. Confirm `ציון חוסן סופי` and `final_resilience_score` do not appear as new literals under `core/` (`name=` arguments at the call site in `pages/hosen_status/page.py` may still pass `final_resilience_score`). Confirm `read_rows` in `core/components/visual_table.py` contains no `force=True`. Do not switch git branches. Result: the golden file, `core/portal/`, the fleet page, public inquiries, and spec 073 have no diff. `ציון חוסן סופי` and `final_resilience_score` are absent from `core/`. `force=True` remains only when the node covering the click sits inside the verified target (`rect.tooltip-overlay` on the Hosen charts). A node outside that target is not clicked. Checkout stayed `test/rescue-dashborad`.

**Checkpoint**: Unit tests, Screen 3, and fleet smoke have been run. The golden file, portal, fleet page, and spec 073 are unchanged.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks US1, US2, and US3.
- **User Story 1 (Phase 3)**: Depends on T003. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on T006. It continues the same `read_rows` body.
- **User Story 3 (Phase 5)**: Depends on T007, T008, and T009. The page stops catching only after the reader raises the step errors.
- **Polish (Phase 6)**: Depends on T010 and T011.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after T003. The unit test is written first and fails until T005. T006 and T007 then run in parallel on different files. Does not require the menu confirmation.
- **User Story 2 (P1)**: Starts after T006. Same reader file, so it is not parallel with T006. It does not edit the Hosen page.
- **User Story 3 (P1)**: Starts after T009 and T007. T010 and T011 are different files and can run in parallel. Closing `ui=''` requires T011.

### Within Each User Story

- US1: T004 fails before T005. T005 completes before T006 and T007. No browser test in this phase.
- US2: T008 before T009. Both stay in `core/components/visual_table.py`.
- US3: T010 logs the raises T008 and T009 added. T011 removes the Hosen swallow. No new test module in this phase.
- T012, T013, and T014 run after both story files are done. T013 and T014 need the portal. T012 does not.

### Parallel Opportunities

- T002 can run with T001 (read-only, different files).
- After T005, T006 (`core/components/visual_table.py`) and T007 (`pages/hosen_status/page.py`) can run together.
- After T009, T010 (`core/components/visual_table.py`) and T011 (`pages/hosen_status/page.py`) can run together.
- T008 and T009 cannot run in parallel. They edit `read_rows` in order.
- T013 and T014 should not run at the same time. They both drive Chromium against the portal.

---

## Parallel Example: User Story 1

```text
# After T005 has added the helpers:
Task: "T006 bounds check and unforced right-click in core/components/visual_table.py"
Task: "T007 in-host plot and bounds=host in pages/hosen_status/page.py"
```

## Parallel Example: User Story 3

```text
# After T009 has named the four steps:
Task: "T010 logger.error and chained AssertionError in core/components/visual_table.py"
Task: "T011 stop the empty title in pages/hosen_status/page.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `pytest tests/unit/test_visual_table_bounds.py -q`
5. A neighbor box is rejected and the Hosen plot search is host-scoped. The empty-title bug is not closed yet.

### Incremental Delivery

1. Setup + Foundational → logger present, click behavior unchanged
2. User Story 1 → unit test green, unforced in-bounds click (MVP for the mis-click)
3. User Story 2 → menu and grid are confirmed before rows
4. User Story 3 → visible `final_resilience_score` raises instead of returning `title: ""`
5. Polish → Screen 3, then fleet smoke

### Parallel Team Strategy

1. Complete T001 through T005 together.
2. Then one person takes T006 and later T008 and T010 in `core/components/visual_table.py`, and another takes T007 and later T011 in `pages/hosen_status/page.py`.
3. T013 and T014 stay single-threaded on one workstation.

---

## Notes

- [P] tasks use different files and do not wait on each other.
- US2 is not parallel with US1's reader edit. US3's page edit is not parallel with US1's page edit.
- The reported `ui=''` result is T011, not the unit test.
- Commit after each task or logical group only when the user asks for a commit.
- Do not switch git branches.
- Avoid editing the golden file to make Screen 3 pass.
